"""Comprueba una pregunta de seguimiento reutilizando el historial del caso numérico."""

import argparse
import json
from contextlib import closing
from decimal import Decimal

try:
    from .comprobar_openai import cargar_configuracion
    from .llm_rag import Modelo, Registro
    from .rag_economico import Rag, validar_redaccion
    from .contratos_rag import Redaccion
    from .construir_csv_maestro import PROCESADOS
    from .construir_json_maestro import guardar_json
except ImportError:
    from comprobar_openai import cargar_configuracion
    from llm_rag import Modelo, Registro
    from rag_economico import Rag, validar_redaccion
    from contratos_rag import Redaccion
    from construir_csv_maestro import PROCESADOS
    from construir_json_maestro import guardar_json


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ejecutar-api", action="store_true")
    p.add_argument("--sesion", default="integracion_rag_v1_2026-12-14")
    p.add_argument("--presupuesto-usd", default="0.50")
    args = p.parse_args()
    if not args.ejecutar_api:
        print("Preparado seguimiento de España a Francia conservando definición y años; sin API.")
        return 0
    carpeta = PROCESADOS / "evaluacion_rag"
    anterior = json.loads((carpeta / "paro_nacional.json").read_text(encoding="utf-8"))
    historial = [{"pregunta": anterior["pregunta"], "respuesta": anterior["respuesta"][:1800]}]
    config = cargar_configuracion()
    with closing(Registro(args.sesion, config.modelo_chat, Decimal(args.presupuesto_usd))) as registro, \
            closing(Rag(Modelo(config, registro, True))) as rag:
        r = rag.preguntar("¿Y en Francia, con la misma definición y los mismos años?", historial)
        guardar_json(carpeta / "seguimiento_francia.json", r)
        (carpeta / "seguimiento_francia.md").write_text(r["respuesta"] + "\n", encoding="utf-8")
        validar_redaccion(Redaccion.model_validate(r["redaccion"]), r["evidencias"], True)
        consulta = r["consultas"][0]["resultado"] if r["consultas"] else None
        correcto = (consulta is not None and consulta["serie"]["territorio_codigo"] == "FRA"
            and consulta["serie"]["indicador_codigo"] == "SL.UEM.TOTL.NE.ZS"
            and consulta["desde"] == "2008" and consulta["hasta"] == "2015")
        resultado = {"estado": r["estado"], "conserva_definicion_periodo_y_cambia_pais": correcto,
                     "sesion": registro.resumen(), "limites": r["limites"]}
        guardar_json(carpeta / "seguimiento_resumen.json", resultado)
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
