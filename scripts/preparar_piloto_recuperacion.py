"""Selecciona una muestra y sus evidencias para evaluar búsqueda multilingüe, sin API."""

import argparse
import csv
import hashlib
import re
from collections import Counter
from decimal import Decimal

try:
    from .construir_csv_maestro import PROCESADOS, RAIZ, guardar_control, leer_control
    from .descargar_fuentes import huella
    from .fragmentacion import CAMPOS_FRAGMENTOS, MODELO_EMBEDDINGS, sha_texto, tokenizador
except ImportError:
    from construir_csv_maestro import PROCESADOS, RAIZ, guardar_control, leer_control
    from descargar_fuentes import huella
    from fragmentacion import CAMPOS_FRAGMENTOS, MODELO_EMBEDDINGS, sha_texto, tokenizador

CARPETA_PILOTO = PROCESADOS / "piloto_recuperacion"
PREGUNTAS = RAIZ / "data/evaluacion_recuperacion.csv"
TARIFA = RAIZ / "data/tarifa_embeddings.csv"
SEMILLA = "economic-rag-piloto-v1"


def normalizar(texto):
    return re.sub(r"\s+", " ", texto).strip().casefold()


def leer_csv(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter=";"))


def escribir_csv(ruta, filas, campos=None):
    temporal = ruta.with_suffix(ruta.suffix + ".part")
    with temporal.open("w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos or list(filas[0]), delimiter=";", lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)
    temporal.replace(ruta)


def seleccionar(fragmentos, preguntas, tamano=64):
    seleccion, evidencias = {}, []
    for pregunta in preguntas:
        if pregunta["tipo"] != "positiva":
            continue
        ancla = normalizar(pregunta["ancla_evidencia"])
        halladas = [f for f in fragmentos if f["fuente_id"] == pregunta["fuente_esperada"] and ancla in normalizar(f["texto"])]
        if not ancla or not halladas:
            raise ValueError(f"Falta la evidencia revisada de {pregunta['pregunta_id']}.")
        for fila in halladas:
            seleccion[fila["fragmento_id"]] = (fila, "evidencia_de_referencia")
            evidencias.append({"pregunta_id": pregunta["pregunta_id"], "fragmento_id": fila["fragmento_id"],
                               "fuente_id": fila["fuente_id"], "ancla": pregunta["ancla_evidencia"]})
    orden = sorted(fragmentos, key=lambda f: sha_texto(SEMILLA + f["fragmento_id"]))
    fuentes = {f["fuente_id"] for f, _ in seleccion.values()}
    for fila in orden:
        if fila["fuente_id"] not in fuentes and int(fila["tokens"]) >= 80:
            seleccion[fila["fragmento_id"]] = (fila, "cobertura_de_fuente")
            fuentes.add(fila["fuente_id"])
    if len(seleccion) > tamano:
        raise ValueError("La muestra es demasiado pequeña para las evidencias y la cobertura de fuentes.")
    for fila in orden:
        if len(seleccion) == tamano:
            break
        if fila["fragmento_id"] not in seleccion and int(fila["tokens"]) >= 80:
            seleccion[fila["fragmento_id"]] = (fila, "distractor_determinista")
    if len(seleccion) != tamano:
        raise ValueError("No hay suficientes fragmentos candidatos.")
    return list(seleccion.values()), evidencias


def preparar(carpeta=CARPETA_PILOTO):
    control_fragmentos = leer_control(PROCESADOS / "control_fragmentos.csv")
    validacion = leer_control(PROCESADOS / "validacion_fragmentos.csv")
    ruta = PROCESADOS / "fragmentos_documentales.csv"
    digest = huella(ruta)
    if (validacion.get("resultado") != "correcto" or digest != validacion["sha256_fragmentos"]
            or digest != control_fragmentos["sha256:fragmentos_documentales.csv"]):
        raise ValueError("Los fragmentos no coinciden con su validación completa.")
    fragmentos = leer_csv(ruta)
    preguntas = leer_csv(PREGUNTAS)
    ids = {p["pregunta_id"] for p in preguntas}
    if len(ids) != len(preguntas) or any(p["tipo"] not in {"positiva", "sin_evidencia_esperada", "ruta_sql"} for p in preguntas):
        raise ValueError("Preguntas duplicadas o de tipo desconocido.")
    for f in fragmentos:
        if f["sha256_texto"] != sha_texto(f["texto"]) or f["estado_calidad"] != "candidato_textual":
            raise ValueError("Fragmento alterado o pendiente de revisión.")
    elegidos, evidencias = seleccionar(fragmentos, preguntas)
    carpeta.mkdir(parents=True, exist_ok=True)
    enc = tokenizador()
    muestra, seleccion, textos = [], [], {}
    for f, motivo in elegidos:
        cantidad = len(enc.encode_ordinary(f["texto"]))
        if cantidad != int(f["tokens"]) or cantidad > 600:
            raise ValueError("Tokens del fragmento incoherentes.")
        muestra.append(f)
        seleccion.append({"fragmento_id": f["fragmento_id"], "fuente_id": f["fuente_id"], "motivo": motivo, "tokens": cantidad})
        textos[f["sha256_texto"]] = cantidad
    preguntas_tokenizadas = [{**p, "tokens": len(enc.encode_ordinary(p["pregunta"]))} for p in preguntas]
    tokens_docs, tokens_preguntas = sum(textos.values()), sum(p["tokens"] for p in preguntas_tokenizadas)
    tarifa = leer_csv(TARIFA)[0]
    if tarifa["modelo"] != MODELO_EMBEDDINGS:
        raise ValueError("La tarifa corresponde a otro modelo.")
    precio = Decimal(tarifa["precio_usd_por_millon"])
    total = tokens_docs + tokens_preguntas
    if total > 40000:
        raise ValueError("La muestra supera el límite de 40.000 tokens del piloto.")
    escribir_csv(carpeta / "muestra.csv", muestra, CAMPOS_FRAGMENTOS)
    escribir_csv(carpeta / "seleccion.csv", seleccion)
    escribir_csv(carpeta / "preguntas.csv", preguntas_tokenizadas)
    escribir_csv(carpeta / "evidencias_esperadas.csv", evidencias)
    archivos = ["muestra.csv", "seleccion.csv", "preguntas.csv", "evidencias_esperadas.csv"]
    control = {"estado": "muestra_preparada", "api_utilizada_por_preparador": False, "modelo": MODELO_EMBEDDINGS, "dimensiones": 3072,
               "sha256_fragmentos": digest, "sha256_preguntas_originales": huella(PREGUNTAS),
               "semilla": SEMILLA, "fragmentos": len(muestra), "fuentes": len({f['fuente_id'] for f in muestra}),
               "textos_unicos": len(textos), "preguntas": len(preguntas),
               "preguntas_positivas": sum(p["tipo"] == "positiva" for p in preguntas),
               "tokens_documentos": tokens_docs, "tokens_preguntas": tokens_preguntas, "tokens_totales": total,
               "precio_usd_por_millon": str(precio), "fecha_tarifa": tarifa["fecha_verificacion"], "url_tarifa": tarifa["url"],
               "coste_estimado_usd": str(Decimal(total) * precio / 1000000),
               "coste_corpus_textual_sin_deduplicar_usd": str(Decimal(control_fragmentos["tokens_fragmentos"]) * precio / 1000000),
               **{f"sha256:{nombre}": huella(carpeta / nombre) for nombre in archivos}}
    guardar_control(carpeta / "control_piloto.csv", control)
    print(f"Piloto preparado sin API: {len(muestra)} fragmentos, {len(preguntas)} preguntas, {total:,} tokens.")
    print(f"Coste estimado de embeddings: {control['coste_estimado_usd']} USD. Estado: sin ejecutar.")
    return control


def main(argv=None):
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    csv.field_size_limit(2**31 - 1)
    preparar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
