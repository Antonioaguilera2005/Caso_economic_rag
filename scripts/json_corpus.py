"""Contrato JSON del corpus: objetos por fuente y números decimales sin pérdida."""

import csv
import hashlib
import json
import math
from collections import Counter
from decimal import Decimal

import ijson

try:
    from .csv_comun import CAMPOS, numero
    from .fragmentacion import CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA
except ImportError:
    from csv_comun import CAMPOS, numero
    from fragmentacion import CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA

VERSION = "1"
PREFIJO_REGISTROS = "fuentes.item.registros.item"
PREFIJO_FRAGMENTOS = "fuentes.item.fragmentos_documentales.item"
ENTEROS_FRAGMENTO = {"inicio_grupo", "fin_grupo", "tokens", "tokens_solapados"}
ENTEROS_PROCEDENCIA = {"inicio_fragmento", "fin_fragmento", "inicio_registro", "fin_registro"}


def actualizar_digest(digest, valores):
    digest.update(json.dumps(valores, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n")


def serializar_registro(fila):
    """Los vacíos se omiten; valor_decimal permite reconstruir la grafía exacta."""
    datos = {k: fila[k] for k in CAMPOS if fila[k] != "" and k != "valor"}
    if fila["cantidad"]:
        datos["cantidad"] = int(fila["cantidad"])
    valor = fila["valor"]
    if valor:
        if numero(valor) is None:
            raise ValueError("El valor no es un decimal finito.")
        datos["valor_decimal"] = valor
    cuerpo = json.dumps(datos, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    # Decimal se escribe directamente como un literal numérico JSON; nunca como float.
    if valor:
        cuerpo = cuerpo[:-1] + ',"valor":' + str(Decimal(valor)) + "}"
    return cuerpo


def restaurar_registro(objeto):
    desconocidos = set(objeto) - set(CAMPOS) - {"valor_decimal"}
    if desconocidos:
        raise ValueError(f"Campos JSON no declarados: {sorted(desconocidos)}")
    fila = dict.fromkeys(CAMPOS, "")
    for k, v in objeto.items():
        if k in {"valor", "valor_decimal", "cantidad"}:
            continue
        if not isinstance(v, str):
            raise ValueError(f"El campo {k} debe conservarse como texto.")
        fila[k] = v
    if "cantidad" in objeto:
        n = objeto["cantidad"]
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ValueError("Cantidad de ausencias no entera o no positiva.")
        fila["cantidad"] = str(n)
    if "valor" in objeto or "valor_decimal" in objeto:
        valor, decimal = objeto.get("valor"), objeto.get("valor_decimal")
        if not isinstance(decimal, str) or numero(decimal) is None:
            raise ValueError("Falta la representación decimal exacta del valor.")
        if isinstance(valor, (bool, float)) or not isinstance(valor, (int, Decimal)) or Decimal(valor) != Decimal(decimal):
            raise ValueError("El número JSON y valor_decimal no coinciden exactamente.")
        fila["valor"] = decimal
    if not all(fila[k] for k in ("registro_id", "tipo_registro", "fuente_id")):
        raise ValueError("Registro sin identidad, tipo o fuente.")
    return fila


def iterar_registros(ruta):
    """Lee una sola fila lógica cada vez; compatible con CSV auxiliares anteriores."""
    if ruta.suffix.lower() == ".json" or ruta.name.endswith(".json.part"):
        with ruta.open("rb", buffering=1024 * 1024) as archivo:
            for objeto in ijson.items(archivo, PREFIJO_REGISTROS):
                yield restaurar_registro(objeto)
    else:
        with ruta.open(encoding="utf-8-sig", newline="", buffering=1024 * 1024) as archivo:
            lector = csv.DictReader(archivo, delimiter=";")
            if lector.fieldnames != CAMPOS:
                raise ValueError("Cabecera diferente del contrato de registros.")
            for fila in lector:
                if None in fila or any(v is None for v in fila.values()):
                    raise ValueError("Número de columnas incoherente.")
                yield fila


def objeto_fragmento(fila, procedencias):
    fragmento = {k: int(v) if k in ENTEROS_FRAGMENTO else v for k, v in fila.items() if v != ""}
    fragmento["procedencia"] = [{k: int(v) if k in ENTEROS_PROCEDENCIA else v for k, v in p.items()} for p in procedencias]
    return fragmento


def restaurar_fragmento(objeto):
    if set(objeto) - set(CAMPOS_FRAGMENTOS) - {"procedencia"}:
        raise ValueError("Campos no declarados en un fragmento.")
    fila = {}
    for k in CAMPOS_FRAGMENTOS:
        valor = objeto.get(k, "")
        if k in ENTEROS_FRAGMENTO:
            if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
                raise ValueError("Posición o conteo de fragmento inválido.")
            fila[k] = str(valor)
        else:
            if not isinstance(valor, str):
                raise ValueError("Metadato de fragmento no textual.")
            fila[k] = valor
    procedencias = []
    for p in objeto.get("procedencia", []):
        if set(p) != set(CAMPOS_PROCEDENCIA):
            raise ValueError("Procedencia de fragmento incompleta.")
        r = {}
        for k in CAMPOS_PROCEDENCIA:
            v = p[k]
            if k in ENTEROS_PROCEDENCIA:
                if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                    raise ValueError("Posición de procedencia inválida.")
                r[k] = str(v)
            elif isinstance(v, str):
                r[k] = v
            else:
                raise ValueError("Referencia de procedencia inválida.")
        procedencias.append(r)
    if not procedencias:
        raise ValueError("Fragmento sin referencias de procedencia.")
    return fila, procedencias


def digest_contexto(objeto):
    def normalizar(v):
        if isinstance(v, dict):
            return {k: normalizar(x) for k, x in v.items()}
        if isinstance(v, list):
            return [normalizar(x) for x in v]
        if isinstance(v, (int, float, Decimal)) and not isinstance(v, bool):
            d = Decimal(str(v))
            if not d.is_finite():
                raise ValueError("Número no finito en el contexto de la fuente.")
            return {"numero_json": str(d.normalize())}
        return v
    datos = json.dumps(normalizar(objeto), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(datos.encode("utf-8")).hexdigest()


def verificar_json_maestro(carpeta):
    """Huella física JSON separada de la identidad de registros usada por las cachés previas."""
    try:
        from .descargar_fuentes import huella
    except ImportError:
        from descargar_fuentes import huella
    ruta = carpeta / "corpus_maestro.json"
    control = json.loads((carpeta / "control_json_maestro.json").read_text(encoding="utf-8"))
    validacion = json.loads((carpeta / "validacion_json_maestro.json").read_text(encoding="utf-8"))
    if (validacion.get("resultado") != "correcto" or control["sha256_json"] != validacion["sha256_json"]
            or ruta.stat().st_size != control["bytes_json"] or huella(ruta) != control["sha256_json"]):
        raise ValueError("El JSON maestro no coincide con su validación integral.")
    if not validacion.get("todos_los_campos_equivalentes"):
        raise ValueError("No está acreditada la equivalencia del contenido migrado.")
    return ruta, {"formato": "JSON", "sha256_json": control["sha256_json"],
                  "identidad_registros": control["sha256_csv_origen"],
                  # Campo histórico explícito: huella del CSV de origen, nunca del JSON.
                  "sha256_csv": control["sha256_csv_origen"], "filas": str(control["filas"]),
                  "fuentes": str(control["fuentes"]), "archivos_con_datos": str(control["archivos_convertidos"]),
                  "observaciones": str(control["por_tipo"]["observacion"]),
                  "ausencias_representadas": str(control["ausencias_representadas"]),
                  **{f"tipo:{k}": str(v) for k, v in control["por_tipo"].items()}}
