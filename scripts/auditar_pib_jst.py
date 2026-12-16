"""Contrasta todos los periodos del PIB JST de 18 países y fija referencias sin API."""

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

CARPETA = PROCESADOS / "revision_pib_jst"
CASOS = RAIZ / "data/evaluacion_pib_jst.json"


def auditar():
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
            codigo, periodo = fila[columnas["iso"]].value, str(fila[columnas["year"]].value)
            clave = codigo, periodo
            if clave in celdas:
                raise ValueError("El Excel contiene un país y periodo duplicados.")
            celdas[clave] = (f"{openpyxl.utils.get_column_letter(columnas['gdp']+1)}{numero}", fila[columnas["gdp"]].value)
    finally:
        libro.close()
    xml = celdas_originales(ruta, hoja)
    comprobados, ausentes, pares, referencias = [], [], [], []
    casos = json.loads(CASOS.read_text(encoding="utf-8"))["casos"]
    with closing(conectar_lectura()) as conexion:
        paises = {r[0] for r in conexion.execute("SELECT DISTINCT territorio_codigo FROM catalogo_series WHERE fuente_id='JST_R6' AND indicador_codigo='gdp'")}
        revisados = {c for c, t in curacion["territorios"].items() if "gdp" in t["variables"]}
        if paises != revisados:
            raise ValueError("Los países de gdp no coinciden con las unidades revisadas.")
        for pais in sorted(paises):
            unidad = curacion["territorios"][pais]["variables"]["gdp"]["unidad"]
            resultado = consultar_serie(conexion, "JST_R6", "gdp", "1870", "2020", territorio_codigo=pais)
            if resultado["serie"]["unidad"] != unidad or resultado["serie"]["seleccion_original"]["unidad"]:
                raise ValueError("Cambió la unidad o la selección física del indicador.")
            pares.append({"pais": pais, "indicador": "gdp", "unidad": unidad,
                          "referencias_unidad": resultado["resultados"][0]["referencias_metadatos_complementarios"]})
            for fila in resultado["resultados"]:
                coordenada, valor = celdas.get((pais, fila["periodo"]), (None, None))
                if fila["estado_resultado"] != "disponible":
                    if valor is not None:
                        raise ValueError("No se recuperó un dato de PIB presente en el Excel.")
                    ausentes.append({"pais": pais, "periodo": fila["periodo"], "celda": coordenada, "estado": fila["estado_resultado"]})
                    continue
                if valor is None:
                    raise ValueError("Se presentó como disponible una celda vacía.")
                literal = xml[coordenada]
                if not mismo_numero_excel(literal, fila["valor"]):
                    raise ValueError("Se alteró el valor tipado del Excel original.")
                comprobados.append({"pais": pais, "periodo": fila["periodo"], "celda": coordenada,
                    "literal_xml": literal, "valor_corpus": fila["valor"], "registro_id": fila["registro_id"],
                    "identidad_binaria_float64": True, "igualdad_decimal_literal": Decimal(literal) == Decimal(fila["valor"])})
        for caso in casos:
            for consulta in caso.get("consultas", []):
                referencias.append({"caso": caso["id"], "fuente_id": "JST_R6", "indicador_codigo": "gdp",
                                    "resultado": consultar_serie(conexion, **consulta)})
        for pais in ("DEU", "USA"):
            if consultar_serie(conexion, "JST_R6", "ca", "2020", "2020", territorio_codigo=pais)["serie"]["unidad"]:
                raise ValueError("La unidad del PIB se propagó a la cuenta corriente no revisada.")
    datos = {"sha256_casos": huella(CASOS), "sha256_curaciones": curacion["curaciones"], "sha256_datos": curacion["sha256_datos"],
        "sha256_metadatos": huella(PROCESADOS / "metadatos_enriquecidos.json"), "consultas": referencias, "pares_revisados": pares,
        "valores_contrastados": comprobados, "ausencias_contrastadas": ausentes, "periodos": {"desde": "1870", "hasta": "2020"},
        "paises": len(paises), "periodos_por_pais": 151, "selecciones_originales_preservadas": True,
        "unidades_no_propagadas_a_indicadores_sin_revision": ["DEU:ca", "USA:ca"], "api_utilizada": False}
    destino = CARPETA / "referencias.json"
    if destino.exists() and json.loads(destino.read_text(encoding="utf-8")) != datos:
        raise ValueError("No se sustituyen las referencias ya fijadas de esta revisión.")
    if not destino.exists():
        CARPETA.mkdir(parents=True, exist_ok=True)
        guardar_json(destino, datos)
    print(json.dumps({"paises": len(paises), "valores_verificados": len(comprobados), "ausencias": len(ausentes),
                      "referencias_evaluacion": len(referencias)}, ensure_ascii=False))
    return datos


if __name__ == "__main__":
    auditar()
