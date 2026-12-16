"""Prepara entradas y presupuesto del índice semántico completo. Nunca llama a la API."""

import json
from contextlib import closing
from decimal import Decimal

try:
    from .busqueda_local import conectar, leer_csv
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .embeddings_piloto import Cache, Entrada
    from .fragmentacion import dividir, tokenizador, sha_texto, MODELO_EMBEDDINGS
    from .texto_series import texto_complemento
except ImportError:
    from busqueda_local import conectar, leer_csv
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from embeddings_piloto import Cache, Entrada
    from fragmentacion import dividir, tokenizador, sha_texto, MODELO_EMBEDDINGS
    from texto_series import texto_complemento


def descripcion_semantica(f):
    """Localiza indicadores. La enumeración geográfica y las cifras se consultan en SQLite."""
    lineas = [f"Fuente: {f['titulo_fuente']} ({f['fuente_id']}).",
              f"Indicador: {' / '.join(f['nombres_originales']) or 'nombre pendiente'} ({f['indicador_codigo']}).",
              f"Unidad: {f['unidad'] or 'pendiente de asociar'}. Frecuencia: {f['frecuencia']}. Base: {f['anio_base'] or 'no indicada'}.",
              "Descripción de datos, no evidencia de una cifra. Concretar territorio y dimensiones mediante consulta reproducible.",
              "Filtros: " + ", ".join(f["filtros_a_concretar"]) + "."]
    for campo, valores in f["clasificaciones"].items():
        if valores:
            lineas.append(f"Clasificación {campo}: " + "; ".join(valores) + ".")
    for campo, valores in f["dimensiones_originales"].items():
        if campo != "geo":
            lineas.append(f"Dimensión {campo}: " + "; ".join(valores) + ".")
    for m in f["definiciones_originales"]:
        lineas.extend([f"Definición [{m['registro_id']}]:", m["texto"]])
    complemento = dict(f.get("metadatos_complementarios", {}))
    if complemento.get("etiquetas_dimensiones"):
        complemento["etiquetas_dimensiones"] = {k: v for k, v in complemento["etiquetas_dimensiones"].items() if k != "geo"}
        complemento["procedencia_diccionarios"] = {k: v for k, v in complemento["procedencia_diccionarios"].items() if k != "geo"}
    lineas.extend(texto_complemento(complemento))
    return "\n".join(lineas)


def planificar_lotes(entradas, max_tokens=37000, max_entradas=2048):
    if not 8192 <= max_tokens <= 40000 or not 1 <= max_entradas <= 2048:
        raise ValueError("Los lotes deben respetar los límites conservadores de la generación existente.")
    lotes, lote, tokens = [], [], 0
    for e in entradas:
        if not 1 <= e["tokens"] <= 8192 or e["tokens"] > max_tokens:
            raise ValueError("Entrada vacía o incompatible con el tamaño máximo del lote.")
        if lote and (tokens + e["tokens"] > max_tokens or len(lote) == max_entradas):
            lotes.append({"claves": lote, "tokens": tokens})
            lote, tokens = [], 0
        lote.append(e["clave_cache"])
        tokens += e["tokens"]
    if lote:
        lotes.append({"claves": lote, "tokens": tokens})
    return lotes


def preparar():
    enc = tokenizador()
    entradas = {}
    catalogo_ruta = PROCESADOS / "catalogo_datos_textual.json"
    catalogo = json.loads(catalogo_ruta.read_text(encoding="utf-8"))
    fichas = {f["ficha_id"]: f for f in catalogo["fichas"]}
    del catalogo
    with closing(conectar()) as c:
        control_indice = {r[0]: json.loads(r[1]) for r in c.execute("SELECT campo,valor FROM control")}
        if huella(catalogo_ruta) != control_indice["huellas_entradas"][catalogo_ruta.name]:
            raise ValueError("El catálogo cambió; reconstruir primero el índice local.")
        for doc in c.execute("SELECT * FROM documentos ORDER BY documento_id"):
            refs = json.loads(doc["referencias_json"])
            texto = doc["texto"] if doc["tipo"] == "documental" else descripcion_semantica(fichas[refs[0]["ficha_id"]])
            # Los fragmentos documentales conservan el cuerpo exacto para reutilizar sus vectores del piloto.
            rangos = [(0, len(texto), len(enc.encode_ordinary(texto)), 0)] if doc["tipo"] == "documental" else dividir(texto, enc)
            for inicio, fin, cantidad, solapados in rangos:
                cuerpo = texto[inicio:fin]
                e = Entrada(cuerpo, tuple(enc.encode_ordinary(cuerpo)), MODELO_EMBEDDINGS, 3072)
                if len(e.tokens) != cantidad or not 1 <= cantidad <= 600:
                    raise ValueError("Tamaño semántico incompatible con la fragmentación prevista.")
                referencia = {"documento_id": doc["documento_id"], "tipo": doc["tipo"], "inicio_descripcion": inicio,
                              "fin_descripcion": fin, "sha256_descripcion_completa": sha_texto(texto), "referencias": refs}
                if e.clave in entradas:
                    entradas[e.clave]["procedencia"].append(referencia)
                else:
                    entradas[e.clave] = {"clave_cache": e.clave, "texto": cuerpo, "sha256_texto": e.sha_texto,
                                        "tokens": cantidad, "tokens_solapados": solapados, "procedencia": [referencia]}
    ruta_cache = RAIZ / "data/indexes/piloto_embeddings.sqlite"
    for e in entradas.values():
        e["en_cache"] = False
    if ruta_cache.exists():
        with closing(Cache(ruta_cache, solo_lectura=True)) as cache:
            for e in entradas.values():
                entrada = Entrada(e["texto"], tuple(enc.encode_ordinary(e["texto"])), MODELO_EMBEDDINGS, 3072)
                e["en_cache"] = cache.obtener(entrada) is not None
    pendientes = [e for e in entradas.values() if not e["en_cache"]]
    lotes = planificar_lotes(pendientes)
    tarifas = list(leer_csv(RAIZ / "data/tarifa_embeddings.csv"))
    tarifa = next(t for t in tarifas if t["modelo"] == MODELO_EMBEDDINGS)
    precio = Decimal(tarifa["precio_usd_por_millon"])
    if not precio.is_finite() or precio <= 0:
        raise ValueError("Tarifa inválida; no se puede estimar el coste.")
    tokens = sum(e["tokens"] for e in pendientes)
    resumen = {"estado": "preparado_sin_llamadas_api", "api_utilizada_esta_preparacion": False,
               "modelo": MODELO_EMBEDDINGS, "dimensiones": 3072, "tokenizador": enc.name,
               "documentos_origen": control_indice["documentos"], "entradas_unicas": len(entradas),
               "entradas_en_cache": len(entradas) - len(pendientes), "entradas_pendientes": len(pendientes),
               "tokens_pendientes": tokens, "lotes_propuestos": len(lotes), "precio_usd_por_millon": str(precio),
               "fecha_tarifa": tarifa["fecha_verificacion"], "url_tarifa": tarifa["url"],
               "sha256_tarifa": huella(RAIZ / "data/tarifa_embeddings.csv"),
               "coste_estimado_usd": str(Decimal(tokens) * precio / 1000000),
               "alcance": "Todos los pasajes admitidos y descripciones semánticas de las fichas con datos o categorías; las cifras permanecen en SQL.",
               "exclusiones": "Contenido pendiente de OCR/tablas/figuras, fichas sin valores, embeddings de nuevas preguntas y llamadas de chat.",
               "huellas_entradas": control_indice["huellas_entradas"], "sha256_preparador": huella(RAIZ / "scripts/preparar_vectores_completos.py")}
    guardar_json(PROCESADOS / "plan_vectores_completos.json", {"resumen": resumen, "entradas": list(entradas.values()), "lotes": lotes})
    guardar_json(PROCESADOS / "presupuesto_vectores_completos.json", resumen)
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    return resumen


if __name__ == "__main__":
    preparar()
