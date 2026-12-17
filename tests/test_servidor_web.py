"""La interfaz comparte el motor y sus límites; estas pruebas no llaman al proveedor."""

import json
import copy
import tempfile
import threading
import unittest
from pathlib import Path
from decimal import Decimal
from http.client import HTTPConnection
from http.server import HTTPServer
from unittest.mock import patch

from scripts.servidor_web import Aplicacion, controlador
from scripts.comprobar_openai import Configuracion


class WebTests(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.raiz = Path(carpeta.name)
        (self.raiz/'control_indice_semantico.json').write_text('{}',encoding='utf-8')
        parche = patch('scripts.servidor_web.PROCESADOS', self.raiz)
        parche.start()
        self.addCleanup(parche.stop)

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
            c.request('GET', '/api/conversaciones');r=c.getresponse();self.assertEqual(r.status,200);self.assertIn('conversaciones',json.loads(r.read()))
            c.request('GET', '/api/conversacion?sesion=../../.env');r=c.getresponse();self.assertEqual(r.status,400);r.read()
            c.close()
        finally:
            servidor.shutdown();servidor.server_close();hilo.join(timeout=5)

    def ejemplo(self):
        return {'pregunta':'Pregunta inicial','estado':'parcial','respuesta':'Texto histórico con la limitación al final.',
            'redaccion':{'estado':'parcial','afirmaciones':[{'texto':'La fuente documenta una desaceleración.',
                'citas':[{'evidencia_id':'E01','cita_literal':'The economy experienced a slowdown.'}]}],
                'faltante':'Falta evidencia específica de las causas.','pregunta_aclaracion':''},
            'evidencias':[{'evidencia_id':'E01','tipo':'documental','texto':'The economy experienced a slowdown.',
                'referencias':[{'fuente_id':'ejemplo','titulo':'Fuente de prueba','url_origen':'https://example.org','ubicacion':'página 1'}]}],
            'consultas':[],'limites':[],'presupuesto':{'coste_o_reserva_usd':'0'}}

    def responder_sin_api(self, app, sid, identificador='a', pregunta='Pregunta inicial'):
        with patch('scripts.servidor_web.Registro') as registro, patch('scripts.servidor_web.Rag') as rag, patch('scripts.servidor_web.cargar_configuracion',return_value=Configuracion('ficticia')):
            registro.return_value.modelo='gpt-6.2-sol'
            registro.return_value.resumen.return_value={'coste_o_reserva_usd':'0'}
            resultado=copy.deepcopy(self.ejemplo());resultado['pregunta']=pregunta
            rag.return_value.preguntar.return_value=resultado
            r=app.preguntar({'sesion':sid,'solicitud':identificador,'pregunta':pregunta})
            return r,rag.return_value.preguntar.call_args

    def test_historial_persistente_y_reenvio_confirmado_no_vuelve_a_llamar_modelo(self):
        app=Aplicacion();sid=app.crear({})['id']
        primero,_=self.responder_sin_api(app,sid)
        nueva=Aplicacion()
        self.assertEqual(nueva.listar()['conversaciones'][0]['id'],sid)
        self.assertEqual(nueva.detalle(sid)['turnos'][0]['respuesta'],primero['respuesta'])
        with patch('scripts.servidor_web.Rag') as rag:
            self.assertEqual(nueva.preguntar({'sesion':sid,'solicitud':'a','pregunta':'Pregunta inicial'}),primero)
            rag.assert_not_called()
        _,llamada=self.responder_sin_api(nueva,sid,'b','¿Y después?')
        self.assertIn('Falta evidencia específica',llamada.args[1][0]['respuesta'])
        self.assertTrue(llamada.args[1][0]['respuesta'].startswith('Falta evidencia específica'))

    def test_pendiente_sobrevive_reinicio_y_no_se_reenvia(self):
        app=Aplicacion();sid=app.crear({})['id']
        app.obtener(sid)['solicitudes']['p']={'pregunta':'Sin confirmar','estado':'iniciada'};app.persistir(sid)
        nueva=Aplicacion()
        self.assertEqual(nueva.detalle(sid)['pendientes'],['Sin confirmar'])
        with self.assertRaisesRegex(ValueError,'no se confirmó'):
            nueva.preguntar({'sesion':sid,'solicitud':'p','pregunta':'Sin confirmar'})

    def test_recupera_respuesta_guardada_antes_de_actualizar_el_diario(self):
        app=Aplicacion();sid=app.crear({})['id'];self.responder_sin_api(app,sid)
        app.obtener(sid)['solicitudes']['a']={'pregunta':'Pregunta inicial','estado':'iniciada'};app.persistir(sid)
        nueva=Aplicacion()
        self.assertEqual(nueva.detalle(sid)['pendientes'],[])
        with patch('scripts.servidor_web.Rag') as rag:
            r=nueva.preguntar({'sesion':sid,'solicitud':'a','pregunta':'Pregunta inicial'})
            self.assertEqual(r['estado'],'parcial');rag.assert_not_called()

    def test_registros_antiguos_se_presentan_con_limite_delante_sin_reescribirlos(self):
        sid='a'*32;carpeta=self.raiz/'conversaciones'/('web_'+sid);carpeta.mkdir(parents=True)
        original=json.dumps(self.ejemplo(),ensure_ascii=False).encode();(carpeta/'001.json').write_bytes(original)
        (carpeta/'003.json').write_bytes(original)
        app=Aplicacion();turno=app.detalle(sid)['turnos'][0]
        self.assertLess(turno['respuesta'].index('Falta evidencia'),turno['respuesta'].index('La fuente documenta'))
        self.assertEqual((carpeta/'001.json').read_bytes(),original)
        self.responder_sin_api(app,sid,'nuevo')
        self.assertTrue((carpeta/'004.json').exists())
        self.assertEqual((carpeta/'003.json').read_bytes(),original)

    def test_historial_ilegible_no_se_sobrescribe_ni_se_continua_en_silencio(self):
        sid='b'*32;carpeta=self.raiz/'conversaciones'/('web_'+sid);carpeta.mkdir(parents=True)
        original=b'{incompleto';(carpeta/'001.json').write_bytes(original)
        app=Aplicacion();self.assertTrue(app.listar()['conversaciones'][0]['error_historial'])
        with self.assertRaisesRegex(ValueError,'historial'):app.detalle(sid)
        self.assertEqual((carpeta/'001.json').read_bytes(),original)

    def test_chat_antiguo_con_presupuesto_continua_sin_reactivar_el_limite(self):
        sid='c'*32;carpeta=self.raiz/'conversaciones'/('web_'+sid);carpeta.mkdir(parents=True)
        d=self.ejemplo();d['presupuesto'].update(presupuesto_usd='0.50',sesion='web_'+sid)
        original=json.dumps(d).encode();(carpeta/'001.json').write_bytes(original)
        app=Aplicacion()
        self.assertEqual(app.obtener(sid)['registro_api'],'web_'+sid+'_continuacion')
        self.responder_sin_api(app,sid,'b','Otra pregunta')
        self.assertEqual((carpeta/'001.json').read_bytes(),original)
        nuevo=Aplicacion();self.assertEqual(nuevo.obtener(sid)['registro_api'],app.obtener(sid)['registro_api'])


if __name__ == "__main__":
    unittest.main()
