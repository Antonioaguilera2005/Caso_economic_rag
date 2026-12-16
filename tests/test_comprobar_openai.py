import io
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

import httpx2
from openai import AuthenticationError

from scripts import comprobar_openai as prueba


class ConfiguracionTests(unittest.TestCase):
    def setUp(self):
        self.entorno = patch.dict(os.environ, {}, clear=True)
        self.entorno.start()
        self.addCleanup(self.entorno.stop)
        self.dotenv = patch.object(prueba, "load_dotenv")
        self.dotenv.start()
        self.addCleanup(self.dotenv.stop)

    def test_sin_clave_no_se_envian_solicitudes(self):
        with patch.object(prueba, "OpenAI") as cliente, redirect_stderr(io.StringIO()):
            self.assertEqual(prueba.main(["--probar-api"]), 2)
            cliente.assert_not_called()

    def test_token_de_github_no_se_envia_a_openai(self):
        os.environ["OPENAI_API_KEY"] = "github_pat_de_prueba"
        with patch.object(prueba, "OpenAI") as cliente, redirect_stderr(io.StringIO()):
            self.assertEqual(prueba.main(["--probar-api"]), 2)
            cliente.assert_not_called()

    def test_modo_por_defecto_no_llama_api_ni_muestra_clave(self):
        clave = "clave-ficticia-de-prueba"
        os.environ["OPENAI_API_KEY"] = clave
        salida = io.StringIO()
        with patch.object(prueba, "OpenAI") as cliente, redirect_stdout(salida):
            self.assertEqual(prueba.main([]), 0)
            cliente.assert_not_called()
        self.assertNotIn(clave, salida.getvalue())
        self.assertNotIn(clave, repr(prueba.cargar_configuracion()))

    def test_error_de_autenticacion_no_muestra_mensaje_del_servidor(self):
        os.environ["OPENAI_API_KEY"] = "clave-ficticia-de-prueba"
        respuesta = httpx2.Response(
            401, request=httpx2.Request("POST", "https://api.openai.com/v1/responses")
        )
        error = AuthenticationError("mensaje-del-servidor-con-clave", response=respuesta, body=None)
        salida, errores = io.StringIO(), io.StringIO()
        with (
            patch.object(prueba, "probar_api", side_effect=error),
            redirect_stdout(salida),
            redirect_stderr(errores),
        ):
            self.assertEqual(prueba.main(["--probar-api"]), 1)
        self.assertNotIn("mensaje-del-servidor", errores.getvalue())
        self.assertNotIn("clave-ficticia-de-prueba", salida.getvalue() + errores.getvalue())


class ConexionTests(unittest.TestCase):
    def setUp(self):
        self.parche = patch.object(prueba, "OpenAI")
        self.constructor = self.parche.start()
        self.addCleanup(self.parche.stop)
        self.cliente = self.constructor.return_value.__enter__.return_value
        self.cliente.responses.create.return_value = SimpleNamespace(
            status="completed", output_text="API_OK", usage=None
        )
        self.cliente.embeddings.create.return_value = SimpleNamespace(
            data=[SimpleNamespace(embedding=[0.1, 0.2]), SimpleNamespace(embedding=[0.3, 0.4])],
            usage=SimpleNamespace(total_tokens=5),
        )
        self.configuracion = prueba.Configuracion("clave-ficticia-de-prueba")

    def test_prueba_acotada_sin_herramientas_ni_reintentos(self):
        with redirect_stdout(io.StringIO()):
            prueba.probar_api(self.configuracion)
        self.assertEqual(self.constructor.call_args.kwargs["max_retries"], 0)
        self.assertEqual(self.constructor.call_args.kwargs["base_url"], "https://api.openai.com/v1")
        solicitud = self.cliente.responses.create.call_args.kwargs
        self.assertEqual(solicitud["model"], self.configuracion.modelo_chat)
        self.assertEqual(solicitud["tools"], [])
        self.assertFalse(solicitud["store"])
        self.assertEqual(solicitud["max_output_tokens"], 1024)
        self.cliente.embeddings.create.assert_called_once()

    def test_respuesta_incompleta_no_cuenta_como_exito(self):
        self.cliente.responses.create.return_value.status = "incomplete"
        with self.assertRaises(RuntimeError):
            prueba.probar_api(self.configuracion)
        self.cliente.embeddings.create.assert_not_called()

    def test_respuesta_inesperada_no_cuenta_como_exito(self):
        self.cliente.responses.create.return_value.output_text = "No conozco el código"
        with self.assertRaises(RuntimeError):
            prueba.probar_api(self.configuracion)
        self.cliente.embeddings.create.assert_not_called()

    def test_embeddings_vacios_no_cuentan_como_exito(self):
        self.cliente.embeddings.create.return_value.data = []
        with redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
            prueba.probar_api(self.configuracion)


if __name__ == "__main__":
    unittest.main()
