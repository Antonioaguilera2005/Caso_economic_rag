import unittest
from scripts.etiquetas_inflacion import normalizar_serie,cargar
from scripts.seleccion_datos import filtrar_fichas,paises_pedidos
from scripts.consulta_series import consultar_serie, ErrorConsulta
from tests import test_base_series

class EtiquetasInflacionTests(unittest.TestCase):
    def test_consulta_valida_dimension_fisica_y_conserva_valor_sin_reescalar(self):
        base=test_base_series.BaseSeriesTests();base.setUp();self.addCleanup(base.doCleanups)
        cx=base.lectura()
        cx.execute("UPDATE fuentes SET fuente_id='WB_INFLACION',sha256_origen=? WHERE fuente_id='WB_WDI'",(cargar()['sha256_datos'],))
        for tabla in ('series','observaciones','ausencias'):
            cx.execute(f"UPDATE {tabla} SET fuente_id='WB_INFLACION',indicador_codigo='hcpi_a',unidad='Inflation' WHERE fuente_id='WB_WDI'")
        r=consultar_serie(cx,'WB_INFLACION','hcpi_a','2008','2008',territorio_codigo='ESP',filtros={'unidad':'%'})
        self.assertEqual(r['resultados'][0]['valor'],'11.25')
        self.assertEqual(r['resultados'][0]['unidad'],'%')
        self.assertEqual(r['serie']['seleccion_original']['unidad'],'Inflation')
        self.assertIn('Unidad documentada',r['texto_evidencia'])
        from scripts.rag_economico import renderizar
        from scripts.contratos_rag import Redaccion
        salida=renderizar(Redaccion(estado='sin_evidencia',afirmaciones=[],faltante='',pregunta_aclaracion=''),[],[{'resultado':r,'cambio':None}])
        self.assertIn('One-Stop Source',salida)
        self.assertNotIn('JST R6',salida)
        self.assertEqual(cx.execute("SELECT unidad FROM observaciones WHERE fuente_id='WB_INFLACION' LIMIT 1").fetchone()[0],'Inflation')
        cx.execute("UPDATE observaciones SET unidad='unidad_distinta' WHERE fuente_id='WB_INFLACION'")
        with self.assertRaisesRegex(ErrorConsulta,'contradice'):
            consultar_serie(cx,'WB_INFLACION','hcpi_a','2008','2008',territorio_codigo='ESP')

    def test_interpretacion_no_altera_la_dimension_original_del_sql(self):
        d=cargar();s={'fuente_id':'WB_INFLACION','indicador_codigo':'hcpi_a','frecuencia':'A','unidad':'Inflation','seleccion_original':{'unidad':'Inflation'}}
        n=normalizar_serie(s,d['sha256_datos'])
        self.assertEqual(n['unidad'],'%');self.assertEqual(n['seleccion_original']['unidad'],'Inflation')
        self.assertEqual(s['unidad'],'Inflation')
        self.assertIn('procedencia_unidad',n['metadatos_complementarios'])
        self.assertEqual(normalizar_serie(s,'otra-version')['unidad'],'Inflation')
        s['indicador_codigo']='hcpi_m';self.assertEqual(normalizar_serie(s,d['sha256_datos'])['unidad'],'Inflation')

    def test_filtrar_geografia_no_sustituye_una_fuente_explicita(self):
        jst={'fuente_id':'JST_R6','territorios':[{'codigo':'DEU','nombre':'Germany'}]}
        wdi={'fuente_id':'WB_WDI','territorios':[{'codigo':'CHN','nombre':'China'}]}
        pedidos=paises_pedidos('China')
        self.assertEqual(filtrar_fichas([jst,wdi],pedidos,'China'),[wdi])
        self.assertEqual(filtrar_fichas([jst,wdi],pedidos,'Según JST R6, China'),[jst])

if __name__=='__main__':unittest.main()
