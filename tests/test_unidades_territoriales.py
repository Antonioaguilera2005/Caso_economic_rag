import copy
import hashlib
import unittest
from unittest.mock import patch

from scripts.contratos_rag import Seleccion
from scripts.metadatos_enriquecidos import enriquecer
from scripts.preparar_unidades_territoriales import complemento_territorial, validar, combinar_curaciones
from scripts.rag_economico import Rag, SinEvidenciaNumerica
from scripts.texto_series import texto_complemento, referencias_complemento
from tests import test_base_series


def revision():
    texto = "GDP (billions CAD)"
    return {"esquema": "economic-rag-unidades-territoriales-v1", "fuente_id": "JST_R6",
        "sha256_datos": "a" * 64, "sha256_definicion": "b" * 64, "url_definicion": "https://example.org/revision",
        "paginas": {"42": hashlib.sha256(texto.encode()).hexdigest()},
        "evidencias": {"unidad": {"pagina": 42, "cita_literal": texto}},
        "territorios": {"ESP": {"nombre": "Ámbito sintético", "advertencia_interpretacion": "Unidad sintética; no convertir.",
            "variables": {"unemp": {"unidad": "unidad territorial sintética", "factor_escala": "1000000000", "evidencia_ids": ["unidad"]}}}}}


class TerritorialTests(unittest.TestCase):
    def serie(self, **campos):
        return {"fuente_id": "JST_R6", "indicador_codigo": "unemp", "sha256_origen": "a" * 64, **campos}

    def test_la_ficha_global_no_hereda_la_unidad_de_un_pais(self):
        datos = revision()
        antes = copy.deepcopy(datos)
        r = complemento_territorial(self.serie(), datos)
        self.assertNotIn("unidad", r)
        self.assertEqual(r["unidades_por_territorio"]["ESP"]["factor_escala"], "1000000000")
        r["unidades_por_territorio"]["ESP"]["procedencia_unidad"][0]["cita_literal"] = "alterada"
        self.assertEqual(datos, antes)

    def test_otro_pais_o_version_no_reciben_la_unidad_revisada(self):
        for cambios in ({"territorio_codigo": "DEU"}, {"territorio_codigo": "ESP", "sha256_origen": "otra"}, {"indicador_codigo": "otro"}):
            self.assertEqual(complemento_territorial(self.serie(**cambios), revision()), {})

    def test_la_unidad_territorial_prevalece_sin_perder_la_definicion_general(self):
        metadatos = {"jst": {"sha256_datos": "a" * 64, "sha256_definicion": "b" * 64,
            "url_definicion": "https://example.org", "variables": {"unemp": {"unidad": "unidad genérica",
                "registro_id": "JST_METODOLOGIA:6", "nombre_original": "Synthetic label"}}},
            "jst_territorios": revision()}
        r = enriquecer(self.serie(territorio_codigo="ESP"), metadatos)
        self.assertEqual(r["unidad"], "unidad territorial sintética")
        self.assertEqual(referencias_complemento(r), ["JST_METODOLOGIA:6", "JST_METODOLOGIA:42"])
        self.assertIn("GDP (billions CAD)", "\n".join(texto_complemento(r)))

    def test_exige_el_texto_y_la_cita_revisados(self):
        datos = revision()
        validar(datos, {42: "GDP (billions CAD)"})
        with self.assertRaisesRegex(ValueError, "Cambió"):
            validar(datos, {42: "GDP (millions CAD)"})
        datos["evidencias"]["unidad"]["cita_literal"] = "GDP (millions CAD)"
        with self.assertRaisesRegex(ValueError, "Cita"):
            validar(datos, {42: "GDP (billions CAD)"})

    def test_evidencias_inexistentes_no_se_aceptan(self):
        datos = revision()
        datos["territorios"]["ESP"]["variables"]["unemp"]["evidencia_ids"] = ["inventada"]
        with self.assertRaisesRegex(ValueError, "evidencias"):
            validar(datos, {42: "GDP (billions CAD)"})

    def test_ampliacion_no_sustituye_una_unidad_revisada_ni_mezcla_versiones(self):
        base = revision()
        base["limites"], base["metodo_revision"] = [], "Revisión sintética."
        ampliacion = copy.deepcopy(base)
        ampliacion["territorios"]["ESP"]["variables"]["unemp"]["unidad"] = "otra unidad"
        with self.assertRaisesRegex(ValueError, "silenciosamente"):
            combinar_curaciones(base, ampliacion)
        ampliacion = copy.deepcopy(base)
        ampliacion["sha256_datos"] = "otra versión"
        with self.assertRaisesRegex(ValueError, "originales distintos"):
            combinar_curaciones(base, ampliacion)

    def test_ampliacion_admite_otro_pais_sin_mutar_la_revision_original(self):
        base = revision()
        base["limites"], base["metodo_revision"] = [], "Revisión sintética."
        antes = copy.deepcopy(base)
        ampliacion = copy.deepcopy(base)
        ampliacion["territorios"]["JPN"] = ampliacion["territorios"].pop("ESP")
        ampliacion["territorios"]["JPN"]["variables"]["unemp"]["factor_escala"] = "1000000000000"
        validar(ampliacion, {42: "GDP (billions CAD)"})
        r = combinar_curaciones(base, ampliacion)
        self.assertEqual(set(r["territorios"]), {"ESP", "JPN"})
        self.assertEqual(base, antes)


class SeleccionTerritorialTests(unittest.TestCase):
    def setUp(self):
        self.fixture = test_base_series.BaseSeriesTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.metadatos = {"jst_territorios": revision()}
        global_ = complemento_territorial({"sha256_origen": "a" * 64, "indicador_codigo": "unemp"}, revision())
        self.ficha = {"fuente_id": "JST_R6", "indicador_codigo": "unemp", "frecuencia": "A", "unidad": "unidad genérica",
                      "anio_base": "", "clasificaciones": {}, "territorios": [{"codigo": "ESP", "nombre": "Spain"}],
                      "metadatos_complementarios": global_}
        self.seleccion = Seleccion(ficha_id="f", territorio="ESP", desde="1900", hasta="1900", sexo=None, edad=None,
                                   fuente_estadistica=None, serie_id=None, calcular_cambio=False)

    def ejecutar(self):
        # Rag aplica closing() a esta conexión; SQLite permite close() reiterado en el cleanup.
        with patch("scripts.consulta_series.cargar_metadatos", return_value=self.metadatos), \
             patch("scripts.rag_economico.conectar_lectura", return_value=self.fixture.lectura()):
            return object.__new__(Rag).ejecutar_consulta(self.seleccion, {"f": self.ficha})

    def test_rag_resuelve_unidad_territorial_y_conserva_seleccion_fisica(self):
        resultado = self.ejecutar()["resultado"]
        self.assertEqual(resultado["serie"]["unidad"], "unidad territorial sintética")
        self.assertEqual(resultado["resultados"][0]["valor"], "1.2345678901234567890123456789")
        self.assertEqual(resultado["consultas"][0]["parametros"]["unidad"], "")
        self.assertIn("JST_METODOLOGIA:42", resultado["resultados"][0]["referencias_metadatos_complementarios"])

    def test_unidad_pendiente_sigue_bloqueada_en_rag(self):
        self.ficha["unidad"] = ""
        self.ficha["metadatos_complementarios"] = {}
        self.metadatos = {}
        with self.assertRaises(SinEvidenciaNumerica):
            self.ejecutar()
