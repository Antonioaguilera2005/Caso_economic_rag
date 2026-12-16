"""Responses API con un único modelo, caché y presupuesto persistente por sesión."""

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from openai import OpenAI, APIStatusError

try:
    from .construir_csv_maestro import RAIZ
except ImportError:
    from construir_csv_maestro import RAIZ

RUTA = RAIZ / "data/indexes/chat_rag.sqlite"


def canonico(objeto):
    return json.dumps(objeto, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(objeto):
    return hashlib.sha256(canonico(objeto).encode()).hexdigest()


class Registro:
    def __init__(self, sesion, modelo, limite, ruta=RUTA):
        if not limite.is_finite() or limite <= 0:
            raise ValueError("El presupuesto de sesión debe ser positivo y finito.")
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self.cx = sqlite3.connect(ruta)
        self.cx.executescript("""
          CREATE TABLE IF NOT EXISTS sesiones(id TEXT PRIMARY KEY,modelo TEXT,limite TEXT);
          CREATE TABLE IF NOT EXISTS solicitudes(clave TEXT PRIMARY KEY,sesion TEXT,fecha TEXT,fase TEXT,
            estado TEXT,reserva TEXT,coste TEXT,respuesta TEXT,uso TEXT,request_id TEXT);
        """)
        fila = self.cx.execute("SELECT modelo,limite FROM sesiones WHERE id=?", (sesion,)).fetchone()
        if fila and (fila[0] != modelo or Decimal(fila[1]) != limite):
            self.cx.close()
            raise ValueError("Esta sesión ya tiene otro modelo o presupuesto; no se reiniciará su gasto.")
        self.cx.execute("INSERT OR IGNORE INTO sesiones VALUES(?,?,?)", (sesion, modelo, str(limite)))
        self.cx.commit()
        self.sesion, self.modelo, self.limite = sesion, modelo, limite

    def close(self):
        self.cx.close()

    def gasto(self):
        filas = self.cx.execute("SELECT coste,reserva FROM solicitudes WHERE sesion=?", (self.sesion,))
        return sum((Decimal(c if c is not None else r) for c, r in filas), Decimal(0))

    def exigir(self, coste):
        if not coste.is_finite() or coste < 0 or self.gasto() + coste > self.limite:
            raise ValueError("La reserva supera el presupuesto disponible de esta sesión; no se llama a la API.")

    def existente(self, clave):
        fila = self.cx.execute("SELECT estado,respuesta,uso FROM solicitudes WHERE clave=?", (clave,)).fetchone()
        if not fila:
            return None
        if fila[0] == "completada":
            return json.loads(fila[1]), json.loads(fila[2])
        raise RuntimeError("Existe una solicitud anterior no reutilizable. Revisar su estado y consumo antes de repetirla.")

    def reservar(self, clave, fase, coste):
        self.exigir(coste)
        self.cx.execute("INSERT INTO solicitudes VALUES(?,?,?,?,?,?,NULL,NULL,NULL,NULL)",
            (clave, self.sesion, datetime.now(timezone.utc).isoformat(), fase, "iniciada", str(coste)))
        self.cx.commit()

    def finalizar(self, clave, estado, coste=None, respuesta=None, uso=None, request_id=""):
        self.cx.execute("UPDATE solicitudes SET estado=?,coste=?,respuesta=?,uso=?,request_id=? WHERE clave=?",
                        (estado, str(coste) if coste is not None else None, canonico(respuesta) if respuesta is not None else None,
                         canonico(uso) if uso is not None else None, request_id, clave))
        self.cx.commit()

    def resumen(self):
        estados = dict(self.cx.execute("SELECT estado,COUNT(*) FROM solicitudes WHERE sesion=? GROUP BY estado", (self.sesion,)))
        return {"sesion": self.sesion, "modelo": self.modelo, "presupuesto_usd": str(self.limite),
                "coste_o_reserva_usd": str(self.gasto()), "solicitudes_por_estado": estados}


class Modelo:
    def __init__(self, configuracion, registro, ejecutar_api=False):
        self.config = configuracion
        self.registro = registro
        self.ejecutar_api = ejecutar_api
        self.peticiones = []
        self.tarifa = json.loads((RAIZ / "data/tarifa_chat.json").read_text(encoding="utf-8"))
        if configuracion.modelo_chat != self.tarifa["modelo"] or registro.modelo != configuracion.modelo_chat:
            raise ValueError("El único modelo configurado no coincide con la tarifa y sesión registradas.")

    def parametros(self, fase, instrucciones, entrada, contrato, max_salida):
        return {"model": self.config.modelo_chat, "instructions": instrucciones, "input": canonico(entrada),
                "tools": [], "store": False, "reasoning": {"effort": "low"}, "max_output_tokens": max_salida,
                "text": {"format": {"type": "json_schema", "name": fase, "strict": True, "schema": contrato.model_json_schema()}}}

    def reserva(self, parametros):
        # Cada token consume al menos un byte. Se añaden 512 para envoltorios de mensajes.
        # Esta cota evita afirmar un conteo exacto para un modelo no registrado en tiktoken.
        entrada = len(canonico(parametros).encode()) + 512
        if entrada > 200000:
            raise ValueError("El contexto supera el límite conservador de esta aplicación.")
        return (Decimal(entrada) * Decimal(self.tarifa["reserva_entrada_usd_millon"])
                + Decimal(parametros["max_output_tokens"]) * Decimal(self.tarifa["salida_usd_millon"])) / 1000000

    def llamar(self, fase, instrucciones, entrada, contrato, max_salida):
        parametros = self.parametros(fase, instrucciones, entrada, contrato, max_salida)
        clave = "chat:" + digest(parametros)
        self.peticiones.append({"fase": fase, "clave": clave, "parametros": parametros})
        previa = self.registro.existente(clave)
        if previa:
            valor, uso = previa
            return contrato.model_validate(valor), {**uso, "en_cache": True, "coste_nuevo_usd": "0"}
        if not self.ejecutar_api:
            raise ValueError("Esta solicitud no está en caché. Usa --ejecutar-api para autorizar el consumo previsto.")
        self.registro.reservar(clave, fase, self.reserva(parametros))
        try:
            with OpenAI(api_key=self.config.clave, base_url="https://api.openai.com/v1", max_retries=0, timeout=90) as cliente:
                r = cliente.responses.create(**parametros)
        except Exception as error:
            rechazada = isinstance(error, APIStatusError) and 400 <= error.status_code < 500 and error.status_code != 408
            self.registro.finalizar(clave, "rechazada" if rechazada else "ambigua", Decimal(0) if rechazada else None)
            raise
        if not r.usage:
            self.registro.finalizar(clave, "uso_sin_confirmar")
            raise RuntimeError("La API no informó de uso; se conserva la reserva antes de otra solicitud.")
        entrada_tokens, salida_tokens = r.usage.input_tokens, r.usage.output_tokens
        if any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in (entrada_tokens, salida_tokens)):
            self.registro.finalizar(clave, "uso_sin_confirmar")
            raise RuntimeError("Uso de chat inválido; revisar consumo antes de continuar.")
        coste = (Decimal(entrada_tokens) * Decimal(self.tarifa["entrada_usd_millon"])
                 + Decimal(salida_tokens) * Decimal(self.tarifa["salida_usd_millon"])) / 1000000
        uso = {"input_tokens": entrada_tokens, "output_tokens": salida_tokens, "coste_calculado_usd": str(coste),
               "modelo_resuelto": r.model, "fase": fase}
        if r.status != "completed" or not r.output_text:
            self.registro.finalizar(clave, "incompleta_o_rechazo", coste, uso=uso, request_id=r.id)
            raise RuntimeError("El modelo no completó la salida estructurada; se ha registrado su consumo.")
        try:
            respuesta = contrato.model_validate_json(r.output_text)
        except ValueError:
            self.registro.finalizar(clave, "respuesta_invalida", coste, uso=uso, request_id=r.id)
            raise RuntimeError("La respuesta incumple el contrato; no se presenta como respuesta válida.") from None
        self.registro.finalizar(clave, "completada", coste, respuesta.model_dump(), uso, r.id)
        return respuesta, {**uso, "en_cache": False, "coste_nuevo_usd": str(coste)}
