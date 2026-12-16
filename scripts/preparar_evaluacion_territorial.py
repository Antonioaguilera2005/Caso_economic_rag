"""Contrasta series JST por país con celdas del Excel y fija referencias sin API."""

import json
from contextlib import closing
from decimal import Decimal

import openpyxl

try:
    from .base_series import conectar_lectura
    from .consulta_series import consultar_serie
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .preparar_evaluacion_unidades import celdas_originales, mismo_numero_excel
    from .preparar_unidades_territoriales import preparar
except ImportError:
    from base_series import conectar_lectura
    from consulta_series import consultar_serie
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from preparar_evaluacion_unidades import celdas_originales, mismo_numero_excel
    from preparar_unidades_territoriales import preparar

CASOS = RAIZ / "data/evaluacion_unidades_territoriales.json"
CARPETA = PROCESADOS / "revision_territorial"


def preparar_referencias():
    revision = preparar()
    casos = json.loads(CASOS.read_text(encoding="utf-8"))["casos"]
    manifiesto = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    ruta = RAIZ / manifiesto["JST_R6"]["ruta_local"]
    libro = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    celdas = {}
    try:
        hoja = libro.sheetnames[0]
        filas = libro[hoja].iter_rows()
        cabecera = {c.value: c.column - 1 for c in next(filas)}
        for numero_fila, fila in enumerate(filas, 2):
            pais, periodo = fila[cabecera["iso"]].value, str(fila[cabecera["year"]].value)
            if pais not in revision["territorios"]:
                continue
            for indicador in revision["territorios"][pais]["variables"]:
                celda = fila[cabecera[indicador]]
                coordenada = f"{openpyxl.utils.get_column_letter(cabecera[indicador]+1)}{numero_fila}"
                celdas[pais, indicador, periodo] = (coordenada, celda.value)
    finally:
        libro.close()
    xml = celdas_originales(ruta, hoja)
    referencias, auditoria, valores = [], [], []
    with closing(conectar_lectura()) as conexion:
        for pais, territorio in revision["territorios"].items():
            for indicador, unidad in territorio["variables"].items():
                r = consultar_serie(conexion, "JST_R6", indicador, "2019", "2020", territorio_codigo=pais)
                if r["serie"]["unidad"] != unidad["unidad"] or r["serie"]["seleccion_original"]["unidad"]:
                    raise ValueError("La unidad territorial no coincide o cambió la selección física.")
                auditoria.append({"pais": pais, "indicador": indicador, "unidad": unidad["unidad"],
                                  "referencias_unidad": r["resultados"][0]["referencias_metadatos_complementarios"]})
                valores.extend((pais, indicador, f) for f in r["resultados"])
        tmort = consultar_serie(conexion, "JST_R6", "tmort", "1984", "1986", territorio_codigo="ESP")
        valores.extend(("ESP", "tmort", f) for f in tmort["resultados"])
        for caso in casos:
            for q in caso.get("consultas", []):
                referencias.append({"caso": caso["id"], "fuente_id": q["fuente_id"], "indicador_codigo": q["indicador_codigo"],
                                    "resultado": consultar_serie(conexion, **q)})
        for pais in ("DEU", "USA"):
            r = consultar_serie(conexion, "JST_R6", "gdp", "2020", "2020", territorio_codigo=pais)
            if r["serie"]["unidad"]:
                raise ValueError("Una unidad se propagó a un país no revisado.")
    comprobados, ausentes = [], []
    for pais, indicador, fila in valores:
        coordenada, valor = celdas[pais, indicador, fila["periodo"]]
        if fila["estado_resultado"] != "disponible":
            if valor is not None:
                raise ValueError("El Excel contiene un número que la consulta no recuperó.")
            ausentes.append({"pais": pais, "indicador": indicador, "periodo": fila["periodo"], "celda": coordenada})
            continue
        literal = xml[coordenada]
        if not mismo_numero_excel(literal, fila["valor"]):
            raise ValueError("Se alteró el valor tipado del Excel original.")
        comprobados.append({"pais": pais, "indicador": indicador, "periodo": fila["periodo"], "celda": coordenada,
                            "literal_xml": literal, "valor_corpus": fila["valor"], "registro_id": fila["registro_id"],
                            "identidad_binaria_float64": True, "igualdad_decimal_literal": Decimal(literal) == Decimal(fila["valor"])})
    numeros = {f["periodo"]: Decimal(f["valor"]) for f in tmort["resultados"]}
    media = (numeros["1984"] + numeros["1986"]) / 2
    datos = {"sha256_casos": huella(CASOS), "sha256_curacion": huella(RAIZ / "data/jst_unidades_territoriales.json"),
        "sha256_datos": revision["sha256_datos"], "sha256_metadatos": huella(PROCESADOS / "metadatos_enriquecidos.json"),
        "consultas": referencias, "pares_revisados": auditoria, "valores_contrastados": comprobados, "ausencias_contrastadas": ausentes,
        "comparacion_tmort_1985": {"valor_publicado": str(numeros["1985"]), "media_decimal_extremos": str(media),
            "diferencia": str(numeros["1985"] - media), "referencia_documental": "JST_METODOLOGIA:160",
            "limite": "El documento declara un promedio; el literal almacenado difiere en 0,5 de la media decimal de 1984 y 1986. No se corrige el original ni se afirma que la causa de la diferencia esté acreditada."},
        "selecciones_originales_preservadas": True, "unidades_no_propagadas_a_paises_sin_revision": ["DEU", "USA"], "api_utilizada": False}
    destino = CARPETA / "referencias.json"
    if destino.exists() and json.loads(destino.read_text(encoding="utf-8")) != datos:
        raise ValueError("No se sustituyen las referencias ya fijadas de esta revisión.")
    if not destino.exists():
        guardar_json(destino, datos)
    print(json.dumps({"pares_revisados": len(auditoria), "valores_verificados": len(comprobados), "ausencias": len(ausentes),
                      "referencias_evaluacion": len(referencias), "comparacion_tmort_1985": datos["comparacion_tmort_1985"]}, ensure_ascii=False))
    return datos


if __name__ == "__main__":
    preparar_referencias()
