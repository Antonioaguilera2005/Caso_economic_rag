"""Mide referencias conocidas sobre el índice completo; no prueba respuestas ni abstención."""

import json
import argparse
from collections import defaultdict
from contextlib import closing
from datetime import date

try:
    from .busqueda_local import conectar, buscar, leer_csv
    from .construir_csv_maestro import PROCESADOS
    from .construir_json_maestro import guardar_json
except ImportError:
    from busqueda_local import conectar, buscar, leer_csv
    from construir_csv_maestro import PROCESADOS
    from construir_json_maestro import guardar_json


def evaluar(fecha=None):
    carpeta = PROCESADOS / "piloto_recuperacion"
    esperadas = defaultdict(set)
    for r in leer_csv(carpeta / "evidencias_esperadas.csv"):
        esperadas[r["pregunta_id"]].add(r["fragmento_id"])
    metricas, recuperados = [], []
    with closing(conectar()) as c:
        control = {r[0]: json.loads(r[1]) for r in c.execute("SELECT campo,valor FROM control")}
        for p in leer_csv(carpeta / "preguntas.csv"):
            resultado = buscar(c, p["pregunta"], limite=100)
            ranking = resultado["resultados"]
            rango = next((i for i, x in enumerate(ranking, 1) if any(ref.get("fragmento_id") in esperadas[p["pregunta_id"]]
                          for ref in x["referencias"])), None)
            m = {k: p[k] for k in ("pregunta_id", "idioma", "tipo")}
            if p["tipo"] == "positiva":
                m.update(rango_referencia_hasta_100=rango, hit_1=int(rango == 1), hit_5=int(rango is not None and rango <= 5),
                         reciproco_hasta_100=1 / rango if rango else 0)
            metricas.append(m)
            recuperados.append({"pregunta_id": p["pregunta_id"], "pregunta": p["pregunta"], "tipo": p["tipo"],
                                "estado": resultado["estado"], "primeros_cinco": ranking[:5]})
    resumen = []
    for idioma in ("es", "en"):
        grupo = [m for m in metricas if m["idioma"] == idioma and m["tipo"] == "positiva"]
        resumen.append({"idioma": idioma, "preguntas": len(grupo), "hit_1": sum(m["hit_1"] for m in grupo),
                        "hit_5": sum(m["hit_5"] for m in grupo),
                        "media_reciproco_hasta_100": sum(m["reciproco_hasta_100"] for m in grupo) / len(grupo)})
    informe = {"fecha": fecha or date.today().isoformat(), "api_utilizada": False, "indice": control, "resumen": resumen, "metricas": metricas,
               "limites": ["Conjunto pequeño y conocido; las referencias se definieron al preparar el piloto, no mediante anotación exhaustiva del corpus.",
                           "Un pasaje alternativo válido puede no estar incluido entre las referencias esperadas.",
                           "La expansión léxica bilingüe no equivale a recuperación semántica. No mide respuestas del LLM.",
                           "Los controles numéricos y sin evidencia no tienen métricas de acierto; devolver vecinos no acredita poder responder.",
                           "No se ajustaron pesos ni glosario a los fallos observados después de esta medición."]}
    guardar_json(PROCESADOS / "evaluacion_busqueda_local.json", informe)
    guardar_json(PROCESADOS / "resultados_busqueda_local.json", {"consultas": recuperados})
    print(json.dumps({"resumen": resumen, "documentos": control["documentos"], "api_utilizada": False}, ensure_ascii=False, indent=2))
    return informe


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fecha")
    evaluar(parser.parse_args().fecha)
