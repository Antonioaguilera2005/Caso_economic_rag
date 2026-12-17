"""Presupuesto, reanudación y cabeceras con API simulada; nunca usa crédito real."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts.embeddings_piloto import Cache, Entrada, generar
from scripts.vectores_completos import ejecutar, segundos, espera_limites, bloquear, comprobar_pendientes


class GeneracionCompletaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        self.cache = Cache(self.ruta / "cache.sqlite")
        self.addCleanup(self.cache.close)
        self.a = Entrada("Texto sintético A", (1, 2), "text-embedding-3-large", 3)
        self.b = Entrada("Texto sintético B", (3, 4), self.a.modelo, 3)
        self.entradas = {e.clave: e for e in (self.a, self.b)}
        self.plan = {"resumen": {"modelo": self.a.modelo, "dimensiones": 3},
                     "entradas": [{"clave_cache": e.clave, "en_cache": False} for e in (self.a, self.b)],
                     "lotes": [{"claves": [e.clave], "tokens": 2} for e in (self.a, self.b)]}
        self.parche = patch("scripts.embeddings_piloto.OpenAI")
        self.constructor = self.parche.start()
        self.addCleanup(self.parche.stop)
        self.raw = self.constructor.return_value.__enter__.return_value.embeddings.with_raw_response.create
        respuesta = SimpleNamespace(model=self.a.modelo, usage=SimpleNamespace(total_tokens=2),
                                   data=[SimpleNamespace(index=0, embedding=[1., 0., 0.])], _request_id="prueba-ficticia")
        self.raw.return_value.parse.return_value = respuesta
        self.raw.return_value.headers = {"x-ratelimit-remaining-tokens": "1000000", "authorization": "valor-ficticio-no-guardar"}

    def ejecutar(self, max_lotes=None, limite="0.5"):
        with redirect_stdout(io.StringIO()):
            return ejecutar(self.plan, self.entradas, "plan-prueba", self.cache, "clave-ficticia", Decimal("100000"),
                            Decimal(limite), max_lotes, self.ruta / "estado.json")

    def test_presupuesto_global_insuficiente_no_crea_cliente(self):
        with self.assertRaisesRegex(ValueError, "presupuesto global"):
            self.ejecutar(limite="0.3")
        self.constructor.assert_not_called()

    def test_reanudar_reutiliza_vectores_y_conserva_gasto_acumulado(self):
        primero = self.ejecutar(max_lotes=1)
        self.assertEqual(primero["estado"], "incompleto")
        self.assertEqual(primero["coste_segun_uso_reportado_usd"], "0.2")
        ultimo = self.ejecutar()
        self.assertEqual(ultimo["estado"], "completo")
        self.assertEqual(ultimo["coste_segun_uso_reportado_usd"], "0.4")
        self.assertEqual(self.raw.call_count, 2)
        repetido = self.ejecutar()
        self.assertEqual(repetido, ultimo)
        self.assertEqual(self.raw.call_count, 2)

    def test_no_reinicia_el_presupuesto_de_un_trabajo_existente(self):
        self.ejecutar(max_lotes=1)
        with self.assertRaisesRegex(ValueError, "persistente"):
            self.ejecutar(limite="1")
        self.assertEqual(self.raw.call_count, 1)

    def test_resultado_ambiguo_impide_repetir_pago(self):
        self.raw.side_effect = RuntimeError("fallo simulado")
        with self.assertRaisesRegex(RuntimeError, "simulado"):
            self.ejecutar()
        with self.assertRaisesRegex(RuntimeError, "sin confirmar"):
            self.ejecutar()
        self.assertEqual(self.raw.call_count, 1)

    def test_cabeceras_se_limitan_a_los_limites_publicos(self):
        r = generar([self.a], self.cache, "clave-ficticia", capturar_limites=True)
        self.assertEqual(r["limites_servidor"], {"x-ratelimit-remaining-tokens": "1000000"})
        self.assertNotIn("valor-ficticio-no-guardar", json.dumps(r))

    def test_solicitud_incierta_solo_permite_un_trabajo_demostrablemente_disjunto(self):
        self.cache.cx.execute("INSERT INTO solicitudes VALUES('antigua','lote-antiguo','ambigua',2,NULL,'0.2','')")
        with self.assertRaisesRegex(RuntimeError,'sin confirmar'):
            comprobar_pendientes(self.cache,[self.a],Decimal('.13'),Decimal('1'),Decimal(0))
        self.cache.cx.execute('INSERT INTO solicitud_entradas VALUES(?,?)',('antigua',self.b.clave))
        self.assertEqual(comprobar_pendientes(self.cache,[self.a],Decimal('.13'),Decimal('1'),Decimal(0)),[self.a])
        with self.assertRaisesRegex(RuntimeError,'sin confirmar'):
            comprobar_pendientes(self.cache,[self.b],Decimal('.13'),Decimal('1'),Decimal(0))
        self.assertEqual(self.cache.cx.execute("SELECT estado,coste_estimado_usd FROM solicitudes WHERE id='antigua'").fetchone(),('ambigua','0.2'))
        self.constructor.assert_not_called()

    def test_finalizado_no_absorbe_consultas_futuras_ni_regenera_vectores_borrados(self):
        r = self.ejecutar()
        self.cache.cx.execute("INSERT INTO solicitudes VALUES('posterior','otro','completada',50,50,'5','ficticio')")
        self.cache.cx.commit()
        self.assertEqual(self.ejecutar(), r)
        self.cache.cx.execute("DELETE FROM vectores WHERE clave=?", (self.a.clave,))
        self.cache.cx.commit()
        with self.assertRaisesRegex(RuntimeError, "finalizado"):
            self.ejecutar()
        self.assertEqual(self.raw.call_count, 2)


class LimitesYBloqueoTests(unittest.TestCase):
    def test_interpreta_unidades_de_los_limites(self):
        for texto, esperado in (("1m0.5s", 60.5), ("500ms", .5), ("4s", 4), ("12", 12), ("NaN", 0)):
            self.assertEqual(segundos(texto), esperado)
        h = {"x-ratelimit-remaining-tokens": "1", "x-ratelimit-limit-tokens": "40000", "x-ratelimit-reset-tokens": "1m"}
        self.assertGreaterEqual(espera_limites(h, 37000), 60)
        self.assertEqual(espera_limites({}, 37000), 0)

    def test_bloqueo_exclusivo_y_liberacion_al_cerrar(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "archivo.lock"
            with bloquear(ruta):
                with self.assertRaises(RuntimeError):
                    with bloquear(ruta):
                        self.fail("No debería conseguir dos bloqueos simultáneos.")
            with bloquear(ruta):
                pass


if __name__ == "__main__":
    unittest.main()
