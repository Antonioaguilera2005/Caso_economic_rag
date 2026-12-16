"""Convierte el catálogo relacional en fichas JSON y TXT sin inventar ni vectorizar cifras."""

import hashlib
import json
import re
from collections import Counter, defaultdict
from contextlib import closing

try:
    from .base_series import conectar_lectura
    from .construir_csv_maestro import PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .texto_series import renderizar_ficha
    from .metadatos_enriquecidos import cargar as cargar_metadatos, enriquecer
except ImportError:
    from base_series import conectar_lectura
    from construir_csv_maestro import PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from texto_series import renderizar_ficha
    from metadatos_enriquecidos import cargar as cargar_metadatos, enriquecer


def clave(fila):
    return tuple(fila[k] or "" for k in ("fuente_id", "indicador_codigo", "unidad", "frecuencia", "anio_base"))


def recopilar(conexion, progreso=False, metadatos=None):
    metadatos_complementarios = metadatos or {}
    fuentes = {f["fuente_id"]: dict(f) for f in conexion.execute("SELECT * FROM fuentes")}
    metadatos = defaultdict(list)
    for m in conexion.execute("SELECT * FROM metadatos WHERE fuente_id='WB_WDI' AND atributo='WDISeries.csv'"):
        metadatos[m["indicador_codigo"]].append(dict(m))
    grupos = {}
    for n, fila in enumerate(conexion.execute("SELECT * FROM catalogo_series"), 1):
        k = clave(fila)
        g = grupos.setdefault(k, {"n": 0, "nombres": set(), "territorios": set(), "sexo": set(), "edad": set(),
                                   "fuente_estadistica": set(), "notas": set(), "referencias": [], "dimensiones": defaultdict(set)})
        g["n"] += 1
        if fila["indicador_nombre"]:
            g["nombres"].add(fila["indicador_nombre"])
        g["territorios"].add((fila["territorio_codigo"] or "", fila["territorio_nombre"] or ""))
        for campo in ("sexo", "edad", "fuente_estadistica"):
            if fila[campo]:
                g[campo].add(fila[campo])
        if fila["notas"]:
            g["notas"].add(fila["notas"])
        if fila["fuente_id"].startswith("ESTAT_") and fila["texto"]:
            for linea in fila["texto"].splitlines():
                nombre, separador, valor = linea.partition(": ")
                if separador and re.fullmatch(r"[a-z0-9_]+", nombre):
                    g["dimensiones"][nombre].add(valor)
        if len(g["referencias"]) < 3:
            g["referencias"].append(fila["registro_id"])
        if progreso and n % 100000 == 0:
            print(f"Catálogo textual: {n:,} variantes de serie recorridas.", flush=True)
    if progreso:
        print("Midiendo la cobertura de las fichas sobre las observaciones...", flush=True)
    # La agregación solo describe cobertura. No calcula una tasa, media o agregado económico.
    cobertura = {}
    campos = "fuente_id,indicador_codigo,COALESCE(unidad,'') AS unidad,COALESCE(frecuencia,'') AS frecuencia,COALESCE(anio_base,'') AS anio_base"
    sql = f"SELECT {campos},COUNT(*) AS n,MIN(CAST(substr(periodo,1,4) AS INTEGER)) AS a,MAX(CAST(substr(periodo,1,4) AS INTEGER)) AS b," \
          "SUM(CASE WHEN estado_calidad='original_sin_armonizar' THEN 0 ELSE 1 END) AS revision FROM observaciones GROUP BY 1,2,3,4,5"
    for r in conexion.execute(sql):
        cobertura[clave(r)] = {"registros_numericos": r["n"], "registros_revision": r["revision"], "anio_min": r["a"], "anio_max": r["b"]}
    categorias = {clave(r): r["n"] for r in conexion.execute(f"SELECT {campos},COUNT(*) AS n FROM categorias GROUP BY 1,2,3,4,5")}
    if set(cobertura) - set(grupos) or set(categorias) - set(grupos):
        raise ValueError("Hay registros sin ficha de catálogo asociada.")
    fichas = []
    for k, g in sorted(grupos.items()):
        fid, indicador, unidad, frecuencia, base = k
        metas = metadatos.get(indicador, []) if fid == "WB_WDI" else []
        if len(metas) > 1:
            raise ValueError("Definición WDI duplicada; no se seleccionará silenciosamente.")
        if metas and metas[0]["indicador_nombre"]:
            g["nombres"].add(metas[0]["indicador_nombre"])
        unidad_resuelta = unidad or (metas[0]["unidad"] if metas else "") or ""
        base_resuelta = base or (metas[0]["anio_base"] if metas else "") or ""
        c = {"registros_numericos": 0, "registros_revision": 0, "anio_min": None, "anio_max": None,
             **cobertura.get(k, {}), "registros_categoricos": categorias.get(k, 0)}
        estado = "con_registros_numericos" if c["registros_numericos"] else "categorica" if c["registros_categoricos"] else "solo_catalogo_sin_valores"
        fuente = fuentes[fid]
        complemento = enriquecer({"fuente_id": fid, "indicador_codigo": indicador,
                                 "sha256_origen": fuente["sha256_origen"]}, metadatos_complementarios)
        if complemento.get("nombre_original"):
            g["nombres"].add(complemento["nombre_original"])
        unidad_resuelta = unidad_resuelta or complemento.get("unidad", "")
        base_resuelta = base_resuelta or complemento.get("anio_base", "")
        eurostat = metadatos_complementarios.get("eurostat", {})
        if fid.startswith("ESTAT_") and eurostat.get("huellas_datos", {}).get(fid) and fuente["sha256_origen"] == eurostat["huellas_datos"][fid]:
            etiquetas, procedencia = {}, {}
            for campo, codigos in sorted(g["dimensiones"].items()):
                diccionario = eurostat.get("diccionarios", {}).get(campo, {})
                etiquetas[campo] = {c: diccionario[c] for c in sorted(codigos) if c in diccionario}
                procedencia[campo] = {**eurostat["procedencia"][campo], "referencia": f"ESTAT_DIC_{campo}"}
            complemento = {"etiquetas_dimensiones": etiquetas, "procedencia_diccionarios": procedencia}
        ficha = {"ficha_id": "indicador:" + hashlib.sha256(json.dumps(k, ensure_ascii=False).encode()).hexdigest(),
                 "tipo": "descripcion_de_datos", "fuente_id": fid, "titulo_fuente": fuente["titulo"] or fid,
                 "indicador_codigo": indicador, "nombres_originales": sorted(g["nombres"]), "unidad": unidad_resuelta,
                 "unidad_original_serie": unidad, "frecuencia": frecuencia, "anio_base": base_resuelta,
                 "cantidad_series_catalogadas": g["n"], "estado_cobertura": estado, "cobertura": c,
                 "territorios": [{"codigo": cod, "nombre": nombre} for cod, nombre in sorted(g["territorios"])],
                 "clasificaciones": {campo: sorted(g[campo]) for campo in ("sexo", "edad", "fuente_estadistica")},
                 "dimensiones_originales": {campo: sorted(valores) for campo, valores in sorted(g["dimensiones"].items())},
                 "filtros_a_concretar": ["territorio"] + [campo for campo in ("sexo", "edad", "fuente_estadistica") if len(g[campo]) > 1],
                 "referencias_catalogo_ejemplo": g["referencias"], "notas_catalogo": sorted(g["notas"]),
                 "definiciones_originales": [{"registro_id": m["registro_id"], "ubicacion": m["ubicacion"], "texto": m["texto"] or ""} for m in metas],
                 "url_origen": fuente["url_origen"] or "", "fecha_descarga": fuente["fecha_descarga"] or "",
                 "sha256_origen": fuente["sha256_origen"] or ""}
        if complemento:
            ficha["metadatos_complementarios"] = complemento
        if any(len(valores) > 1 for campo, valores in g["dimensiones"].items() if campo not in {"freq", "unit", "geo", "na_item", "coicop", "sex", "age"}):
            ficha["filtros_a_concretar"].append("serie_id para resolver dimensiones originales adicionales")
        ficha["texto"] = renderizar_ficha(ficha)
        fichas.append(ficha)
    return fichas


def main():
    with closing(conectar_lectura()) as conexion:
        control_sqlite = dict(conexion.execute("SELECT campo,valor FROM control_ingesta"))
        metadatos = cargar_metadatos()
        fichas = recopilar(conexion, progreso=True, metadatos=metadatos)
        if sum(f["cantidad_series_catalogadas"] for f in fichas) != conexion.execute("SELECT COUNT(*) FROM catalogo_series").fetchone()[0]:
            raise ValueError("No se han representado todas las variantes.")
        if sum(f["cobertura"]["registros_numericos"] for f in fichas) != int(control_sqlite["filas:observacion"]):
            raise ValueError("No se ha reconciliado toda la cobertura numérica.")
    ruta_json = PROCESADOS / "catalogo_datos_textual.json"
    ruta_txt = PROCESADOS / "catalogo_datos_textual.txt"
    guardar_json(ruta_json, {"tipo": "catalogo_textual_derivado", "identidad_registros": control_sqlite["sha256_corpus"],
                           "api_utilizada": False, "sha256_metadatos_complementarios": huella(PROCESADOS / "metadatos_enriquecidos.json") if metadatos else None,
                           "uso": "Localizar definiciones y filtros; las cifras requieren consulta exacta.", "fichas": fichas})
    temporal = ruta_txt.with_suffix(".txt.part")
    with temporal.open("w", encoding="utf-8", newline="\n") as archivo:
        for f in fichas:
            archivo.write(f["texto"] + "\n" + "=" * 70 + "\n\n")
    temporal.replace(ruta_txt)
    muestra = [f for f in fichas if (f["fuente_id"], f["indicador_codigo"]) in {
        ("WB_WDI", "SL.UEM.TOTL.NE.ZS"), ("WB_WDI", "NY.GDP.MKTP.KD.ZG"),
        ("INE_EPA_PARO_65334", "tasa_paro_EPA"), ("MPD_2023", "gdppc")}]
    guardar_json(PROCESADOS / "muestra_catalogo_textual.json", {"fichas": muestra})
    (PROCESADOS / "muestra_catalogo_textual.txt").write_text("\n\n".join(f["texto"] for f in muestra), encoding="utf-8")
    control = {"resultado": "correcto", "fichas": len(fichas), "series_representadas": sum(f["cantidad_series_catalogadas"] for f in fichas),
               "registros_numericos_reconciliados": sum(f["cobertura"]["registros_numericos"] for f in fichas),
               "por_estado": dict(Counter(f["estado_cobertura"] for f in fichas)),
               "fichas_con_complementos": sum(bool(f.get("metadatos_complementarios")) for f in fichas),
               "fichas_numericas_sin_unidad": sum(f["estado_cobertura"] == "con_registros_numericos" and not f["unidad"] for f in fichas),
               "sha256_json": huella(ruta_json), "sha256_txt": huella(ruta_txt), "api_utilizada": False}
    guardar_json(PROCESADOS / "control_catalogo_textual.json", control)
    print(f"Catálogo textual preparado: {len(fichas):,} fichas. Sin llamadas a la API.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
