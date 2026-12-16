"""Índice FTS5 de documentos y descripciones. Devuelve candidatos citables, no respuestas."""

import csv
import hashlib
import json
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

try:
    from .construir_csv_maestro import RAIZ, PROCESADOS, leer_control
    from .descargar_fuentes import huella
except ImportError:
    from construir_csv_maestro import RAIZ, PROCESADOS, leer_control
    from descargar_fuentes import huella

RUTA_INDICE = RAIZ / "data/indexes/busqueda_local.sqlite"
GLOSARIO = RAIZ / "data/glosario_busqueda.json"
REVISION_CALIDAD = RAIZ / "data/revision_calidad_documental.json"
VERSION = "1"
PARADAS = set("a al algo ante como con cual cuales cuando de del desde donde dos el ella ellas ellos en entre era es esa ese eso esta estas este esto estos fue ha han hasta hay he la las le les lo los mas me mi mis mucho muy no nos o os otra otras otro otros para pero por porque que quien se segun ser si sin sobre son su sus te tener tiene tienen todo todos tu tus un una unas uno unos y ya the a an and are as at be been by did do does during for from has have how in into is it its of on or that their them there these they this those to was were what when where which who why will with would can could".split())


def normalizar(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto.casefold()) if not unicodedata.combining(c))


def expresion_consulta(pregunta, glosario=None):
    if not isinstance(pregunta, str) or not pregunta.strip() or len(pregunta) > 4000:
        raise ValueError("La consulta debe tener entre 1 y 4.000 caracteres.")
    if glosario is None:
        glosario = json.loads(GLOSARIO.read_text(encoding="utf-8"))["grupos"]
    palabras = list(dict.fromkeys(re.findall(r"[^\W_]+(?:[._-][^\W_]+)*", normalizar(pregunta))))
    palabras = [p for p in palabras if p not in PARADAS][:24]
    if not palabras:
        raise ValueError("La consulta no contiene términos de búsqueda.")
    grupos = []
    for p in palabras:
        equivalentes = {p}
        for g in glosario:
            if p in g:
                equivalentes.update(g)
        # Cada término va entre comillas: nunca se acepta SQL ni sintaxis FTS del usuario.
        grupos.append("(" + " OR ".join('"' + x.replace('"', '""') + '"' for x in sorted(equivalentes)) + ")")
    # Las expresiones compuestas se expanden como frases completas. «Patrón» o
    # «tipo» aislados no se convierten en patrón oro o tipos de cambio.
    consulta_normalizada = normalizar(pregunta)
    for grupo in glosario:
        frases = [x for x in grupo if " " in x]
        if any(re.search(r"(?<!\w)" + re.escape(x) + r"(?!\w)", consulta_normalizada) for x in frases):
            grupos.append("(" + " OR ".join('"' + x.replace('"', '""') + '"' for x in sorted(grupo)) + ")")
    return " OR ".join(dict.fromkeys(grupos))


def leer_csv(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        yield from csv.DictReader(archivo, delimiter=";")


def entradas_documentales(fragmentos, procedencia):
    excluidos = {r["fragmento_id"]: r for r in json.loads(REVISION_CALIDAD.read_text(encoding="utf-8"))["excluir"]} if REVISION_CALIDAD.exists() else {}
    relaciones = defaultdict(list)
    for r in leer_csv(procedencia):
        relaciones[r["fragmento_id"]].append(r["registro_id"])
    for f in leer_csv(fragmentos):
        if f["fragmento_id"] in excluidos:
            if excluidos[f["fragmento_id"]]["sha256_texto"] != f["sha256_texto"]:
                raise ValueError("La revisión de OCR pertenece a otra versión del fragmento.")
            continue
        if f["estado_calidad"] != "candidato_textual" or hashlib.sha256(f["texto"].encode()).hexdigest() != f["sha256_texto"]:
            raise ValueError("Fragmento no admitido o texto alterado.")
        if not relaciones[f["fragmento_id"]]:
            raise ValueError("Fragmento sin registros de procedencia.")
        yield {"tipo": "documental", "titulo": f["titulo"], "claves": f["seccion"], "texto": f["texto"],
               "referencia": {k: f[k] for k in ("fragmento_id", "fuente_id", "titulo", "url_origen", "fecha_descarga", "sha256_origen", "ubicacion_inicial", "ubicacion_final")}
               | {"registro_ids": sorted(set(relaciones[f["fragmento_id"]])),
                  **{k: f[k] for k in ("grupo_id", "inicio_grupo", "fin_grupo", "seccion", "idioma")}}}


def entradas_catalogo(ruta):
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    for f in datos["fichas"]:
        # Conservados en el catálogo, pero no se ofrecen como datos recuperables: incluyen notas de pie de Excel.
        if f["estado_cobertura"] == "solo_catalogo_sin_valores":
            continue
        yield {"tipo": "datos", "titulo": " / ".join(f["nombres_originales"]) or f["indicador_codigo"],
               "claves": f"{f['indicador_codigo']} {f['titulo_fuente']} {f['unidad']}", "texto": f["texto"],
               "referencia": {k: f[k] for k in ("ficha_id", "fuente_id", "indicador_codigo", "url_origen", "fecha_descarga", "sha256_origen", "filtros_a_concretar", "estado_cobertura")}
               | {"registro_ids": f["referencias_catalogo_ejemplo"],
                  "uso": "Descripción del catálogo; recuperar valores mediante consulta_series, no extraer una cifra de esta ficha."}}


def crear_indice(conexion, entradas, control):
    conexion.executescript("""
        CREATE TABLE documentos(rowid INTEGER PRIMARY KEY,documento_id TEXT NOT NULL UNIQUE,
          tipo TEXT NOT NULL,titulo TEXT NOT NULL,claves TEXT NOT NULL,texto TEXT NOT NULL,referencias_json TEXT NOT NULL);
        CREATE VIRTUAL TABLE busqueda USING fts5(titulo,claves,texto,content='documentos',content_rowid='rowid',tokenize='unicode61 remove_diacritics 2');
        CREATE TABLE control(campo TEXT PRIMARY KEY,valor TEXT NOT NULL);
    """)
    agrupadas = {}
    for e in entradas:
        clave = e["tipo"] + ":" + hashlib.sha256(e["texto"].encode()).hexdigest()
        if clave in agrupadas:
            agrupadas[clave]["referencias"].append(e["referencia"])
        else:
            agrupadas[clave] = {**e, "referencias": [e["referencia"]]}
    for clave, e in agrupadas.items():
        # Títulos/ubicaciones de las copias se mantienen en las referencias, sin multiplicar vecinos idénticos.
        conexion.execute("INSERT INTO documentos(documento_id,tipo,titulo,claves,texto,referencias_json) VALUES(?,?,?,?,?,?)",
            (clave, e["tipo"], e["titulo"], e["claves"], e["texto"], json.dumps(e["referencias"], ensure_ascii=False)))
    conexion.execute("INSERT INTO busqueda(busqueda) VALUES('rebuild')")
    conexion.execute("INSERT INTO busqueda(busqueda,rank) VALUES('integrity-check',1)")
    if conexion.execute("PRAGMA quick_check").fetchone()[0] != "ok":
        raise ValueError("Índice SQLite no íntegro.")
    conteos = dict(Counter(e["tipo"] for e in agrupadas.values()))
    final = {**control, "version": VERSION, "documentos": len(agrupadas), "por_tipo": conteos,
             "referencias": sum(len(e["referencias"]) for e in agrupadas.values()), "api_utilizada": False}
    conexion.executemany("INSERT INTO control VALUES(?,?)", [(k, json.dumps(v, ensure_ascii=False)) for k, v in final.items()])
    conexion.commit()
    return final


def construir(ruta=RUTA_INDICE):
    fragmentos = PROCESADOS / "fragmentos_documentales.csv"
    procedencia = PROCESADOS / "fragmentos_procedencia.csv"
    catalogo = PROCESADOS / "catalogo_datos_textual.json"
    control_fragmentos = leer_control(PROCESADOS / "control_fragmentos.csv")
    control_catalogo = json.loads((PROCESADOS / "control_catalogo_textual.json").read_text(encoding="utf-8"))
    hashes = {p.name: huella(p) for p in (fragmentos, procedencia, catalogo, PROCESADOS / "metadatos_enriquecidos.json", GLOSARIO)}
    if hashes[fragmentos.name] != control_fragmentos["sha256:fragmentos_documentales.csv"] or hashes[procedencia.name] != control_fragmentos["sha256:fragmentos_procedencia.csv"]:
        raise ValueError("Los fragmentos cambiaron tras validarse.")
    if hashes[catalogo.name] != control_catalogo["sha256_json"]:
        raise ValueError("El catálogo cambió tras validarse.")
    cat = json.loads(catalogo.read_text(encoding="utf-8"))
    if cat["identidad_registros"] != control_fragmentos["sha256_corpus"] or cat.get("sha256_metadatos_complementarios") != hashes["metadatos_enriquecidos.json"]:
        raise ValueError("Los derivados no pertenecen a la misma versión. Regenerar el catálogo y/o los fragmentos.")
    del cat
    from itertools import chain
    try:
        from .ampliar_fuentes_documentales import entradas_ampliacion, SALIDA
    except ImportError:
        from ampliar_fuentes_documentales import entradas_ampliacion, SALIDA
    suplementarias = []
    if SALIDA.exists():
        validacion = json.loads((PROCESADOS / "control_ampliacion_documental.json").read_text(encoding="utf-8"))
        if validacion.get("resultado") != "correcto" or huella(SALIDA) != validacion["sha256"]:
            raise ValueError("La ampliación documental cambió tras su validación.")
        suplementarias = list(entradas_ampliacion())
        hashes[SALIDA.name] = huella(SALIDA)
    if REVISION_CALIDAD.exists():
        hashes[REVISION_CALIDAD.name] = huella(REVISION_CALIDAD)
    try:
        from .transcripciones_revisadas import RUTA as ruta_revisiones, entradas as entradas_revisadas
    except ImportError:
        from transcripciones_revisadas import RUTA as ruta_revisiones, entradas as entradas_revisadas
    if ruta_revisiones.exists():
        suplementarias.extend(entradas_revisadas())
        hashes[ruta_revisiones.name] = huella(ruta_revisiones)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(".sqlite.part")
    # Un archivo temporal anterior se reemplaza; el índice publicado se conserva hasta completar la nueva ingesta.
    if temporal.exists():
        temporal.unlink()
    with closing(sqlite3.connect(temporal)) as c:
        control = crear_indice(c, chain(entradas_documentales(fragmentos, procedencia), entradas_catalogo(catalogo), suplementarias),
                              {"huellas_entradas": hashes, "identidad_registros": control_fragmentos["sha256_corpus"]})
    temporal.replace(ruta)
    return control


def conectar(ruta=RUTA_INDICE):
    conexion = sqlite3.connect(ruta.resolve().as_uri() + "?mode=ro", uri=True)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA query_only=ON")
    try:
        if json.loads(conexion.execute("SELECT valor FROM control WHERE campo='version'").fetchone()[0]) != VERSION:
            raise ValueError("Índice incompatible; reconstruirlo.")
    except Exception:
        conexion.close()
        raise
    return conexion


def buscar(conexion, pregunta, limite=5, tipo="todos"):
    if tipo not in {"todos", "documental", "datos"} or not 1 <= limite <= 100:
        raise ValueError("Tipo de búsqueda o límite inválido.")
    expresion = expresion_consulta(pregunta)
    sql = """SELECT d.*,bm25(busqueda,3.0,2.0,1.0) AS puntuacion
        FROM busqueda JOIN documentos d ON d.rowid=busqueda.rowid
        WHERE busqueda MATCH ?"""
    params = [expresion]
    if tipo != "todos":
        sql += " AND d.tipo=?"
        params.append(tipo)
    sql += " ORDER BY puntuacion,d.documento_id LIMIT ?"
    filas = conexion.execute(sql, [*params, limite])
    return {"pregunta": pregunta, "estado": "candidatos_requieren_verificacion", "api_utilizada": False,
            "metodo": "FTS5 BM25 con expansión léxica es/en; la puntuación no es confianza ni prueba de respuesta",
            "expresion_busqueda": expresion, "resultados": [{"documento_id": r["documento_id"], "tipo": r["tipo"],
                "titulo": r["titulo"], "puntuacion_bm25": r["puntuacion"], "texto": r["texto"],
                "referencias": json.loads(r["referencias_json"])} for r in filas]}
