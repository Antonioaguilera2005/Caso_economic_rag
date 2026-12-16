"""La clasificación se prueba con vectores sintéticos; no contacta con OpenAI."""

import unittest
import io
import tempfile
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts.busqueda_semantica import agrupar_puntuaciones, fusionar, Buscador, entrada_pregunta
from scripts import busqueda_semantica, buscar_semantico
from scripts.embeddings_piloto import Cache


class BusquedaSemanticaTests(unittest.TestCase):
    def setUp(self):
        self.docs = {"d:1": {"tipo": "documental", "referencias": [{"fuente_id": "X", "fragmento_id": "f:1"}]},
                     "i:1": {"tipo": "datos", "referencias": [{"fuente_id": "Y", "ficha_id": "i:1"}]}}
        self.filas = [{"procedencia": [{"documento_id": "i:1"}]}, {"procedencia": [{"documento_id": "i:1"}]},
                      {"procedencia": [{"documento_id": "d:1"}]}]

    def test_varios_fragmentos_de_ficha_se_agrupan_por_maximo(self):
        r = agrupar_puntuaciones([.2, .9, .8], self.filas, self.docs)
        self.assertEqual([x["documento_id"] for x in r], ["i:1", "d:1"])
        self.assertEqual(r[0]["fila_semantica"], 1)

    def test_filtros_de_tipo_y_fuente_no_mezclan_candidatos(self):
        r = agrupar_puntuaciones([.2, .9, .8], self.filas, self.docs, "documental", "X")
        self.assertEqual([x["documento_id"] for x in r], ["d:1"])
        self.assertEqual(agrupar_puntuaciones([.2, .9, .8], self.filas, self.docs, fuente="NO_EXISTE"), [])

    def test_rrf_combina_rangos_sin_sumar_bm25_y_coseno(self):
        sem = [{"documento_id": "a", "similitud_coseno": .99}, {"documento_id": "b", "similitud_coseno": .5}]
        lex = [{"documento_id": "b", "puntuacion_bm25": -100}, {"documento_id": "c", "puntuacion_bm25": -50}]
        fusion = fusionar(sem, lex)
        self.assertEqual(fusion[0]["documento_id"], "b")
        self.assertAlmostEqual(fusion[0]["puntuacion_rrf"], 1 / 62 + 1 / 61)

    def test_empates_semanticos_son_estables_por_documento(self):
        r = agrupar_puntuaciones([.8, .8, .8], self.filas, self.docs)
        self.assertEqual([x["documento_id"] for x in r], ["d:1", "i:1"])

    def test_matriz_coseno_y_citas_sin_llamadas_api(self):
        motor = Buscador.__new__(Buscador)
        motor.control = {"dimensiones": 2, "modelo": "modelo-sintetico"}
        motor.matriz = np.array([[0., 1.], [1., 0.], [.6, .8]])
        motor.plan = {"entradas": [{**f, "texto": "texto sintético"} for f in self.filas]}
        motor.documentos = {k: {"documento_id": k, "titulo": "prueba", "texto": "texto original", **v} for k, v in self.docs.items()}
        from unittest.mock import patch
        motor.lexico = None
        with patch("scripts.busqueda_semantica.buscar_lexico", return_value={"resultados": []}):
            ranking = motor.clasificar("pregunta", (1., 0.))
        salida = motor.presentar("pregunta", ranking["semantica"], "semantica")
        self.assertEqual(salida["resultados"][0]["documento_id"], "i:1")
        self.assertEqual(salida["estado"], "candidatos_requieren_verificacion")
        self.assertNotIn("respuesta", salida)
        self.assertEqual(salida["resultados"][0]["referencias"][0]["fuente_id"], "Y")
        with self.assertRaises(ValueError):
            motor.clasificar("pregunta", (float("nan"), 0.))

    def test_preguntas_vacias_o_excesivas_no_se_vectorizan(self):
        for p in ("", " ", "x" * 4001):
            with self.assertRaises(ValueError):
                entrada_pregunta(p, "modelo", 2)

    def test_pregunta_nueva_sin_autorizacion_no_lee_la_clave_ni_crea_cliente(self):
        control = {"modelo": "text-embedding-3-large", "dimensiones": 3, "precio_usd_por_millon": "0.13"}
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "cache.sqlite"
            with closing(Cache(ruta)):
                pass
            with patch.object(busqueda_semantica, "RUTA_CACHE", ruta), patch.object(busqueda_semantica, "cargar_configuracion") as configurar, \
                    patch.object(busqueda_semantica, "generar") as generar:
                vector, uso = busqueda_semantica.vector_pregunta("pregunta sintética nueva", control)
            self.assertIsNone(vector)
            self.assertFalse(uso["api_utilizada_para_consulta"])
            configurar.assert_not_called()
            generar.assert_not_called()

    def test_busqueda_lexica_no_pide_vector_aunque_se_indique_ejecutar_api(self):
        with patch.object(buscar_semantico, "Buscador") as constructor, patch.object(buscar_semantico, "vector_pregunta") as vector, \
                patch.object(buscar_semantico, "buscar_lexico", return_value={"resultados": []}), redirect_stdout(io.StringIO()):
            constructor.return_value.presentar.return_value = {"resultados": []}
            self.assertEqual(buscar_semantico.main(["desempleo", "--metodo", "lexica", "--ejecutar-api"]), 0)
        vector.assert_not_called()


if __name__ == "__main__":
    unittest.main()
