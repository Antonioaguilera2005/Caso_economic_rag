"""Verifica las codificaciones binarias en una copia de la página oficial JST; sin API."""

import argparse
import copy
import json
from html.parser import HTMLParser
from pathlib import Path

try:
    from .descargar_fuentes import huella
except ImportError:
    from descargar_fuentes import huella

RAIZ = Path(__file__).resolve().parents[1]
RUTA = RAIZ / "data/jst_codificaciones_revisadas.json"


class TextoVisible(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ignorar = 0
        self.partes = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.ignorar += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.ignorar:
            self.ignorar -= 1

    def handle_data(self, datos):
        if not self.ignorar:
            self.partes.append(datos)


def seccion_paridades(html):
    parser = TextoVisible()
    parser.feed(html)
    texto = " ".join(" ".join(parser.partes).split())
    _, separador, resto = texto.partition("VARIABLES OVERVIEW")
    if not separador:
        raise ValueError("La página no contiene el resumen oficial de variables.")
    _, separador, resto = resto.partition("Peg Data")
    seccion, fin, _ = resto.partition("Bank Balance Sheet Ratios")
    if not separador or not fin:
        raise ValueError("No se puede delimitar la sección oficial de paridades.")
    return seccion.strip()


def validar(datos, html):
    if datos.get("esquema") != "economic-rag-codificaciones-jst-v1":
        raise ValueError("Formato de codificaciones JST incompatible.")
    if seccion_paridades(html) != datos["fuente"]["texto_seccion"]:
        raise ValueError("Cambió la sección revisada de paridades.")
    if set(datos["variables"]) != {"peg", "peg_strict"}:
        raise ValueError("La revisión solo cubre las dos codificaciones indicadas.")
    for codigo, entrada in datos["variables"].items():
        if entrada["cita_literal"] not in datos["fuente"]["texto_seccion"] or entrada["registro_id"] != "JST_WEB_VARIABLES:" + codigo:
            raise ValueError("Cita o identificador de codificación no revisados.")


def preparar(descargar=False):
    datos = json.loads(RUTA.read_text(encoding="utf-8"))
    manifiesto = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    original = RAIZ / manifiesto["JST_R6"]["ruta_local"]
    fuente = datos["fuente"]
    ruta_html = RAIZ / fuente["ruta"]
    if descargar and not ruta_html.exists():
        import hashlib
        import requests
        respuesta = requests.get(fuente["url"], timeout=60)
        respuesta.raise_for_status()
        validar(datos, respuesta.content.decode("utf-8"))
        if hashlib.sha256(respuesta.content).hexdigest() != fuente["sha256"]:
            raise ValueError("La web tiene otra huella; revisar esa versión antes de sustituir la copia conservada.")
        ruta_html.parent.mkdir(parents=True, exist_ok=True)
        ruta_html.write_bytes(respuesta.content)
    if not ruta_html.exists():
        raise ValueError("Falta la copia oficial de variables JST; usar preparar_codificaciones_jst.py --descargar.")
    if huella(original) != datos["sha256_datos"] or huella(ruta_html) != fuente["sha256"]:
        raise ValueError("Cambió el dato o la página oficial de codificaciones JST.")
    validar(datos, (RAIZ / fuente["ruta"]).read_text(encoding="utf-8"))
    resultado = {"sha256_datos": datos["sha256_datos"], "fuente": copy.deepcopy(fuente), "variables": {}}
    for codigo, entrada in datos["variables"].items():
        resultado["variables"][codigo] = {"unidad": "indicador binario (0/1)", "tipo_medida": "binaria",
            "calculo_cambio_permitido": False,
            "motivo_restriccion_cambio": "El indicador codifica estados 0/1, no porcentajes ni probabilidades. No se calcula un crecimiento porcentual macroeconómico de los códigos; se conservan los estados originales.",
            "procedencia_unidad": [{"registro_id": entrada["registro_id"], "cita_literal": entrada["cita_literal"],
                "ubicacion": fuente["ubicacion"], "titulo": "JST R6, codificaciones de paridad", "url": fuente["url"], "sha256": fuente["sha256"]}]}
    return resultado


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--descargar", action="store_true", help="Adquirir una copia pública si falta; no utiliza OpenAI.")
    argumentos = parser.parse_args()
    print(json.dumps({"api_utilizada": False, "variables": list(preparar(argumentos.descargar)["variables"])}))
