"""Busca con los vectores de OpenAI; las preguntas nuevas requieren --ejecutar-api."""

import argparse
import json
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from openai import APIStatusError, APIConnectionError

try:
    from .busqueda_semantica import Buscador, vector_pregunta
    from .busqueda_local import buscar as buscar_lexico
except ImportError:
    from busqueda_semantica import Buscador, vector_pregunta
    from busqueda_local import buscar as buscar_lexico


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pregunta")
    p.add_argument("--tipo", choices=("todos", "documental", "datos"), default="todos")
    p.add_argument("--metodo", choices=("semantica", "hibrida", "lexica"), default="semantica")
    p.add_argument("--fuente")
    p.add_argument("--limite", type=int, default=5)
    p.add_argument("--ejecutar-api", action="store_true")
    p.add_argument("--presupuesto-usd", default="0.001")
    p.add_argument("--salida-json", type=Path)
    args = p.parse_args(argv)
    try:
        if not 1 <= args.limite <= 100:
            raise ValueError("Límite de resultados inválido.")
        with closing(Buscador()) as motor:
            if args.metodo == "lexica":
                ranking = buscar_lexico(motor.lexico, args.pregunta, 100, args.tipo)["resultados"]
                if args.fuente:
                    ranking = [r for r in ranking if any(ref["fuente_id"] == args.fuente for ref in r["referencias"])]
                uso = {"api_utilizada_para_consulta": False, "metodo": "lexica_sin_vector_de_pregunta"}
            else:
                vector, uso = vector_pregunta(args.pregunta, motor.control, args.ejecutar_api, Decimal(args.presupuesto_usd))
                if vector is None:
                    print(json.dumps({"estado": "pregunta_sin_vector_en_cache", **uso}, ensure_ascii=False))
                    print("Para vectorizar esta pregunta nueva utiliza --ejecutar-api. No se ha consumido API.")
                    return 0
                rankings = motor.clasificar(args.pregunta, vector, args.tipo, args.fuente)
                ranking = rankings[args.metodo]
            resultado = {**motor.presentar(args.pregunta, ranking, args.metodo, args.limite), "uso_consulta": uso}
        if args.salida_json:
            args.salida_json.parent.mkdir(parents=True, exist_ok=True)
            args.salida_json.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Candidatos con citas; comprobar su suficiencia antes de responder.")
        for n, r in enumerate(resultado["resultados"], 1):
            print(f"\n{n}. {r['titulo']} ({r['tipo']})")
            for ref in r["referencias"]:
                print(f"[{ref.get('fragmento_id') or ref.get('ficha_id')}] {ref['fuente_id']}; registros: {', '.join(ref['registro_ids'])}")
            print(r.get("pasaje_semantico", r["texto"])[:1200])
        print(json.dumps(uso, ensure_ascii=False))
        return 0
    except APIStatusError as error:
        print(f"OpenAI devolvió HTTP {error.status_code}; no se repite la solicitud.")
    except APIConnectionError:
        print("Solicitud sin confirmar; revisar el uso antes de repetir cargos.")
    except (ValueError, RuntimeError) as error:
        print(str(error))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
