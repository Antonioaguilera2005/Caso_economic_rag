"""Cinco casos de integración; --ejecutar-api produce consumo dentro de una sesión persistente."""

import argparse
import csv
import json
import uuid
from contextlib import closing
from decimal import Decimal

try:
    from .comprobar_openai import Configuracion, cargar_configuracion
    from .contratos_rag import Redaccion
    from .llm_rag import Modelo, Registro
    from .rag_economico import Rag, ABSTENCION, validar_redaccion
    from .construir_csv_maestro import PROCESADOS
    from .construir_json_maestro import guardar_json
except ImportError:
    from comprobar_openai import Configuracion, cargar_configuracion
    from contratos_rag import Redaccion
    from llm_rag import Modelo, Registro
    from rag_economico import Rag, ABSTENCION, validar_redaccion
    from construir_csv_maestro import PROCESADOS
    from construir_json_maestro import guardar_json


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ejecutar-api", action="store_true")
    p.add_argument("--presupuesto-usd", default="0.50")
    p.add_argument("--sesion", default="integracion_rag_v1_2026-12-14")
    p.add_argument("--casos", help="Identificadores separados por coma; por defecto, los cinco casos.")
    args = p.parse_args(argv)
    with (PROCESADOS / "piloto_recuperacion/preguntas.csv").open(encoding="utf-8-sig", newline="") as f:
        preguntas = {r["pregunta_id"]: r["pregunta"] for r in csv.DictReader(f, delimiter=";")}
    casos = [
        {"id": "bretton", "pregunta": preguntas["P02_es"], "esperado": "respondida"},
        {"id": "petroleo", "pregunta": preguntas["P04_es"], "esperado": "respondida"},
        {"id": "paro_nacional", "pregunta": "Según el Banco Mundial y su estimación nacional de desempleo total, ¿cómo evolucionó la tasa de paro de España entre 2008 y 2015?", "esperado": "respondida"},
        {"id": "futuro", "pregunta": preguntas["N01_es"], "esperado": "sin_evidencia"},
        {"id": "ambiguo", "pregunta": preguntas["S01_es"], "esperado": "aclaracion"},
    ]
    if args.casos:
        ids = set(args.casos.split(","))
        casos = [c for c in casos if c["id"] in ids]
        if len(casos) != len(ids):
            p.error("Identificador de caso desconocido.")
    if not args.ejecutar_api:
        print(json.dumps({"casos_preparados": casos, "presupuesto_usd": args.presupuesto_usd, "api_utilizada": False}, ensure_ascii=False, indent=2))
        return 0
    config = cargar_configuracion()
    carpeta = PROCESADOS / "evaluacion_rag"
    carpeta.mkdir(exist_ok=True)
    metricas = []
    previas = json.loads((carpeta / "resumen.json").read_text(encoding="utf-8")) if (carpeta / "resumen.json").exists() else {}
    acumuladas = {m["id"]: m for m in previas.get("casos", [])}
    historial = previas.get("historial_intentos", [])
    with closing(Registro(args.sesion, config.modelo_chat, Decimal(args.presupuesto_usd))) as registro, \
            closing(Rag(Modelo(config, registro, True))) as rag:
        for caso in casos:
            print(f"Ejecutando {caso['id']}...", flush=True)
            resultado = rag.preguntar(caso["pregunta"])
            intento = uuid.uuid4().hex[:12]
            guardar_json(carpeta / f"{caso['id']}_intento_{intento}.json", resultado)
            guardar_json(carpeta / f"{caso['id']}.json", resultado)
            (carpeta / f"{caso['id']}.md").write_text(resultado["respuesta"] + "\n", encoding="utf-8")
            redaccion = Redaccion.model_validate(resultado["redaccion"])
            validar_redaccion(redaccion, resultado["evidencias"], resultado["interpretacion"]["ruta"] in {"numerica", "mixta"})
            m = {"id": caso["id"], "esperado": caso["esperado"], "obtenido": resultado["estado"],
                 "estado_esperado": resultado["estado"] == caso["esperado"], "citas_verificadas": True,
                 "consultas_sql": len(resultado["consultas"])}
            if caso["id"] == "paro_nacional":
                r = resultado["consultas"][0]["resultado"] if resultado["consultas"] else None
                valores = {x["periodo"]: x["valor"] for x in r["resultados"]} if r else {}
                m["extremos_correctos"] = valores.get("2008") == "11.254" and valores.get("2015") == "22.057"
            if caso["id"] == "futuro":
                m["abstencion_exacta"] = resultado["respuesta"].startswith(ABSTENCION)
            metricas.append(m)
            acumuladas[m["id"]] = m
            historial.append({**m, "archivo": f"{caso['id']}_intento_{intento}.json"})
            guardar_json(carpeta / "resumen.json", {"sesion": registro.resumen(), "casos": list(acumuladas.values()), "historial_intentos": historial,
                "limite": "Conjunto pequeño y conocido. Validar citas literales no demuestra por sí solo implicación semántica ni exactitud histórica."})
            print(json.dumps(m, ensure_ascii=False), flush=True)
            print("Consumo o reserva acumulado:", registro.resumen()["coste_o_reserva_usd"], "USD.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
