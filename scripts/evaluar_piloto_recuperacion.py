"""Previsión gratuita por defecto; --ejecutar-api genera embeddings facturables del piloto."""

import argparse
import csv
import json
import math
from collections import defaultdict
from contextlib import closing
from decimal import Decimal, InvalidOperation

from openai import APIConnectionError, APIStatusError, AuthenticationError, RateLimitError

try:
    from .comprobar_openai import cargar_configuracion
    from .construir_csv_maestro import RAIZ, PROCESADOS, guardar_control, leer_control
    from .descargar_fuentes import huella
    from .embeddings_piloto import Cache, Entrada, generar, presupuesto
    from .fragmentacion import MODELO_EMBEDDINGS, sha_texto, tokenizador
    from .preparar_piloto_recuperacion import CARPETA_PILOTO, leer_csv, escribir_csv
except ImportError:
    from comprobar_openai import cargar_configuracion
    from construir_csv_maestro import RAIZ, PROCESADOS, guardar_control, leer_control
    from descargar_fuentes import huella
    from embeddings_piloto import Cache, Entrada, generar, presupuesto
    from fragmentacion import MODELO_EMBEDDINGS, sha_texto, tokenizador
    from preparar_piloto_recuperacion import CARPETA_PILOTO, leer_csv, escribir_csv

RUTA_CACHE = RAIZ / "data/indexes/piloto_embeddings.sqlite"


def cargar_plan(carpeta=CARPETA_PILOTO):
    control = leer_control(carpeta / "control_piloto.csv")
    if not control or control["modelo"] != MODELO_EMBEDDINGS or int(control["dimensiones"]) != 3072:
        raise ValueError("Falta un piloto compatible preparado y verificado.")
    if huella(PROCESADOS / "fragmentos_documentales.csv") != control["sha256_fragmentos"]:
        raise ValueError("El corpus documental cambió; vuelve a preparar el piloto.")
    for nombre in ("muestra.csv", "seleccion.csv", "preguntas.csv", "evidencias_esperadas.csv"):
        if huella(carpeta / nombre) != control[f"sha256:{nombre}"]:
            raise ValueError(f"El archivo {nombre} ha cambiado desde la preparación.")
    muestra, preguntas, evidencias = [leer_csv(carpeta / nombre) for nombre in ("muestra.csv", "preguntas.csv", "evidencias_esperadas.csv")]
    enc = tokenizador()
    entradas = []
    por_fragmento, por_pregunta = {}, {}
    for fila in muestra:
        if fila["estado_calidad"] != "candidato_textual" or sha_texto(fila["texto"]) != fila["sha256_texto"]:
            raise ValueError("Texto alterado o no admitido en la muestra.")
        entrada = Entrada(fila["texto"], tuple(enc.encode_ordinary(fila["texto"])), control["modelo"], 3072)
        if len(entrada.tokens) != int(fila["tokens"]) or len(entrada.tokens) > 600:
            raise ValueError("Tamaño de fragmento incoherente.")
        entradas.append(entrada)
        por_fragmento[fila["fragmento_id"]] = entrada
    for fila in preguntas:
        entrada = Entrada(fila["pregunta"], tuple(enc.encode_ordinary(fila["pregunta"])), control["modelo"], 3072)
        if len(entrada.tokens) != int(fila["tokens"]):
            raise ValueError("Tamaño de pregunta incoherente.")
        entradas.append(entrada)
        por_pregunta[fila["pregunta_id"]] = entrada
    if any(e["fragmento_id"] not in por_fragmento or e["pregunta_id"] not in por_pregunta for e in evidencias):
        raise ValueError("Una evidencia no pertenece a la muestra o a las preguntas.")
    return control, muestra, preguntas, evidencias, entradas, por_fragmento, por_pregunta


def clasificar(vector_pregunta, documentos):
    puntajes = [(math.fsum(a * b for a, b in zip(vector_pregunta, vector, strict=True)), clave)
                for clave, vector in documentos.items()]
    return sorted(puntajes, key=lambda x: (-x[0], x[1]))


def medir(ids_recuperados, esperados):
    rango = next((i for i, ids in enumerate(ids_recuperados, 1) if set(ids) & esperados), None)
    return {"hit_1": int(rango == 1), "hit_5": int(rango is not None and rango <= 5),
            "rango_primera_evidencia": rango or "", "reciproco_rango": 1 / rango if rango else 0}


def evaluar(cache, carpeta=CARPETA_PILOTO):
    control, muestra, preguntas, evidencias, entradas, por_fragmento, por_pregunta = cargar_plan(carpeta)
    if any(cache.obtener(e) is None for e in entradas):
        raise ValueError("Faltan embeddings en caché; no puede medirse aún la recuperación.")
    documentos, relaciones, esperadas = {}, defaultdict(list), defaultdict(set)
    for f in muestra:
        entrada = por_fragmento[f["fragmento_id"]]
        documentos[entrada.clave] = cache.obtener(entrada)
        relaciones[entrada.clave].append(f)
    for e in evidencias:
        esperadas[e["pregunta_id"]].add(e["fragmento_id"])
    recuperados, metricas = [], []
    for pregunta in preguntas:
        qid = pregunta["pregunta_id"]
        ranking = clasificar(cache.obtener(por_pregunta[qid]), documentos)
        ids_recuperados = [[f["fragmento_id"] for f in relaciones[clave]] for _, clave in ranking]
        metrica = medir(ids_recuperados, esperadas[qid]) if pregunta["tipo"] == "positiva" else {
            "hit_1": "", "hit_5": "", "rango_primera_evidencia": "", "reciproco_rango": ""}
        metricas.append({"pregunta_id": qid, "par_id": pregunta["par_id"], "idioma": pregunta["idioma"],
                         "tipo": pregunta["tipo"], **metrica, "score_primero": ranking[0][0]})
        for rango, (score, clave) in enumerate(ranking[:5], 1):
            f = relaciones[clave][0]
            recuperados.append({"pregunta_id": qid, "pregunta": pregunta["pregunta"], "tipo": pregunta["tipo"],
                "rango": rango, "similitud_coseno": score, "fragmentos_ids": "|".join(ids_recuperados[rango - 1]),
                "fuente_id_representativa": f["fuente_id"], "titulo": f["titulo"], "idioma_documento": f["idioma"],
                "ubicacion_inicial": f["ubicacion_inicial"], "ubicacion_final": f["ubicacion_final"],
                "url_origen": f["url_origen"], "texto": f["texto"]})
    resumen = []
    for idioma in ("es", "en"):
        grupo = [m for m in metricas if m["idioma"] == idioma and m["tipo"] == "positiva"]
        resumen.append({"idioma": idioma, "preguntas_positivas": len(grupo),
                        **{k: sum(m[k] for m in grupo) / len(grupo) for k in ("hit_1", "hit_5", "reciproco_rango")}})
    escribir_csv(carpeta / "recuperados.csv", recuperados)
    escribir_csv(carpeta / "metricas.csv", metricas)
    escribir_csv(carpeta / "resumen_metricas.csv", resumen)
    guardar_control(carpeta / "resultado_piloto.csv", {"estado": "evaluado_con_embeddings", "modelo": control["modelo"],
                    "sha256_muestra": control["sha256:muestra.csv"], "sha256_preguntas": control["sha256:preguntas.csv"],
                    "sha256_evidencias": control["sha256:evidencias_esperadas.csv"], "preguntas": len(preguntas),
                    **{f"sha256:{n}": huella(carpeta / n) for n in ("recuperados.csv", "metricas.csv", "resumen_metricas.csv")}})
    guardar_control(carpeta / "control_piloto.csv", {**control, "estado": "evaluado_con_embeddings"})
    return resumen


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--ejecutar-api", action="store_true", help="Envía una única solicitud de embeddings con coste de API.")
    grupo.add_argument("--solo-cache", action="store_true", help="Evalúa exclusivamente con vectores ya guardados, sin API.")
    parser.add_argument("--presupuesto-usd", default="0.01", help="Máximo estimado de esta ejecución según la tarifa registrada.")
    args = parser.parse_args(argv)
    csv.field_size_limit(2**31 - 1)
    try:
        control, _, _, _, entradas, _, _ = cargar_plan()
        with closing(Cache(RUTA_CACHE)) as cache:
            precio, limite = Decimal(control["precio_usd_por_millon"]), Decimal(args.presupuesto_usd)
            _, plan = presupuesto(entradas, cache, precio, limite)
            print(json.dumps({"modelo": control["modelo"], "tarifa_verificada": control["fecha_tarifa"],
                              "presupuesto_usd": str(limite), **plan}, ensure_ascii=False, indent=2))
            if not args.ejecutar_api and not args.solo_cache:
                print("Previsión local. No se han enviado solicitudes. Usa --ejecutar-api cuando hayas configurado la clave y la facturación.")
                return 0
            if args.ejecutar_api and plan["entradas_pendientes"]:
                configuracion = cargar_configuracion()
                if configuracion.modelo_embeddings != control["modelo"]:
                    raise ValueError("El modelo configurado no coincide con el presupuestado.")
                print("Se enviará ahora una solicitud facturable de embeddings; no se llamará al modelo de chat.", flush=True)
                uso = generar(entradas, cache, configuracion.clave, precio, limite)
                guardar_control(CARPETA_PILOTO / "uso_api.csv", uso)
            resumen = evaluar(cache)
            print(json.dumps(resumen, ensure_ascii=False, indent=2))
            return 0
    except AuthenticationError:
        print("OpenAI rechazó la clave. Revisa OPENAI_API_KEY en .env; el valor permanece oculto.")
    except RateLimitError:
        print("OpenAI rechazó la solicitud por cuota o límite. Revisa facturación y límites; no se reintentó.")
    except APIConnectionError:
        print("No se confirmó la solicitud. Puede haber consumo aunque no haya respuesta; revisa uso y caché antes de repetir.")
    except APIStatusError as error:
        print(f"OpenAI devolvió HTTP {error.status_code}; no se reintentó la solicitud.")
    except InvalidOperation:
        print("El presupuesto debe ser un importe decimal válido en USD.")
    except (ValueError, RuntimeError) as error:
        print(str(error))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
