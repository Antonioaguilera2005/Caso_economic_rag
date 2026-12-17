import copy
import unittest
from scripts.comparar_consultas import comparar

def consulta(pais,valor,sector='S13'):
    return {'resultado':{'serie':{'fuente_id':'ESTAT_DEUDA','indicador_codigo':'GD','frecuencia':'A','unidad':'PC_GDP','territorio_codigo':pais,'texto':f'sector: {sector}\ngeo: {pais}'},
        'resultados':[{'periodo':'2012','valor':valor,'estado_resultado':'disponible','registro_id':pais+':2012'}]}}

class CompararConsultasTests(unittest.TestCase):
    def test_puntos_porcentuales_exactos_con_procedencia_de_ambos_paises(self):
        r=comparar([consulta('EL','164.1'),consulta('IE','119.0')])['comparaciones'][0]
        self.assertEqual(r['diferencia_izquierdo_menos_derecho'],'45.1')
        self.assertEqual(r['unidad_diferencia'],'puntos porcentuales')
        self.assertEqual(r['referencias_izquierdas'],['EL:2012']);self.assertEqual(r['referencias_derechas'],['IE:2012'])
        self.assertEqual(r['sentido_izquierdo_frente_derecho'],'mayor')

    def test_no_mezcla_sector_unidad_frecuencia_o_proveedor(self):
        a=consulta('EL','164.1')
        self.assertIsNone(comparar([a,consulta('IE','119.0','S1311')]))
        for campo,valor in [('unidad','MIO_EUR'),('frecuencia','T'),('fuente_id','JST_R6')]:
            b=consulta('IE','119');b['resultado']['serie'][campo]=valor
            self.assertIsNone(comparar([a,b]))

    def test_cero_se_admite_y_ausencia_o_ruptura_no_generan_diferencia(self):
        a,b=consulta('EL','0'),consulta('IE','1')
        self.assertEqual(comparar([a,b])['comparaciones'][0]['magnitud_diferencia'],'1')
        b['resultado']['resultados'][0]['estado_resultado']='dato_ausente';self.assertIsNone(comparar([a,b]))
        b['resultado']['resultados'][0].update(estado_resultado='disponible',contexto_comparabilidad=[{'campo':'ambito_territorial','valor':'distinto'}])
        self.assertIsNone(comparar([a,b]))

    def test_no_resta_el_mismo_territorio_y_expone_el_limite_del_paquete(self):
        a,b=consulta('EL','1.1234567890123456789'),consulta('IE','1')
        self.assertIsNone(comparar([a,copy.deepcopy(a)]))
        self.assertEqual(comparar([a,b])['comparaciones'][0]['diferencia_izquierdo_menos_derecho'],'0.1234567890123456789')
        c=consulta('FR','2');r=comparar([a,b,c],maximo=1)
        self.assertEqual(len(r['comparaciones']),1);self.assertEqual(r['comparaciones_omitidas_por_limite'],2)

if __name__=='__main__':unittest.main()
