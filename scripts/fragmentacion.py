"""Fragmentación literal por párrafos y frases, con límites medidos en tokens."""

import bisect
import hashlib
import os
import re
from dataclasses import dataclass

import tiktoken

try:
    from .construir_csv_maestro import PROCESADOS
except ImportError:
    from construir_csv_maestro import PROCESADOS

VERSION = "1"
MODELO_EMBEDDINGS = "text-embedding-3-large"
CAMPOS_FRAGMENTOS = (
    "fragmento_id,grupo_id,fuente_id,titulo,institucion,idioma,url_origen,"
    "fecha_descarga,sha256_origen,seccion,ubicacion_inicial,ubicacion_final,"
    "inicio_grupo,fin_grupo,tokens,tokens_solapados,tokenizador,sha256_texto,"
    "estado_calidad,texto"
).split(",")
CAMPOS_PROCEDENCIA = (
    "fragmento_id,registro_id,fuente_id,ubicacion,inicio_fragmento,"
    "fin_fragmento,inicio_registro,fin_registro"
).split(",")
CAMPOS_REVISION = (
    "registro_id,fuente_id,tipo_registro,ubicacion,estado_calidad,motivo,"
    "titulo,url_origen,sha256_origen,texto"
).split(",")
ENCABEZADOS = {f"h{i}" for i in range(1, 7)}


def sha_texto(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def tokenizador():
    # La primera ejecución descarga el vocabulario público; las posteriores son locales.
    os.environ.setdefault("TIKTOKEN_CACHE_DIR", str(PROCESADOS / "tokenizers"))
    return tiktoken.encoding_for_model(MODELO_EMBEDDINGS)


@dataclass(frozen=True)
class Configuracion:
    max_tokens: int = 600
    solapamiento: int = 80

    def __post_init__(self):
        if self.max_tokens < 16 or not 0 <= self.solapamiento < self.max_tokens // 2:
            raise ValueError("El máximo debe ser >=16 y el solapamiento menor que su mitad.")


@dataclass
class Grupo:
    filas: list

    @property
    def fuente_id(self):
        return self.filas[0]["fuente_id"]

    @property
    def seccion(self):
        return self.filas[0]["referencia"]

    @property
    def texto(self):
        return "\n\n".join(f["texto"] for f in self.filas)

    @property
    def identificador(self):
        material = "\0".join([self.fuente_id, *(f["registro_id"] for f in self.filas), self.texto])
        return "g:" + sha_texto(material)

    def segmentos(self):
        inicio = 0
        for fila in self.filas:
            fin = inicio + len(fila["texto"])
            yield inicio, fin, fila
            inicio = fin + 2


def motivo_revision(fila):
    tipo, calidad = fila["tipo_registro"], fila["estado_calidad"]
    if tipo != "texto":
        return {"figura": "figura_sin_transcripcion_validada", "tabla_documental": "tabla_pendiente_de_estructura",
                "incidencia": "incidencia_de_extraccion"}.get(tipo, "tipo_no_documental")
    if calidad != "texto_extraido":
        return "calidad_pendiente_de_revision"
    if not fila["texto"].strip():
        return "texto_vacio"
    return ""


def agrupar(filas, fuentes, registrar_revision):
    """No cruza fuentes, páginas PDF, secciones de texto ni registros rechazados."""
    pendientes = []
    for fila in filas:
        if fila["tipo_registro"] == "fuente":
            if pendientes:
                yield Grupo(pendientes)
                pendientes = []
            fid = fila["fuente_id"]
            if fid in fuentes:
                raise ValueError(f"Fuente duplicada: {fid}")
            fuentes[fid] = fila
            continue
        fid = fila["fuente_id"]
        fuente = fuentes.get(fid)
        if not fuente or not fuente["sha256_origen"] or not fuente["url_origen"]:
            raise ValueError(f"Registro sin procedencia descargada: {fila['registro_id']}")
        motivo = motivo_revision(fila)
        if motivo:
            if pendientes:
                yield Grupo(pendientes)
                pendientes = []
            registrar_revision(fila, motivo)
            continue
        agrupable = (fila["ubicacion"].startswith("bloque ") and fila["atributo"] != "pagina_pdf") or fila["atributo"] == "parrafo_txt"
        if not agrupable:
            if pendientes:
                yield Grupo(pendientes)
                pendientes = []
            yield Grupo([fila])
            continue
        if pendientes and (pendientes[0]["fuente_id"] != fid
                            or pendientes[0]["referencia"] != fila["referencia"]
                            or fila["atributo"] in ENCABEZADOS):
            yield Grupo(pendientes)
            pendientes = []
        pendientes.append(fila)
    if pendientes:
        yield Grupo(pendientes)


def _prefijo(texto, inicio, limite, enc):
    resto = texto[inicio:]
    ids = enc.encode_ordinary(resto)
    if len(ids) <= limite:
        return len(texto)
    # Los tokens pueden partir los bytes UTF-8 de un carácter. El corte final es
    # siempre una posición del texto original, nunca decode(..., errors='replace').
    prefijo = enc.decode_bytes(ids[:limite]).decode("utf-8", errors="ignore")
    fin = inicio + len(prefijo)
    while fin > inicio and len(enc.encode_ordinary(texto[inicio:fin])) > limite:
        fin -= 1
    if fin <= inicio:
        raise ValueError("El límite no permite conservar un carácter Unicode completo.")
    return fin


def dividir(texto, enc, config=Configuracion()):
    """Devuelve rangos exactos [inicio, fin), sin perder texto ni añadir palabras."""
    if not texto.strip():
        return
    limites = [
        [m.end() for m in re.finditer(r"\n[ \t]*\n+", texto)],
        [m.end() for m in re.finditer(r"[.!?。！？][\"'»”)]*\s+", texto)],
        [m.end() for m in re.finditer(r"\s+", texto)],
    ]
    inicio = anterior_fin = 0
    while inicio < len(texto):
        tope = _prefijo(texto, inicio, config.max_tokens, enc)
        fin = tope
        if tope != len(texto):
            minimo = max(anterior_fin + 1, inicio + (tope - inicio) // 2)
            for fronteras in limites:
                i = bisect.bisect_right(fronteras, tope) - 1
                if i >= 0 and fronteras[i] >= minimo:
                    fin = fronteras[i]
                    break
        if fin <= anterior_fin:
            raise ValueError("Fragmentación sin avance.")
        contenido = texto[inicio:fin]
        cantidad = len(enc.encode_ordinary(contenido))
        repetidos = len(enc.encode_ordinary(texto[inicio:anterior_fin])) if inicio < anterior_fin else 0
        if cantidad > config.max_tokens or repetidos > config.solapamiento:
            raise ValueError("La fragmentación excede su configuración.")
        yield inicio, fin, cantidad, repetidos
        if fin == len(texto):
            break
        nuevo_inicio = fin
        if config.solapamiento:
            ids = enc.encode_ordinary(contenido)
            cola = enc.decode_bytes(ids[-config.solapamiento:]).decode("utf-8", errors="ignore")
            candidato = fin - len(cola)
            # Comenzar en una palabra completa siempre que sea posible.
            frontera = re.search(r"\s+(?=\S)", texto[candidato:fin])
            if frontera:
                candidato += frontera.end()
            while candidato < fin and len(enc.encode_ordinary(texto[candidato:fin])) > config.solapamiento:
                candidato += 1
            if candidato > inicio:
                nuevo_inicio = candidato
        anterior_fin, inicio = fin, nuevo_inicio


def procedencia(grupo, fragmento_id, inicio, fin):
    for a, b, fila in grupo.segmentos():
        izquierda, derecha = max(a, inicio), min(b, fin)
        if izquierda < derecha:
            yield {"fragmento_id": fragmento_id, "registro_id": fila["registro_id"],
                   "fuente_id": fila["fuente_id"], "ubicacion": fila["ubicacion"],
                   "inicio_fragmento": izquierda - inicio, "fin_fragmento": derecha - inicio,
                   "inicio_registro": izquierda - a, "fin_registro": derecha - a}


def crear_fragmento(grupo, fuente, inicio, fin, tokens, repetidos, enc):
    texto = grupo.texto[inicio:fin]
    digest = sha_texto(texto)
    material = "\0".join((VERSION, fuente["sha256_origen"], grupo.identificador, str(inicio), str(fin), digest))
    fid = "f:" + sha_texto(material)
    origen = list(procedencia(grupo, fid, inicio, fin))
    return {"fragmento_id": fid, "grupo_id": grupo.identificador,
            **{k: fuente[k] for k in ("fuente_id", "titulo", "institucion", "idioma", "url_origen", "fecha_descarga", "sha256_origen")},
            "seccion": grupo.seccion, "ubicacion_inicial": origen[0]["ubicacion"],
            "ubicacion_final": origen[-1]["ubicacion"], "inicio_grupo": inicio, "fin_grupo": fin,
            "tokens": tokens, "tokens_solapados": repetidos, "tokenizador": enc.name,
            "sha256_texto": digest, "estado_calidad": "candidato_textual", "texto": texto}, origen


def fila_revision(fila, fuente, motivo):
    return {**{k: fila[k] for k in ("registro_id", "fuente_id", "tipo_registro", "ubicacion", "estado_calidad", "texto")},
            **{k: fuente[k] for k in ("titulo", "url_origen", "sha256_origen")}, "motivo": motivo}
