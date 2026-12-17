import sqlite3
import unittest
from scripts.seleccion_datos import opciones_territorio,paises_pedidos,cobertura_para_plan
from scripts.rag_economico import resolver_territorio

class SeleccionDatosTests(unittest.TestCase):
    def test_corea_sur_no_se_confunde_con_corea_norte(self):
        f={'territorios':[{'codigo':'KOR','nombre':'Korea, Rep.'},{'codigo':'PRK','nombre':"Korea, Dem. People's Rep."}]}
        self.assertEqual(resolver_territorio('Corea del Sur',f),{'territorio_codigo':'KOR'})
        self.assertEqual(resolver_territorio('Corea del Norte',f),{'territorio_codigo':'PRK'})

    def test_grecia_resuelve_codigo_eurostat_y_no_convierte_preposiciones_en_paises(self):
        f={'territorios':[{'codigo':'EL','nombre':'Greece'}]}
        self.assertEqual(resolver_territorio('Grecia',f),{'territorio_codigo':'EL'})
        self.assertFalse(paises_pedidos('¿Qué fue el Plan Marshall y qué objetivos tenía?'))
        self.assertEqual([p['codigo_3'] for p in paises_pedidos('¿Qué ocurrió en Corea del Sur?')],['KOR'])

    def test_cobertura_no_mezcla_sectores_ni_fabrica_valores(self):
        c=sqlite3.connect(':memory:');c.row_factory=sqlite3.Row
        try:
            c.execute('CREATE TABLE catalogo_series(fuente_id,indicador_codigo,territorio_codigo,territorio_nombre,frecuencia,unidad,serie_id,texto,anio_base,sexo,edad,fuente_estadistica)')
            c.execute('CREATE TABLE observaciones(fuente_id,indicador_codigo,territorio_codigo,territorio_nombre,frecuencia,unidad,serie_id,periodo,estado_calidad,anio_base,sexo,edad,fuente_estadistica)')
            for sid,sector,anio in [('total','S13','2012'),('central','S1311','2010')]:
                c.execute('INSERT INTO catalogo_series VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',('ESTAT_DEUDA','GD','EL','','A','PC_GDP',sid,'sector: '+sector,'','','',''))
                c.execute('INSERT INTO observaciones VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',('ESTAT_DEUDA','GD','EL','','A','PC_GDP',sid,anio,'original_sin_armonizar','','','',''))
            f={'fuente_id':'ESTAT_DEUDA','indicador_codigo':'GD','frecuencia':'A','unidad':'PC_GDP','unidad_original_serie':'PC_GDP','territorios':[{'codigo':'EL','nombre':'Greece'}],
               'metadatos_complementarios':{'etiquetas_dimensiones':{'sector':{'S13':'General government','S1311':'Central government'}}}}
            r=cobertura_para_plan(c,f,paises_pedidos('Grecia'),'Grecia en 2010 y 2012')
            opciones={x['serie_id']:x for x in r[0]['opciones']}
            self.assertEqual(opciones['total']['anios_pedidos_disponibles'],['2012'])
            self.assertEqual(opciones['central']['anios_pedidos_disponibles'],['2010'])
            self.assertEqual(opciones['total']['dimensiones_documentadas']['sector']['etiqueta'],'General government')
            self.assertNotIn('valor',str(opciones))
        finally:c.close()

if __name__=='__main__':unittest.main()
