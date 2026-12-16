"""Pruebas de errores que podrían convertir una descarga en evidencia falsa."""

import csv
import gzip
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from scripts import descargar_fuentes as descargas
from scripts import auditar_corpus as auditoria
from scripts.auditar_corpus import auditar_csv, auditar_tsv_gz, numero_finito


class AuditoriaFuentesTests(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.raiz = Path(self.temporal.name)

    def test_cero_y_ausencia_son_distintos(self):
        self.assertEqual(numero_finito("0"), 0)
        self.assertEqual(numero_finito("-2,5", decimal_coma=True), -2.5)
        for ausente in ("", "..", ":", "NA", "."):
            self.assertIsNone(numero_finito(ausente))
        for invalido in ("NaN", "inf", "-Infinity", "texto"):
            with self.assertRaises(ValueError):
                numero_finito(invalido)

    def test_ine_coma_decimal_y_valores_ausentes(self):
        ruta = self.raiz / "ine.csv"
        ruta.write_text("Periodo;Total\n2023T1;12,5\n2023T2;0\n2023T3;..\n", encoding="utf-8-sig")
        descargas.validar_formato(ruta, "CSV")
        resultado = auditar_csv(ruta)
        self.assertEqual(resultado["valores_numericos_finitos"], 2)
        self.assertEqual(resultado["valores_ausentes"], 1)

    def test_csv_truncado_no_se_acepta(self):
        ruta = self.raiz / "truncado.csv"
        ruta.write_text("time,obs_value,ref_area\n2020,1,ESP\n2021,2\n", encoding="utf-8")
        with self.assertRaises((ValueError, csv.Error)):
            auditar_csv(ruta)

    def test_gzip_preserva_banderas_y_ausencias(self):
        ruta = self.raiz / "eurostat.tsv.gz"
        with gzip.open(ruta, "wt", encoding="utf-8") as archivo:
            archivo.write("freq,unit,geo\\TIME_PERIOD\t2020\t2021\nA,PC_GDP,ES\t0 p\t: b\n")
        resultado = auditar_tsv_gz(ruta)
        self.assertEqual(resultado["valores_numericos_finitos"], 1)
        self.assertEqual(resultado["valores_ausentes"], 1)
        self.assertEqual(resultado["banderas"], {"p": 1, "b": 1})

    def test_html_no_puede_pasarse_por_tabla(self):
        ruta = self.raiz / "error.csv"
        ruta.write_text('<html><title>Error</title>a,b</html>', encoding="utf-8")
        with self.assertRaises(ValueError):
            descargas.validar_formato(ruta, "CSV")

    def test_muestra_no_rechaza_caracter_utf8_cortado(self):
        ruta = self.raiz / "valido.csv"
        ruta.write_bytes(b"a,b\n" + b"x" * 8187 + "é\n".encode("utf-8"))
        descargas.validar_formato(ruta, "CSV")

    def test_catalogo_rechaza_rutas_fuera_y_destinos_repetidos(self):
        with patch.object(descargas, "RAIZ", self.raiz):
            with self.assertRaises(ValueError):
                descargas.destino_seguro("../fuera.csv")
            recurso = {"fuente_id": "A", "ruta_local": "data/raw/a.csv", "url_descarga": "https://example.org/a"}
            with self.assertRaises(ValueError):
                descargas.validar_catalogo([recurso, {**recurso, "fuente_id": "B"}])

    def test_enlace_firmado_no_guarda_query_temporal(self):
        self.assertEqual(descargas.url_estable("https://example.org/a?X-Amz-Signature=temporal&X-Amz-Date=fecha"), "https://example.org/a")
        self.assertEqual(descargas.url_estable("https://example.org/a?id=123&lang=es"), "https://example.org/a?id=123&lang=es")

    def test_http_202_no_es_descarga_completada(self):
        recurso = {"fuente_id": "A", "ruta_local": "data/raw/a.csv", "url_descarga": "https://example.org/a", "formato": "CSV"}
        respuesta = MagicMock()
        respuesta.__enter__.return_value = respuesta
        respuesta.status = 202
        with patch.object(descargas, "RAIZ", self.raiz), patch.object(descargas, "urlopen", return_value=respuesta):
            with self.assertRaisesRegex(ValueError, "202"):
                descargas.descargar(recurso, {}, "2026-12-02", None, 1024)
        self.assertFalse((self.raiz / recurso["ruta_local"]).exists())
        self.assertFalse(list(self.raiz.rglob("*.part")))

    def test_inventario_no_inventa_archivo_para_error(self):
        estado, inventario = self.raiz / "estado.json", self.raiz / "inventario.csv"
        catalogo = [{"fuente_id": "A", "ruta_local": "data/raw/a.csv"}]
        with patch.object(descargas, "ESTADO", estado), patch.object(descargas, "INVENTARIO", inventario):
            descargas.guardar_registro(catalogo, {"A": {"estado": "error_descarga", "error": "HTTP 403"}})
        with inventario.open(encoding="utf-8", newline="") as archivo:
            fila = next(csv.DictReader(archivo))
        self.assertEqual(fila["ruta_local"], "")
        self.assertEqual(fila["sha256"], "")
        self.assertEqual(fila["fecha_descarga"], "")
        self.assertEqual(json.loads(estado.read_text(encoding="utf-8"))["A"]["estado"], "error_descarga")

    def test_error_de_imagen_no_descarta_texto_pdf(self):
        pagina = MagicMock()
        pagina.extract_text.return_value = "Texto de prueba"
        pagina.images.__len__.side_effect = ImportError("Dependencia de imagen ausente")
        lector = MagicMock()
        lector.pages = [pagina]
        with patch.object(auditoria, "RAIZ", self.raiz), patch.object(auditoria, "PdfReader", return_value=lector):
            resultado = auditoria.auditar_pdf(self.raiz / "archivo.pdf", "PRUEBA")
        self.assertEqual(resultado["paginas_examinadas"], 1)
        self.assertEqual(resultado["errores_paginas"], [])
        self.assertEqual(len(resultado["errores_imagenes"]), 1)

    def test_pdf_con_error_registra_lector_alternativo(self):
        pagina = MagicMock()
        pagina.extract_text.side_effect = ValueError("Limite de tokens del lector")
        with patch.object(auditoria.pdfplumber, "open") as abrir:
            abrir.return_value.__enter__.return_value.pages[0].extract_text.return_value = "Texto recuperado de la pagina"
            texto, motor, motivo = auditoria.extraer_texto_pagina(pagina, Path("libro.pdf"), 77)
        self.assertIn("recuperado", texto)
        self.assertEqual(motor, "pdfplumber")
        self.assertIn("tokens", motivo)
        abrir.assert_called_once_with(Path("libro.pdf"), pages=[77])


if __name__ == "__main__":
    unittest.main()
