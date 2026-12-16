"""Consolida evidencias, evaluación y consumo de la revisión territorial; sin API."""

import argparse
import json
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path

try:
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .evaluar_unidades_territoriales import CARPETA, SESION, codigo
except ImportError:
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from evaluar_unidades_territoriales import CARPETA, SESION, codigo


def informar(nombre_revision=""):
    carpeta = PROCESADOS / ("revision_" + nombre_revision) if nombre_revision else CARPETA
    sesion = "revision_" + nombre_revision + "_2026-12-15" if nombre_revision else SESION
    revision_ruta = RAIZ / (f"data/revision_{nombre_revision}.json" if nombre_revision else "data/revision_unidades_territoriales.json")
    inicial = json.loads((carpeta / "inicial/resumen.json").read_text(encoding="utf-8"))
    final = json.loads((carpeta / "verificacion_final/resumen.json").read_text(encoding="utf-8"))
    control_final = json.loads((carpeta / "verificacion_final/preparacion.json").read_text(encoding="utf-8"))
    nombre_referencias = control_final.get("archivo_referencias", "referencias.json")
    if nombre_referencias != Path(nombre_referencias).name:
        raise ValueError("Las referencias deben estar en la carpeta de la revisión.")
    referencias = json.loads((carpeta / nombre_referencias).read_text(encoding="utf-8"))
    if huella(carpeta / nombre_referencias) != control_final["sha256_referencias"]:
        raise ValueError("Cambió el archivo fijado de referencias.")
    revision = json.loads(revision_ruta.read_text(encoding="utf-8"))
    consolidacion = json.loads((PROCESADOS / "control_corpus_activo.json").read_text(encoding="utf-8"))
    if final["codigo"] != codigo() or {r["id"] for r in final["casos"]} != {r["id"] for r in revision["casos"]}:
        raise ValueError("La revisión final no cubre el código o todos los casos actuales.")
    metadatos = huella(PROCESADOS / "metadatos_enriquecidos.json")
    if referencias["sha256_metadatos"] != metadatos or consolidacion["sha256_metadatos_complementarios"] != metadatos:
        raise ValueError("El JSON grande, las referencias y los metadatos no corresponden a la misma revisión.")
    inicio = json.loads((carpeta / "consumo_inicial.json").read_text(encoding="utf-8"))
    sesion = inicio.get("sesion", sesion)
    with closing(sqlite3.connect((RAIZ / "data/indexes/piloto_embeddings.sqlite").resolve().as_uri() + "?mode=ro", uri=True)) as c:
        embeddings = [r for r in c.execute("SELECT id,estado,coste_estimado_usd FROM solicitudes") if r[0] not in inicio["solicitudes_embeddings_antes"]]
    with closing(sqlite3.connect((RAIZ / "data/indexes/chat_rag.sqlite").resolve().as_uri() + "?mode=ro", uri=True)) as c:
        chat = list(c.execute("SELECT fase,estado,coste FROM solicitudes WHERE sesion=?", (sesion,)))
    if any(r[1] != "completada" for r in [*embeddings, *chat]):
        raise ValueError("Hay solicitudes sin confirmar; revisar el consumo antes de cerrar.")
    coste_embeddings = sum((Decimal(r[2] or "0") for r in embeddings), Decimal(0))
    coste_llm = sum((Decimal(r[2] or "0") for r in chat if r[0] != "embedding_pregunta"), Decimal(0))
    total = coste_embeddings + coste_llm
    if total > Decimal(inicio["limite_global_usd"]):
        raise ValueError("Se supera el límite global anunciado.")
    fichas = json.loads((PROCESADOS / "catalogo_datos_textual.json").read_text(encoding="utf-8"))["fichas"]
    sin_unidad_global = [f for f in fichas if f["estado_cobertura"] == "con_registros_numericos" and not f["unidad"]]
    cubiertas = [f for f in sin_unidad_global if f["territorios"] and all(t["codigo"] in f.get("metadatos_complementarios", {}).get("unidades_por_territorio", {}) for t in f["territorios"])]
    complementos = json.loads((PROCESADOS / "metadatos_enriquecidos.json").read_text(encoding="utf-8"))
    grupos = complementos["jst_territorios"]["territorios"]
    notas_escalas = sum(len(notas) for v in complementos.get("jst_escalas", {}).get("variables", {}).values()
                         for notas in v.get("notas_por_territorio", {}).values())
    regresiones = sum(c["id"] in {"D04", "D05", "D09"} for c in final["casos"])
    informe = {"fecha": inicio.get("fecha", "2026-12-15"), "codigo": codigo(),
        "revision": {"pares_territorio_indicador_auditados": len(referencias["pares_revisados"]),
            "pares_documentados_totales": sum(len(t["variables"]) for t in grupos.values()),
            "unidades_antes_pendientes_resueltas_por_pais": inicio.get("unidades_nuevas", 14),
            "fichas_documentadas_globalmente_en_fase": inicio.get("unidades_globales_nuevas", 0),
            "notas_de_codificacion_territorial_nuevas": inicio.get("notas_territoriales_nuevas", 0),
            "notas_por_periodo_documentadas_totales": sum(len(v.get("notas_por_periodo", [])) for t in grupos.values() for v in t["variables"].values()),
            "notas_adicionales_de_denominador_en_escalas": notas_escalas,
            "unidad_xrusd_precisada": inicio.get("unidad_xrusd_precisada", 1), "valores_contrastados_excel": len(referencias["valores_contrastados"]),
            "ausencias_contrastadas_excel": len(referencias["ausencias_contrastadas"]),
            "fichas_globales_sin_unidad_comun": len(sin_unidad_global), "fichas_cubiertas_por_territorio": len(cubiertas),
            "fichas_con_unidad_aun_pendiente": len(sin_unidad_global) - len(cubiertas)},
        "evaluacion": {"casos_nuevos": len(final["casos"]) - regresiones, "regresiones": regresiones, "controles_superados_inicialmente": inicial["controles_superados"],
            "controles_superados_finalmente": final["controles_superados"], "casos_finales": len(final["casos"]),
            "consumo_repeticion_cache_usd": final["consumo_esta_ejecucion_usd"]},
        "consumo": {"embeddings_usd": str(coste_embeddings), "llm_usd": str(coste_llm), "total_usd": str(total),
            "limite_usd": inicio["limite_global_usd"], "solicitudes_embeddings": len(embeddings),
            "solicitudes_llm": sum(r[0] != "embedding_pregunta" for r in chat), "doble_conteo_preguntas_evitado": True,
            "nota": "Cálculo con usage y tarifas documentadas; sin descontar caché del proveedor, impuestos ni conversión. No es una factura."},
        "referencias": referencias, "revision_interna": revision, "consolidacion": consolidacion,
        "sha256_revision_interna": huella(revision_ruta)}
    guardar_json(carpeta / "informe_final.json", informe)
    (carpeta / "informe_final.md").write_text(
        f"# Revisión territorial JST\n\n{len(referencias['pares_revisados'])} pares de país e indicador auditados, "
        f"{len(referencias['valores_contrastados'])} valores y {len(referencias['ausencias_contrastadas'])} ausencias contrastados con el Excel. "
        f"Quedan {len(sin_unidad_global) - len(cubiertas)} fichas con revisión de unidades pendiente.\n\n"
        f"Controles finales: {final['controles_superados']}/{len(final['casos'])}. Revisión semántica interna, no independiente.\n\n"
        f"Consumo calculado de esta fase: {total} USD; límite: {inicio['limite_global_usd']} USD.\n", encoding="utf-8")
    print(json.dumps({k: informe[k] for k in ("revision", "evaluacion", "consumo")}, ensure_ascii=False))
    return informe


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", default="")
    args = parser.parse_args()
    if args.revision and not args.revision.replace("_", "").isalnum():
        parser.error("Nombre de revisión inválido.")
    informar(args.revision)
