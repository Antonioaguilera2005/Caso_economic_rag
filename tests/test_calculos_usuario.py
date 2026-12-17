import unittest
from scripts.calculos_usuario import resolver


class CalculosUsuarioTests(unittest.TestCase):
    def test_puntos_porcentuales_y_cambio_relativo(self):
        for a,b,pp,rel in [('12','9','-3','-25'),('5','10','5','100'),('2,5','2','-0.5','-20')]:
            r=resolver(f'En un ejemplo hipotético, una tasa pasa del {a} % al {b} %. Calcula el cambio.')
            self.assertEqual(r['calculo']['diferencia'],pp)
            self.assertEqual(r['calculo']['variacion_relativa_pct'],rel)

    def test_encadenamiento_no_suma_tasas_ni_usa_anios(self):
        r=resolver('Un índice hipotético vale 100 en 2020, crece un 10 % en 2021 y cae un 10 % en 2022.')
        self.assertEqual(r['calculo']['resultado'],'99')
        self.assertEqual(r['calculo']['tasas_pct'],['10','-10'])
        self.assertNotIn('2020',r['texto_evidencia'])

    def test_variantes_de_enunciado_y_tres_periodos(self):
        r=resolver('Supongamos un índice cuyo valor inicial es 80. Sube un 25 %, baja un 20 % y crece un 5 %.')
        self.assertEqual(r['calculo']['resultado'],'84')

    def test_inicial_cero_no_divide(self):
        r=resolver('En un ejemplo, el valor pasa de 0 a 10.')
        self.assertNotIn('variacion_relativa_pct',r['calculo'])
        self.assertIn('no está definida',r['afirmacion'])

    def test_periodo_pais_historico_y_codigo_no_se_suponen(self):
        self.assertIsNone(resolver('¿Cuál fue la tasa de paro de España en 1995?'))
        self.assertIsNone(resolver('¿Es verdad que la tasa pasó del 12 % al 9 %?'))
        self.assertIsNone(resolver('En un ejemplo: __import__("os").system("echo hola")'))

    def test_ambiguedad_signos_y_operandos_extra_no_se_ocultan(self):
        for pregunta in ('En un ejemplo pasa de 12 % a 9.',
                         'En un ejemplo pasa del 12 % al 9 % y después sube un 20 %.',
                         'Un índice hipotético vale 100 y cae un -10 %.',
                         'Un índice hipotético vale 100 y cae un 110 %.',
                         'En un ejemplo pasa de 3 a 4e10.',
                         'Un índice hipotético vale 1e10 y crece un 10 %.'):
            self.assertIsNone(resolver(pregunta))

    def test_redondeo_de_porcentaje_se_identifica(self):
        r=resolver('En un ejemplo pasa de 3 a 4.')
        self.assertEqual(r['calculo']['variacion_relativa_pct'],'33.333333')
        self.assertTrue(r['calculo']['redondeado'])


if __name__=='__main__':unittest.main()
