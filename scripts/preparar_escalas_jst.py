"""Verifica unidades por fórmula y contrastes de escala identificados expresamente."""

import copy
import hashlib
import json

from pypdf import PdfReader

try:
    from .construir_csv_maestro import RAIZ
    from .descargar_fuentes import huella
    from .contrastar_escalas_jst import contrastar
except ImportError:
    from construir_csv_maestro import RAIZ
    from descargar_fuentes import huella
    from contrastar_escalas_jst import contrastar

RUTA = RAIZ / "data/jst_escalas_revisadas.json"
CONTRASTES = RAIZ / "data/contrastes_escalas_jst_revisados.json"


def validar(datos, textos):
    if datos.get("esquema") != "economic-rag-escalas-jst-v1":
        raise ValueError("Formato de revisión de escalas incompatible.")
    if set(datos["variables"]) != {"pop", "rgdpbarro", "iy", "debtgdp", "bond_rate", "capital_tr", "risky_tr", "safe_tr", "JSTtrilemmaIV"}:
        raise ValueError("La revisión requiere las nueve variables fijadas.")
    for codigo, v in datos["variables"].items():
        if not v.get("unidad") or not v.get("advertencia_interpretacion") or not v.get("evidencias"):
            raise ValueError("Una unidad necesita justificación y evidencias.")
        if v.get("metodo_unidad") not in {"analisis_dimensional_documentado", "correspondencia_y_ancla_de_indice", "contraste_independiente_de_escala"}:
            raise ValueError("Método de unidad no declarado.")
        for evidencia in v["evidencias"]:
            if evidencia.get("fuente") != "JST_METODOLOGIA":
                raise ValueError("La variable debe estar vinculada a la documentación JST.")
            texto = textos[evidencia["pagina"]]
            if evidencia["sha256_texto_pagina"] != hashlib.sha256(texto.encode()).hexdigest():
                raise ValueError("Cambió una página revisada de las escalas.")
            if not evidencia["cita_literal"] or " ".join(evidencia["cita_literal"].split()) not in " ".join(texto.split()):
                raise ValueError("La cita de escala no existe en el documento.")
        ids = {f"jst_{codigo}_{e['pagina']}" for e in v["evidencias"]}
        for pais, notas in v.get("notas_por_territorio", {}).items():
            if len(pais) != 3 or not pais.isupper():
                raise ValueError("País inválido en las notas de escala.")
            for n in notas:
                if (type(n.get("desde")) is not int or type(n.get("hasta")) is not int or not 1870 <= n["desde"] <= n["hasta"] <= 2020
                        or n.get("campo") != "cobertura_estadistica" or not n.get("valor") or not n.get("descripcion")
                        or not n.get("evidencia_ids") or any(k not in ids for k in n["evidencia_ids"])):
                    raise ValueError("Nota por país y periodo sin intervalo o procedencia válidos.")


def preparar():
    datos = json.loads(RUTA.read_text(encoding="utf-8"))
    fuentes = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    for fid, campo in (("JST_R6", "sha256_datos"), ("JST_METODOLOGIA", "sha256_definicion")):
        if huella(RAIZ / fuentes[fid]["ruta_local"]) != datos[campo]:
            raise ValueError("Cambió el original de la revisión de escalas.")
    if huella(CONTRASTES) != datos["sha256_contrastes"]:
        raise ValueError("Cambió el contraste revisado de escalas.")
    if json.loads(CONTRASTES.read_text(encoding="utf-8")) != contrastar():
        raise ValueError("No se reproducen los contrastes de escala e índice.")
    pdf = PdfReader(RAIZ / fuentes["JST_METODOLOGIA"]["ruta_local"])
    paginas = {e["pagina"] for v in datos["variables"].values() for e in v["evidencias"]}
    textos = {n: pdf.pages[n-1].extract_text() for n in paginas}
    validar(datos, textos)
    resultado = {"sha256_datos": datos["sha256_datos"], "sha256_curacion": huella(RUTA), "sha256_contrastes": datos["sha256_contrastes"], "variables": {}}
    etiquetas_originales = json.loads((RAIZ / "data/jst_variables_revisadas.json").read_text(encoding="utf-8"))["variables"]
    for codigo, original in datos["variables"].items():
        variable = copy.deepcopy(original)
        principal = variable["evidencias"][0]
        variable.update(registro_id="JST_METODOLOGIA:"+str(principal["pagina"]), pagina=principal["pagina"],
            url_definicion=datos["url_definicion"], sha256_definicion=datos["sha256_definicion"],
            nombre_original=etiquetas_originales.get(codigo, {}).get("nombre_original") or original["nombre_original"])
        variable["procedencia_unidad"] = [{"registro_id": "JST_METODOLOGIA:"+str(e["pagina"]),
            "evidencia_id": f"jst_{codigo}_{e['pagina']}",
            "pagina": e["pagina"], "cita_literal": e["cita_literal"], "url": datos["url_definicion"],
            "sha256": datos["sha256_definicion"], "titulo": "JST R6, definición y escala revisadas"} for e in variable.pop("evidencias")]
        if codigo == "pop":
            variable["procedencia_unidad"].append({"registro_id": "MPD_2023:Notes:B17", "cita_literal": "Population, mid-year (thousands)",
                "ubicacion": "hoja Notes, celda B17; unidad de la fuente utilizada para contrastar la escala, no cita de JST",
                "titulo": "Maddison Project Database 2023: unidad de contraste", "url": fuentes["MPD_2023"]["url_descarga"], "sha256": fuentes["MPD_2023"]["sha256"]})
        resultado["variables"][codigo] = variable
    return resultado


if __name__ == "__main__":
    print(json.dumps({"api_utilizada": False, "variables": list(preparar()["variables"])}))
