"""Complementos documentados: conserva códigos y exige la versión del dato de origen."""

import json
import copy
from pathlib import Path

try:
    from .preparar_unidades_territoriales import complemento_territorial
except ImportError:
    from preparar_unidades_territoriales import complemento_territorial

RAIZ = Path(__file__).resolve().parents[1]
RUTA = RAIZ / "data/processed/metadatos_enriquecidos.json"


def cargar(ruta=RUTA):
    if not ruta.exists():
        return {}
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    if datos.get("esquema") != "economic-rag-metadatos-v1":
        raise ValueError("Formato de metadatos complementarios incompatible.")
    return datos


def enriquecer(serie, metadatos):
    """Devuelve un complemento sin modificar la selección SQL ni los campos originales."""
    resultado = {}
    fid = serie.get("fuente_id", "")
    grupo = metadatos.get("unidades_documentadas", {}).get("fuentes", {}).get(fid, {})
    if grupo.get("sha256_datos") and serie.get("sha256_origen") == grupo["sha256_datos"]:
        resultado = dict(grupo.get("variables", {}).get(serie.get("indicador_codigo"), {}))
    if fid == "JST_R6":
        jst = metadatos.get("jst", {})
        if jst.get("sha256_datos") and serie.get("sha256_origen") == jst["sha256_datos"]:
            entrada = jst.get("variables", {}).get(serie.get("indicador_codigo"))
            if entrada:
                resultado = {**resultado, **entrada, "sha256_definicion": jst["sha256_definicion"],
                             "url_definicion": jst["url_definicion"]}
        codificaciones = metadatos.get("jst_codificaciones", {})
        if codificaciones.get("sha256_datos") and serie.get("sha256_origen") == codificaciones["sha256_datos"]:
            resultado = {**resultado, **codificaciones.get("variables", {}).get(serie.get("indicador_codigo"), {})}
        escalas = metadatos.get("jst_escalas", {})
        if escalas.get("sha256_datos") and serie.get("sha256_origen") == escalas["sha256_datos"]:
            extra = copy.deepcopy(escalas.get("variables", {}).get(serie.get("indicador_codigo"), {}))
            if serie.get("territorio_codigo"):
                notas = extra.pop("notas_por_territorio", {}).get(serie["territorio_codigo"], [])
                if notas:
                    extra["notas_por_periodo"] = notas
            resultado = {**resultado, **extra}
        territorial = complemento_territorial(serie, metadatos.get("jst_territorios", {}))
        if resultado.get("procedencia_unidad") and territorial.get("procedencia_unidad"):
            territorial["procedencia_unidad"] = [*resultado["procedencia_unidad"], *territorial["procedencia_unidad"]]
        resultado = {**resultado, **territorial}
    elif fid.startswith("ESTAT_"):
        e = metadatos.get("eurostat", {})
        if not e.get("huellas_datos", {}).get(fid) or serie.get("sha256_origen") != e["huellas_datos"][fid]:
            return {}
        dimensiones = {}
        for linea in (serie.get("texto") or "").splitlines():
            campo, sep, codigo = linea.partition(": ")
            if sep:
                etiqueta = e.get("diccionarios", {}).get(campo, {}).get(codigo)
                if etiqueta:
                    dimensiones[campo] = {"codigo": codigo, "etiqueta": etiqueta,
                        "referencia": f"ESTAT_DIC_{campo}:{codigo}", **e["procedencia"][campo]}
        resultado = {"dimensiones": dimensiones}
        if "unit" in dimensiones:
            resultado["unidad_etiqueta"] = dimensiones["unit"]["etiqueta"]
        if "geo" in dimensiones:
            resultado["territorio_etiqueta"] = dimensiones["geo"]["etiqueta"]
    return resultado
