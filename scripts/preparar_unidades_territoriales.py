"""Valida la revisión visual de unidades JST por país; no convierte los datos."""

import copy
import hashlib
import json
from pathlib import Path

from pypdf import PdfReader

try:
    from .descargar_fuentes import huella
except ImportError:
    from descargar_fuentes import huella

RAIZ = Path(__file__).resolve().parents[1]
RUTA = RAIZ / "data/jst_unidades_territoriales.json"
AMPLIACION = RAIZ / "data/jst_pib_paises_revisados.json"
PARIDADES = RAIZ / "data/jst_paridades_espana.json"
SECTOR_EXTERIOR = RAIZ / "data/jst_sector_exterior_revisado.json"
MONETARIAS = RAIZ / "data/jst_monetarias_revisadas.json"


def normalizar_espacios(texto):
    return " ".join(texto.split())


def validar(datos, textos):
    """Exige citas y páginas fijadas en la revisión, sin deducir unidades del número."""
    if datos.get("esquema") != "economic-rag-unidades-territoriales-v1" or datos.get("fuente_id") != "JST_R6":
        raise ValueError("Formato de unidades territoriales incompatible.")
    for pagina, esperado in datos["paginas"].items():
        texto = textos.get(int(pagina), "")
        if hashlib.sha256(texto.encode("utf-8")).hexdigest() != esperado:
            raise ValueError(f"Cambió el texto revisado de la página {pagina}.")
    for evidencia in datos["evidencias"].values():
        pagina = evidencia["pagina"]
        cita = evidencia["cita_literal"]
        if str(pagina) not in datos["paginas"] or not cita or normalizar_espacios(cita) not in normalizar_espacios(textos[pagina]):
            raise ValueError("Cita territorial ausente de la página revisada.")
    for codigo, territorio in datos["territorios"].items():
        if len(codigo) != 3 or not codigo.isupper() or not territorio.get("variables"):
            raise ValueError("Territorio inválido en la revisión de unidades.")
        for variable in territorio["variables"].values():
            if not variable.get("unidad") or variable.get("factor_escala") not in {"1", "1000000", "1000000000", "1000000000000"}:
                raise ValueError("Unidad o escala territorial no documentada.")
            referencias = variable.get("evidencia_ids", [])
            if not referencias or len(referencias) != len(set(referencias)) or any(r not in datos["evidencias"] for r in referencias):
                raise ValueError("La unidad territorial necesita evidencias válidas y distintas.")
            notas = variable.get("notas_por_periodo", [])
            if not isinstance(notas, list):
                raise ValueError("Las notas por periodo deben ser una lista.")
            for i, nota in enumerate(notas):
                if (not isinstance(nota, dict) or type(nota.get("desde")) is not int or type(nota.get("hasta")) is not int
                        or not 1870 <= nota["desde"] <= nota["hasta"] <= 2020):
                    raise ValueError("Intervalo inválido de una nota territorial JST R6.")
                if (nota.get("campo") not in {"ambito_territorial", "metodo", "cobertura_estadistica"}
                        or not isinstance(nota.get("valor"), str) or not nota["valor"].strip()
                        or not isinstance(nota.get("descripcion"), str) or not nota["descripcion"].strip()):
                    raise ValueError("Campo, valor o descripción inválidos de una nota territorial.")
                refs = nota.get("evidencia_ids", [])
                if not refs or len(refs) != len(set(refs)) or any(r not in referencias for r in refs):
                    raise ValueError("La nota territorial necesita evidencias incluidas en la revisión de la variable.")
                for anterior in notas[:i]:
                    if (anterior["campo"] == nota["campo"] and anterior["valor"] != nota["valor"]
                            and max(anterior["desde"], nota["desde"]) <= min(anterior["hasta"], nota["hasta"])):
                        raise ValueError("Notas territoriales contradictorias en periodos solapados.")


def combinar_curaciones(base, ampliacion):
    for campo in ("esquema", "fuente_id", "sha256_datos", "sha256_definicion", "url_definicion"):
        if base[campo] != ampliacion[campo]:
            raise ValueError("Las curaciones territoriales pertenecen a originales distintos.")
    resultado = copy.deepcopy(base)
    for campo in ("paginas", "evidencias"):
        for clave, valor in ampliacion[campo].items():
            if clave in resultado[campo] and resultado[campo][clave] != valor:
                raise ValueError("Evidencia territorial incompatible con una revisión anterior.")
            resultado[campo][clave] = copy.deepcopy(valor)
    for codigo, territorio in ampliacion["territorios"].items():
        if codigo in resultado["territorios"]:
            anterior = resultado["territorios"][codigo]
            if any(anterior[c] != territorio[c] for c in ("nombre", "advertencia_interpretacion")):
                raise ValueError("Los metadatos del país no coinciden con la revisión anterior.")
            for indicador, variable in territorio["variables"].items():
                if indicador in anterior["variables"] and anterior["variables"][indicador] != variable:
                    raise ValueError("Una unidad revisada no se sustituye silenciosamente.")
                anterior["variables"][indicador] = copy.deepcopy(variable)
        else:
            resultado["territorios"][codigo] = copy.deepcopy(territorio)
    resultado["limites"] = list(dict.fromkeys([*base["limites"], *ampliacion["limites"]]))
    resultado["metodo_revision"] = base["metodo_revision"] + " " + ampliacion["metodo_revision"]
    return resultado


def preparar(ruta=RUTA, incluir_ampliacion=True):
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    descargas = json.loads((RAIZ / "data/estado_descargas.json").read_text(encoding="utf-8"))
    for fid, campo in (("JST_R6", "sha256_datos"), ("JST_METODOLOGIA", "sha256_definicion")):
        entrada = descargas[fid]
        if entrada["sha256"] != datos[campo] or huella(RAIZ / entrada["ruta_local"]) != datos[campo]:
            raise ValueError("Cambió el original JST: revisar las unidades por país antes de usarlas.")
    lector = PdfReader(RAIZ / descargas["JST_METODOLOGIA"]["ruta_local"])
    textos = {int(p): lector.pages[int(p)-1].extract_text() for p in datos["paginas"]}
    validar(datos, textos)
    if ruta == RUTA and incluir_ampliacion:
        rutas = [RUTA]
        for adicional_ruta in (AMPLIACION, PARIDADES, SECTOR_EXTERIOR, MONETARIAS):
            if adicional_ruta.exists():
                datos = combinar_curaciones(datos, preparar(adicional_ruta, incluir_ampliacion=False))
                rutas.append(adicional_ruta)
        datos["curaciones"] = [{"ruta": p.relative_to(RAIZ).as_posix(), "sha256": huella(p)} for p in rutas]
    return datos


def complemento_territorial(serie, datos):
    if not datos.get("sha256_datos") or serie.get("sha256_origen") != datos["sha256_datos"]:
        return {}
    indicador = serie.get("indicador_codigo")
    variantes = {}
    for codigo, territorio in datos.get("territorios", {}).items():
        original = territorio.get("variables", {}).get(indicador)
        if original:
            variante = copy.deepcopy(original)
            variante.update(territorio_codigo=codigo, territorio_nombre=territorio["nombre"],
                advertencia_interpretacion=original.get("advertencia_interpretacion") or territorio["advertencia_interpretacion"],
                procedencia_unidad=[{**datos["evidencias"][k], "evidencia_id": k,
                    "registro_id": f"JST_METODOLOGIA:{datos['evidencias'][k]['pagina']}",
                    "sha256_texto_pagina": datos["paginas"][str(datos["evidencias"][k]["pagina"])],
                    "url": datos["url_definicion"], "sha256": datos["sha256_definicion"]} for k in original["evidencia_ids"]])
            variantes[codigo] = variante
    territorio = serie.get("territorio_codigo")
    if territorio:
        return variantes.get(territorio, {})
    # Una ficha global enumera variantes; no recibe la unidad de un país como unidad común.
    return {"unidades_por_territorio": variantes} if variantes else {}


if __name__ == "__main__":
    revision = preparar()
    print(json.dumps({"api_utilizada": False, "pares_revisados": sum(len(t["variables"]) for t in revision["territorios"].values()),
                      "paginas": sorted(int(p) for p in revision["paginas"])}, ensure_ascii=False))
