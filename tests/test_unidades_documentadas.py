"""Regresiones de unidades: denominadores, escalas ordinales y selección física original."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.metadatos_enriquecidos import enriquecer
from scripts.preparar_unidades_documentadas import unidad_wdi
from scripts.rag_economico import resolver_territorio, aclaracion_necesaria, fuentes_explicitas
from scripts.contratos_rag import Interpretacion
from scripts.consulta_series import calcular_cambio, ErrorConsulta
from scripts.texto_series import texto_complemento
from scripts.transcripciones_revisadas import cargar
from scripts.preparar_evaluacion_unidades import mismo_numero_excel


def meta(nombre,codigo='CODIGO',definicion='Definición original.'):
    return {'Indicator Name':nombre,'Series Code':codigo,'Long definition':definicion}


class UnidadesTests(unittest.TestCase):
    def test_pib_como_ponderador_no_activa_pregunta_de_pib(self):
        plan=Interpretacion.model_validate({'ruta':'numerica','consultas':[{'ficha_id':'F','territorio':'Global','desde':'2019','hasta':'2020',
            'sexo':None,'edad':None,'fuente_estadistica':None,'serie_id':None,'calcular_cambio':False}],'aclaracion':'','motivo':''})
        f={'F':{'fuente_id':'WB_INFLACION','indicador_codigo':'HCPI_GLOBAL_MED','nombres_originales':['Global headline CPI inflation']}}
        self.assertIsNone(aclaracion_necesaria('Dame la mediana de inflación; distínguela de la media ponderada por PIB.',[],plan,f))

    def test_etiqueta_oficial_espanola_resuelve_kenia(self):
        f={'fuente_id':'WB_WDI','territorios':[{'codigo':'KEN','nombre':'Kenya'}]}
        self.assertEqual(resolver_territorio('Kenia',f),{'territorio_codigo':'KEN'})

    def test_obra_explicita_no_se_sustituye_por_un_articulo_que_la_cita(self):
        docs={'a':{'tipo':'documental','titulo':'The Gold Standard and the Great Depression','referencias':[{'fuente_id':'ORIGINAL'}]},
              'b':{'tipo':'documental','titulo':'A different study about depressions','referencias':[{'fuente_id':'OTRO'}]}}
        self.assertEqual(fuentes_explicitas('Según The Gold Standard and the Great Depression, explica el mecanismo.',docs),['ORIGINAL'])
        self.assertEqual(fuentes_explicitas('Explica una gran depresión económica.',docs),[])

    def test_excel_compara_el_valor_tipado_y_registra_la_grafia_distinta(self):
        self.assertTrue(mismo_numero_excel('2.2546909999999998','2.254691'))
        self.assertFalse(mismo_numero_excel('2.2546909999999998','2.254692'))

    def test_porcentaje_conserva_denominador(self):
        a=unidad_wdi(meta('Servicio de deuda (PPG and IMF only, % of exports of goods, services and primary income)'))
        self.assertEqual(a['unidad'],'% of exports of goods, services and primary income')

    def test_moneda_constante_identifica_base_sin_convertir(self):
        a=unidad_wdi(meta('Renta (constant 2023 US$)'))
        self.assertEqual(a['unidad'],'constant 2023 US$');self.assertEqual(a['anio_base'],'2023')
        b=unidad_wdi(meta('Flujos de deuda (NFL, current US$)'))
        self.assertEqual(b['unidad'],'current US$');self.assertNotIn('anio_base',b)

    def test_parentesis_cualquiera_no_se_convierte_en_unidad(self):
        self.assertIsNone(unidad_wdi(meta('Indicador desconocido (national estimate)')))

    def test_indice_normalizado_por_maximo_no_inventa_anio_base(self):
        a=unidad_wdi(meta('Índice (maximum value in 2004 = 100)'))
        self.assertNotIn('anio_base',a)

    def test_escala_ordinal_no_admite_variacion_porcentual(self):
        a=unidad_wdi(meta('Rating (1=low to 6=high)'))
        self.assertFalse(a['calculo_cambio_permitido'])
        r={'serie':{'metadatos_complementarios':a},'resultados':[]}
        with self.assertRaisesRegex(ErrorConsulta,'ordinal'):calcular_cambio(r,'2019','2020')

    def test_cambio_de_version_no_reutiliza_unidades(self):
        datos={'unidades_documentadas':{'fuentes':{'WB_WDI':{'sha256_datos':'a'*64,
            'variables':{'CODIGO':{'unidad':'%','registro_id':'REF'}}}}}}
        self.assertEqual(enriquecer({'fuente_id':'WB_WDI','indicador_codigo':'CODIGO','sha256_origen':'b'*64},datos),{})
        self.assertEqual(enriquecer({'fuente_id':'WB_WDI','indicador_codigo':'CODIGO','sha256_origen':'a'*64},datos)['unidad'],'%')

    def test_turismo_cuenta_salidas_no_personas_unicas(self):
        a=unidad_wdi(meta('International tourism, number of departures','ST.INT.DPRT','The data refer to departures, not people.'))
        self.assertEqual(a['unidad'],'salidas turísticas internacionales')
        self.assertNotEqual(a['unidad'],'personas')

    def test_ambito_global_no_puede_atribuirse_a_espana(self):
        f={'fuente_id':'WB_INFLACION','territorios':[{'codigo':'','nombre':''}],
           'metadatos_complementarios':{'codigo_ambito_en_identificador':'GLOBAL'}}
        self.assertEqual(resolver_territorio('mundo',f),{'territorio_nombre':''})
        with self.assertRaises(ErrorConsulta):resolver_territorio('España',f)

    def test_grupo_avanzado_no_equivale_al_mundo(self):
        f={'fuente_id':'WB_INFLACION','territorios':[{'codigo':'','nombre':''}],
           'metadatos_complementarios':{'codigo_ambito_en_identificador':'AE'}}
        self.assertEqual(resolver_territorio('economías avanzadas',f),{'territorio_nombre':''})
        with self.assertRaises(ErrorConsulta):resolver_territorio('mundo',f)

    def test_advertencia_aplicacion_no_se_presenta_como_nota_original(self):
        t=' '.join(texto_complemento({'advertencia_interpretacion':'No identificar automáticamente la moneda con el euro.'}))
        self.assertIn('Advertencia de la aplicación:',t);self.assertNotIn('Nota original',t)

    def test_transcripcion_alterada_no_sigue_aprobada(self):
        x={'esquema':'economic-rag-transcripciones-revisadas-v1','pasajes':[{'id':'X','texto':'texto cambiado',
            'sha256_pdf_revisado':'a'*64,'sha256_transcripcion_revisada':'b'*64}]}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'revision.json';p.write_text(json.dumps(x),encoding='utf-8')
            with patch('scripts.transcripciones_revisadas.RUTA',p):
                with self.assertRaisesRegex(ValueError,'cambió'):cargar()


if __name__ == '__main__':
    unittest.main()
