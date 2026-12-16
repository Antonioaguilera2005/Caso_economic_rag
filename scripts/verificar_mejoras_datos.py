"""Contrasta las consultas JST complementadas contra Excel y mide etiquetas pendientes."""

import json
import re
from collections import Counter, defaultdict
from contextlib import closing
from decimal import Decimal

import openpyxl

try:
    from .base_series import conectar_lectura
    from .consulta_series import consultar_serie
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .metadatos_enriquecidos import cargar
except ImportError:
    from base_series import conectar_lectura
    from consulta_series import consultar_serie
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from metadatos_enriquecidos import cargar


def verificar():
    fichas = json.loads((PROCESADOS / "catalogo_datos_textual.json").read_text(encoding="utf-8"))["fichas"]
    metadatos = cargar()
    pendientes = Counter(f["fuente_id"] for f in fichas if f["estado_cobertura"] == "con_registros_numericos" and not f["unidad"])
    codigos = defaultdict(set)
    for f in fichas:
        if f["fuente_id"].startswith("ESTAT_"):
            for campo, valores in f["dimensiones_originales"].items():
                codigos[campo].update(valores)
    cobertura = {k: {"usados": len(v), "etiquetados": len(v & metadatos["eurostat"]["diccionarios"][k].keys()),
                     "pendientes": sorted(v - metadatos["eurostat"]["diccionarios"][k].keys())} for k, v in codigos.items()}
    libro = openpyxl.load_workbook(RAIZ / "data/raw/series/jst/JSTdatasetR6.xlsx", read_only=True, data_only=True)
    try:
        casos, solicitudes = [], []
        with closing(conectar_lectura()) as c:
            for indicador in ("unemp", "cpi", "rgdpmad"):
                r = consultar_serie(c, "JST_R6", indicador, "2008", "2015", territorio_codigo="ESP")
                if not r["serie"]["unidad"] or not r["serie"].get("metadatos_complementarios"):
                    raise ValueError("La prueba no ha recuperado una unidad documentada.")
                for fila in r["resultados"]:
                    m = re.fullmatch(r"hoja (.*); fila (\d+); columna ([A-Z]+)", fila["ubicacion"])
                    if not m or fila["estado_resultado"] != "disponible":
                        raise ValueError("Falta una observación contrastable contra el original.")
                    hoja, numero, columna = m.groups()
                    original = libro[hoja][f"{columna}{numero}"].value
                    if Decimal(str(original)) != Decimal(fila["valor"]):
                        raise ValueError("La cifra consultada no coincide con la celda Excel original.")
                casos.append({"indicador": indicador, "territorio": "ESP", "desde": "2008", "hasta": "2015",
                              "valores_contrastados": len(r["resultados"]), "unidad": r["serie"]["unidad"],
                              "referencia_definicion": r["serie"]["metadatos_complementarios"]["registro_id"]})
                solicitudes.append(r)
            eurostat = consultar_serie(c, "ESTAT_PARO", "une_rt_a", "2008", "2015", territorio_codigo="ES",
                                       filtros={"sexo": "T", "edad": "Y15-74", "unidad": "PC_ACT"})
            if eurostat["serie"]["metadatos_complementarios"].get("unidad_etiqueta") != metadatos["eurostat"]["diccionarios"]["unit"]["PC_ACT"]:
                raise ValueError("Unidad Eurostat no documentada como se esperaba.")
            solicitudes.append(eurostat)
    finally:
        libro.close()
    informe = {"resultado": "correcto", "api_utilizada": False, "jst_casos": casos,
               "jst_valores_contrastados": sum(c["valores_contrastados"] for c in casos),
               "fichas_numericas_sin_unidad": dict(pendientes), "cobertura_codigos_eurostat": cobertura,
               "jst_unidades_resueltas": sum(f["fuente_id"] == "JST_R6" and bool(f["unidad"]) for f in fichas),
               "nota": "Las etiquetas amplían el contexto; no armonizan magnitudes ni certifican comparabilidad entre fuentes."}
    guardar_json(PROCESADOS / "revision_metadatos.json", informe)
    guardar_json(PROCESADOS / "consultas_metadatos_revisados.json", {"consultas": solicitudes})
    (PROCESADOS / "ejemplos_metadatos_revisados.txt").write_text("\n\n".join(r["texto_evidencia"] for r in solicitudes), encoding="utf-8")
    print(json.dumps(informe, ensure_ascii=False, indent=2))
    return informe


if __name__ == "__main__":
    verificar()
