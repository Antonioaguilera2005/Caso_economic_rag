"""Relee el CSV completo y verifica estructura, referencias, números y conteos."""

import argparse
import csv
from collections import Counter
from pathlib import Path

try:
    from .csv_comun import CAMPOS, numero, ordinal_periodo
    from .construir_csv_maestro import PROCESADOS, guardar_control, leer_control
    from .descargar_fuentes import huella
except ImportError:
    from csv_comun import CAMPOS, numero, ordinal_periodo
    from construir_csv_maestro import PROCESADOS, guardar_control, leer_control
    from descargar_fuentes import huella


def cantidad_periodos(texto):
    total = 0
    for grupo in texto.split("|"):
        if ".." not in grupo:
            if not grupo:
                raise ValueError("Periodo de ausencia vacío")
            total += 1
            continue
        principio, fin = grupo.split("..", 1)
        a, b = ordinal_periodo(principio), ordinal_periodo(fin)
        if a is None or b is None or b < a:
            raise ValueError("Rango temporal de ausencia inválido")
        total += b - a + 1
    return total


def revisar(ruta, progreso=False, muestra=None):
    total = Counter()
    fuentes, series = set(), set()
    secuencia = Counter()
    ultima_fuente = None
    ejemplos, ejemplos_por_tipo = [], Counter()
    with ruta.open(encoding="utf-8-sig", newline="", buffering=1024 * 1024) as archivo:
        lector = csv.reader(archivo, delimiter=";")
        if next(lector) != CAMPOS:
            raise ValueError("Cabecera diferente del contrato CSV")
        pos = {nombre: i for i, nombre in enumerate(CAMPOS)}
        for n, fila in enumerate(lector, 1):
            if len(fila) != len(CAMPOS):
                raise ValueError(f"Registro {n}: columnas incoherentes")
            fid, tipo, rid = (fila[pos[campo]] for campo in ("fuente_id", "tipo_registro", "registro_id"))
            if tipo == "fuente":
                if fid in fuentes or rid != f"fuente:{fid}":
                    raise ValueError("Fuente duplicada o mal identificada")
                fuentes.add(fid)
            else:
                if fid not in fuentes:
                    raise ValueError("Registro sin fuente definida en el CSV")
                secuencia[fid] += 1
                if rid != f"{fid}:{secuencia[fid]}":
                    raise ValueError(f"{fid}: ID repetido, perdido o fuera de orden")
                if fid != ultima_fuente:
                    series.clear()
                    ultima_fuente = fid
                sid = fila[pos["serie_id"]]
                if tipo == "serie":
                    if not sid or sid in series:
                        raise ValueError("Serie duplicada o sin identificador")
                    series.add(sid)
                elif sid and sid not in series:
                    raise ValueError(f"{fid}: referencia a serie inexistente: {sid}")
            if tipo == "observacion":
                if numero(fila[pos["valor"]]) is None or not fila[pos["periodo"]]:
                    raise ValueError("Observación sin número finito o sin periodo")
                total["observaciones"] += 1
            if tipo == "ausencia":
                cantidad = int(fila[pos["cantidad"]])
                if fila[pos["valor"]] or cantidad != cantidad_periodos(fila[pos["periodo"]]):
                    raise ValueError("Ausencia que contiene un valor o un conteo incorrecto")
                total["ausencias_representadas"] += cantidad
            if tipo == "vista_auxiliar" and fid == "ILO_PARO_ES" and fila[pos["referencia"]] != "ILO_PARO":
                raise ValueError("Vista OIT en español sin identificación de duplicado")
            total["filas"] += 1
            total[f"tipo:{tipo}"] += 1
            if muestra is not None:
                calidad = fila[pos["estado_calidad"]]
                revision = calidad.startswith(("revisar", "sin_texto", "error"))
                clave = (fid, tipo, revision)
                if tipo == "fuente" or ejemplos_por_tipo[clave] < 2:
                    ejemplos.append(fila)
                    ejemplos_por_tipo[clave] += 1
            if progreso and n % 1000000 == 0:
                print(f"CSV: {n:,} registros releídos y comprobados.", flush=True)
    total["fuentes"] = len(fuentes)
    total["archivos_con_datos"] = len(secuencia)
    if muestra is not None:
        temporal = muestra.with_suffix(".csv.part")
        with temporal.open("w", encoding="utf-8-sig", newline="") as archivo:
            escritor = csv.writer(archivo, delimiter=";", lineterminator="\n")
            escritor.writerow(CAMPOS)
            escritor.writerows(ejemplos)
        temporal.replace(muestra)
    return total


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    csv.field_size_limit(2 ** 31 - 1)
    ruta = PROCESADOS / "corpus_maestro.csv"
    control = leer_control(PROCESADOS / "control_csv_maestro.csv")
    if huella(ruta) != control["sha256_csv"]:
        raise ValueError("La huella del CSV no coincide con su registro de construcción")
    muestra = PROCESADOS / "muestra_corpus_maestro.csv"
    total = revisar(ruta, progreso=True, muestra=muestra)
    comprobar = {
        "filas": "filas_incluyendo_fuentes", "fuentes": "fuentes_catalogadas", "archivos_con_datos": "archivos_convertidos",
        "observaciones": "contador:observacion", "ausencias_representadas": "contador:valores_ausentes",
    }
    for campo, esperado in comprobar.items():
        if total[campo] != int(control[esperado]):
            raise ValueError(f"No coincide el conteo {campo}")
    guardar_control(PROCESADOS / "validacion_csv_maestro.csv", {"sha256_csv": control["sha256_csv"], "sha256_muestra": huella(muestra), "resultado": "correcto", **total})
    print(f"Validación completa: {total['filas']:,} registros; {total['observaciones']:,} observaciones; {total['fuentes']} fuentes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
