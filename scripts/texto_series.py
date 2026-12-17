"""Representaciones textuales deterministas de metadatos y resultados cuantitativos."""

FRECUENCIAS = {"A": "anual", "Annual": "anual", "T": "trimestral", "Q": "trimestral", "M": "mensual"}


def frecuencia_texto(codigo):
    return f"{FRECUENCIAS[codigo]} (código {codigo})" if codigo in FRECUENCIAS else f"código original {codigo or 'no indicado'}"


def _nombre(nombre, codigo):
    return f"{nombre} ({codigo})" if nombre and codigo else nombre or codigo or "no indicado"


def referencias_complemento(complemento):
    referencias = ([complemento["registro_id"]] if complemento.get("registro_id") else
                   [d["referencia"] for d in complemento.get("dimensiones", {}).values()])
    return list(dict.fromkeys([*referencias, *[p["registro_id"] for p in complemento.get("procedencia_unidad", [])]]))


def notas_del_periodo(complemento, periodo, frecuencia):
    """Aplica exclusivamente notas anuales revisadas al periodo documentado."""
    if frecuencia != "A" or not periodo.isdigit():
        return []
    procedencias = {p.get("evidencia_id"): p["registro_id"] for p in complemento.get("procedencia_unidad", [])}
    return [{**nota, "referencias": list(dict.fromkeys(procedencias[k] for k in nota["evidencia_ids"]))}
            for nota in complemento.get("notas_por_periodo", []) if nota["desde"] <= int(periodo) <= nota["hasta"]]


def firma_comparabilidad(fila):
    """Compara significados; dos citas o intervalos distintos pueden describir lo mismo."""
    return tuple(sorted({(n["campo"], n["valor"]) for n in fila.get("contexto_comparabilidad", [])}))


def texto_notas_periodo(complemento):
    lineas = []
    for nota in complemento.get("notas_por_periodo", []):
        refs = [p["registro_id"] for p in complemento.get("procedencia_unidad", []) if p.get("evidencia_id") in nota["evidencia_ids"]]
        lineas.append(f"Nota revisada, solo {nota['desde']}–{nota['hasta']}: {nota['descripcion']} "
                      f"Campo {nota['campo']}: {nota['valor']}. Referencias: " + ", ".join(f"[{r}]" for r in dict.fromkeys(refs)) + ".")
    return lineas


def texto_complemento(complemento):
    lineas = []
    if complemento.get("nombre_original"):
        lugar = f"página {complemento['pagina']}" if complemento.get("pagina") else complemento.get("ubicacion_definicion", "ubicación documentada")
        lineas.extend([f"Definición documental complementaria [{complemento['registro_id']}], {lugar}:",
                      complemento["nombre_original"], f"Documento: {complemento['url_definicion']}.",
                      f"SHA-256 del documento: {complemento['sha256_definicion']}."])
    if complemento.get("cita_literal"):
        lineas.append(f"Unidad documentada en {complemento['campo_cita']}: {complemento['cita_literal']}")
    if complemento.get("tipo_medida"):
        lineas.append(f"Tipo de medida: {complemento['tipo_medida']}.")
    if complemento.get("agregacion_original"):
        lineas.append(f"Agregación publicada: {complemento['agregacion_original']}; ámbito: {complemento['descripcion_ambito_original']}.")
    if complemento.get("nota_metodologica"):
        lineas.append(f"Nota original [{complemento['referencia_nota']}]: {complemento['nota_metodologica']}")
    if complemento.get("advertencia_interpretacion"):
        lineas.append(f"Advertencia de la aplicación: {complemento['advertencia_interpretacion']}")
    lineas.extend(texto_notas_periodo(complemento))
    for pais, notas in sorted(complemento.get("notas_por_territorio", {}).items()):
        lineas.append("Notas documentadas solo para el país " + pais + ":")
        lineas.extend(texto_notas_periodo({"notas_por_periodo": notas, "procedencia_unidad": complemento.get("procedencia_unidad", [])}))
    if complemento.get("procedencia_unidad"):
        if complemento.get("territorio_codigo"):
            lineas.append(f"Unidad revisada para {complemento['territorio_nombre']} ({complemento['territorio_codigo']}): {complemento['unidad']}. Factor de escala descriptivo: {complemento['factor_escala']}; no se aplica al valor publicado.")
        else:
            lineas.append(f"Unidad revisada: {complemento['unidad']}.")
        for p in complemento["procedencia_unidad"]:
            lugar = f"página PDF {p['pagina']}" if p.get("pagina") else p["ubicacion"]
            etiqueta = "Evidencia territorial" if p.get("pagina") else "Evidencia de la unidad"
            lineas.append(f"{etiqueta} [{p['registro_id']}], {lugar}: {p['cita_literal']} Documento: {p['url']}; SHA-256: {p['sha256']}.")
    if complemento.get("unidades_por_territorio"):
        lineas.append("Hay notas de codificación por país; no se extienden a otros países o periodos." if complemento.get("tipo_medida") == "binaria" else "La unidad depende del país. Las siguientes variantes se han revisado; los demás países conservan su estado de revisión. No existe una unidad monetaria común para toda esta ficha.")
        for codigo, variante in sorted(complemento["unidades_por_territorio"].items()):
            refs = ", ".join(f"[{r}]" for r in referencias_complemento(variante))
            lineas.append(f"{variante['territorio_nombre']} ({codigo}): {variante['unidad']}. {variante['advertencia_interpretacion']} Referencias de la unidad: {refs}.")
            lineas.extend(texto_notas_periodo(variante))
    for campo, detalle in complemento.get("dimensiones", {}).items():
        lineas.append(f"{campo}: {detalle['codigo']} = {detalle['etiqueta']} [{detalle['referencia']}]; diccionario: {detalle['url']}.")
    if complemento.get("etiquetas_dimensiones"):
        for campo, etiquetas in complemento["etiquetas_dimensiones"].items():
            lineas.append(f"Etiquetas oficiales de {campo}: " + "; ".join(f"{k} = {v}" for k, v in etiquetas.items()) + ".")
        for campo, p in complemento["procedencia_diccionarios"].items():
            lineas.append(f"Diccionario [{p['referencia']}]: {p['url']}; SHA-256: {p['sha256']}.")
    return lineas


def renderizar_resultado(resultado):
    """Describe solo lo recuperado por código; nunca estima ni completa cifras ausentes."""
    serie, fuente = resultado["serie"], resultado["fuente"]
    unidad = serie.get("unidad") or "no asociada; requiere revisión antes de interpretar el número"
    etiqueta_unidad = 'Unidad documentada' if serie.get('metadatos_complementarios',{}).get('etiqueta_original') else 'Unidad publicada'
    lineas = ["EVIDENCIA DE UNA CONSULTA CUANTITATIVA", "",
              f"Indicador: {_nombre(serie.get('indicador_nombre'), serie.get('indicador_codigo'))}.",
              f"Territorio: {_nombre(serie.get('territorio_nombre'), serie.get('territorio_codigo'))}.",
              f"Fuente: {fuente.get('titulo') or fuente.get('fuente_id')}; institución: {fuente.get('institucion') or 'no indicada'}.",
              f"Frecuencia: {frecuencia_texto(serie.get('frecuencia'))}.", f"{etiqueta_unidad}: {unidad}.",
              f"Año base explícito: {serie.get('anio_base') or 'no indicado en el campo de base; consultar definición y notas'}.",
              f"Rango solicitado: {resultado['desde']} a {resultado['hasta']}."]
    for campo, etiqueta in (("sexo", "Sexo"), ("edad", "Edad"), ("fuente_estadistica", "Fuente estadística interna")):
        if serie.get(campo):
            lineas.append(f"{etiqueta}: {serie[campo]}.")
    lineas.extend(texto_complemento(serie.get("metadatos_complementarios", {})))
    complemento = serie.get("metadatos_complementarios", {})
    if complemento.get("calculo_cambio_permitido") is False:
        motivo = complemento.get("motivo_restriccion_cambio") or "la escala es ordinal; no se interpreta ni calcula automáticamente un crecimiento porcentual macroeconómico de estas puntuaciones."
        lineas.append("Restricción de la aplicación: " + motivo)
    if complemento.get("agregacion_original"):
        lineas.append("Interpretación matemática de etiquetas (aplicación, no transcripción del proveedor): la mediana corresponde al centro de los valores ordenados; si hay un número par, se promedian los dos valores centrales. La media simple asigna el mismo peso a cada valor. La media ponderada por PIB utiliza pesos basados en el PIB. Estas definiciones no generan un agregado nuevo: se conserva la agregación publicada de la serie seleccionada.")
    lineas.extend(["", "Resultados por periodo (separador decimal de lectura: coma):"])
    for fila in resultado["resultados"]:
        estado, periodo = fila["estado_resultado"], fila["periodo"]
        if estado == "disponible":
            valor = fila["valor"].replace(".", ",")
            texto = f"{periodo}: {valor}; unidad: {unidad}."
            if not serie.get("unidad"):
                texto += " Es un número original con unidad pendiente, no evidencia cuantitativa completa."
        elif estado == "dato_ausente":
            texto = f"{periodo}: el proveedor registra un dato ausente; no equivale a cero."
        elif estado == "pendiente_revision":
            texto = f"{periodo}: registro pendiente de revisión; no se presenta una cifra como disponible."
        else:
            texto = f"{periodo}: no hay registro para esta selección en el corpus."
        if fila.get("base_poblacional"):
            texto += f" Base poblacional: {fila['base_poblacional']}."
        if fila.get("banderas"):
            texto += f" Banderas originales: {fila['banderas']}."
        if fila.get("registro_id"):
            texto += f" Referencia: [{fila['registro_id']}]."
        if fila.get("ubicacion"):
            texto += f" Ubicación: {fila['ubicacion']}."
        if fila.get("notas_registro"):
            texto += f" Notas del registro: {fila['notas_registro']}"
        for nota in fila.get("contexto_comparabilidad", []):
            texto += f" Nota aplicable al periodo ({nota['campo']} = {nota['valor']}): {nota['descripcion']} Referencias: " + ", ".join(f"[{r}]" for r in nota["referencias"]) + "."
        lineas.append(texto)
    definicion = resultado.get("definicion_indicador")
    if serie.get("texto"):
        lineas.extend(["", f"Dimensiones y metadatos originales de la serie [{serie.get('registro_id')}]:", serie["texto"]])
    if definicion:
        lineas.extend(["", f"Definición original del proveedor [{definicion['registro_id']}]:", definicion.get("texto") or ""])
    for nota in resultado.get("notas_metodologicas", []):
        lineas.extend(["", f"Nota metodológica original [{nota['registro_id']}]:", nota.get("texto") or ""])
    lineas.extend(["", f"Definición de la selección: [{serie.get('registro_id') or 'sin referencia'}].",
                   f"URL de procedencia: {fuente.get('url_origen') or 'no indicada'}.",
                   f"Fecha de descarga: {fuente.get('fecha_descarga') or 'no indicada'}."])
    if fuente.get("sha256_origen"):
        lineas.append(f"SHA-256 del original: {fuente['sha256_origen']}.")
    if resultado.get("advertencias"):
        lineas.extend(["", "Límites y advertencias:", *[f"- {a}" for a in resultado["advertencias"]]])
    return "\n".join(lineas) + "\n"


def renderizar_ficha(ficha):
    cobertura = ficha["cobertura"]
    lineas = [f"FICHA DE INDICADOR [{ficha['ficha_id']}]",
              f"Fuente: {ficha['titulo_fuente']} ({ficha['fuente_id']}).",
              f"Indicador: {', '.join(ficha['nombres_originales']) or 'nombre no asociado'}; código: {ficha['indicador_codigo']}.",
              f"Unidad: {ficha['unidad'] or 'no asociada; requiere consultar la metodología'}.",
              f"Frecuencia: {frecuencia_texto(ficha['frecuencia'])}.",
              f"Año base explícito: {ficha['anio_base'] or 'no indicado en este campo'}.",
              f"Estado de cobertura: {ficha['estado_cobertura']}.",
              f"Agrupa {ficha['cantidad_series_catalogadas']} variantes de serie, no una selección homogénea ya resuelta."]
    if cobertura.get("registros_numericos"):
        lineas.append(f"Hay {cobertura['registros_numericos']} registros numéricos entre los años {cobertura['anio_min']} y {cobertura['anio_max']} en conjunto.")
        lineas.append(f"Registros señalados o con estado distinto del admitido: {cobertura['registros_revision']}.")
        lineas.append("El intervalo global no acredita datos continuos para cada territorio o clasificación.")
    elif cobertura.get("registros_categoricos"):
        lineas.append(f"Contiene {cobertura['registros_categoricos']} registros categóricos; no es una magnitud numérica.")
    else:
        lineas.append("La ficha está catalogada, pero no tiene observaciones numéricas en esta base; no respalda una cifra.")
    territorios = [_nombre(t["nombre"], t["codigo"]) for t in ficha["territorios"]]
    lineas.append("Territorios y ámbitos catalogados, incluidos agregados cuando corresponda: " + "; ".join(territorios) + ".")
    for campo, valores in ficha["clasificaciones"].items():
        if valores:
            lineas.append(f"Valores originales de {campo}: " + "; ".join(valores) + ".")
    for campo, valores in ficha.get("dimensiones_originales", {}).items():
        lineas.append(f"Dimensión original {campo}: " + "; ".join(valores) + ".")
    lineas.append("Filtros para una consulta concreta: " + ", ".join(ficha["filtros_a_concretar"]) + ".")
    lineas.append("Las cifras se recuperan mediante una consulta reproducible sobre una definición concreta. Esta descripción sirve para localizar datos.")
    for definicion in ficha["definiciones_originales"]:
        lineas.extend([f"Metadatos originales [{definicion['registro_id']}]:", definicion["texto"]])
    lineas.extend(texto_complemento(ficha.get("metadatos_complementarios", {})))
    for nota in ficha["notas_catalogo"]:
        lineas.append("Nota original: " + nota)
    lineas.append(f"URL de procedencia: {ficha['url_origen']}.")
    return "\n".join(lineas) + "\n"
