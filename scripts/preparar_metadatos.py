"""Descarga diccionarios oficiales y prepara complementos versionados, sin API de pago."""

import argparse
import csv
import hashlib
import io
import json
from datetime import date

import requests

try:
    from .metadatos_enriquecidos import RAIZ, RUTA
    from .descargar_fuentes import huella
    from .construir_json_maestro import guardar_json
    from .preparar_unidades_documentadas import preparar as preparar_unidades
    from .preparar_unidades_territoriales import preparar as preparar_territoriales
    from .preparar_codificaciones_jst import preparar as preparar_codificaciones
    from .preparar_escalas_jst import preparar as preparar_escalas
except ImportError:
    from metadatos_enriquecidos import RAIZ, RUTA
    from descargar_fuentes import huella
    from construir_json_maestro import guardar_json
    from preparar_unidades_documentadas import preparar as preparar_unidades
    from preparar_unidades_territoriales import preparar as preparar_territoriales
    from preparar_codificaciones_jst import preparar as preparar_codificaciones
    from preparar_escalas_jst import preparar as preparar_escalas

DIMENSIONES = ("age", "coicop", "freq", "geo", "na_item", "sector", "sex", "unit")
MANIFIESTO = RAIZ / "data/estado_metadatos.json"


def leer_diccionario(texto):
    diccionario = {}
    for fila in csv.reader(io.StringIO(texto), delimiter="\t"):
        if not fila or not any(fila):
            continue
        if len(fila) != 2 or not all(fila) or fila[0] in diccionario:
            raise ValueError("Diccionario Eurostat con códigos repetidos o estructura inesperada.")
        diccionario[fila[0]] = fila[1]
    if not diccionario:
        raise ValueError("Diccionario vacío.")
    return diccionario


def preparar(descargar=False, fecha=None, actualizar=False):
    fecha = fecha or date.today().isoformat()
    estado = json.loads(MANIFIESTO.read_text(encoding="utf-8")) if MANIFIESTO.exists() else {}
    descargas = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    diccionarios, procedencia = {}, {}
    for dimension in DIMENSIONES:
        ruta = RAIZ / f"data/raw/metadatos/eurostat/{dimension}.tsv"
        url = f"https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/codelist/ESTAT/{dimension.upper()}?format=TSV&lang=en"
        anterior = estado.get(dimension)
        if descargar and (actualizar or not anterior or not ruta.exists()):
            r = requests.get(url, timeout=45)
            r.raise_for_status()
            # Validar antes de publicar, incluido un posible HTML de error con HTTP 200.
            leer_diccionario(r.content.decode("utf-8-sig"))
            if anterior and not actualizar and hashlib.sha256(r.content).hexdigest() != anterior["sha256"]:
                raise ValueError(f"El diccionario remoto {dimension} cambió; usa --descargar --actualizar y regenera los derivados para adoptar la nueva versión.")
            ruta.parent.mkdir(parents=True, exist_ok=True)
            temporal = ruta.with_suffix(".tsv.part")
            temporal.write_bytes(r.content)
            temporal.replace(ruta)
            anterior = {"url": url, "fecha_descarga": fecha, "ruta": ruta.relative_to(RAIZ).as_posix(),
                        "sha256": huella(ruta), "bytes": ruta.stat().st_size, "idioma": "en"}
            estado[dimension] = anterior
            guardar_json(MANIFIESTO, estado)
        if not anterior or not ruta.exists() or huella(ruta) != anterior["sha256"]:
            raise ValueError(f"Falta un diccionario oficial verificado: {dimension}. Usa --descargar.")
        diccionarios[dimension] = leer_diccionario(ruta.read_text(encoding="utf-8-sig"))
        procedencia[dimension] = {k: anterior[k] for k in ("url", "fecha_descarga", "sha256", "idioma")}
    curacion = json.loads((RAIZ / "data/jst_variables_revisadas.json").read_text(encoding="utf-8"))
    for fid, campo in (("JST_R6", "sha256_datos"), ("JST_METODOLOGIA", "sha256_definicion")):
        original = RAIZ / descargas[fid]["ruta_local"]
        if curacion[campo] != descargas[fid]["sha256"] or huella(original) != curacion[campo]:
            raise ValueError("JST cambió de versión: revisar de nuevo la correspondencia documental.")
    unidades = preparar_unidades()
    datos = {"esquema": "economic-rag-metadatos-v1", "api_utilizada": False, "jst": curacion,
             "jst_territorios": preparar_territoriales(),
             "jst_codificaciones": preparar_codificaciones(),
             "jst_escalas": preparar_escalas(),
             "unidades_documentadas": unidades,
             "eurostat": {"diccionarios": diccionarios, "procedencia": procedencia,
                          "huellas_datos": {fid: d["sha256"] for fid, d in descargas.items()
                                            if fid.startswith("ESTAT_") and d.get("estado") == "descargada"}}}
    guardar_json(RUTA, datos)
    print(json.dumps({"variables_jst": len(curacion["variables"]),
        "unidades_jst_documentadas": sum(bool(v.get("unidad")) for v in curacion["variables"].values()),
        "etiquetas_eurostat": {k: len(v) for k, v in diccionarios.items()}, "sha256": huella(RUTA)}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--descargar", action="store_true", help="Descargas públicas; no utiliza OpenAI.")
    parser.add_argument("--fecha")
    parser.add_argument("--actualizar", action="store_true", help="Adoptar una nueva versión de los diccionarios; requiere --descargar y regenerar derivados.")
    args = parser.parse_args()
    if args.actualizar and not args.descargar:
        parser.error("--actualizar requiere --descargar")
    preparar(args.descargar, args.fecha, args.actualizar)


if __name__ == "__main__":
    main()
