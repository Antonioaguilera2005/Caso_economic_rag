"""Descarga originales públicos del catálogo y conserva procedencia y huellas."""

import argparse
import codecs
import csv
import gzip
import hashlib
import json
import ssl
import sys
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit, urlunsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from zipfile import ZipFile, is_zipfile

import truststore

RAIZ = Path(__file__).resolve().parents[1]
CATALOGO = RAIZ / "data/fuentes_seleccionadas.json"
ESTADO = RAIZ / "data/estado_descargas.json"
INVENTARIO = RAIZ / "data/inventario_fuentes.csv"
CAMPOS = (
    "fuente_id,titulo,institucion,url_origen,fecha_descarga,licencia,formato,idioma,"
    "cobertura_temporal,cobertura_geografica,ruta_local,sha256,estado,observaciones"
).split(",")


def huella(ruta):
    with ruta.open("rb") as archivo:
        return hashlib.file_digest(archivo, "sha256").hexdigest()


def destino_seguro(ruta_relativa):
    ruta = (RAIZ / ruta_relativa).resolve()
    if not ruta.is_relative_to((RAIZ / "data/raw").resolve()):
        raise ValueError("El destino debe estar dentro de data/raw.")
    return ruta


def url_estable(url):
    partes = urlsplit(url)
    claves = [clave.lower() for clave, _ in parse_qsl(partes.query)]
    if any(clave.startswith(("x-amz-", "x-goog-")) or clave in {"token", "access_token", "api_key", "signature"} for clave in claves):
        return urlunsplit(partes._replace(query="", fragment=""))
    return url


def validar_catalogo(catalogo):
    ids, rutas = set(), set()
    for fuente in catalogo:
        if fuente["fuente_id"] in ids:
            raise ValueError("El catálogo contiene identificadores duplicados.")
        ids.add(fuente["fuente_id"])
        ruta = destino_seguro(fuente["ruta_local"])
        if ruta in rutas:
            raise ValueError("El catálogo contiene destinos duplicados.")
        rutas.add(ruta)
        if fuente.get("descargar", True) and urlsplit(fuente["url_descarga"]).scheme != "https":
            raise ValueError("Las descargas deben utilizar enlaces HTTPS.")


def validar_formato(ruta, formato):
    with ruta.open("rb") as archivo:
        inicio = archivo.read(8192)
    if not inicio:
        raise ValueError("El archivo está vacío.")
    if formato == "PDF" and not inicio.startswith(b"%PDF-"):
        raise ValueError("La respuesta no contiene un PDF.")
    if formato in {"ZIP", "XLSX"}:
        if not is_zipfile(ruta):
            raise ValueError("La respuesta no es un archivo ZIP/XLSX válido.")
        if formato == "XLSX":
            with ZipFile(ruta) as archivo:
                if "xl/workbook.xml" not in archivo.namelist():
                    raise ValueError("La respuesta ZIP no contiene un libro Excel.")
    if formato in {"CSV.GZ", "TSV.GZ"}:
        if not inicio.startswith(b"\x1f\x8b"):
            raise ValueError("La respuesta no contiene el GZIP solicitado.")
        with gzip.open(ruta, "rb") as archivo:
            inicio = archivo.read(8192)
    if formato in {"CSV", "TSV", "CSV.GZ", "TSV.GZ"}:
        # La muestra puede terminar en mitad de un carácter UTF-8 válido.
        texto = codecs.getincrementaldecoder("utf-8-sig")().decode(inicio, final=False).lstrip()
        separadores = ("\t",) if formato.startswith("TSV") else (",", ";", "\t")
        if texto.startswith(("<", "{")) or not any(separador in texto.splitlines()[0] for separador in separadores):
            raise ValueError("La respuesta no contiene la tabla de texto solicitada.")
    if formato == "XML":
        ElementTree.parse(ruta)
    if formato == "TXT":
        texto = codecs.getincrementaldecoder("utf-8-sig")().decode(inicio, final=False).lstrip()
        if texto.startswith(("<", "{")) or "\x00" in texto:
            raise ValueError("La respuesta no contiene el texto UTF-8 solicitado.")
    if formato == "HTML":
        texto = inicio.decode("utf-8", errors="replace").lower()
        if "<html" not in texto and "<!doctype html" not in texto:
            raise ValueError("La respuesta no contiene HTML reconocible.")
        if any(marca in texto for marca in ("<title>access denied", "<title>just a moment")):
            raise ValueError("El servidor ha devuelto una página de bloqueo.")


def guardar_registro(catalogo, resultados):
    temporal_estado = ESTADO.with_suffix(".json.tmp")
    temporal_estado.write_text(json.dumps(resultados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporal_estado.replace(ESTADO)
    temporal_inventario = INVENTARIO.with_suffix(".csv.tmp")
    with temporal_inventario.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=CAMPOS)
        escritor.writeheader()
        for fuente in catalogo:
            registro = resultados.get(fuente["fuente_id"], {})
            descargada = registro.get("estado") == "descargada"
            fila = {campo: fuente.get(campo, "") for campo in CAMPOS}
            fila.update(
                fecha_descarga=registro.get("fecha_descarga", "") if descargada else "",
                sha256=registro.get("sha256", "") if descargada else "",
                estado=registro.get("estado", "candidata"),
            )
            if not descargada:
                fila["ruta_local"] = ""
            fila["observaciones"] = " | ".join(filter(None, [fuente.get("observaciones", ""), registro.get("error", "")]))
            escritor.writerow(fila)
    temporal_inventario.replace(INVENTARIO)


def descargar(fuente, anterior, fecha, contexto, limite):
    ruta = destino_seguro(fuente["ruta_local"])
    if ruta.is_file():
        if anterior.get("sha256") == huella(ruta) and anterior.get("url_descarga") == fuente["url_descarga"]:
            print(f"{fuente['fuente_id']}: original ya disponible; huella verificada.", flush=True)
            return anterior
        raise ValueError("Ya existe un archivo sin procedencia coincidente; no se sobrescribe.")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(ruta.name + ".part")
    solicitud = Request(fuente["url_descarga"], headers={"User-Agent": "EconomicRAG-academic-corpus/0.1"})
    try:
        with urlopen(solicitud, context=contexto, timeout=45) as respuesta:
            if respuesta.status != 200:
                raise ValueError(f"La respuesta HTTP {respuesta.status} no es una descarga terminada.")
            declarado = int(respuesta.headers.get("Content-Length", 0))
            if declarado > limite:
                raise ValueError("La descarga supera el límite de tamaño configurado.")
            recibidos = 0
            with temporal.open("wb") as archivo:
                while bloque := respuesta.read(1024 * 1024):
                    recibidos += len(bloque)
                    if recibidos > limite:
                        raise ValueError("La descarga supera el límite de tamaño configurado.")
                    archivo.write(bloque)
                    if recibidos % (64 * 1024 * 1024) == 0:
                        print(f"{fuente['fuente_id']}: {recibidos // (1024 * 1024)} MiB recibidos.", flush=True)
            if declarado and recibidos != declarado:
                raise ValueError("La descarga está incompleta según Content-Length.")
            metadatos = {
                "url_resuelta": url_estable(respuesta.geturl()),
                "url_temporal_omitida": url_estable(respuesta.geturl()) != respuesta.geturl(),
                "content_type": respuesta.headers.get("Content-Type", ""),
                "last_modified": respuesta.headers.get("Last-Modified", ""),
                "etag": respuesta.headers.get("ETag", ""),
            }
        validar_formato(temporal, fuente["formato"])
        temporal.replace(ruta)
        registro = {
            "estado": "descargada",
            "fecha_descarga": fecha,
            "url_descarga": fuente["url_descarga"],
            "ruta_local": fuente["ruta_local"],
            "bytes": recibidos,
            "sha256": huella(ruta),
            **metadatos,
        }
        print(f"{fuente['fuente_id']}: descargada ({recibidos:,} bytes).", flush=True)
        return registro
    finally:
        temporal.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fecha", required=True, help="Fecha de adquisición en formato AAAA-MM-DD.")
    parser.add_argument("--ids", nargs="+", help="Identificadores del catálogo; sin esta opción descarga todas las fuentes habilitadas.")
    parser.add_argument("--max-mib", type=int, default=512, help="Límite por archivo, en MiB.")
    args = parser.parse_args(argv)
    try:
        date.fromisoformat(args.fecha)
    except ValueError:
        parser.error("La fecha debe tener formato AAAA-MM-DD.")
    catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))
    try:
        validar_catalogo(catalogo)
    except ValueError as error:
        parser.error(str(error))
    ids = [fuente["fuente_id"] for fuente in catalogo]
    if args.ids and set(args.ids) - set(ids):
        parser.error("Algún identificador solicitado no existe en el catálogo.")
    if args.max_mib <= 0:
        parser.error("El límite de tamaño debe ser positivo.")
    resultados = json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {}
    contexto = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    fallos = 0
    guardar_registro(catalogo, resultados)
    for fuente in catalogo:
        if (args.ids and fuente["fuente_id"] not in args.ids) or not fuente.get("descargar", True):
            continue
        try:
            resultados[fuente["fuente_id"]] = descargar(
                fuente, resultados.get(fuente["fuente_id"], {}), args.fecha, contexto, args.max_mib * 1024 * 1024
            )
        except Exception as error:
            fallos += 1
            anterior = resultados.get(fuente["fuente_id"], {})
            registro_error = {"estado": "error_descarga", "fecha_intento": args.fecha, "error": str(error)[:240]}
            if anterior.get("estado") == "descargada":
                registro_error["descarga_anterior"] = anterior
            resultados[fuente["fuente_id"]] = registro_error
            print(f"{fuente['fuente_id']}: no descargada ({type(error).__name__}).", file=sys.stderr, flush=True)
        guardar_registro(catalogo, resultados)
    return int(bool(fallos))


if __name__ == "__main__":
    raise SystemExit(main())
