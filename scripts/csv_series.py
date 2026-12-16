"""Conserva las series originales en formato largo, sin armonizar definiciones."""

import csv
import gzip
import io
import re
from collections import Counter
from zipfile import ZipFile

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

try:
    from .csv_comun import cadena, campos_originales, numero, periodo_excel
except ImportError:
    from csv_comun import cadena, campos_originales, numero, periodo_excel


def lector_csv(archivo, delimitador=","):
    return csv.reader(archivo, delimiter=delimitador)


def exportar_wdi(ruta, fuente, salida):
    with ZipFile(ruta) as paquete:
        # Los cinco archivos de notas y definiciones también forman parte del corpus.
        for miembro in paquete.namelist():
            if miembro == "WDICSV.csv":
                continue
            with paquete.open(miembro) as binario, io.TextIOWrapper(binario, encoding="utf-8-sig", newline="") as texto:
                lector = lector_csv(texto)
                cabecera = next(lector)
                for n, fila in enumerate(lector, 2):
                    if not any(fila):
                        continue
                    if len(fila) != len(cabecera):
                        raise ValueError(f"{miembro}: columnas incoherentes en fila {n}")
                    datos = dict(zip(cabecera, fila))
                    codigo = datos.get("Series Code", datos.get("SeriesCode", ""))
                    pais = datos.get("Country Code", datos.get("CountryCode", ""))
                    periodo = datos.get("Year", "").removeprefix("YR")
                    salida.escribir("metadato", ubicacion=f"{miembro}:fila {n}", indicador_codigo=codigo,
                                    indicador_nombre=datos.get("Indicator Name", ""), territorio_codigo=pais,
                                    territorio_nombre=datos.get("Short Name", ""), periodo=periodo,
                                    unidad=datos.get("Unit of measure", ""), anio_base=datos.get("Base Period", ""),
                                    frecuencia=datos.get("Periodicity", ""), atributo=miembro,
                                    texto=campos_originales(cabecera, fila), estado_calidad="metadato_original")
        with paquete.open("WDICSV.csv") as binario, io.TextIOWrapper(binario, encoding="utf-8-sig", newline="") as texto:
            lector = lector_csv(texto)
            cabecera = next(lector)
            periodos = cabecera[4:]
            if not all(re.fullmatch(r"\d{4}", p) for p in periodos):
                raise ValueError("WDI: cabecera temporal inesperada")
            for n, fila in enumerate(lector, 2):
                if not any(fila):
                    continue
                if len(fila) != len(cabecera):
                    raise ValueError(f"WDI: columnas incoherentes en fila {n}")
                sid = f"wdi:{n}"
                contexto = dict(serie_id=sid, indicador_codigo=fila[3], territorio_codigo=fila[1], frecuencia="A")
                salida.escribir("serie", **contexto, ubicacion=f"WDICSV.csv:fila {n}",
                                indicador_nombre=fila[2], territorio_nombre=fila[0],
                                periodo=f"{periodos[0]}..{periodos[-1]}", estado_calidad="definicion_original",
                                notas="Unidades, metodología y notas: metadatos de este código. No confundir agregados con países.")
                salida.matriz(periodos, fila[4:], **contexto)
                if n % 25000 == 0:
                    print(f"WB_WDI: {n:,} series; {salida.contadores['observacion']:,} valores.", flush=True)


def exportar_eurostat(ruta, fuente, salida):
    with gzip.open(ruta, "rt", encoding="utf-8-sig", newline="") as archivo:
        lector = lector_csv(archivo, "\t")
        cabecera = next(lector)
        dimensiones = cabecera[0].split("\\")[0].split(",")
        periodos = [p.strip() for p in cabecera[1:]]
        for n, fila in enumerate(lector, 2):
            if len(fila) != len(cabecera):
                raise ValueError(f"Eurostat: columnas incoherentes en fila {n}")
            clave = fila[0].split(",")
            if len(clave) != len(dimensiones):
                raise ValueError("Eurostat: dimensiones incoherentes")
            attrs = dict(zip(dimensiones, clave))
            sid = f"eurostat:{n}"
            contexto = dict(serie_id=sid, indicador_codigo=attrs.get("na_item", attrs.get("coicop", "une_rt_a")),
                            territorio_codigo=attrs.get("geo", ""), frecuencia=attrs.get("freq", ""),
                            unidad=attrs.get("unit", ""), sexo=attrs.get("sex", ""), edad=attrs.get("age", ""))
            salida.escribir("serie", **contexto, ubicacion=f"fila TSV {n}",
                            texto=campos_originales(dimensiones, clave), estado_calidad="codigos_originales",
                            notas="Todas las dimensiones originales; interpretar códigos y banderas con la metodología de Eurostat.")
            salida.matriz(periodos, fila[1:], **contexto)


def exportar_csv_simple(ruta, fuente, salida):
    fid = fuente["fuente_id"]
    ine = fid.startswith("INE_")
    auxiliar = fid == "ILO_PARO_ES"
    vistas = {}
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo, delimiter=";" if ine else ",")
        for n, fila in enumerate(lector, 2):
            if None in fila or any(v is None for v in fila.values()):
                raise ValueError(f"CSV: columnas incoherentes en fila {n}")
            if ine:
                territorio = fila["Comunidades y Ciudades Autónomas"]
                coincidencia = re.match(r"(\d{2})\s", territorio)
                contexto = dict(indicador_codigo="tasa_paro_EPA", territorio_codigo=coincidencia[1] if coincidencia else "",
                                territorio_nombre=territorio, sexo=fila["Sexo"], edad=fila["Edad"], unidad="%", frecuencia="T")
                periodo, original = fila["Periodo"], fila["Total"]
                observaciones = "Serie histórica con revisión posterior; no mezclar con la tabla 65334." if fid.endswith("4247") else "Base poblacional 2011 hasta 2020T4; base 2021 desde 2021T1."
            elif auxiliar:
                valor = numero(fila["obs_value"])
                salida.escribir("vista_auxiliar", ubicacion=f"fila CSV {n}",
                                indicador_nombre=fila["indicator.label"], territorio_nombre=fila["ref_area.label"],
                                sexo=fila["sex.label"], edad=fila["classif1.label"], fuente_estadistica=fila["source.label"],
                                periodo=fila["time"], frecuencia="A", valor=valor, valor_original=fila["obs_value"],
                                texto=campos_originales(lector.fieldnames, list(fila.values())), referencia="ILO_PARO",
                                estado_calidad="vista_duplicada_no_sumar", notas="Etiquetas del mismo indicador; no son observaciones independientes.")
                continue
            else:
                contexto = dict(indicador_codigo=fila["indicator"], territorio_codigo=fila["ref_area"],
                                sexo=fila["sex"], edad=fila["classif1"], fuente_estadistica=fila["source"], unidad="%", frecuencia="A")
                periodo, original = fila["time"], fila["obs_value"]
                observaciones = campos_originales([k for k in fila if k.startswith("note_")], [v for k, v in fila.items() if k.startswith("note_")])
            clave = tuple(sorted(contexto.items()))
            if clave not in vistas:
                sid = f"csv:{len(vistas) + 1}"
                vistas[clave] = sid
                salida.escribir("serie", serie_id=sid, **contexto, ubicacion=f"primera fila CSV {n}", estado_calidad="definicion_original",
                                notas=observaciones if ine else "Mantener fuente estadística, sexo, edad, estados y notas; hay registros hasta 2027.")
            sid = vistas[clave]
            valor = numero(original, coma_decimal=ine)
            estado = "revisar_periodo_futuro" if re.fullmatch(r"\d{4}", periodo) and int(periodo) > 2026 else "original_sin_armonizar"
            salida.escribir("ausencia" if valor is None else "observacion", serie_id=sid, **contexto,
                            ubicacion=f"fila CSV {n}", periodo=periodo, valor=valor, valor_original=original,
                            banderas=fila.get("obs_status", ""), cantidad=1 if valor is None else "",
                            estado_calidad="dato_ausente" if valor is None else estado, texto=observaciones)


def exportar_excel(ruta, fuente, salida):
    """Se conserva cada fila original; las observaciones canónicas se tipan aparte."""
    fid = fuente["fuente_id"]
    libro = load_workbook(ruta, read_only=True, data_only=False)
    try:
        for num_hoja, hoja in enumerate(libro, 1):
            iterador = hoja.iter_rows()
            primera = next(iterador, ())
            cabecera = [c.value for c in primera]
            # Se procesa la cabecera y el resto con un solo recorrido del XML.
            def filas():
                if primera:
                    yield 1, primera
                for n, fila in enumerate(iterador, 2):
                    yield n, fila
            datos = fid == "JST_R6" or (fid == "MPD_2023" and hoja.title == "Full data") or (fid == "WB_INFLACION" and hoja.title not in {"Intro", "top"})
            frecuencia = "M" if hoja.title.endswith("_m") else "T" if hoja.title.endswith("_q") else "A"
            indices_periodo = [i for i, v in enumerate(cabecera) if isinstance(v, int) and 1900 <= v <= 209912] if fid == "WB_INFLACION" and datos else []
            periodos = [periodo_excel(cabecera[i], frecuencia) for i in indices_periodo]
            indices = {cadena(v): i for i, v in enumerate(cabecera) if v is not None}
            for n, fila in filas():
                valores = [c.value for c in fila]
                if not any(v is not None for v in valores):
                    continue
                salida.contadores["celdas_excel_originales"] += sum(v is not None for v in valores)
                # Coordenadas de columna: no se pierden notas duplicadas ni celdas sin título.
                etiquetas = [f"{get_column_letter(i + 1)} ({cadena(cabecera[i])})" if i < len(cabecera) else get_column_letter(i + 1) for i in range(len(valores))]
                salida.escribir("fila_excel_original", ubicacion=f"hoja {hoja.title}; fila {n}", atributo=hoja.title,
                                texto=campos_originales(etiquetas, valores), estado_calidad="vista_original_no_sumar",
                                notas="Conserva todas las celdas no vacías; las fórmulas se conservan como texto, sin recalcular.")
                if not datos or n == 1:
                    continue
                def obtener(campo):
                    return valores[indices[campo]] if campo in indices and indices[campo] < len(valores) else None
                if fid == "MPD_2023":
                    if obtener("year") is None:
                        continue
                    for indicador, unidad in (("gdppc", "dólares internacionales de 2011 por habitante"), ("pop", "miles de personas")):
                        contexto = dict(indicador_codigo=indicador, territorio_codigo=obtener("countrycode"), territorio_nombre=obtener("country"),
                                        periodo=str(int(obtener("year"))), frecuencia="A", unidad=unidad, anio_base=2011 if indicador == "gdppc" else "")
                        celda_excel(salida, obtener(indicador), contexto, f"hoja {hoja.title}; fila {n}; columna {get_column_letter(indices[indicador] + 1)}")
                elif fid == "JST_R6":
                    if obtener("year") is None:
                        continue
                    for i, indicador in enumerate(cabecera):
                        if indicador is None or indicador in {"year", "country", "iso", "ifs"}:
                            continue
                        contexto = dict(indicador_codigo=indicador, territorio_codigo=obtener("iso"), territorio_nombre=obtener("country"),
                                        periodo=str(int(obtener("year"))), frecuencia="A")
                        if indicador in {"peg_type", "peg_base"}:
                            original = valores[i] if i < len(valores) else None
                            salida.escribir("categoria", **contexto,
                                            ubicacion=f"hoja {hoja.title}; fila {n}; columna {get_column_letter(i + 1)}",
                                            valor_original=cadena(original), texto=cadena(original),
                                            estado_calidad="categoria_original", notas="Categoría monetaria JST; no es una magnitud numérica.")
                            continue
                        celda_excel(salida, valores[i] if i < len(valores) else None, contexto,
                                    f"hoja {hoja.title}; fila {n}; columna {get_column_letter(i + 1)}",
                                    notas="Unidad original pendiente de asociar al código JST; no se transforma el valor ni se armoniza.")
                else:
                    codigo = obtener("Country Code")
                    agregado = hoja.title == "Aggregate"
                    if codigo is None and not (agregado and obtener("Series Name")):
                        continue
                    sid = f"excel:{num_hoja}:{n}"
                    contexto = dict(serie_id=sid, indicador_codigo=obtener("Series Name") if agregado else hoja.title,
                                    territorio_codigo="" if agregado else codigo,
                                    territorio_nombre="" if agregado else obtener("Country"),
                                    frecuencia=frecuencia, unidad=obtener("Indicator Type") or "")
                    salida.escribir("serie", **contexto, ubicacion=f"hoja {hoja.title}; fila {n}",
                                    indicador_nombre=obtener("Description") if agregado else obtener("Series Name"),
                                    texto=campos_originales([cabecera[i] if i < len(cabecera) else "" for i in range(len(valores)) if i not in indices_periodo],
                                                           [v for i, v in enumerate(valores) if i not in indices_periodo]),
                                    estado_calidad="definicion_original", notas="Unidad/tipo tal como se publica; notas y fuentes en la fila original.")
                    celdas = [valores[i] if i < len(valores) else None for i in indices_periodo]
                    if any(isinstance(v, str) and v.startswith("=") for v in celdas):
                        salida.escribir("incidencia", serie_id=sid, ubicacion=f"hoja {hoja.title}; fila {n}", estado_calidad="revisar_formula", texto="Fórmula sin recalcular; consultar fila original.")
                    else:
                        salida.matriz(periodos, celdas, **contexto)
            print(f"{fid}: hoja {hoja.title} convertida.", flush=True)
    finally:
        libro.close()


def celda_excel(salida, original, contexto, ubicacion, notas=""):
    if isinstance(original, str) and original.startswith("="):
        salida.escribir("incidencia", **contexto, ubicacion=ubicacion, texto=original, estado_calidad="revisar_formula", notas=notas)
        return
    valor = numero(original)
    salida.escribir("ausencia" if valor is None else "observacion", **contexto, ubicacion=ubicacion,
                    valor=valor, valor_original=cadena(original), cantidad=1 if valor is None else "",
                    estado_calidad="dato_ausente" if valor is None else "original_sin_armonizar", notas=notas)
