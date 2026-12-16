"""Compara la selección de contexto con el piloto conocido; requiere vectores ya pagados."""

import json
from collections import defaultdict
from contextlib import closing

try:
    from .busqueda_local import leer_csv
    from .busqueda_semantica import Buscador, entrada_pregunta
    from .construir_csv_maestro import PROCESADOS
    from .construir_json_maestro import guardar_json
    from .contexto_rag import empaquetar, indice_vecinos
    from .embeddings_piloto import Cache
    from .evaluar_corpus_completo import medir
    from .evaluar_mejoras_respuestas import codigo_actual, CARPETA
    from .rag_economico import candidatos_diversos
    from .vectores_completos import RUTA_CACHE
except ImportError:
    from busqueda_local import leer_csv
    from busqueda_semantica import Buscador, entrada_pregunta
    from construir_csv_maestro import PROCESADOS
    from construir_json_maestro import guardar_json
    from contexto_rag import empaquetar, indice_vecinos
    from embeddings_piloto import Cache
    from evaluar_corpus_completo import medir
    from evaluar_mejoras_respuestas import codigo_actual, CARPETA
    from rag_economico import candidatos_diversos
    from vectores_completos import RUTA_CACHE


def evaluar():
    carpeta = PROCESADOS / "piloto_recuperacion"
    esperadas = defaultdict(set)
    for r in leer_csv(carpeta / "evidencias_esperadas.csv"):
        esperadas[r["pregunta_id"]].add(r["fragmento_id"])
    resultados=[]
    with closing(Buscador()) as m, closing(Cache(RUTA_CACHE, solo_lectura=True)) as cache:
        vecinos = indice_vecinos(m.documentos)
        por_fragmento = {r.get("fragmento_id"):did for did,d in m.documentos.items() for r in d["referencias"]}
        for q in leer_csv(carpeta / "preguntas.csv"):
            v=cache.obtener(entrada_pregunta(q["pregunta"],m.control["modelo"],m.control["dimensiones"]))
            if v is None:
                raise ValueError("Falta un vector conocido; esta evaluación no utiliza la API.")
            ranking=m.clasificar(q["pregunta"],v,tipo="documental")
            candidatos=candidatos_diversos(ranking,m.documentos,"documental",48)
            evidencias,control=empaquetar(candidatos,m.documentos,vecinos)
            seleccion=[{"documento_id":por_fragmento[e["referencias"][0]["fragmento_id"]]} for e in evidencias]
            resultados.append({"id":q["pregunta_id"],"tipo":q["tipo"],"idioma":q["idioma"],"contexto":control,
                "seleccion":seleccion,"metrica":medir(seleccion,m.documentos,esperadas[q["pregunta_id"]]) if q["tipo"]=="positiva" else None})
        informe={"codigo":codigo_actual(),"control_indice":m.control,"api_utilizada":False,"resultados":resultados,
                 "limite":"Preguntas conocidas y anotaciones parciales; no mide exactitud de las respuestas ni garantiza abstención."}
    guardar_json(CARPETA / "recuperacion_despues.json",informe)
    for idioma in ("es","en"):
        g=[r for r in resultados if r["tipo"]=="positiva" and r["idioma"]==idioma]
        print(idioma,"hit5",sum(r["metrica"]["hit_5"] for r in g),"de",len(g),
              "en_contexto",sum(r["metrica"]["rango_referencia_hasta_100"] is not None for r in g))
    return informe


if __name__ == "__main__":
    evaluar()
