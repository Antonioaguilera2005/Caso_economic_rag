import copy
import unittest
from unittest.mock import patch
from scripts.series_derivadas import consultar_pib_mpd,crecimiento_medio
from scripts.consulta_series import ErrorConsulta

def entrada(codigo,valores):
    unidad='dólares internacionales de 2011 por habitante' if codigo=='gdppc' else 'miles de personas'
    serie={'fuente_id':'MPD_2023','indicador_codigo':codigo,'indicador_nombre':codigo,'territorio_codigo':'JPN','territorio_nombre':'Japan','unidad':unidad,'anio_base':'2011' if codigo=='gdppc' else '', 'frecuencia':'A'}
    return {'serie':serie,'fuente':{'fuente_id':'MPD_2023','titulo':'Fuente sintética','url_origen':'https://example.org','institucion':'Prueba'},
        'desde':'1955','hasta':'1957','consultas':[{'sql':'SELECT datos sinteticos','parametros':{}}],'advertencias':[],
        'resultados':[{'periodo':str(1955+i),'valor':v,'valor_original':v,'registro_id':codigo+':'+str(i),'estado_resultado':'disponible','ubicacion':'fila sintética','base_poblacional':'','banderas':'','notas_registro':''} for i,v in enumerate(valores)]}

class DerivadasTests(unittest.TestCase):
    def test_producto_exacto_con_procedencia_y_dos_definiciones_de_media(self):
        pc=entrada('gdppc',['100','110','121']);pop=entrada('pop',['1000','1000','1000'])
        with patch('scripts.series_derivadas.consultar_serie',side_effect=[pc,pop]):r=consultar_pib_mpd(None,'1955','1957',{'territorio_codigo':'JPN'})
        self.assertEqual([x['valor'] for x in r['resultados']],['100000','110000','121000'])
        self.assertTrue(r['es_derivada']);self.assertIn('NO ES UNA OBSERVACIÓN PUBLICADA',r['texto_evidencia'])
        self.assertEqual(r['resultados'][0]['registros_entrada'],['gdppc:0','pop:0'])
        m=crecimiento_medio(r)
        self.assertEqual(m['numero_variaciones_anuales'],2)
        self.assertEqual(m['media_aritmetica_tasas_anuales_pct'],'10.000000000000')
        self.assertEqual(m['tasa_compuesta_anual_cagr_pct'],'10.000000000000')
        self.assertEqual(pc['resultados'][0]['valor'],'100')

    def test_no_rellena_ausencias_ni_promedia_un_intervalo_incompleto(self):
        pc=entrada('gdppc',['100','110','121']);pop=entrada('pop',['1000','','1000'])
        pop['resultados'][1]['estado_resultado']='dato_ausente'
        with patch('scripts.series_derivadas.consultar_serie',side_effect=[pc,pop]):r=consultar_pib_mpd(None,'1955','1957',{'territorio_codigo':'JPN'})
        self.assertEqual(r['resultados'][1]['valor'],'')
        self.assertIsNone(crecimiento_medio(r))

    def test_rechaza_unidades_o_territorios_incompatibles(self):
        for campo,valor in [('unidad','personas'),('territorio_codigo','FRA')]:
            pc=entrada('gdppc',['100','110','121']);pop=entrada('pop',['1000','1000','1000']);pop['serie'][campo]=valor
            with patch('scripts.series_derivadas.consultar_serie',side_effect=[pc,pop]),self.assertRaises(ErrorConsulta):consultar_pib_mpd(None,'1955','1957',{'territorio_codigo':'JPN'})

    def test_no_aplica_crecimiento_de_niveles_a_tasas_o_a_series_con_ruptura(self):
        r=entrada('tasa',['1','2','3']);r['serie'].update(fuente_id='WB_WDI',indicador_codigo='NY.GDP.MKTP.KD.ZG',unidad='%')
        self.assertIsNone(crecimiento_medio(r))
        r['serie']['indicador_codigo']='NY.GDP.MKTP.KD'
        r['resultados'][1]['contexto_comparabilidad']=[{'campo':'ambito_territorial','valor':'distinto'}]
        self.assertIsNone(crecimiento_medio(r))

if __name__=='__main__':unittest.main()
