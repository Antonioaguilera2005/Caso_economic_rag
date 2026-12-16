"""Busca pasajes o descripciones del catálogo local con referencias; no genera una respuesta."""

import argparse
import json
from contextlib import closing
from pathlib import Path

try:
    from .busqueda_local import conectar, buscar
except ImportError:
    from busqueda_local import conectar, buscar


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pregunta")
    p.add_argument("--tipo", choices=("todos", "documental", "datos"), default="todos")
    p.add_argument("--limite", type=int, default=5)
    p.add_argument("--salida-json", type=Path)
    args = p.parse_args()
    with closing(conectar()) as c:
        resultado = buscar(c, args.pregunta, args.limite, args.tipo)
    if args.salida_json:
        args.salida_json.parent.mkdir(parents=True, exist_ok=True)
        args.salida_json.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Candidatos locales; requieren comprobar si resuelven la pregunta. Sin consumo de API.")
    for n, r in enumerate(resultado["resultados"], 1):
        print(f"\n{n}. {r['titulo']} ({r['tipo']})")
        for ref in r["referencias"]:
            print(f"Referencia: {ref.get('fragmento_id') or ref.get('ficha_id')}; fuente: {ref['fuente_id']}; registros: {', '.join(ref['registro_ids'])}")
        print(r["texto"][:1000])
    if not resultado["resultados"]:
        print("No se han localizado candidatos con estos términos.")


if __name__ == "__main__":
    main()
