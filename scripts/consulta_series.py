"""Consultas parametrizadas de una única definición; cálculos decimales fuera del LLM."""

import csv
import json
import re
from decimal import Decimal, ROUND_HALF_UP, localcontext

try:
    from .base_series import DIMENSIONES
    from .texto_series import renderizar_resultado, referencias_complemento, notas_del_periodo, firma_comparabilidad
    from .metadatos_enriquecidos import cargar as cargar_metadatos, enriquecer
    from .etiquetas_inflacion import normalizar_serie
except ImportError:
    from base_series import DIMENSIONES
    from texto_series import renderizar_resultado, referencias_complemento, notas_del_periodo, firma_comparabilidad
    from metadatos_enriquecidos import cargar as cargar_metadatos, enriquecer
    from etiquetas_inflacion import normalizar_serie


class ErrorConsulta(ValueError):
    def __init__(self, mensaje, candidatos=None):
        super().__init__(mensaje)
        self.candidatos = candidatos or []


def ordinal(periodo, frecuencia):
    if frecuencia == "A" and re.fullmatch(r"\d{1,4}", periodo) and int(periodo) >= 1:
        return int(periodo)
    if frecuencia == "T" and re.fullmatch(r"\d{4}T[1-4]", periodo) and int(periodo[:4]) >= 1:
        return int(periodo[:4]) * 4 + int(periodo[-1]) - 1
    if frecuencia == "M" and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", periodo) and int(periodo[:4]) >= 1:
        return int(periodo[:4]) * 12 + int(periodo[-2:]) - 1
    raise ErrorConsulta(f"Periodo inválido para frecuencia {frecuencia}: {periodo}")


def periodo_desde_ordinal(n, frecuencia):
    if frecuencia == "A":
        return str(n)
    divisor = 4 if frecuencia == "T" else 12
    anio, resto = divmod(n, divisor)
    return f"{anio:04d}T{resto + 1}" if frecuencia == "T" else f"{anio:04d}-{resto + 1:02d}"


def expandir_ausencia(texto, frecuencia, principio, final):
    for grupo in texto.split("|"):
        extremos = grupo.split("..")
        if len(extremos) not in (1, 2):
            raise ErrorConsulta("Rango de ausencia no interpretable.")
        a = ordinal(extremos[0], frecuencia)
        b = ordinal(extremos[-1], frecuencia)
        if b < a:
            raise ErrorConsulta("Rango de ausencia invertido.")
        for n in range(max(a, principio), min(b, final) + 1):
            yield periodo_desde_ordinal(n, frecuencia)


def resolver_serie(conexion, fuente_id, indicador_codigo, territorio_codigo=None, territorio_nombre=None, filtros=None):
    filtros = filtros or {}
    permitidos = {"serie_id", "frecuencia", "unidad", "anio_base", "sexo", "edad", "fuente_estadistica"}
    if set(filtros) - permitidos:
        raise ErrorConsulta("Filtro de serie desconocido.")
    if territorio_codigo is None and territorio_nombre is None and not filtros.get("serie_id"):
        raise ErrorConsulta("Especifica territorio o el identificador de una serie concreta.")
    where = ["fuente_id=:fuente", "indicador_codigo=:indicador"]
    params = {"fuente": fuente_id, "indicador": indicador_codigo}
    for campo, valor in [("territorio_codigo", territorio_codigo), ("territorio_nombre", territorio_nombre)]:
        if valor is not None:
            where.append(f"COALESCE({campo},'')=:{campo}")
            params[campo] = valor
    if "serie_id" in filtros:
        where.append("COALESCE(serie_id,'')=:serie_id")
        params["serie_id"] = filtros["serie_id"]
    for campo in ("frecuencia", "sexo", "edad", "fuente_estadistica"):
        if campo in filtros:
            where.append(f"COALESCE({campo},'')=:{campo}")
            params[campo] = filtros[campo]
    candidatos = [dict(r) for r in conexion.execute("SELECT * FROM catalogo_series WHERE " + " AND ".join(where) + " LIMIT 1001", params)]
    if len(candidatos) > 1000:
        raise ErrorConsulta("Demasiadas definiciones: concreta territorio y serie.")
    definicion = None
    if fuente_id == "WB_WDI":
        metas = list(conexion.execute("SELECT * FROM metadatos WHERE fuente_id=? AND atributo='WDISeries.csv' AND indicador_codigo=?",
                                     (fuente_id, indicador_codigo)))
        if len(metas) > 1:
            raise ErrorConsulta("Hay varias definiciones de metadatos para este indicador.")
        definicion = dict(metas[0]) if metas else None
    resueltos = []
    complementos = cargar_metadatos()
    origen = conexion.execute("SELECT sha256_origen FROM fuentes WHERE fuente_id=?", (fuente_id,)).fetchone()
    for candidato in candidatos:
        candidato = {k: v if v is not None else "" for k, v in candidato.items()}
        # La consulta física siempre utiliza las dimensiones almacenadas, antes de completar etiquetas.
        candidato["seleccion_original"] = dict(candidato)
        if definicion:
            for campo in ("indicador_nombre", "unidad", "anio_base"):
                candidato[campo] = candidato[campo] or definicion[campo] or ""
        complemento = enriquecer({**candidato, "sha256_origen": origen[0] if origen else ""}, complementos)
        if complemento:
            candidato["metadatos_complementarios"] = complemento
            for campo, externo in (("indicador_nombre", "nombre_original"), ("unidad", "unidad"), ("anio_base", "anio_base")):
                candidato[campo] = candidato[campo] or complemento.get(externo, "")
        normalizado = normalizar_serie(candidato,origen[0] if origen else '')
        if all(candidato[k] == v or normalizado[k] == v for k, v in filtros.items()):
            resueltos.append(normalizado)
    if not resueltos:
        raise ErrorConsulta("No dispongo de evidencia suficiente para responder: no existe esa definición en el corpus.")
    if len(resueltos) > 1:
        campos = ["serie_id", "frecuencia", "unidad", "anio_base", "sexo", "edad", "fuente_estadistica", "texto"]
        raise ErrorConsulta("La consulta coincide con varias series. Concreta sus dimensiones; no se mezclarán.",
                           [{k: c[k] for k in campos} for c in resueltos[:20]])
    return resueltos[0], definicion


def _condicion_datos(serie, alias):
    serie = serie.get("seleccion_original", serie)
    if serie["serie_id"]:
        return f"{alias}.fuente_id=:fuente_id AND {alias}.serie_id=:serie_id", {
            "fuente_id": serie["fuente_id"], "serie_id": serie["serie_id"]}
    campos = ["fuente_id", "indicador_codigo", "territorio_codigo", "territorio_nombre", "frecuencia",
              "unidad", "anio_base", "sexo", "edad", "fuente_estadistica", "indicador_nombre"]
    where = [f"{alias}.serie_id IS NULL"]
    params = {c: serie[c] for c in campos}
    for c in campos:
        # Igualdades directas permiten usar el índice por fuente/indicador/territorio.
        where.append(f"{alias}.{c}=:{c}" if serie[c] else f"COALESCE({alias}.{c},'')=:{c}")
    return " AND ".join(where), params


def consultar_serie(conexion, fuente_id, indicador_codigo, desde, hasta,
                    territorio_codigo=None, territorio_nombre=None, filtros=None):
    serie, definicion = resolver_serie(conexion, fuente_id, indicador_codigo, territorio_codigo, territorio_nombre, filtros)
    frecuencia = serie["frecuencia"]
    a, b = ordinal(desde, frecuencia), ordinal(hasta, frecuencia)
    if b < a or b - a > 9999:
        raise ErrorConsulta("Rango invertido o superior a 10.000 periodos.")
    fuente = dict(conexion.execute("SELECT * FROM fuentes WHERE fuente_id=?", (fuente_id,)).fetchone())
    where, params = _condicion_datos(serie, "o")
    expresion = "CAST(o.periodo AS INTEGER)" if frecuencia == "A" else "o.periodo"
    parametros = {**params, "desde": a if frecuencia == "A" else desde, "hasta": b if frecuencia == "A" else hasta}
    sql = f"SELECT o.* FROM observaciones o WHERE {where} AND {expresion} BETWEEN :desde AND :hasta ORDER BY {expresion}"
    observaciones = {}
    # Una etiqueta documentada puede sustituir un tipo de indicador ("Inflation")
    # por su unidad (%). Validamos contra la dimensión física cuando existe;
    # las dimensiones originalmente vacías siguen contrastándose con los metadatos.
    seleccion = serie.get("seleccion_original", serie)
    for row in conexion.execute(sql, parametros):
        r = dict(row)
        for campo in DIMENSIONES:
            esperado = seleccion.get(campo) or serie[campo]
            if r[campo] and esperado and r[campo] != esperado:
                raise ErrorConsulta(f"La observación contradice la definición de su serie: {campo}; requiere revisión.")
        p = periodo_desde_ordinal(ordinal(r["periodo"], frecuencia), frecuencia)
        if p in observaciones:
            raise ErrorConsulta(f"Más de una observación para {p}: requiere revisión, no se sumará ni elegirá una.")
        observaciones[p] = r
    where_ausencia, params_ausencia = _condicion_datos(serie, "x")
    sql_ausencia = f"SELECT x.* FROM ausencias x WHERE {where_ausencia}"
    ausencias = {}
    for row in conexion.execute(sql_ausencia, params_ausencia):
        r = dict(row)
        for p in expandir_ausencia(r["periodo"], frecuencia, a, b):
            if p in ausencias or p in observaciones:
                raise ErrorConsulta(f"Registros incompatibles o repetidos para {p}; requiere revisión.")
            ausencias[p] = r
    advertencias = [s for s in (fuente.get("notas"), serie.get("notas")) if s]
    if not serie["unidad"]:
        advertencias.append("Unidad no asociada de forma verificada; no usar para cálculos o comparaciones automáticos.")
    elif serie.get("metadatos_complementarios", {}).get("unidad") and not serie["seleccion_original"]["unidad"]:
        advertencias.append("La unidad procede del diccionario documental revisado; las notas de extracción originales se conservan aunque indiquen que estaba pendiente.")
    advertencias.append("Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.")
    if serie.get("metadatos_complementarios", {}).get("agregacion_original"):
        advertencias.append("Agregado publicado por el proveedor: mediana, media y media ponderada no son intercambiables. El encabezado de muestra no garantiza idéntica cobertura en todos los años.")
    resultados = []
    for n in range(a, b + 1):
        p = periodo_desde_ordinal(n, frecuencia)
        row = observaciones.get(p) or ausencias.get(p)
        estado = "sin_registro_en_corpus"
        if p in ausencias:
            estado = "dato_ausente"
        elif p in observaciones:
            estado = "disponible" if row["estado_calidad"] == "original_sin_armonizar" else "pendiente_revision"
        salida = {c: serie[c] for c in DIMENSIONES}
        salida.update(serie_id=serie["serie_id"], periodo=p, estado_resultado=estado,
                      valor=row["valor"] if row and estado == "disponible" else "",
                      valor_original=row["valor_original"] or "" if row and estado == "disponible" else "",
                      registro_id=row["registro_id"] if row else "", banderas=(row["banderas"] or "") if row else "",
                      estado_calidad=(row["estado_calidad"] or "") if row else "",
                      ubicacion=(row["ubicacion"] or serie["ubicacion"]) if row else "",
                      referencia_definicion=serie["registro_id"],
                      referencia_metadatos=definicion["registro_id"] if definicion else "",
                      url_origen=fuente["url_origen"], fecha_descarga=fuente["fecha_descarga"], sha256_origen=fuente["sha256_origen"],
                      notas_registro="\n".join(v for v in ((row or {}).get("texto"), (row or {}).get("notas")) if v),
                      base_poblacional="2011" if fuente_id == "INE_EPA_PARO_65334" and p <= "2020T4"
                      else "2021" if fuente_id == "INE_EPA_PARO_65334" else "")
        resultados.append(salida)
    notas_metodologicas = []
    if fuente_id == "WB_WDI":
        notas_metodologicas = [dict(r) for r in conexion.execute(
            "SELECT registro_id,atributo,territorio_codigo,periodo,texto,ubicacion FROM metadatos "
            "WHERE fuente_id=:fuente_id AND atributo IN ('WDIcountry-series.csv','WDIfootnote.csv','WDIseries-time.csv') "
            "AND indicador_codigo=:indicador AND (territorio_codigo IS NULL OR territorio_codigo=:territorio) "
            "AND (periodo IS NULL OR CAST(periodo AS INTEGER) BETWEEN :a AND :b)",
            {"fuente_id": fuente_id, "indicador": indicador_codigo, "territorio": serie["territorio_codigo"],
             "a": int(desde[:4]), "b": int(hasta[:4])})]
    for r in resultados:
        complemento = serie.get("metadatos_complementarios", {})
        if complemento.get("notas_por_periodo"):
            r["contexto_comparabilidad"] = notas_del_periodo(complemento, r["periodo"], frecuencia)
        r["referencias_metadatos_complementarios"] = "|".join(referencias_complemento(complemento))
        r["notas_fuente"] = fuente.get("notas") or ""
        r["notas_serie"] = serie.get("notas") or ""
        r["referencias_notas_metodologicas"] = "|".join(m["registro_id"] for m in notas_metodologicas
            if not m["periodo"] or m["periodo"] == r["periodo"])
        r["advertencias"] = "\n".join(advertencias)
    resultado = {"serie": serie, "fuente": fuente, "definicion_indicador": definicion,
            "notas_metodologicas": notas_metodologicas, "desde": desde, "hasta": hasta,
            "advertencias": advertencias, "resultados": resultados,
            "consultas": [{"sql": sql, "parametros": parametros}, {"sql": sql_ausencia, "parametros": params_ausencia}]}
    resultado["texto_evidencia"] = renderizar_resultado(resultado)
    return resultado


def calcular_cambio(resultado, periodo_inicial, periodo_final):
    if resultado["serie"].get("metadatos_complementarios", {}).get("calculo_cambio_permitido") is False:
        raise ErrorConsulta(resultado["serie"]["metadatos_complementarios"].get("motivo_restriccion_cambio") or "La escala ordinal publicada no admite un cambio macroeconómico automático ni una variación relativa porcentual.")
    if resultado["serie"].get("metadatos_complementarios", {}).get("unidad") == "indicador binario (0/1)":
        raise ErrorConsulta("El indicador codifica eventos o calidad; no se calcula una variación macroeconómica automática.")
    seleccion = {r["periodo"]: r for r in resultado["resultados"]}
    primero, ultimo = seleccion.get(periodo_inicial), seleccion.get(periodo_final)
    if not primero or not ultimo or any(r["estado_resultado"] != "disponible" for r in (primero, ultimo)):
        raise ErrorConsulta("No dispongo de evidencia suficiente para responder: falta un extremo válido para el cálculo.")
    unidad = primero["unidad"]
    if not unidad or unidad != ultimo["unidad"] or primero["anio_base"] != ultimo["anio_base"]:
        raise ErrorConsulta("Unidades o años base desconocidos o distintos; no se calcula un cambio automático.")
    if primero["base_poblacional"] != ultimo["base_poblacional"]:
        raise ErrorConsulta("Los extremos tienen bases poblacionales distintas; requiere revisión de comparabilidad.")
    if any("contexto_comparabilidad" in r for r in resultado["resultados"]):
        frecuencia = resultado["serie"]["frecuencia"]
        limites = sorted((ordinal(periodo_inicial, frecuencia), ordinal(periodo_final, frecuencia)))
        firmas = {firma_comparabilidad(r) for r in resultado["resultados"]
                  if limites[0] <= ordinal(r["periodo"], frecuencia) <= limites[1]}
        if len(firmas) > 1:
            raise ErrorConsulta("El intervalo cruza notas distintas de cobertura, ámbito territorial o método; no se calcula un cambio automático sin revisar la comparabilidad. La ausencia de una nota no acredita continuidad.")
    x, y = Decimal(primero["valor"]), Decimal(ultimo["valor"])
    precision = max(50, max(x.adjusted(), y.adjusted()) - min(x.as_tuple().exponent, y.as_tuple().exponent) + 12)
    with localcontext() as contexto:
        contexto.prec = precision
        diferencia = y - x
        porcentaje = None if x <= 0 else ((y / x - 1) * 100).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    es_porcentaje = unidad == "%" or unidad.startswith("% ") or unidad in {"PC_ACT", "PC_GDP", "PC_POP"}
    return {"periodo_inicial": periodo_inicial, "periodo_final": periodo_final,
            "valor_inicial": str(x), "valor_final": str(y), "diferencia": str(diferencia),
            "sentido_cambio": "descenso" if diferencia < 0 else "aumento" if diferencia > 0 else "sin cambio",
            "magnitud_cambio": str(diferencia.copy_abs()),
            "unidad_diferencia": "puntos porcentuales" if es_porcentaje else unidad,
            "formula_diferencia": "valor_final - valor_inicial",
            "variacion_relativa_pct": str(porcentaje) if porcentaje is not None else None,
            "magnitud_variacion_relativa_pct": str(porcentaje.copy_abs()) if porcentaje is not None else None,
            "formula_variacion_relativa": "(valor_final / valor_inicial - 1) * 100; solo si el inicial es positivo; 6 decimales, ROUND_HALF_UP",
            "referencias": [primero["registro_id"], ultimo["registro_id"]],
            "advertencia": "Cálculo aritmético sobre la definición seleccionada; no certifica comparabilidad metodológica."}


def exportar_resultado(resultado, ruta):
    temporal = ruta.with_suffix(ruta.suffix + ".part")
    with temporal.open("w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(resultado["resultados"][0]), delimiter=";", lineterminator="\n")
        escritor.writeheader()
        escritor.writerows({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v for k, v in fila.items()}
                           for fila in resultado["resultados"])
    temporal.replace(ruta)
