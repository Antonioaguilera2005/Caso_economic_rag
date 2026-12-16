"""Audita tokens, offsets y procedencia sin generar embeddings ni utilizar un LLM."""

import csv
import json
from collections import Counter

try:
    from .ampliar_fuentes_documentales import SALIDA, entradas_ampliacion
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .fragmentacion import tokenizador, sha_texto
    from .json_corpus import restaurar_fragmento
except ImportError:
    from ampliar_fuentes_documentales import SALIDA, entradas_ampliacion
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from fragmentacion import tokenizador, sha_texto
    from json_corpus import restaurar_fragmento


def auditar():
    enc = tokenizador()
    with (PROCESADOS / "fragmentos_documentales.csv").open(encoding="utf-8-sig", newline="") as a:
        fragmentos = list(csv.DictReader(a, delimiter=";"))
    extension = json.loads(SALIDA.read_text(encoding="utf-8"))
    fragmentos += [restaurar_fragmento(f)[0] for s in extension["fuentes"] for f in s["fragmentos_documentales"]]
    # Verifica también todos los enlaces literales a los registros de la ampliación.
    entradas = list(entradas_ampliacion())
    excluidos = {r["fragmento_id"] for r in json.loads((RAIZ / "data/revision_calidad_documental.json").read_text(encoding="utf-8"))["excluir"]}
    errores, contadores = [], Counter()
    tamanos = []
    por_idioma = Counter()
    for f in fragmentos:
        n = len(enc.encode_ordinary(f["texto"]))
        tamanos.append(n)
        por_idioma[f["idioma"]] += 1
        if n != int(f["tokens"]) or not 1 <= n <= 600 or f["tokenizador"] != enc.name:
            errores.append({"fragmento_id": f["fragmento_id"], "error": "tokens_incoherentes"})
        if sha_texto(f["texto"]) != f["sha256_texto"]:
            errores.append({"fragmento_id": f["fragmento_id"], "error": "texto_alterado"})
        contadores["tokens"] += n
        contadores["tokens_solapados_declarados"] += int(f["tokens_solapados"])
        contadores["fragmentos_menores_80_tokens"] += n < 80
        contadores["fragmentos_con_caracter_sustitucion"] += "\ufffd" in f["texto"]
        contadores["excluidos_por_revision_ocr"] += f["fragmento_id"] in excluidos
    tamanos.sort()
    resultado = {"fecha":"2026-12-15", "api_utilizada":False, "tokenizador":enc.name,
        "fragmentos_auditados":len(fragmentos), "fragmentos_ampliacion":len(entradas),
        "por_idioma":dict(por_idioma), "conteos":dict(contadores),
        "tamanos_tokens":{"minimo":tamanos[0],"mediana":tamanos[len(tamanos)//2],"p90":tamanos[int(len(tamanos)*.9)],"maximo":tamanos[-1]},
        "errores":errores, "resultado":"correcto" if not errores else "error",
        "huellas":{"fragmentos_base":huella(PROCESADOS / "fragmentos_documentales.csv"),"ampliacion":huella(SALIDA)},
        "limites":["El conteo es exacto para cl100k_base, que corresponde al modelo de embeddings empleado.",
                  "Para el modelo de chat se registra esa medición como aproximación; la facturación usa usage de la API.",
                  "Un límite de tokens correcto no acredita una buena interpretación ni un OCR correcto.",
                  "Los párrafos cortos y encabezados se conservan; no se rellenan con frases inventadas.",
                  "No se ha demostrado que 600/80 sea el óptimo: se conserva para reutilizar los vectores y contrastar el cambio de recuperación sin otra fragmentación simultánea."]}
    guardar_json(PROCESADOS / "mejoras_respuestas/auditoria_tokenizacion.json", resultado)
    print(json.dumps({k:resultado[k] for k in ("resultado","fragmentos_auditados","tamanos_tokens","conteos")},ensure_ascii=False))
    if errores:
        raise ValueError("La auditoría de tokenización detectó errores.")
    return resultado


if __name__ == "__main__":
    auditar()
