import json
import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
import httpx2
from openai import RateLimitError
from scripts.errores_api import diagnosticar
from scripts.llm_rag import Registro

class ApiDirectaTests(unittest.TestCase):
    def test_sin_tope_contabiliza_y_conserva_el_mismo_tipo_de_sesion(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta=Path(carpeta)/'registro.sqlite'
            r=Registro('directa','modelo',None,ruta)
            r.exigir(Decimal('100000'))
            r.reservar('a','prueba',Decimal('10'));r.finalizar('a','completada',Decimal('4'),{},{});
            self.assertEqual(r.gasto(),Decimal('4'))
            self.assertIsNone(r.resumen()['presupuesto_usd']);r.close()
            r=Registro('directa','modelo',None,ruta);self.assertEqual(r.gasto(),Decimal('4'));r.close()
            with self.assertRaises(ValueError):Registro('directa','modelo',Decimal('1'),ruta)

    def test_rechazo_sin_consumo_permite_nuevo_envio_sin_borrar_historia(self):
        with tempfile.TemporaryDirectory() as carpeta:
            r=Registro('directa','modelo',None,Path(carpeta)/'registro.sqlite')
            try:
                r.reservar('pregunta','prueba',Decimal('1'));r.finalizar('pregunta','rechazada',Decimal('0'))
                self.assertIsNone(r.existente('pregunta'))
                r.reservar('pregunta','prueba',Decimal('1'));r.finalizar('pregunta','completada',Decimal('.25'),{'respuesta':'conservada'},{})
                self.assertEqual(r.cx.execute('SELECT COUNT(*) FROM solicitudes').fetchone()[0],2)
                self.assertEqual(r.gasto(),Decimal('.25'))
                r.reservar('incierta','prueba',Decimal('1'));r.finalizar('incierta','ambigua')
                with self.assertRaises(RuntimeError):r.existente('incierta')
                self.assertEqual(r.gasto(),Decimal('1.25'))
            finally:r.close()

    def test_distingue_saldo_limite_de_gasto_y_frecuencia_sin_filtrar_cuerpo(self):
        for codigo,tipo in [('credit_balance_exhausted','saldo_insuficiente'),('insufficient_quota','saldo_insuficiente'),('project_spend_limit_exceeded','limite_proveedor'),('rate_limit_exceeded','limite_temporal')]:
            respuesta=httpx2.Response(429,request=httpx2.Request('POST','https://api.openai.com/v1/responses'))
            error=RateLimitError('detalle privado',response=respuesta,body={'code':codigo,'message':'detalle privado'})
            r=diagnosticar(error)
            self.assertEqual(r['tipo'],tipo)
            self.assertNotIn('detalle privado',json.dumps(r))

if __name__=='__main__':unittest.main()
