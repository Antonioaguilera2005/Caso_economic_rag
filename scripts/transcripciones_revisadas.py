"""Publica solo transcripciones concretas con revisión visual y procedencia fijada."""

import json

try:
    from .construir_csv_maestro import RAIZ
    from .descargar_fuentes import huella
    from .fragmentacion import tokenizador, dividir, sha_texto
except ImportError:
    from construir_csv_maestro import RAIZ
    from descargar_fuentes import huella
    from fragmentacion import tokenizador, dividir, sha_texto

RUTA = RAIZ / "data/transcripciones_revisadas.json"


def cargar():
    datos = json.loads(RUTA.read_text(encoding="utf-8"))
    if datos.get("esquema") != "economic-rag-transcripciones-revisadas-v1":
        raise ValueError("Transcripciones incompatibles.")
    vistos = set()
    for r in datos["pasajes"]:
        if r["id"] in vistos or not r.get("sha256_pdf_revisado"):
            raise ValueError("Revisión visual duplicada o sin huella PDF fijada.")
        vistos.add(r["id"])
        if sha_texto(r["texto"]) != r.get("sha256_transcripcion_revisada"):
            raise ValueError("La transcripción cambió después de la revisión visual.")
    return datos


def entradas():
    datos = cargar()
    estados = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    catalogo = {f["fuente_id"]:f for f in json.loads((RAIZ / "data/fuentes_seleccionadas.json").read_text(encoding="utf-8"))}
    comprobados = set()
    enc = tokenizador()
    for r in datos["pasajes"]:
        fid = r["fuente_id"]
        estado,fuente = estados[fid],catalogo[fid]
        if estado["sha256"] != r["sha256_pdf_revisado"]:
            raise ValueError("La revisión pertenece a otra versión del PDF.")
        if fid not in comprobados:
            if huella(RAIZ / estado["ruta_local"]) != r["sha256_pdf_revisado"]:
                raise ValueError("El PDF revisado se modificó.")
            comprobados.add(fid)
        for a,b,n,solapados in dividir(r["texto"],enc):
            texto = r["texto"][a:b]
            frag = "f:" + sha_texto("revision_visual\0"+r["sha256_pdf_revisado"]+"\0"+r["id"]+f"\0{a}\0{b}\0"+texto)
            yield {"tipo":"documental","titulo":fuente["titulo"],"claves":r["seccion"],"texto":texto,
                "referencia":{"fragmento_id":frag,"fuente_id":fid,"titulo":fuente["titulo"],
                    "url_origen":fuente["url_origen"],"fecha_descarga":estado["fecha_descarga"],"sha256_origen":estado["sha256"],
                    "ubicacion_inicial":f"página PDF {r['pagina_pdf']}; página impresa {r['pagina_impresa']}; transcripción visual revisada",
                    "ubicacion_final":f"página PDF {r['pagina_pdf']}","registro_ids":[f"{fid}:{r['pagina_pdf']}"],
                    "grupo_id":"revision:"+r["id"],"inicio_grupo":a,"fin_grupo":b,"idioma":fuente["idioma"],
                    "tokens":n,"tokens_solapados":solapados,"tipo_procedencia":"transcripcion_visual_revisada",
                    "transcripcion_id":r["id"],"sha256_transcripcion":r["sha256_transcripcion_revisada"],
                    "fecha_revision":datos["fecha_revision"],"limites_revision":r["limites"],
                    "nota_transcripcion":r.get("nota_transcripcion",datos["metodo"])}}


if __name__ == "__main__":
    print(json.dumps({"fragmentos_admitidos":len(list(entradas())),"api_utilizada":False},ensure_ascii=False))
