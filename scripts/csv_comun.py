"""Contrato y utilidades del CSV maestro. No interpreta ni calcula indicadores."""

import csv
import math
import re
import unicodedata
from collections import Counter
from decimal import Decimal, InvalidOperation

VERSION = "1"
CAMPOS = (
    "registro_id,tipo_registro,fuente_id,serie_id,ubicacion,indicador_codigo,"
    "indicador_nombre,territorio_codigo,territorio_nombre,periodo,frecuencia,"
    "unidad,anio_base,valor,valor_original,banderas,cantidad,sexo,edad,"
    "fuente_estadistica,atributo,texto,texto_original,estado_calidad,referencia,"
    "titulo,institucion,url_origen,fecha_descarga,sha256_origen,idioma,notas"
).split(",")
POSICIONES = {campo: i for i, campo in enumerate(CAMPOS)}
AUSENTES = {"", "..", "...", ":", "NA", "N/A", "."}


def cadena(valor):
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "true" if valor else "false"
    return str(valor)


def limpiar_texto(texto):
    """Limpieza conservadora: conserva párrafos, signos, guiones y cifras."""
    texto = unicodedata.normalize("NFC", cadena(texto)).replace("\r\n", "\n").replace("\r", "\n")
    texto = texto.replace("\x00", "").replace("\ufffe", "\ufffd").replace("\uffff", "\ufffd")
    texto = re.sub(r"[\t\xa0 ]+", " ", texto)
    texto = re.sub(r" *\n *", "\n", texto)
    return re.sub(r"\n{3,}", "\n\n", texto).strip()


def numero(valor, coma_decimal=False):
    original = cadena(valor).strip()
    if original in AUSENTES:
        return None
    normalizado = original
    if coma_decimal and "," in normalizado:
        normalizado = normalizado.replace(".", "").replace(",", ".")
    try:
        decimal = Decimal(normalizado)
    except InvalidOperation as error:
        raise ValueError(f"Valor no numérico: {original[:80]!r}") from error
    if not decimal.is_finite():
        raise ValueError("Valor numérico no finito.")
    return normalizado


def campos_originales(cabecera, fila):
    """Los nombres repetidos o vacíos no eliminan ninguna celda."""
    repetidos = Counter()
    partes = []
    for i, valor in enumerate(fila, 1):
        if valor is None or valor == "":
            continue
        nombre = cadena(cabecera[i - 1]).strip() if i <= len(cabecera) else ""
        nombre = nombre or f"columna_{i}"
        repetidos[nombre] += 1
        sufijo = f" [{repetidos[nombre]}]" if repetidos[nombre] > 1 else ""
        partes.append(f"{nombre}{sufijo}: {cadena(valor)}")
    return limpiar_texto("\n".join(partes))


def periodo_excel(valor, frecuencia):
    n = int(valor)
    if frecuencia == "M":
        anio, mes = divmod(n, 100)
        if not 1 <= mes <= 12:
            raise ValueError(f"Periodo mensual inválido: {valor}")
        return f"{anio:04d}-{mes:02d}"
    if frecuencia == "T":
        anio, trimestre = divmod(n, 10)
        if not 1 <= trimestre <= 4:
            raise ValueError(f"Periodo trimestral inválido: {valor}")
        return f"{anio:04d}T{trimestre}"
    return str(n)


def ordinal_periodo(periodo):
    p = cadena(periodo)
    if re.fullmatch(r"\d{4}", p):
        return int(p)
    if re.fullmatch(r"\d{4}-\d{2}", p):
        return int(p[:4]) * 12 + int(p[5:]) - 1
    if re.fullmatch(r"\d{4}T[1-4]", p):
        return int(p[:4]) * 4 + int(p[-1]) - 1
    return None


def compactar_periodos(periodos):
    if not periodos:
        return ""
    grupos = []
    inicio = anterior = cadena(periodos[0])
    for p in map(cadena, periodos[1:]):
        antes, actual = ordinal_periodo(anterior), ordinal_periodo(p)
        if antes is not None and actual == antes + 1:
            anterior = p
        else:
            grupos.append(inicio if inicio == anterior else f"{inicio}..{anterior}")
            inicio = anterior = p
    grupos.append(inicio if inicio == anterior else f"{inicio}..{anterior}")
    return "|".join(grupos)


class EscritorParte:
    def __init__(self, archivo, fuente_id):
        self.csv = csv.writer(archivo, delimiter=";", lineterminator="\n")
        self.fuente_id = fuente_id
        self.contadores = Counter()
        self.muestra = []
        self._muestras = Counter()

    def escribir(self, tipo, **campos):
        desconocidos = set(campos) - set(CAMPOS)
        if desconocidos:
            raise ValueError(f"Campos no declarados: {sorted(desconocidos)}")
        fila = [""] * len(CAMPOS)
        self.contadores["filas"] += 1
        campos.update(registro_id=f"{self.fuente_id}:{self.contadores['filas']}", tipo_registro=tipo, fuente_id=self.fuente_id)
        for campo, valor in campos.items():
            fila[POSICIONES[campo]] = cadena(valor)
        self.csv.writerow(fila)
        self.contadores[tipo] += 1
        if tipo == "ausencia":
            self.contadores["valores_ausentes"] += int(campos["cantidad"])
        if tipo == "vista_auxiliar" and campos.get("valor") not in (None, ""):
            self.contadores["valores_auxiliares"] += 1
        estado = campos.get("estado_calidad", "")
        if estado.startswith(("revisar", "sin_texto", "error")):
            self.contadores["requiere_revision"] += 1
        if self._muestras[tipo] < 2:
            self.muestra.append(fila)
            self._muestras[tipo] += 1

    def matriz(self, periodos, valores, **contexto):
        """Una observación por valor; ausencias agrupadas y reversibles, nunca ceros."""
        grupos = {}
        for periodo, celda in zip(periodos, valores, strict=True):
            original = cadena(celda).strip()
            partes = original.split(maxsplit=1)
            base = partes[0] if partes else ""
            bandera = partes[1] if len(partes) > 1 else ""
            try:
                valor = numero(base)
            except ValueError as error:
                self.escribir("incidencia", **contexto, periodo=periodo, valor_original=original,
                              texto=str(error), estado_calidad="revisar_valor_no_numerico")
                continue
            if valor is None:
                grupos.setdefault((original, bandera), []).append(periodo)
            else:
                self.escribir("observacion", **contexto, periodo=periodo, valor=valor,
                              valor_original=original, banderas=bandera, estado_calidad="original_sin_armonizar")
        for (original, bandera), vacios in grupos.items():
            self.escribir("ausencia", **contexto, periodo=compactar_periodos(vacios),
                          cantidad=len(vacios), valor_original=original, banderas=bandera,
                          estado_calidad="dato_ausente", notas="Rangos inclusivos; | separa rangos. No equivale a cero.")
