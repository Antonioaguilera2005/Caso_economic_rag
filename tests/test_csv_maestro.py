import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook

from scripts import construir_csv_maestro as constructor
from scripts.csv_comun import CAMPOS, EscritorParte, compactar_periodos, numero
from scripts.csv_documentos import exportar_html, exportar_pdf, calidad_pdf
from scripts.csv_series import exportar_csv_simple, exportar_excel
from scripts.validar_csv_maestro import cantidad_periodos, revisar


class CSVTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        self.buffer = io.StringIO(newline="")
        self.salida = EscritorParte(self.buffer, "PRUEBA")

    def registros(self):
        return list(csv.DictReader(io.StringIO(self.buffer.getvalue()), fieldnames=CAMPOS, delimiter=";"))

    def test_numero_no_confunde_ceros_y_ausencias(self):
        self.assertEqual(numero("0"), "0")
        self.assertEqual(numero("1.234,56", coma_decimal=True), "1234.56")
        self.assertEqual(numero("-2,5", coma_decimal=True), "-2.5")
        self.assertIsNone(numero(".."))
        for invalido in ("NaN", "inf", "-Infinity", "texto"):
            with self.assertRaises(ValueError):
                numero(invalido)

    def test_ausencias_agrupadas_sin_inventar_ceros(self):
        self.salida.matriz(["2000", "2001", "2002", "2003"], ["0", ": p", "", ": p"], indicador_codigo="X")
        filas = self.registros()
        self.assertEqual(filas[0]["valor"], "0")
        self.assertEqual(self.salida.contadores["observacion"], 1)
        self.assertEqual(self.salida.contadores["valores_ausentes"], 3)
        self.assertEqual(filas[1]["periodo"], "2001|2003")
        self.assertEqual(filas[1]["banderas"], "p")

    def test_rangos_no_rellenan_huecos(self):
        self.assertEqual(compactar_periodos(["2000", "2001", "2003"]), "2000..2001|2003")
        self.assertEqual(compactar_periodos(["2020T4", "2021T1"]), "2020T4..2021T1")

    def test_valor_malformado_conserva_incidencia(self):
        self.salida.matriz(["2000"], ["inf"], indicador_codigo="X")
        fila = self.registros()[0]
        self.assertEqual(fila["tipo_registro"], "incidencia")
        self.assertEqual(fila["valor_original"], "inf")
        self.assertEqual(fila["valor"], "")

    def test_textos_con_comillas_saltos_y_separador_sobreviven(self):
        texto = 'Primera línea; "cita"\nSegunda línea con ñ y €'
        self.salida.escribir("texto", texto=texto)
        self.assertEqual(self.registros()[0]["texto"], texto)

    def test_html_conserva_titulos_y_transcripcion_anidada(self):
        ruta = self.raiz / "discurso.html"
        ruta.write_text('<nav>menú</nav><div class="transcript-inner"><h2>Crisis de 1929</h2><div><p>Primer párrafo.</p></div><p>Segundo párrafo.</p></div><footer>pie</footer>', encoding="utf-8")
        exportar_html(ruta, {"url_origen": "https://example.org/discurso"}, self.salida)
        textos = [r["texto"] for r in self.registros() if r["tipo_registro"] == "texto"]
        self.assertEqual(textos, ["Crisis de 1929", "Primer párrafo.", "Segundo párrafo."])

    def test_html_tabla_es_texto_revisable_y_no_cifra_validada(self):
        ruta = self.raiz / "tabla.html"
        ruta.write_text('<main><table><tr><th>Año</th><th>Tasa</th></tr><tr><td>2020</td><td>0</td></tr></table></main>', encoding="utf-8")
        exportar_html(ruta, {"url_origen": "https://example.org"}, self.salida)
        self.assertEqual(self.registros()[1]["texto"], "2020 | 0")
        self.assertEqual(self.salida.contadores["observacion"], 0)
        self.assertEqual(self.salida.contadores["tabla_documental"], 2)

    def test_excel_cero_nota_doble_y_fila_original(self):
        ruta = self.raiz / "inflacion.xlsx"
        libro = Workbook()
        hoja = libro.active
        hoja.title = "hcpi_m"
        hoja.append(["Country Code", "Country", "Indicator Type", 202001, 202002, "Note", "Note"])
        hoja.append(["ESP", "Spain", "Index", 0, None, "nota A", "nota B"])
        libro.save(ruta)
        exportar_excel(ruta, {"fuente_id": "WB_INFLACION"}, self.salida)
        filas = self.registros()
        self.assertEqual(self.salida.contadores["observacion"], 1)
        self.assertEqual(self.salida.contadores["valores_ausentes"], 1)
        self.assertTrue(any("nota A" in f["texto"] and "nota B" in f["texto"] for f in filas))
        self.assertEqual(next(f for f in filas if f["tipo_registro"] == "observacion")["periodo"], "2020-01")

    def test_ilo_es_no_se_cuenta_como_observacion_independiente(self):
        ruta = self.raiz / "ilo.csv"
        ruta.write_text('ref_area.label,source.label,indicator.label,sex.label,classif1.label,time,obs_value,obs_status.label\nEspaña,F,A,T,Total,2027,0,p\n', encoding="utf-8")
        exportar_csv_simple(ruta, {"fuente_id": "ILO_PARO_ES"}, self.salida)
        self.assertEqual(self.salida.contadores["observacion"], 0)
        self.assertEqual(self.registros()[0]["referencia"], "ILO_PARO")
        self.assertEqual(self.registros()[0]["valor"], "0")

    def test_ine_no_pierde_sexo_edad_y_decimal(self):
        ruta = self.raiz / "ine.csv"
        ruta.write_text('Sexo;Comunidades y Ciudades Autónomas;Edad;Periodo;Total\nMujeres;01 Andalucía;De 16 a 24;2023T4;12,5\n', encoding="utf-8-sig")
        exportar_csv_simple(ruta, {"fuente_id": "INE_EPA_PARO_65334"}, self.salida)
        fila = next(f for f in self.registros() if f["tipo_registro"] == "observacion")
        self.assertEqual((fila["sexo"], fila["edad"], fila["territorio_codigo"], fila["valor"]), ("Mujeres", "De 16 a 24", "01", "12.5"))

    def test_pdf_extraible_no_equivale_a_ocr_correcto(self):
        self.assertEqual(calidad_pdf("", "X"), "sin_texto_extraible")
        self.assertEqual(calidad_pdf("zxqw " * 100, "X"), "revisar_ocr")
        self.assertEqual(calidad_pdf("the economy and the crisis " * 30, "WB_MILAGRO_ASIA"), "revisar_ocr")

    def test_original_modificado_se_rechaza_antes_de_convertir(self):
        ruta = self.raiz / "original.csv"
        ruta.write_text("contenido modificado", encoding="utf-8")
        fuente = {"fuente_id": "X", "ruta_local": "data/raw/x.csv", "url_descarga": "https://example.org", "formato": "CSV"}
        estado = {**fuente, "bytes": ruta.stat().st_size, "sha256": "0" * 64}
        with patch.object(constructor, "destino_seguro", return_value=ruta):
            with self.assertRaisesRegex(ValueError, "huella"):
                constructor.convertir(fuente, estado, "firma", self.raiz, {})

    def test_validador_detecta_identificador_repetido(self):
        ruta = self.raiz / "duplicado.csv"
        self.salida.escribir("observacion", periodo="2020", valor="0")
        registro = self.registros()[0]
        with ruta.open("w", encoding="utf-8-sig", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=CAMPOS, delimiter=";")
            escritor.writeheader()
            escritor.writerow({"registro_id": "fuente:PRUEBA", "tipo_registro": "fuente", "fuente_id": "PRUEBA"})
            escritor.writerow(registro)
            escritor.writerow(registro)
        with self.assertRaisesRegex(ValueError, "ID repetido"):
            revisar(ruta)

    def test_conteo_independiente_de_ausencias(self):
        self.assertEqual(cantidad_periodos("1960..1962|1965"), 4)
        self.assertEqual(cantidad_periodos("2020T4..2021T1"), 2)
        self.assertEqual(cantidad_periodos("2020-12..2021-02"), 3)

    def test_jst_conserva_categorias_sin_forzarlas_a_numero(self):
        ruta = self.raiz / "jst.xlsx"
        libro = Workbook()
        libro.active.append(["year", "country", "iso", "ifs", "unemp", "peg_type", "peg_base"])
        libro.active.append([1900, "Spain", "ESP", 184, 0, "PEG", "GBR"])
        libro.save(ruta)
        exportar_excel(ruta, {"fuente_id": "JST_R6"}, self.salida)
        self.assertEqual(self.salida.contadores["observacion"], 1)
        self.assertEqual(self.salida.contadores["categoria"], 2)
        self.assertEqual([r["texto"] for r in self.registros() if r["tipo_registro"] == "categoria"], ["PEG", "GBR"])

    def test_pdf_real_no_introduce_reemplazos_en_guiones(self):
        from pypdf import PdfReader, PdfWriter
        original = Path(__file__).resolve().parents[1] / "data/raw/documentos/bde_2009.pdf"
        if not original.exists():
            self.skipTest("Requiere el original del informe BDE 2009")
        escritor = PdfWriter()
        escritor.add_page(PdfReader(original).pages[9])
        ruta = self.raiz / "pagina.pdf"
        with ruta.open("wb") as archivo:
            escritor.write(archivo)
        exportar_pdf(ruta, {"fuente_id": "BDE_2009"}, self.salida)
        fila = self.registros()[0]
        self.assertIn("economía", fila["texto"])
        self.assertNotIn("\ufffd", fila["texto"])
        self.assertEqual(fila["estado_calidad"], "texto_extraido")

    def test_descripcion_de_agregado_no_se_convierte_en_territorio(self):
        ruta = self.raiz / "agregado.xlsx"
        libro = Workbook()
        libro.active.title = "Aggregate"
        libro.active.append(["Inflation measures", "Series Name", "Description", "Aggregation", "Sample country", 1970])
        libro.active.append(["Headline CPI inflation", "HCPI_GLOBAL_MED", "Global headline CPI inflation", "Median", 193, 4.37])
        libro.save(ruta)
        exportar_excel(ruta, {"fuente_id": "WB_INFLACION"}, self.salida)
        serie = next(r for r in self.registros() if r["tipo_registro"] == "serie")
        self.assertEqual(serie["indicador_nombre"], "Global headline CPI inflation")
        self.assertEqual(serie["territorio_nombre"], "")


if __name__ == "__main__":
    unittest.main()
