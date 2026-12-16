"""Migra el corpus completo a un único JSON organizado por fuentes, sin API."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

try:
    from .construir_csv_maestro import PROCESADOS, RAIZ, leer_control
    from .csv_comun import CAMPOS
    from .descargar_fuentes import huella
    from .fragmentacion import CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA
    from .json_corpus import VERSION, actualizar_digest, digest_contexto, iterar_registros, objeto_fragmento, serializar_registro
except ImportError:
    from construir_csv_maestro import PROCESADOS, RAIZ, leer_control
    from csv_comun import CAMPOS
    from descargar_fuentes import huella
    from fragmentacion import CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA
    from json_corpus import VERSION, actualizar_digest, digest_contexto, iterar_registros, objeto_fragmento, serializar_registro


def guardar_json(ruta, datos):
    temporal = ruta.with_suffix(ruta.suffix + ".part")
    with temporal.open("w", encoding="utf-8", newline="\n") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2, allow_nan=False)
        archivo.write("\n")
    temporal.replace(ruta)


def leer_csv(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter=";"))


def escribir(ruta_entrada, destino, contextos, fragmentos, fecha, sha_csv, progreso=False):
    """Los registros fuente pasan al inicio de su grupo; cada tipo conserva su orden."""
    entrada = iter(iterar_registros(ruta_entrada))
    fuentes = []
    actual = next(entrada, None)
    while actual is not None and actual["tipo_registro"] == "fuente":
        fuentes.append(actual)
        actual = next(entrada, None)
    if not fuentes or len({f["fuente_id"] for f in fuentes}) != len(fuentes):
        raise ValueError("Falta un catálogo inicial de fuentes sin duplicados.")
    conteos, por_fuente, digests = Counter(), Counter(), {}
    contexto_digests = {}
    metadatos = {"esquema": "economic-rag-corpus", "version": VERSION, "fecha_generacion": fecha,
                 "sha256_csv_origen": sha_csv, "campos_registro": CAMPOS,
                 "numeros": {"valor": "Número JSON exacto; leer con Decimal.",
                             "valor_decimal": "Representación textual exacta del campo valor del corpus anterior.",
                             "cantidad": "Entero de ausencias; un vacío no equivale a cero."},
                 "organizacion": "Fuentes con contexto, registros tipados y fragmentos con procedencia.",
                 "api_utilizada": False}
    with destino.open("w", encoding="utf-8", newline="\n", buffering=1024 * 1024) as salida:
        salida.write('{\n  "metadatos":' + json.dumps(metadatos, ensure_ascii=False, separators=(",", ":")) + ',\n  "fuentes":[\n')
        for i, fuente in enumerate(fuentes):
            fid = fuente["fuente_id"]
            contexto = {"fuente_id": fid, **contextos.get(fid, {})}
            contexto_digests[fid] = digest_contexto(contexto)
            if i:
                salida.write(",\n")
            salida.write('    {"contexto":' + json.dumps(contexto, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + ',\n     "registros":[\n')
            primero = True

            def emitir(fila):
                nonlocal primero
                if not primero:
                    salida.write(",\n")
                salida.write("      " + serializar_registro(fila))
                primero = False
                tipo = fila["tipo_registro"]
                conteos[tipo] += 1
                por_fuente[(fid, tipo)] += 1
                actualizar_digest(digests.setdefault(tipo, hashlib.sha256()), [fila[k] for k in CAMPOS])

            emitir(fuente)
            while actual is not None and actual["fuente_id"] == fid:
                if actual["tipo_registro"] == "fuente":
                    raise ValueError("Fuente repetida dentro de los datos.")
                emitir(actual)
                n = sum(conteos.values())
                if progreso and n % 500000 == 0:
                    print(f"JSON: {n:,} registros escritos.", flush=True)
                actual = next(entrada, None)
            salida.write('\n     ],\n     "fragmentos_documentales":[')
            for j, fragmento in enumerate(fragmentos.get(fid, [])):
                salida.write((",\n" if j else "\n") + "      " + json.dumps(fragmento, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
            salida.write("\n     ]}")
        if actual is not None:
            raise ValueError("Hay datos fuera del orden de las fuentes catalogadas.")
        salida.write('\n  ],\n  "resumen":' + json.dumps({"registros": sum(conteos.values()), "por_tipo": dict(conteos),
                     "fuentes": len(fuentes)}, ensure_ascii=False, separators=(",", ":")) + "\n}\n")
    return {"filas": sum(conteos.values()), "fuentes": len(fuentes), "por_tipo": dict(conteos),
            "por_fuente": {f"{fid}|{tipo}": n for (fid, tipo), n in por_fuente.items()},
            "sha256_filas_por_tipo": {t: d.hexdigest() for t, d in digests.items()}, "sha256_contextos": contexto_digests}


def construir(fecha):
    csv.field_size_limit(2**31 - 1)
    origen = PROCESADOS / "corpus_maestro.csv"
    previo = leer_control(PROCESADOS / "control_csv_maestro.csv")
    validacion = leer_control(PROCESADOS / "validacion_csv_maestro.csv")
    if (validacion.get("resultado") != "correcto" or validacion["sha256_csv"] != previo["sha256_csv"]
            or origen.stat().st_size != int(previo["bytes"]) or huella(origen) != previo["sha256_csv"]):
        raise ValueError("El CSV de migración debe coincidir con su validación integral.")
    control_fragmentos = leer_control(PROCESADOS / "control_fragmentos.csv")
    control_validacion_fragmentos = leer_control(PROCESADOS / "validacion_fragmentos.csv")
    if control_validacion_fragmentos.get("resultado") != "correcto":
        raise ValueError("Los fragmentos deben estar validados antes de incorporarlos.")
    por_fragmento, fragmentos = defaultdict(list), defaultdict(list)
    digest_fragmentos, digest_procedencia = hashlib.sha256(), hashlib.sha256()
    for nombre in ("fragmentos_documentales.csv", "fragmentos_procedencia.csv"):
        if huella(PROCESADOS / nombre) != control_fragmentos[f"sha256:{nombre}"]:
            raise ValueError("Los fragmentos o su procedencia han cambiado.")
    procedencias = leer_csv(PROCESADOS / "fragmentos_procedencia.csv")
    for p in procedencias:
        por_fragmento[p["fragmento_id"]].append(p)
        actualizar_digest(digest_procedencia, [p[k] for k in CAMPOS_PROCEDENCIA])
    filas_fragmentos = leer_csv(PROCESADOS / "fragmentos_documentales.csv")
    for f in filas_fragmentos:
        fragmentos[f["fuente_id"]].append(objeto_fragmento(f, por_fragmento[f["fragmento_id"]]))
        actualizar_digest(digest_fragmentos, [f[k] for k in CAMPOS_FRAGMENTOS])
    catalogo = json.loads((RAIZ / "data/fuentes_seleccionadas.json").read_text(encoding="utf-8"))
    adquisiciones = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    contextos = {f["fuente_id"]: {"catalogo": f, "adquisicion": adquisiciones.get(f["fuente_id"], {})} for f in catalogo}
    destino = PROCESADOS / "corpus_maestro.json"
    temporal = destino.with_suffix(".json.part")
    estado_origen = origen.stat()
    datos = escribir(origen, temporal, contextos, fragmentos, fecha, previo["sha256_csv"], progreso=True)
    if (origen.stat().st_size, origen.stat().st_mtime_ns) != (estado_origen.st_size, estado_origen.st_mtime_ns):
        raise ValueError("El CSV cambió durante la migración.")
    if datos["filas"] != int(validacion["filas"]) or any(n != int(validacion.get(f"tipo:{t}", 0)) for t, n in datos["por_tipo"].items()):
        raise ValueError("No coinciden todos los conteos de la migración.")
    control = {"version": VERSION, "fecha_generacion": fecha, "sha256_csv_origen": previo["sha256_csv"],
               "archivos_convertidos": int(previo["archivos_convertidos"]), "ausencias_representadas": int(validacion["ausencias_representadas"]),
               "fragmentos": len(filas_fragmentos), "relaciones_procedencia": len(procedencias),
               "sha256_filas_fragmentos": digest_fragmentos.hexdigest(), "sha256_filas_procedencia": digest_procedencia.hexdigest(),
               "sha256_csv_fragmentos": control_fragmentos["sha256:fragmentos_documentales.csv"],
               "codigo_constructor": huella(Path(__file__)), "codigo_contrato": huella(Path(__file__).with_name("json_corpus.py")),
               **datos}
    # Verificación completa antes de publicar el JSON definitivo.
    try:
        from .validar_json_maestro import revisar
    except ImportError:
        from validar_json_maestro import revisar
    resultado = revisar(temporal, control, progreso=True)
    control["sha256_json"] = huella(temporal)
    control["bytes_json"] = temporal.stat().st_size
    temporal.replace(destino)
    guardar_json(PROCESADOS / "control_json_maestro.json", control)
    guardar_json(PROCESADOS / "validacion_json_maestro.json", {"resultado": "correcto", "sha256_json": control["sha256_json"], **resultado})
    # Vista manejable con la misma estructura, sin cargar la consolidación completa.
    fragmentos_muestra = {fid: filas[:2] for fid, filas in fragmentos.items()}
    escribir(PROCESADOS / "muestra_corpus_maestro.csv", PROCESADOS / "muestra_corpus_maestro.json.part", contextos,
             fragmentos_muestra, fecha, previo["sha256_csv"])
    (PROCESADOS / "muestra_corpus_maestro.json.part").replace(PROCESADOS / "muestra_corpus_maestro.json")
    print(f"JSON maestro publicado: {datos['filas']:,} registros; {control['bytes_json']:,} bytes.", flush=True)
    return control


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fecha", required=True, type=date.fromisoformat)
    args = parser.parse_args(argv)
    construir(args.fecha.isoformat())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
