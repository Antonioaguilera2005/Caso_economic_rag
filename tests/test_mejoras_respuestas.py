"""Regresiones sobre contexto truncado, procedencia y cifras documentales mezcladas con SQL."""

import io
import json
import tempfile
import unittest
from pathlib import Path

from scripts.contexto_rag import empaquetar, medir_tokens, indice_vecinos
from scripts.csv_comun import EscritorParte
from scripts.csv_documentos import exportar_html
from scripts.ampliar_fuentes_documentales import exportar_txt, entradas_ampliacion
from scripts.busqueda_local import expresion_consulta
from scripts.contratos_rag import Redaccion
from scripts.rag_economico import validar_redaccion
from scripts.consolidar_corpus_activo import combinar
from scripts.descargar_fuentes import huella
from decimal import Decimal


def doc(texto, grupo="g1", pos=0, fuente="X"):
    return {"tipo":"documental", "titulo":"Fuente", "texto":texto,
            "referencias":[{"fuente_id":fuente,"grupo_id":grupo,"inicio_grupo":str(pos)}]}


def redaccion(texto, citas):
    return Redaccion.model_validate({"estado":"respondida","afirmaciones":[{"texto":texto,"citas":citas}],
                                    "faltante":"","pregunta_aclaracion":""})


class ContextoTests(unittest.TestCase):
    def test_presupuesto_preserva_pasajes_enteros_y_unicode(self):
        docs={"a":doc("Inflación española: 漢字 👩🏽‍💻. "*25),"b":doc("Bretton Woods tuvo tipos fijos. "*35, pos=700)}
        limite=medir_tokens([{"evidencia_id":"E01","tipo":"documental","titulo":"Fuente",
                             "texto":docs['a']['texto'],"referencias":docs['a']['referencias']}])
        evidencias,control=empaquetar([{"documento_id":"a"},{"documento_id":"b"}],docs,max_tokens=limite)
        self.assertEqual(len(evidencias),1)
        self.assertEqual(evidencias[0]['texto'],docs['a']['texto'])
        self.assertLessEqual(control['tokens_documentales'],limite)

    def test_vecinos_no_cruzan_fuentes_o_secciones(self):
        docs={"a":doc("inicio",pos=0),"b":doc("continuación",pos=300),
              "c":doc("otra sección",grupo="g2"),"d":doc("otro autor",fuente="Y")}
        vecinos=indice_vecinos(docs)
        self.assertEqual(vecinos['a'],['b'])
        evidencias,control=empaquetar([{"documento_id":"a"}],docs,vecinos)
        self.assertEqual([e['texto'] for e in evidencias],['inicio','continuación'])
        self.assertEqual(evidencias[1]['referencias'],docs['b']['referencias'])
        self.assertEqual(control['seleccion'][1]['motivo'],'adyacente_mismo_grupo')

    def test_candidato_largo_no_impide_incluir_otro_que_cabe(self):
        docs={"a":doc("Muy largo. "*1000),"b":doc("Evidencia relevante completa.")}
        e,_=empaquetar([{"documento_id":"a"},{"documento_id":"b"}],docs,max_tokens=200)
        self.assertEqual([x['texto'] for x in e],[docs['b']['texto']])

    def test_id_repetido_no_repite_contexto(self):
        docs={"a":doc("Un pasaje literal que se recupera mediante varios métodos.")}
        e,_=empaquetar([{"documento_id":"a"}]*4,docs)
        self.assertEqual(len(e),1)

    def test_textos_casi_iguales_con_negacion_distinta_no_se_descartan(self):
        comun="La fuente describe el mismo marco institucional y el mismo periodo económico. "*20
        docs={'a':doc(comun+'La reforma causó inflación.'),'b':doc(comun+'La reforma no causó inflación.',fuente='Y')}
        e,_=empaquetar([{'documento_id':'a'},{'documento_id':'b'}],docs)
        self.assertEqual(len(e),2)


class CifrasTests(unittest.TestCase):
    def test_notacion_cientifica_no_elude_la_exigencia_de_sql(self):
        texto="El importe fue de 1e10 dólares."
        r=redaccion(texto,[{"evidencia_id":"E1","cita_literal":texto}])
        with self.assertRaises(ValueError):
            validar_redaccion(r,[{"evidencia_id":"E1","tipo":"documental","texto":texto}])

    def test_signo_menos_unicode_no_convierte_positivo_en_negativo(self):
        r=redaccion('El crecimiento fue de −5 %.',[{"evidencia_id":"E1","cita_literal":"El crecimiento fue de 5 %."}])
        with self.assertRaises(ValueError):
            validar_redaccion(r,[{"evidencia_id":"E1","tipo":"dato_sql","texto":"El crecimiento fue de 5 %."}])

    def test_fecha_historica_completa_puede_citar_documento(self):
        texto="La decisión se anunció el 15 de agosto de 1971."
        r=redaccion(texto,[{"evidencia_id":"E1","cita_literal":texto}])
        validar_redaccion(r,[{"evidencia_id":"E1","tipo":"documental","texto":texto}])

    def test_sql_ajeno_no_legaliza_porcentaje_del_documento(self):
        texto="La inflación fue del 12.5 por ciento."
        sql="Valor de desempleo seleccionado: 7.25."
        r=redaccion(texto,[{"evidencia_id":"E1","cita_literal":texto},
                           {"evidencia_id":"E2","cita_literal":sql}])
        with self.assertRaisesRegex(ValueError,"requiere evidencia SQL"):
            validar_redaccion(r,[{"evidencia_id":"E1","tipo":"documental","texto":texto},
                                 {"evidencia_id":"E2","tipo":"dato_sql","texto":sql}])

    def test_porcentaje_con_apariencia_de_anio_sigue_siendo_cifra(self):
        texto="La inflación fue del 2022 %."
        r=redaccion(texto,[{"evidencia_id":"E1","cita_literal":texto}])
        with self.assertRaises(ValueError):
            validar_redaccion(r,[{"evidencia_id":"E1","tipo":"documental","texto":texto}])


class OriginalesTests(unittest.TestCase):
    def test_consolidacion_conserva_literal_decimal_y_cuenta_nuevas_fuentes(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'base.json';destino=Path(d)/'activo.json'
            base.write_text('{"fuentes":[{"contexto":{"fuente_id":"BASE"},"registros":[{"tipo_registro":"observacion","valor":0.123456789012345678901234567890}]}\n  ],\n  "resumen":{"registros":1,"por_tipo":{"observacion":1},"fuentes":1}\n}\n',encoding='utf-8',newline='\n')
            control={'sha256_json':huella(base),'filas':1,'por_tipo':{'observacion':1},'sha256_contextos':{'BASE':'verificada'}}
            extra={'fuentes':[{'contexto':{'fuente_id':'NUEVA'},'registros':[{'tipo_registro':'fuente'},{'tipo_registro':'texto','texto':'Documento original.'}]}]}
            r=combinar(base,extra,destino,control,'a'*64)
            x=json.loads(destino.read_text(encoding='utf-8'),parse_float=Decimal)
            self.assertEqual(x['fuentes'][0]['registros'][0]['valor'],Decimal('0.123456789012345678901234567890'))
            self.assertIn('0.123456789012345678901234567890',destino.read_text(encoding='utf-8'))
            self.assertEqual(x['resumen']['registros'],3)
            self.assertEqual(x['resumen']['fuentes'],2)
            self.assertTrue(r['observaciones_originales_sin_reinterpretar'])

    def test_consolidacion_no_acepta_base_con_huella_cambiada(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'base.json';p.write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'cambió'):
                combinar(p,{'fuentes':[]},Path(d)/'activo.json',{'sha256_json':'0'*64},'a'*64)

    def test_html_con_codificacion_declarada_y_selector_no_incluye_menu(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fuente.html'
            p.write_bytes('<html><body><p>Menú ajeno</p><div id="original"><p>Inflación y política monetaria.</p></div></body></html>'.encode('cp1252'))
            s=io.StringIO();e=EscritorParte(s,'X')
            exportar_html(p,{'url_origen':'https://example.org','codificacion_html':'cp1252','selector_html':{'id':'original'}},e)
            self.assertIn('Inflación',s.getvalue())
            self.assertNotIn('Menú ajeno',s.getvalue())

    def test_selector_que_desaparece_no_acepta_pagina_completa(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fuente.html';p.write_text('<html><body><p>Otro contenido.</p></body></html>',encoding='utf-8')
            with self.assertRaises(ValueError):
                exportar_html(p,{'selector_html':{'id':'ausente'}},EscritorParte(io.StringIO(),'X'))

    def test_txt_preserva_cuerpo_y_posicion_sin_boilerplate_editorial(self):
        original='Cabecera editorial\n*** START OF THE PROJECT GUTENBERG EBOOK TEST ***\n\nCHAPTER I\n\nThe argument concerns Europe.\n\n*** END OF THE PROJECT GUTENBERG EBOOK TEST ***\nLicencia editorial'
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fuente.txt';p.write_text(original,encoding='utf-8')
            s=io.StringIO();exportar_txt(p,{},EscritorParte(s,'X'))
            self.assertIn('The argument concerns Europe.',s.getvalue())
            self.assertNotIn('Cabecera editorial',s.getvalue())
            self.assertNotIn('Licencia editorial',s.getvalue())
            self.assertIn('caracteres',s.getvalue())

    def test_frases_bilingues_no_se_activan_por_una_palabra_aislada(self):
        g=[['patron oro','gold standard']]
        self.assertIn('"gold standard"',expresion_consulta('El patrón oro',g))
        self.assertNotIn('"gold standard"',expresion_consulta('El patrón de empleo',g))


if __name__ == '__main__':
    unittest.main()
