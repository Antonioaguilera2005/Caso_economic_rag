"""Contrasta series JST contra celdas del Excel sin conversiones ni llamadas de API."""

import json
from contextlib import closing
from decimal import Decimal

import openpyxl

try:
    from .base_series import conectar_lectura
    from .consulta_series import consultar_serie
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .descargar_fuentes import huella
    from .preparar_evaluacion_unidades import celdas_originales, mismo_numero_excel
    from .preparar_unidades_territoriales import preparar
except ImportError:
    from base_series import conectar_lectura
    from consulta_series import consultar_serie
    from construir_csv_maestro import RAIZ, PROCESADOS
    from descargar_fuentes import huella
    from preparar_evaluacion_unidades import celdas_originales, mismo_numero_excel
    from preparar_unidades_territoriales import preparar


def contrastar_indicadores(indicadores, ruta_casos, exigir_unidades_territoriales=True):
    curacion = preparar()
    manifiesto = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    ruta = RAIZ / manifiesto["JST_R6"]["ruta_local"]
    libro = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    celdas = {}
    try:
        hoja = libro.sheetnames[0]
        filas = libro[hoja].iter_rows()
        columnas = {c.value: i for i, c in enumerate(next(filas))}
        for numero, fila in enumerate(filas, 2):
            pais, periodo = fila[columnas["iso"]].value, str(fila[columnas["year"]].value)
            for indicador in indicadores:
                clave = pais, indicador, periodo
                if clave in celdas:
                    raise ValueError("País, indicador y periodo duplicados en el Excel.")
                celda = f"{openpyxl.utils.get_column_letter(columnas[indicador]+1)}{numero}"
                celdas[clave] = celda, fila[columnas[indicador]].value
    finally:
        libro.close()
    xml = celdas_originales(ruta, hoja)
    comprobados, ausentes, pares, referencias = [], [], [], []
    casos = json.loads(ruta_casos.read_text(encoding="utf-8"))["casos"]
    with closing(conectar_lectura()) as conexion:
        for indicador in indicadores:
            paises = {r[0] for r in conexion.execute("SELECT DISTINCT territorio_codigo FROM catalogo_series WHERE fuente_id='JST_R6' AND indicador_codigo=?", (indicador,))}
            revisados = {c for c, t in curacion["territorios"].items() if indicador in t["variables"]}
            if len(paises) != 18 or (exigir_unidades_territoriales and paises != revisados):
                raise ValueError("La cobertura de países no coincide con las unidades revisadas.")
            for pais in sorted(paises):
                r = consultar_serie(conexion, "JST_R6", indicador, "1870", "2020", territorio_codigo=pais)
                unidad = (curacion["territorios"][pais]["variables"][indicador]["unidad"] if pais in revisados
                          else r["serie"].get("metadatos_complementarios", {}).get("unidad"))
                if r["serie"]["unidad"] != unidad or r["serie"]["seleccion_original"]["unidad"]:
                    raise ValueError("Unidad resuelta o selección física incorrectas.")
                pares.append({"pais": pais, "indicador": indicador, "unidad": unidad})
                for fila in r["resultados"]:
                    celda, valor = celdas[pais, indicador, fila["periodo"]]
                    if fila["estado_resultado"] != "disponible":
                        if valor is not None:
                            raise ValueError("Se perdió un dato disponible del Excel.")
                        ausentes.append({"pais": pais, "indicador": indicador, "periodo": fila["periodo"], "celda": celda, "estado": fila["estado_resultado"]})
                        continue
                    literal = xml[celda]
                    if valor is None or not mismo_numero_excel(literal, fila["valor"]):
                        raise ValueError("Valor ausente o distinto del número tipado en el Excel.")
                    comprobados.append({"pais": pais, "indicador": indicador, "periodo": fila["periodo"], "celda": celda,
                        "literal_xml": literal, "valor_corpus": fila["valor"], "registro_id": fila["registro_id"],
                        "identidad_binaria_float64": True, "igualdad_decimal_literal": Decimal(literal) == Decimal(fila["valor"])})
        for caso in casos:
            for consulta in caso.get("consultas", []):
                referencias.append({"caso": caso["id"], "fuente_id": consulta["fuente_id"], "indicador_codigo": consulta["indicador_codigo"],
                                    "resultado": consultar_serie(conexion, **consulta)})
    return {"sha256_casos": huella(ruta_casos), "sha256_curaciones": curacion["curaciones"], "sha256_datos": curacion["sha256_datos"],
        "sha256_metadatos": huella(PROCESADOS / "metadatos_enriquecidos.json"), "consultas": referencias, "pares_revisados": pares,
        "valores_contrastados": comprobados, "ausencias_contrastadas": ausentes, "periodos": {"desde": "1870", "hasta": "2020"},
        "paises": 18, "periodos_por_pais": 151, "selecciones_originales_preservadas": True, "api_utilizada": False}
