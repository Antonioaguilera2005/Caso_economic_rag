import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.busqueda_local import buscar, crear_indice, entradas_catalogo, expresion_consulta
from scripts.metadatos_enriquecidos import enriquecer
from scripts.preparar_metadatos import leer_diccionario
from scripts.consulta_series import consultar_serie, calcular_cambio, ErrorConsulta
from scripts.embeddings_piloto import Cache
from scripts.preparar_vectores_completos import planificar_lotes, descripcion_semantica
from tests import test_base_series


class MetadatosTests(unittest.TestCase):
    def test_diccionario_oficial_con_lineas_vacias_y_crlf(self):
        self.assertEqual(leer_diccionario("ES\tSpain\r\r\n\r\nFR\tFrance\n"), {"ES": "Spain", "FR": "France"})

    def test_diccionario_rechaza_html_vacio_y_codigos_duplicados(self):
        for texto in ("", "<html>Error</html>", "ES\tSpain\nES\tOtra etiqueta\n"):
            with self.assertRaises(ValueError):
                leer_diccionario(texto)

    def test_definicion_jst_exige_la_version_del_dato(self):
        metadatos = {"jst": {"sha256_datos": "a", "sha256_definicion": "b", "url_definicion": "https://example.org",
                             "variables": {"unemp": {"nombre_original": "Unemployment", "unidad": "%"}}}}
        serie = {"fuente_id": "JST_R6", "indicador_codigo": "unemp", "sha256_origen": "otra"}
        self.assertEqual(enriquecer(serie, metadatos), {})
        self.assertEqual(enriquecer({**serie, "sha256_origen": "a"}, metadatos)["unidad"], "%")
        self.assertEqual(serie["sha256_origen"], "otra")

    def test_eurostat_no_inventa_etiquetas_de_codigos_desconocidos(self):
        e = {"eurostat": {"huellas_datos": {"ESTAT_X": "a"}, "diccionarios": {"geo": {"ES": "Spain"}},
                           "procedencia": {"geo": {"url": "https://example.org"}}}}
        s = {"fuente_id": "ESTAT_X", "sha256_origen": "a", "texto": "geo: ES\nunit: DESCONOCIDA"}
        r = enriquecer(s, e)
        self.assertEqual(r["territorio_etiqueta"], "Spain")
        self.assertNotIn("unidad_etiqueta", r)
        self.assertEqual(enriquecer(s, {}), {})


class ConsultaComplementadaTests(unittest.TestCase):
    # La fixture base contiene una observación JST sin serie_id, unidad ni nombre en el original.
    def setUp(self):
        self.fixture = test_base_series.BaseSeriesTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def metadatos(self, unidad="%"):
        return {"jst": {"sha256_datos": "a" * 64, "sha256_definicion": "b" * 64, "url_definicion": "https://example.org",
                        "variables": {"unemp": {"nombre_original": "Unemployment rate", "unidad": unidad,
                            "registro_id": "JST_METODOLOGIA:6", "pagina": 6}}}}

    def test_unidad_completada_no_rompe_la_seleccion_del_registro_original(self):
        with patch("scripts.consulta_series.cargar_metadatos", return_value=self.metadatos()):
            r = consultar_serie(self.fixture.lectura(), "JST_R6", "unemp", "1900", "1900", territorio_codigo="ESP", filtros={"unidad": "%"})
        self.assertEqual(r["resultados"][0]["valor"], "1.2345678901234567890123456789")
        self.assertEqual(r["resultados"][0]["unidad"], "%")
        self.assertEqual(r["consultas"][0]["parametros"]["unidad"], "")
        self.assertIn("[JST_METODOLOGIA:6]", r["texto_evidencia"])

    def test_no_calcula_variaciones_de_indicadores_binarios(self):
        with patch("scripts.consulta_series.cargar_metadatos", return_value=self.metadatos("indicador binario (0/1)")):
            r = consultar_serie(self.fixture.lectura(), "JST_R6", "unemp", "1900", "1900", territorio_codigo="ESP")
        with self.assertRaisesRegex(ErrorConsulta, "codifica"):
            calcular_cambio(r, "1900", "1900")


class BusquedaTests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        self.addCleanup(self.c.close)
        def entrada(tipo, texto, referencia, titulo=""):
            return {"tipo": tipo, "texto": texto, "titulo": titulo, "claves": "", "referencia": referencia}
        crear_indice(self.c, [
            entrada("documental", "Banking panic and unemployment during the Great Depression.", {"fragmento_id": "f:1"}),
            entrada("documental", "Banking panic and unemployment during the Great Depression.", {"fragmento_id": "f:2"}),
            entrada("datos", "Unemployment rate by country. Query the numerical database for values.", {"ficha_id": "i:1"}),
            entrada("documental", "Consumer prices and oil shocks.", {"fragmento_id": "f:3"})], {})

    def test_localiza_en_ingles_con_pregunta_en_espanol_y_conserva_citas_duplicadas(self):
        r = buscar(self.c, "pánicos bancarios y depresión", tipo="documental")
        self.assertEqual(len(r["resultados"]), 1)
        self.assertEqual({e["fragmento_id"] for e in r["resultados"][0]["referencias"]}, {"f:1", "f:2"})
        self.assertFalse(r["api_utilizada"])
        self.assertEqual(r["estado"], "candidatos_requieren_verificacion")

    def test_los_filtros_no_mezclan_fichas_con_pasajes(self):
        r = buscar(self.c, "desempleo", tipo="datos")
        self.assertEqual(len(r["resultados"]), 1)
        self.assertEqual(r["resultados"][0]["tipo"], "datos")

    def test_sintaxis_sql_fts_y_comillas_no_se_ejecutan(self):
        buscar(self.c, '\"; DROP TABLE documentos; -- OR NEAR(unemployment)')
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM documentos").fetchone()[0], 3)
        self.assertIn('"unemployment"', expresion_consulta("desempleo"))

    def test_no_confunde_resultados_con_evidencia_suficiente(self):
        r = buscar(self.c, "unemployment in 2035")
        self.assertTrue(r["resultados"])
        self.assertEqual(r["estado"], "candidatos_requieren_verificacion")
        self.assertNotIn("respuesta", r)

    def test_consultas_vacias_largas_o_limites_invalidos_fallan(self):
        for pregunta in ("", "y de la", "x" * 4001):
            with self.assertRaises(ValueError):
                buscar(self.c, pregunta)
        with self.assertRaises(ValueError):
            buscar(self.c, "inflación", limite=0)

    def test_fichas_sin_valores_no_entran_en_la_busqueda_de_datos(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "catalogo.json"
            p.write_text(json.dumps({"fichas": [{"estado_cobertura": "solo_catalogo_sin_valores"}]}), encoding="utf-8")
            self.assertEqual(list(entradas_catalogo(p)), [])


class PreparacionSemanticaTests(unittest.TestCase):
    def test_lotes_sin_perder_entradas_ni_superar_limites(self):
        entradas = [{"clave_cache": str(i), "tokens": 600} for i in range(130)]
        lotes = planificar_lotes(entradas)
        self.assertEqual([k for lote in lotes for k in lote["claves"]], [e["clave_cache"] for e in entradas])
        self.assertTrue(all(lote["tokens"] <= 37000 for lote in lotes))
        self.assertEqual(sum(lote["tokens"] for lote in lotes), 130 * 600)
        self.assertEqual(planificar_lotes([]), [])
        with self.assertRaises(ValueError):
            planificar_lotes([{"clave_cache": "x", "tokens": 8193}])

    def test_cache_solo_lectura_no_permite_crear_ni_modificar_tablas(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "cache.sqlite"
            cache = Cache(ruta)
            cache.close()
            cache = Cache(ruta, solo_lectura=True)
            try:
                with self.assertRaises(sqlite3.OperationalError):
                    cache.cx.execute("CREATE TABLE no_debe_crearse(x)")
            finally:
                cache.close()

    def test_descripcion_semantica_conserva_definicion_y_no_vuelca_la_cobertura_como_evidencia(self):
        ficha = {"titulo_fuente": "Instituto", "fuente_id": "X", "nombres_originales": ["Inflation"],
                 "indicador_codigo": "INF", "unidad": "%", "frecuencia": "A", "anio_base": "",
                 "filtros_a_concretar": ["territorio"], "clasificaciones": {}, "dimensiones_originales": {"geo": ["ZZ"]},
                 "definiciones_originales": [{"registro_id": "X:M", "texto": "Original definition."}],
                 "cobertura": {"registros_numericos": 999999999}, "territorios": [{"codigo": "ZZ", "nombre": "Ámbito de prueba"}]}
        texto = descripcion_semantica(ficha)
        self.assertIn("Original definition.", texto)
        self.assertIn("[X:M]", texto)
        self.assertNotIn("999999999", texto)
        self.assertNotIn("Ámbito de prueba", texto)
        self.assertIn("consulta reproducible", texto)


if __name__ == "__main__":
    unittest.main()
