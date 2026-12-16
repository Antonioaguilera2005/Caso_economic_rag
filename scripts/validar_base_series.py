"""Repite la comprobación íntegra de una base de series ya construida."""

import sqlite3

try:
    from .base_series import RUTA_BD, conectar_lectura, exportar_control_csv, validar_conexion
    from .preparar_base_documental import verificar_corpus
except ImportError:
    from base_series import RUTA_BD, conectar_lectura, exportar_control_csv, validar_conexion
    from preparar_base_documental import verificar_corpus


def main():
    _, validacion = verificar_corpus()
    # Sin row_factory: el verificador compara también las respuestas PRAGMA.
    with conectar_lectura() as conexion:
        conexion.row_factory = None
        control = dict(conexion.execute("SELECT campo,valor FROM control_ingesta"))
        if control["sha256_corpus"] != validacion["sha256_csv"]:
            raise ValueError("La base corresponde a otro contenido del corpus maestro.")
        total = validar_conexion(conexion, progreso=True)
    exportar_control_csv(RUTA_BD.parent / "validacion_series_sqlite.csv", {"resultado": "correcto",
                         "sha256_corpus": control["sha256_corpus"], **total})
    print(f"Base verificada íntegramente: {total['observacion']:,} observaciones.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
