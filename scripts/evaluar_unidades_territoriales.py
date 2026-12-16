"""Evalúa seis casos territoriales y tres regresiones, con caché y límite persistente."""

import argparse
import json
from datetime import date
from contextlib import closing
from decimal import Decimal
from pathlib import Path

try:
    from .comprobar_openai import Configuracion, cargar_configuracion
    from .construir_csv_maestro import RAIZ
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .evaluar_unidades_ocr import codigo as codigo_anterior, comprobar
    from .llm_rag import Modelo, Registro
    from .preparar_evaluacion_territorial import CASOS, CARPETA
    from .rag_economico import Rag
except ImportError:
    from comprobar_openai import Configuracion, cargar_configuracion
    from construir_csv_maestro import RAIZ
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from evaluar_unidades_ocr import codigo as codigo_anterior, comprobar
    from llm_rag import Modelo, Registro
    from preparar_evaluacion_territorial import CASOS, CARPETA
    from rag_economico import Rag

SESION = "revision_territorial_2026-12-15"
LIMITE_CHAT = Decimal("0.44")
EXTRAS = ("scripts/preparar_unidades_territoriales.py", "scripts/preparar_evaluacion_territorial.py",
          "scripts/evaluar_unidades_territoriales.py", "data/jst_unidades_territoriales.json",
          "data/jst_pib_paises_revisados.json", "scripts/auditar_pib_jst.py",
          "scripts/preparar_codificaciones_jst.py", "data/jst_codificaciones_revisadas.json",
          "data/jst_paridades_espana.json", "scripts/auditar_paridades_jst.py",
          "data/jst_sector_exterior_revisado.json", "scripts/auditoria_jst.py", "scripts/auditar_sector_exterior_jst.py",
          "data/jst_monetarias_revisadas.json", "data/jst_escalas_revisadas.json", "data/contrastes_escalas_jst_revisados.json",
          "scripts/preparar_escalas_jst.py", "scripts/contrastar_escalas_jst.py", "scripts/auditar_cierre_unidades.py",
          "scripts/evaluar_ampliada.py")


def codigo():
    return {**codigo_anterior(), **{p: huella(RAIZ / p) for p in EXTRAS}}


def conjunto(ruta_casos=CASOS):
    casos = json.loads(ruta_casos.read_text(encoding="utf-8"))["casos"]
    anteriores = json.loads((RAIZ / "data/evaluacion_unidades_ocr.json").read_text(encoding="utf-8"))["casos"]
    return casos + [c for c in anteriores if c["id"] in {"D04", "D05", "D09"}]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    modo = p.add_mutually_exclusive_group()
    modo.add_argument("--ejecutar-api", action="store_true")
    modo.add_argument("--solo-cache", action="store_true")
    p.add_argument("--pasada", default="inicial")
    p.add_argument("--casos")
    p.add_argument("--revision", default="", help="Nombre de una revisión nueva; conserva las pasadas anteriores.")
    p.add_argument("--fecha", default="2026-12-15", help="Fecha ISO de la sesión; la predeterminada conserva las revisiones anteriores.")
    p.add_argument("--conjunto", type=Path, default=CASOS)
    p.add_argument("--referencias", default="referencias.json", help="Archivo de referencias dentro de la carpeta de la revisión.")
    p.add_argument("--limite-chat-usd", type=Decimal, default=LIMITE_CHAT)
    args = p.parse_args(argv)
    try:
        if date.fromisoformat(args.fecha).isoformat() != args.fecha:
            raise ValueError()
    except ValueError:
        p.error("Fecha ISO inválida.")
    if not args.pasada.replace("_", "").isalnum() or (args.revision and not args.revision.replace("_", "").isalnum()):
        p.error("Nombre de pasada inválido.")
    if not args.limite_chat_usd.is_finite() or args.limite_chat_usd <= 0:
        p.error("El límite debe ser positivo y finito.")
    if Path(args.referencias).name != args.referencias or not args.referencias.endswith(".json"):
        p.error("Nombre de referencias inválido.")
    ruta_casos = args.conjunto.resolve()
    raiz_revision = CARPETA.parent / ("revision_" + args.revision) if args.revision else CARPETA
    sesion = "revision_" + args.revision + "_" + args.fecha if args.revision else SESION
    casos = conjunto(ruta_casos)
    if args.casos:
        ids = set(args.casos.split(","))
        casos = [c for c in casos if c["id"] in ids]
        if len(casos) != len(ids):
            p.error("Caso desconocido.")
    if not args.ejecutar_api and not args.solo_cache:
        print(json.dumps({"casos": len(casos), "api_utilizada": False, "limite_chat_usd": str(args.limite_chat_usd)}))
        return 0
    ref_ruta = raiz_revision / args.referencias
    refs = json.loads(ref_ruta.read_text(encoding="utf-8"))
    if refs["sha256_casos"] != huella(ruta_casos) or refs["sha256_metadatos"] != huella(RAIZ / "data/processed/metadatos_enriquecidos.json"):
        raise ValueError("Cambió una entrada de las referencias fijadas.")
    ref_previas = RAIZ / "data/processed/revision_unidades/referencias.json"
    anteriores = json.loads(ref_previas.read_text(encoding="utf-8"))
    if anteriores["sha256_casos"] != huella(RAIZ / "data/evaluacion_unidades_ocr.json"):
        raise ValueError("Cambió el conjunto de regresión.")
    referencias = refs["consultas"] + anteriores["consultas"]
    control = {"codigo": codigo(), "sesion": sesion, "casos": casos, "archivo_referencias": args.referencias, "sha256_referencias": huella(ref_ruta), "sha256_regresion": huella(ref_previas)}
    carpeta = raiz_revision / args.pasada
    carpeta.mkdir(parents=True, exist_ok=True)
    inicio = carpeta / "preparacion.json"
    if inicio.exists() and json.loads(inicio.read_text(encoding="utf-8")) != control:
        raise ValueError("Esta pasada ya pertenece a otra versión o selección; no se sustituye.")
    if not inicio.exists():
        guardar_json(inicio, control)
    config = cargar_configuracion() if args.ejecutar_api else Configuracion(clave="")
    metricas = []
    with closing(Registro(sesion, config.modelo_chat, args.limite_chat_usd)) as registro, closing(Rag(Modelo(config, registro, args.ejecutar_api))) as rag:
        gasto = registro.gasto()
        for caso in casos:
            destino = carpeta / (caso["id"] + ".json")
            if destino.exists():
                previo = json.loads(destino.read_text(encoding="utf-8"))
                if previo["codigo"] != control["codigo"]:
                    raise ValueError("No se mezclan respuestas de versiones distintas.")
                metricas.append(previo["metrica"])
                continue
            print("Evaluando", caso["id"], flush=True)
            r = rag.preguntar(caso["pregunta"])
            refs_caso = [ref for ref in referencias if ref["caso"] == caso["id"]]
            if caso.get("periodos_verificacion"):
                refs_caso = [{**ref, "resultado": {**ref["resultado"], "resultados": [f for f in ref["resultado"]["resultados"] if f["periodo"] in caso["periodos_verificacion"]]}} for ref in refs_caso]
            if caso.get("requiere_metadato_territorial"):
                refs_caso = []  # Una pregunta condicional sobre significado no exige observaciones SQL.
            m = comprobar(caso, r, refs_caso)
            if caso.get("requiere_metadato_territorial"):
                esperado = caso["requiere_metadato_territorial"]
                usados = {c["evidencia_id"] for a in r["redaccion"]["afirmaciones"] for c in a["citas"]}
                m["controles"]["cita_nota_del_pais_pedido"] = any(e["evidencia_id"] in usados and any(
                    ref.get("territorio_codigo") == esperado["territorio_codigo"] and ref.get("registro_id") == esperado["registro_id"]
                    and ref.get("tipo_procedencia") == "metadato_territorial_revisado" for ref in e["referencias"]) for e in r["evidencias"])
            if caso["id"] == "T03" or caso.get("sin_calculos_entre_monedas"):
                m["controles"]["sin_calculos_entre_monedas"] = not any(q.get("cambio") for q in r["consultas"])
            if caso.get("sin_calculo_cambio"):
                m["controles"]["sin_calculo_cambio_automatico"] = not any(q.get("cambio") for q in r["consultas"])
            m["pasa_controles_automaticos"] = all(m["controles"].values())
            guardar_json(destino, {"caso": caso, "codigo": control["codigo"], "resultado": r, "metrica": m})
            (carpeta / (caso["id"] + ".md")).write_text(r["respuesta"] + "\n", encoding="utf-8")
            metricas.append(m)
            guardar_json(carpeta / "resumen.json", {"codigo": control["codigo"], "casos": metricas,
                "controles_superados": sum(m["pasa_controles_automaticos"] for m in metricas), "sesion": registro.resumen(),
                "consumo_esta_ejecucion_usd": str(registro.gasto()-gasto), "limite": "Revisión interna; no certifica fiabilidad general."})
            print(json.dumps(m, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
