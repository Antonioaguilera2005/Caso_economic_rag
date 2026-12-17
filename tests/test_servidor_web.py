"""La interfaz comparte el motor y sus límites; estas pruebas no llaman al proveedor."""

import json
import threading
import unittest
from decimal import Decimal
from http.client import HTTPConnection
from http.server import HTTPServer
from unittest.mock import patch

from scripts.servidor_web import Aplicacion, controlador
from scripts.comprobar_openai import Configuracion


class WebTests(unittest.TestCase):
    def test_api_directa_sin_casilla_ni_presupuesto_de_usuario(self):
        app = Aplicacion()
        sid=app.crear({})["id"]
        self.assertTrue(app.obtener(sid)["autorizar_api"])
        self.assertNotIn("presupuesto_usd",app.obtener(sid))
        self.assertEqual(app.configuracion()["conexion"],"api_directa")
        self.assertNotIn("presupuesto",json.dumps(app.configuracion()))
        pruebas=Aplicacion(solo_cache=True)
        self.assertFalse(pruebas.obtener(pruebas.crear({})["id"])["autorizar_api"])

    def test_request_id_no_repite_una_respuesta_ni_reutiliza_otra_pregunta(self):
        app = Aplicacion()
        sid = app.crear({})["id"]
        s = app.obtener(sid)
        s["solicitudes"]["a"] = {"pregunta": "Pregunta", "resultado": {"respuesta": "Conservada"}}
        self.assertEqual(app.preguntar({"sesion": sid, "solicitud": "a", "pregunta": "Pregunta"}), {"respuesta": "Conservada"})
        with self.assertRaises(ValueError):
            app.preguntar({"sesion": sid, "solicitud": "a", "pregunta": "Otra"})
        s["solicitudes"]["b"] = {"pregunta": "Pregunta", "estado": "iniciada"}
        with self.assertRaisesRegex(ValueError, "no se confirmó"):
            app.preguntar({"sesion": sid, "solicitud": "b", "pregunta": "Pregunta"})

    def test_exportacion_conserva_respuestas_completas_y_no_configuracion_secreta(self):
        app = Aplicacion()
        sid = app.crear({})["id"]
        texto = "Respuesta completa\n\n| Periodo | Valor |\n| 2020 | 1 |\nFuente original"
        app.obtener(sid)["turnos"].append({"pregunta": "Pregunta", "estado": "parcial", "respuesta": texto})
        cuerpo, _ = app.exportar(sid, "json")
        self.assertEqual(json.loads(cuerpo)["turnos"][0]["respuesta"], texto)
        self.assertNotIn("clave", json.loads(cuerpo))
        self.assertIn(texto, app.exportar(sid, "md")[0].decode())

    def test_errores_de_proveedor_no_se_presentan_como_abstencion(self):
        app = Aplicacion()
        sid = app.crear({})["id"]
        with patch("scripts.servidor_web.Registro") as registro, patch("scripts.servidor_web.Rag") as rag, patch("scripts.servidor_web.cargar_configuracion",return_value=Configuracion("clave-ficticia")):
            registro.return_value.modelo = "gpt-6.2-sol"
            registro.return_value.resumen.return_value = {"coste_o_reserva_usd": "0.01"}
            rag.return_value.preguntar.side_effect = ValueError("Presupuesto agotado")
            with self.assertRaisesRegex(ValueError, "Presupuesto agotado"):
                app.preguntar({"sesion": sid, "solicitud": "a", "pregunta": "Pregunta"})
        self.assertEqual(app.obtener(sid)["turnos"], [])
        self.assertEqual(app.obtener(sid)["coste_o_reserva_usd"], "0.01")

    def test_http_rechaza_origen_ajeno_y_rutas_de_archivos(self):
        servidor = HTTPServer(("127.0.0.1", 0), controlador(Aplicacion()))
        hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
        hilo.start()
        try:
            c = HTTPConnection("127.0.0.1", servidor.server_port, timeout=5)
            c.request("POST", "/api/sesion", json.dumps({}), {"Origin": "https://otro.example", "Content-Type": "application/json"})
            r = c.getresponse(); self.assertEqual(r.status, 403);r.read()
            c.request("GET", "/.env");r=c.getresponse();self.assertEqual(r.status, 404);r.read()
            c.request("GET", "/api/config");r=c.getresponse();self.assertEqual(r.status, 200);self.assertEqual(json.loads(r.read())["conexion"],"api_directa")
            c.close()
        finally:
            servidor.shutdown();servidor.server_close();hilo.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
