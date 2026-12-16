"""Contrastes independientes de escala; no homogeneiza cifras ni estima causalidad."""

import json
from contextlib import closing
from decimal import Decimal

import openpyxl

try:
    from .base_series import conectar_lectura
    from .construir_csv_maestro import RAIZ
    from .descargar_fuentes import huella
except ImportError:
    from base_series import conectar_lectura
    from construir_csv_maestro import RAIZ
    from descargar_fuentes import huella


def contrastar():
    fuentes = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    for fid in ("JST_R6", "MPD_2023"):
        if huella(RAIZ / fuentes[fid]["ruta_local"]) != fuentes[fid]["sha256"]:
            raise ValueError("El contraste necesita los originales fijados.")
    libro = openpyxl.load_workbook(RAIZ / fuentes["MPD_2023"]["ruta_local"], read_only=True, data_only=True)
    try:
        unidad_mpd = libro["Notes"]["B17"].value
        if unidad_mpd != "Population, mid-year (thousands)":
            raise ValueError("Cambió la declaración de unidad de población MPD.")
    finally:
        libro.close()
    libro = openpyxl.load_workbook(RAIZ / fuentes["JST_R6"]["ruta_local"], read_only=True, data_only=True)
    try:
        filas = libro.active.iter_rows(values_only=True)
        nombres = next(filas)
        jst = {(r["iso"], int(r["year"])): r for fila in filas if (r := dict(zip(nombres, fila)))}
    finally:
        libro.close()
    paises = sorted({k[0] for k in jst})
    if len(paises) != 18:
        raise ValueError("Cambió la cobertura del contraste JST.")
    poblacion = []
    with closing(conectar_lectura()) as c:
        for pais in paises:
            for anio in (2005, 2010, 2020):
                filas = list(c.execute("SELECT valor,registro_id,unidad FROM observaciones WHERE fuente_id='MPD_2023' AND indicador_codigo='pop' AND territorio_codigo=? AND periodo=?", (pais, str(anio))))
                if len(filas) != 1 or filas[0]["unidad"] != "miles de personas":
                    raise ValueError("Falta un ancla única de población con unidad documentada.")
                x, y = Decimal(str(jst[pais, anio]["pop"])), Decimal(filas[0]["valor"])
                poblacion.append({"pais": pais, "periodo": str(anio), "jst": str(x), "mpd_miles": str(y),
                    "referencia_mpd": filas[0]["registro_id"], "desviacion_relativa": str(abs(x/y-1))})
    # Se contrastan órdenes de magnitud frente a una fuente con unidad explícita,
    # no se deduce una unidad de la apariencia de un número aislado.
    candidatos = (Decimal("0.000001"), Decimal("0.001"), Decimal(1), Decimal(1000), Decimal(1000000))
    compatibles = [f for f in candidatos if all(abs(Decimal(r["jst"])*f/Decimal(r["mpd_miles"])-1) <= Decimal("0.05") for r in poblacion)]
    if compatibles != [Decimal(1)]:
        raise ValueError("La escala de población no queda identificada de manera única por los contrastes.")
    tipos = []
    for pais in ("BEL", "ESP", "FRA", "NLD", "ITA"):
        for anio in (2005, 2010, 2020):
            r = jst[pais, anio]
            if r["peg_base"] != "DEU":
                raise ValueError("Cambió la base de las anclas del instrumento.")
            x = Decimal(str(r["JSTtrilemmaIV"]))
            delta = Decimal(str(jst["DEU", anio]["stir"])) - Decimal(str(jst["DEU", anio-1]["stir"]))
            if abs(x-delta) > Decimal("0.000002"):
                raise ValueError("El instrumento no coincide con la diferencia documentada del tipo base.")
            tipos.append({"pais": pais, "periodo": str(anio), "base": "DEU", "instrumento_jst": str(x),
                          "diferencia_tipos_base_pp": str(delta), "tolerancia_decimal": "0.000002"})
    indices = []
    for pais in paises:
        valor = jst[pais, 2005]["rgdpbarro"]
        if valor is None or Decimal(str(valor)) != Decimal(100):
            raise ValueError("El código rgdpbarro no satisface el ancla documental 2005=100.")
        indices.append({"pais": pais, "periodo": "2005", "rgdpbarro": str(valor)})
    return {"sha256_jst": fuentes["JST_R6"]["sha256"], "sha256_mpd": fuentes["MPD_2023"]["sha256"],
        "poblacion": {"unidad_de_contraste": unidad_mpd, "ubicacion_mpd": "Notes!B17", "anclas": poblacion,
            "multiplicadores_candidatos_para_miles": [str(f) for f in candidatos], "multiplicador_identificado": "1",
            "tolerancia_revision_fuentes": "0.05", "desviacion_maxima": str(max(Decimal(r["desviacion_relativa"]) for r in poblacion)),
            "metodo": "Escala contrastada entre fuentes, no transcripción literal de una unidad del encabezado JST. Las diferencias de nivel se conservan; no se sustituye JST por MPD ni se acredita homogeneidad territorial o metodológica."},
        "instrumento": {"anclas": tipos, "metodo": "Diferencias de tipos base medidos en porcentaje anual: su unidad es puntos porcentuales. Las anclas verifican la escala; no reconstruyen el instrumento completo ni estiman efectos causales."},
        "alias_indice": {"codigo_datos": "rgdpbarro", "codigo_tabla_documental": "rgdbarro", "anclas": indices},
        "api_utilizada": False}


if __name__ == "__main__":
    d = contrastar()
    print(json.dumps({"anclas_poblacion": len(d["poblacion"]["anclas"]), "anclas_instrumento": len(d["instrumento"]["anclas"]),
                      "anclas_indice": len(d["alias_indice"]["anclas"]), "desviacion_poblacion_max": d["poblacion"]["desviacion_maxima"]}))
