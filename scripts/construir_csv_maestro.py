"""Genera un CSV maestro trazable del corpus descargado, sin llamadas a LLM."""

import argparse
import csv
import hashlib
import inspect
import json
import shutil
import sys
from collections import Counter
from datetime import date
from importlib.metadata import version
from pathlib import Path

try:
    from .csv_comun import CAMPOS, VERSION, EscritorParte
    from .csv_documentos import exportar_html, exportar_pdf, exportar_txt
    from .csv_series import exportar_csv_simple, exportar_eurostat, exportar_excel, exportar_wdi
    from .descargar_fuentes import destino_seguro, huella, validar_catalogo
except ImportError:
    from csv_comun import CAMPOS, VERSION, EscritorParte
    from csv_documentos import exportar_html, exportar_pdf, exportar_txt
    from csv_series import exportar_csv_simple, exportar_eurostat, exportar_excel, exportar_wdi
    from descargar_fuentes import destino_seguro, huella, validar_catalogo

RAIZ = Path(__file__).resolve().parents[1]
PROCESADOS = RAIZ / "data/processed"
CONVERSORES = {"PDF": exportar_pdf, "HTML": exportar_html, "TXT": exportar_txt, "CSV": exportar_csv_simple, "XLSX": exportar_excel,
               "TSV.GZ": exportar_eurostat, "ZIP": exportar_wdi}


def firma_codigo(formato=None):
    digest = hashlib.sha256(VERSION.encode())
    if formato is not None:
        # Los cambios de un lector no invalidan las partes de formatos independientes.
        digest.update(formato.encode())
        digest.update(sys.version.split()[0].encode())
        digest.update((RAIZ / "scripts/csv_comun.py").read_bytes())
        if formato in {"PDF", "HTML", "TXT"}:
            digest.update((RAIZ / "scripts/csv_documentos.py").read_bytes())
        else:
            modulo = inspect.getmodule(CONVERSORES[formato])
            nombres = {"ZIP": ["exportar_wdi", "lector_csv"], "TSV.GZ": ["exportar_eurostat", "lector_csv"],
                       "CSV": ["exportar_csv_simple"], "XLSX": ["exportar_excel", "celda_excel"]}[formato]
            for nombre in nombres:
                digest.update(inspect.getsource(getattr(modulo, nombre)).encode("utf-8"))
        if formato in {"PDF", "XLSX"}:
            digest.update(version("pypdfium2" if formato == "PDF" else "openpyxl").encode())
        return digest.hexdigest()
    for nombre in ("csv_comun.py", "csv_documentos.py", "csv_series.py", "construir_csv_maestro.py"):
        digest.update((RAIZ / "scripts" / nombre).read_bytes())
    return digest.hexdigest()


def leer_control(ruta):
    if not ruta.exists():
        return {}
    with ruta.open(encoding="utf-8", newline="") as archivo:
        return {r["campo"]: r["valor"] for r in csv.DictReader(archivo, delimiter=";")}


def guardar_control(ruta, datos):
    temporal = ruta.with_suffix(".tmp")
    with temporal.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=";", lineterminator="\n")
        escritor.writerow(["campo", "valor"])
        escritor.writerows(datos.items())
    temporal.replace(ruta)


def reconciliar(fuente, estado, contadores, auditoria):
    anterior = auditoria.get("archivos", {}).get(fuente["fuente_id"], {})
    if anterior.get("sha256") != estado["sha256"]:
        raise ValueError(f"{fuente['fuente_id']}: falta una auditoría del mismo original; ejecutar auditar_corpus.py.")
    detalle = anterior["detalle"]
    fid = fuente["fuente_id"]
    if fid == "ILO_PARO_ES":
        if contadores["vista_auxiliar"] != detalle["filas"] or contadores["valores_auxiliares"] != detalle["valores_numericos_finitos"]:
            raise ValueError("La vista en español no coincide con los registros auditados.")
    elif "valores_numericos_finitos" in detalle:
        if contadores["observacion"] != detalle["valores_numericos_finitos"]:
            raise ValueError(f"{fid}: el número de valores no coincide con la auditoría ({contadores['observacion']} frente a {detalle['valores_numericos_finitos']}).")
        if contadores["valores_ausentes"] != detalle["valores_ausentes"]:
            raise ValueError(f"{fid}: las ausencias no coinciden con la auditoría.")
    if fuente["formato"] == "PDF" and contadores["texto"] + contadores["incidencia"] != detalle["paginas_totales"]:
        raise ValueError(f"{fid}: faltan páginas en la conversión.")
    if fuente["formato"] == "XLSX":
        esperado = sum(sum(h["tipos_celdas_no_vacias"].values()) for h in detalle["hojas_examinadas"])
        if esperado != contadores["celdas_excel_originales"]:
            raise ValueError(f"{fid}: no se han leído todas las celdas no nulas ({contadores['celdas_excel_originales']} frente a {esperado}).")


def convertir(fuente, estado, firma, carpeta, auditoria):
    fid = fuente["fuente_id"]
    firma = hashlib.sha256((firma + (fuente["url_origen"] if fuente["formato"] == "HTML" else "")).encode()).hexdigest()
    ruta = destino_seguro(estado["ruta_local"])
    if estado["ruta_local"] != fuente["ruta_local"] or estado["url_descarga"] != fuente["url_descarga"]:
        raise ValueError(f"{fid}: procedencia inconsistente.")
    if ruta.stat().st_size != estado["bytes"] or huella(ruta) != estado["sha256"]:
        raise ValueError(f"{fid}: no coincide con la huella o tamaño originales.")
    parte, control, muestra = (carpeta / (fid + sufijo) for sufijo in (".csv", ".control.csv", ".muestra.csv"))
    previo = leer_control(control)
    if previo.get("codigo") == firma and previo.get("original") == estado["sha256"] and parte.exists() and muestra.exists():
        if huella(parte) == previo.get("sha256_parte"):
            contadores = Counter({k.removeprefix("contador:"): int(v) for k, v in previo.items() if k.startswith("contador:")})
            reconciliar(fuente, estado, contadores, auditoria)
            print(f"{fid}: parte ya convertida y verificada.", flush=True)
            return parte, muestra, contadores
    temporal = parte.with_suffix(".csv.part")
    try:
        with temporal.open("w", encoding="utf-8", newline="", buffering=1024 * 1024) as archivo:
            salida = EscritorParte(archivo, fid)
            CONVERSORES[fuente["formato"]](ruta, fuente, salida)
        reconciliar(fuente, estado, salida.contadores, auditoria)
        temporal.replace(parte)
        with muestra.open("w", encoding="utf-8", newline="") as archivo:
            csv.writer(archivo, delimiter=";", lineterminator="\n").writerows(salida.muestra)
        datos = {"codigo": firma, "original": estado["sha256"], "sha256_parte": huella(parte)}
        datos.update({f"contador:{k}": v for k, v in salida.contadores.items()})
        guardar_control(control, datos)
        print(f"{fid}: {salida.contadores['filas']:,} filas; {salida.contadores['observacion']:,} valores.", flush=True)
        return parte, muestra, salida.contadores
    finally:
        temporal.unlink(missing_ok=True)


def registro_fuente(fuente, estado):
    fila = {k: "" for k in CAMPOS}
    fila.update(registro_id=f"fuente:{fuente['fuente_id']}", tipo_registro="fuente", fuente_id=fuente["fuente_id"],
                ubicacion=estado.get("ruta_local", ""), titulo=fuente["titulo"], institucion=fuente["institucion"],
                url_origen=fuente["url_origen"], fecha_descarga=estado.get("fecha_descarga", ""),
                sha256_origen=estado.get("sha256", ""), idioma=fuente["idioma"],
                estado_calidad=estado.get("estado", "candidata"), atributo=fuente["formato"],
                texto="\n".join(f"{clave}: {valor}" for clave, valor in fuente.items()),
                referencia=fuente.get("url_descarga", ""), notas=fuente.get("observaciones", "") + (" | " + estado["error"] if estado.get("error") else ""))
    return fila


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fecha", required=True, type=date.fromisoformat)
    args = parser.parse_args(argv)
    csv.field_size_limit(2 ** 31 - 1)
    catalogo = json.loads((RAIZ / "data/fuentes_seleccionadas.json").read_text(encoding="utf-8"))
    estados = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    auditoria = json.loads((RAIZ / "data/auditoria_corpus.json").read_text(encoding="utf-8"))
    validar_catalogo(catalogo)
    carpeta = PROCESADOS / "csv_partes"
    carpeta.mkdir(parents=True, exist_ok=True)
    firma = firma_codigo()
    partes, resumen, total = [], [], Counter()
    for fuente in catalogo:
        estado = estados.get(fuente["fuente_id"], {})
        if estado.get("estado") != "descargada":
            continue
        parte, muestra, contadores = convertir(fuente, estado, firma_codigo(fuente["formato"]), carpeta, auditoria)
        partes.append((parte, muestra))
        resumen.append({"fuente_id": fuente["fuente_id"], "formato": fuente["formato"], "filas": contadores["filas"],
                        "observaciones": contadores["observacion"], "ausencias_representadas": contadores["valores_ausentes"],
                        "paginas_pdf": contadores["texto"] + contadores["incidencia"] if fuente["formato"] == "PDF" else "",
                        "requiere_revision": contadores["requiere_revision"], "bytes_csv": parte.stat().st_size})
        total.update(contadores)
    destino = PROCESADOS / "corpus_maestro.csv"
    temporal = destino.with_suffix(".csv.part")
    prefijo = PROCESADOS / "csv_partes/cabecera.csv"
    with prefijo.open("w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=CAMPOS, delimiter=";", lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(registro_fuente(f, estados.get(f["fuente_id"], {})) for f in catalogo)
    with temporal.open("wb", buffering=1024 * 1024) as archivo:
        for parte in [prefijo] + [p for p, _ in partes]:
            with parte.open("rb") as entrada:
                shutil.copyfileobj(entrada, archivo, 4 * 1024 * 1024)
    temporal.replace(destino)
    muestra_destino = PROCESADOS / "muestra_corpus_maestro.csv"
    with muestra_destino.open("wb") as archivo:
        for parte in [prefijo] + [m for _, m in partes]:
            with parte.open("rb") as entrada:
                shutil.copyfileobj(entrada, archivo)
    with (PROCESADOS / "resumen_csv_maestro.csv").open("w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(resumen[0]), delimiter=";", lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(resumen)
    datos = {"fecha_conversion": args.fecha.isoformat(), "codigo": firma, "sha256_csv": huella(destino),
             "bytes": destino.stat().st_size, "fuentes_catalogadas": len(catalogo), "archivos_convertidos": len(partes),
             "filas_incluyendo_fuentes": total["filas"] + len(catalogo)}
    datos.update({f"contador:{k}": v for k, v in total.items()})
    guardar_control(PROCESADOS / "control_csv_maestro.csv", datos)
    print(f"CSV maestro terminado: {total['filas'] + len(catalogo):,} filas; {destino.stat().st_size:,} bytes.", flush=True)
    print(f"Observaciones: {total['observacion']:,}; ausencias representadas: {total['valores_ausentes']:,}; registros por revisar: {total['requiere_revision']:,}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
