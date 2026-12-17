"""Primera pasada de preguntas nuevas, sin reajustes y con techo persistente de 1,20 USD."""
import argparse
import hashlib
import json
import time
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from openai import APIStatusError

try:
    from .comprobar_openai import cargar_configuracion
    from .contratos_rag import Redaccion
    from .llm_rag import Modelo, Registro
    from .rag_economico import Rag, validar_redaccion
    from .errores_api import diagnosticar
except ImportError:
    from comprobar_openai import cargar_configuracion
    from contratos_rag import Redaccion
    from llm_rag import Modelo, Registro
    from rag_economico import Rag, validar_redaccion
    from errores_api import diagnosticar

RAIZ = Path(__file__).resolve().parents[1]
CASOS = RAIZ / "data/evaluacion_nueva_24.json"
CARPETA = RAIZ / "data/processed/evaluacion_nueva_24/primera"
LIMITE = Decimal("1.20")
SESION = "nueva24_primera_2026_12_17"


def guardar(ruta, objeto):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(objeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def control():
    rutas = sorted([*RAIZ.glob("scripts/*.py"), *RAIZ.glob("prompts/*.txt")])
    rutas += [CASOS, RAIZ / "data/tarifa_chat.json", RAIZ / "data/indexes/control_indice_semantico.json"]
    return {p.relative_to(RAIZ).as_posix(): sha(p) for p in rutas}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ejecutar-api", action="store_true")
    args = p.parse_args()
    casos = json.loads(CASOS.read_text(encoding="utf-8"))["casos"]
    CARPETA.mkdir(parents=True, exist_ok=True)
    ruta_preparacion = CARPETA / "preparacion.json"
    huellas = control()
    if ruta_preparacion.exists():
        preparacion = json.loads(ruta_preparacion.read_text(encoding="utf-8"))
        if preparacion["huellas"] != huellas:
            raise ValueError("La batería o el código cambió: no se mezclan versiones ni se reinicia su presupuesto.")
    else:
        preparacion = {"fecha_fijacion_utc": datetime.now(timezone.utc).isoformat(), "huellas": huellas,
            "sesion": SESION, "limite_usd": str(LIMITE), "limite_usuario_eur": "1.50",
            "usd_por_eur": "1.0711", "fecha_cambio": "2026-12-17",
            "fuente_cambio": "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.es.html",
            "margen": "1,20 USD son aproximadamente 1,12 EUR antes de impuestos; 1,36 EUR con un margen fiscal del 21 %. La estimación no es una factura.",
            "reglas": "Sin modificaciones del motor, corpus o prompts. Conservar primera respuesta. Criterios no enviados al RAG. Evaluación interna, no ciega ni independiente."}
        guardar(ruta_preparacion, preparacion)
        guardar(RAIZ / "data/preparacion_evaluacion_nueva_24.json", preparacion)
    if not args.ejecutar_api:
        print(json.dumps({"casos_fijados": len(casos), "limite_usd": str(LIMITE), "api_utilizada": False}))
        return 0
    config = cargar_configuracion()
    resultados = {}
    for caso in casos:
        destino = CARPETA / (caso["id"] + ".json")
        if destino.exists():
            resultados[caso["id"]] = json.loads(destino.read_text(encoding="utf-8"))["resultado"]
    with closing(Registro(SESION, config.modelo_chat, LIMITE)) as registro, closing(Rag(Modelo(config, registro, True))) as rag:
        for caso in casos:
            if caso["id"] in resultados:
                continue
            intento = CARPETA / (caso["id"] + ".intento.json")
            if intento.exists():
                raise RuntimeError("Intento anterior sin respuesta final: revisar antes de repetir. No se reinicia el consumo.")
            historial = []
            if caso.get("historial_de"):
                anterior = resultados[caso["historial_de"]]
                pregunta_anterior = next(c["pregunta"] for c in casos if c["id"] == caso["historial_de"])
                historial = [{"pregunta": pregunta_anterior, "estado": anterior["estado"], "respuesta": anterior["respuesta"][:1800]}]
            guardar(intento, {"fecha_utc": datetime.now(timezone.utc).isoformat(), "sesion": registro.resumen()})
            print("Evaluando " + caso["id"], flush=True)
            inicio = time.perf_counter()
            try:
                r = rag.preguntar(caso["pregunta"], historial)
            except Exception as error:
                presupuesto = isinstance(error, ValueError) and "presupuesto" in str(error).lower()
                incidencia = {"caso": caso["id"], "tipo": "limite_presupuesto" if presupuesto else "error_ejecucion",
                    "clase": type(error).__name__, "http": getattr(error, "status_code", None),
                    "diagnostico": diagnosticar(error) if isinstance(error, APIStatusError) else None,
                    "consumo": registro.resumen(), "completados": len(resultados),
                    "no_ejecutados": [c["id"] for c in casos if c["id"] not in resultados],
                    "nota": "No se puntúa como abstención económica. No se reenvían solicitudes inciertas ni se amplía el techo."}
                guardar(CARPETA / "incidencia.json", incidencia)
                print(json.dumps(incidencia, ensure_ascii=False), flush=True)
                return 0 if presupuesto else 2
            try:
                validar_redaccion(Redaccion.model_validate(r["redaccion"]), r["evidencias"], r["interpretacion"]["ruta"] in {"numerica", "mixta"})
                literal = True
            except ValueError:
                literal = False
            metrica = {"id": caso["id"], "estado": r["estado"], "control_literal": literal,
                "segundos": round(time.perf_counter() - inicio, 2), "puntuacion_semantica_pendiente": True}
            guardar(CARPETA / (caso["id"] + ".json"), {"caso": caso, "resultado": r, "metrica": metrica})
            (CARPETA / (caso["id"] + ".md")).write_text(r["respuesta"] + "\n", encoding="utf-8")
            resultados[caso["id"]] = r
            guardar(CARPETA / "resumen.json", {"completados": len(resultados), "estados": dict(Counter(x["estado"] for x in resultados.values())),
                "consumo": registro.resumen(), "fecha_utc": datetime.now(timezone.utc).isoformat(),
                "no_ejecutados": [c["id"] for c in casos if c["id"] not in resultados]})
            print(json.dumps({**metrica, "consumo": registro.resumen()}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
