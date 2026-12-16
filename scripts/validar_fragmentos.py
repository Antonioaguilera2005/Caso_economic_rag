"""Comprueba todos los fragmentos contra sus textos, límites y ubicaciones originales."""

import argparse
import csv
from collections import Counter
from contextlib import ExitStack

try:
    from .csv_comun import CAMPOS
    from .construir_csv_maestro import PROCESADOS, guardar_control, leer_control
    from .descargar_fuentes import huella
    from .construir_fragmentos import SALIDAS
    from .fragmentacion import (VERSION, CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA, CAMPOS_REVISION,
                              Configuracion, agrupar, fila_revision, sha_texto, tokenizador)
    from .preparar_base_documental import verificar_corpus
except ImportError:
    from csv_comun import CAMPOS
    from construir_csv_maestro import PROCESADOS, guardar_control, leer_control
    from descargar_fuentes import huella
    from construir_fragmentos import SALIDAS
    from fragmentacion import (VERSION, CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA, CAMPOS_REVISION,
                             Configuracion, agrupar, fila_revision, sha_texto, tokenizador)
    from preparar_base_documental import verificar_corpus


def lector_csv(pila, ruta, campos):
    archivo = pila.enter_context(ruta.open(encoding="utf-8-sig", newline=""))
    lector = csv.DictReader(archivo, delimiter=";")
    if lector.fieldnames != campos:
        raise ValueError(f"Cabecera inesperada en {ruta.name}.")
    return lector


def validar_contenido(carpeta, config, enc):
    """Valida cobertura sin ejecutar el algoritmo de corte que generó los fragmentos."""
    fuentes, ids, textos, total = {}, set(), set(), Counter()
    por_fuente = Counter()
    with ExitStack() as pila:
        base = lector_csv(pila, carpeta / "base_documental.csv", CAMPOS)
        fragmentos = lector_csv(pila, carpeta / "fragmentos_documentales.csv", CAMPOS_FRAGMENTOS)
        origenes = lector_csv(pila, carpeta / "fragmentos_procedencia.csv", CAMPOS_PROCEDENCIA)
        revision = lector_csv(pila, carpeta / "revision_documental.csv", CAMPOS_REVISION)
        muestra = lector_csv(pila, carpeta / "muestra_fragmentos.csv", CAMPOS_FRAGMENTOS)
        actual = next(fragmentos, None)

        def verificar_revision(fila, motivo):
            observado = next(revision, None)
            esperado = fila_revision(fila, fuentes[fila["fuente_id"]], motivo)
            if observado != esperado:
                raise ValueError(f"Registro de revisión perdido o modificado: {fila['registro_id']}")
            total["registros_revision"] += 1
            total["registros_texto_revision"] += fila["tipo_registro"] == "texto"

        for grupo in agrupar(base, fuentes, verificar_revision):
            contenido, gid = grupo.texto, grupo.identificador
            fuente = fuentes[grupo.fuente_id]
            total["grupos"] += 1
            total["registros_texto"] += len(grupo.filas)
            total["caracteres_grupos"] += len(contenido)
            total["tokens_sin_solapamiento"] += len(enc.encode_ordinary(contenido))
            cubierto, inicio_anterior, cantidad_grupo = 0, -1, 0
            while actual is not None and actual["grupo_id"] == gid:
                if None in actual or any(v is None for v in actual.values()):
                    raise ValueError("Columnas incoherentes en un fragmento.")
                a, b = int(actual["inicio_grupo"]), int(actual["fin_grupo"])
                if not (0 <= a <= cubierto < b <= len(contenido)) or a <= inicio_anterior:
                    raise ValueError("Hay texto perdido, rangos repetidos o un corte fuera del grupo.")
                if actual["texto"] != contenido[a:b]:
                    raise ValueError("El texto del fragmento no coincide literalmente con el original.")
                for campo in ("fuente_id", "titulo", "institucion", "idioma", "url_origen", "fecha_descarga", "sha256_origen"):
                    if actual[campo] != fuente[campo]:
                        raise ValueError(f"Procedencia alterada: {campo}")
                if actual["seccion"] != grupo.seccion or actual["estado_calidad"] != "candidato_textual":
                    raise ValueError("Sección o estado documental incoherente.")
                cantidad = len(enc.encode_ordinary(actual["texto"]))
                repetidos = len(enc.encode_ordinary(contenido[a:cubierto]))
                if (cantidad != int(actual["tokens"]) or not 0 < cantidad <= config.max_tokens
                        or repetidos != int(actual["tokens_solapados"]) or repetidos > config.solapamiento
                        or actual["tokenizador"] != enc.name):
                    raise ValueError("Conteo de tokens o solapamiento incorrecto.")
                digest = sha_texto(actual["texto"])
                material = "\0".join((VERSION, fuente["sha256_origen"], gid, str(a), str(b), digest))
                fid = "f:" + sha_texto(material)
                if actual["fragmento_id"] != fid or fid in ids or actual["sha256_texto"] != digest:
                    raise ValueError("Identificador o huella de fragmento incorrecto o duplicado.")
                ids.add(fid)
                textos.add(digest)
                ubicaciones = []
                posicion = 0
                for fila in grupo.filas:
                    final = posicion + len(fila["texto"])
                    izquierda, derecha = max(a, posicion), min(b, final)
                    if izquierda < derecha:
                        esperado = {"fragmento_id": fid, "registro_id": fila["registro_id"],
                                    "fuente_id": grupo.fuente_id, "ubicacion": fila["ubicacion"],
                                    "inicio_fragmento": str(izquierda - a), "fin_fragmento": str(derecha - a),
                                    "inicio_registro": str(izquierda - posicion), "fin_registro": str(derecha - posicion)}
                        if next(origenes, None) != esperado:
                            raise ValueError("Referencia de origen perdida o con posiciones incorrectas.")
                        if actual["texto"][izquierda - a:derecha - a] != fila["texto"][izquierda - posicion:derecha - posicion]:
                            raise ValueError("La referencia no reconstruye el texto del fragmento.")
                        total["relaciones_procedencia"] += 1
                        ubicaciones.append(fila["ubicacion"])
                    posicion = final + 2
                if not ubicaciones or actual["ubicacion_inicial"] != ubicaciones[0] or actual["ubicacion_final"] != ubicaciones[-1]:
                    raise ValueError("Ubicaciones de fragmento incorrectas.")
                total["fragmentos"] += 1
                total["tokens_fragmentos"] += cantidad
                total["tokens_solapados"] += repetidos
                total["max_tokens_observado"] = max(total["max_tokens_observado"], cantidad)
                if por_fuente[grupo.fuente_id] < 2:
                    if next(muestra, None) != actual:
                        raise ValueError("La muestra no coincide con los fragmentos completos.")
                    total["muestra"] += 1
                por_fuente[grupo.fuente_id] += 1
                cantidad_grupo += 1
                cubierto, inicio_anterior = b, a
                actual = next(fragmentos, None)
            if not cantidad_grupo or cubierto != len(contenido):
                raise ValueError(f"Grupo sin cobertura completa: {grupo.fuente_id}")
        if actual is not None or next(origenes, None) is not None or next(revision, None) is not None or next(muestra, None) is not None:
            raise ValueError("Hay filas sobrantes sin correspondencia con la base documental.")
    total["textos_unicos"] = len(textos)
    total["fuentes_con_fragmentos"] = len(por_fuente)
    return total


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    csv.field_size_limit(2**31 - 1)
    _, validacion = verificar_corpus()
    control = leer_control(PROCESADOS / "control_fragmentos.csv")
    base = leer_control(PROCESADOS / "control_base_documental.csv")
    if not control or control["sha256_corpus"] != validacion["sha256_csv"] or control["sha256_base"] != base["sha256_base"]:
        raise ValueError("La fragmentación pertenece a otro corpus o base documental.")
    if huella(PROCESADOS / "base_documental.csv") != base["sha256_base"]:
        raise ValueError("La base documental ha cambiado.")
    for nombre in SALIDAS:
        if huella(PROCESADOS / nombre) != control[f"sha256:{nombre}"]:
            raise ValueError(f"Archivo modificado desde la construcción: {nombre}")
    config = Configuracion(int(control["max_tokens"]), int(control["solapamiento"]))
    total = validar_contenido(PROCESADOS, config, tokenizador())
    for clave, valor in total.items():
        if clave != "muestra" and valor != int(control[clave]):
            raise ValueError(f"Conteo final incoherente: {clave}")
    if total["registros_texto"] + total["registros_texto_revision"] != int(base["tipo:texto"]):
        raise ValueError("Faltan textos por incorporar o señalar.")
    guardar_control(PROCESADOS / "validacion_fragmentos.csv", {
        "resultado": "correcto", "sha256_corpus": control["sha256_corpus"],
        "sha256_fragmentos": control["sha256:fragmentos_documentales.csv"], **total})
    print(f"Validación completa: {total['fragmentos']:,} fragmentos; cobertura literal y procedencia correctas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
