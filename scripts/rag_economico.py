"""Orquesta interpretación, corpus local, consultas reproducibles y redacción con citas."""

import json
import re
import unicodedata
from contextlib import closing
from datetime import date
from decimal import Decimal
from openai import APIStatusError

try:
    from .base_series import conectar_lectura
    from .busqueda_semantica import Buscador, entrada_pregunta, vector_pregunta
    from .consulta_series import consultar_serie, calcular_cambio, ordinal, ErrorConsulta
    from .texto_series import firma_comparabilidad
    from .contratos_rag import Interpretacion, Redaccion, Afirmacion, Cita, SeleccionEvidencias
    from .contexto_rag import empaquetar, indice_vecinos, medir_tokens, TOKENS_ENTRADA, BYTES_ENTRADA
    from .embeddings_piloto import Cache
    from .llm_rag import canonico, digest,llamar_con_salida_completa,SalidaTruncada
    from .vectores_completos import bloquear, RUTA_CACHE, RAIZ, PROCESADOS
    from .seleccion_datos import opciones_territorio, paises_pedidos, etiquetas_ficha, cobertura_para_plan,filtrar_fichas
    from .etiquetas_inflacion import normalizar_ficha
    from .series_derivadas import ficha_pib_mpd,consultar_pib_mpd,crecimiento_medio,ID_PIB
    from .recuperacion_aspectos import consultas_validas,intercalar_aspectos,fuentes_por_tema,paquete_seleccion,validar_seleccion
    from .catalogo_conceptos import candidatas_conceptuales,evolucion_por_habitante
    from .comparar_consultas import comparar as comparar_territorios
    from .calculos_usuario import resolver as calcular_enunciado
    from .geografia_pasajes import validar_ambito
except ImportError:
    from base_series import conectar_lectura
    from busqueda_semantica import Buscador, entrada_pregunta, vector_pregunta
    from consulta_series import consultar_serie, calcular_cambio, ordinal, ErrorConsulta
    from texto_series import firma_comparabilidad
    from contratos_rag import Interpretacion, Redaccion, Afirmacion, Cita, SeleccionEvidencias
    from contexto_rag import empaquetar, indice_vecinos, medir_tokens, TOKENS_ENTRADA, BYTES_ENTRADA
    from embeddings_piloto import Cache
    from llm_rag import canonico, digest,llamar_con_salida_completa,SalidaTruncada
    from vectores_completos import bloquear, RUTA_CACHE, RAIZ, PROCESADOS
    from seleccion_datos import opciones_territorio, paises_pedidos, etiquetas_ficha, cobertura_para_plan,filtrar_fichas
    from etiquetas_inflacion import normalizar_ficha
    from series_derivadas import ficha_pib_mpd,consultar_pib_mpd,crecimiento_medio,ID_PIB
    from recuperacion_aspectos import consultas_validas,intercalar_aspectos,fuentes_por_tema,paquete_seleccion,validar_seleccion
    from catalogo_conceptos import candidatas_conceptuales,evolucion_por_habitante
    from comparar_consultas import comparar as comparar_territorios
    from calculos_usuario import resolver as calcular_enunciado
    from geografia_pasajes import validar_ambito

ABSTENCION = "No dispongo de evidencia suficiente para responder"
PATRON_NUMERO = r"(?<!\w)[+\-−]?\d+(?:[.,]\d+)*(?:[eE][+\-]?\d+)?(?!\w)"


def numeros_literales(texto):
    return [m.group().replace(",", ".").replace("−", "-") for m in re.finditer(PATRON_NUMERO, texto)]


def texto_sin_decadas_respaldadas(texto, citas):
    """Reconoce 1980s como década de 1980, nunca como el año exacto 1980."""
    decadas = {m.group(1) for cita in citas for m in re.finditer(
        r"(?<!\w)((?:19|20)\d0)(?:['’]?s)(?!\w)", cita, re.I)}
    patron = r"\b(?:d[eé]cada(?:\s+de)?|a[nñ]os)\s+((?:19|20)\d0)\b"
    def quitar(m):
        if m.group(1) not in decadas or int(m.group(1)) > date.today().year:
            return m.group()
        a = m.start(1) - m.start()
        return m.group()[:a] + ' ' * len(m.group(1)) + m.group()[a+len(m.group(1)):]
    return re.sub(patron, quitar, texto, flags=re.I)


class SinEvidenciaNumerica(ErrorConsulta):
    pass


def normalizar(texto):
    return " ".join("".join(c for c in unicodedata.normalize("NFKD", texto.casefold()) if not unicodedata.combining(c)).split())


def restriccion_cambio_solicitada(pregunta, complemento):
    if complemento.get("calculo_cambio_permitido") is not False:
        return None
    if complemento.get("tipo_medida") in {"tasa_rendimiento", "instrumento"}:
        patron = r"crecimiento|variacion\s+(?:relativa|porcentual)|cambio\s+(?:relativo|porcentual)|(?:calcula|calcular|expresa)\b.{0,60}\bporcent"
    else:
        patron = r"crecimiento|variacion|cambio\s+(?:relativo|porcentual)|(?:calcula|calcular|expresa)\b.{0,60}\bporcent" if complemento.get("tipo_medida") == "binaria" else r"crecimiento|variacion|cambio|porcent"
    if re.search(patron, normalizar(pregunta)):
        return complemento.get("motivo_restriccion_cambio") or "La escala ordinal publicada no admite un crecimiento porcentual macroeconómico automático; se muestran las puntuaciones originales."
    return None


def metadatos_documentales_explicitos(pregunta, candidatas):
    """Recupera notas revisadas cuando se nombran el código y su país; no genera cifras."""
    consulta = normalizar(pregunta)
    resultado, vistos = [], set()
    for ficha in candidatas.values():
        if ficha["fuente_id"] != "JST_R6":
            continue
        indicador = ficha["indicador_codigo"]
        if not re.search(r"(?<!\w)" + re.escape(normalizar(indicador)) + r"(?!\w)", consulta):
            continue
        for codigo, variante in ficha.get("metadatos_complementarios", {}).get("unidades_por_territorio", {}).items():
            nombres = [codigo, variante["territorio_nombre"], *[t["nombre"] for t in ficha["territorios"] if t["codigo"] == codigo]]
            if not any(n and re.search(r"(?<!\w)" + re.escape(normalizar(n)) + r"(?!\w)", consulta) for n in nombres):
                continue
            clave = ficha["fuente_id"], indicador, codigo
            if clave in vistos:
                continue
            vistos.add(clave)
            referencias, citas = [], []
            for p in variante.get("procedencia_unidad", []):
                if not p.get("pagina"):
                    continue
                citas.append(f"Cita publicada [{p['registro_id']}], página PDF {p['pagina']}: {p['cita_literal']}")
                referencias.append({"fuente_id": "JST_METODOLOGIA", "titulo": "JST R6, nota territorial revisada",
                    "url_origen": p["url"], "registro_id": p["registro_id"], "sha256_origen": p["sha256"],
                    "ubicacion": f"página PDF {p['pagina']}; nota de {indicador} para {variante['territorio_nombre']}",
                    "territorio_codigo": codigo, "tipo_procedencia": "metadato_territorial_revisado"})
            if citas:
                texto = (f"METADATOS DOCUMENTALES REVISADOS\nContexto identificado por la aplicación: {indicador}, {variante['territorio_nombre']} ({codigo}).\n"
                         + "\n".join(citas) + "\nNota de alcance e interpretación de la aplicación: " + variante["advertencia_interpretacion"])
                nota = {"tipo": "documental", "texto": texto, "referencias": referencias}
                if ficha["metadatos_complementarios"].get("tipo_medida") == "binaria":
                    nota.update(tipo="definicion_categorica", codigos_clasificacion=sorted({n for p in variante["procedencia_unidad"]
                        for n in re.findall(r"\b[0-6]\b", p["cita_literal"])}))
                resultado.append(nota)
    return resultado


def ocultar_codigos_clasificacion(texto, permitidos):
    """Excluye solo códigos etiquetados; conserva porcentajes, decimales y demás cifras."""
    fin_numero = r"(?!\d|[.,]\d|\s*%)"
    numero = r"[0-6]" + fin_numero
    patron = r"(?<!\w)(?:c[oó]digos?|categor[ií]as?|peg(?:_strict)?)`?\s*(?:(?:=|vale|es)\s*)?" + numero + r"(?:\s*(?:a|al|hasta|y|o|[-–])\s*" + numero + r")?"

    def sustituir(m):
        valores = re.findall(r"\d+", m.group())
        if all(v in permitidos for v in valores):
            return re.sub(r"\d", " ", m.group())
        return m.group()

    return re.sub(patron, sustituir, texto, flags=re.IGNORECASE)


def texto_citable(texto):
    return " ".join(unicodedata.normalize("NFKC", texto).replace("\xad", "").replace("\x02", "").split())


def numeros_no_calendario(texto):
    meses = ("enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre|"
             "january|february|march|april|may|june|july|august|september|october|november|december")
    fechas = [m.span() for m in re.finditer(
        rf"\b(?:[1-9]|[12]\d|3[01]) (?:de )?(?:{meses})(?: de|,)? (?:19|20)\d{{2}}\b|"
        rf"\b(?:{meses}) (?:[1-9]|[12]\d|3[01])(?:,)? (?:19|20)\d{{2}}\b", texto, re.I)]
    cuantitativos = []
    for m in re.finditer(PATRON_NUMERO, texto):
        if any(a <= m.start() and m.end() <= b for a,b in fechas):
            continue
        es_anio = bool(re.fullmatch(r"\d{4}", m.group()) and 1900 <= int(m.group()) <= date.today().year)
        unidad = re.match(r"\s*(?:%|€|\$|por ciento|millones?\b|miles?\b|usd\b|euros?\b|dolares?\b|puntos?\b)", normalizar(texto[m.end():]))
        if not es_anio or unidad:
            cuantitativos.append(m.group().replace(",", ".").replace("−", "-"))
    return cuantitativos


GRUPOS_TERRITORIO = [
    {"espana", "spain", "es", "esp", "total nacional"}, {"francia", "france", "fr", "fra"},
    {"alemania", "germany", "de", "deu"}, {"italia", "italy", "it", "ita"},
    {"estados unidos", "united states", "usa", "us"}, {"reino unido", "united kingdom", "uk", "gbr"},
    {"japon", "japan", "jp", "jpn"}, {"china", "chn", "cn"}, {"brasil", "brazil", "bra", "br"},
    {"mundo", "mundial", "world", "wld"}, {"zona euro", "euro area", "emu", "ea19", "ea20", "ea21"},
    {"union europea", "european union", "euu", "eu27_2020", "eu28"},
]


def resolver_territorio(territorio, ficha):
    buscado = normalizar(territorio)
    complemento = ficha.get("metadatos_complementarios", {})
    ambito = complemento.get("codigo_ambito_en_identificador")
    if ficha.get("fuente_id") == "WB_INFLACION" and ambito and all(not t["codigo"] and not t["nombre"] for t in ficha["territorios"]):
        grupos = {
            "GLOBAL": {"global","mundo","mundial","world"},
            "AE": {"ae","economias avanzadas","paises avanzados","advanced economies","advanced-economy"},
            "EMDE": {"emde","economias emergentes y en desarrollo","emerging market and developing economies"},
            "EAP": {"eap","asia oriental y pacifico","asia oriental y el pacifico","east asia and pacific"},
            "ECA": {"eca","europa y asia central","europe and central asia"},
            "LAC": {"lac","america latina y el caribe","latin america and the caribbean"},
            "MNA": {"mna","oriente medio y norte de africa","middle east and north africa"},
            "SAR": {"sar","asia meridional","south asia"},
            "SSA": {"ssa","africa subsahariana","sub-saharan africa"},
        }
        if buscado not in grupos.get(ambito,set()):
            raise ErrorConsulta("El agregado publicado no corresponde al territorio solicitado; concreta el grupo de países.")
        # La fila original no tiene dimensión territorial. El ámbito se conserva
        # como metadato del indicador, sin inventar un código geográfico en SQL.
        return {"territorio_nombre":""}
    opciones, pais_conocido = opciones_territorio(territorio)
    ruta_paises = RAIZ / "data/paises_es.json"
    if ruta_paises.exists():
        for pais in json.loads(ruta_paises.read_text(encoding="utf-8"))["paises"]:
            nombres = {normalizar(pais[k]) for k in ("nombre_es","codigo_2","codigo_3")}
            nombres.update(normalizar(s) for s in pais.get("alias_aplicacion", []))
            if buscado in nombres:
                opciones |= nombres
                pais_conocido = True
    for grupo in GRUPOS_TERRITORIO:
        if buscado in grupo:
            opciones |= grupo
    encontrados = {(t["codigo"], t["nombre"]) for t in ficha["territorios"]
                   if normalizar(t["codigo"]) in opciones or normalizar(t["nombre"]) in opciones}
    if not encontrados and pais_conocido:
        raise SinEvidenciaNumerica("La fuente y definición seleccionadas no cubren el país solicitado; no se sustituye por otro país.")
    if len(encontrados) != 1:
        raise ErrorConsulta("Necesito concretar el territorio o la composición del agregado geográfico.")
    codigo, nombre = next(iter(encontrados))
    return {"territorio_codigo": codigo} if codigo else {"territorio_nombre": nombre}


def resumir_serie(resultado):
    filas = resultado["resultados"]
    if (not filas or not resultado["serie"]["unidad"] or any(r["estado_resultado"] != "disponible" for r in filas)
            or resultado["serie"].get("metadatos_complementarios", {}).get("calculo_cambio_permitido") is False
            or len({r["base_poblacional"] for r in filas}) != 1
            or len({firma_comparabilidad(r) for r in filas}) != 1
            or resultado["serie"].get("metadatos_complementarios", {}).get("unidad") == "indicador binario (0/1)"):
        return None
    valores = [Decimal(r["valor"]) for r in filas]
    resumen = {"metodo": "Comparación Decimal de todas las observaciones solicitadas de una única definición; no agrega países ni armoniza metodologías."}
    for campo, valor in (("minimo", min(valores)), ("maximo", max(valores))):
        extremos = [r for r in filas if Decimal(r["valor"]) == valor]
        resumen[campo] = {"valor": extremos[0]["valor"], "periodos": [r["periodo"] for r in extremos],
                          "referencias": [r["registro_id"] for r in extremos]}
    estadisticas = crecimiento_medio(resultado)
    if estadisticas:
        resumen['crecimiento_anual'] = estadisticas
    return resumen


def contexto_intencion(pregunta, historial):
    anaforica = bool(re.match(r"^(y|and|tambien|lo mismo|comparalo|en ese|en esa)\b", normalizar(pregunta).lstrip("¿?¡! ")))
    if historial and (anaforica or len(pregunta.split()) <= 3):
        return "\n".join(h["pregunta"] for h in historial[-3:]) + "\nSeguimiento: " + pregunta
    return pregunta


def pregunta_sobre_creacion(pregunta, historial):
    texto = normalizar(contexto_intencion(pregunta, historial))
    return bool(re.search(r'\b(?:creo|crear|creacion|cread[oa]s?|fundo|fundar|fundacion|fundad[oa]s?|created|founded|established|establishment)\b', texto))


def aclaracion_necesaria(pregunta, historial, plan, candidatas):
    texto = normalizar(contexto_intencion(pregunta, historial))
    if (re.search(r'\b(paro|desempleo|unemployment)\b',texto) and re.search(r'evoluc|tasa|porcent|cuanto|cual fue',texto)
            and re.search(r'\beuropa(?: occidental)?\b',texto) and not re.search(r'union europea|zona (?:del )?euro|cualitativ|sin cifras',texto)
            and not paises_pedidos(contexto_intencion(pregunta,historial))):
        un_anio=len(set(re.findall(r'\b(?:19|20)\d{2}\b',texto)))==1 and 'decada' not in texto
        temporal=' Para describir la evolución, concreta también el intervalo o la frecuencia dentro de ese año.' if un_anio else ''
        if plan.ruta=='aclaracion' and plan.aclaracion:return plan.aclaracion+temporal
        return '¿Qué países incluyes en Europa o Europa Occidental? ¿Quieres un agregado publicado o comparar países, y con qué definición o fuente de desempleo?'+temporal
    anios = [int(a) for a in re.findall(r'\b(?:19|20)\d{2}\b', texto)]
    aviso = (" El intervalo incluye la reunificación alemana: antes de calcular hay que comprobar si el ámbito territorial y la serie son comparables."
             if 'alemania' in texto and re.search(r'\b(pib|gdp)\b', texto)
             and any(a < 1990 for a in anios) and any(a >= 1990 for a in anios) else '')
    if plan.ruta == 'aclaracion' and aviso:
        return (plan.aclaracion or 'Concreta la definición de PIB que quieres comparar.') + aviso
    if plan.ruta not in {"numerica", "mixta"}:
        return None
    if not re.search(r"\b(pib|gdp|producto interior bruto|producto interno bruto)\b", texto):
        return None
    seleccionadas = [candidatas[s.ficha_id] for s in plan.consultas if s.ficha_id in candidatas]
    if seleccionadas:
        def es_medida_pib(f):
            codigo = f.get("indicador_codigo", "").lower()
            nombres = normalizar(" ".join(f.get("nombres_originales", [])))
            return (codigo.startswith(("ny.gdp.mktp", "ny.gdp.pcap")) or codigo in {"b1gq","gdp","gdppc","rgdpmad","rgdpbarro"}
                    or bool(re.match(r"(?:gdp|gross domestic product|producto interior bruto|producto interno bruto)\b",nombres)))
        if not any(es_medida_pib(f) for f in seleccionadas):
            return None  # «Media ponderada por PIB» no convierte una pregunta de inflación en una de PIB.
    if re.search(r"\b(nominal|real|corrientes|constantes|crecimiento|growth|deflactor|deuda|deficit)\b", texto):
        return None
    if "maddison" in texto and re.search(r"habitante|capita", texto):
        return None  # Fuente explícita con su definición de PIB real por habitante.
    pib_seleccionado=[f for f in seleccionadas if es_medida_pib(f)] if seleccionadas else []
    if evolucion_por_habitante(texto) and pib_seleccionado and all(f['fuente_id']=='MPD_2023' and f['indicador_codigo']=='gdppc' for f in pib_seleccionado):
        return None  # Convención histórica declarada en el resultado, no definición oculta.
    if any((f := candidatas.get(s.ficha_id)) and f["fuente_id"] == "WB_WDI"
           and f["indicador_codigo"].lower() in texto for s in plan.consultas):
        return None  # El código WDI explícito identifica una medida concreta.
    if re.search(r"habitante|capita",texto):
        return "Has pedido PIB por habitante. ¿Quieres precios corrientes o constantes, y qué moneda o base prefieres? Puedo usar la definición documentada de Maddison si quieres una comparación histórica en PPA."
    return "¿Quieres comparar el PIB nominal o el real, total o por habitante, y en qué moneda o base?"+aviso


def fuentes_explicitas(pregunta, documentos):
    """Prioriza obras nombradas literalmente; no considera una cita a un autor como su obra."""
    def comparable(t):
        return " ".join(re.sub(r"[^a-z0-9 ]", " ", normalizar(t)).split())
    texto = " " + comparable(pregunta) + " "
    coincidencias = {}
    for d in documentos.values():
        if d["tipo"] != "documental":
            continue
        titulo = d["titulo"].split("—",1)[0].split(" - ",1)[0].split(":",1)[0]
        clave = comparable(titulo)
        if len(clave.split()) < 4 or len(clave) < 20 or " " + clave + " " not in texto:
            continue
        for ref in d["referencias"]:
            coincidencias[ref["fuente_id"]] = max(coincidencias.get(ref["fuente_id"],0),len(clave))
    return [fid for fid in sorted(coincidencias,key=lambda f:(-coincidencias[f],f))[:4]]


def candidatos_diversos(rankings, documentos, tipo, maximo):
    elegidos, vistos = [], set()
    for posicion in range(max(len(rankings["semantica"]), len(rankings["hibrida"]))):
        for metodo in ("hibrida", "semantica"):
            if posicion >= len(rankings[metodo]):
                continue
            r = rankings[metodo][posicion]
            did = r["documento_id"]
            if did not in vistos and documentos[did]["tipo"] == tipo:
                vistos.add(did)
                elegidos.append(r)
                if len(elegidos) == maximo:
                    return elegidos
    return elegidos


def validar_redaccion(redaccion, evidencias, cuantitativa=False, pregunta=''):
    indice = {e["evidencia_id"]: e for e in evidencias}
    if redaccion.estado in {"sin_evidencia", "aclaracion"}:
        if redaccion.afirmaciones:
            raise ValueError("Una abstención o aclaración no puede incluir afirmaciones sin resolver.")
        if redaccion.estado == "aclaracion" and not redaccion.pregunta_aclaracion.strip():
            raise ValueError("Falta la pregunta de aclaración.")
        return
    if not redaccion.afirmaciones:
        raise ValueError("Una respuesta afirmativa requiere afirmaciones citadas.")
    if redaccion.estado == "parcial" and not redaccion.faltante.strip():
        raise ValueError("Una respuesta parcial debe delimitar lo que falta.")
    for afirmacion in redaccion.afirmaciones:
        textos, tipos, textos_sql, codigos_citados = [], set(), [], set()
        for cita in afirmacion.citas:
            e = indice.get(cita.evidencia_id)
            if e is None or texto_citable(cita.cita_literal) not in texto_citable(e["texto"]):
                raise ValueError("Cita desconocida o fragmento literal no presente en su evidencia.")
            if pregunta:validar_ambito(pregunta,afirmacion.texto,e)
            textos.append(cita.cita_literal)
            tipos.add(e["tipo"])
            if e["tipo"] in {"dato_sql", "calculo_sql"} or (e['tipo']=='calculo_usuario' and e.get('origen')=='datos_aportados_por_usuario'):
                textos_sql.append(cita.cita_literal)
            if e["tipo"] == "definicion_categorica":
                codigos_citados.update(n for n in numeros_literales(cita.cita_literal) if n in e["codigos_clasificacion"])
        numeros = numeros_literales(texto_sin_decadas_respaldadas(afirmacion.texto, textos))
        presentes = set(numeros_literales(" ".join(textos)))
        if any(n not in presentes for n in numeros):
            raise ValueError("La afirmación introduce una cifra o fecha ausente de sus citas literales.")
        # La excepción de códigos no acredita una observación fechada, aunque el
        # año también figure en el alcance temporal de la definición.
        tiene_anio = bool(re.search(r"(?<!\d)\d{4}(?!\d)", afirmacion.texto))
        texto_estadistico = ocultar_codigos_clasificacion(afirmacion.texto, codigos_citados) if not cuantitativa and not tiene_anio else afirmacion.texto
        cuantitativos = numeros_no_calendario(texto_estadistico)
        presentes_sql = set(numeros_literales(" ".join(textos_sql)))
        if any(n not in presentes_sql for n in cuantitativos):
            raise ValueError("Una cifra cuantitativa requiere evidencia SQL, no solo un pasaje documental.")


def renderizar(redaccion, evidencias, consultas, limites=None):
    indice = {e["evidencia_id"]: e for e in evidencias}
    lineas, usados = [], []
    if redaccion.estado == "sin_evidencia":
        lineas.append(ABSTENCION + ".")
        motivos = [m for m in [redaccion.faltante, *(limites or [])] if m]
        if motivos:
            lineas.append("Motivo: " + " ".join(dict.fromkeys(motivos)))
    elif redaccion.estado == "aclaracion":
        lineas.append(redaccion.pregunta_aclaracion)
    else:
        if redaccion.estado == "parcial":
            lineas.append(redaccion.faltante.strip())
        for a in redaccion.afirmaciones:
            ids = list(dict.fromkeys(c.evidencia_id for c in a.citas))
            usados.extend(ids)
            lineas.append(a.texto + " " + " ".join(f"[{i}]" for i in ids))
    for q in consultas:
        r = q["resultado"]
        serie = r["serie"]
        lineas.extend([f"{serie['indicador_nombre'] or serie['indicador_codigo']} — {serie['territorio_nombre'] or serie['territorio_codigo']}.",
                      f"Fuente: {r['fuente']['titulo']}; frecuencia: {serie['frecuencia']}; unidad: {serie['unidad'] or 'pendiente'}; base: {serie['anio_base'] or 'no indicada'}.",
                      ])
        complemento = serie.get("metadatos_complementarios", {})
        if complemento.get("procedencia_unidad"):
            referencias_unidad = {}
            for p in complemento["procedencia_unidad"]:
                titulo_unidad = p.get("titulo") or ("JST R6" if p["registro_id"].startswith("JST") else "Documentación")
                referencias_unidad[p["registro_id"]] = (f"[{titulo_unidad}, página PDF {p['pagina']}]({p['url']}#page={p['pagina']})" if p.get("pagina") else
                    f"[{p['titulo']}]({p['url']})")
            lineas.append("Documentación de la unidad: " + "; ".join(referencias_unidad.values()) + ".")
        if complemento.get("agregacion_original"):
            lineas.append(f"Ámbito y medida publicados: {complemento['descripcion_ambito_original']}; agregación: {complemento['agregacion_original']}.")
        tiene_notas = any(fila.get("contexto_comparabilidad") for fila in r["resultados"])
        tabla = ["| Periodo | Valor original | Estado | Base poblacional | Registro |" + (" Cobertura / método |" if tiene_notas else ""),
                 "| --- | ---: | --- | --- | --- |" + (" --- |" if tiene_notas else "")]
        for fila in r["resultados"]:
            notas = "; ".join(n["descripcion"] + " " + ", ".join(n["referencias"]) for n in fila.get("contexto_comparabilidad", []))
            tabla.append(f"| {fila['periodo']} | {fila['valor'].replace('.', ',') if fila['valor'] else '—'} | {fila['estado_resultado']} | {fila.get('base_poblacional') or '—'} | {fila['registro_id']} |" +
                         (" " + (notas.replace("|", "\\|").replace("\n", " ") or "Sin nota específica para este periodo; no acredita continuidad.") + " |" if tiene_notas else ""))
        lineas.append("\n".join(tabla))
        if q.get("cambio"):
            c = q["cambio"]
            lineas.append(f"Cambio entre extremos: {c['diferencia'].replace('.', ',')} {c['unidad_diferencia']}. Referencias: {', '.join(c['referencias'])}.")
        avisos = ["Nota de extracción anterior a la revisión de la unidad: " + a
                  if complemento.get("unidad") and a.startswith("Unidad original pendiente") else a
                  for a in r["advertencias"]]
        lineas.extend(["Notas de comparabilidad:", "\n".join("- " + a for a in avisos)])
    if usados:
        lineas.append("Fuentes:")
        for eid in dict.fromkeys(usados):
            e = indice[eid]
            refs = []
            for ref in e["referencias"]:
                refs.append(f"{ref.get('titulo') or ref['fuente_id']}; {ref.get('ubicacion_inicial') or ref.get('ubicacion') or 'consulta reproducible'}; {ref.get('url_origen') or ''}")
            lineas.append(f"- [{eid}] " + " / ".join(dict.fromkeys(refs)))
    return "\n\n".join(lineas)


class Rag:
    def __init__(self, modelo):
        self.modelo = modelo
        self.motor = Buscador()
        self.vecinos_documentales = indice_vecinos(self.motor.documentos)
        self.fichas = {f["ficha_id"]: normalizar_ficha(f) for f in json.loads((PROCESADOS / "catalogo_datos_textual.json").read_text(encoding="utf-8"))["fichas"]}
        derivada = ficha_pib_mpd(self.fichas.values())
        if derivada:
            self.fichas[derivada['ficha_id']] = derivada
        self.interpretar = (RAIZ / "prompts/interpretar.txt").read_text(encoding="utf-8")
        self.responder = (RAIZ / "prompts/responder.txt").read_text(encoding="utf-8")
        self.interpretar_premisas = (RAIZ / 'prompts/interpretar_premisas.txt').read_text(encoding='utf-8')
        self.responder_premisas = (RAIZ / 'prompts/responder_premisas.txt').read_text(encoding='utf-8')
        self.seleccionar = (RAIZ / 'prompts/seleccionar_evidencias.txt').read_text(encoding='utf-8')
        self.temas_fuentes=json.loads((RAIZ/'data/fuentes_seleccionadas.json').read_text(encoding='utf-8'))

    def close(self):
        self.motor.close()

    def recuperar(self, pregunta, tipos=("datos", "documental")):
        control = self.motor.control
        e = entrada_pregunta(pregunta, control["modelo"], control["dimensiones"])
        with closing(Cache(RUTA_CACHE, solo_lectura=True)) as cache:
            vector = cache.obtener(e)
        uso = {"api_utilizada_para_consulta": False, "en_cache": vector is not None}
        if vector is None:
            if not self.modelo.ejecutar_api:
                raise ValueError("La pregunta nueva requiere un vector. Usa --ejecutar-api para autorizar el consumo previsto.")
            clave = "embedding:" + e.clave
            reserva = Decimal(len(e.tokens)) * Decimal(control["precio_usd_por_millon"]) / 1000000
            if self.modelo.registro.existente(clave):
                raise RuntimeError("Falta un vector de pregunta ya pagado; revisar la caché antes de generar otro cargo.")
            self.modelo.registro.reservar(clave, "embedding_pregunta", reserva)
            try:
                vector, uso = vector_pregunta(pregunta, control, True, reserva + Decimal("0.000001"))
            except Exception as error:
                rechazada = isinstance(error, APIStatusError) and 400 <= error.status_code < 500 and error.status_code != 408
                self.modelo.registro.finalizar(clave, "rechazada" if rechazada else "ambigua", Decimal(0) if rechazada else None)
                raise
            coste = Decimal(uso.get("coste_segun_uso_reportado_usd", "0"))
            self.modelo.registro.finalizar(clave, "completada", coste, {"vector_guardado": True}, uso)
        # Cada tipo obtiene su propia ventana de candidatos; los miles de fichas de
        # datos no desplazan documentos fuera de la ventana léxica, ni al contrario.
        rankings = {tipo: self.motor.clasificar(pregunta, vector, tipo=tipo)
                    for tipo in tipos}
        fuentes = fuentes_explicitas(pregunta,self.motor.documentos)
        preferidos = []
        for fuente in fuentes:
            ranking = self.motor.clasificar(pregunta,vector,tipo="documental",fuente=fuente)
            preferidos.extend(ranking["semantica"][:2])
            preferidos.extend(ranking["hibrida"][:2])
        if 'documental' in rankings:
            rankings["documental"]["preferidos_fuente_explicita"] = preferidos
            tematicas=fuentes_por_tema(pregunta,getattr(self,'temas_fuentes',[]))
            prioridad=[]
            for fid in tematicas:
                prioridad.extend([r for r in rankings['documental']['semantica'] if any(v['fuente_id']==fid for v in self.motor.documentos[r['documento_id']]['referencias'])][:2])
            rankings['documental']['prioridad_tematica']=prioridad
            uso['fuentes_priorizadas_por_etiquetas']=tematicas
        uso["fuentes_explicitas"] = fuentes
        return rankings, uso

    def preparar(self, pregunta, historial):
        busqueda = contexto_intencion(pregunta, historial)
        rankings, uso = self.recuperar(busqueda)
        seleccion = candidatos_diversos(rankings.get("datos", rankings), self.motor.documentos, "datos", 160)
        candidatas, breves = {}, []
        recuperadas = [self.fichas[self.motor.documentos[r['documento_id']]['referencias'][0]['ficha_id']] for r in seleccion]
        conceptuales=candidatas_conceptuales(busqueda,self.fichas.values())
        vistas=set()
        elegidas=[f for f in [*conceptuales,*recuperadas] if not(f['ficha_id'] in vistas or vistas.add(f['ficha_id']))]
        pedidos = paises_pedidos(busqueda)
        elegidas = filtrar_fichas(elegidas,pedidos,busqueda)
        texto = normalizar(busqueda)
        if ID_PIB in self.fichas and re.search(r'\b(pib|gdp)\b',texto) and re.search(r'\b(real|constantes|crecimiento)\b',texto) and not re.search(r'habitante|capita|nominal|banco mundial|world bank|wdi|jst|eurostat',texto):
            elegidas.append(self.fichas[ID_PIB])
        for f in elegidas:
            candidatas[f["ficha_id"]] = f
            breves.append({"ficha_id": f["ficha_id"], "fuente_id": f["fuente_id"], "fuente": f["titulo_fuente"],
                "indicador": f["nombres_originales"] or [f.get('nombre_aplicacion',f['indicador_codigo'])], "codigo": f["indicador_codigo"], "unidad": f["unidad"],
                "frecuencia": f["frecuencia"], "anio_base": f["anio_base"], "filtros_requeridos": f["filtros_a_concretar"],
                "clasificaciones": {k: v[:12] for k, v in f["clasificaciones"].items()},
                "clasificaciones_recortadas": any(len(v) > 12 for v in f["clasificaciones"].values()),
                "ambito_agregado_original": f.get("metadatos_complementarios", {}).get("descripcion_ambito_original"),
                "agregacion_original": f.get("metadatos_complementarios", {}).get("agregacion_original"),
                **({"unidades_por_territorio": {codigo: v["unidad"] for codigo, v in
                    f["metadatos_complementarios"]["unidades_por_territorio"].items()}}
                   if f.get("metadatos_complementarios", {}).get("unidades_por_territorio") else {})})
        if pedidos:
            with closing(conectar_lectura()) as conexion:
                for breve in breves:
                    ficha = candidatas[breve["ficha_id"]]
                    breve["etiquetas_documentadas"] = etiquetas_ficha(ficha)
                    breve["cobertura_solicitada"] = cobertura_para_plan(conexion, ficha, pedidos, busqueda)
                    breve["cobertura_global"] = ficha.get("cobertura", {})
                    breve["nota_disponibilidad"] = "La cobertura solo orienta la selección. Los valores se verifican después mediante consulta SQL."
        documentos = candidatos_diversos(rankings.get("documental", rankings), self.motor.documentos, "documental", 48)
        preferidos = rankings.get("documental", rankings).get("preferidos_fuente_explicita", [])
        if preferidos:
            vistos = set()
            documentos = [r for r in [*preferidos,*documentos] if not (r["documento_id"] in vistos or vistos.add(r["documento_id"]))][:48]
        evidencias, auditoria = empaquetar(documentos, self.motor.documentos, getattr(self, "vecinos_documentales", {}))
        uso["contexto"] = auditoria
        return candidatas, breves, evidencias, uso

    def ampliar_documentos(self,pregunta,plan,documentos,uso):
        consultas=consultas_validas(pregunta,plan.busquedas_documentales)
        if not consultas or plan.ruta not in {'documental','mixta'}:return documentos
        originales=[{'documento_id':r['documento_id']} for r in uso.get('contexto',{}).get('seleccion',[])]
        grupos=[];auditoria=[]
        def recuperar_aspecto(consulta):
            rankings,consumo=self.recuperar(consulta,tipos=('documental',))
            candidatos=candidatos_diversos(rankings['documental'],self.motor.documentos,'documental',24)
            prioridad=rankings['documental'].get('prioridad_tematica',[])
            vistos=set()
            candidatos=[r for r in [*prioridad,*candidatos] if not(r['documento_id'] in vistos or vistos.add(r['documento_id']))]
            grupos.append(candidatos)
            auditoria.append({'consulta':consulta,'candidatos':[r['documento_id'] for r in candidatos[:8]],'uso_embedding':consumo,
                'advertencia':'La consulta interpreta la intención; no acredita hechos ni se incluye como evidencia.'})
        for consulta in consultas:recuperar_aspecto(consulta)
        selecciones=[];candidatos=intercalar_aspectos(originales,grupos)
        # Ajustar el contexto a la amplitud de la pregunta evita pagar por un
        # paquete máximo en una consulta puntual. La recuperación inicial y las
        # búsquedas por aspecto se conservan; no se recortan pasajes por dentro.
        sencilla = len(plan.objetivos_respuesta) <= 3
        limite_seleccion = 11000 if sencilla else 18000
        for ronda in range(2):
            paquete,mapa=paquete_seleccion(candidatos,self.motor.documentos,max_tokens=limite_seleccion)
            entrada={'pregunta':pregunta,'objetivos_respuesta':plan.objetivos_respuesta,'aspectos_interpretados':plan.busquedas_documentales,'ultima_seleccion':ronda==1,'pasajes':paquete}
            seleccion,consumo=llamar_con_salida_completa(self.modelo,'interpretacion_evidencias',self.seleccionar,entrada,SeleccionEvidencias,1600)
            ids=seleccion.documento_ids
            descartados=[i for i in ids if i not in mapa]
            validos=list(dict.fromkeys(i for i in ids if i in mapa))
            duplicados=len(ids)-len(descartados)-len(validos)
            respaldo=bool(ids and not validos)
            if respaldo:validos=[p['documento_id'] for p in paquete[:12]]
            # Nunca repara un hash por semejanza: solo acepta referencias exactas
            # al paquete presente. Duplicados y referencias desconocidas se auditan.
            verificados=validar_seleccion(validos,paquete)
            elegidos=[{'documento_id':mapa[r['documento_id']]} for r in verificados]
            selecciones.append({'ronda':ronda+1,'documentos_evaluados':len(paquete),'tokens_pasajes':medir_tokens(paquete),
                'alias_elegidos':validos,'alias_a_documentos':mapa,
                'documentos_elegidos':[r['documento_id'] for r in elegidos],
                'referencias_descartadas':descartados,'duplicados_descartados':duplicados,'seleccion_por_recuperacion_de_respaldo':respaldo,
                'aspectos_sin_respaldo':seleccion.aspectos_sin_respaldo,'uso':consumo})
            nuevas=consultas_validas(pregunta,[q for q in seleccion.busquedas_adicionales if q not in consultas])[:2]
            if ronda==1 or not nuevas:
                candidatos=elegidos;break
            for consulta in nuevas:recuperar_aspecto(consulta)
            consultas.extend(nuevas)
            candidatos=intercalar_aspectos(elegidos,grupos)
        evidencias,contexto=empaquetar(candidatos,self.motor.documentos,self.vecinos_documentales,
            max_tokens=5000 if sencilla else 9000,max_pasajes=12 if sencilla else 16)
        uso['limites_contexto_aplicados']={'tokens_seleccion':limite_seleccion,'tokens_evidencia':5000 if sencilla else 9000,
            'criterio':'Hasta tres objetivos principales; los pasajes se conservan enteros y con procedencia.'}
        uso['recuperacion_por_aspectos']=auditoria;uso['seleccion_pertinencia']=selecciones
        uso['contexto_inicial']=uso.get('contexto',{});uso['contexto']=contexto
        return evidencias

    def ejecutar_consulta(self, seleccion, candidatas):
        if seleccion.ficha_id not in candidatas:
            raise ErrorConsulta("La definición seleccionada no está entre los datos candidatos disponibles.")
        f = candidatas[seleccion.ficha_id]
        territorio = resolver_territorio(seleccion.territorio, f)
        variante = f.get("metadatos_complementarios", {}).get("unidades_por_territorio", {}).get(territorio.get("territorio_codigo"), {})
        filtros = {"frecuencia": f["frecuencia"]}
        for campo in ("unidad", "anio_base"):
            valor = variante.get(campo) or f[campo]
            if valor:
                filtros[campo] = valor
        for campo in ("sexo", "edad", "fuente_estadistica"):
            valor = getattr(seleccion, campo)
            if valor is not None:
                if valor not in f["clasificaciones"][campo]:
                    raise ErrorConsulta("La clasificación solicitada no aparece en esta definición estadística.")
                filtros[campo] = valor
        if seleccion.serie_id:
            filtros["serie_id"] = seleccion.serie_id
        a, b = ordinal(seleccion.desde, f["frecuencia"]), ordinal(seleccion.hasta, f["frecuencia"])
        if b < a or b - a >= 160 or int(seleccion.desde[:4]) < 1900:
            raise ErrorConsulta("Concreta un rango entre 1900 y la actualidad, con un máximo de 160 periodos por serie.")
        with closing(conectar_lectura()) as c:
            if f.get('operacion_derivada')=='pib_real_mpd':
                if seleccion.serie_id or any(getattr(seleccion,k) is not None for k in ('sexo','edad','fuente_estadistica')):
                    raise ErrorConsulta('La derivación predefinida no admite subseries ni clasificaciones adicionales.')
                r = consultar_pib_mpd(c,seleccion.desde,seleccion.hasta,territorio)
            else:
                r = consultar_serie(c, f["fuente_id"], f["indicador_codigo"], seleccion.desde, seleccion.hasta,
                                     **territorio, filtros=filtros)
        if not r["serie"]["unidad"]:
            raise SinEvidenciaNumerica("La unidad de esta serie sigue pendiente; no puedo interpretar su cifra de forma verificada.")
        if not any(x["estado_resultado"] == "disponible" for x in r["resultados"]):
            raise SinEvidenciaNumerica("No hay observaciones utilizables para ese territorio, definición y periodo.")
        cambio, error_cambio = None, None
        if seleccion.calcular_cambio:
            try:
                cambio = calcular_cambio(r, seleccion.desde, seleccion.hasta)
            except ErrorConsulta as error:
                error_cambio = str(error)
        return {"seleccion": seleccion.model_dump(), "resultado": r, "cambio": cambio, "resumen_calculado": resumir_serie(r), "error_cambio": error_cambio}

    def preguntar(self, pregunta, historial=None):
        if not pregunta.strip() or len(pregunta) > 4000:
            raise ValueError("La pregunta debe tener entre 1 y 4.000 caracteres.")
        historial = (historial or [])[-4:]
        ejercicio = calcular_enunciado(pregunta)
        if ejercicio:
            evidencia = {'evidencia_id':'E01','tipo':'calculo_usuario','origen':ejercicio['origen'],
                'texto':ejercicio['texto_evidencia'], 'calculo':ejercicio['calculo'],
                'referencias':[{'fuente_id':'USUARIO','titulo':'Datos del enunciado y cálculo de la aplicación',
                    'ubicacion':'pregunta actual; no es una estadística verificada','url_origen':'','pregunta_original':pregunta}]}
            redaccion = Redaccion(estado='respondida',afirmaciones=[Afirmacion(texto=ejercicio['afirmacion'],
                citas=[Cita(evidencia_id='E01',cita_literal=ejercicio['texto_evidencia'])])],faltante='',pregunta_aclaracion='')
            validar_redaccion(redaccion,[evidencia],True)
            plan = Interpretacion(ruta='numerica',consultas=[],aclaracion='',motivo='Ejercicio con datos del enunciado calculado mediante Decimal; no consulta series históricas.')
            return {'pregunta':pregunta,'estado':redaccion.estado,'respuesta':renderizar(redaccion,[evidencia],[]),
                'interpretacion':plan.model_dump(),'interpretacion_propuesta':plan.model_dump(),'redaccion':redaccion.model_dump(),
                'evidencias':[evidencia],'consultas':[],'limites':[],'historial':historial,'calculos_usuario':[ejercicio['calculo']],
                'uso_embedding':{'api_utilizada_para_consulta':False},'peticiones_llm':[],
                'uso_interpretacion':None,'uso_redaccion':None,'uso_correccion':None,'incidencias_resueltas':[],
                'presupuesto':self.modelo.registro.resumen()}
        with bloquear(RAIZ / "data/indexes/chat_rag.lock"):
            self.modelo.peticiones = []
            candidatas, breves, documentos, uso_embedding = self.preparar(pregunta, historial)
            entrada_plan = {"pregunta": pregunta, "historial": historial, "fecha_actual": date.today().isoformat(), "candidatas": breves}
            revisar_creacion = pregunta_sobre_creacion(pregunta, historial)
            instrucciones_plan = self.interpretar + (getattr(self, 'interpretar_premisas', '') if revisar_creacion else '')
            params = self.modelo.parametros("interpretacion", instrucciones_plan, entrada_plan, Interpretacion, 1600)
            # Reservar margen para redactar antes de pagar por la interpretación.
            if self.modelo.ejecutar_api:
                try:previa=self.modelo.registro.existente("chat:" + digest(params))
                except SalidaTruncada:previa=True  # El helper comprueba la ampliación; no vuelve a pagar el intento inicial.
                if not previa:self.modelo.registro.exigir(self.modelo.reserva(params) + Decimal("0.12"))
            plan, uso_plan = llamar_con_salida_completa(self.modelo,"interpretacion", instrucciones_plan, entrada_plan, Interpretacion, 1600)
            plan_propuesto = plan.model_dump()
            aclaracion = aclaracion_necesaria(pregunta, historial, plan, candidatas)
            aclaracion_parcial = None
            if aclaracion:
                if plan.ruta == 'mixta' and documentos:
                    aclaracion_parcial = aclaracion
                    plan = plan.model_copy(update={"ruta":"documental","consultas":[],"aclaracion":aclaracion,
                        "motivo":"Se conserva la parte histórica documentada; la parte numérica necesita concretar su definición."})
                else:
                    plan = plan.model_copy(update={"ruta": "aclaracion", "consultas": [], "aclaracion": aclaracion,
                        "motivo": "Hace falta concretar la definición estadística o el ámbito solicitado."})
            documentos=self.ampliar_documentos(pregunta,plan,documentos,uso_embedding)
            consultas, errores, ausencia_numerica = [], [], False
            if aclaracion_parcial:
                errores.append('Para la parte cuantitativa: '+aclaracion_parcial)
            if plan.ruta in {"documental", "sin_evidencia", "aclaracion"} and plan.consultas:
                raise ValueError("El plan incluye consultas incompatibles con su ruta.")
            if plan.ruta in {"numerica", "mixta"}:
                if not plan.consultas:
                    errores.append("Necesito concretar una definición, un territorio y un periodo antes de consultar cifras.")
                for seleccion in plan.consultas:
                    try:
                        consultas.append(self.ejecutar_consulta(seleccion, candidatas))
                    except SinEvidenciaNumerica as error:
                        errores.append(str(error))
                        ausencia_numerica = True
                    except ErrorConsulta as error:
                        errores.append(str(error))
            evidencias = documentos if plan.ruta in {"documental", "mixta"} else []
            if plan.ruta in {"documental", "mixta"} and not plan.consultas:
                notas = metadatos_documentales_explicitos(pregunta, candidatas)
                if notas:
                    evidencias = [{**e, "evidencia_id": f"E{len(documentos)+i+1:02d}"} for i, e in enumerate(notas)] + documentos
            for q in consultas:
                r = q["resultado"]
                if evolucion_por_habitante(contexto_intencion(pregunta,historial)) and r['serie']['fuente_id']=='MPD_2023' and r['serie']['indicador_codigo']=='gdppc':
                    nota='Convención explícita para la evolución histórica: PIB real por habitante de Maddison en dólares internacionales de 2011. No es PIB nominal en dólares corrientes; se usa el intervalo efectivamente disponible y no se extrapola.'
                    r['advertencias'].append(nota);r['texto_evidencia']+='\n'+nota+'\n'
                complemento = r["serie"].get("metadatos_complementarios", {})
                restriccion = restriccion_cambio_solicitada(pregunta, complemento)
                if restriccion:
                    errores.append(restriccion)
                eid = f"E{len(evidencias)+1:02d}"
                q["evidencia_id"] = eid
                evidencias.append({"evidencia_id": eid, "tipo": "calculo_sql" if r.get('es_derivada') else "dato_sql", "texto": r["texto_evidencia"],
                    "referencias": [{"fuente_id": r["fuente"]["fuente_id"], "titulo": r["fuente"]["titulo"],
                        "url_origen": r["fuente"]["url_origen"], "ubicacion": "consulta SQL parametrizada; registros en la tabla",
                        "registro_ids": list(dict.fromkeys(ref for x in r['resultados'] for ref in x.get('registros_entrada',[x['registro_id']]) if ref))}]})
                if q["cambio"]:
                    evidencias.append({"evidencia_id": f"E{len(evidencias)+1:02d}", "tipo": "calculo_sql",
                        "texto": canonico(q["cambio"]), "referencias": evidencias[-1]["referencias"]})
                if q.get("resumen_calculado"):
                    evidencias.append({"evidencia_id": f"E{len(evidencias)+1:02d}", "tipo": "calculo_sql",
                        "texto": canonico(q["resumen_calculado"]), "referencias": evidencias[-1]["referencias"]})
                if q["error_cambio"]:
                    errores.append(q["error_cambio"])
                if any(x["estado_resultado"] != "disponible" for x in r["resultados"]):
                    errores.append("La selección contiene periodos sin una observación utilizable; no equivale a cero.")
            comparacion=comparar_territorios(consultas)
            if comparacion:
                ids={q['evidencia_id'] for q in consultas}
                referencias=[ref for e in evidencias if e['evidencia_id'] in ids for ref in e['referencias']]
                evidencias.append({'evidencia_id':f'E{len(evidencias)+1:02d}','tipo':'calculo_sql','texto':canonico(comparacion),'referencias':referencias})
            errores = list(dict.fromkeys(errores))
            uso_respuesta, uso_correccion, incidencias_resueltas = None, None, []
            if plan.ruta == "sin_evidencia" or (plan.ruta == "numerica" and not consultas and ausencia_numerica):
                redaccion = Redaccion(estado="sin_evidencia", afirmaciones=[], faltante="", pregunta_aclaracion="")
            elif plan.ruta == "aclaracion" or (plan.ruta == "numerica" and not consultas):
                redaccion = Redaccion(estado="aclaracion", afirmaciones=[], faltante="",
                    pregunta_aclaracion=plan.aclaracion or "Necesito concretar la definición, el territorio o el periodo. " + " ".join(errores))
            elif not evidencias:
                redaccion = Redaccion(estado="sin_evidencia", afirmaciones=[], faltante="", pregunta_aclaracion="")
            else:
                entrada = {"pregunta": pregunta, "historial": historial, "ruta": plan.ruta,
                           "objetivos_respuesta":plan.objetivos_respuesta,
                           "carencias_documentales_propuestas":uso_embedding.get('seleccion_pertinencia',[{}])[-1].get('aspectos_sin_respaldo',[]) if uso_embedding.get('seleccion_pertinencia') else [],
                           "evidencias": evidencias, "limites_detectados": errores}
                if medir_tokens(entrada) > TOKENS_ENTRADA or len(canonico(entrada).encode()) > BYTES_ENTRADA:
                    raise ValueError("La evidencia excede el contexto verificable; concreta el periodo o las series.")
                instrucciones_redaccion = self.responder + (getattr(self, 'responder_premisas', '') if revisar_creacion else '')
                if any(e["tipo"] == "definicion_categorica" for e in evidencias):
                    instrucciones_redaccion += ("\n\nUna definición categórica no verifica una observación del país y año de la pregunta. "
                        "Responde condicionalmente cuando solo tengas la definición. Identifica los números como 'código 0' o 'categoría 2'; "
                        "estos códigos deben aparecer en la cita de esa definición. No atribuyas al país y año un estado observado sin consulta SQL, "
                        "ni repitas un año de la pregunta como hecho documentado si no está respaldado por la cita. Cantidades y porcentajes siguen requiriendo SQL.")
                redaccion, uso_respuesta = llamar_con_salida_completa(self.modelo,"redaccion", instrucciones_redaccion, entrada, Redaccion, 4800)
                try:
                    validar_redaccion(redaccion, evidencias, plan.ruta in {"numerica", "mixta"},contexto_intencion(pregunta,historial))
                except ValueError as error:
                    error_inicial = str(error)
                    correccion = {**entrada, "borrador_no_validado": redaccion.model_dump(), "error_validacion": error_inicial}
                    instruccion = instrucciones_redaccion + (
                        "\n\nCorrige una sola vez el borrador no validado, que no es evidencia. "
                        "Conserva únicamente hechos de las evidencias. Cada número debe estar en una cita literal de esa afirmación. "
                        "No quites el signo negativo: puedes decir 'tasa de -X' copiando el valor firmado, "
                        "o citar el campo positivo magnitud_cambio o magnitud_variacion_relativa_pct junto con sentido_cambio. "
                        "No redondees ni inventes una magnitud. Añade citas existentes o elimina el detalle no respaldado.")
                    try:
                        corregida, uso_correccion = llamar_con_salida_completa(self.modelo,"correccion_citas", instruccion, correccion, Redaccion, 4800)
                        validar_redaccion(corregida, evidencias, plan.ruta in {"numerica", "mixta"},contexto_intencion(pregunta,historial))
                        redaccion = corregida
                        incidencias_resueltas.append({"tipo": "redaccion", "error_detectado": error_inicial, "correccion_validada": True})
                    except ValueError as error_final:
                        errores.extend([error_inicial, str(error_final)])
                        if consultas:
                            e = next(e for e in evidencias if e["tipo"] in {"dato_sql","calculo_sql"})
                            redaccion = Redaccion(estado="parcial", afirmaciones=[Afirmacion(
                                texto="Los datos disponibles se muestran en la tabla con su definición y procedencia.",
                                citas=[Cita(evidencia_id=e["evidencia_id"], cita_literal=e["texto"][:180])])],
                                faltante="No puedo justificar una explicación adicional con las evidencias disponibles.", pregunta_aclaracion="")
                        else:
                            redaccion = Redaccion(estado="sin_evidencia", afirmaciones=[], faltante="", pregunta_aclaracion="")
                if redaccion.estado == 'respondida' and redaccion.faltante.strip():
                    redaccion = redaccion.model_copy(update={'estado':'parcial'})
                    incidencias_resueltas.append({'tipo':'estado_inconsistente','motivo':'Se conserva y muestra una limitación declarada por el modelo; no se oculta por haber marcado respondida.'})
                if errores and redaccion.estado in {"respondida", "parcial"}:
                    faltante = " ".join(dict.fromkeys(m for m in [redaccion.faltante, *errores] if m))
                    redaccion = redaccion.model_copy(update={"estado": "parcial", "faltante": faltante})
            salida = {"pregunta": pregunta, "estado": redaccion.estado, "respuesta": renderizar(redaccion, evidencias, consultas, errores),
                "interpretacion": plan.model_dump(), "redaccion": redaccion.model_dump(), "evidencias": evidencias,
                "interpretacion_propuesta": plan_propuesto,
                "consultas": consultas, "limites": errores, "uso_embedding": uso_embedding,
                "historial": historial, "peticiones_llm": self.modelo.peticiones,
                "uso_interpretacion": uso_plan, "uso_redaccion": uso_respuesta, "presupuesto": self.modelo.registro.resumen()}
            salida.update(uso_correccion=uso_correccion, incidencias_resueltas=incidencias_resueltas)
            return salida
