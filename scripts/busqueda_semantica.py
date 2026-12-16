"""Recuperación densa y fusión RRF con citas; no redacta respuestas ni calcula cifras."""

import json
from contextlib import closing
from decimal import Decimal

import numpy as np

try:
    from .busqueda_local import conectar, buscar as buscar_lexico, RUTA_INDICE
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .embeddings_piloto import Cache, Entrada, generar
    from .comprobar_openai import cargar_configuracion
    from .fragmentacion import tokenizador
    from .vectores_completos import cargar_plan, RUTA_PLAN, RUTA_CACHE, bloquear
except ImportError:
    from busqueda_local import conectar, buscar as buscar_lexico, RUTA_INDICE
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from embeddings_piloto import Cache, Entrada, generar
    from comprobar_openai import cargar_configuracion
    from fragmentacion import tokenizador
    from vectores_completos import cargar_plan, RUTA_PLAN, RUTA_CACHE, bloquear

CONTROL = RAIZ / "data/indexes/control_indice_semantico.json"


def construir():
    plan, entradas, digest = cargar_plan()
    dimensiones = plan["resumen"]["dimensiones"]
    destino = RAIZ / f"data/indexes/matriz_semantica_{digest[:16]}.npy"
    temporal = destino.with_suffix(".npy.part")
    # Solo se publica cuando todos los vectores están presentes y validados en caché.
    with bloquear(RUTA_CACHE.with_suffix(".lock")), closing(Cache(RUTA_CACHE, solo_lectura=True)) as cache:
        faltantes = [e.clave for e in entradas.values() if cache.obtener(e) is None]
        if faltantes:
            raise ValueError(f"Faltan {len(faltantes)} vectores; el índice completo todavía no se puede publicar.")
        matriz = np.lib.format.open_memmap(temporal, mode="w+", dtype="<f8", shape=(len(entradas), dimensiones))
        try:
            for i, fila in enumerate(plan["entradas"]):
                matriz[i] = cache.obtener(entradas[fila["clave_cache"]])
            matriz.flush()
        finally:
            del matriz
    temporal.replace(destino)
    control = {"estado": "completo", "version": "1", "sha256_plan": digest, "entradas": len(entradas),
               "documentos": plan["resumen"]["documentos_origen"], "modelo": plan["resumen"]["modelo"],
               "dimensiones": dimensiones, "dtype": "float64", "ruta_matriz": destino.relative_to(RAIZ).as_posix(),
               "precio_usd_por_millon": plan["resumen"]["precio_usd_por_millon"],
               "fecha_tarifa": plan["resumen"]["fecha_tarifa"], "url_tarifa": plan["resumen"]["url_tarifa"],
               "sha256_matriz": huella(destino), "bytes_matriz": destino.stat().st_size,
               "sha256_indice_lexico": huella(RUTA_INDICE), "huellas_entradas": plan["resumen"]["huellas_entradas"],
               "metodo": "coseno sobre vectores normalizados; variantes de una ficha agrupadas por máximo",
               "api_utilizada_por_constructor": False}
    guardar_json(CONTROL, control)
    guardar_json(PROCESADOS / "control_indice_semantico.json", control)
    return control


def agrupar_puntuaciones(puntuaciones, filas, documentos, tipo="todos", fuente=None):
    mejores = {}
    for pos, score in enumerate(puntuaciones):
        for ref in filas[pos]["procedencia"]:
            did = ref["documento_id"]
            doc = documentos[did]
            if tipo != "todos" and doc["tipo"] != tipo:
                continue
            if fuente and not any(r["fuente_id"] == fuente for r in doc["referencias"]):
                continue
            actual = mejores.get(did)
            if actual is None or float(score) > actual["similitud_coseno"]:
                mejores[did] = {"documento_id": did, "similitud_coseno": float(score), "fila_semantica": pos}
    return sorted(mejores.values(), key=lambda r: (-r["similitud_coseno"], r["documento_id"]))


def fusionar(semanticos, lexicos, k=60, ventana=100):
    if k <= 0 or ventana <= 0:
        raise ValueError("La constante y ventana RRF deben ser positivas.")
    fusion = {}
    for nombre, filas in (("semantico", semanticos), ("lexico", lexicos)):
        vistos = set()
        for rango, fila in enumerate(filas[:ventana], 1):
            did = fila["documento_id"]
            if did in vistos:
                continue
            vistos.add(did)
            r = fusion.setdefault(did, {"documento_id": did, "puntuacion_rrf": 0.0})
            r["puntuacion_rrf"] += 1 / (k + rango)
            r[f"rango_{nombre}"] = rango
            for campo in ("similitud_coseno", "fila_semantica", "puntuacion_bm25"):
                if campo in fila:
                    r[campo] = fila[campo]
    return sorted(fusion.values(), key=lambda r: (-r["puntuacion_rrf"], r["documento_id"]))


class Buscador:
    def __init__(self, ruta_control=CONTROL):
        self.control = json.loads(ruta_control.read_text(encoding="utf-8"))
        if self.control["version"] != "1" or self.control["estado"] != "completo":
            raise ValueError("El índice semántico no está completo o es incompatible.")
        if huella(RUTA_PLAN) != self.control["sha256_plan"] or huella(RUTA_INDICE) != self.control["sha256_indice_lexico"]:
            raise ValueError("Cambió el plan o el índice léxico; reconstruir el índice semántico.")
        ruta = (RAIZ / self.control["ruta_matriz"]).resolve()
        if not ruta.is_relative_to((RAIZ / "data/indexes").resolve()) or huella(ruta) != self.control["sha256_matriz"]:
            raise ValueError("La matriz no coincide con su ubicación o huella verificadas.")
        self.plan = json.loads(RUTA_PLAN.read_text(encoding="utf-8"))
        if (self.plan["resumen"]["modelo"] != self.control["modelo"]
                or self.plan["resumen"]["dimensiones"] != self.control["dimensiones"]
                or len(self.plan["entradas"]) != self.control["entradas"]):
            raise ValueError("El control y el plan no identifican el mismo modelo o conjunto de entradas.")
        self.matriz = np.load(ruta, allow_pickle=False, mmap_mode="r")
        if self.matriz.shape != (self.control["entradas"], self.control["dimensiones"]) or self.matriz.dtype != np.dtype("<f8"):
            self.close()
            raise ValueError("Forma o precisión de la matriz incompatible.")
        self.lexico = conectar()
        self.documentos = {r["documento_id"]: {"documento_id": r["documento_id"], "tipo": r["tipo"], "titulo": r["titulo"],
                            "texto": r["texto"], "referencias": json.loads(r["referencias_json"])}
                           for r in self.lexico.execute("SELECT * FROM documentos")}

    def close(self):
        if hasattr(self, "lexico"):
            self.lexico.close()
        if hasattr(self, "matriz"):
            del self.matriz

    def clasificar(self, pregunta, vector, tipo="todos", fuente=None):
        if tipo not in {"todos", "documental", "datos"}:
            raise ValueError("Tipo de búsqueda inválido.")
        q = np.asarray(vector, dtype=np.float64)
        if q.shape != (self.control["dimensiones"],) or not np.isfinite(q).all() or abs(float(q @ q) - 1) > 1e-8:
            raise ValueError("El vector de consulta no es válido y normalizado.")
        puntuaciones = self.matriz @ q
        if not np.isfinite(puntuaciones).all():
            raise ValueError("La matriz produjo puntuaciones no finitas.")
        semanticos = agrupar_puntuaciones(puntuaciones, self.plan["entradas"], self.documentos, tipo, fuente)
        try:
            lexicos = buscar_lexico(self.lexico, pregunta, limite=100, tipo=tipo)["resultados"]
        except ValueError as error:
            if "no contiene términos" not in str(error):
                raise
            lexicos = []
        if fuente:
            lexicos = [r for r in lexicos if any(ref["fuente_id"] == fuente for ref in r["referencias"])]
        return {"semantica": semanticos, "lexica": lexicos, "hibrida": fusionar(semanticos, lexicos)}

    def presentar(self, pregunta, ranking, metodo, limite=5):
        if metodo not in {"semantica", "lexica", "hibrida"} or not 1 <= limite <= 100:
            raise ValueError("Método o límite de resultados inválido.")
        resultados = []
        for r in ranking[:limite]:
            salida = {**self.documentos[r["documento_id"]], **{k: v for k, v in r.items() if k != "fila_semantica"}}
            if "fila_semantica" in r:
                fila = self.plan["entradas"][r["fila_semantica"]]
                salida["pasaje_semantico"] = fila["texto"]
                salida["referencias_pasaje"] = [ref for ref in fila["procedencia"] if ref["documento_id"] == r["documento_id"]]
            resultados.append(salida)
        return {"pregunta": pregunta, "estado": "candidatos_requieren_verificacion", "metodo": metodo,
                "modelo_embeddings": self.control["modelo"], "resultados": resultados,
                "advertencia": "Similitud o posición no acreditan evidencia suficiente. Las cifras requieren consulta exacta; no se ha generado una respuesta de chat."}


def entrada_pregunta(pregunta, modelo, dimensiones):
    if not isinstance(pregunta, str) or not pregunta.strip() or len(pregunta) > 4000:
        raise ValueError("La pregunta debe tener entre 1 y 4.000 caracteres.")
    return Entrada(pregunta, tuple(tokenizador().encode_ordinary(pregunta)), modelo, dimensiones)


def vector_pregunta(pregunta, control, ejecutar_api=False, limite=Decimal("0.001")):
    e = entrada_pregunta(pregunta, control["modelo"], control["dimensiones"])
    precio = Decimal(control["precio_usd_por_millon"])
    with bloquear(RUTA_CACHE.with_suffix(".lock")), closing(Cache(RUTA_CACHE, solo_lectura=not ejecutar_api)) as cache:
        vector = cache.obtener(e)
        if vector is not None:
            return vector, {"api_utilizada_para_consulta": False, "en_cache": True}
        plan = {"api_utilizada_para_consulta": False, "en_cache": False, "tokens": len(e.tokens),
                "coste_estimado_usd": str(Decimal(len(e.tokens)) * precio / 1000000)}
        if not ejecutar_api:
            return None, plan
        config = cargar_configuracion()
        if config.modelo_embeddings != e.modelo:
            raise ValueError("El modelo de la consulta no coincide con el índice.")
        resultado = generar([e], cache, config.clave, precio, limite)
        return cache.obtener(e), {**resultado, "api_utilizada_para_consulta": True}
