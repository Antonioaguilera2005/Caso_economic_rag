"""Prueba fuentes nuevas y conserva trazas y criterios; sin API por defecto."""

import argparse
import json
from contextlib import closing
from decimal import Decimal

try:
    from .comprobar_openai import Configuracion, cargar_configuracion
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .contratos_rag import Redaccion
    from .descargar_fuentes import huella
    from .llm_rag import Modelo, Registro
    from .rag_economico import Rag, validar_redaccion
except ImportError:
    from comprobar_openai import Configuracion, cargar_configuracion
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from contratos_rag import Redaccion
    from descargar_fuentes import huella
    from llm_rag import Modelo, Registro
    from rag_economico import Rag, validar_redaccion

CARPETA = PROCESADOS / "mejoras_respuestas"
CASOS = RAIZ / "data/evaluacion_mejoras_respuestas.json"
SESION = "mejoras_respuestas_2026-12-15"
ARCHIVOS = ("scripts/rag_economico.py", "scripts/contexto_rag.py", "scripts/busqueda_local.py",
            "scripts/busqueda_semantica.py", "scripts/llm_rag.py", "scripts/consulta_series.py",
            "scripts/contratos_rag.py", "prompts/responder.txt", "prompts/interpretar.txt",
            "data/glosario_busqueda.json", "data/revision_calidad_documental.json",
            "data/indexes/control_indice_semantico.json")


def codigo_actual():
    return {p: huella(RAIZ / p) for p in ARCHIVOS}


def comprobar(caso, resultado):
    validar_redaccion(Redaccion.model_validate(resultado["redaccion"]), resultado["evidencias"])
    usados = {c["evidencia_id"] for a in resultado["redaccion"]["afirmaciones"] for c in a["citas"]}
    fuentes = {r["fuente_id"] for e in resultado["evidencias"] if e["evidencia_id"] in usados for r in e["referencias"]}
    return {"estado_respondida": resultado["estado"] == "respondida", "citas_y_cifras_validas": True,
            "fuente_original_esperada_citada": caso["fuente_esperada"] in fuentes,
            "sin_consultas_estadisticas_injustificadas": not resultado["consultas"]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    modo = p.add_mutually_exclusive_group()
    modo.add_argument("--ejecutar-api", action="store_true")
    modo.add_argument("--solo-cache", action="store_true")
    p.add_argument("--pasada", default="fuentes_nuevas")
    p.add_argument("--casos")
    args = p.parse_args(argv)
    if not args.pasada.replace("_", "").isalnum():
        p.error("Nombre de pasada inválido.")
    casos = json.loads(CASOS.read_text(encoding="utf-8"))["casos"]
    if args.casos:
        ids = set(args.casos.split(","));casos = [c for c in casos if c["id"] in ids]
        if len(casos) != len(ids):
            p.error("Caso desconocido.")
    if not args.ejecutar_api and not args.solo_cache:
        print(json.dumps({"casos": len(casos), "api_utilizada": False, "maximo_sesion_chat_usd": "0.95"}))
        return
    codigo = codigo_actual()
    carpeta = CARPETA / args.pasada
    carpeta.mkdir(parents=True, exist_ok=True)
    preparacion = carpeta / "preparacion.json"
    control = {"sha256_casos": huella(CASOS), "codigo": codigo}
    if preparacion.exists():
        if json.loads(preparacion.read_text(encoding="utf-8")) != control:
            raise ValueError("El conjunto o código cambió; conservar esta pasada y usar otra.")
    else:
        guardar_json(preparacion, control)
    config = cargar_configuracion() if args.ejecutar_api else Configuracion(clave="")
    metricas = []
    with closing(Registro(SESION, config.modelo_chat, Decimal("0.95"))) as registro, closing(Rag(Modelo(config, registro, args.ejecutar_api))) as rag:
        gasto_inicial = registro.gasto()
        for caso in casos:
            destino = carpeta / (caso["id"]+".json")
            if destino.exists():
                previo = json.loads(destino.read_text(encoding="utf-8"))
                if previo["codigo"] != codigo:
                    raise ValueError("La respuesta pertenece a otra versión.")
                metricas.append(previo["metrica"])
                continue
            print("Evaluando", caso["id"], flush=True)
            resultado = rag.preguntar(caso["pregunta"])
            controles = comprobar(caso, resultado)
            metrica = {"id": caso["id"], "controles": controles, "pasa": all(controles.values()),
                       "revision_semantica_pendiente": True}
            guardar_json(destino, {"caso": caso, "codigo": codigo, "resultado": resultado, "metrica": metrica})
            (carpeta / (caso["id"]+".md")).write_text(resultado["respuesta"]+"\n", encoding="utf-8")
            metricas.append(metrica)
            guardar_json(carpeta / "resumen.json", {"codigo": codigo, "casos": metricas,
                "controles_superados": sum(m["pasa"] for m in metricas), "sesion": registro.resumen(),
                "consumo_esta_ejecucion_usd": str(registro.gasto()-gasto_inicial),
                "limite": "Estos controles no prueban apoyo semántico ni fiabilidad general; revisar las citas y criterios manualmente."})
            print(json.dumps(metrica), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
