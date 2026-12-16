"""Contrasta las 18 fichas cerradas con todas sus celdas y fija referencias antes de API."""

import json
import argparse

try:
    from .auditoria_jst import contrastar_indicadores
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
except ImportError:
    from auditoria_jst import contrastar_indicadores
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json

CASOS = RAIZ / "data/evaluacion_cierre_unidades.json"
CARPETA = PROCESADOS / "revision_cierre_unidades"
INDICADORES = ("bdebt", "expenditure", "money", "narrowm", "revenue", "tbus", "thh", "tloans", "tmort",
               "JSTtrilemmaIV", "bond_rate", "capital_tr", "debtgdp", "iy", "pop", "rgdpbarro", "risky_tr", "safe_tr")


def auditar(nombre_referencias="referencias.json"):
    datos = contrastar_indicadores(INDICADORES, CASOS, exigir_unidades_territoriales=False)
    ruta = CARPETA / nombre_referencias
    if ruta.exists() and json.loads(ruta.read_text(encoding="utf-8")) != datos:
        raise ValueError("Las referencias iniciales ya están fijadas; no se sustituyen.")
    if not ruta.exists():
        CARPETA.mkdir(parents=True, exist_ok=True)
        guardar_json(ruta, datos)
    print(json.dumps({"series": len(datos["pares_revisados"]), "valores": len(datos["valores_contrastados"]),
        "ausencias": len(datos["ausencias_contrastadas"]), "consultas_de_referencia": len(datos["consultas"])}, ensure_ascii=False))
    return datos


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--referencias", default="referencias.json")
    args = p.parse_args()
    if "/" in args.referencias or "\\" in args.referencias or not args.referencias.endswith(".json"):
        p.error("El nombre de referencias debe ser un archivo JSON de esta revisión.")
    auditar(args.referencias)
