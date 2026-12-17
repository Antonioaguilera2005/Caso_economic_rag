"""Embeddings con caché local, límites previos y una única solicitud explícita por ejecución."""

import hashlib
import math
import sqlite3
import struct
import uuid
from dataclasses import dataclass
from decimal import Decimal

from openai import APIStatusError, OpenAI


@dataclass(frozen=True)
class Entrada:
    texto: str
    tokens: tuple
    modelo: str
    dimensiones: int

    @property
    def sha_texto(self):
        return hashlib.sha256(self.texto.encode("utf-8")).hexdigest()

    @property
    def clave(self):
        return hashlib.sha256(f"{self.modelo}\0{self.dimensiones}\0{self.sha_texto}".encode()).hexdigest()


def normalizar_vector(vector, dimensiones):
    if len(vector) != dimensiones or any(isinstance(v, bool) or not math.isfinite(v) for v in vector):
        raise ValueError("El vector no tiene las dimensiones o los valores finitos esperados.")
    try:
        norma = math.sqrt(math.fsum(v * v for v in vector))
    except OverflowError:
        raise ValueError("El vector desborda el cálculo de su norma.") from None
    if not math.isfinite(norma) or norma == 0:
        raise ValueError("El vector tiene norma nula o no finita.")
    return tuple(v / norma for v in vector)


class Cache:
    def __init__(self, ruta, solo_lectura=False):
        if solo_lectura:
            self.cx = sqlite3.connect(ruta.resolve().as_uri() + "?mode=ro", uri=True)
            self.cx.execute("PRAGMA query_only=ON")
            return
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self.cx = sqlite3.connect(ruta)
        self.cx.execute("CREATE TABLE IF NOT EXISTS vectores(clave TEXT PRIMARY KEY, modelo TEXT NOT NULL, dimensiones INTEGER NOT NULL, "
                        "sha_texto TEXT NOT NULL, tokens INTEGER NOT NULL, vector BLOB NOT NULL, sha_vector TEXT NOT NULL)")
        self.cx.execute("CREATE TABLE IF NOT EXISTS solicitudes(id TEXT PRIMARY KEY, lote TEXT NOT NULL, estado TEXT NOT NULL, "
                        "tokens_previstos INTEGER NOT NULL, tokens_uso_reportado INTEGER, coste_estimado_usd TEXT, request_id TEXT)")
        self.cx.execute("CREATE TABLE IF NOT EXISTS solicitud_entradas(solicitud_id TEXT NOT NULL,clave TEXT NOT NULL,PRIMARY KEY(solicitud_id,clave))")
        self.cx.commit()

    def close(self):
        self.cx.close()

    def obtener(self, entrada):
        fila = self.cx.execute("SELECT modelo,dimensiones,sha_texto,tokens,vector,sha_vector FROM vectores WHERE clave=?", (entrada.clave,)).fetchone()
        if fila is None:
            return None
        modelo, dim, digest, tokens, contenido, sha_vector = fila
        if ((modelo, dim, digest, tokens) != (entrada.modelo, entrada.dimensiones, entrada.sha_texto, len(entrada.tokens))
                or len(contenido) != dim * 8 or hashlib.sha256(contenido).hexdigest() != sha_vector):
            raise ValueError("La caché contiene un vector alterado o incompatible; no se regenerará automáticamente.")
        vector = struct.unpack(f"<{dim}d", contenido)
        if any(not math.isfinite(v) for v in vector) or abs(math.fsum(v * v for v in vector) - 1) > 1e-8:
            raise ValueError("La caché contiene un vector inválido.")
        return vector

    def guardar(self, entrada, vector):
        contenido = struct.pack(f"<{entrada.dimensiones}d", *vector)
        self.cx.execute("INSERT INTO vectores VALUES (?,?,?,?,?,?,?)", (entrada.clave, entrada.modelo, entrada.dimensiones,
                        entrada.sha_texto, len(entrada.tokens), contenido, hashlib.sha256(contenido).hexdigest()))


def presupuesto(entradas, cache, precio, limite_usd):
    if not precio.is_finite() or precio <= 0 or not limite_usd.is_finite() or limite_usd <= 0:
        raise ValueError("Precio y presupuesto deben ser positivos y finitos.")
    unicas = {e.clave: e for e in entradas}
    if len({(e.modelo, e.dimensiones) for e in unicas.values()}) != 1:
        raise ValueError("El lote debe utilizar un único modelo y dimensión de embeddings.")
    for entrada in unicas.values():
        if not entrada.texto.strip() or not 1 <= len(entrada.tokens) <= 8192:
            raise ValueError("Texto vacío o fuera del límite de tokens de embeddings.")
    pendientes = [e for e in unicas.values() if cache.obtener(e) is None]
    tokens = sum(len(e.tokens) for e in pendientes)
    coste = Decimal(tokens) * precio / 1000000
    if tokens > 40000 or len(pendientes) > 2048:
        raise ValueError("El piloto supera 40.000 tokens o 2.048 entradas; no se llamará a la API.")
    if coste > limite_usd:
        raise ValueError("El coste previsto supera el presupuesto; no se llamará a la API.")
    return pendientes, {"entradas_unicas": len(unicas), "entradas_en_cache": len(unicas) - len(pendientes),
                        "entradas_pendientes": len(pendientes), "tokens_pendientes": tokens, "coste_estimado_usd": str(coste)}


def generar(entradas, cache, clave, precio=Decimal("0.13"), limite_usd=Decimal("0.01"), capturar_limites=False):
    pendientes, plan = presupuesto(entradas, cache, precio, limite_usd)
    if not pendientes:
        return plan
    if not clave or clave.startswith(("github_pat_", "ghp_")):
        raise ValueError("Falta una clave válida de OpenAI; el token de GitHub no sirve.")
    lote = hashlib.sha256("|".join(sorted(e.clave for e in pendientes)).encode()).hexdigest()
    if cache.cx.execute("SELECT 1 FROM solicitudes WHERE lote=? AND estado IN ('iniciada','ambigua','respuesta_invalida')", (lote,)).fetchone():
        raise RuntimeError("Hay una solicitud previa sin confirmar para este lote. Revisa su uso antes de repetir para evitar cargos duplicados.")
    sid = uuid.uuid4().hex
    cache.cx.execute("INSERT INTO solicitudes(id,lote,estado,tokens_previstos,coste_estimado_usd) VALUES (?,?,'iniciada',?,?)",
                     (sid, lote, plan["tokens_pendientes"], plan["coste_estimado_usd"]))
    cache.cx.executemany("INSERT INTO solicitud_entradas VALUES(?,?)",[(sid,e.clave) for e in pendientes])
    cache.cx.commit()
    limites = {}
    try:
        with OpenAI(api_key=clave, base_url="https://api.openai.com/v1", timeout=90.0, max_retries=0) as cliente:
            parametros = dict(model=pendientes[0].modelo, dimensions=pendientes[0].dimensiones,
                              input=[list(e.tokens) for e in pendientes], encoding_format="float")
            if capturar_limites:
                bruta = cliente.embeddings.with_raw_response.create(**parametros)
                respuesta = bruta.parse()
                permitidos = {"x-ratelimit-" + parte for parte in (
                    "limit-tokens", "remaining-tokens", "reset-tokens", "limit-requests", "remaining-requests", "reset-requests",
                    "limit-project-tokens", "remaining-project-tokens", "reset-project-tokens")}
                limites = {k: v for k, v in bruta.headers.items() if k in permitidos and len(v) < 100}
            else:
                respuesta = cliente.embeddings.create(**parametros)
    except Exception as error:
        estado = "rechazada" if isinstance(error, APIStatusError) and 400 <= error.status_code < 500 and error.status_code != 408 else "ambigua"
        cache.cx.execute("UPDATE solicitudes SET estado=? WHERE id=?", (estado, sid))
        cache.cx.commit()
        raise
    try:
        if respuesta.model != pendientes[0].modelo or len(respuesta.data) != len(pendientes):
            raise ValueError("La API devolvió otro modelo o un número de vectores inesperado.")
        por_indice = {item.index: item.embedding for item in respuesta.data}
        if set(por_indice) != set(range(len(pendientes))):
            raise ValueError("Índices repetidos o incompletos en la respuesta de embeddings.")
        vectores = [normalizar_vector(por_indice[i], e.dimensiones) for i, e in enumerate(pendientes)]
        usados = respuesta.usage.total_tokens
        if not isinstance(usados, int) or isinstance(usados, bool) or usados < 1:
            raise ValueError("La API no informó de un consumo de tokens válido.")
        with cache.cx:
            for entrada, vector in zip(pendientes, vectores, strict=True):
                cache.guardar(entrada, vector)
            cache.cx.execute("UPDATE solicitudes SET estado='completada',tokens_uso_reportado=?,request_id=? WHERE id=?",
                             (usados, getattr(respuesta, "_request_id", "") or "", sid))
    except Exception:
        cache.cx.rollback()
        cache.cx.execute("UPDATE solicitudes SET estado='respuesta_invalida' WHERE id=?", (sid,))
        cache.cx.commit()
        raise
    return {**plan, "solicitud_id": sid, "limites_servidor": limites,
            "tokens_uso_reportado": usados, "coste_segun_uso_reportado_usd": str(Decimal(usados) * precio / 1000000)}
