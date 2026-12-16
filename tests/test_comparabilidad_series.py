"""Cambios de cobertura y método no se confunden con cambios económicos."""

import csv
import json
import unittest
from unittest.mock import patch

from scripts.consulta_series import consultar_serie, calcular_cambio, exportar_resultado, ErrorConsulta
from scripts.preparar_unidades_territoriales import validar
from scripts.rag_economico import resumir_serie
from scripts.texto_series import notas_del_periodo, texto_notas_periodo
from tests import test_base_series
from tests.test_unidades_territoriales import revision


def nota(desde=1900, hasta=1900, valor="dos territorios"):
    return {"desde": desde, "hasta": hasta, "campo": "ambito_territorial", "valor": valor,
            "descripcion": "La fuente de este tramo cubre dos territorios conjuntamente.", "evidencia_ids": ["unidad"]}


def curacion():
    d = revision()
    d["territorios"]["ESP"]["variables"]["unemp"]["notas_por_periodo"] = [nota()]
    return d


class NotasPeriodoTests(unittest.TestCase):
    def test_notas_invalidas_se_rechazan_antes_de_publicar_metadatos(self):
        for cambios in ({"desde": True}, {"desde": 1901}, {"hasta": 2021}, {"campo": "moneda_inventada"},
                        {"valor": " "}, {"descripcion": ""}, {"evidencia_ids": ["inexistente"]}):
            with self.subTest(cambios=cambios):
                d = curacion()
                d["territorios"]["ESP"]["variables"]["unemp"]["notas_por_periodo"][0].update(cambios)
                with self.assertRaises(ValueError):
                    validar(d, {42: "GDP (billions CAD)"})

    def test_notas_contradictorias_en_un_mismo_anio_no_se_admiten(self):
        d = curacion()
        notas = d["territorios"]["ESP"]["variables"]["unemp"]["notas_por_periodo"]
        notas.append(nota(1900, 1901, "un territorio"))
        with self.assertRaisesRegex(ValueError, "solapados"):
            validar(d, {42: "GDP (billions CAD)"})
        notas[0]["hasta"] = 1899
        notas[0]["desde"] = 1890
        validar(d, {42: "GDP (billions CAD)"})

    def test_limites_inclusivos_no_extienden_la_nota_a_otro_periodo(self):
        c = {"notas_por_periodo": [nota(1950, 1997)], "procedencia_unidad": [{"evidencia_id": "unidad", "registro_id": "p:35"}]}
        for anio in (1950, 1997):
            self.assertEqual(notas_del_periodo(c, str(anio), "A")[0]["referencias"], ["p:35"])
        for periodo, frecuencia in (("1949", "A"), ("1998", "A"), ("1950T1", "T")):
            self.assertEqual(notas_del_periodo(c, periodo, frecuencia), [])
        self.assertIn("1950–1997", "\n".join(texto_notas_periodo(c)))


class ConsultaNotasTests(unittest.TestCase):
    def setUp(self):
        self.base = test_base_series.BaseSeriesTests()
        self.base.setUp()
        self.addCleanup(self.base.doCleanups)

    def test_consulta_une_nota_y_cita_sin_alterar_seleccion_o_valor(self):
        with patch("scripts.consulta_series.cargar_metadatos", return_value={"jst_territorios": curacion()}):
            r = consultar_serie(self.base.lectura(), "JST_R6", "unemp", "1899", "1901", territorio_codigo="ESP")
        self.assertEqual(r["resultados"][0]["contexto_comparabilidad"], [])
        self.assertEqual(r["resultados"][1]["valor"], "1.2345678901234567890123456789")
        self.assertEqual(r["resultados"][1]["contexto_comparabilidad"][0]["referencias"], ["JST_METODOLOGIA:42"])
        self.assertEqual(r["resultados"][2]["contexto_comparabilidad"], [])
        self.assertEqual(r["consultas"][0]["parametros"]["unidad"], "")
        self.assertIn("Nota aplicable al periodo", r["texto_evidencia"])
        destino = self.base.carpeta / "resultado.csv"
        exportar_resultado(r, destino)
        with destino.open(encoding="utf-8-sig", newline="") as archivo:
            filas = list(csv.DictReader(archivo, delimiter=";"))
        self.assertEqual(json.loads(filas[1]["contexto_comparabilidad"]), r["resultados"][1]["contexto_comparabilidad"])

    def test_cambio_se_bloquea_tambien_si_los_extremos_ocultan_un_tramo_distinto(self):
        r = self.base.consulta_paro("2008", "2017")
        # Aislamos una ruptura documentada, conservando dos extremos disponibles.
        for fila in r["resultados"]:
            fila["contexto_comparabilidad"] = [nota(2009, 2016)] if 2009 <= int(fila["periodo"]) <= 2016 else []
        with self.assertRaisesRegex(ErrorConsulta, "cobertura"):
            calcular_cambio(r, "2008", "2017")

    def test_notas_equivalentes_permiten_aritmetica_sin_certificar_homogeneidad(self):
        r = self.base.consulta_paro("2008", "2017")
        for fila in r["resultados"]:
            fila["contexto_comparabilidad"] = [nota(2008, 2010) if int(fila["periodo"]) <= 2010 else nota(2011, 2020)]
        self.assertEqual(calcular_cambio(r, "2008", "2015")["diferencia"], "10.81")

    def test_resumen_no_atribuye_extremos_economicos_a_coberturas_distintas(self):
        r = self.base.consulta_paro("2015", "2017")
        r["resultados"] = [f for f in r["resultados"] if f["estado_resultado"] == "disponible"]
        self.assertIsNotNone(resumir_serie(r))
        r["resultados"][0]["contexto_comparabilidad"] = [nota()]
        self.assertIsNone(resumir_serie(r))


if __name__ == "__main__":
    unittest.main()
