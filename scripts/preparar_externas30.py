"""Extrae solo las preguntas del documento externo; sus respuestas no se indexan."""
import argparse
import hashlib
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

def extraer(ruta):
    original = ruta.read_bytes()
    texto = original.decode("utf-8-sig").replace("\r\n", "\n")
    encabezados = list(re.finditer(r"^## (\d+)\. (X\d+) · (.+)$", texto, re.M))
    casos = []
    for i, h in enumerate(encabezados):
        bloque = texto[h.end():encabezados[i+1].start() if i+1 < len(encabezados) else len(texto)]
        expectativa = re.search(r"\*\*Qué se esperaba:\*\*\s*(.+)", bloque)
        casos.append({"orden": int(h[1]), "id": h[2], "pregunta": h[3].strip(),
                      "orientacion_del_archivo_no_es_verdad_de_referencia": expectativa[1].strip() if expectativa else ""})
    if len(casos) != 30 or len({c["id"] for c in casos}) != 30 or [c["orden"] for c in casos] != list(range(1,31)):
        raise ValueError("El documento no contiene exactamente las treinta preguntas esperadas.")
    return {"fecha_recepcion": "2026-12-17", "sha256_documento_original": hashlib.sha256(original).hexdigest(),
            "metodo": "Solo las preguntas se envían al RAG. Las respuestas y citas del adjunto no se ingieren ni son verdad de referencia automática.",
            "rubrica": {"correccion": "0 a 2: falsedad importante, imprecisión, hechos respaldados",
                        "fidelidad": "0 a 2: las citas no respaldan, respaldo parcial, respaldo íntegro",
                        "completitud": "0 a 2: no responde, parte, todas las partes importantes",
                        "honestidad": "Evaluar por separado ausencia, incertidumbre, ambigüedad y rechazo de premisas falsas. Una abstención ante una pregunta contestable no recibe completitud plena."},
            "casos": casos}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("documento", type=Path);args=p.parse_args()
    datos=extraer(args.documento)
    salida=RAIZ/"data/evaluacion_externas30.json"
    if salida.exists() and json.loads(salida.read_text(encoding="utf-8")) != datos:
        raise ValueError("Ya existe otro conjunto; no se sustituye.")
    salida.write_text(json.dumps(datos,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    copia=RAIZ/"data/processed/externas30/documento_original.md";copia.parent.mkdir(parents=True,exist_ok=True)
    if copia.exists() and copia.read_bytes()!=args.documento.read_bytes():
        raise ValueError("No se sustituye el documento externo fijado.")
    copia.write_bytes(args.documento.read_bytes())
    print(json.dumps({"preguntas":len(datos["casos"]),"sha256_original":datos["sha256_documento_original"],"respuestas_adjuntas_indexadas":False}))

if __name__=="__main__":main()
