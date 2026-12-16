"""Consolida evaluación, revisión interna, huellas y consumo sin nuevas solicitudes."""

import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from decimal import Decimal

try:
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .evaluar_mejoras_respuestas import codigo_actual, SESION, CARPETA
    from .preparar_evaluacion_ampliada import huellas_codigo
except ImportError:
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from evaluar_mejoras_respuestas import codigo_actual, SESION, CARPETA
    from preparar_evaluacion_ampliada import huellas_codigo


def informar():
    nuevo = json.loads((CARPETA / "verificacion_final/resumen.json").read_text(encoding="utf-8"))
    regresion = json.loads((PROCESADOS / "evaluacion_ampliada/regresion_mejoras_final/resumen.json").read_text(encoding="utf-8"))
    revision = json.loads((RAIZ / "data/revision_mejoras_respuestas.json").read_text(encoding="utf-8"))
    if nuevo["codigo"] != codigo_actual() or regresion["codigo"] != huellas_codigo():
        raise ValueError("El informe requiere las pasadas de la versión final del código.")
    ids = {c["id"] for c in nuevo["casos"]} | {c["id"] for c in regresion["casos"]}
    if ids != {c["id"] for c in revision["casos"]}:
        raise ValueError("Faltan revisiones manuales de casos evaluados.")
    antes = json.loads((CARPETA / "consumo_inicial.json").read_text(encoding="utf-8"))
    with closing(sqlite3.connect((RAIZ / "data/indexes/piloto_embeddings.sqlite").resolve().as_uri()+"?mode=ro",uri=True)) as c:
        solicitudes = [r for r in c.execute("SELECT id,estado,tokens_uso_reportado,coste_estimado_usd FROM solicitudes") if r[0] not in antes["solicitudes_embeddings_antes"]]
    with closing(sqlite3.connect((RAIZ / "data/indexes/chat_rag.sqlite").resolve().as_uri()+"?mode=ro",uri=True)) as c:
        llamadas = list(c.execute("SELECT fase,estado,coste FROM solicitudes WHERE sesion=?",(SESION,)))
    if any(r[1] != "completada" for r in solicitudes) or any(r[1] != "completada" for r in llamadas):
        raise ValueError("Quedan solicitudes pendientes o ambiguas; revisar antes de cerrar el consumo.")
    # Las preguntas vectorizadas figuran en ambos registros: se cuentan una sola vez.
    embeddings = sum((Decimal(r[3] or "0") for r in solicitudes), Decimal(0))
    chat = sum((Decimal(r[2] or "0") for r in llamadas if r[0] != "embedding_pregunta"), Decimal(0))
    fases = defaultdict(lambda: {"solicitudes":0,"coste_usd":Decimal(0)})
    for fase,_,coste in llamadas:
        fases[fase]["solicitudes"] += 1
        fases[fase]["coste_usd"] += Decimal(coste or "0")
    for f in fases.values():
        f["coste_usd"] = str(f["coste_usd"])
    informe = {"fecha":"2026-12-15","codigo":codigo_actual(),
        "fuentes_nuevas":{"casos":len(nuevo["casos"]),"controles_superados":nuevo["controles_superados"]},
        "regresion":{"casos":len(regresion["casos"]),"controles_superados":regresion["controles_automaticos_superados"],"variante":"N01b, conservada respecto a la regresión anterior"},
        "revision_interna":revision,
        "tokenizacion":json.loads((CARPETA / "auditoria_tokenizacion.json").read_text(encoding="utf-8")),
        "consolidacion":json.loads((PROCESADOS / "control_corpus_activo.json").read_text(encoding="utf-8")),
        "consumo":{"embeddings_usd":str(embeddings),"llm_usd":str(chat),"total_usd":str(embeddings+chat),
                   "solicitudes_embeddings":len(solicitudes),"solicitudes_llm":sum(r[0]!='embedding_pregunta' for r in llamadas),
                   "por_fase_registro_chat":dict(fases),"limite_global_usd":"1.00","doble_conteo_preguntas_evitado":True,
                   "nota":"Calculado con usage y tarifas documentadas; sin descuentos de entrada en caché, impuestos ni conversión de moneda. No es una factura."},
        "sha256_revision":huella(RAIZ / "data/revision_mejoras_respuestas.json")}
    if embeddings+chat > Decimal('1'):
        raise ValueError("El consumo calculado supera el límite global anunciado.")
    guardar_json(CARPETA / "informe_final.json",informe)
    texto = (f"# Mejora de fuentes, contexto y validación\n\n"
             f"Fuentes nuevas: {informe['fuentes_nuevas']['controles_superados']}/10 controles. "
             f"Regresión: {informe['regresion']['controles_superados']}/15, con N01b.\n\n"
             f"Consumo calculado: {embeddings+chat} USD.\n\n"
             f"JSON consolidado: {informe['consolidacion']['resumen']['registros']:,} registros, "
             f"{informe['consolidacion']['resumen']['fuentes']} fuentes, "
             f"{informe['consolidacion']['bytes']:,} bytes.\n\n"
             "Revisión interna de desarrollo; los controles no certifican fiabilidad general. "
             "El informe JSON conserva costes, huellas, criterios y limitaciones.\n")
    (CARPETA / "informe_final.md").write_text(texto,encoding="utf-8")
    print(json.dumps({"fuentes_nuevas":informe["fuentes_nuevas"],"regresion":informe["regresion"],"consumo":informe["consumo"]},ensure_ascii=False))
    return informe


if __name__ == "__main__":
    informar()
