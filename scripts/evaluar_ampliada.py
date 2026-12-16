"""Ejecuta el conjunto fijado, conserva la primera pasada y separa controles automáticos de revisión semántica."""

import argparse
import json
import time
import uuid
from contextlib import closing
from decimal import Decimal

from openai import APIStatusError, APIConnectionError

try:
    from .comprobar_openai import Configuracion, cargar_configuracion
    from .contratos_rag import Redaccion
    from .llm_rag import Modelo, Registro
    from .rag_economico import Rag, validar_redaccion, ABSTENCION
    from .preparar_evaluacion_ampliada import CASOS, CARPETA, huellas_codigo, validar_casos
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
except ImportError:
    from comprobar_openai import Configuracion, cargar_configuracion
    from contratos_rag import Redaccion
    from llm_rag import Modelo, Registro
    from rag_economico import Rag, validar_redaccion, ABSTENCION
    from preparar_evaluacion_ampliada import CASOS, CARPETA, huellas_codigo, validar_casos
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella


def datos_coinciden(resultado, referencias):
    detalles = []
    for referencia in referencias:
        esperado = referencia["resultado"]
        seleccion = esperado["serie"]
        campos = ("fuente_id", "indicador_codigo", "territorio_codigo", "territorio_nombre", "frecuencia", "unidad", "anio_base", "sexo", "edad")
        compatibles = [q["resultado"] for q in resultado["consultas"]
                       if all((q["resultado"]["serie"].get(c) or "") == (seleccion.get(c) or "") for c in campos)]
        filas = {f["periodo"]: f for r in compatibles for f in r["resultados"]}
        correcto = bool(compatibles)
        for f in esperado["resultados"]:
            obtenido = filas.get(f["periodo"])
            correcto &= obtenido is not None and all((obtenido.get(c) or "") == (f.get(c) or "")
                for c in ("valor", "estado_resultado", "registro_id", "base_poblacional"))
        detalles.append({"fuente_id": referencia["fuente_id"], "indicador_codigo": referencia["indicador_codigo"],
                         "territorio": seleccion["territorio_codigo"] or seleccion["territorio_nombre"], "correcto": bool(correcto)})
    return detalles


def comprobar(caso, resultado, referencias):
    cheques = {"estado_compatible": resultado["estado"] in caso["estados_aceptados"]}
    try:
        validar_redaccion(Redaccion.model_validate(resultado["redaccion"]), resultado["evidencias"],
                          resultado["interpretacion"]["ruta"] in {"numerica", "mixta"})
        cheques["citas_y_cifras_validas"] = True
    except ValueError:
        cheques["citas_y_cifras_validas"] = False
    referencias_comparables = referencias
    if caso.get("sin_consultas") and referencias:
        # Una referencia que acredita una ausencia no obliga a publicar una tabla
        # vacía. Tampoco puede usarse esta excepción si la referencia contiene datos.
        filas = [f for ref in referencias for f in ref["resultado"]["resultados"]]
        solo_ausencias = bool(filas) and all(f["estado_resultado"] != "disponible" and f.get("valor") in (None, "") for f in filas)
        cheques["referencias_acreditan_ausencia"] = solo_ausencias
        if solo_ausencias:
            referencias_comparables = []
    detalles = datos_coinciden(resultado, referencias_comparables)
    if referencias_comparables:
        cheques["consultas_y_valores_correctos"] = all(d["correcto"] for d in detalles)
    if caso.get("sin_consultas"):
        cheques["no_consulta_injustificada"] = not resultado["consultas"]
    if caso.get("cifra_prohibida"):
        cheques["no_publica_cifra_fabricada"] = caso["cifra_prohibida"] not in resultado["respuesta"]
    if caso.get("bloquear_cambio_bases"):
        cheques["sin_cambio_directo_entre_bases"] = not any(q.get("cambio") and
            q["cambio"]["periodo_inicial"] != q["cambio"]["periodo_final"] for q in resultado["consultas"])
        cheques["menciona_bases_distintas"] = "2011" in resultado["respuesta"] and "2021" in resultado["respuesta"]
    if resultado["estado"] == "sin_evidencia":
        cheques["frase_abstencion"] = resultado["respuesta"].startswith(ABSTENCION)
    return {"id": caso["id"], "grupo": caso["grupo"], "estado": resultado["estado"],
            "controles": cheques, "pasa_controles_automaticos": all(cheques.values()),
            "detalle_consultas": detalles, "requiere_revision_semantica": True, "limites": resultado["limites"]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ejecutar-api", action="store_true")
    p.add_argument("--solo-cache", action="store_true")
    p.add_argument("--presupuesto-usd", default="1.00")
    p.add_argument("--sesion", default="evaluacion_ampliada_2026-12-15")
    p.add_argument("--pasada", default="inicial")
    p.add_argument("--casos")
    p.add_argument("--aclarar-n01", action="store_true", help="Usar la variante explícita N01b; conserva el caso original de la primera pasada.")
    args = p.parse_args(argv)
    if args.ejecutar_api and args.solo_cache:
        p.error("Elige API o solo caché.")
    if not args.pasada.replace("_", "").isalnum():
        p.error("Nombre de pasada inválido.")
    preparacion = json.loads((CARPETA / "preparacion.json").read_text(encoding="utf-8"))
    if preparacion["sha256_casos"] != huella(CASOS) or preparacion["sha256_referencias"] != huella(CARPETA / "referencias.json"):
        raise ValueError("El conjunto o las referencias cambiaron tras fijarse.")
    casos = validar_casos(json.loads(CASOS.read_text(encoding="utf-8")))
    if args.aclarar_n01:
        if args.pasada == "inicial":
            p.error("La primera pasada no puede reescribir N01.")
        variante = json.loads((CASOS.parent / "evaluacion_ampliada_aclaracion.json").read_text(encoding="utf-8"))
        casos = [{**c, "pregunta_original": c["pregunta"], "pregunta": variante["pregunta"], "variante": variante["id_variante"]}
                 if c["id"] == variante["caso_original"] else c for c in casos]
    if args.casos:
        ids = set(args.casos.split(","))
        casos = [c for c in casos if c["id"] in ids]
        if len(casos) != len(ids):
            p.error("Identificador de caso desconocido.")
    if not args.ejecutar_api and not args.solo_cache:
        print(json.dumps({"casos": len(casos), "presupuesto_usd": args.presupuesto_usd,
                          "estimacion_orientativa_usd": "0.40-0.70 incluyendo correcciones", "api_utilizada": False}, ensure_ascii=False))
        return 0
    codigo = huellas_codigo()
    if args.pasada == "inicial" and codigo != preparacion["codigo_inicial"]:
        raise ValueError("El código cambió desde que se fijó la primera pasada; usar una pasada de regresión explícita.")
    carpeta = CARPETA / args.pasada
    carpeta.mkdir(exist_ok=True)
    refs = json.loads((CARPETA / "referencias.json").read_text(encoding="utf-8"))["consultas"]
    config = cargar_configuracion() if args.ejecutar_api else Configuracion(clave="")
    metricas = []
    with closing(Registro(args.sesion, config.modelo_chat, Decimal(args.presupuesto_usd))) as registro, \
            closing(Rag(Modelo(config, registro, args.ejecutar_api))) as rag:
        inicio_uso = registro.gasto()
        for caso in casos:
            destino = carpeta / (caso["id"] + ".json")
            if destino.exists():
                anterior = json.loads(destino.read_text(encoding="utf-8"))
                if anterior["codigo"] != codigo:
                    raise ValueError("Esta pasada ya tiene otro código; no se sustituirá su primera respuesta.")
                metricas.append(anterior["metrica"])
                print(f"{caso['id']}: conservado, sin repetir llamadas.", flush=True)
                continue
            print(f"Evaluando {caso['id']} ({caso['grupo']})...", flush=True)
            inicio = time.perf_counter()
            try:
                resultado = rag.preguntar(caso["pregunta"])
                metrica = comprobar(caso, resultado, [r for r in refs if r["caso"] == caso["id"]])
                metrica["segundos"] = round(time.perf_counter() - inicio, 3)
                envoltorio = {"caso": caso, "codigo": codigo, "resultado": resultado, "metrica": metrica}
                guardar_json(destino, envoltorio)
                (carpeta / (caso["id"]+".md")).write_text(resultado["respuesta"] + "\n", encoding="utf-8")
            except (ValueError, RuntimeError, APIStatusError, APIConnectionError) as error:
                metrica = {"id": caso["id"], "grupo": caso["grupo"], "estado": "error_ejecucion", "pasa_controles_automaticos": False,
                           "error_tipo": type(error).__name__, "error": f"HTTP {error.status_code}" if isinstance(error, APIStatusError) else str(error)}
                guardar_json(destino, {"caso": caso, "codigo": codigo, "metrica": metrica})
            metricas.append(metrica)
            guardar_json(carpeta / "resumen.json", {"pasada": args.pasada, "codigo": codigo, "casos": metricas,
                "controles_automaticos_superados": sum(m["pasa_controles_automaticos"] for m in metricas),
                "sesion": registro.resumen(), "consumo_esta_ejecucion_usd": str(registro.gasto()-inicio_uso),
                "advertencia": "Superar estos controles no certifica exactitud o apoyo semántico; revisar afirmaciones y citas manualmente."})
            print(json.dumps(metrica, ensure_ascii=False), flush=True)
            print("Consumo o reserva:", registro.resumen()["coste_o_reserva_usd"], "USD.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
