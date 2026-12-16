"""Estado verificable de unidades e índices antes de las pruebas de entrega; sin API."""

import json
from collections import Counter

try:
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
except ImportError:
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella

MONETARIAS = {"bdebt", "expenditure", "money", "narrowm", "revenue", "tbus", "thh", "tloans", "tmort"}
OTRAS_JST = {"JSTtrilemmaIV", "bond_rate", "capital_tr", "debtgdp", "iy", "pop", "rgdpbarro", "risky_tr", "safe_tr"}


def auditar():
    catalogo_ruta = PROCESADOS / "catalogo_datos_textual.json"
    metadata_ruta = PROCESADOS / "metadatos_enriquecidos.json"
    fichas = json.loads(catalogo_ruta.read_text(encoding="utf-8"))["fichas"]
    pendientes = []
    for f in fichas:
        if f["estado_cobertura"] != "con_registros_numericos" or f["unidad"]:
            continue
        revisados = f.get("metadatos_complementarios", {}).get("unidades_por_territorio", {})
        faltantes = [t for t in f["territorios"] if t["codigo"] not in revisados]
        if f["territorios"] and not faltantes:
            continue
        codigo = f["indicador_codigo"]
        grupo = ("monetarias_por_pais" if f["fuente_id"] == "JST_R6" and codigo in MONETARIAS else
                 "definiciones_y_escalas_jst" if f["fuente_id"] == "JST_R6" and codigo in OTRAS_JST else "otras")
        pendientes.append({"ficha_id": f["ficha_id"], "fuente_id": f["fuente_id"], "indicador_codigo": codigo,
            "nombres_originales": f["nombres_originales"], "grupo": grupo,
            "territorios_catalogados": len(f["territorios"]), "territorios_con_unidad_revisada": len(revisados),
            "territorios_pendientes": faltantes, "estado": "pendiente_de_evidencia_de_unidad",
            "criterio_cierre": "Unidad y escala explícitas vinculadas al indicador y versión; cobertura territorial completa cuando varíen por país; contraste con el original y pruebas de no propagación."})
    plan_ruta = PROCESADOS / "plan_vectores_completos.json"
    plan = json.loads(plan_ruta.read_text(encoding="utf-8"))
    control = json.loads((PROCESADOS / "control_indice_semantico.json").read_text(encoding="utf-8"))
    controles = {
        "plan_corresponde_a_matriz": huella(plan_ruta) == control["sha256_plan"],
        "catalogo_corresponde_a_indice": huella(catalogo_ruta) == control["huellas_entradas"][catalogo_ruta.name],
        "metadatos_corresponden_a_indice": huella(metadata_ruta) == control["huellas_entradas"][metadata_ruta.name],
        "fragmentos_dentro_de_600_tokens": all(0 < e["tokens"] <= 600 for e in plan["entradas"]),
        "solapamiento_hasta_80_tokens": all(0 <= e["tokens_solapados"] <= 80 for e in plan["entradas"]),
        "cantidad_vectores_coincide": len(plan["entradas"]) == control["entradas"],
        "matriz_publicada_integra": huella(RAIZ / control["ruta_matriz"]) == control["sha256_matriz"],
    }
    if not all(controles.values()):
        raise ValueError("Los índices necesitan revisión: " + ", ".join(k for k, v in controles.items() if not v))
    salida = {"api_utilizada": False, "estado_entrega": "en_preparacion",
        "huellas": {"catalogo": huella(catalogo_ruta), "metadatos": huella(metadata_ruta), "plan": huella(plan_ruta)},
        "fichas_con_unidad_pendiente": len(pendientes), "por_grupo": dict(Counter(f["grupo"] for f in pendientes)),
        "variantes_monetarias_por_pais_pendientes": sum(len(f["territorios_pendientes"]) for f in pendientes if f["grupo"] == "monetarias_por_pais"),
        "pendientes": pendientes, "controles_integridad_y_tokens": controles,
        "embeddings": {k: control[k] for k in ("modelo", "dimensiones", "entradas", "documentos", "sha256_matriz")},
        "criterio_honestidad": "No rellenar unidades por semejanza o apariencia del número. La similitud recupera candidatos; la respuesta necesita evidencia de su contenido y ámbito. Las cifras se consultan mediante código.",
        "tareas_restantes_de_unidades": ["cerrar_unidades_con_evidencia"] if pendientes else [],
        "comprobaciones_fuera_del_alcance_de_esta_auditoria": ["evaluacion_con_preguntas_nuevas_y_casos_sin_respaldo",
            "revision_semantica_de_afirmaciones_y_citas", "ejecucion_reproducible_desde_entorno_limpio",
            "interfaz_y_documentacion_de_arquitectura", "plantilla_excel_de_la_demostracion", "revision_del_repositorio_para_entrega"],
        "limite": "Esta auditoría comprueba integridad y tamaños, no mide por sí sola la calidad de recuperación ni el apoyo semántico de las respuestas."}
    guardar_json(PROCESADOS / "auditoria_preparacion_entrega.json", salida)
    print(json.dumps({k: salida[k] for k in ("api_utilizada", "fichas_con_unidad_pendiente", "por_grupo",
        "variantes_monetarias_por_pais_pendientes", "controles_integridad_y_tokens", "embeddings")}, ensure_ascii=False))
    return salida


if __name__ == "__main__":
    auditar()
