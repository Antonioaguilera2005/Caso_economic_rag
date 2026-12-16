"""Fija referencias locales y contrasta cifras contra originales antes de evaluar al LLM."""

import csv
import io
import json
import re
from contextlib import closing
from decimal import Decimal
from zipfile import ZipFile

import openpyxl

try:
    from .base_series import conectar_lectura
    from .busqueda_local import conectar
    from .consulta_series import consultar_serie
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
except ImportError:
    from base_series import conectar_lectura
    from busqueda_local import conectar
    from consulta_series import consultar_serie
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella

CASOS = RAIZ / "data/evaluacion_ampliada.json"
CARPETA = PROCESADOS / "evaluacion_ampliada"
CODIGO = ("scripts/rag_economico.py", "scripts/llm_rag.py", "scripts/consulta_series.py", "scripts/contratos_rag.py",
          "prompts/interpretar.txt", "prompts/responder.txt")


def huellas_codigo():
    return {nombre: huella(RAIZ / nombre) for nombre in CODIGO}


def validar_casos(datos):
    casos = datos["casos"]
    if len(casos) != 15 or len({c["id"] for c in casos}) != 15 or len({c["pregunta"] for c in casos}) != 15:
        raise ValueError("El conjunto debe contener quince preguntas e identificadores diferentes.")
    if any(not c["criterios"] or not c["estados_aceptados"] for c in casos):
        raise ValueError("Faltan criterios fijados antes de responder.")
    antiguas = set()
    with (PROCESADOS / "piloto_recuperacion/preguntas.csv").open(encoding="utf-8-sig", newline="") as f:
        antiguas.update(r["pregunta"] for r in csv.DictReader(f, delimiter=";"))
    for p in (PROCESADOS / "evaluacion_rag").glob("*.json"):
        d = json.loads(p.read_text(encoding="utf-8"))
        if "pregunta" in d:
            antiguas.add(d["pregunta"])
    if any(c["pregunta"] in antiguas for c in casos):
        raise ValueError("Hay preguntas que ya se utilizaron en las pruebas anteriores.")
    return casos


def verificar_wdi(consultas):
    esperados = {}
    for q in consultas:
        if q["fuente_id"] == "WB_WDI":
            for f in q["resultado"]["resultados"]:
                if f["estado_resultado"] == "disponible":
                    esperados[(q["territorio_codigo"], q["indicador_codigo"], f["periodo"])] = f["valor"]
    pendientes = dict(esperados)
    with ZipFile(RAIZ / "data/raw/series/worldbank/WDI_CSV.zip") as z:
        miembro = next(n for n in z.namelist() if n.lower().endswith("wdicsv.csv"))
        with z.open(miembro) as bruto, io.TextIOWrapper(bruto, encoding="utf-8-sig", newline="") as f:
            for fila in csv.DictReader(f):
                claves = [k for k in pendientes if k[:2] == (fila["Country Code"], fila["Indicator Code"])]
                for k in claves:
                    if Decimal(fila[k[2]]) != Decimal(pendientes[k]):
                        raise ValueError("Una referencia WDI no coincide con su ZIP original.")
                    del pendientes[k]
                if not pendientes:
                    break
    if pendientes:
        raise ValueError("No se encontraron todas las referencias WDI en el original.")
    return len(esperados)


def verificar_excel(consultas):
    total = 0
    estados = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    for fid in ("MPD_2023", "JST_R6"):
        elegidas = [q for q in consultas if q["fuente_id"] == fid]
        if not elegidas:
            continue
        libro = openpyxl.load_workbook(RAIZ / estados[fid]["ruta_local"], read_only=True, data_only=True)
        try:
            for q in elegidas:
                for fila in q["resultado"]["resultados"]:
                    if fila["estado_resultado"] != "disponible":
                        continue
                    m = re.fullmatch(r"hoja (.*); fila (\d+); columna ([A-Z]+)", fila["ubicacion"])
                    if not m:
                        raise ValueError("Ubicación Excel no interpretable.")
                    hoja, numero, columna = m.groups()
                    valor = libro[hoja][f"{columna}{numero}"].value
                    if Decimal(str(valor)) != Decimal(fila["valor"]):
                        raise ValueError("La referencia no coincide con su Excel original.")
                    total += 1
        finally:
            libro.close()
    return total


def preparar():
    CARPETA.mkdir(exist_ok=True)
    if (CARPETA / "preparacion.json").exists():
        d = json.loads((CARPETA / "preparacion.json").read_text(encoding="utf-8"))
        if d["sha256_casos"] != huella(CASOS):
            raise ValueError("El conjunto ya se fijó con otra versión; no se sustituirá su referencia.")
        print("Referencias ya fijadas; no se modifican después de observar respuestas.")
        return d
    casos = validar_casos(json.loads(CASOS.read_text(encoding="utf-8")))
    consultas, documentales = [], []
    with closing(conectar_lectura()) as c, closing(conectar()) as documental:
        for caso in casos:
            for q in caso.get("consultas_referencia", []):
                r = consultar_serie(c, **q)
                consultas.append({"caso": caso["id"], **q, "resultado": r})
            for ref in caso.get("referencias_documentales", []):
                encontradas = []
                for fila in documental.execute("SELECT documento_id,texto,referencias_json FROM documentos WHERE tipo='documental' AND referencias_json LIKE ?", ("%"+ref["fuente_id"]+"%",)):
                    if ref["ancla"].casefold() in fila["texto"].casefold():
                        encontradas.append({"documento_id": fila["documento_id"], "texto": fila["texto"], "referencias": json.loads(fila["referencias_json"])})
                if not encontradas:
                    raise ValueError(f"Referencia documental no encontrada para {caso['id']}.")
                documentales.append({"caso": caso["id"], **ref, "fragmentos": encontradas})
    print("Contrastando referencias contra ZIP y Excel originales...", flush=True)
    verificadas = verificar_wdi(consultas) + verificar_excel(consultas)
    guardar_json(CARPETA / "referencias.json", {"consultas": consultas, "documentales": documentales})
    control = {"fecha": "2026-12-15", "api_utilizada": False, "sha256_casos": huella(CASOS),
               "sha256_referencias": huella(CARPETA / "referencias.json"), "casos": len(casos),
               "cifras_contrastadas_zip_excel": verificadas, "codigo_inicial": huellas_codigo(),
               "nota": "Las referencias INE conservan los controles de su ingesta; ZIP y Excel se contrastan de nuevo en esta preparación."}
    guardar_json(CARPETA / "preparacion.json", control)
    print(json.dumps(control, ensure_ascii=False, indent=2))
    return control


if __name__ == "__main__":
    preparar()
