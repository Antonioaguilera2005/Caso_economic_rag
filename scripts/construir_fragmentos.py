"""Prepara candidatos documentales en CSV; no llama a la API ni calcula embeddings."""

import argparse
import csv
from collections import Counter
from contextlib import ExitStack
from importlib.metadata import version
from pathlib import Path

try:
    from .construir_csv_maestro import PROCESADOS, guardar_control, leer_control
    from .descargar_fuentes import huella
    from .fragmentacion import (VERSION, CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA, CAMPOS_REVISION,
                              Configuracion, agrupar, crear_fragmento, dividir, fila_revision, tokenizador)
    from .preparar_base_documental import preparar
except ImportError:
    from construir_csv_maestro import PROCESADOS, guardar_control, leer_control
    from descargar_fuentes import huella
    from fragmentacion import (VERSION, CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA, CAMPOS_REVISION,
                             Configuracion, agrupar, crear_fragmento, dividir, fila_revision, tokenizador)
    from preparar_base_documental import preparar

SALIDAS = ("fragmentos_documentales.csv", "fragmentos_procedencia.csv", "revision_documental.csv",
           "muestra_fragmentos.csv", "resumen_fragmentos.csv")


def construir(carpeta=PROCESADOS, config=Configuracion()):
    base = carpeta / "base_documental.csv"
    control_base = leer_control(carpeta / "control_base_documental.csv")
    if not control_base or huella(base) != control_base["sha256_base"]:
        raise ValueError("La base documental no coincide con su control.")
    enc = tokenizador()
    fuentes, recuento, resumen, muestra = {}, Counter(), {}, Counter()
    por_estado, por_motivo, textos = Counter(), Counter(), set()
    with ExitStack() as pila:
        escritores = {}
        for nombre, campos in zip(SALIDAS[:4], [CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA, CAMPOS_REVISION, CAMPOS_FRAGMENTOS]):
            archivo = pila.enter_context((carpeta / (nombre + ".part")).open("w", encoding="utf-8-sig", newline=""))
            escritor = csv.DictWriter(archivo, fieldnames=campos, delimiter=";", lineterminator="\n")
            escritor.writeheader()
            escritores[nombre] = escritor

        def estadistica(fid):
            return resumen.setdefault(fid, Counter())

        def revisar(fila, motivo):
            escritores["revision_documental.csv"].writerow(fila_revision(fila, fuentes[fila["fuente_id"]], motivo))
            recuento["registros_revision"] += 1
            recuento["registros_texto_revision"] += fila["tipo_registro"] == "texto"
            por_estado[fila["estado_calidad"]] += 1
            por_motivo[motivo] += 1
            estadistica(fila["fuente_id"])["registros_revision"] += 1

        entrada = pila.enter_context(base.open(encoding="utf-8-sig", newline=""))
        for grupo in agrupar(csv.DictReader(entrada, delimiter=";"), fuentes, revisar):
            stats = estadistica(grupo.fuente_id)
            stats["grupos"] += 1
            stats["registros_texto"] += len(grupo.filas)
            recuento["grupos"] += 1
            recuento["registros_texto"] += len(grupo.filas)
            recuento["caracteres_grupos"] += len(grupo.texto)
            recuento["tokens_sin_solapamiento"] += len(enc.encode_ordinary(grupo.texto))
            for inicio, fin, cantidad, repetidos in dividir(grupo.texto, enc, config):
                fragmento, origenes = crear_fragmento(grupo, fuentes[grupo.fuente_id], inicio, fin, cantidad, repetidos, enc)
                escritores["fragmentos_documentales.csv"].writerow(fragmento)
                escritores["fragmentos_procedencia.csv"].writerows(origenes)
                textos.add(fragmento["sha256_texto"])
                recuento["fragmentos"] += 1
                recuento["relaciones_procedencia"] += len(origenes)
                recuento["tokens_fragmentos"] += cantidad
                recuento["tokens_solapados"] += repetidos
                recuento["max_tokens_observado"] = max(recuento["max_tokens_observado"], cantidad)
                stats["fragmentos"] += 1
                stats["tokens_fragmentos"] += cantidad
                if muestra[grupo.fuente_id] < 2:
                    escritores["muestra_fragmentos.csv"].writerow(fragmento)
                    muestra[grupo.fuente_id] += 1
            if recuento["grupos"] % 500 == 0:
                print(f"Fragmentación: {recuento['grupos']:,} grupos; {recuento['fragmentos']:,} fragmentos.", flush=True)
    resumen_ruta = carpeta / "resumen_fragmentos.csv.part"
    with resumen_ruta.open("w", encoding="utf-8-sig", newline="") as archivo:
        campos = ["fuente_id", "titulo", "grupos", "registros_texto", "fragmentos", "tokens_fragmentos", "registros_revision"]
        escritor = csv.DictWriter(archivo, fieldnames=campos, delimiter=";", lineterminator="\n")
        escritor.writeheader()
        for fid, stats in sorted(resumen.items()):
            escritor.writerow({"fuente_id": fid, "titulo": fuentes[fid]["titulo"],
                              **{k: stats[k] for k in campos[2:]}})
    recuento["textos_unicos"] = len(textos)
    recuento["fuentes_con_fragmentos"] = len(muestra)
    # El control final identifica una generación completa; un fallo no deja un lote validado.
    for nombre in SALIDAS:
        (carpeta / (nombre + ".part")).replace(carpeta / nombre)
    codigo = Path(__file__).with_name("fragmentacion.py")
    control = {"version": VERSION, "sha256_base": control_base["sha256_base"],
               "sha256_corpus": control_base["sha256_corpus"], "codigo_fragmentacion": huella(codigo),
               "codigo_constructor": huella(Path(__file__)), "tiktoken": version("tiktoken"),
               "modelo_embeddings_previsto": "text-embedding-3-large", "tokenizador": enc.name,
               "max_tokens": config.max_tokens, "solapamiento": config.solapamiento,
               **recuento, **{f"revision_estado:{k}": v for k, v in por_estado.items()},
               **{f"revision_motivo:{k}": v for k, v in por_motivo.items()},
               **{f"sha256:{nombre}": huella(carpeta / nombre) for nombre in SALIDAS}}
    guardar_control(carpeta / "control_fragmentos.csv", control)
    print(f"Preparados {recuento['fragmentos']:,} fragmentos y {recuento['registros_revision']:,} registros para revisión.", flush=True)
    return control


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-tokens", type=int, default=600)
    parser.add_argument("--solapamiento", type=int, default=80)
    args = parser.parse_args(argv)
    config = Configuracion(args.max_tokens, args.solapamiento)
    csv.field_size_limit(2**31 - 1)
    preparar()
    construir(config=config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
