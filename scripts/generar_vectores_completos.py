"""Previsión por defecto; --ejecutar-api genera los lotes con un presupuesto global persistente."""

import argparse
import json
from contextlib import closing
from decimal import Decimal, InvalidOperation

from openai import APIStatusError, APIConnectionError

try:
    from .vectores_completos import (cargar_plan, bloquear, comprobar_pendientes, ejecutar, RUTA_CACHE,
                                    cargar_configuracion, Cache, PROCESADOS)
    from .errores_api import diagnosticar
except ImportError:
    from vectores_completos import (cargar_plan, bloquear, comprobar_pendientes, ejecutar, RUTA_CACHE,
                                   cargar_configuracion, Cache, PROCESADOS)
    from errores_api import diagnosticar


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ejecutar-api", action="store_true")
    p.add_argument("--presupuesto-usd", default="0.70")
    p.add_argument("--max-lotes", type=int)
    args = p.parse_args(argv)
    try:
        limite = Decimal(args.presupuesto_usd)
        if not limite.is_finite() or limite <= 0 or (args.max_lotes is not None and args.max_lotes <= 0):
            raise ValueError("Presupuesto o máximo de lotes inválidos.")
        plan, entradas, digest = cargar_plan()
        precio = Decimal(plan["resumen"]["precio_usd_por_millon"])
        with bloquear(RUTA_CACHE.with_suffix(".lock")), closing(Cache(RUTA_CACHE, solo_lectura=not args.ejecutar_api and RUTA_CACHE.exists())) as cache:
            pendientes = comprobar_pendientes(cache, entradas.values(), precio, limite, Decimal(0))
            print(json.dumps({"entradas_total": len(entradas), "pendientes": len(pendientes),
                "tokens_pendientes": sum(len(e.tokens) for e in pendientes), "presupuesto_global_usd": str(limite),
                "coste_pendiente_estimado_usd": str(Decimal(sum(len(e.tokens) for e in pendientes)) * precio / 1000000)}, ensure_ascii=False), flush=True)
            if not args.ejecutar_api:
                print("Previsión local; no se ha leído la clave ni llamado a la API.")
                return 0
            configuracion = cargar_configuracion()
            if configuracion.modelo_embeddings != plan["resumen"]["modelo"]:
                raise ValueError("El modelo configurado no coincide con el presupuestado.")
            estado = ejecutar(plan, entradas, digest, cache, configuracion.clave, precio, limite, args.max_lotes)
            print(json.dumps(estado, ensure_ascii=False, indent=2))
            return 0
    except APIStatusError as error:
        print(json.dumps(diagnosticar(error), ensure_ascii=False))
        print("Se conservan los lotes completados. No se repite una solicitud con resultado incierto.")
    except APIConnectionError:
        print("La solicitud no pudo confirmarse. Se detiene para revisar el uso antes de repetir cargos.")
    except (ValueError, RuntimeError, InvalidOperation) as error:
        print(str(error))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
