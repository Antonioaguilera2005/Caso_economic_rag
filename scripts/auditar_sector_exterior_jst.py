"""Audita 54 series de sector exterior, sus ausencias y restricciones de comparación."""

import json
from contextlib import closing

try:
    from .auditoria_jst import contrastar_indicadores
    from .base_series import conectar_lectura
    from .consulta_series import consultar_serie, calcular_cambio, ErrorConsulta
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
except ImportError:
    from auditoria_jst import contrastar_indicadores
    from base_series import conectar_lectura
    from consulta_series import consultar_serie, calcular_cambio, ErrorConsulta
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json

CARPETA = PROCESADOS / "revision_sector_exterior_jst"
CASOS = RAIZ / "data/evaluacion_sector_exterior_jst.json"


def auditar():
    datos = contrastar_indicadores(("ca", "imports", "exports"), CASOS)
    with closing(conectar_lectura()) as conexion:
        r = consultar_serie(conexion, "JST_R6", "exports", "1996", "1998", territorio_codigo="BEL")
        calcular_cambio(r, "1996", "1997")
        try:
            calcular_cambio(r, "1997", "1998")
        except ErrorConsulta as error:
            if "comparabilidad" not in str(error):
                raise
        else:
            raise ValueError("No se bloqueó un cálculo que cruza la nota Bélgica-Luxemburgo.")
        r = consultar_serie(conexion, "JST_R6", "ca", "2019", "2020", territorio_codigo="USA")
        if calcular_cambio(r, "2019", "2020")["variacion_relativa_pct"] is not None:
            raise ValueError("Se generó una tasa relativa sobre un saldo inicial negativo.")
        if consultar_serie(conexion, "JST_R6", "tloans", "2020", "2020", territorio_codigo="DEU")["serie"]["unidad"]:
            raise ValueError("La unidad del sector exterior se propagó a préstamos sin revisar.")
    datos.update(cambio_entre_ambitos_bloqueado=True, variacion_relativa_sobre_saldo_negativo_bloqueada=True,
                 unidades_no_propagadas_a_indicadores_sin_revision=["DEU:tloans"])
    destino = CARPETA / "referencias.json"
    if destino.exists() and json.loads(destino.read_text(encoding="utf-8")) != datos:
        raise ValueError("No se sustituyen las referencias ya fijadas de esta revisión.")
    if not destino.exists():
        CARPETA.mkdir(parents=True, exist_ok=True)
        guardar_json(destino, datos)
    print(json.dumps({"pares": len(datos["pares_revisados"]), "valores_verificados": len(datos["valores_contrastados"]),
                      "ausencias": len(datos["ausencias_contrastadas"]), "referencias_evaluacion": len(datos["consultas"])}, ensure_ascii=False))
    return datos


if __name__ == "__main__":
    auditar()
