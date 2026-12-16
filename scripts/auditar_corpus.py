"""Audita integridad, estructura y extracción de todos los archivos adquiridos."""

import argparse
import csv
import gzip
import io
import json
import math
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook
import pdfplumber
from pypdf import PdfReader

try:
    from .descargar_fuentes import destino_seguro, huella, validar_catalogo, validar_formato
    from .perfilar_fuentes import TitulosHTML
except ImportError:
    from descargar_fuentes import destino_seguro, huella, validar_catalogo, validar_formato
    from perfilar_fuentes import TitulosHTML

RAIZ = Path(__file__).resolve().parents[1]
VERSION = 1
VACIOS = {"", "..", "NA", "N/A", ":", "."}


def numero_finito(valor, decimal_coma=False):
    texto = str(valor).strip()
    if texto in VACIOS:
        return None
    if decimal_coma:
        texto = texto.replace(",", ".")
    numero = float(texto)
    if not math.isfinite(numero):
        raise ValueError("Valor numérico no finito.")
    return numero


def extraer_texto_pagina(pagina, ruta, numero):
    try:
        return pagina.extract_text() or "", "pypdf", None
    except Exception as error:
        with pdfplumber.open(ruta, pages=[numero]) as lector:
            texto = lector.pages[0].extract_text() or ""
        return texto, "pdfplumber", str(error)[:200]


def auditar_pdf(ruta, fuente_id):
    lector = PdfReader(ruta)
    paginas, problemas, problemas_imagenes = [], [], []
    for i, pagina in enumerate(lector.pages, 1):
        try:
            texto, motor, motivo = extraer_texto_pagina(pagina, ruta, i)
            try:
                # Solo hace falta inspeccionar imágenes cuando escasea el texto.
                # Algunas páginas usan miles de imágenes pequeñas para gráficos.
                imagenes = len(pagina.images) if len(texto.strip()) < 100 else None
            except Exception as error:
                imagenes = None
                problemas_imagenes.append({"pagina": i, "error": str(error)[:200]})
            registro = {"pagina": i, "caracteres": len(texto.strip()), "marcadores_reemplazo": texto.count("\ufffd"), "imagenes": imagenes, "motor_texto": motor}
            if motivo:
                registro["motivo_motor_alternativo"] = motivo
            paginas.append(registro)
        except Exception as error:
            problemas.append({"pagina": i, "error": str(error)[:200]})
        if i % 50 == 0:
            print(f"{fuente_id}: {i} páginas examinadas.", flush=True)
    carpeta = RAIZ / "data/processed/auditoria_pdf"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / f"{fuente_id}.json").write_text(json.dumps({"paginas": paginas, "errores": problemas, "errores_imagenes": problemas_imagenes}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "paginas_totales": len(lector.pages), "paginas_examinadas": len(paginas),
        "paginas_menos_de_100_caracteres": [p["pagina"] for p in paginas if p["caracteres"] < 100],
        "paginas_con_reemplazo_unicode": [p["pagina"] for p in paginas if p["marcadores_reemplazo"]],
        "paginas_con_imagenes_y_poco_texto": [p["pagina"] for p in paginas if p["imagenes"] and p["caracteres"] < 100],
        "errores_paginas": problemas,
        "errores_imagenes": problemas_imagenes,
        "paginas_motor_alternativo": [{"pagina": p["pagina"], "motor": p["motor_texto"], "motivo": p["motivo_motor_alternativo"]} for p in paginas if p.get("motivo_motor_alternativo")],
        "limite": "Texto extraíble no garantiza orden de lectura, OCR correcto ni extracción fiel de tablas y gráficos.",
    }


def auditar_excel(ruta):
    libro = load_workbook(ruta, read_only=True, data_only=False)
    hojas = []
    try:
        for hoja in libro:
            tipos = Counter()
            errores = []
            for fila in hoja.iter_rows():
                for celda in fila:
                    if celda.value is None:
                        continue
                    tipos[celda.data_type] += 1
                    if celda.data_type == "e":
                        errores.append({"celda": celda.coordinate, "error": celda.value})
                    if isinstance(celda.value, (int, float)) and not math.isfinite(celda.value):
                        errores.append({"celda": celda.coordinate, "error": "Número no finito"})
            hojas.append({"hoja": hoja.title, "filas": hoja.max_row, "columnas": hoja.max_column, "tipos_celdas_no_vacias": dict(tipos), "errores_celda": errores})
    finally:
        libro.close()
    return {"hojas_examinadas": hojas, "nota": "Lectura de todas las celdas, sin recalcular fórmulas ni modificar el libro original."}


def auditar_wdi(ruta):
    filas = valores = ausentes = duplicados = 0
    claves, ambitos, indicadores = set(), set(), set()
    with ZipFile(ruta) as paquete:
        corrupto = paquete.testzip()
        if corrupto:
            raise ValueError(f"CRC incorrecto en miembro {corrupto}.")
        with paquete.open("WDICSV.csv") as binario, io.TextIOWrapper(binario, encoding="utf-8-sig", newline="") as texto:
            lector = csv.reader(texto)
            cabecera = next(lector)
            for fila in lector:
                if not fila or not any(fila):
                    continue
                if len(fila) != len(cabecera):
                    raise ValueError("WDI contiene una fila con columnas incoherentes.")
                clave = (fila[1], fila[3])
                duplicados += int(clave in claves)
                claves.add(clave)
                ambitos.add(fila[1])
                indicadores.add(fila[3])
                filas += 1
                for valor in fila[4:]:
                    if numero_finito(valor) is None:
                        ausentes += 1
                    else:
                        valores += 1
    return {"crc_archivo_completo": "correcto", "filas": filas, "valores_numericos_finitos": valores, "valores_ausentes": ausentes, "claves_duplicadas": duplicados, "indicadores": len(indicadores), "economias_y_agregados": len(ambitos)}


def auditar_tsv_gz(ruta):
    filas = valores = ausentes = 0
    banderas, unidades, territorios = Counter(), set(), set()
    with gzip.open(ruta, "rt", encoding="utf-8-sig", newline="") as archivo:
        lector = csv.reader(archivo, delimiter="\t")
        cabecera = next(lector)
        dimensiones = cabecera[0].split("\\")[0].split(",")
        periodos = [valor.strip() for valor in cabecera[1:]]
        for fila in lector:
            if not fila:
                continue
            if len(fila) != len(cabecera):
                raise ValueError("TSV con número de columnas incoherente.")
            clave = fila[0].split(",")
            if len(clave) != len(dimensiones):
                raise ValueError("Clave SDMX con dimensiones incoherentes.")
            atributos = dict(zip(dimensiones, clave))
            if "unit" in atributos:
                unidades.add(atributos["unit"])
            if "geo" in atributos:
                territorios.add(atributos["geo"])
            filas += 1
            for celda in fila[1:]:
                partes = celda.strip().split(maxsplit=1)
                if not partes:
                    ausentes += 1
                    continue
                if len(partes) > 1:
                    banderas[partes[1]] += 1
                if numero_finito(partes[0]) is None:
                    ausentes += 1
                else:
                    valores += 1
    return {"gzip_leido_hasta_fin_crc_correcto": True, "dimensiones": dimensiones, "periodos": periodos, "filas_series": filas, "valores_numericos_finitos": valores, "valores_ausentes": ausentes, "banderas": dict(banderas), "unidades": sorted(unidades), "territorios": sorted(territorios)}


def auditar_csv(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        muestra = archivo.read(8192)
        archivo.seek(0)
        dialecto = csv.Sniffer().sniff(muestra, delimiters=",;\t")
        lector = csv.DictReader(archivo, dialect=dialecto)
        campo_valor = "obs_value" if "obs_value" in lector.fieldnames else "Total" if "Total" in lector.fieldnames else None
        filas = numeros = ausentes = 0
        periodos, ambitos = set(), set()
        for fila in lector:
            if None in fila or any(valor is None for valor in fila.values()):
                raise ValueError("CSV con columnas incoherentes.")
            filas += 1
            for campo in ("time", "Periodo"):
                if campo in fila:
                    periodos.add(fila[campo])
            if "ref_area" in fila:
                ambitos.add(fila["ref_area"])
            if campo_valor:
                valor = numero_finito(fila[campo_valor], decimal_coma=dialecto.delimiter == ";")
                if valor is None:
                    ausentes += 1
                else:
                    numeros += 1
    return {"filas": filas, "campos": lector.fieldnames, "delimitador": dialecto.delimiter, "campo_valor": campo_valor, "valores_numericos_finitos": numeros, "valores_ausentes": ausentes, "periodos": sorted(periodos), "territorios": sorted(ambitos)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fecha", required=True, type=date.fromisoformat)
    parser.add_argument("--sin-cache", action="store_true", help="Repite también los análisis completos de los archivos sin cambios.")
    args = parser.parse_args(argv)
    catalogo = json.loads((RAIZ / "data/fuentes_seleccionadas.json").read_text(encoding="utf-8"))
    estados = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    validar_catalogo(catalogo)
    cache_dir = RAIZ / "data/processed/auditoria_archivos"
    cache_dir.mkdir(parents=True, exist_ok=True)
    resultados, errores = {}, []
    por_huella = defaultdict(list)
    for fuente in catalogo:
        fid = fuente["fuente_id"]
        estado = estados.get(fid, {})
        if estado.get("estado") != "descargada":
            continue
        try:
            ruta = destino_seguro(estado["ruta_local"])
            digest = huella(ruta)
            if digest != estado["sha256"] or ruta.stat().st_size != estado["bytes"]:
                raise ValueError("La huella o el tamaño no coincide con el registro.")
            if estado["ruta_local"] != fuente["ruta_local"] or estado["url_descarga"] != fuente["url_descarga"]:
                raise ValueError("La procedencia registrada no coincide con el catálogo.")
            por_huella[digest].append(fid)
            cache_path = cache_dir / f"{fid}.json"
            cached = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
            if not args.sin_cache and cached.get("sha256") == digest and cached.get("version") == VERSION and not cached.get("detalle", {}).get("errores_paginas"):
                resultados[fid] = cached
                print(f"{fid}: huella y tamaño verificados; análisis completo previo reutilizado.", flush=True)
                continue
            validar_formato(ruta, fuente["formato"])
            detalle = {}
            if fuente["formato"] == "PDF":
                detalle = auditar_pdf(ruta, fid)
            elif fuente["formato"] == "XLSX":
                with ZipFile(ruta) as archivo:
                    if archivo.testzip():
                        raise ValueError("CRC de Excel incorrecto.")
                detalle = auditar_excel(ruta)
            elif fid == "WB_WDI":
                detalle = auditar_wdi(ruta)
            elif fuente["formato"] == "TSV.GZ":
                detalle = auditar_tsv_gz(ruta)
            elif fuente["formato"] == "CSV":
                detalle = auditar_csv(ruta)
            elif fuente["formato"] == "HTML":
                html = TitulosHTML()
                html.feed(ruta.read_text(encoding=fuente.get("codificacion_html", "utf-8"), errors="strict"))
                detalle = {"titulo": " ".join(html.titulo).strip(), "h1": " ".join(html.h1).strip()}
                if not detalle["titulo"] or any(m in detalle["titulo"].lower() for m in ("access denied", "not found", "just a moment")):
                    raise ValueError("HTML sin título reconocible o con una página de error.")
            elif fuente["formato"] == "TXT":
                texto = ruta.read_text(encoding="utf-8-sig")
                detalle = {"codificacion":"utf-8", "caracteres":len(texto), "lineas":len(texto.splitlines()),
                           "limite":"Integridad del original; delimitadores y procedencia se validan en la extracción documental."}
            resultado = {"version": VERSION, "fecha_revision": args.fecha.isoformat(), "sha256": digest, "formato": fuente["formato"], "bytes": ruta.stat().st_size, "detalle": detalle}
            resultados[fid] = resultado
            cache_path.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"{fid}: auditoría completada.", flush=True)
        except Exception as error:
            errores.append({"fuente_id": fid, "error": str(error)[:400]})
            print(f"{fid}: revisión fallida ({type(error).__name__}).", flush=True)
    advertencias = []
    for fid, resultado in resultados.items():
        detalle = resultado["detalle"]
        for campo in ("errores_paginas", "errores_imagenes"):
            if detalle.get(campo):
                advertencias.append({"fuente_id": fid, "tipo": campo, "cantidad": len(detalle[campo])})
        for hoja in detalle.get("hojas_examinadas", []):
            if hoja["errores_celda"]:
                advertencias.append({"fuente_id": fid, "hoja": hoja["hoja"], "tipo": "errores_celda", "cantidad": len(hoja["errores_celda"])})
    informe = {
        "fecha_revision": args.fecha.isoformat(), "version": VERSION,
        "fuentes_catalogadas": len(catalogo),
        "estados_adquisicion": dict(Counter(estados.get(f["fuente_id"], {}).get("estado", "candidata") for f in catalogo)),
        "archivos_auditados": len(resultados), "bytes_auditados": sum(x["bytes"] for x in resultados.values()),
        "paginas_pdf_totales": sum(x["detalle"].get("paginas_totales", 0) for x in resultados.values()),
        "paginas_pdf_examinadas": sum(x["detalle"].get("paginas_examinadas", 0) for x in resultados.values()),
        "errores": errores, "duplicados_por_contenido": [ids for ids in por_huella.values() if len(ids) > 1],
        "advertencias": advertencias,
        "senales_revision_manual": {
            "paginas_poco_texto": sum(len(x["detalle"].get("paginas_menos_de_100_caracteres", [])) for x in resultados.values()),
            "paginas_imagenes_y_poco_texto": sum(len(x["detalle"].get("paginas_con_imagenes_y_poco_texto", [])) for x in resultados.values()),
            "paginas_reemplazos_unicode": sum(len(x["detalle"].get("paginas_con_reemplazo_unicode", [])) for x in resultados.values()),
        },
        "limite": "Auditoría de integridad, estructura y extracción. No verifica todas las afirmaciones, el OCR ni la comparabilidad o exactitud económica de las cifras.",
        "archivos": resultados,
    }
    (RAIZ / "data/auditoria_corpus.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in informe.items() if k != "archivos"}, ensure_ascii=False, indent=2))
    return int(bool(errores))


if __name__ == "__main__":
    raise SystemExit(main())
