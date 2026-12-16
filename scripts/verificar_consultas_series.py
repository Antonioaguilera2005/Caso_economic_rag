"""Contrasta cinco consultas SQLite con valores de sus ZIP, CSV y Excel originales."""

import csv
import io
from contextlib import closing
from decimal import Decimal
import hashlib
from zipfile import ZipFile

from openpyxl import load_workbook

try:
    from .base_series import DIMENSIONES, conectar_lectura
    from .construir_csv_maestro import PROCESADOS
    from .consulta_series import ErrorConsulta, calcular_cambio, consultar_serie, exportar_resultado
    from .csv_comun import numero
    from .descargar_fuentes import destino_seguro, huella
except ImportError:
    from base_series import DIMENSIONES, conectar_lectura
    from construir_csv_maestro import PROCESADOS
    from consulta_series import ErrorConsulta, calcular_cambio, consultar_serie, exportar_resultado
    from csv_comun import numero
    from descargar_fuentes import destino_seguro, huella

CASOS = [
    {"id": "paro_espana_2008_2015", "fuente_id": "WB_WDI", "indicador_codigo": "SL.UEM.TOTL.NE.ZS",
     "territorio_codigo": "ESP", "desde": "2008", "hasta": "2015"},
    {"id": "crecimiento_pib_espana_2019_2023", "fuente_id": "WB_WDI", "indicador_codigo": "NY.GDP.MKTP.KD.ZG",
     "territorio_codigo": "ESP", "desde": "2019", "hasta": "2023"},
    {"id": "crecimiento_pib_mundial_2019_2023", "fuente_id": "WB_WDI", "indicador_codigo": "NY.GDP.MKTP.KD.ZG",
     "territorio_codigo": "WLD", "desde": "2019", "hasta": "2023"},
    {"id": "paro_epa_espana_2008_2015_trimestral", "fuente_id": "INE_EPA_PARO_65334", "indicador_codigo": "tasa_paro_EPA",
     "territorio_nombre": "Total Nacional", "desde": "2008T1", "hasta": "2015T4", "filtros": {"sexo": "Ambos sexos", "edad": "Total"}},
    {"id": "pib_habitante_maddison_espana_2019_2022", "fuente_id": "MPD_2023", "indicador_codigo": "gdppc",
     "territorio_codigo": "ESP", "desde": "2019", "hasta": "2022"},
]


def valores_wdi(ruta, indicador, territorio):
    with ZipFile(ruta) as paquete, io.TextIOWrapper(paquete.open("WDICSV.csv"), encoding="utf-8-sig", newline="") as texto:
        for fila in csv.DictReader(texto):
            if fila["Country Code"] == territorio and fila["Indicator Code"] == indicador:
                return {p: numero(v) for p, v in fila.items() if p.isdigit()}
    raise ValueError("La serie WDI no aparece en el original.")


def valores_ine(ruta):
    salida = {}
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        for fila in csv.DictReader(archivo, delimiter=";"):
            if (fila["Comunidades y Ciudades Autónomas"], fila["Sexo"], fila["Edad"]) == ("Total Nacional", "Ambos sexos", "Total"):
                if fila["Periodo"] in salida:
                    raise ValueError("Periodo repetido en el original INE.")
                salida[fila["Periodo"]] = numero(fila["Total"], coma_decimal=True)
    return salida


def valores_maddison(ruta):
    libro = load_workbook(ruta, read_only=True, data_only=False)
    try:
        filas = libro["Full data"].iter_rows(values_only=True)
        cabecera = next(filas)
        indices = {nombre: i for i, nombre in enumerate(cabecera)}
        salida = {}
        for fila in filas:
            if fila[indices["countrycode"]] == "ESP":
                p = str(int(fila[indices["year"]]))
                if p in salida:
                    raise ValueError("Periodo repetido en el original Maddison.")
                salida[p] = numero(fila[indices["gdppc"]])
        return salida
    finally:
        libro.close()


def escribir_csv(ruta, filas):
    with ruta.open("w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]), delimiter=";", lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def comprobar_catalogo_directo(conexion):
    total = 0
    for entrada in conexion.execute("SELECT * FROM series_directas"):
        original = None
        for tabla in ("observaciones", "ausencias", "categorias"):
            original = conexion.execute(f"SELECT * FROM {tabla} WHERE registro_id=?", (entrada["registro_id"],)).fetchone()
            if original is not None:
                break
        if original is None:
            raise ValueError("El catálogo directo referencia un registro inexistente.")
        dimensiones = tuple(original[k] or "" for k in DIMENSIONES)
        if dimensiones != tuple(entrada[k] or "" for k in DIMENSIONES):
            raise ValueError("El catálogo directo contradice las dimensiones originales.")
        if entrada["clave"] != hashlib.sha256(repr(dimensiones).encode("utf-8")).hexdigest():
            raise ValueError("Clave incoherente en el catálogo directo.")
        for k in ("ubicacion", "texto", "notas"):
            if (entrada[k] or "") != (original[k] or ""):
                raise ValueError("Referencia de catálogo directo alterada.")
        total += 1
    return total


def main():
    carpeta = PROCESADOS / "consultas_series"
    carpeta.mkdir(exist_ok=True)
    verificados, cambios, casos_control = {}, [], []
    with closing(conectar_lectura()) as conexion:
        directas = comprobar_catalogo_directo(conexion)
        for caso in CASOS:
            argumentos = {k: v for k, v in caso.items() if k != "id"}
            resultado = consultar_serie(conexion, **argumentos)
            fuente = resultado["fuente"]
            ruta = destino_seguro(fuente["ubicacion"])
            if fuente["fuente_id"] not in verificados:
                if huella(ruta) != fuente["sha256_origen"]:
                    raise ValueError("Ha cambiado uno de los originales de contraste.")
                verificados[fuente["fuente_id"]] = True
            if caso["fuente_id"] == "WB_WDI":
                original = valores_wdi(ruta, caso["indicador_codigo"], caso["territorio_codigo"])
            elif caso["fuente_id"].startswith("INE_"):
                original = valores_ine(ruta)
            else:
                original = valores_maddison(ruta)
            for fila in resultado["resultados"]:
                valor = original.get(fila["periodo"])
                if valor is None:
                    if fila["estado_resultado"] == "disponible":
                        raise ValueError("SQLite devuelve una cifra ausente del original.")
                elif fila["estado_resultado"] != "disponible" or Decimal(fila["valor"]) != Decimal(valor):
                    raise ValueError(f"No coincide con el original: {caso['id']}, {fila['periodo']}")
            exportar_resultado(resultado, carpeta / (caso["id"] + ".csv"))
            (carpeta / (caso["id"] + ".txt")).write_text(resultado["texto_evidencia"], encoding="utf-8")
            sql = "\n\n".join(f"-- Consulta {i}\n{c['sql']};" for i, c in enumerate(resultado["consultas"], 1))
            (carpeta / (caso["id"] + ".sql")).write_text(sql + "\n", encoding="utf-8")
            params = [{"consulta": i, "parametro": k, "tipo": type(v).__name__, "valor": v}
                      for i, c in enumerate(resultado["consultas"], 1) for k, v in c["parametros"].items()]
            escribir_csv(carpeta / (caso["id"] + ".parametros.csv"), params)
            # Contexto metodológico separado para que también pueda inspeccionarse en CSV.
            metadatos = []
            if resultado["definicion_indicador"]:
                m = resultado["definicion_indicador"]
                metadatos.append({k: m[k] or "" for k in ("registro_id", "atributo", "territorio_codigo", "periodo", "ubicacion", "texto")})
            for m in resultado["notas_metodologicas"]:
                metadatos.append({k: m[k] or "" for k in ("registro_id", "atributo", "territorio_codigo", "periodo", "ubicacion", "texto")})
            if metadatos:
                escribir_csv(carpeta / (caso["id"] + ".metadatos.csv"), metadatos)
            if caso["id"] == "paro_espana_2008_2015":
                cambio = calcular_cambio(resultado, caso["desde"], caso["hasta"])
                cambios.append({"caso": caso["id"], **{k: v for k, v in cambio.items() if k != "referencias"},
                                "referencias": "|".join(cambio["referencias"])})
            casos_control.append({"caso": caso["id"], "resultado": "correcto", "periodos": len(resultado["resultados"]),
                                  "valores_contrastados": sum(r["estado_resultado"] == "disponible" for r in resultado["resultados"]),
                                  "original": fuente["ubicacion"], "sha256_origen": fuente["sha256_origen"]})
            print(f"Consulta contrastada: {caso['id']}; {len(resultado['resultados'])} periodos.", flush=True)
        negativos = [
            ("indicador_inexistente", lambda: consultar_serie(conexion, "WB_WDI", "NO_EXISTE_EN_CORPUS", "2019", "2023", territorio_codigo="ESP"), "evidencia suficiente"),
            ("dimensiones_ambiguas", lambda: consultar_serie(conexion, "ESTAT_PARO", "une_rt_a", "2019", "2023", territorio_codigo="ES"), "varias series"),
            ("ruptura_base_poblacional", lambda: calcular_cambio(consultar_serie(conexion, "INE_EPA_PARO_65334", "tasa_paro_EPA", "2020T4", "2021T1",
                    territorio_nombre="Total Nacional", filtros={"sexo": "Ambos sexos", "edad": "Total"}), "2020T4", "2021T1"), "bases poblacionales"),
        ]
        for nombre, ejecutar, esperado in negativos:
            try:
                ejecutar()
            except ErrorConsulta as error:
                if esperado not in str(error):
                    raise
                casos_control.append({"caso": nombre, "resultado": "rechazo_correcto", "periodos": "",
                                      "valores_contrastados": 0, "original": "", "sha256_origen": ""})
            else:
                raise ValueError(f"No se rechazó el caso {nombre}.")
        casos_control.append({"caso": "catalogo_directo", "resultado": "correcto", "periodos": "",
                              "valores_contrastados": directas, "original": "Registros originales persistidos", "sha256_origen": ""})
    escribir_csv(carpeta / "validacion_consultas.csv", casos_control)
    escribir_csv(carpeta / "cambios_verificados.csv", cambios)
    print(f"Verificadas {len(CASOS)} consultas contra originales y {len(negativos)} casos de rechazo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
