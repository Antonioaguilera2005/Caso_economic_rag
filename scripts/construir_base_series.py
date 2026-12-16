"""Importa y verifica las series del corpus JSON en SQLite; admite la migración CSV."""

import argparse
import csv
import hashlib
import sqlite3
from collections import Counter
from pathlib import Path

try:
    from .base_series import (CARPETA_BD, RUTA_BD, VERSION, TABLAS, DIMENSIONES, POS, actualizar_digest,
                            crear_esquema, crear_indices, exportar_control_csv, validar_conexion)
    from .csv_comun import CAMPOS, numero
    from .construir_csv_maestro import PROCESADOS
    from .descargar_fuentes import huella
    from .preparar_base_documental import verificar_corpus
    from .json_corpus import iterar_registros
except ImportError:
    from base_series import (CARPETA_BD, RUTA_BD, VERSION, TABLAS, DIMENSIONES, POS, actualizar_digest,
                           crear_esquema, crear_indices, exportar_control_csv, validar_conexion)
    from csv_comun import CAMPOS, numero
    from construir_csv_maestro import PROCESADOS
    from descargar_fuentes import huella
    from preparar_base_documental import verificar_corpus
    from json_corpus import iterar_registros


def importar(conexion, corpus, validacion, lote=10000, progreso=False):
    crear_esquema(conexion)
    buffers = {tipo: [] for tipo in TABLAS}
    consultas = {tipo: f"INSERT INTO {tabla} ({','.join(CAMPOS)}) VALUES ({','.join('?' for _ in CAMPOS)})"
                 for tipo, tabla in TABLAS.items()}
    digests = {tipo: hashlib.sha256() for tipo in TABLAS}
    conteos, por_fuente, directas = Counter(), Counter(), {}
    ausencias = 0
    estado = corpus.stat()
    for n, registro in enumerate(iterar_registros(corpus), 1):
        fila = [registro[k] for k in CAMPOS]
        tipo, fid = fila[POS["tipo_registro"]], fila[POS["fuente_id"]]
        conteos[tipo] += 1
        if tipo in TABLAS:
            if tipo == "observacion" and numero(fila[POS["valor"]]) is None:
                raise ValueError("Observación sin número finito.")
            if tipo == "ausencia":
                ausencias += int(fila[POS["cantidad"]])
            actualizar_digest(digests[tipo], fila)
            por_fuente[(fid, tipo)] += 1
            buffers[tipo].append(tuple(v if v != "" else None for v in fila))
            if len(buffers[tipo]) >= lote:
                conexion.executemany(consultas[tipo], buffers[tipo])
                buffers[tipo].clear()
            if tipo in {"observacion", "ausencia", "categoria"} and not fila[POS["serie_id"]]:
                dimensiones = tuple(fila[POS[c]] for c in DIMENSIONES)
                if dimensiones not in directas:
                    clave = hashlib.sha256(repr(dimensiones).encode("utf-8")).hexdigest()
                    directas[dimensiones] = (clave, *dimensiones, fila[POS["registro_id"]],
                                            fila[POS["ubicacion"]], fila[POS["texto"]], fila[POS["notas"]])
        if progreso and n % 1000000 == 0:
            print(f"Ingesta SQLite: {n:,} registros del corpus examinados.", flush=True)
    if (corpus.stat().st_size, corpus.stat().st_mtime_ns) != (estado.st_size, estado.st_mtime_ns):
        raise ValueError("El corpus ha cambiado durante la importación.")
    if sum(conteos.values()) != int(validacion["filas"]):
        raise ValueError("El total leído no coincide con la validación del corpus.")
    for tipo, cantidad in conteos.items():
        if cantidad != int(validacion.get(f"tipo:{tipo}", 0)):
            raise ValueError(f"El número de registros {tipo} no coincide.")
    if ausencias != int(validacion["ausencias_representadas"]):
        raise ValueError("Las ausencias no coinciden con la validación del corpus.")
    for tipo, filas in buffers.items():
        conexion.executemany(consultas[tipo], filas)
    campos = ["clave", *DIMENSIONES, "registro_id", "ubicacion", "texto", "notas"]
    conexion.executemany(f"INSERT INTO series_directas ({','.join(campos)}) VALUES ({','.join('?' for _ in campos)})",
                         directas.values())
    control = {"version": VERSION, "validacion": "pendiente", "sha256_corpus": validacion.get("identidad_registros") or validacion["sha256_csv"],
               "registros_corpus": sum(conteos.values()), "ausencias_representadas": ausencias,
               "series_directas": len(directas), "sqlite_version": sqlite3.sqlite_version,
               "codigo_constructor": huella(Path(__file__)),
               "codigo_contrato": huella(Path(__file__).with_name("base_series.py")),
               **{f"filas:{t}": conteos[t] for t in TABLAS},
               **{f"sha256_filas:{t}": d.hexdigest() for t, d in digests.items()},
               **{f"fuente:{fid}:{tipo}": n for (fid, tipo), n in por_fuente.items()},
               **{f"omitido:{t}": n for t, n in conteos.items() if t not in TABLAS}}
    control["formato_entrada"] = validacion.get("formato", corpus.suffix.removeprefix(".").upper())
    if "sha256_json" in validacion:
        control["sha256_json"] = validacion["sha256_json"]
    conexion.executemany("INSERT INTO control_ingesta VALUES (?,?)", [(k, str(v)) for k, v in control.items()])
    return control


def construir(carpeta=CARPETA_BD):
    corpus, validacion = verificar_corpus()
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / RUTA_BD.name
    temporal = carpeta / (RUTA_BD.name + ".part")
    if temporal.exists():
        raise ValueError(f"Existe una construcción incompleta: {temporal}. Revísala antes de repetir.")
    conexion = sqlite3.connect(temporal)
    try:
        # La base temporal está aislada. Las referencias se comprueban antes de publicarla.
        conexion.execute("PRAGMA foreign_keys=OFF")
        conexion.execute("PRAGMA journal_mode=DELETE")
        conexion.execute("PRAGMA synchronous=NORMAL")
        conexion.execute("PRAGMA cache_size=-65536")
        conexion.execute("PRAGMA temp_store=FILE")
        control = importar(conexion, corpus, validacion, progreso=True)
        conexion.commit()
        print("Creando índices de consulta...", flush=True)
        crear_indices(conexion)
        conexion.commit()
        print("Verificando integridad, referencias y todos los registros persistidos...", flush=True)
        total = validar_conexion(conexion, progreso=True)
        conexion.execute("UPDATE control_ingesta SET valor='correcto' WHERE campo='validacion'")
        conexion.commit()
    finally:
        conexion.close()
    temporal.replace(destino)
    control["validacion"] = "correcto"
    control["bytes_bd"] = destino.stat().st_size
    exportar_control_csv(carpeta / "control_series_sqlite.csv", control)
    exportar_control_csv(carpeta / "validacion_series_sqlite.csv", {"resultado": "correcto",
                         "sha256_corpus": control["sha256_corpus"], **total})
    print(f"Base publicada: {destino}; {total['observacion']:,} observaciones verificadas.", flush=True)
    return control


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    csv.field_size_limit(2**31 - 1)
    construir()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
