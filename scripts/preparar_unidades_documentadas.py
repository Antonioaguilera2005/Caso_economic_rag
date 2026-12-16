"""Asocia unidades a definiciones originales verificadas sin cambiar cifras ni selecciones SQL."""

import csv
import hashlib
import io
import json
import re
from contextlib import closing
from zipfile import ZipFile

import openpyxl

try:
    from .base_series import conectar_lectura
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
except ImportError:
    from base_series import conectar_lectura
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella

SALIDA = PROCESADOS / "unidades_documentadas.json"
# Curación explícita: las llegadas/salidas turísticas son movimientos, no personas únicas.
CURADAS = {
    "IC.TAX.METG": ("visitas o reuniones por empresa afectada (media)", "conteo_medio"),
    "IP.PAT.NRES": ("solicitudes de patente", "conteo"),
    "IP.PAT.RESD": ("solicitudes de patente", "conteo"),
    "MS.MIL.TOTL.P1": ("personas (personal militar)", "conteo"),
    "SE.ENR.PRIM.FM.ZS": ("razón de matrícula femenina a masculina (GPI)", "razon"),
    "SE.ENR.PRSC.FM.ZS": ("razón de matrícula femenina a masculina (GPI)", "razon"),
    "SE.ENR.SECO.FM.ZS": ("razón de matrícula femenina a masculina (GPI)", "razon"),
    "SE.PRE.ENRL.TC.ZS": ("alumnos por docente", "razon"),
    "SE.PRM.ENRL.TC.ZS": ("alumnos por docente", "razon"),
    "SE.SEC.ENRL.LO.TC.ZS": ("alumnos por docente", "razon"),
    "SE.SEC.ENRL.TC.ZS": ("alumnos por docente", "razon"),
    "SE.SEC.ENRL.UP.TC.ZS": ("alumnos por docente", "razon"),
    "SE.TER.ENRL.TC.ZS": ("alumnos por docente", "razon"),
    "SE.SEC.ENRL.GC": ("alumnos", "conteo"),
    "SE.SEC.ENRL.VO": ("alumnos", "conteo"),
    "SM.POP.TOTL": ("personas", "conteo"),
    "ST.INT.ARVL": ("llegadas turísticas internacionales", "conteo_flujos"),
    "ST.INT.DPRT": ("salidas turísticas internacionales", "conteo_flujos"),
}


def unidad_wdi(meta):
    """Solo patrones explícitos en el nombre o códigos revisados con definición original."""
    nombre = meta["Indicator Name"]
    parentesis = re.findall(r"\(([^()]*)\)", nombre)
    p = parentesis[-1].strip() if parentesis else ""
    if meta["Series Code"] in CURADAS:
        unidad, tipo = CURADAS[meta["Series Code"]]
        definicion = meta["Long definition"]
        # La primera oración queda preservada junto al título, sin traducir la cita.
        literal = definicion.split(". ", 1)[0].strip()
        return {"unidad": unidad, "tipo_medida": tipo, "cita_literal": literal,
                "campo_cita": "Long definition", "metodo": "correspondencia revisada del indicador y su definición"}
    if "%" in p:
        return {"unidad": p[p.index("%"):], "tipo_medida":"porcentaje", "cita_literal":nombre,
                "campo_cita":"Indicator Name", "metodo":"unidad explícita en el nombre original"}
    moneda = re.search(r"(?:current|constant \d{4}) US\$|\bUS\$", p)
    if moneda:
        resultado = {"unidad":moneda.group(), "tipo_medida":"monetaria", "cita_literal":nombre,
                     "campo_cita":"Indicator Name", "metodo":"unidad explícita en el nombre original"}
        base = re.search(r"constant (\d{4}) US\$", p)
        if base:
            resultado["anio_base"] = base.group(1)
        return resultado
    if re.fullmatch(r"1=low to [56]=high", p):
        return {"unidad": f"puntuación ordinal ({p})", "tipo_medida":"ordinal", "calculo_cambio_permitido":False,
                "cita_literal":nombre,"campo_cita":"Indicator Name","metodo":"escala publicada, no tasa ni razón"}
    if re.fullmatch(r"\d{4}\s*=\s*100", p):
        return {"unidad":f"índice ({p})","anio_base":p[:4],"tipo_medida":"indice",
                "cita_literal":nombre,"campo_cita":"Indicator Name","metodo":"base explícita del índice"}
    if p == "maximum value in 2004 = 100":
        return {"unidad":f"índice ({p})","tipo_medida":"indice",
                "cita_literal":nombre,"campo_cita":"Indicator Name","metodo":"normalización publicada; no se atribuye año base temporal"}
    if p in {"hours per week","days","number of cases","TEU: 20 foot equivalent units","national estimate, per 100,000 live births"} or p.startswith(("per 1,000 ","per 100,000 ","per million ","liters of pure alcohol")):
        return {"unidad":p,"tipo_medida":"medida_publicada","cita_literal":nombre,
                "campo_cita":"Indicator Name","metodo":"unidad y denominador explícitos del nombre"}
    return None


def preparar():
    estados = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    grupos = {}
    curacion = json.loads((RAIZ / "data/curacion_unidades_wdi.json").read_text(encoding="utf-8"))
    if curacion["sha256_datos"] != estados["WB_WDI"]["sha256"]:
        raise ValueError("La curación de unidades naturales pertenece a otra versión de WDI; revisar las definiciones.")
    for fid in ("WB_WDI","WB_INFLACION"):
        estado = estados[fid]
        if huella(RAIZ / estado["ruta_local"]) != estado["sha256"]:
            raise ValueError(f"El original de {fid} no coincide con su adquisición.")
        grupos[fid] = {"sha256_datos":estado["sha256"],"variables":{}}
    with closing(conectar_lectura()) as c:
        metas = {r["indicador_codigo"]:dict(r) for r in c.execute("SELECT * FROM metadatos WHERE fuente_id='WB_WDI' AND atributo='WDISeries.csv'")}
        agregadas = {r["indicador_codigo"]:dict(r) for r in c.execute(
            "SELECT * FROM series WHERE fuente_id='WB_INFLACION' AND ubicacion LIKE 'hoja Aggregate; fila %' "
            "AND EXISTS(SELECT 1 FROM observaciones o WHERE o.fuente_id=series.fuente_id AND o.serie_id=series.serie_id)")}
    pendientes_wdi = []
    with ZipFile(RAIZ / estados["WB_WDI"]["ruta_local"]) as z:
        miembro = next(n for n in z.namelist() if n.endswith("WDISeries.csv"))
        with z.open(miembro) as bruto, io.TextIOWrapper(bruto,encoding="utf-8-sig",newline="") as texto:
            for meta in csv.DictReader(texto):
                codigo = meta["Series Code"]
                if codigo not in metas or meta["Unit of measure"].strip():
                    continue
                if codigo in CURADAS:
                    revisada = curacion["variables"][codigo]
                    if (revisada["nombre_original"] != meta["Indicator Name"] or
                            revisada["sha256_definicion_larga"] != hashlib.sha256(meta["Long definition"].encode("utf-8")).hexdigest() or
                            (revisada["unidad"],revisada["tipo_medida"]) != CURADAS[codigo]):
                        raise ValueError(f"Cambió una definición revisada: {codigo}.")
                extra = unidad_wdi(meta)
                if not extra:
                    pendientes_wdi.append(codigo)
                    continue
                if extra["cita_literal"] not in meta[extra["campo_cita"]]:
                    raise ValueError(f"Cita de unidad no literal: {codigo}")
                r = metas[codigo]
                grupos["WB_WDI"]["variables"][codigo] = {**extra,"nombre_original":meta["Indicator Name"],
                    "registro_id":r["registro_id"],"ubicacion_definicion":r["ubicacion"],
                    "url_definicion":estados["WB_WDI"]["url_descarga"],"sha256_definicion":estados["WB_WDI"]["sha256"],
                    "fecha_revision":"2026-12-15","unidad_original_metadatos":meta["Unit of measure"]}
    ruta_excel = RAIZ / estados["WB_INFLACION"]["ruta_local"]
    libro = openpyxl.load_workbook(ruta_excel,read_only=True,data_only=True)
    try:
        hoja = libro["Aggregate"]
        nota = str(libro["top"]["D33"].value)
        if "all the inflation rates are based on changes in annual averages" not in nota:
            raise ValueError("La nota metodológica del Excel cambió; revisar antes de asociar unidades.")
        filas = list(hoja.iter_rows(max_col=5,values_only=True))
        cabecera = None
        for i,row in enumerate(filas,1):
            if row[0] and i > 1 and str(row[0]).strip() != "(percent)":
                cabecera = i
            codigo = str(row[1] or "").strip()
            if codigo not in agregadas:
                continue
            if cabecera is None or filas[cabecera][0] != "(percent)":
                raise ValueError(f"No hay unidad explícita para el bloque de {codigo}.")
            r = agregadas[codigo]
            if r["ubicacion"] != f"hoja Aggregate; fila {i}":
                raise ValueError("La serie agregada no corresponde al mismo registro del Excel.")
            nombre = str(row[2]).strip()
            grupos["WB_INFLACION"]["variables"][codigo] = {"unidad":"%","tipo_medida":"porcentaje",
                "nombre_original":nombre,"registro_id":r["registro_id"],"ubicacion_definicion":r["ubicacion"],
                "cita_literal":"(percent)","campo_cita":f"Aggregate!A{cabecera+1}",
                "metodo":"encabezado de bloque y nota metodológica del Excel original",
                "nota_metodologica":nota,"referencia_nota":"top!D33","agregacion_original":str(row[3]),
                "descripcion_ambito_original":nombre,"codigo_ambito_en_identificador":codigo.split("_")[1],
                "url_definicion":estados["WB_INFLACION"]["url_descarga"],
                "sha256_definicion":estados["WB_INFLACION"]["sha256"],"fecha_revision":"2026-12-15"}
        if set(agregadas) != set(grupos["WB_INFLACION"]["variables"]):
            raise ValueError("No se cubren todas las series agregadas con encabezados verificados.")
    finally:
        libro.close()
    datos = {"esquema":"economic-rag-unidades-documentadas-v1","fecha":"2026-12-15","fuentes":grupos,
             "pendientes_wdi":pendientes_wdi,"api_utilizada":False,
             "limite":"Complementos de los originales; no cambian cifras, escalas físicas ni registros SQL."}
    guardar_json(SALIDA,datos)
    print(json.dumps({"unidades_por_fuente":{k:len(v["variables"]) for k,v in grupos.items()},"pendientes_wdi":pendientes_wdi},ensure_ascii=False))
    return datos


if __name__ == "__main__":
    preparar()
