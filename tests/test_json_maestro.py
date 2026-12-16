import csv
import hashlib
import json
import sqlite3
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import ijson

from scripts.base_series import crear_indices, validar_conexion
from scripts.construir_base_series import importar
from scripts.construir_json_maestro import escribir, guardar_json
from scripts.csv_comun import CAMPOS
from scripts.descargar_fuentes import huella
from scripts.fragmentacion import CAMPOS_FRAGMENTOS, CAMPOS_PROCEDENCIA
from scripts.json_corpus import (actualizar_digest, iterar_registros, objeto_fragmento, restaurar_fragmento,
                                 restaurar_registro, serializar_registro, verificar_json_maestro)
from scripts.preparar_base_documental import preparar, verificar_corpus
from scripts.validar_json_maestro import revisar


def fila(**campos):
    return {**dict.fromkeys(CAMPOS, ""), **campos}


class JSONMaestroTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        self.csv = self.raiz / "corpus_maestro.csv"
        self.json = self.raiz / "corpus_maestro.json"
        self.fuentes = [fila(registro_id=f"fuente:{fid}", tipo_registro="fuente", fuente_id=fid,
                             estado_calidad="descargada" if fid != "P" else "candidata", sha256_origen="a" * 64)
                        for fid in ("X", "Y", "P")]
        self.filas = self.fuentes + [
            fila(registro_id="X:1", tipo_registro="observacion", fuente_id="X", indicador_codigo="I", territorio_codigo="ES",
                 periodo="2020", frecuencia="A", valor="0.12345678901234567890123456789", valor_original="0.12345678901234567890123456789"),
            fila(registro_id="X:2", tipo_registro="ausencia", fuente_id="X", periodo="2021..2022", cantidad="2", valor_original=":"),
            fila(registro_id="X:3", tipo_registro="texto", fuente_id="X", texto='Texto; "cita"\nEspa\u00f1a y \u20ac', ubicacion="pagina 1"),
            fila(registro_id="Y:1", tipo_registro="serie", fuente_id="Y", serie_id="s:1"),
            fila(registro_id="Y:2", tipo_registro="observacion", fuente_id="Y", serie_id="s:1", periodo="2020", valor="0", valor_original="0"),
        ]
        with self.csv.open("w", encoding="utf-8-sig", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=CAMPOS, delimiter=";")
            escritor.writeheader()
            escritor.writerows(self.filas)
        self.contextos = {f: {"catalogo": {"temas": ["historia", "crisis"]}, "adquisicion": {"bytes": 42}} for f in ("X", "Y", "P")}
        self.fragmento = {**dict.fromkeys(CAMPOS_FRAGMENTOS, ""), "fragmento_id": "f:1", "fuente_id": "X", "texto": self.filas[5]["texto"],
                          "tokens": "8", "tokens_solapados": "0", "inicio_grupo": "0", "fin_grupo": "24"}
        self.procedencia = {"fragmento_id": "f:1", "registro_id": "X:3", "fuente_id": "X", "ubicacion": "pagina 1",
                            "inicio_fragmento": "0", "fin_fragmento": "24", "inicio_registro": "0", "fin_registro": "24"}
        fragmentos = {"X": [objeto_fragmento(self.fragmento, [self.procedencia])]}
        self.control = escribir(self.csv, self.json, self.contextos, fragmentos, "2026-12-14", huella(self.csv))
        df, dp = hashlib.sha256(), hashlib.sha256()
        actualizar_digest(df, [self.fragmento[k] for k in CAMPOS_FRAGMENTOS])
        actualizar_digest(dp, [self.procedencia[k] for k in CAMPOS_PROCEDENCIA])
        self.control.update(sha256_csv_origen=huella(self.csv), ausencias_representadas=2, fragmentos=1,
                            relaciones_procedencia=1, sha256_filas_fragmentos=df.hexdigest(), sha256_filas_procedencia=dp.hexdigest(),
                            archivos_convertidos=2, sha256_json=huella(self.json), bytes_json=self.json.stat().st_size)

    def publicar_control(self):
        resultado = revisar(self.json, self.control)
        guardar_json(self.raiz / "control_json_maestro.json", self.control)
        guardar_json(self.raiz / "validacion_json_maestro.json", {"resultado": "correcto", "sha256_json": self.control["sha256_json"], **resultado})

    def test_json_unico_con_numeros_y_campos_exactos(self):
        with self.json.open(encoding="utf-8") as archivo:
            objeto = json.load(archivo, parse_float=Decimal)
        self.assertEqual(len(objeto["fuentes"]), 3)
        self.assertEqual(objeto["fuentes"][0]["registros"][1]["valor"], Decimal(self.filas[3]["valor"]))
        recuperadas = {f["registro_id"]: f for f in iterar_registros(self.json)}
        self.assertEqual(recuperadas, {f["registro_id"]: f for f in self.filas})
        self.assertTrue(revisar(self.json, self.control)["todos_los_campos_equivalentes"])

    def test_decimales_exponentes_enteros_grandes_y_cero(self):
        for numero in ("0", "9007199254740993", "1e-25", "+0001.2300", "-0.00"):
            f = fila(registro_id="X:1", tipo_registro="observacion", fuente_id="X", valor=numero)
            objeto = json.loads(serializar_registro(f), parse_float=Decimal)
            self.assertNotIsInstance(objeto["valor"], str)
            self.assertEqual(restaurar_registro(objeto), f)

    def test_ausencia_se_distingue_de_cero_y_campos_vacios(self):
        ausente = json.loads(serializar_registro(self.filas[4]))
        cero = json.loads(serializar_registro(self.filas[-1]))
        self.assertNotIn("valor", ausente)
        self.assertEqual(ausente["cantidad"], 2)
        self.assertEqual(cero["valor"], 0)
        self.assertEqual(restaurar_registro(ausente)["valor"], "")

    def test_rechaza_numero_incoherente_booleano_o_flotante_redondeado(self):
        objeto = json.loads(serializar_registro(self.filas[3]), parse_float=Decimal)
        for valor in (False, 0.123, Decimal("999")):
            with self.assertRaises(ValueError):
                restaurar_registro({**objeto, "valor": valor})
        for valor in ("NaN", "Infinity", "-Infinity"):
            with self.assertRaises(ValueError):
                serializar_registro({**self.filas[3], "valor": valor})

    def test_unicode_comillas_y_saltos_se_conservan(self):
        original = self.filas[5]
        self.assertEqual(restaurar_registro(json.loads(serializar_registro(original))), original)

    def test_fragmentos_y_procedencia_tienen_enteros_sin_perder_referencias(self):
        objeto = objeto_fragmento(self.fragmento, [self.procedencia])
        self.assertIsInstance(objeto["tokens"], int)
        self.assertIsInstance(objeto["procedencia"][0]["inicio_registro"], int)
        self.assertEqual(restaurar_fragmento(objeto), (self.fragmento, [self.procedencia]))

    def test_json_temporal_tambien_se_lee_como_json(self):
        temporal = self.raiz / "copia.json.part"
        temporal.write_bytes(self.json.read_bytes())
        self.assertEqual(len(list(iterar_registros(temporal))), len(self.filas))
        self.assertEqual(revisar(temporal, self.control)["filas"], len(self.filas))

    def test_mismo_conteo_con_cifra_alterada_no_pasa_la_validacion(self):
        texto = self.json.read_text(encoding="utf-8")
        self.json.write_text(texto.replace('"valor_original":"0"', '"valor_original":"1"', 1), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "exactamente"):
            revisar(self.json, self.control)

    def test_contexto_de_fuente_alterado_no_pasa_la_validacion(self):
        self.json.write_text(self.json.read_text(encoding="utf-8").replace('"bytes":42', '"bytes":43', 1), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "contexto"):
            revisar(self.json, self.control)

    def test_truncamiento_o_jsonl_se_rechazan(self):
        original = self.json.read_bytes()
        for datos in (original[:-10], original + b'\n{"extra":true}\n'):
            self.json.write_bytes(datos)
            with self.assertRaises((ValueError, ijson.JSONError)):
                revisar(self.json, self.control)

    def test_preparacion_documental_usa_json_aunque_no_exista_csv(self):
        self.publicar_control()
        self.csv.unlink()
        ruta, validacion = verificar_corpus(self.raiz)
        self.assertEqual(ruta, self.json)
        self.assertEqual(validacion["formato"], "JSON")
        control = preparar(self.raiz)
        self.assertEqual(control["archivo_corpus"], "corpus_maestro.json")
        self.assertEqual(control["tipo:texto"], 1)

    def test_sqlite_se_puede_reconstruir_desde_json_sin_csv(self):
        self.publicar_control()
        self.csv.unlink()
        ruta, validacion = verificar_json_maestro(self.raiz)
        cx = sqlite3.connect(":memory:")
        self.addCleanup(cx.close)
        importar(cx, ruta, validacion, lote=2)
        cx.commit()
        crear_indices(cx)
        cx.commit()
        self.assertEqual(validar_conexion(cx)["observacion"], 2)
        self.assertEqual(cx.execute("SELECT valor FROM observaciones WHERE registro_id='X:1'").fetchone()[0], self.filas[3]["valor"])


if __name__ == "__main__":
    unittest.main()
