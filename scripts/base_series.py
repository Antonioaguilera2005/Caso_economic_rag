"""Contrato de persistencia de series: cifras decimales como texto y procedencia íntegra."""

import csv
import hashlib
import json
import sqlite3
from collections import Counter
from pathlib import Path

try:
    from .csv_comun import CAMPOS
    from .construir_csv_maestro import RAIZ
except ImportError:
    from csv_comun import CAMPOS
    from construir_csv_maestro import RAIZ

CARPETA_BD = RAIZ / "data/databases"
RUTA_BD = CARPETA_BD / "series_economicas.sqlite"
VERSION = "1"
TABLAS = {"fuente": "fuentes", "serie": "series", "metadato": "metadatos",
          "observacion": "observaciones", "ausencia": "ausencias", "categoria": "categorias"}
DIMENSIONES = ("fuente_id", "indicador_codigo", "indicador_nombre", "territorio_codigo", "territorio_nombre",
               "frecuencia", "unidad", "anio_base", "sexo", "edad", "fuente_estadistica")
POS = {c: i for i, c in enumerate(CAMPOS)}


def actualizar_digest(digest, fila):
    # Serialización sin ambigüedad, incluidos saltos de línea, NULL/vacío y separadores.
    digest.update(json.dumps([v if v is not None else "" for v in fila], ensure_ascii=False,
                             separators=(",", ":")).encode("utf-8") + b"\n")


def crear_esquema(conexion):
    for tipo, tabla in TABLAS.items():
        definiciones = [f'"{c}" TEXT' + (" NOT NULL" if c in {"registro_id", "tipo_registro", "fuente_id"} else "")
                        for c in CAMPOS]
        definiciones.extend(["PRIMARY KEY(registro_id)", f"CHECK(tipo_registro='{tipo}')"])
        if tipo == "fuente":
            definiciones.append("UNIQUE(fuente_id)")
        else:
            definiciones.append("FOREIGN KEY(fuente_id) REFERENCES fuentes(fuente_id)")
        if tipo == "serie":
            definiciones.extend(["UNIQUE(fuente_id,serie_id)", "CHECK(serie_id IS NOT NULL)"])
        elif tipo != "fuente":
            definiciones.append("FOREIGN KEY(fuente_id,serie_id) REFERENCES series(fuente_id,serie_id)")
        if tipo == "observacion":
            definiciones.append("CHECK(valor IS NOT NULL AND periodo IS NOT NULL)")
        if tipo == "ausencia":
            definiciones.append("CHECK(valor IS NULL AND CAST(cantidad AS INTEGER)>0)")
        conexion.execute(f"CREATE TABLE {tabla} ({','.join(definiciones)})")
    conexion.execute("CREATE TABLE control_ingesta(campo TEXT PRIMARY KEY, valor TEXT NOT NULL)")
    campos = ",".join(f'"{c}" TEXT' for c in DIMENSIONES)
    conexion.execute(f"CREATE TABLE series_directas(clave TEXT PRIMARY KEY, {campos}, registro_id TEXT NOT NULL, "
                     "ubicacion TEXT, texto TEXT, notas TEXT, FOREIGN KEY(fuente_id) REFERENCES fuentes(fuente_id))")


def crear_indices(conexion):
    for tabla in ("observaciones", "ausencias"):
        conexion.execute(f"CREATE INDEX idx_{tabla}_dim ON {tabla}(fuente_id,indicador_codigo,territorio_codigo,periodo)")
        conexion.execute(f"CREATE INDEX idx_{tabla}_serie ON {tabla}(fuente_id,serie_id,periodo)")
    conexion.execute("CREATE INDEX idx_series_busqueda ON series(fuente_id,indicador_codigo,territorio_codigo)")
    conexion.execute("CREATE INDEX idx_directas_busqueda ON series_directas(fuente_id,indicador_codigo,territorio_codigo)")
    conexion.execute("CREATE INDEX idx_metadatos_clave ON metadatos(fuente_id,atributo,indicador_codigo,territorio_codigo,periodo)")
    campos = ",".join(DIMENSIONES)
    conexion.execute(f"CREATE VIEW catalogo_series AS SELECT {campos},serie_id,registro_id,ubicacion,texto,notas,0 AS derivada "
                     f"FROM series UNION ALL SELECT {campos},NULL AS serie_id,registro_id,ubicacion,texto,notas,1 AS derivada "
                     "FROM series_directas")
    conexion.execute("ANALYZE")


def conectar_lectura(ruta=RUTA_BD):
    conexion = sqlite3.connect(Path(ruta).resolve().as_uri() + "?mode=ro", uri=True)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA query_only=ON")
    control = dict(conexion.execute("SELECT campo,valor FROM control_ingesta"))
    if control.get("version") != VERSION or control.get("validacion") != "correcto":
        conexion.close()
        raise ValueError("La base no tiene una ingesta completa y validada.")
    return conexion


def validar_conexion(conexion, progreso=False):
    control = dict(conexion.execute("SELECT campo,valor FROM control_ingesta"))
    if conexion.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("SQLite informa de errores de integridad.")
    if conexion.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("Hay referencias a fuentes o series inexistentes.")
    total, por_fuente = Counter(), Counter()
    for tipo, tabla in TABLAS.items():
        digest = hashlib.sha256()
        lector = conexion.execute(f"SELECT {','.join(CAMPOS)} FROM {tabla} ORDER BY rowid")
        for n, fila in enumerate(lector, 1):
            actualizar_digest(digest, fila)
            total[tipo] += 1
            por_fuente[(fila[POS["fuente_id"]], tipo)] += 1
            if tipo == "ausencia":
                total["ausencias_representadas"] += int(fila[POS["cantidad"]])
            if progreso and n % 2000000 == 0:
                print(f"Verificación SQLite: {tabla}, {n:,} registros.", flush=True)
        if digest.hexdigest() != control[f"sha256_filas:{tipo}"] or total[tipo] != int(control[f"filas:{tipo}"]):
            raise ValueError(f"El contenido persistido no coincide con el CSV: {tabla}")
    if total["ausencias_representadas"] != int(control["ausencias_representadas"]):
        raise ValueError("Conteo incorrecto de ausencias representadas.")
    for (fid, tipo), n in por_fuente.items():
        if n != int(control[f"fuente:{fid}:{tipo}"]):
            raise ValueError(f"Conteo incorrecto de {fid}/{tipo}")
    total["series_directas"] = conexion.execute("SELECT COUNT(*) FROM series_directas").fetchone()[0]
    if total["series_directas"] != int(control["series_directas"]):
        raise ValueError("El catálogo de series directas está incompleto.")
    return dict(total)


def exportar_control_csv(ruta, datos):
    temporal = ruta.with_suffix(ruta.suffix + ".part")
    with temporal.open("w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=";", lineterminator="\n")
        escritor.writerow(["campo", "valor"])
        escritor.writerows(datos.items())
    temporal.replace(ruta)
