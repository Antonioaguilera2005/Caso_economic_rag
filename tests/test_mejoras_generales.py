import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from scripts.geografia_pasajes import validar_ambito
from scripts.rag_economico import Rag, validar_redaccion
from scripts.contratos_rag import Redaccion
from scripts.csv_documentos import ArbolHTML, bloques


class MejorasGeneralesTests(unittest.TestCase):
    def test_tabla_de_maquetacion_no_oculta_narrativa_y_tabla_real_se_conserva(self):
        parser=ArbolHTML();parser.feed('<table><tr><td><h2>Reformas</h2><p>La crisis de pagos motivó reformas.</p><table><tr><td>1991</td><td>10</td></tr></table></td></tr></table>')
        normal=list(bloques(parser.raiz))
        editorial=list(bloques(parser.raiz,True))
        self.assertTrue(any(tag=='tabla' for tag,_,_ in normal))
        self.assertTrue(any(tag=='p' and 'crisis de pagos' in texto for tag,texto,_ in editorial))
        self.assertTrue(any(tag=='tabla' and '1991 | 10'==texto for tag,texto,_ in editorial))

    def test_fuente_de_otro_pais_no_se_traslada_silenciosamente(self):
        evidencia={'tipo':'documental','texto':'Argentina had dollar-denominated liabilities. Any depreciation raises the local value of liabilities.'}
        with self.assertRaisesRegex(ValueError,'otro ámbito'):
            validar_ambito('¿Qué sucede con una empresa tailandesa?', 'La deuda aumenta en moneda local.', evidencia)
        validar_ambito('¿Qué sucede con una empresa tailandesa?', 'El mecanismo general aumenta la deuda en moneda local.', evidencia)
        validar_ambito('¿Qué sucede con una empresa tailandesa?', 'El texto de Argentina describe el mismo mecanismo.', evidencia)
        validar_ambito('Compara Argentina y Tailandia.', 'La deuda aumenta en moneda local.', evidencia)
        validar_ambito('Explica qué es un descalce cambiario.', 'La deuda aumenta en moneda local.', evidencia)
        with self.assertRaisesRegex(ValueError,'otro ámbito'):
            validar_ambito('Antes hablamos de Argentina.\nSeguimiento: ¿Y una empresa tailandesa?', 'La deuda aumenta en moneda local.', evidencia)

    def test_ejercicios_reales_de_regresion_sin_ninguna_llamada(self):
        casos=json.loads(Path('data/evaluacion_nueva_24.json').read_text(encoding='utf-8'))['casos']
        rag=Rag.__new__(Rag)
        rag.modelo=SimpleNamespace(registro=SimpleNamespace(resumen=lambda:{'coste_o_reserva_usd':'0'}))
        rag.preparar=Mock(side_effect=AssertionError('No debe recuperar ni llamar a la API'))
        for ident,valor in [('N16','-25'),('N17','99')]:
            r=rag.preguntar(next(c['pregunta'] for c in casos if c['id']==ident))
            self.assertEqual(r['estado'],'respondida')
            self.assertIn(valor,r['respuesta'])
            self.assertEqual(r['peticiones_llm'],[])
            self.assertEqual(r['evidencias'][0]['origen'],'datos_aportados_por_usuario')
            validar_redaccion(Redaccion.model_validate(r['redaccion']),r['evidencias'],True)
        rag.preparar.assert_not_called()

    def test_evidencia_cuantitativa_falsa_no_se_autoriza_por_etiqueta(self):
        r=Redaccion(estado='respondida',afirmaciones=[{'texto':'La tasa es 25 %.','citas':[{'evidencia_id':'E01','cita_literal':'La tasa es 25 % según la fuente.'}]}],faltante='',pregunta_aclaracion='')
        e={'evidencia_id':'E01','tipo':'calculo_usuario','texto':'La tasa es 25 % según la fuente.'}
        with self.assertRaisesRegex(ValueError,'SQL'):validar_redaccion(r,[e],True)


if __name__=='__main__':unittest.main()
