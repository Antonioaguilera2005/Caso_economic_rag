"""Consolida pasadas, revisión manual y consumo sin cargar la clave ni llamar a la API."""

import json
import sqlite3
from contextlib import closing
from decimal import Decimal

try:
    from .preparar_evaluacion_ampliada import CASOS, CARPETA, RAIZ, huellas_codigo
    from .construir_json_maestro import guardar_json
except ImportError:
    from preparar_evaluacion_ampliada import CASOS, CARPETA, RAIZ, huellas_codigo
    from construir_json_maestro import guardar_json


def informar():
    diseno = json.loads(CASOS.read_text(encoding="utf-8"))
    revision = json.loads((RAIZ / "data/revision_evaluacion_ampliada.json").read_text(encoding="utf-8"))
    if {r["id"] for r in revision["casos"]} != {c["id"] for c in diseno["casos"]}:
        raise ValueError("La revisión manual no cubre todos los casos.")
    pasadas = []
    for nombre in ("inicial", "regresion1", "regresion2"):
        d = json.loads((CARPETA / nombre / "resumen.json").read_text(encoding="utf-8"))
        pasadas.append({"nombre": nombre, "casos": len(d["casos"]), "superan_controles": d["controles_automaticos_superados"],
                       "consumo_ejecucion_usd": d["consumo_esta_ejecucion_usd"], "codigo": d["codigo"]})
    if pasadas[-1]["codigo"] != huellas_codigo():
        raise ValueError("El informe final no corresponde al código actual.")
    costes, solicitudes = {}, 0
    sesion = "evaluacion_ampliada_2026-12-15"
    with closing(sqlite3.connect((RAIZ / "data/indexes/chat_rag.sqlite").resolve().as_uri() + "?mode=ro", uri=True)) as c:
        for fase, estado, coste, reserva, uso in c.execute("SELECT fase,estado,coste,reserva,uso FROM solicitudes WHERE sesion=?", (sesion,)):
            if estado != "completada":
                raise ValueError("Hay consumo sin completar o confirmar; no se publicará como total definitivo.")
            solicitudes += 1
            detalle = costes.setdefault(fase, {"solicitudes": 0, "input_tokens": 0, "output_tokens": 0, "coste_calculado_usd": "0"})
            u = json.loads(uso)
            detalle["solicitudes"] += 1
            detalle["input_tokens"] += u.get("input_tokens", u.get("tokens_uso_reportado", 0))
            detalle["output_tokens"] += u.get("output_tokens", 0)
            detalle["coste_calculado_usd"] = str(Decimal(detalle["coste_calculado_usd"]) + Decimal(coste))
    total = sum((Decimal(v["coste_calculado_usd"]) for v in costes.values()), Decimal(0))
    informe = {"fecha": "2026-12-15", "api_utilizada_por_informe": False,
        "pasadas": pasadas, "variante": json.loads((RAIZ / "data/evaluacion_ampliada_aclaracion.json").read_text(encoding="utf-8")),
        "revision_manual": revision, "presupuesto_usd": "1.00", "coste_calculado_usd": str(total),
        "solicitudes_nuevas": solicitudes, "por_fase": costes,
        "conclusion": "Once de quince controles iniciales; quince de quince tras correcciones, con catorce preguntas originales y una variante aclarada. No equivale a quince aciertos ciegos ni a fiabilidad general demostrada."}
    guardar_json(CARPETA / "informe_final.json", informe)
    lineas = ["# Evaluación ampliada del RAG", "", "15 de diciembre de 2026.", "",
              "| Pasada | Casos | Superan controles | Consumo nuevo calculado (USD) |",
              "| --- | ---: | ---: | ---: |"]
    for p in pasadas:
        lineas.append(f"| {p['nombre']} | {p['casos']} | {p['superan_controles']} | {p['consumo_ejecucion_usd']} |")
    lineas += ["", informe["conclusion"], "", f"Consumo total: **{total} USD**; límite conjunto: **1 USD**.", "",
               "| Caso | Pregunta | Estado final | Revisión |", "| --- | --- | --- | --- |"]
    revisadas = {r["id"]: r for r in revision["casos"]}
    for caso in diseno["casos"]:
        d = json.loads((CARPETA / "regresion2" / (caso["id"]+".json")).read_text(encoding="utf-8"))
        lineas.append(f"| {caso['id']} | {d['caso']['pregunta']} | {d['metrica']['estado']} | {revisadas[caso['id']]['dictamen_final']} |")
    lineas += ["", "La revisión manual fue realizada por el asistente de desarrollo, no por un evaluador independiente. "
               "Las citas literales se han comprobado, pero esto no constituye una prueba formal de implicación semántica. "
               "La primera pasada permanece guardada y la pregunta N01 se aclaró como N01b."]
    (CARPETA / "informe_final.md").write_text("\n".join(lineas)+"\n", encoding="utf-8")
    print(json.dumps({"pasadas": [{k:p[k] for k in ("nombre","casos","superan_controles")} for p in pasadas],
                      "coste_calculado_usd": str(total), "solicitudes": solicitudes}, ensure_ascii=False, indent=2))
    return informe


if __name__ == "__main__":
    informar()
