"""Contrasta todos los códigos de paridad con el Excel, conservando ceros y ausencias."""

import json
from collections import Counter
from contextlib import closing
from decimal import Decimal

import openpyxl

try:
    from .base_series import conectar_lectura
    from .consulta_series import consultar_serie, calcular_cambio, ErrorConsulta
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .preparar_evaluacion_unidades import celdas_originales
except ImportError:
    from base_series import conectar_lectura
    from consulta_series import consultar_serie, calcular_cambio, ErrorConsulta
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from preparar_evaluacion_unidades import celdas_originales

CARPETA = PROCESADOS / "revision_paridades_jst"
CASOS = RAIZ / "data/evaluacion_paridades_jst.json"
INDICADORES = ("peg", "peg_strict")


def auditar():
    manifiesto = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    ruta = RAIZ / manifiesto["JST_R6"]["ruta_local"]
    if huella(ruta) != manifiesto["JST_R6"]["sha256"]:
        raise ValueError("El original Excel ha cambiado.")
    libro = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    celdas = {}
    try:
        hoja = libro.sheetnames[0]
        filas = libro[hoja].iter_rows()
        columnas = {c.value: i for i, c in enumerate(next(filas))}
        for numero, fila in enumerate(filas, 2):
            pais, periodo = fila[columnas["iso"]].value, str(fila[columnas["year"]].value)
            for indicador in INDICADORES:
                clave = pais, indicador, periodo
                if clave in celdas:
                    raise ValueError("País, indicador y periodo duplicados en el Excel.")
                celda = f"{openpyxl.utils.get_column_letter(columnas[indicador]+1)}{numero}"
                celdas[clave] = celda, fila[columnas[indicador]].value
    finally:
        libro.close()
    xml = celdas_originales(ruta, hoja)
    pares, comprobados, ausentes, referencias, conteos = [], [], [], [], Counter()
    casos = json.loads(CASOS.read_text(encoding="utf-8"))["casos"]
    with closing(conectar_lectura()) as conexion:
        for indicador in INDICADORES:
            paises = [f[0] for f in conexion.execute("SELECT DISTINCT territorio_codigo FROM catalogo_series WHERE fuente_id='JST_R6' AND indicador_codigo=? ORDER BY territorio_codigo", (indicador,))]
            if len(paises) != 18:
                raise ValueError("Cambió la cobertura de países de paridades.")
            for pais in paises:
                r = consultar_serie(conexion, "JST_R6", indicador, "1870", "2020", territorio_codigo=pais)
                if r["serie"]["unidad"] != "indicador binario (0/1)" or r["serie"]["seleccion_original"]["unidad"]:
                    raise ValueError("Unidad binaria o selección física incorrectas.")
                try:
                    calcular_cambio(r, "2019", "2020")
                except ErrorConsulta as error:
                    if "0/1" not in str(error) or "ordinal" in str(error):
                        raise ValueError("Restricción de crecimiento binario incorrecta.") from error
                else:
                    raise ValueError("Se permitió un crecimiento porcentual de un código.")
                pares.append({"pais": pais, "indicador": indicador, "unidad": r["serie"]["unidad"]})
                for fila in r["resultados"]:
                    celda, valor = celdas[pais, indicador, fila["periodo"]]
                    if fila["estado_resultado"] != "disponible":
                        if valor is not None:
                            raise ValueError("Se perdió un código disponible en el Excel.")
                        ausentes.append({"pais": pais, "indicador": indicador, "periodo": fila["periodo"], "celda": celda, "estado": fila["estado_resultado"]})
                        continue
                    literal = xml[celda]
                    if valor is None or Decimal(literal) != Decimal(fila["valor"]) or Decimal(literal) not in {Decimal(0), Decimal(1)}:
                        raise ValueError("Código no binario, alterado o presentado sin celda disponible.")
                    conteos[indicador + ":" + fila["valor"]] += 1
                    comprobados.append({"pais": pais, "indicador": indicador, "periodo": fila["periodo"], "celda": celda,
                        "literal_xml": literal, "valor_corpus": fila["valor"], "registro_id": fila["registro_id"], "igualdad_decimal_exacta": True})
        for caso in casos:
            for consulta in caso.get("consultas", []):
                referencias.append({"caso": caso["id"], "fuente_id": "JST_R6", "indicador_codigo": consulta["indicador_codigo"],
                                    "resultado": consultar_serie(conexion, **consulta)})
        if consultar_serie(conexion, "JST_R6", "pop", "2020", "2020", territorio_codigo="ESP")["serie"]["unidad"]:
            raise ValueError("La unidad binaria se propagó a la población no revisada.")
    datos = {"sha256_casos": huella(CASOS), "sha256_datos": manifiesto["JST_R6"]["sha256"],
        "sha256_metadatos": huella(PROCESADOS / "metadatos_enriquecidos.json"), "consultas": referencias, "pares_revisados": pares,
        "valores_contrastados": comprobados, "ausencias_contrastadas": ausentes, "conteos_binarios": dict(conteos),
        "periodos": {"desde": "1870", "hasta": "2020"}, "selecciones_originales_preservadas": True,
        "codigos_cero_no_tratados_como_ausencia": True, "crecimiento_porcentual_bloqueado": True, "api_utilizada": False}
    destino = CARPETA / "referencias.json"
    if destino.exists() and json.loads(destino.read_text(encoding="utf-8")) != datos:
        raise ValueError("No se sustituyen las referencias ya fijadas de esta revisión.")
    if not destino.exists():
        CARPETA.mkdir(parents=True, exist_ok=True)
        guardar_json(destino, datos)
    print(json.dumps({"pares": len(pares), "valores_verificados": len(comprobados), "ausencias": len(ausentes), "conteos": dict(conteos)}, ensure_ascii=False))
    return datos


if __name__ == "__main__":
    auditar()
