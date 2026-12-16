"""Vincula el JSON validado con los derivados equivalentes y comprueba su uso sin API."""

import json
from contextlib import closing

try:
    from .base_series import CARPETA_BD, TABLAS, conectar_lectura
    from .construir_csv_maestro import PROCESADOS, leer_control
    from .construir_json_maestro import guardar_json
    from .consulta_series import consultar_serie
    from .descargar_fuentes import huella
    from .preparar_base_documental import preparar, verificar_corpus
except ImportError:
    from base_series import CARPETA_BD, TABLAS, conectar_lectura
    from construir_csv_maestro import PROCESADOS, leer_control
    from construir_json_maestro import guardar_json
    from consulta_series import consultar_serie
    from descargar_fuentes import huella
    from preparar_base_documental import preparar, verificar_corpus


def main():
    ruta, validacion = verificar_corpus()
    if validacion["formato"] != "JSON":
        raise ValueError("La integración debe utilizar ya el JSON maestro validado.")
    control = json.loads((PROCESADOS / "control_json_maestro.json").read_text(encoding="utf-8"))
    base = preparar()
    if base["sha256_corpus"] != validacion["identidad_registros"]:
        raise ValueError("La base documental pertenece a otro contenido.")
    fragmentos = leer_control(PROCESADOS / "control_fragmentos.csv")
    if (fragmentos["sha256_corpus"] != validacion["identidad_registros"]
            or huella(PROCESADOS / "fragmentos_documentales.csv") != control["sha256_csv_fragmentos"]):
        raise ValueError("Los fragmentos existentes no coinciden con los incluidos en JSON.")
    with closing(conectar_lectura()) as conexion:
        sqlite = dict(conexion.execute("SELECT campo,valor FROM control_ingesta"))
        if sqlite["sha256_corpus"] != validacion["identidad_registros"]:
            raise ValueError("SQLite pertenece a otro contenido.")
        for tipo in TABLAS:
            if (sqlite[f"sha256_filas:{tipo}"] != control["sha256_filas_por_tipo"][tipo]
                    or int(sqlite[f"filas:{tipo}"]) != control["por_tipo"][tipo]):
                raise ValueError(f"No coincide el contenido declarado de SQLite y JSON: {tipo}")
        ejemplo = consultar_serie(conexion, "WB_WDI", "SL.UEM.TOTL.NE.ZS", "2008", "2015", territorio_codigo="ESP")
        if len(ejemplo["resultados"]) != 8 or any(r["estado_resultado"] != "disponible" for r in ejemplo["resultados"]):
            raise ValueError("La consulta de comprobación no devuelve todos los periodos.")
    vinculo = {"resultado": "correcto", "json_maestro": ruta.name, "sha256_json": validacion["sha256_json"],
               "identidad_registros": validacion["identidad_registros"],
               "sqlite": "series_economicas.sqlite", "huellas_de_filas_de_seis_tablas_equivalentes": True,
               "base_documental": "base_documental.csv", "fragmentos_incluidos_en_json_equivalentes": True,
               "periodos_consulta_sqlite_comprobados": 8,
               "nota": "Se comparan las huellas de contenido declaradas en la auditoría previa de SQLite con la validación completa del JSON; no se repite la auditoría física de SQLite."}
    guardar_json(CARPETA_BD / "vinculo_json_maestro.json", vinculo)
    print("Integración correcta: JSON principal, base documental reutilizada, fragmentos equivalentes y consulta SQLite operativa.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
