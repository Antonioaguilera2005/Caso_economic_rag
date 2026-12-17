import unittest
from scripts.contratos_rag import Redaccion,Afirmacion,Cita
from scripts.rag_economico import validar_redaccion,pregunta_sobre_creacion

def comprobar(texto,cita):
    r=Redaccion(estado='respondida',afirmaciones=[Afirmacion(texto=texto,citas=[Cita(evidencia_id='E01',cita_literal=cita)])],faltante='',pregunta_aclaracion='')
    validar_redaccion(r,[{'evidencia_id':'E01','tipo':'documental','texto':cita}])

class DecadasCitadasTests(unittest.TestCase):
    def test_decada_inglesa_admite_su_traduccion_sin_crear_una_fecha_exacta(self):
        for forma in ['1980s',"1980's",'1980’s']:
            for traduccion in ['a comienzos de la década de 1980','a comienzos de los años 1980']:
                with self.subTest(forma=forma,traduccion=traduccion):
                    comprobar('Los ingresos cayeron '+traduccion+'.','Oil revenues fell in the early '+forma+'.')

    def test_una_decada_no_acredita_un_anio_exacto_ni_otra_decada(self):
        for texto in ['Los ingresos cayeron en 1980.','Los ingresos cayeron en la década de 1990.']:
            with self.assertRaises(ValueError):comprobar(texto,'Oil revenues fell in the early 1980s.')

    def test_reconocer_una_decada_no_autoriza_una_medicion_documental(self):
        for texto in ['Los ingresos cayeron un 25 % durante los años 1980.', 'El indicador fue década de 1980 %.']:
            with self.assertRaises(ValueError):comprobar(texto,'Oil revenues fell by 25 percent in the early 1980s.')

    def test_suplemento_de_premisas_se_activa_por_creacion_sin_codificar_instituciones(self):
        self.assertTrue(pregunta_sobre_creacion('¿Quién creó el organismo A?',[]))
        self.assertTrue(pregunta_sobre_creacion('Explain the institution founded by B.',[]))
        self.assertFalse(pregunta_sobre_creacion('Explica el crecimiento económico.',[]))
        self.assertFalse(pregunta_sobre_creacion('Compara dos tasas de inflación.',[]))
        self.assertTrue(pregunta_sobre_creacion('¿Y sus funciones?',[{'pregunta':'¿Cuándo fue fundada esta institución?'}]))

if __name__=='__main__':unittest.main()
