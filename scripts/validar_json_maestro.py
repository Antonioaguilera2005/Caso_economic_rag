"""Relee el JSON completo y prueba equivalencia de todos los campos y referencias."""

import argparse
import hashlib
import json
from collections import Counter

import ijson

try:
    from .construir_csv_maestro import PROCESADOS
    from .csv_comun import CAMPOS
    from .descargar_fuentes import huella
    from .fragmentacion import CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA
    from .json_corpus import (VERSION, PREFIJO_FRAGMENTOS, PREFIJO_REGISTROS, actualizar_digest, digest_contexto,
                             restaurar_registro, restaurar_fragmento)
    from .validar_csv_maestro import cantidad_periodos
except ImportError:
    from construir_csv_maestro import PROCESADOS
    from csv_comun import CAMPOS
    from descargar_fuentes import huella
    from fragmentacion import CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA
    from json_corpus import (VERSION, PREFIJO_FRAGMENTOS, PREFIJO_REGISTROS, actualizar_digest, digest_contexto,
                            restaurar_registro, restaurar_fragmento)
    from validar_csv_maestro import cantidad_periodos


def revisar(ruta, control, progreso=False):
    with ruta.open("rb") as archivo:
        cabecera = next(ijson.items(archivo, "metadatos"))
    if (cabecera["esquema"] != "economic-rag-corpus" or cabecera["version"] != VERSION
            or cabecera["campos_registro"] != CAMPOS or cabecera["sha256_csv_origen"] != control["sha256_csv_origen"]):
        raise ValueError("Cabecera JSON incompatible con el corpus de origen.")
    conteos, por_fuente, digests = Counter(), Counter(), {}
    fuentes, series, secuencia = [], set(), 0
    actual, ausencias = None, 0
    def filas_json():
        with ruta.open("rb", buffering=1024 * 1024) as archivo:
            for objeto in ijson.items(archivo, PREFIJO_REGISTROS):
                yield restaurar_registro(objeto)

    for n, fila in enumerate(filas_json(), 1):
        tipo, fid, rid = (fila[k] for k in ("tipo_registro", "fuente_id", "registro_id"))
        if tipo == "fuente":
            if fid in fuentes or rid != f"fuente:{fid}":
                raise ValueError("Fuente duplicada o mal identificada en JSON.")
            fuentes.append(fid)
            actual, secuencia = fid, 0
            series.clear()
        else:
            if fid != actual:
                raise ValueError("El registro JSON no pertenece a la fuente que lo contiene.")
            secuencia += 1
            if rid != f"{fid}:{secuencia}":
                raise ValueError("Identificador de registro repetido, perdido o fuera de orden.")
            sid = fila["serie_id"]
            if tipo == "serie":
                if not sid or sid in series:
                    raise ValueError("Serie duplicada o sin identificador.")
                series.add(sid)
            elif sid and sid not in series:
                raise ValueError("Referencia a una serie inexistente.")
        if tipo == "observacion" and (fila["valor"] == "" or not fila["periodo"]):
            raise ValueError("Observación sin valor o periodo.")
        if tipo == "ausencia":
            if fila["valor"] or int(fila["cantidad"]) != cantidad_periodos(fila["periodo"]):
                raise ValueError("Ausencia alterada o convertida en un valor.")
            ausencias += int(fila["cantidad"])
        conteos[tipo] += 1
        por_fuente[f"{fid}|{tipo}"] += 1
        if tipo not in digests:
            digests[tipo] = hashlib.sha256()
        actualizar_digest(digests[tipo], [fila[k] for k in CAMPOS])
        if progreso and n % 500000 == 0:
            print(f"Verificación JSON: {n:,} registros comprobados.", flush=True)
    if (sum(conteos.values()) != control["filas"] or dict(conteos) != control["por_tipo"]
            or dict(por_fuente) != control["por_fuente"] or len(fuentes) != control["fuentes"]):
        raise ValueError("Los conteos JSON no coinciden con todos los registros de entrada.")
    if {t: d.hexdigest() for t, d in digests.items()} != control["sha256_filas_por_tipo"]:
        raise ValueError("Los campos JSON no reconstruyen exactamente el contenido de origen.")
    if ausencias != control["ausencias_representadas"]:
        raise ValueError("No coincide el total de ausencias representadas.")
    print("Registros comprobados. Verificando fragmentos, procedencia y contextos...", flush=True) if progreso else None
    fragmentos, relaciones = 0, 0
    df, dp = hashlib.sha256(), hashlib.sha256()
    with ruta.open("rb", buffering=1024 * 1024) as archivo:
        for objeto in ijson.items(archivo, PREFIJO_FRAGMENTOS):
            fila, procedencias = restaurar_fragmento(objeto)
            if fila["fuente_id"] not in fuentes:
                raise ValueError("Fragmento de una fuente no catalogada.")
            actualizar_digest(df, [fila[k] for k in CAMPOS_FRAGMENTOS])
            fragmentos += 1
            for p in procedencias:
                if p["fragmento_id"] != fila["fragmento_id"] or p["fuente_id"] != fila["fuente_id"]:
                    raise ValueError("Procedencia de fragmento cruzada con otra fuente.")
                actualizar_digest(dp, [p[k] for k in CAMPOS_PROCEDENCIA])
                relaciones += 1
    if (fragmentos != control["fragmentos"] or relaciones != control["relaciones_procedencia"]
            or df.hexdigest() != control["sha256_filas_fragmentos"] or dp.hexdigest() != control["sha256_filas_procedencia"]):
        raise ValueError("Los fragmentos o su procedencia no coinciden con los originales validados.")
    contextos = []
    with ruta.open("rb", buffering=1024 * 1024) as archivo:
        for contexto in ijson.items(archivo, "fuentes.item.contexto"):
            fid = contexto["fuente_id"]
            if digest_contexto(contexto) != control["sha256_contextos"].get(fid):
                raise ValueError("El contexto de adquisición o catálogo ha cambiado.")
            contextos.append(fid)
    if contextos != fuentes:
        raise ValueError("Los encabezados de fuente no coinciden con los grupos de registros.")
    with ruta.open("rb", buffering=1024 * 1024) as archivo:
        resumen = next(ijson.items(archivo, "resumen"))
    if resumen != {"registros": sum(conteos.values()), "por_tipo": dict(conteos), "fuentes": len(fuentes)}:
        raise ValueError("El resumen incluido en JSON no coincide con su contenido.")
    return {"filas": sum(conteos.values()), "fuentes": len(fuentes), "observaciones": conteos["observacion"],
            "ausencias_representadas": ausencias, "fragmentos": fragmentos, "relaciones_procedencia": relaciones,
            "todos_los_campos_equivalentes": True, "contextos_equivalentes": True}


def main(argv=None):
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    ruta = PROCESADOS / "corpus_maestro.json"
    control = json.loads((PROCESADOS / "control_json_maestro.json").read_text(encoding="utf-8"))
    if huella(ruta) != control["sha256_json"]:
        raise ValueError("El JSON no coincide con su huella de construcción.")
    resultado = revisar(ruta, control, progreso=True)
    try:
        from .construir_json_maestro import guardar_json
    except ImportError:
        from construir_json_maestro import guardar_json
    guardar_json(PROCESADOS / "validacion_json_maestro.json", {"resultado": "correcto", "sha256_json": control["sha256_json"], **resultado})
    print(f"JSON verificado: {resultado['filas']:,} registros; todos los campos y referencias conservados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
