"""Extrae la parte documental del corpus JSON validado; admite el CSV de migración."""

import argparse
import csv
from collections import Counter

try:
    from .csv_comun import CAMPOS
    from .construir_csv_maestro import PROCESADOS, guardar_control, leer_control
    from .descargar_fuentes import huella
    from .json_corpus import iterar_registros, verificar_json_maestro
except ImportError:
    from csv_comun import CAMPOS
    from construir_csv_maestro import PROCESADOS, guardar_control, leer_control
    from descargar_fuentes import huella
    from json_corpus import iterar_registros, verificar_json_maestro

TIPOS_DOCUMENTALES = {"fuente", "texto", "tabla_documental", "figura", "incidencia"}


def verificar_corpus(carpeta=PROCESADOS):
    if (carpeta / "corpus_maestro.json").exists():
        return verificar_json_maestro(carpeta)
    corpus = carpeta / "corpus_maestro.csv"
    construccion = leer_control(carpeta / "control_csv_maestro.csv")
    validacion = leer_control(carpeta / "validacion_csv_maestro.csv")
    if not construccion or validacion.get("resultado") != "correcto":
        raise ValueError("Es necesario validar primero el CSV maestro completo.")
    if (validacion["sha256_csv"] != construccion["sha256_csv"]
            or corpus.stat().st_size != int(construccion["bytes"])
            or huella(corpus) != construccion["sha256_csv"]):
        raise ValueError("El CSV maestro ha cambiado desde su validación.")
    return corpus, {**validacion, "formato": "CSV", "identidad_registros": validacion["sha256_csv"]}


def preparar(carpeta=PROCESADOS, sin_cache=False):
    corpus, validacion = verificar_corpus(carpeta)
    destino = carpeta / "base_documental.csv"
    control = leer_control(carpeta / "control_base_documental.csv")
    identidad = validacion["identidad_registros"]
    if (not sin_cache and control.get("version") == "1"
            and control.get("sha256_corpus") == identidad
            and destino.exists() and huella(destino) == control.get("sha256_base")):
        print("Base documental verificada; se reutiliza la extracción.", flush=True)
        control.update(formato_corpus=validacion["formato"], archivo_corpus=corpus.name)
        if "sha256_json" in validacion:
            control["sha256_json"] = validacion["sha256_json"]
        guardar_control(carpeta / "control_base_documental.csv", control)
        return control
    temporal = destino.with_suffix(".csv.part")
    estado_inicial = corpus.stat()
    total, seleccion = Counter(), Counter()
    with temporal.open("w", encoding="utf-8-sig", newline="") as salida:
        escritor = csv.writer(salida, delimiter=";", lineterminator="\n")
        escritor.writerow(CAMPOS)
        for n, registro in enumerate(iterar_registros(corpus), 1):
            fila = [registro[k] for k in CAMPOS]
            tipo = registro["tipo_registro"]
            total[tipo] += 1
            if tipo in TIPOS_DOCUMENTALES:
                escritor.writerow(fila)
                seleccion[tipo] += 1
            if n % 1000000 == 0:
                print(f"Base documental: {n:,} registros examinados.", flush=True)
    if (corpus.stat().st_size, corpus.stat().st_mtime_ns) != (estado_inicial.st_size, estado_inicial.st_mtime_ns):
        raise ValueError("El corpus se modificó durante la lectura.")
    if sum(total.values()) != int(validacion["filas"]):
        raise ValueError("El total del corpus no coincide con su validación.")
    for tipo, cantidad in total.items():
        if cantidad != int(validacion.get(f"tipo:{tipo}", "0")):
            raise ValueError(f"No coincide el conteo del tipo {tipo}.")
    temporal.replace(destino)
    control = {"version": "1", "sha256_corpus": identidad, "formato_corpus": validacion["formato"], "archivo_corpus": corpus.name,
               "sha256_base": huella(destino), "registros_corpus": sum(total.values()),
               "registros_base": sum(seleccion.values()),
               **{f"tipo:{k}": v for k, v in seleccion.items()}}
    if "sha256_json" in validacion:
        control["sha256_json"] = validacion["sha256_json"]
    guardar_control(carpeta / "control_base_documental.csv", control)
    print(f"Base documental: {sum(seleccion.values()):,} registros seleccionados.", flush=True)
    return control


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sin-cache", action="store_true")
    args = parser.parse_args(argv)
    csv.field_size_limit(2**31 - 1)
    preparar(sin_cache=args.sin_cache)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
