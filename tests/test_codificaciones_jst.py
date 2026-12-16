import copy
import unittest
from unittest.mock import patch

from scripts.consulta_series import consultar_serie, calcular_cambio, ErrorConsulta
from scripts.metadatos_enriquecidos import enriquecer
from scripts.preparar_codificaciones_jst import seccion_paridades
from scripts.rag_economico import restriccion_cambio_solicitada, metadatos_documentales_explicitos, validar_redaccion
from scripts.contratos_rag import Redaccion, Afirmacion, Cita
from scripts.texto_series import texto_complemento, referencias_complemento
from tests import test_base_series


def metadatos():
    return {"jst_codificaciones": {"sha256_datos": "a" * 64, "variables": {
        "unemp": {"unidad": "indicador binario (0/1)", "tipo_medida": "binaria", "calculo_cambio_permitido": False,
                  "motivo_restriccion_cambio": "Codificación 0/1; no se calcula un crecimiento porcentual.",
                  "procedencia_unidad": [{"registro_id": "JST_WEB_VARIABLES:prueba", "ubicacion": "Peg Data", "titulo": "Fuente sintética",
                                          "cita_literal": "Peg (0-1 dummy)", "url": "https://example.org", "sha256": "b" * 64}]}}}}


class CodificacionesTests(unittest.TestCase):
    def validar_definicion(self, texto, tipo="definicion_categorica", literal=None):
        literal = literal or "(1=1, all 2-6=0); strict peg category excluding crawling pegs."
        e = {"evidencia_id": "E01", "tipo": tipo, "texto": literal, "codigos_clasificacion": ["0", "1", "2", "6"]}
        r = Redaccion(estado="respondida", afirmaciones=[Afirmacion(texto=texto, citas=[Cita(evidencia_id="E01", cita_literal=literal)])], faltante="", pregunta_aclaracion="")
        validar_redaccion(r, [e])

    def test_codigos_documentados_no_exigen_una_observacion_sql(self):
        self.validar_definicion("El código 0 agrupa las categorías 2 a 6; el código 1 representa la categoría 1.")
        with self.assertRaises(ValueError):
            self.validar_definicion("El código 0 agrupa las categorías 2 a 6.", tipo="documental")

    def test_codigos_no_permiten_introducir_porcentajes_o_fechas_sin_respaldo(self):
        for texto in ("El código 0 indica una inflación del 0 %.", "La categoría 2 tiene un crecimiento del 2 %.", "En 1980 se observó el código 0."):
            with self.assertRaises(ValueError):
                self.validar_definicion(texto)
        with self.assertRaises(ValueError):
            self.validar_definicion("En 2020 se observó el código 0 en España.", literal="En 1940-2020, (1=1, all 2-6=0); strict peg category.")

    def ficha(self):
        return {"fuente_id": "JST_R6", "indicador_codigo": "peg_strict", "territorios": [{"codigo": "ESP", "nombre": "Spain"}],
            "metadatos_complementarios": {"unidades_por_territorio": {"ESP": {"territorio_nombre": "España",
                "advertencia_interpretacion": "Límite sintético de aplicación.", "procedencia_unidad": [{"pagina": 159,
                    "registro_id": "JST_METODOLOGIA:159", "cita_literal": "Synthetic reviewed country quote.",
                    "url": "https://example.org", "sha256": "a" * 64}]}}}}

    def test_pregunta_documental_recibe_la_nota_del_codigo_y_pais_explicitos(self):
        ficha = self.ficha()
        antes = copy.deepcopy(ficha)
        notas = metadatos_documentales_explicitos("¿Qué significa peg_strict en España?", {"f": ficha})
        self.assertEqual(len(notas), 1)
        self.assertEqual(notas[0]["referencias"][0]["territorio_codigo"], "ESP")
        self.assertIn("Synthetic reviewed country quote.", notas[0]["texto"])
        self.assertIn("interpretación de la aplicación", notas[0]["texto"])
        self.assertEqual(ficha, antes)

    def test_nota_territorial_no_se_propaga_a_otro_pais_codigo_o_fuente(self):
        ficha = self.ficha()
        for pregunta in ("peg_strict en Italia", "peg en España", "¿Qué ocurre en España?"):
            self.assertEqual(metadatos_documentales_explicitos(pregunta, {"f": ficha}), [])
        self.assertEqual(metadatos_documentales_explicitos("peg_strict España", {"f": {**ficha, "fuente_id": "OTRA"}}), [])

    def test_html_excluye_scripts_y_exige_la_seccion_visible(self):
        texto = '<script>VARIABLES OVERVIEW Peg Data falso Bank Balance Sheet Ratios</script><h2>VARIABLES OVERVIEW</h2><p>Peg Data</p><p>Peg (0-1 dummy)</p><p>Bank Balance Sheet Ratios</p>'
        self.assertEqual(seccion_paridades(texto), "Peg (0-1 dummy)")
        with self.assertRaises(ValueError):
            seccion_paridades('<script>VARIABLES OVERVIEW Peg Data falso Bank Balance Sheet Ratios</script>')

    def test_unidad_binaria_exige_version_y_no_se_propaga_a_otro_indicador(self):
        serie = {"fuente_id": "JST_R6", "indicador_codigo": "unemp", "sha256_origen": "otra"}
        self.assertEqual(enriquecer(serie, metadatos()), {})
        self.assertEqual(enriquecer({**serie, "indicador_codigo": "otro", "sha256_origen": "a" * 64}, metadatos()), {})
        self.assertEqual(enriquecer({**serie, "sha256_origen": "a" * 64}, metadatos())["tipo_medida"], "binaria")

    def test_procedencia_web_y_pdf_no_se_atribuyen_a_la_misma_fuente(self):
        datos = metadatos()
        from tests.test_unidades_territoriales import revision
        territorial = revision()
        territorial["territorios"]["ESP"]["variables"]["unemp"]["unidad"] = "indicador binario (0/1)"
        datos["jst_territorios"] = territorial
        antes = copy.deepcopy(datos)
        r = enriquecer({"fuente_id": "JST_R6", "indicador_codigo": "unemp", "territorio_codigo": "ESP", "sha256_origen": "a" * 64}, datos)
        self.assertEqual(referencias_complemento(r), ["JST_WEB_VARIABLES:prueba", "JST_METODOLOGIA:42"])
        texto = "\n".join(texto_complemento(r))
        self.assertIn("Peg Data: Peg (0-1 dummy)", texto)
        self.assertIn("página PDF 42: GDP (billions CAD)", texto)
        self.assertEqual(datos, antes)

    def test_tipo_de_cambio_no_se_confunde_con_crecimiento_del_codigo(self):
        complemento = metadatos()["jst_codificaciones"]["variables"]["unemp"]
        self.assertIsNone(restriccion_cambio_solicitada("¿Qué indican peg y peg_strict sobre el tipo de cambio?", complemento))
        self.assertIsNone(restriccion_cambio_solicitada("¿Estos códigos son porcentajes?", complemento))
        self.assertIsNotNone(restriccion_cambio_solicitada("Calcula el crecimiento porcentual de peg", complemento))
        self.assertIn("ordinal", restriccion_cambio_solicitada("cambio porcentual", {"calculo_cambio_permitido": False}))

    def test_cero_se_conserva_y_la_restriccion_binaria_no_se_llama_ordinal(self):
        fixture = test_base_series.BaseSeriesTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.cx.execute("UPDATE observaciones SET valor='0',valor_original='0' WHERE fuente_id='JST_R6'")
        with patch("scripts.consulta_series.cargar_metadatos", return_value=metadatos()):
            r = consultar_serie(fixture.lectura(), "JST_R6", "unemp", "1900", "1901", territorio_codigo="ESP")
        self.assertEqual(r["resultados"][0]["valor"], "0")
        self.assertEqual(r["resultados"][0]["estado_resultado"], "disponible")
        self.assertEqual(r["resultados"][1]["estado_resultado"], "sin_registro_en_corpus")
        with self.assertRaises(ErrorConsulta) as error:
            calcular_cambio(r, "1900", "1900")
        self.assertIn("0/1", str(error.exception))
        self.assertNotIn("ordinal", str(error.exception))
