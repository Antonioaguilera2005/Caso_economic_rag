"""Validación del plan, presupuesto persistente y generación reanudable de embeddings."""

import json
import math
import os
import re
import time
from contextlib import contextmanager, closing
from decimal import Decimal

from openai import RateLimitError

try:
    from .busqueda_local import conectar, RUTA_INDICE
    from .comprobar_openai import cargar_configuracion
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .embeddings_piloto import Cache, Entrada, generar
    from .fragmentacion import tokenizador, sha_texto, dividir, MODELO_EMBEDDINGS
    from .preparar_vectores_completos import descripcion_semantica
except ImportError:
    from busqueda_local import conectar, RUTA_INDICE
    from comprobar_openai import cargar_configuracion
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from embeddings_piloto import Cache, Entrada, generar
    from fragmentacion import tokenizador, sha_texto, dividir, MODELO_EMBEDDINGS
    from preparar_vectores_completos import descripcion_semantica

RUTA_PLAN = PROCESADOS / "plan_vectores_completos.json"
RUTA_CACHE = RAIZ / "data/indexes/piloto_embeddings.sqlite"
RUTA_ESTADO = PROCESADOS / "estado_vectores_completos.json"


def cargar_plan(ruta=RUTA_PLAN):
    plan = json.loads(ruta.read_text(encoding="utf-8"))
    resumen = plan["resumen"]
    if resumen["modelo"] != MODELO_EMBEDDINGS or resumen["dimensiones"] != 3072:
        raise ValueError("El modelo o las dimensiones del plan son incompatibles.")
    paths = {n: RAIZ / "data" / n for n in ("glosario_busqueda.json", "revision_calidad_documental.json", "transcripciones_revisadas.json")}
    for nombre, sha in resumen["huellas_entradas"].items():
        if huella(paths.get(nombre, PROCESADOS / nombre)) != sha:
            raise ValueError(f"Cambió una entrada del plan: {nombre}. Regenerar derivados antes de pagar.")
    if huella(RAIZ / "scripts/preparar_vectores_completos.py") != resumen["sha256_preparador"]:
        raise ValueError("El preparador del plan cambió; revisar y volver a prepararlo.")
    if huella(RAIZ / "data/tarifa_embeddings.csv") != resumen["sha256_tarifa"]:
        raise ValueError("La tarifa registrada cambió; revisar el presupuesto.")
    fichas = {f["ficha_id"]: f for f in json.loads((PROCESADOS / "catalogo_datos_textual.json").read_text(encoding="utf-8"))["fichas"]}
    descripciones, esperadas = {}, set()
    with closing(conectar()) as c:
        control = {r[0]: json.loads(r[1]) for r in c.execute("SELECT campo,valor FROM control")}
        if control["huellas_entradas"] != resumen["huellas_entradas"]:
            raise ValueError("El índice local pertenece a otro corpus.")
        for doc in c.execute("SELECT * FROM documentos"):
            refs = json.loads(doc["referencias_json"])
            texto = doc["texto"] if doc["tipo"] == "documental" else descripcion_semantica(fichas[refs[0]["ficha_id"]])
            descripciones[doc["documento_id"]] = (texto, doc["tipo"], refs)
    enc = tokenizador()
    if resumen["tokenizador"] != enc.name:
        raise ValueError("Tokenizador incompatible.")
    for did, (texto, tipo, _) in descripciones.items():
        rangos = [(0, len(texto), 0, 0)] if tipo == "documental" else dividir(texto, enc)
        for a, b, _, _ in rangos:
            esperadas.add((did, a, b, sha_texto(texto[a:b])))
    entradas = {}
    for fila in plan["entradas"]:
        e = Entrada(fila["texto"], tuple(enc.encode_ordinary(fila["texto"])), resumen["modelo"], resumen["dimensiones"])
        if (e.clave != fila["clave_cache"] or e.sha_texto != fila["sha256_texto"] or len(e.tokens) != fila["tokens"]
                or not 1 <= len(e.tokens) <= 600 or e.clave in entradas):
            raise ValueError("Entrada duplicada, alterada o con tokens incompatibles en el plan.")
        if not fila["procedencia"]:
            raise ValueError("Entrada semántica sin procedencia.")
        for ref in fila["procedencia"]:
            texto, tipo, refs = descripciones[ref["documento_id"]]
            a, b = ref["inicio_descripcion"], ref["fin_descripcion"]
            identidad = (ref["documento_id"], a, b, e.sha_texto)
            if (identidad not in esperadas or tipo != ref["tipo"] or refs != ref["referencias"]
                    or not 0 <= a < b <= len(texto) or texto[a:b] != e.texto or sha_texto(texto) != ref["sha256_descripcion_completa"]):
                raise ValueError("La entrada no coincide exactamente con su texto y procedencia local.")
            esperadas.remove(identidad)
        entradas[e.clave] = e
    if esperadas or len(entradas) != resumen["entradas_unicas"] or len(descripciones) != resumen["documentos_origen"]:
        raise ValueError("El plan no representa todo el contenido esperado.")
    claves_lotes = []
    for lote in plan["lotes"]:
        if (not lote["claves"] or len(lote["claves"]) > 2048
                or sum(len(entradas[k].tokens) for k in lote["claves"]) != lote["tokens"] or lote["tokens"] > 40000):
            raise ValueError("Lote incompatible con los límites de generación.")
        claves_lotes.extend(lote["claves"])
    pendientes_originales = {f["clave_cache"] for f in plan["entradas"] if not f["en_cache"]}
    if len(claves_lotes) != len(set(claves_lotes)) or set(claves_lotes) != pendientes_originales:
        raise ValueError("Los lotes omiten o repiten entradas pendientes.")
    return plan, entradas, huella(ruta)


@contextmanager
def bloquear(ruta):
    """Bloqueo del sistema operativo: se libera incluso si el proceso termina abruptamente."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    f = ruta.open("a+b")
    if f.tell() == 0:
        f.write(b"0")
        f.flush()
    f.seek(0)
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise RuntimeError("Otra generación completa está utilizando la caché.") from None
    try:
        yield
    finally:
        f.close()


def trabajo(cache, plan_sha, precio, limite):
    if not precio.is_finite() or precio <= 0 or not limite.is_finite() or limite <= 0:
        raise ValueError("Precio y límite global deben ser positivos y finitos.")
    cache.cx.execute("CREATE TABLE IF NOT EXISTS trabajos_corpus(plan_sha TEXT PRIMARY KEY,precio TEXT NOT NULL,limite TEXT NOT NULL,anteriores TEXT NOT NULL,finales TEXT)")
    fila = cache.cx.execute("SELECT precio,limite,anteriores,finales FROM trabajos_corpus WHERE plan_sha=?", (plan_sha,)).fetchone()
    if fila:
        if Decimal(fila[0]) != precio or Decimal(fila[1]) != limite:
            raise ValueError("El presupuesto persistente o la tarifa no coinciden con este trabajo; no se reiniciará su gasto.")
        return {"anteriores": set(json.loads(fila[2])), "finales": set(json.loads(fila[3])) if fila[3] else None}
    anteriores = {r[0] for r in cache.cx.execute("SELECT id FROM solicitudes")}
    cache.cx.execute("INSERT INTO trabajos_corpus VALUES(?,?,?,?,NULL)", (plan_sha, str(precio), str(limite), json.dumps(sorted(anteriores))))
    cache.cx.commit()
    return {"anteriores": anteriores, "finales": None}


def uso_trabajo(cache, trabajo, precio):
    filas = [r for r in cache.cx.execute("SELECT id,estado,tokens_uso_reportado FROM solicitudes")
             if r[0] not in trabajo["anteriores"] and (trabajo["finales"] is None or r[0] in trabajo["finales"])]
    tokens = sum(r[2] for r in filas if r[1] == "completada")
    return {"solicitudes_completadas": sum(r[1] == "completada" for r in filas),
            "solicitudes_rechazadas": sum(r[1] == "rechazada" for r in filas), "tokens_uso_reportado": tokens,
            "coste_segun_uso_reportado_usd": str(Decimal(tokens) * precio / 1000000)}


def comprobar_pendientes(cache, entradas, precio, limite, gastado):
    pendientes = [e for e in entradas if cache.obtener(e) is None]
    claves={e.clave for e in pendientes}
    tiene_miembros=cache.cx.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='solicitud_entradas'").fetchone()
    for (sid,) in cache.cx.execute("SELECT id FROM solicitudes WHERE estado IN ('iniciada','ambigua','respuesta_invalida')"):
        miembros={r[0] for r in cache.cx.execute('SELECT clave FROM solicitud_entradas WHERE solicitud_id=?',(sid,))} if tiene_miembros else set()
        # Un envío incierto bloquea sus entradas, no otro trabajo disjunto. Si
        # desconocemos su alcance histórico, seguimos bloqueando por prudencia.
        if claves and (not miembros or claves & miembros):
            raise RuntimeError("Hay una solicitud sin confirmar que podría contener estas entradas. Revisar su uso antes de reanudar.")
    coste = Decimal(sum(len(e.tokens) for e in pendientes)) * precio / 1000000
    if gastado + coste > limite:
        raise ValueError("El gasto acumulado y las entradas pendientes superan el presupuesto global.")
    return pendientes


def segundos(texto):
    if not isinstance(texto, str) or len(texto) > 80:
        return 0.0
    if re.fullmatch(r"\d+(?:\.\d+)?", texto):
        return min(float(texto), 3600)
    partes = re.findall(r"(\d+(?:\.\d+)?)(ms|h|m|s)", texto)
    if "".join(n + u for n, u in partes) != texto:
        return 0.0
    return min(sum(float(n) * {"ms": .001, "s": 1, "m": 60, "h": 3600}[u] for n, u in partes), 3600)


def espera_limites(headers, tokens_siguientes):
    esperas = []
    for sufijo in ("tokens", "project-tokens", "requests"):
        try:
            disponibles = int(headers[f"x-ratelimit-remaining-{sufijo}"])
            limite = int(headers[f"x-ratelimit-limit-{sufijo}"])
        except (KeyError, ValueError):
            continue
        necesarios = 1 if sufijo == "requests" else tokens_siguientes
        if disponibles < necesarios and limite > 0:
            # Espera conservadora hasta el reinicio indicado, evitando repetidos HTTP 429.
            esperas.append(segundos(headers.get(f"x-ratelimit-reset-{sufijo}", "")) or (necesarios - disponibles) * 60 / limite)
    return max(esperas, default=0) + (0.25 if esperas else 0)


def esperar(duracion):
    if not math.isfinite(duracion) or duracion <= 0:
        return
    print(f"Esperando {duracion:.1f} s para respetar los límites del proveedor.", flush=True)
    while duracion > 0:
        parte = min(duracion, 45)
        time.sleep(parte)
        duracion -= parte


def ejecutar(plan, entradas, plan_sha, cache, clave, precio, limite, max_lotes=None, ruta_estado=RUTA_ESTADO):
    pendientes = comprobar_pendientes(cache, entradas.values(), precio, limite, Decimal(0))
    t = trabajo(cache, plan_sha, precio, limite)
    uso = uso_trabajo(cache, t, precio)
    if t["finales"] is not None and pendientes:
        raise RuntimeError("Faltan vectores de un trabajo finalizado; revisar la caché sin generar otro cargo.")
    comprobar_pendientes(cache, pendientes, precio, limite, Decimal(uso["coste_segun_uso_reportado_usd"]))
    for f in plan["entradas"]:
        if f["en_cache"] and cache.obtener(entradas[f["clave_cache"]]) is None:
            raise RuntimeError("Falta un vector que estaba en la caché al presupuestar; volver a preparar el plan.")
    limites, enviados = {}, 0
    for numero, lote in enumerate(plan["lotes"], 1):
        candidatos = [entradas[k] for k in lote["claves"]]
        uso = uso_trabajo(cache, t, precio)
        restantes = comprobar_pendientes(cache, candidatos, precio, limite, Decimal(uso["coste_segun_uso_reportado_usd"]))
        if not restantes:
            continue
        if max_lotes is not None and enviados >= max_lotes:
            break
        esperar(espera_limites(limites, sum(len(e.tokens) for e in restantes)))
        for intento in range(4):
            try:
                resultado = generar(restantes, cache, clave, precio,
                                    limite - Decimal(uso["coste_segun_uso_reportado_usd"]), capturar_limites=True)
                break
            except RateLimitError as error:
                # Solo se repiten rechazos explícitos por velocidad; jamás cuota agotada o un resultado ambiguo.
                if error.code != "rate_limit_exceeded" or intento == 3:
                    raise
                esperar(max(segundos(error.response.headers.get("retry-after", "")), 5 * (2 ** intento)))
        limites = resultado.get("limites_servidor", {})
        enviados += 1
        uso = uso_trabajo(cache, t, precio)
        if Decimal(uso["coste_segun_uso_reportado_usd"]) > limite:
            raise RuntimeError("El uso reportado supera el límite global; la ejecución se detiene.")
        estado = {"estado": "en_progreso", "sha256_plan": plan_sha, "modelo": plan["resumen"]["modelo"],
                  "presupuesto_usd": str(limite), "ultimo_lote": numero, "lotes_plan": len(plan["lotes"]), **uso}
        guardar_json(ruta_estado, estado)
        print(f"Lote {numero}/{len(plan['lotes'])}: {len(restantes)} vectores; coste acumulado {uso['coste_segun_uso_reportado_usd']} USD.", flush=True)
    pendientes = comprobar_pendientes(cache, entradas.values(), precio, limite, Decimal(uso_trabajo(cache, t, precio)["coste_segun_uso_reportado_usd"]))
    if not pendientes and t["finales"] is None:
        finales = {r[0] for r in cache.cx.execute("SELECT id FROM solicitudes")} - t["anteriores"]
        cache.cx.execute("UPDATE trabajos_corpus SET finales=? WHERE plan_sha=?", (json.dumps(sorted(finales)), plan_sha))
        cache.cx.commit()
        t["finales"] = finales
    estado = {"estado": "completo" if not pendientes else "incompleto", "sha256_plan": plan_sha,
              "modelo": plan["resumen"]["modelo"], "dimensiones": plan["resumen"]["dimensiones"],
              "entradas_total": len(entradas), "entradas_pendientes": len(pendientes),
              "presupuesto_usd": str(limite), **uso_trabajo(cache, t, precio)}
    guardar_json(ruta_estado, estado)
    return estado
