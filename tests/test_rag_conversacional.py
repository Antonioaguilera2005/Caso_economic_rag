"""Integración con datos sintéticos y API simulada: no consume crédito real."""

import json
import tempfile
import unittest
from contextlib import closing, nullcontext
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock

from pydantic import ValidationError
import httpx2
from openai import APIConnectionError

from scripts.comprobar_openai import Configuracion
from scripts.contratos_rag import Redaccion, Interpretacion, Seleccion
from scripts.llm_rag import Modelo, Registro, SalidaTruncada,llamar_con_salida_completa
from scripts.rag_economico import validar_redaccion, resolver_territorio, Rag, renderizar, resumir_serie, aclaracion_necesaria
from scripts.consulta_series import ErrorConsulta, consultar_serie, calcular_cambio
from scripts.csv_comun import CAMPOS
from tests import test_base_series


def respuesta(texto="El documento describe una contracción del empleo.", cita="The document describes a contraction in employment.", eid="E01"):
    return Redaccion.model_validate({"estado": "respondida", "afirmaciones": [{"texto": texto,
        "citas": [{"evidencia_id": eid, "cita_literal": cita}]}], "faltante": "", "pregunta_aclaracion": ""})


class EvidenciaTests(unittest.TestCase):
    def setUp(self):
        self.e = [{"evidencia_id": "E01", "tipo": "documental", "texto": "The document describes a contraction in employment.",
                   "referencias": [{"fuente_id": "X", "titulo": "Fuente sintética", "url_origen": "https://example.org"}]}]

    def test_traduccion_con_cita_literal_presente_se_admite(self):
        validar_redaccion(respuesta(), self.e)

    def test_cita_desconocida_o_inventada_se_rechaza(self):
        for r in (respuesta(eid="NO_EXISTE"), respuesta(cita="This sentence was never in the supplied document.")):
            with self.assertRaises(ValueError):
                validar_redaccion(r, self.e)

    def test_numero_o_fecha_ausente_de_la_cita_se_rechaza(self):
        with self.assertRaisesRegex(ValueError, "cifra o fecha"):
            validar_redaccion(respuesta(texto="El empleo cayó un 12,5% en 1930."), self.e)

    def test_cifra_estadistica_en_pasaje_no_sustituye_sql(self):
        e = [{**self.e[0], "texto": "The unemployment rate was 22.057 percent."}]
        for cuantitativa in (False, True):
            with self.assertRaisesRegex(ValueError, "SQL"):
                validar_redaccion(respuesta("La tasa fue 22,057%.", e[0]["texto"]), e, cuantitativa=cuantitativa)
        validar_redaccion(respuesta("La tasa fue 22,057%.", e[0]["texto"]), [{**e[0], "tipo": "dato_sql"}], cuantitativa=True)

    def test_abstencion_no_puede_incluir_hechos_y_parcial_necesita_limite(self):
        for estado in ("sin_evidencia", "aclaracion", "parcial"):
            r = respuesta().model_copy(update={"estado": estado})
            with self.assertRaises(ValueError):
                validar_redaccion(r, self.e)

    def test_territorio_no_equipara_europa_con_union_europea(self):
        f = {"territorios": [{"codigo": "ES", "nombre": "Spain"}, {"codigo": "EU27_2020", "nombre": "European Union"}]}
        self.assertEqual(resolver_territorio("España", f), {"territorio_codigo": "ES"})
        with self.assertRaises(ErrorConsulta):
            resolver_territorio("Europa", f)
        f["territorios"].append({"codigo": "EU28", "nombre": "European Union (28)"})
        with self.assertRaises(ErrorConsulta):
            resolver_territorio("Unión Europea", f)

    def test_contrato_no_admite_sql_arbitrario(self):
        with self.assertRaises(ValidationError):
            Interpretacion.model_validate({"ruta": "documental", "consultas": [], "aclaracion": "", "motivo": "", "sql": "DROP TABLE datos"})

    def test_minimos_y_maximos_se_calculan_con_decimal_y_referencias(self):
        r = {"serie": {"unidad": "%"}, "resultados": [
            {"valor": v, "periodo": str(2000+i), "registro_id": str(i), "base_poblacional": "", "estado_resultado": "disponible"}
            for i, v in enumerate(("9.1234567890123456789", "9.1234567890123456788", "10"))]}
        resumen = resumir_serie(r)
        self.assertEqual(resumen["minimo"]["referencias"], ["1"])
        self.assertEqual(resumen["maximo"]["periodos"], ["2002"])
        r["resultados"][0]["estado_resultado"] = "dato_ausente"
        self.assertIsNone(resumir_serie(r))

    def test_no_resume_bases_poblacionales_distintas(self):
        r = {"serie": {"unidad": "%"}, "resultados": [
            {"valor": "1", "periodo": "2020T4", "registro_id": "1", "base_poblacional": "2011", "estado_resultado": "disponible"},
            {"valor": "2", "periodo": "2021T1", "registro_id": "2", "base_poblacional": "2021", "estado_resultado": "disponible"}]}
        self.assertIsNone(resumir_serie(r))

    def test_pib_sin_definir_no_permite_unidad_escogida_por_el_modelo(self):
        plan = Interpretacion(ruta="numerica", consultas=[], aclaracion="", motivo="")
        self.assertIsNotNone(aclaracion_necesaria("Compara el PIB de Italia y Reino Unido en 2019.", [], plan, {}))
        self.assertIsNone(aclaracion_necesaria("Compara el PIB real por habitante de ambos países en 2019.", [], plan, {}))
        self.assertIsNone(aclaracion_necesaria("¿Cómo se define el PIB?", [], plan.model_copy(update={"ruta":"documental"}), {}))

    def test_magnitud_de_descenso_conserva_todos_los_digitos(self):
        x = "1.123456789012345678901234567890123456789"
        r = {"serie": {}, "resultados": [{"periodo":p,"valor":v,"unidad":"%","anio_base":"","base_poblacional":"",
             "estado_resultado":"disponible","registro_id":p} for p,v in (("2020",x),("2021","0"))]}
        cambio = calcular_cambio(r,"2020","2021")
        self.assertEqual(cambio["magnitud_cambio"],x)
        self.assertEqual(cambio["sentido_cambio"],"descenso")
        self.assertEqual(cambio["diferencia"],"-"+x)

    def test_aclaracion_del_modelo_conserva_aviso_territorial_aleman(self):
        for ruta in ('numerica','aclaracion'):
            plan=Interpretacion(ruta=ruta,consultas=[],aclaracion='¿PIB nominal o real?',motivo='')
            aviso=aclaracion_necesaria('¿Cuánto aumentó el PIB de Alemania entre 1985 y 1995?',[],plan,{})
            self.assertIn('reunificación',aviso)
            self.assertIn('nominal',aviso)
        plan=plan.model_copy(update={'ruta':'documental'})
        self.assertIsNone(aclaracion_necesaria('Historia del PIB de Alemania entre 1985 y 1995',[],plan,{}))

    def test_geografia_ambigua_no_se_convierte_en_ausencia_de_datos(self):
        p=Interpretacion(ruta='documental',consultas=[],aclaracion='',motivo='')
        q=aclaracion_necesaria('¿Cómo evolucionó el desempleo en Europa Occidental en la década de 1970?',[],p,{})
        self.assertIn('países',q)
        self.assertIsNone(aclaracion_necesaria('Explica cualitativamente la evolución del desempleo en Europa Occidental',[],p,{}))
        self.assertIsNone(aclaracion_necesaria('Compara la tasa de desempleo en Europa: ESP y FRA',[],p,{}))
        q=aclaracion_necesaria('¿Cómo evolucionó el paro en Europa en 1980?',[],p,{})
        self.assertIn('frecuencia',q)

    def test_abstencion_muestra_ausencia_documental_y_aclaracion_numerica(self):
        r=Redaccion(estado='sin_evidencia',afirmaciones=[],faltante='Falta documentación del país.',pregunta_aclaracion='')
        texto=renderizar(r,[],[],['Concreta la unidad.'])
        self.assertIn('Falta documentación del país.',texto)
        self.assertIn('Concreta la unidad.',texto)

    def test_respuesta_parcial_expone_el_limite_antes_de_los_hechos_sin_repetirlo(self):
        r=respuesta().model_copy(update={'estado':'parcial','faltante':'Falta evidencia de las causas concretas.'})
        texto=renderizar(r,self.e,[])
        self.assertLess(texto.index(r.faltante),texto.index(r.afirmaciones[0].texto))
        self.assertEqual(texto.count(r.faltante),1)
        self.assertNotIn('No dispongo de evidencia suficiente para responder:',texto)

    def probar_correccion(self, segunda_correcta):
        rag = Rag.__new__(Rag)
        rag.interpretar, rag.responder = "interpretar", "redactar"
        rag.modelo = Mock()
        rag.modelo.ejecutar_api = False
        rag.modelo.registro.resumen.return_value = {}
        plan = Interpretacion(ruta="documental", consultas=[], aclaracion="", motivo="")
        mala = respuesta(cita="This sentence is not present in the evidence.")
        rag.modelo.llamar.side_effect = [(plan, {}), (mala, {}), (respuesta() if segunda_correcta else mala, {})]
        rag.preparar = Mock(return_value=({}, [], self.e, {}))
        with patch("scripts.rag_economico.bloquear", side_effect=lambda _: nullcontext()):
            resultado = rag.preguntar("¿Qué dice el documento?")
        return rag, resultado

    def test_pregunta_mixta_con_serie_ambigua_conserva_la_parte_historica(self):
        rag=Rag.__new__(Rag);rag.interpretar,rag.responder='interpretar','redactar';rag.modelo=Mock()
        rag.modelo.ejecutar_api=False;rag.modelo.registro.resumen.return_value={}
        plan=Interpretacion(ruta='mixta',consultas=[],aclaracion='',motivo='')
        rag.modelo.llamar.side_effect=[(plan,{}),(respuesta(),{})]
        rag.preparar=Mock(return_value=({},[],self.e,{}))
        rag.ejecutar_consulta=Mock()
        with patch('scripts.rag_economico.bloquear',side_effect=lambda _:nullcontext()):
            r=rag.preguntar('Explica las reformas y la evolución del PIB por habitante de China.')
        self.assertEqual(r['estado'],'parcial')
        self.assertTrue(r['redaccion']['afirmaciones'])
        self.assertIn('Has pedido PIB por habitante',r['redaccion']['faltante'])
        rag.ejecutar_consulta.assert_not_called()

    def test_limitacion_declarada_no_se_oculta_bajo_estado_respondida(self):
        rag=Rag.__new__(Rag);rag.interpretar,rag.responder='interpretar','redactar';rag.modelo=Mock()
        rag.modelo.ejecutar_api=False;rag.modelo.registro.resumen.return_value={}
        plan=Interpretacion(ruta='documental',consultas=[],aclaracion='',motivo='')
        borrador=respuesta().model_copy(update={'faltante':'Falta la parte cuantitativa solicitada.'})
        rag.modelo.llamar.side_effect=[(plan,{}),(borrador,{})]
        rag.preparar=Mock(return_value=({},[],self.e,{}))
        with patch('scripts.rag_economico.bloquear',side_effect=lambda _:nullcontext()):r=rag.preguntar('¿Qué pasó?')
        self.assertEqual(r['estado'],'parcial')
        self.assertIn('Falta la parte cuantitativa solicitada.',r['respuesta'])

    def test_interpretacion_truncada_archivada_permite_reutilizar_su_ampliacion(self):
        rag=Rag.__new__(Rag);rag.interpretar,rag.responder='interpretar','redactar';rag.modelo=Mock()
        rag.modelo.ejecutar_api=True;rag.modelo.registro.resumen.return_value={}
        rag.modelo.parametros.return_value={}
        rag.modelo.registro.existente.side_effect=SalidaTruncada(Decimal('.001'))
        rag.modelo.llamar.side_effect=[(Interpretacion(ruta='documental',consultas=[],aclaracion='',motivo=''),{}),(respuesta(),{})]
        rag.preparar=Mock(return_value=({},[],self.e,{}))
        with patch('scripts.rag_economico.bloquear',side_effect=lambda _:nullcontext()):r=rag.preguntar('¿Qué describe el documento?')
        self.assertEqual(r['estado'],'respondida')
        rag.modelo.registro.exigir.assert_not_called()

    def test_corrige_una_cita_invalida_con_el_mismo_modelo_y_la_revalida(self):
        rag, resultado = self.probar_correccion(True)
        self.assertEqual(resultado["estado"], "respondida")
        self.assertEqual(rag.modelo.llamar.call_count, 3)
        self.assertEqual(rag.modelo.llamar.call_args.args[0], "correccion_citas")
        self.assertTrue(resultado["incidencias_resueltas"][0]["correccion_validada"])

    def test_si_la_correccion_falla_no_hay_bucle_ni_se_publica_la_cita(self):
        rag, resultado = self.probar_correccion(False)
        self.assertEqual(resultado["estado"], "sin_evidencia")
        self.assertEqual(rag.modelo.llamar.call_count, 3)
        self.assertTrue(resultado["limites"])


class ModeloTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name) / "chat.sqlite"
        self.registro = Registro("prueba", "gpt-6.2-sol", Decimal("0.50"), self.ruta)
        self.addCleanup(self.registro.close)
        self.modelo = Modelo(Configuracion("clave-ficticia-de-prueba"), self.registro, True)
        self.parche = patch("scripts.llm_rag.OpenAI")
        self.cliente = self.parche.start()
        self.addCleanup(self.parche.stop)
        self.api = self.cliente.return_value.__enter__.return_value.responses.create
        self.api.return_value = SimpleNamespace(usage=SimpleNamespace(input_tokens=100, output_tokens=80),
            model="gpt-6.2-sol", status="completed", output_text=respuesta().model_dump_json(), id="req_ficticia")

    def llamar(self):
        return self.modelo.llamar("redaccion", "Instrucciones de prueba", {"pregunta": "prueba"}, Redaccion, 1000)

    def test_unico_modelo_sin_herramientas_almacenamiento_o_reintentos(self):
        r, uso = self.llamar()
        self.assertEqual(r.estado, "respondida")
        params = self.api.call_args.kwargs
        self.assertEqual(params["model"], "gpt-6.2-sol")
        self.assertEqual(params["tools"], [])
        self.assertFalse(params["store"])
        self.assertTrue(params["text"]["format"]["strict"])
        self.assertEqual(self.cliente.call_args.kwargs["max_retries"], 0)
        self.assertEqual(self.registro.gasto(), Decimal("0.001000"))
        self.assertNotIn("clave-ficticia-de-prueba", json.dumps(self.modelo.peticiones))
        self.llamar()
        self.assertEqual(self.api.call_count, 1)

    def test_sin_autorizacion_no_se_crea_cliente(self):
        self.modelo.ejecutar_api = False
        with self.assertRaisesRegex(ValueError, "autorizar"):
            self.llamar()
        self.cliente.assert_not_called()

    def test_presupuesto_insuficiente_bloquea_antes_de_enviar(self):
        self.registro.limite = Decimal("0.00000001")
        with self.assertRaisesRegex(ValueError, "presupuesto"):
            self.llamar()
        self.cliente.assert_not_called()

    def error_conexion(self,causa):
        error=APIConnectionError(request=httpx2.Request('POST','https://api.openai.com/v1/responses'))
        error.__cause__=causa
        return error

    def test_solo_repite_una_preconexion_fallida_y_cuenta_un_consumo(self):
        buena=self.api.return_value
        self.api.side_effect=[self.error_conexion(httpx2.ConnectError('No se estableció conexión')),buena]
        _,uso=self.llamar()
        self.assertEqual(self.api.call_count,2)
        self.assertEqual(uso['reintentos_preconexion'],1)
        self.assertEqual(self.registro.gasto(),Decimal('0.001000'))

    def test_un_timeout_de_lectura_no_se_repite_y_conserva_su_reserva(self):
        self.api.side_effect=self.error_conexion(httpx2.ReadTimeout('Sin confirmación'))
        with self.assertRaises(APIConnectionError):self.llamar()
        self.assertEqual(self.api.call_count,1)
        self.assertEqual(self.registro.cx.execute('SELECT estado FROM solicitudes').fetchone()[0],'ambigua')
        self.assertGreater(self.registro.gasto(),0)

    def test_dos_fallos_de_preconexion_no_generan_un_bucle_ni_cargo_confirmado(self):
        self.api.side_effect=self.error_conexion(httpx2.ConnectTimeout('No se estableció conexión'))
        with self.assertRaises(APIConnectionError):self.llamar()
        self.assertEqual(self.api.call_count,2)
        self.assertEqual(self.registro.cx.execute('SELECT estado FROM solicitudes').fetchone()[0],'sin_envio')
        self.assertEqual(self.registro.gasto(),0)

    def test_error_ambiguo_no_se_repite(self):
        self.api.side_effect = RuntimeError("fallo simulado")
        with self.assertRaises(RuntimeError):
            self.llamar()
        with self.assertRaisesRegex(RuntimeError, "no reutilizable"):
            self.llamar()
        self.assertEqual(self.api.call_count, 1)
        self.assertGreater(self.registro.gasto(), 0)

    def test_salida_incompleta_registra_uso_y_no_se_repite(self):
        self.api.return_value.status = "incomplete"
        with self.assertRaisesRegex(RuntimeError, "no completó"):
            self.llamar()
        self.assertEqual(self.registro.gasto(), Decimal("0.001000"))
        with self.assertRaises(RuntimeError):
            self.llamar()
        self.assertEqual(self.api.call_count, 1)

    def test_solo_amplia_una_salida_confirmada_truncada_y_conserva_ambos_costes(self):
        buena=self.api.return_value
        truncada=SimpleNamespace(**vars(buena));truncada.status='incomplete';truncada.incomplete_details=SimpleNamespace(reason='max_output_tokens')
        self.api.side_effect=[truncada,buena]
        def enviar():return llamar_con_salida_completa(self.modelo,'redaccion','Instrucciones de prueba',{'pregunta':'prueba'},Redaccion,1000)
        r,uso=enviar()
        self.assertEqual(r.estado,'respondida');self.assertEqual(self.api.call_count,2)
        self.assertEqual(self.api.call_args.kwargs['max_output_tokens'],2000)
        self.assertTrue(uso['ampliacion_por_truncamiento_confirmado'])
        self.assertEqual(self.registro.gasto(),Decimal('.002000'))
        enviar();self.assertEqual(self.api.call_count,2)

    def test_no_amplia_rechazo_por_contenido_ni_truncamiento_sin_causa_confirmada(self):
        self.api.return_value.status='incomplete';self.api.return_value.incomplete_details=SimpleNamespace(reason='content_filter')
        with self.assertRaises(RuntimeError):llamar_con_salida_completa(self.modelo,'redaccion','Prueba',{},Redaccion,1000)
        self.assertEqual(self.api.call_count,1)

    def test_dos_salidas_truncadas_terminan_sin_un_tercer_envio(self):
        self.api.return_value.status='incomplete';self.api.return_value.incomplete_details=SimpleNamespace(reason='max_output_tokens')
        with self.assertRaises(SalidaTruncada):llamar_con_salida_completa(self.modelo,'redaccion','Prueba',{},Redaccion,1000)
        self.assertEqual(self.api.call_count,2)

    def test_sesion_no_reinicia_modelo_o_presupuesto(self):
        with self.assertRaisesRegex(ValueError, "otro modelo o presupuesto"):
            Registro("prueba", "gpt-6.2-sol", Decimal("1"), self.ruta)


class ConsultaOrquestadaTests(unittest.TestCase):
    def setUp(self):
        self.fixture = test_base_series.BaseSeriesTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.rag = Rag.__new__(Rag)
        self.f = {"fuente_id": "WB_WDI", "indicador_codigo": "PARO", "frecuencia": "A", "unidad": "% of total labor force", "anio_base": "",
                  "territorios": [{"codigo": "ESP", "nombre": "Spain"}], "clasificaciones": {"sexo": [], "edad": [], "fuente_estadistica": []}}
        self.s = Seleccion(ficha_id="ficha-real", territorio="España", desde="2008", hasta="2015", sexo=None, edad=None,
                          fuente_estadistica=None, serie_id=None, calcular_cambio=True)

    def test_consulta_y_cambio_proceden_de_codigo_y_conservan_ausencias(self):
        with patch("scripts.rag_economico.conectar_lectura", side_effect=self.fixture.lectura):
            q = self.rag.ejecutar_consulta(self.s, {"ficha-real": self.f})
        self.assertEqual(q["resultado"]["resultados"][0]["valor"], "11.25")
        self.assertEqual(q["cambio"]["diferencia"], "10.81")
        self.assertEqual(q["resultado"]["resultados"][1]["estado_resultado"], "dato_ausente")
        texto = renderizar(Redaccion(estado="sin_evidencia", afirmaciones=[], faltante="", pregunta_aclaracion=""), [], [q])
        self.assertIn("| 2008 | 11,25 |", texto)
        self.assertNotIn("| Registro |\n\n|", texto)

    def test_codigo_de_ficha_inventado_o_dimension_no_listada_no_consulta(self):
        with patch("scripts.rag_economico.conectar_lectura") as conectar:
            with self.assertRaises(ErrorConsulta):
                self.rag.ejecutar_consulta(self.s, {})
            with self.assertRaises(ErrorConsulta):
                self.rag.ejecutar_consulta(self.s.model_copy(update={"sexo": "INVENTADO"}), {"ficha-real": self.f})
        conectar.assert_not_called()

    def test_filtros_de_clasificacion_se_aplican_antes_del_limite_de_candidatos(self):
        original = next(r for r in self.fixture.filas if r['fuente_id']=='ESTAT_PARO' and r['tipo_registro']=='serie' and r['sexo']=='F')
        filas = [{**original, 'registro_id':f'extra:{i}', 'serie_id':f'extra:{i}'} for i in range(1002)]
        self.fixture.cx.executemany(f"INSERT INTO series({','.join(CAMPOS)}) VALUES({','.join('?' for _ in CAMPOS)})",
                                   [[r[c] or None for c in CAMPOS] for r in filas])
        self.fixture.cx.commit()
        with closing(self.fixture.lectura()) as c:
            r = consultar_serie(c,'ESTAT_PARO','une_rt_a','2020','2020',territorio_codigo='ES',filtros={'sexo':'M','edad':'Y15-74'})
        self.assertEqual(r['resultados'][0]['valor'],'16.0')


if __name__ == "__main__":
    unittest.main()
