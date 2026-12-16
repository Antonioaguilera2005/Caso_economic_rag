"""Comprueba la muestra y sus referencias sin generar vectores ni llamar a OpenAI."""

import csv
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from decimal import Decimal

try:
    from .construir_csv_maestro import PROCESADOS, guardar_control
    from .evaluar_piloto_recuperacion import RUTA_CACHE, cargar_plan
    from .preparar_piloto_recuperacion import CARPETA_PILOTO, leer_csv, normalizar
except ImportError:
    from construir_csv_maestro import PROCESADOS, guardar_control
    from evaluar_piloto_recuperacion import RUTA_CACHE, cargar_plan
    from preparar_piloto_recuperacion import CARPETA_PILOTO, leer_csv, normalizar


def main():
    csv.field_size_limit(2**31 - 1)
    control, muestra, preguntas, evidencias, entradas, _, _ = cargar_plan()
    originales = {f["fragmento_id"]: f for f in leer_csv(PROCESADOS / "fragmentos_documentales.csv")}
    seleccionadas = {f["fragmento_id"]: f for f in muestra}
    por_pregunta = {p["pregunta_id"]: p for p in preguntas}
    if len(seleccionadas) != len(muestra) or len(por_pregunta) != len(preguntas):
        raise ValueError("Identificadores repetidos en la muestra o las preguntas.")
    if any(f != originales[f["fragmento_id"]] for f in muestra):
        raise ValueError("La muestra no coincide literalmente con el corpus verificado.")
    if {f["fuente_id"] for f in muestra} != {f["fuente_id"] for f in originales.values()}:
        raise ValueError("La muestra no incluye todas las fuentes documentales candidatas.")
    asociadas, pares = Counter(), defaultdict(list)
    for e in evidencias:
        p, f = por_pregunta[e["pregunta_id"]], seleccionadas[e["fragmento_id"]]
        if (p["tipo"] != "positiva" or p["fuente_esperada"] != f["fuente_id"]
                or normalizar(e["ancla"]) not in normalizar(f["texto"])):
            raise ValueError("Referencia de evaluación no respaldada por el pasaje original.")
        asociadas[p["pregunta_id"]] += 1
    for p in preguntas:
        if p["tipo"] == "positiva":
            if not asociadas[p["pregunta_id"]]:
                raise ValueError("Pregunta positiva sin evidencia presente.")
            pares[p["par_id"]].append(p)
    for par in pares.values():
        if (len(par) != 2 or {p["idioma"] for p in par} != {"es", "en"}
                or len({(p["fuente_esperada"], p["ancla_evidencia"]) for p in par}) != 1):
            raise ValueError("Par bilingüe incoherente.")
    unicas = {e.clave: e for e in entradas}
    tokens = sum(len(e.tokens) for e in unicas.values())
    coste = Decimal(tokens) * Decimal(control["precio_usd_por_millon"]) / 1000000
    if tokens != int(control["tokens_totales"]) or coste != Decimal(control["coste_estimado_usd"]):
        raise ValueError("El presupuesto no corresponde a las entradas reales.")
    vectores = llamadas = 0
    if RUTA_CACHE.exists():
        with closing(sqlite3.connect(RUTA_CACHE.resolve().as_uri() + "?mode=ro", uri=True)) as cx:
            vectores = cx.execute("SELECT COUNT(*) FROM vectores").fetchone()[0]
            llamadas = cx.execute("SELECT COUNT(*) FROM solicitudes").fetchone()[0]
    resultado = {"resultado_preparacion": "correcto", "estado": "preparado_sin_api" if not llamadas else "consultar_registro_de_uso",
                 "fragmentos": len(muestra), "fuentes": len({f['fuente_id'] for f in muestra}), "preguntas": len(preguntas),
                 "pares_positivos_es_en": len(pares), "relaciones_evidencia": len(evidencias), "tokens": tokens,
                 "coste_estimado_usd": str(coste), "vectores_en_cache": vectores, "solicitudes_registradas": llamadas}
    guardar_control(CARPETA_PILOTO / "validacion_preparacion.csv", resultado)
    print(f"Preparación correcta: {len(muestra)} fragmentos, {len(preguntas)} preguntas y {len(pares)} pares bilingües positivos.")
    print(f"Caché: {vectores} vectores; solicitudes registradas: {llamadas}. No se ha llamado a la API durante la validación.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
