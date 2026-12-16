"""Mide cobertura de originales sin generar respuestas ni modificar sus valores."""

import argparse
import csv
import io
import json
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook
from pypdf import PdfReader

try:
    from .descargar_fuentes import huella
except ImportError:
    from descargar_fuentes import huella

RAIZ = Path(__file__).resolve().parents[1]
INDICADORES = {
    "NY.GDP.MKTP.CD", "NY.GDP.MKTP.KD", "NY.GDP.MKTP.KD.ZG", "NY.GDP.PCAP.KD",
    "NY.GDP.PCAP.PP.KD", "FP.CPI.TOTL.ZG", "SL.UEM.TOTL.ZS", "GC.DOD.TOTL.GD.ZS",
    "NE.TRD.GNFS.ZS", "NE.EXP.GNFS.CD", "NE.IMP.GNFS.CD", "SP.POP.TOTL",
}
AMBITOS = {
    "WLD", "ESP", "FRA", "DEU", "ITA", "PRT", "GBR", "USA", "CHN", "JPN", "IND", "BRA",
    "ARG", "MEX", "ZAF", "NGA", "EGY", "AUS", "CAN", "RUS", "EMU", "EUU", "EAS", "SAS", "LCN", "SSF", "MEA", "NAC",
}


class TitulosHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.etiqueta = None
        self.titulo = []
        self.h1 = []

    def handle_starttag(self, tag, attrs):
        if tag in {"title", "h1"}:
            self.etiqueta = tag

    def handle_endtag(self, tag):
        if tag == self.etiqueta:
            self.etiqueta = None

    def handle_data(self, data):
        if self.etiqueta == "title":
            self.titulo.append(data)
        elif self.etiqueta == "h1":
            self.h1.append(data)


def perfil_wdi(ruta):
    cobertura, indicadores, ambitos = [], set(), set()
    filas = valores = 0
    metadatos = []
    with ZipFile(ruta) as paquete:
        miembros = [{"archivo": x.filename, "bytes_descomprimidos": x.file_size} for x in paquete.infolist()]
        with paquete.open("WDISeries.csv") as binario, io.TextIOWrapper(binario, encoding="utf-8-sig", newline="") as texto:
            for fila in csv.DictReader(texto):
                if fila["Series Code"] in INDICADORES:
                    metadatos.append(fila)
        with paquete.open("WDICSV.csv") as binario, io.TextIOWrapper(binario, encoding="utf-8-sig", newline="") as texto:
            lector = csv.reader(texto)
            cabecera = next(lector)
            anios = [int(x) for x in cabecera[4:]]
            for fila in lector:
                if not fila or not any(fila):
                    continue
                filas += 1
                ambitos.add(fila[1])
                indicadores.add(fila[3])
                presentes = [anio for anio, valor in zip(anios, fila[4:]) if valor.strip() not in {"", "..", "NA"}]
                valores += len(presentes)
                if fila[1] in AMBITOS and fila[3] in INDICADORES:
                    cobertura.append({
                        "indicador_codigo": fila[3], "indicador_nombre_original": fila[2],
                        "ambito_codigo": fila[1], "ambito_nombre_original": fila[0],
                        "primer_anio": min(presentes) if presentes else "",
                        "ultimo_anio": max(presentes) if presentes else "",
                        "anios_con_datos": len(presentes),
                        "huecos_entre_extremos": max(presentes) - min(presentes) + 1 - len(presentes) if presentes else "",
                        "anios_disponibles": ";".join(map(str, presentes)),
                    })
    campos = ["indicador_codigo", "indicador_nombre_original", "ambito_codigo", "ambito_nombre_original", "primer_anio", "ultimo_anio", "anios_con_datos", "huecos_entre_extremos", "anios_disponibles"]
    with (RAIZ / "data/cobertura_series_wdi.csv").open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(cobertura)
    with (RAIZ / "data/metadatos_indicadores_wdi.json").open("w", encoding="utf-8") as archivo:
        json.dump(metadatos, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")
    return {"miembros": miembros, "primer_anio_columnas": min(anios), "ultimo_anio_columnas": max(anios), "filas_pais_indicador": filas, "codigos_economias_y_agregados": len(ambitos), "indicadores": len(indicadores), "celdas_no_vacias": valores, "combinaciones_prioritarias_revisadas": len(cobertura)}


def perfil_excel(ruta, fuente_id):
    libro = load_workbook(ruta, read_only=True, data_only=True)
    try:
        resultado = {"hojas": [{"nombre": hoja.title, "filas": hoja.max_row, "columnas": hoja.max_column} for hoja in libro]}
        if fuente_id in {"MPD_2023", "JST_R6"}:
            hoja = libro["Full data"] if fuente_id == "MPD_2023" else libro.worksheets[0]
            lector = hoja.iter_rows(values_only=True)
            cabecera = next(lector)
            anios, paises = set(), set()
            observaciones = Counter()
            filas_con_dato = 0
            for valores in lector:
                fila = dict(zip(cabecera, valores))
                anio = fila.get("year")
                if not isinstance(anio, (int, float)):
                    continue
                if fuente_id == "MPD_2023":
                    if fila.get("gdppc") is None and fila.get("pop") is None:
                        continue
                    for campo in ("gdppc", "pop"):
                        observaciones[campo] += int(fila.get(campo) is not None)
                    pais = fila.get("countrycode")
                else:
                    pais = fila.get("iso")
                    for campo in ("gdp", "rgdpmad", "cpi", "unemp", "debtgdp"):
                        observaciones[campo] += int(fila.get(campo) is not None)
                anios.add(int(anio))
                paises.add(pais)
                filas_con_dato += 1
            resultado.update(primer_anio=min(anios), ultimo_anio=max(anios), paises=len(paises), filas_con_datos=filas_con_dato, campos=list(cabecera), observaciones_por_variable=dict(observaciones))
        if fuente_id == "WB_INFLACION":
            periodos_por_hoja = []
            for hoja in libro:
                if hoja.title in {"Intro", "top"}:
                    continue
                cabecera = next(hoja.iter_rows(min_row=1, max_row=1, values_only=True))
                periodos = [int(x) for x in cabecera if isinstance(x, (int, float)) and 1900 <= x <= 209912]
                if periodos:
                    periodos_por_hoja.append({"hoja": hoja.title, "primer_periodo_cabecera": min(periodos), "ultimo_periodo_cabecera": max(periodos), "columnas_periodo": len(periodos)})
            resultado["periodos_en_cabeceras"] = periodos_por_hoja
            resultado["limite_periodos"] = "Las cabeceras no implican valores disponibles para todos los países. _m: AAAAMM; _q: AAAAT; _a y Aggregate: AAAA."
        return resultado
    finally:
        libro.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fecha", required=True)
    args = parser.parse_args(argv)
    catalogo = json.loads((RAIZ / "data/fuentes_seleccionadas.json").read_text(encoding="utf-8"))
    estados = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    resultado = {"fecha_revision": args.fecha, "fuentes_catalogadas": len(catalogo), "estados": dict(Counter(estados.get(f["fuente_id"], {}).get("estado", "candidata") for f in catalogo)), "archivos": {}}
    total_bytes = total_paginas = 0
    formatos = Counter()
    errores = []
    for fuente in catalogo:
        fid = fuente["fuente_id"]
        registro = estados.get(fid, {})
        if registro.get("estado") != "descargada":
            continue
        ruta = RAIZ / registro["ruta_local"]
        try:
            if huella(ruta) != registro["sha256"]:
                raise ValueError("La huella del archivo no coincide con la registrada.")
            dato = {"formato": fuente["formato"], "bytes": ruta.stat().st_size, "sha256_verificada": True}
            if fuente["formato"] == "PDF":
                lector = PdfReader(ruta)
                paginas = len(lector.pages)
                muestra = sorted({0, paginas // 2, paginas - 1})
                caracteres = {str(i + 1): len((lector.pages[i].extract_text() or "").strip()) for i in muestra}
                dato.update(paginas=paginas, caracteres_texto_por_pagina_muestreada=caracteres, advertencia="Muestreo estructural, no validación completa de extracción ni de tablas.")
                if any(n < 100 for n in caracteres.values()):
                    dato["requiere_revision"] = "Alguna página de la muestra tiene poco texto extraíble; revisar si es portada, página vacía o escaneo."
                total_paginas += paginas
            elif fuente["formato"] == "XLSX":
                dato.update(perfil_excel(ruta, fid))
            elif fuente["formato"] == "HTML":
                parser_html = TitulosHTML()
                parser_html.feed(ruta.read_text(encoding=fuente.get("codificacion_html", "utf-8"), errors="strict"))
                dato.update(titulo_html=" ".join(parser_html.titulo).strip(), encabezado_h1=" ".join(parser_html.h1).strip())
                if not dato["encabezado_h1"]:
                    dato["requiere_revision"] = "No se ha localizado H1; comprobar el contenido principal antes de extraerlo."
            elif fid == "WB_WDI":
                dato.update(perfil_wdi(ruta))
            resultado["archivos"][fid] = dato
            formatos[fuente["formato"]] += 1
            total_bytes += dato["bytes"]
            print(f"{fid}: integridad y estructura revisadas.", flush=True)
        except Exception as error:
            errores.append({"fuente_id": fid, "error": str(error)[:240]})
    resultado.update(bytes_revisados=total_bytes, paginas_pdf=total_paginas, formatos=dict(formatos), errores_revision=errores)
    (RAIZ / "data/perfil_corpus.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({clave: valor for clave, valor in resultado.items() if clave != "archivos"}, ensure_ascii=False, indent=2))
    return int(bool(errores))


if __name__ == "__main__":
    raise SystemExit(main())
