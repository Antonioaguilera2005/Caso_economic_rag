"""Adquiere originales y prepara una ampliación JSON documental verificable, sin LLM."""

import argparse
import csv
import io
import json
from collections import Counter
from pathlib import Path

try:
    from .construir_csv_maestro import RAIZ, PROCESADOS, registro_fuente
    from .construir_json_maestro import guardar_json
    from .csv_comun import CAMPOS, EscritorParte
    from .csv_documentos import exportar_html, exportar_txt, exportar_pdf
    from .descargar_fuentes import main as descargar, huella
    from .fragmentacion import agrupar, dividir, crear_fragmento, fila_revision, tokenizador
    from .json_corpus import serializar_registro, objeto_fragmento, restaurar_fragmento
except ImportError:
    from construir_csv_maestro import RAIZ, PROCESADOS, registro_fuente
    from construir_json_maestro import guardar_json
    from csv_comun import CAMPOS, EscritorParte
    from csv_documentos import exportar_html, exportar_txt, exportar_pdf
    from descargar_fuentes import main as descargar, huella
    from fragmentacion import agrupar, dividir, crear_fragmento, fila_revision, tokenizador
    from json_corpus import serializar_registro, objeto_fragmento, restaurar_fragmento

CONFIG = RAIZ / "data/ampliacion_fuentes.json"
SALIDA = PROCESADOS / "ampliacion_documental.json"


def registrar():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    ruta = RAIZ / "data/fuentes_seleccionadas.json"
    catalogo = json.loads(ruta.read_text(encoding="utf-8"))
    existentes = {f["fuente_id"]: f for f in catalogo}
    for f in config["fuentes"]:
        fid = f["fuente_id"]
        nuevo = {k: v for k, v in f.items() if k != "url"}
        formato = f.get("formato", "HTML")
        nuevo.update(url_origen=f["url"], url_descarga=f["url"], formato=formato, tipo="documental",
                     licencia="Consultar condiciones del editor; conservar autoría y procedencia.",
                     url_licencia=f["url"], cobertura_temporal="Documento histórico; comprobar cada pasaje.",
                     cobertura_geografica="Según el contenido original.",
                     ruta_local=f"data/raw/documentos/ampliacion/{fid}." + formato.lower(),
                     observaciones=f"Ampliación documental, configuración del {config['fecha']}; no sustituye series estadísticas.")
        if fid in existentes:
            if any(existentes[fid][k] != nuevo[k] for k in ("url_descarga", "ruta_local", "formato")):
                raise ValueError(f"El catálogo ya contiene otra definición de {fid}.")
            existentes[fid].update(nuevo)
        else:
            catalogo.append(nuevo)
    guardar_json(ruta, catalogo)
    return config


def preparar():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    catalogo = {f["fuente_id"]: f for f in json.loads((RAIZ / "data/fuentes_seleccionadas.json").read_text(encoding="utf-8"))}
    estados = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    enc = tokenizador()
    fuentes, fallos = [], []
    for seleccion in config["fuentes"]:
        fid = seleccion["fuente_id"]
        f, estado = catalogo[fid], estados.get(fid, {})
        if estado.get("estado") != "descargada":
            fallos.append({"fuente_id": fid, "estado": estado.get("estado", "pendiente")})
            continue
        ruta = RAIZ / f["ruta_local"]
        if huella(ruta) != estado["sha256"]:
            raise ValueError(f"Original alterado: {fid}")
        archivo = io.StringIO(newline="")
        escritor = EscritorParte(archivo, fid)
        if f["formato"] == "TXT":
            exportar_txt(ruta, f, escritor)
        elif f["formato"] == "PDF":
            exportar_pdf(ruta, f, escritor)
        else:
            exportar_html(ruta, f, escritor)
        archivo.seek(0)
        filas = [{**dict.fromkeys(CAMPOS, ""), **r} for r in csv.DictReader(archivo, fieldnames=CAMPOS, delimiter=";")]
        fuente = registro_fuente(f, estado)
        revisiones, fragmentos = [], []
        def revision(fila, motivo):
            revisiones.append(fila_revision(fila, fuente, motivo))
        solo_revision = seleccion.get('solo_transcripciones_revisadas', False)
        if solo_revision:
            try:
                from .transcripciones_revisadas import entradas as revisadas
            except ImportError:
                from transcripciones_revisadas import entradas as revisadas
            admitidas = [e for e in revisadas() if e['referencia']['fuente_id'] == fid]
            if not admitidas:
                raise ValueError(f'No hay transcripciones visuales verificadas para {fid}.')
            for fila in filas:
                revision(fila, 'Extracción automática excluida; solo pasajes de transcripciones_revisadas.json.')
        else:
            for grupo in agrupar([fuente, *filas], {}, revision):
                for a, b, tokens, solapados in dividir(grupo.texto, enc):
                    frag, refs = crear_fragmento(grupo, fuente, a, b, tokens, solapados, enc)
                    fragmentos.append(objeto_fragmento(frag, refs))
        if not fragmentos and not solo_revision:
            raise ValueError(f"No se extrajo contenido documental: {fid}")
        fuentes.append({"contexto": {"fuente_id": fid, "catalogo": f, "adquisicion": estado},
                        "registros": [json.loads(serializar_registro(r)) for r in [fuente, *filas]],
                        "fragmentos_documentales": fragmentos, "revision": revisiones})
    if not fuentes:
        raise ValueError("No hay fuentes nuevas verificadas; no se publica una ampliación vacía.")
    resumen = {"fuentes": len(fuentes), "fragmentos": sum(len(f["fragmentos_documentales"]) for f in fuentes),
               "registros": sum(len(f["registros"]) for f in fuentes),
               "tokens_fragmentos": sum(x["tokens"] for f in fuentes for x in f["fragmentos_documentales"]),
               "por_idioma": dict(Counter(f["contexto"]["catalogo"]["idioma"] for f in fuentes)), "fallos": fallos}
    datos = {"esquema": "economic-rag-ampliacion-documental", "version": "1", "fecha": config["fecha"],
             "base": {"ruta": "corpus_maestro.json", "sha256": json.loads((PROCESADOS / "control_json_maestro.json").read_text(encoding="utf-8"))["sha256_json"]},
             "fuentes": fuentes, "resumen": resumen}
    guardar_json(SALIDA, datos)
    # Lectura independiente: no se admite texto sin correspondencia literal con sus registros.
    list(entradas_ampliacion(SALIDA))
    guardar_json(PROCESADOS / "control_ampliacion_documental.json", {"sha256": huella(SALIDA), "resultado": "correcto", **resumen})
    print(json.dumps(resumen, ensure_ascii=False))
    return datos


def entradas_ampliacion(ruta=SALIDA):
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    if datos.get("esquema") != "economic-rag-ampliacion-documental" or datos.get("version") != "1":
        raise ValueError("Ampliación documental incompatible.")
    for f in datos["fuentes"]:
        registros = {r["registro_id"]: r for r in f["registros"]}
        for objeto in f["fragmentos_documentales"]:
            frag, refs = restaurar_fragmento(objeto)
            if huella_texto(frag["texto"]) != frag["sha256_texto"]:
                raise ValueError("Texto suplementario alterado.")
            fuente = f["contexto"]["catalogo"]
            if frag["fuente_id"] != fuente["fuente_id"] or frag["sha256_origen"] != f["contexto"]["adquisicion"]["sha256"]:
                raise ValueError("Fuente o huella de procedencia incompatible.")
            for p in refs:
                r = registros[p["registro_id"]]
                a,b,c,d = (int(p[k]) for k in ("inicio_fragmento","fin_fragmento","inicio_registro","fin_registro"))
                if not (0 <= a < b <= len(frag["texto"]) and 0 <= c < d <= len(r["texto"])) or frag["texto"][a:b] != r["texto"][c:d]:
                    raise ValueError("Procedencia suplementaria no literal.")
            yield {"tipo": "documental", "titulo": frag["titulo"], "claves": frag["seccion"], "texto": frag["texto"],
                   "referencia": {k: frag[k] for k in ("fragmento_id","fuente_id","titulo","url_origen","fecha_descarga","sha256_origen","ubicacion_inicial","ubicacion_final")}
                   | {"registro_ids": sorted({p["registro_id"] for p in refs}),
                      **{k: frag[k] for k in ("grupo_id", "inicio_grupo", "fin_grupo", "seccion", "idioma")}}}


def huella_texto(texto):
    import hashlib
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--descargar", action="store_true")
    p.add_argument("--max-mib", type=int, default=25)
    args = p.parse_args(argv)
    config = registrar()
    if args.descargar:
        descargar(["--fecha", config["fecha"], "--max-mib", str(args.max_mib), "--ids", *[f["fuente_id"] for f in config["fuentes"]]])
    preparar()


if __name__ == "__main__":
    main()
