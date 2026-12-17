"""Consolida el JSON maestro y la ampliación, copiando sin reinterpretar los números originales."""

import hashlib
import json
import shutil
from collections import Counter

try:
    from .ampliar_fuentes_documentales import SALIDA, entradas_ampliacion
    from .construir_csv_maestro import PROCESADOS, RAIZ
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
except ImportError:
    from ampliar_fuentes_documentales import SALIDA, entradas_ampliacion
    from construir_csv_maestro import PROCESADOS, RAIZ
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella


def sha_prefijo(ruta, longitud):
    digest = hashlib.sha256()
    with ruta.open("rb") as archivo:
        restante = longitud
        while restante:
            bloque = archivo.read(min(restante, 4*1024*1024))
            if not bloque:
                raise ValueError("Archivo incompleto al verificar la copia.")
            digest.update(bloque)
            restante -= len(bloque)
    return digest.hexdigest()


def combinar(base, ampliacion, destino, control_base, sha_ampliacion, complementos=None, revision_documental=None, etiquetas_paises=None):
    if huella(base) != control_base["sha256_json"]:
        raise ValueError("El JSON base cambió tras validarse.")
    if destino.resolve() == base.resolve():
        raise ValueError("La consolidación debe conservar la instantánea base.")
    longitud = base.stat().st_size
    with base.open("rb") as archivo:
        inicio_cola = max(0, longitud-8192)
        archivo.seek(inicio_cola)
        cola = archivo.read()
    marca = b'\n  ],\n  "resumen":'
    if cola.count(marca) != 1:
        raise ValueError("Cierre del JSON base inesperado; no se modifica.")
    pos = cola.index(marca)
    resumen, fin = json.JSONDecoder().raw_decode(cola[pos+len(marca):].decode("utf-8"))
    if cola[pos+len(marca):].decode("utf-8")[fin:].strip() != "}":
        raise ValueError("La instantánea tiene campos posteriores inesperados.")
    if resumen["registros"] != control_base["filas"] or resumen["por_tipo"] != control_base["por_tipo"]:
        raise ValueError("Resumen base inconsistente con la validación.")
    fuentes_base = set(control_base["sha256_contextos"])
    nuevas = ampliacion["fuentes"]
    ids = [f["contexto"]["fuente_id"] for f in nuevas]
    if len(set(ids)) != len(ids) or set(ids) & fuentes_base:
        raise ValueError("Una fuente suplementaria ya existe en la instantánea base.")
    conteos = Counter(resumen["por_tipo"])
    for f in nuevas:
        conteos.update(r["tipo_registro"] for r in f["registros"])
    resumen = {"registros":sum(conteos.values()), "por_tipo":dict(conteos), "fuentes":len(fuentes_base)+len(nuevas)}
    consolidacion = {"fecha":ampliacion.get("fecha","2026-12-15"), "sha256_instantanea_base":control_base["sha256_json"],
        "sha256_ampliacion":sha_ampliacion, "metodo":"Prefijo original copiado byte a byte; nuevas fuentes anexadas como objetos JSON; resumen recalculado.",
        "nota":"Los metadatos iniciales describen la migración base; esta sección identifica la versión consolidada. Las exclusiones del buscador se conservan en revision_calidad_documental.json."}
    agregado = b"".join(b",\n" + json.dumps(f, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8") for f in nuevas)
    agregado += b'\n  ],\n  "consolidacion":' + json.dumps(consolidacion, ensure_ascii=False).encode("utf-8")
    if complementos is not None:
        agregado += b',\n  "metadatos_complementarios":' + json.dumps(complementos,ensure_ascii=False,allow_nan=False).encode("utf-8")
    if revision_documental is not None:
        agregado += b',\n  "transcripciones_documentales_revisadas":' + json.dumps(revision_documental,ensure_ascii=False,allow_nan=False).encode("utf-8")
    if etiquetas_paises is not None:
        agregado += b',\n  "etiquetas_geograficas":' + json.dumps(etiquetas_paises,ensure_ascii=False,allow_nan=False).encode("utf-8")
    agregado += b',\n  "resumen":' + json.dumps(resumen,ensure_ascii=False).encode("utf-8") + b"\n}\n"
    corte = inicio_cola+pos
    temporal = destino.with_suffix(".json.part")
    digest = hashlib.sha256()
    with base.open("rb") as entrada, temporal.open("wb") as salida:
        restante = corte
        while restante:
            bloque = entrada.read(min(restante,4*1024*1024))
            if not bloque:
                raise ValueError("Instantánea incompleta durante la copia.")
            salida.write(bloque)
            digest.update(bloque)
            restante -= len(bloque)
        salida.write(agregado)
    if sha_prefijo(temporal,corte) != digest.hexdigest():
        raise ValueError("La copia del prefijo no coincide byte a byte.")
    with temporal.open("rb") as archivo:
        archivo.seek(corte)
        if archivo.read() != agregado:
            raise ValueError("La ampliación escrita no coincide con los objetos JSON validados.")
    sha_final = huella(temporal)
    temporal.replace(destino)
    return {"resultado":"correcto", "ruta":destino.name, "sha256":sha_final, "bytes":destino.stat().st_size,
            "resumen":resumen, "consolidacion":consolidacion, "bytes_originales_preservados":corte,
            "sha256_prefijo_original":digest.hexdigest(), "observaciones_originales_sin_reinterpretar":True,
            "complementos_incluidos":complementos is not None,
            "transcripciones_revisadas":len((revision_documental or {}).get("pasajes",[])),
            "etiquetas_geograficas":len((etiquetas_paises or {}).get("paises",[])),"api_utilizada":False}


def main():
    base = PROCESADOS / "corpus_maestro.json"
    control_base = json.loads((PROCESADOS / "control_json_maestro.json").read_text(encoding="utf-8"))
    validacion = json.loads((PROCESADOS / "validacion_json_maestro.json").read_text(encoding="utf-8"))
    control_extension = json.loads((PROCESADOS / "control_ampliacion_documental.json").read_text(encoding="utf-8"))
    if validacion.get("resultado") != "correcto" or validacion["sha256_json"] != control_base["sha256_json"]:
        raise ValueError("Falta una validación de la instantánea base.")
    if control_extension.get("resultado") != "correcto" or huella(SALIDA) != control_extension["sha256"]:
        raise ValueError("Falta una ampliación validada.")
    list(entradas_ampliacion())
    extension = json.loads(SALIDA.read_text(encoding="utf-8"))
    if extension["base"]["sha256"] != control_base["sha256_json"]:
        raise ValueError("La ampliación pertenece a otra instantánea base.")
    destino = PROCESADOS / "corpus_activo.json"
    if shutil.disk_usage(PROCESADOS).free < base.stat().st_size + 100*1024*1024:
        raise ValueError("No hay espacio suficiente para publicar la consolidación de forma atómica.")
    complemento_ruta = PROCESADOS / "metadatos_enriquecidos.json"
    complementos = json.loads(complemento_ruta.read_text(encoding="utf-8")) if complemento_ruta.exists() else None
    try:
        from .transcripciones_revisadas import cargar as cargar_revision
    except ImportError:
        from transcripciones_revisadas import cargar as cargar_revision
    revision = cargar_revision()
    ruta_paises = RAIZ / 'data/paises_es.json'
    paises = json.loads(ruta_paises.read_text(encoding='utf-8')) if ruta_paises.exists() else None
    resultado = combinar(base,extension,destino,control_base,control_extension["sha256"],complementos,revision,paises)
    resultado['sha256_etiquetas_geograficas'] = huella(ruta_paises) if paises is not None else None
    resultado["sha256_metadatos_complementarios"] = huella(complemento_ruta) if complementos is not None else None
    guardar_json(PROCESADOS / "control_corpus_activo.json",resultado)
    print(json.dumps({k:resultado[k] for k in ("resultado","ruta","bytes","sha256","resumen")},ensure_ascii=False))


if __name__ == "__main__":
    main()
