import unittest
from scripts.recuperacion_aspectos import consultas_validas,intercalar_aspectos,fuentes_por_tema,validar_seleccion
from scripts.catalogo_conceptos import candidatas_conceptuales,evolucion_por_habitante
from scripts.contratos_rag import Interpretacion
from scripts.rag_economico import aclaracion_necesaria

class RecuperacionAspectosTests(unittest.TestCase):
    def test_intercalado_reserva_cada_aspecto_y_conserva_ids(self):
        def filas(*ids):return [{'documento_id':i} for i in ids]
        resultado=intercalar_aspectos(filas('a','b','c'),[filas('a','china'),filas('nigeria','b')],4)
        self.assertEqual([r['documento_id'] for r in resultado],['a','nigeria','b','china'])

    def test_consultas_repetidas_largas_o_vacias_no_generan_mas_llamadas(self):
        self.assertEqual(consultas_validas('Pregunta original',['PREGUNTA original','  ','x'*401,'China reform','China  reform']),['China reform'])
        self.assertEqual(len(consultas_validas('Pregunta',[str(i)+' consulta' for i in range(10)])),4)

    def test_el_esquema_estricto_y_archivos_antiguos_son_compatibles(self):
        plan=Interpretacion(ruta='documental',consultas=[],aclaracion='',motivo='')
        self.assertEqual(plan.busquedas_documentales,[])
        esquema=Interpretacion.model_json_schema()
        self.assertEqual(set(esquema['required']),set(esquema['properties']))
        self.assertFalse(esquema['additionalProperties'])

    def test_la_via_de_catalogo_no_confunde_per_capita_con_total_ni_deuda(self):
        fichas=[{'ficha_id':c,'fuente_id':'prueba','indicador_codigo':c,'frecuencia':'A'} for c in ('gdppc','NY.GDP.MKTP.KD','NY.GDP.PCAP.KD','GD')]
        self.assertEqual([f['indicador_codigo'] for f in candidatas_conceptuales('PIB por habitante de China',fichas)],['gdppc','NY.GDP.PCAP.KD'])
        self.assertEqual([f['indicador_codigo'] for f in candidatas_conceptuales('deuda sobre PIB',fichas)],['GD'])

    def test_convencion_historica_no_cambia_unidad_pedida(self):
        self.assertTrue(evolucion_por_habitante('Evolución del PIB per cápita de China desde 1978'))
        self.assertFalse(evolucion_por_habitante('Evolución del PIB per cápita nominal de China'))
        from scripts.contratos_rag import Seleccion
        s=Seleccion(ficha_id='m',territorio='China',desde='1978',hasta='2022',sexo=None,edad=None,fuente_estadistica=None,serie_id=None,calcular_cambio=True)
        p=Interpretacion(ruta='mixta',consultas=[s],aclaracion='',motivo='')
        self.assertIsNone(aclaracion_necesaria('Evolución del PIB por habitante desde 1978',[],p,{'m':{'fuente_id':'MPD_2023','indicador_codigo':'gdppc'}}))
        exportacion=s.model_copy(update={'ficha_id':'exp'})
        p=p.model_copy(update={'consultas':[s,exportacion]})
        fichas={'m':{'fuente_id':'MPD_2023','indicador_codigo':'gdppc'},'exp':{'fuente_id':'WB_WDI','indicador_codigo':'NE.EXP.GNFS.CD'}}
        self.assertIsNone(aclaracion_necesaria('Compara las exportaciones y el PIB por habitante de Nigeria entre 1985 y 1987',[],p,fichas))

    def test_ampliacion_real_conserva_procedencia_y_no_cita_reformulaciones(self):
        from unittest.mock import Mock
        from types import SimpleNamespace
        from scripts.rag_economico import Rag
        r=Rag.__new__(Rag)
        r.motor=SimpleNamespace(documentos={k:{'documento_id':k,'tipo':'documental','titulo':'Documento '+k,'texto':'Pasaje literal '+k,'referencias':[{'fuente_id':k}]} for k in ('a','b')})
        r.vecinos_documentales={}
        from scripts.contratos_rag import SeleccionEvidencias
        r.seleccionar='Instrucciones de selección';r.modelo=Mock()
        r.modelo.llamar.return_value=(SeleccionEvidencias(documento_ids=['D001','D001','D999','D002'],aspectos_sin_respaldo=[],busquedas_adicionales=[]),{})
        ranking={'semantica':[{'documento_id':'b'}],'hibrida':[{'documento_id':'b'}]}
        r.recuperar=Mock(return_value=({'documental':ranking},{'en_cache':True}))
        p=Interpretacion(ruta='mixta',consultas=[],aclaracion='',motivo='',busquedas_documentales=['Una reforma histórica'])
        uso={'contexto':{'seleccion':[{'documento_id':'a'}]}}
        e=r.ampliar_documentos('Explica dos episodios',p,[],uso)
        self.assertEqual({x['referencias'][0]['fuente_id'] for x in e},{'a','b'})
        self.assertNotIn('Una reforma histórica',' '.join(x['texto'] for x in e))
        self.assertEqual(len(uso['recuperacion_por_aspectos']),1)
        r.recuperar.assert_called_once_with('Una reforma histórica',tipos=('documental',))
        self.assertEqual(uso['seleccion_pertinencia'][0]['referencias_descartadas'],['D999'])
        self.assertEqual(uso['seleccion_pertinencia'][0]['duplicados_descartados'],1)
        r.modelo.llamar.return_value=(SeleccionEvidencias(documento_ids=['D999'],aspectos_sin_respaldo=[],busquedas_adicionales=[]),{})
        e=r.ampliar_documentos('Explica dos episodios',p,[],uso)
        self.assertEqual({x['referencias'][0]['fuente_id'] for x in e},{'a','b'})
        self.assertTrue(uso['seleccion_pertinencia'][0]['seleccion_por_recuperacion_de_respaldo'])

    def test_fuentes_por_tema_no_prioriza_una_sola_palabra_generica(self):
        fuentes=[{'fuente_id':'origen','temas':['Alemania','Primera Guerra Mundial','hiperinflación']},
                 {'fuente_id':'roma','temas':['CEE','Tratado de Roma']}]
        self.assertEqual(fuentes_por_tema('Alemania y la Primera Guerra Mundial',fuentes),['origen'])
        self.assertEqual(fuentes_por_tema('Comunidad Económica Europea: Tratados de Roma',fuentes),['roma'])
        self.assertEqual(fuentes_por_tema('Alemania y su PIB',fuentes),[])

    def test_seleccion_no_inventa_documentos_y_la_ampliacion_termina(self):
        with self.assertRaises(ValueError):validar_seleccion(['inexistente'],[{'documento_id':'a'}])
        with self.assertRaises(ValueError):validar_seleccion(['a','a'],[{'documento_id':'a'}])

    def test_busqueda_adicional_tiene_una_sola_ronda_y_conserva_los_ids_validos(self):
        from unittest.mock import Mock
        from types import SimpleNamespace
        from scripts.rag_economico import Rag
        from scripts.contratos_rag import SeleccionEvidencias
        r=Rag.__new__(Rag);r.seleccionar='Seleccionar';r.modelo=Mock();r.vecinos_documentales={}
        r.motor=SimpleNamespace(documentos={k:{'documento_id':k,'tipo':'documental','titulo':k,'texto':'Pasaje literal suficientemente largo '+k,'referencias':[{'fuente_id':k}]} for k in ('a','b','c')})
        def ranking(did):return {'documental':{'semantica':[{'documento_id':did}],'hibrida':[{'documento_id':did}]}},{}
        r.recuperar=Mock(side_effect=[ranking('b'),ranking('c')])
        r.modelo.llamar.side_effect=[
            (SeleccionEvidencias(documento_ids=['D001','D002'],aspectos_sin_respaldo=['Falta otra parte'],busquedas_adicionales=['Otra parte documentada']),{}),
            (SeleccionEvidencias(documento_ids=['D001','D003'],aspectos_sin_respaldo=[],busquedas_adicionales=['No debe generar otra búsqueda']),{})]
        p=Interpretacion(ruta='documental',consultas=[],aclaracion='',motivo='',busquedas_documentales=['Primer aspecto'])
        e=r.ampliar_documentos('Pregunta original',p,[],{'contexto':{'seleccion':[{'documento_id':'a'}]}})
        self.assertEqual(r.recuperar.call_count,2);self.assertEqual(r.modelo.llamar.call_count,2)
        self.assertEqual({x['referencias'][0]['fuente_id'] for x in e},{'a','c'})
        self.assertTrue(r.modelo.llamar.call_args.args[2]['ultima_seleccion'])

if __name__=='__main__':unittest.main()
