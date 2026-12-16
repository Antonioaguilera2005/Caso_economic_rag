"""Consulta series por códigos y dimensiones explícitos, con exportación CSV opcional."""

import argparse
import json
from contextlib import closing
from pathlib import Path

try:
    from .base_series import RUTA_BD, conectar_lectura
    from .consulta_series import ErrorConsulta, calcular_cambio, consultar_serie, exportar_resultado
except ImportError:
    from base_series import RUTA_BD, conectar_lectura
    from consulta_series import ErrorConsulta, calcular_cambio, consultar_serie, exportar_resultado


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bd", type=Path, default=RUTA_BD)
    parser.add_argument("--fuente", required=True)
    parser.add_argument("--indicador", required=True)
    parser.add_argument("--territorio")
    parser.add_argument("--territorio-nombre")
    parser.add_argument("--desde", required=True)
    parser.add_argument("--hasta", required=True)
    for campo in ("serie-id", "frecuencia", "unidad", "anio-base", "sexo", "edad", "fuente-estadistica"):
        parser.add_argument("--" + campo)
    parser.add_argument("--cambio", action="store_true", help="Calcula el cambio entre los dos extremos solicitados.")
    parser.add_argument("--salida", type=Path, help="Exporta los periodos con referencias en CSV UTF-8 y punto y coma.")
    parser.add_argument("--formato", choices=("json", "texto"), default="json")
    parser.add_argument("--salida-texto", type=Path, help="Guarda la evidencia de consulta como texto UTF-8 legible.")
    args = parser.parse_args(argv)
    filtros = {k: getattr(args, k) for k in ("serie_id", "frecuencia", "unidad", "anio_base", "sexo", "edad", "fuente_estadistica")
               if getattr(args, k) is not None}
    try:
        with closing(conectar_lectura(args.bd)) as conexion:
            resultado = consultar_serie(conexion, args.fuente, args.indicador, args.desde, args.hasta,
                                         args.territorio, args.territorio_nombre, filtros)
        cambio = calcular_cambio(resultado, args.desde, args.hasta) if args.cambio else None
        if args.salida:
            args.salida.parent.mkdir(parents=True, exist_ok=True)
            exportar_resultado(resultado, args.salida)
        if args.salida_texto:
            args.salida_texto.parent.mkdir(parents=True, exist_ok=True)
            args.salida_texto.write_text(resultado["texto_evidencia"], encoding="utf-8")
        resumen = {"serie": resultado["serie"], "desde": args.desde, "hasta": args.hasta,
                   "definicion_indicador": resultado["definicion_indicador"], "notas_metodologicas": resultado["notas_metodologicas"],
                   "advertencias": resultado["advertencias"], "resultados": resultado["resultados"], "cambio": cambio}
        if args.formato == "texto":
            print(resultado["texto_evidencia"])
            if cambio:
                print(json.dumps(cambio, ensure_ascii=False, indent=2))
        else:
            print(json.dumps({**resumen, "texto_evidencia": resultado["texto_evidencia"]}, ensure_ascii=False, indent=2))
        return 0
    except ErrorConsulta as error:
        print(json.dumps({"error": str(error), "candidatos": error.candidatos}, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
