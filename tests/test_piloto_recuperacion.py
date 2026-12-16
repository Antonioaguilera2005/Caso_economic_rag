"""Pruebas con API simulada y cachés temporales: nunca consumen la API real."""

import io
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import evaluar_piloto_recuperacion as piloto
from scripts import embeddings_piloto as embeddings
from scripts.preparar_piloto_recuperacion import seleccionar


class EmbeddingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name) / "cache.sqlite"
        self.cache = embeddings.Cache(self.ruta)
        self.addCleanup(self.cache.close)
        self.a = embeddings.Entrada("texto A de prueba", (1, 2), "text-embedding-3-large", 3)
        self.b = embeddings.Entrada("texto B de prueba", (3, 4, 5), "text-embedding-3-large", 3)
        self.parche = patch.object(embeddings, "OpenAI")
        self.constructor = self.parche.start()
        self.addCleanup(self.parche.stop)
        self.cliente = self.constructor.return_value.__enter__.return_value
        self.respuesta = SimpleNamespace(model="text-embedding-3-large", usage=SimpleNamespace(total_tokens=5),
            data=[SimpleNamespace(index=1, embedding=[0.0, 3.0, 0.0]), SimpleNamespace(index=0, embedding=[2.0, 0.0, 0.0])],
            _request_id="identificador-ficticio")
        self.cliente.embeddings.create.return_value = self.respuesta

    def test_api_unica_indices_desordenados_y_cache_sin_repetir_pago(self):
        uso = embeddings.generar([self.a, self.b, self.a], self.cache, "clave-ficticia-de-prueba")
        self.assertEqual(uso["tokens_uso_reportado"], 5)
        self.assertEqual(self.cache.obtener(self.a), (1.0, 0.0, 0.0))
        self.assertEqual(self.cache.obtener(self.b), (0.0, 1.0, 0.0))
        self.assertEqual(self.constructor.call_args.kwargs["max_retries"], 0)
        self.assertEqual(self.constructor.call_args.kwargs["base_url"], "https://api.openai.com/v1")
        self.assertEqual(self.cliente.embeddings.create.call_args.kwargs["input"], [[1, 2], [3, 4, 5]])
        self.cliente.responses.create.assert_not_called()
        repetido = embeddings.generar([self.a, self.b], self.cache, "")
        self.assertEqual(repetido["tokens_pendientes"], 0)
        self.assertEqual(self.cliente.embeddings.create.call_count, 1)

    def test_presupuesto_insuficiente_impide_crear_el_cliente(self):
        with self.assertRaisesRegex(ValueError, "presupuesto"):
            embeddings.generar([self.a], self.cache, "clave-ficticia", limite_usd=Decimal("0.000000001"))
        self.constructor.assert_not_called()

    def test_limite_de_tokens_se_comprueba_antes_de_enviar(self):
        entradas = [embeddings.Entrada(f"texto distinto {i}", (1,) * 8000, self.a.modelo, 3) for i in range(6)]
        with self.assertRaisesRegex(ValueError, "40.000"):
            embeddings.generar(entradas, self.cache, "clave-ficticia", limite_usd=Decimal("1"))
        self.constructor.assert_not_called()

    def test_sin_clave_o_con_token_github_no_hay_api(self):
        for clave in ("", "github_pat_ficticio", "ghp_ficticio"):
            with self.assertRaisesRegex(ValueError, "clave"):
                embeddings.generar([self.a], self.cache, clave)
        self.constructor.assert_not_called()

    def test_respuesta_invalida_no_se_guarda_parcialmente(self):
        self.respuesta.data[0].embedding = [0.0, float("nan"), 0.0]
        with self.assertRaises(ValueError):
            embeddings.generar([self.a, self.b], self.cache, "clave-ficticia")
        self.assertIsNone(self.cache.obtener(self.a))
        self.assertIsNone(self.cache.obtener(self.b))
        with self.assertRaisesRegex(RuntimeError, "sin confirmar"):
            embeddings.generar([self.a, self.b], self.cache, "clave-ficticia")
        self.assertEqual(self.cliente.embeddings.create.call_count, 1)

    def test_error_de_red_ambiguo_no_se_reintenta_silenciosamente(self):
        self.cliente.embeddings.create.side_effect = RuntimeError("fallo simulado de transporte")
        with self.assertRaises(RuntimeError):
            embeddings.generar([self.a], self.cache, "clave-ficticia")
        with self.assertRaisesRegex(RuntimeError, "sin confirmar"):
            embeddings.generar([self.a], self.cache, "clave-ficticia")
        self.assertEqual(self.cliente.embeddings.create.call_count, 1)

    def test_cache_alterada_no_desencadena_otro_cargo(self):
        embeddings.generar([self.a, self.b], self.cache, "clave-ficticia")
        self.cache.cx.execute("UPDATE vectores SET vector=zeroblob(24) WHERE clave=?", (self.a.clave,))
        self.cache.cx.commit()
        with self.assertRaisesRegex(ValueError, "alterado"):
            embeddings.generar([self.a, self.b], self.cache, "clave-ficticia")
        self.assertEqual(self.cliente.embeddings.create.call_count, 1)

    def test_modelo_o_dimensiones_distintos_no_reutilizan_cache(self):
        embeddings.generar([self.a, self.b], self.cache, "clave-ficticia")
        otra = embeddings.Entrada(self.a.texto, self.a.tokens, self.a.modelo, 2)
        self.assertIsNone(self.cache.obtener(otra))

    def test_vectores_nulos_o_no_finitos_se_rechazan(self):
        for vector in ([0, 0, 0], [1, float("inf"), 0], [1, 2], [True, 1, 0]):
            with self.assertRaises(ValueError):
                embeddings.normalizar_vector(vector, 3)

    def test_precio_y_presupuesto_invalidos_no_permiten_api(self):
        for precio, limite in (("NaN", "0.01"), ("0.13", "NaN"), ("0.13", "-1")):
            with self.assertRaises(ValueError):
                embeddings.generar([self.a], self.cache, "clave-ficticia", Decimal(precio), Decimal(limite))
        self.constructor.assert_not_called()

    def test_prevision_por_defecto_no_lee_la_clave_ni_crea_cliente_api(self):
        control = {"precio_usd_por_millon": "0.13", "fecha_tarifa": "2026-12-13", "modelo": self.a.modelo}
        plan = (control, [], [], [], [self.a], {}, {})
        with patch.object(piloto, "cargar_plan", return_value=plan), patch.object(piloto, "RUTA_CACHE", self.ruta), \
                patch.object(piloto, "cargar_configuracion") as configurar, redirect_stdout(io.StringIO()) as salida:
            self.assertEqual(piloto.main([]), 0)
        configurar.assert_not_called()
        self.constructor.assert_not_called()
        self.assertIn("No se han enviado solicitudes", salida.getvalue())

    def test_ejecucion_sin_clave_se_detiene_antes_del_cliente_api(self):
        control = {"precio_usd_por_millon": "0.13", "fecha_tarifa": "2026-12-13", "modelo": self.a.modelo}
        plan = (control, [], [], [], [self.a], {}, {})
        with patch.object(piloto, "cargar_plan", return_value=plan), patch.object(piloto, "RUTA_CACHE", self.ruta), \
                patch.object(piloto, "cargar_configuracion", side_effect=ValueError("Falta OPENAI_API_KEY")), redirect_stdout(io.StringIO()):
            self.assertEqual(piloto.main(["--ejecutar-api"]), 2)
        self.constructor.assert_not_called()


class RecuperacionTests(unittest.TestCase):
    def test_evaluacion_completa_con_vectores_sinteticos_en_directorio_temporal(self):
        # Comprueba la mecánica del informe; no mide ningún modelo real.
        with tempfile.TemporaryDirectory() as nombre:
            carpeta = Path(nombre)
            modelo = "text-embedding-3-large"
            docs = [embeddings.Entrada("documento sintético uno", (1,), modelo, 2),
                    embeddings.Entrada("documento sintético dos", (2,), modelo, 2)]
            consultas = [embeddings.Entrada("pregunta sintética es", (3,), modelo, 2),
                         embeddings.Entrada("synthetic question en", (4,), modelo, 2)]
            muestra = [{"fragmento_id": f"f:{i}", "fuente_id": f"F{i}", "titulo": "Fuente sintética",
                        "idioma": "en", "ubicacion_inicial": "pagina 1", "ubicacion_final": "pagina 1",
                        "url_origen": "https://example.org", "texto": e.texto} for i, e in enumerate(docs)]
            preguntas = [{"pregunta_id": f"P_{idioma}", "par_id": "P", "idioma": idioma, "tipo": "positiva", "pregunta": e.texto}
                         for idioma, e in zip(("es", "en"), consultas)]
            evidencias = [{"pregunta_id": p["pregunta_id"], "fragmento_id": "f:0"} for p in preguntas]
            control = {"modelo": modelo, **{f"sha256:{n}": "a" * 64 for n in ("muestra.csv", "preguntas.csv", "evidencias_esperadas.csv")}}
            plan = (control, muestra, preguntas, evidencias, docs + consultas,
                    {f"f:{i}": e for i, e in enumerate(docs)}, {p["pregunta_id"]: e for p, e in zip(preguntas, consultas)})
            with closing(embeddings.Cache(carpeta / "cache.sqlite")) as cache:
                for e, v in zip(docs + consultas, [(1, 0), (0, 1), (1, 0), (1, 0)]):
                    cache.guardar(e, v)
                cache.cx.commit()
                with patch.object(piloto, "cargar_plan", return_value=plan):
                    resumen = piloto.evaluar(cache, carpeta)
                self.assertEqual([r["hit_1"] for r in resumen], [1, 1])
                self.assertEqual([r["reciproco_rango"] for r in resumen], [1, 1])
                self.assertTrue((carpeta / "recuperados.csv").exists())
                self.assertEqual(cache.cx.execute("SELECT COUNT(*) FROM solicitudes").fetchone()[0], 0)

    def test_coseno_orden_y_metricas_con_evidencias_alternativas(self):
        ranking = piloto.clasificar((1, 0), {"b": (0, 1), "a": (1, 0)})
        self.assertEqual(ranking[0][1], "a")
        metrica = piloto.medir([["distractor"], ["otra", "correcta"]], {"correcta"})
        self.assertEqual(metrica["hit_1"], 0)
        self.assertEqual(metrica["hit_5"], 1)
        self.assertEqual(metrica["reciproco_rango"], 0.5)

    def test_evaluacion_sin_cache_no_fabrica_metricas(self):
        with tempfile.TemporaryDirectory() as nombre:
            carpeta = Path(nombre)
            entrada = embeddings.Entrada("prueba", (1,), "text-embedding-3-large", 3)
            with closing(embeddings.Cache(carpeta / "cache.sqlite")) as cache:
                with patch.object(piloto, "cargar_plan", return_value=({}, [], [], [], [entrada], {}, {})):
                    with self.assertRaisesRegex(ValueError, "Faltan embeddings"):
                        piloto.evaluar(cache, carpeta)
            self.assertFalse((carpeta / "metricas.csv").exists())

    def test_muestra_determinista_con_gold_y_distractores(self):
        fragmentos = [{"fragmento_id": f"f:{i}", "fuente_id": "A" if i < 4 else "B", "tokens": "100",
                       "texto": "evidencia ancla" if i == 0 else f"distractor {i}"} for i in range(8)]
        preguntas = [{"pregunta_id": "P01", "tipo": "positiva", "fuente_esperada": "A", "ancla_evidencia": "evidencia ancla"}]
        seleccion, referencias = seleccionar(fragmentos, preguntas, tamano=5)
        self.assertEqual(len(seleccion), 5)
        self.assertEqual(referencias[0]["fragmento_id"], "f:0")
        self.assertEqual({f["fuente_id"] for f, _ in seleccion}, {"A", "B"})
        self.assertEqual(seleccionar(fragmentos, preguntas, tamano=5), (seleccion, referencias))
        preguntas[0]["ancla_evidencia"] = "no existe"
        with self.assertRaisesRegex(ValueError, "Falta la evidencia"):
            seleccionar(fragmentos, preguntas, tamano=5)


if __name__ == "__main__":
    unittest.main()
