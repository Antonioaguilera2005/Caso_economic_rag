"""Prototipo conversacional RAG. Las llamadas nuevas requieren --ejecutar-api y presupuesto."""

import argparse
import json
import uuid
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from openai import APIStatusError, APIConnectionError

try:
    from .comprobar_openai import Configuracion, cargar_configuracion
    from .llm_rag import Modelo, Registro
    from .rag_economico import Rag
    from .construir_json_maestro import guardar_json
except ImportError:
    from comprobar_openai import Configuracion, cargar_configuracion
    from llm_rag import Modelo, Registro
    from rag_economico import Rag
    from construir_json_maestro import guardar_json


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pregunta", nargs="?")
    p.add_argument("--interactivo", action="store_true")
    p.add_argument("--ejecutar-api", action="store_true")
    p.add_argument("--presupuesto-usd", default="0.20")
    p.add_argument("--sesion")
    p.add_argument("--salida-json", type=Path)
    args = p.parse_args(argv)
    if not args.interactivo and not args.pregunta:
        p.error("Indica una pregunta o --interactivo.")
    try:
        config = cargar_configuracion() if args.ejecutar_api else Configuracion(clave="")
        sesion = args.sesion or uuid.uuid4().hex
        with closing(Registro(sesion, config.modelo_chat, Decimal(args.presupuesto_usd))) as registro, \
                closing(Rag(Modelo(config, registro, args.ejecutar_api))) as rag:
            print(f"Sesión {sesion}; presupuesto máximo {args.presupuesto_usd} USD. Modelo: {config.modelo_chat}.")
            historial, pregunta = [], args.pregunta
            while True:
                if pregunta is None:
                    pregunta = input("\nPregunta (/salir para terminar): ").strip()
                if pregunta in {"/salir", "/exit"}:
                    break
                if not pregunta:
                    pregunta = None
                    continue
                resultado = rag.preguntar(pregunta, historial)
                print("\n" + resultado["respuesta"])
                print("\nConsumo o reserva de sesión:", registro.resumen()["coste_o_reserva_usd"], "USD.")
                if args.salida_json:
                    args.salida_json.parent.mkdir(parents=True, exist_ok=True)
                    guardar_json(args.salida_json, resultado)
                historial.append({"pregunta": pregunta, "respuesta": resultado["respuesta"][:1800]})
                if not args.interactivo:
                    break
                pregunta = None
        return 0
    except APIStatusError as error:
        print(f"OpenAI devolvió HTTP {error.status_code}; no se repite automáticamente la solicitud.")
    except APIConnectionError:
        print("Solicitud sin confirmar; revisar el uso antes de repetir cargos.")
    except (ValueError, RuntimeError) as error:
        print(str(error))
    except (EOFError, KeyboardInterrupt):
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
