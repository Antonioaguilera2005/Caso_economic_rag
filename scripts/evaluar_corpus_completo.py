"""Evalúa recuperación léxica, semántica e híbrida con las veinte preguntas ya vectorizadas."""

import json
import time
from collections import defaultdict
from contextlib import closing
from datetime import date

try:
    from .busqueda_semantica import Buscador, entrada_pregunta
    from .busqueda_local import leer_csv
    from .construir_csv_maestro import PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .embeddings_piloto import Cache
    from .vectores_completos import RUTA_CACHE
except ImportError:
    from busqueda_semantica import Buscador, entrada_pregunta
    from busqueda_local import leer_csv
    from construir_csv_maestro import PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from embeddings_piloto import Cache
    from vectores_completos import RUTA_CACHE


def medir(ranking, documentos, esperados):
    rango = next((i for i, r in enumerate(ranking[:100], 1)
                  if any(ref.get("fragmento_id") in esperados for ref in documentos[r["documento_id"]]["referencias"])), None)
    return {"rango_referencia_hasta_100": rango, "hit_1": int(rango == 1), "hit_5": int(rango is not None and rango <= 5),
            "hit_20": int(rango is not None and rango <= 20), "reciproco_hasta_100": 1 / rango if rango else 0}


def evaluar():
    carpeta = PROCESADOS / "piloto_recuperacion"
    preguntas = list(leer_csv(carpeta / "preguntas.csv"))
    esperadas = defaultdict(set)
    for r in leer_csv(carpeta / "evidencias_esperadas.csv"):
        esperadas[r["pregunta_id"]].add(r["fragmento_id"])
    metricas, resultados = [], []
    with closing(Buscador()) as motor, closing(Cache(RUTA_CACHE, solo_lectura=True)) as cache:
        solicitudes_iniciales = cache.cx.execute("SELECT COUNT(*) FROM solicitudes").fetchone()[0]
        for pregunta in preguntas:
            inicio = time.perf_counter()
            e = entrada_pregunta(pregunta["pregunta"], motor.control["modelo"], motor.control["dimensiones"])
            vector = cache.obtener(e)
            if vector is None:
                raise ValueError("Una pregunta no tiene vector en caché; la evaluación nunca genera cargos automáticamente.")
            rankings = motor.clasificar(pregunta["pregunta"], vector)
            duracion = time.perf_counter() - inicio
            for metodo, ranking in rankings.items():
                fila = {k: pregunta[k] for k in ("pregunta_id", "idioma", "tipo")}
                fila.update(metodo=metodo)
                if pregunta["tipo"] == "positiva":
                    fila.update(medir(ranking, motor.documentos, esperadas[pregunta["pregunta_id"]]))
                metricas.append(fila)
                resultados.append({"pregunta_id": pregunta["pregunta_id"], "tipo_control": pregunta["tipo"],
                                   **motor.presentar(pregunta["pregunta"], ranking, metodo, 5)})
            print(f"Evaluada {pregunta['pregunta_id']}: tres métodos, {duracion:.3f} s, sin API.", flush=True)
        if cache.cx.execute("SELECT COUNT(*) FROM solicitudes").fetchone()[0] != solicitudes_iniciales:
            raise RuntimeError("El registro de solicitudes cambió durante la evaluación; revisar consumo concurrente.")
        control = motor.control
    resumen = []
    for metodo in ("lexica", "semantica", "hibrida"):
        for idioma in ("es", "en"):
            grupo = [m for m in metricas if m["metodo"] == metodo and m["idioma"] == idioma and m["tipo"] == "positiva"]
            resumen.append({"metodo": metodo, "idioma": idioma, "preguntas": len(grupo),
                            **{k: sum(m[k] for m in grupo) for k in ("hit_1", "hit_5", "hit_20")},
                            "media_reciproco_hasta_100": sum(m["reciproco_hasta_100"] for m in grupo) / len(grupo)})
    informe = {"fecha": date.today().isoformat(), "api_utilizada": False, "indice": control, "resumen": resumen,
               "metricas": metricas, "sha256_preguntas": huella(carpeta / "preguntas.csv"),
               "sha256_evidencias": huella(carpeta / "evidencias_esperadas.csv"),
               "limites": ["Preguntas conocidas; no es una prueba ciega ni una estimación generalizable de calidad.",
                           "Las referencias positivas no anotan exhaustivamente todos los pasajes alternativos válidos.",
                           "Los controles numéricos deben resolverse mediante SQL y no reciben una métrica de acierto documental.",
                           "Los vecinos de preguntas sin evidencia no acreditan abstención: no se ha utilizado el modelo de chat.",
                           "RRF utiliza pesos iguales, constante 60 y ventana 100 definidos antes de observar estos resultados.",
                           "Las descripciones de indicadores no respaldan cifras concretas; requieren seleccionar una serie homogénea."]}
    guardar_json(PROCESADOS / "evaluacion_corpus_completo.json", informe)
    guardar_json(PROCESADOS / "resultados_corpus_completo.json", {"consultas": resultados})
    print(json.dumps({"resumen": resumen, "api_utilizada": False}, ensure_ascii=False, indent=2))
    return informe


if __name__ == "__main__":
    evaluar()
