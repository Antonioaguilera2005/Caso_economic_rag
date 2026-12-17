"""El evaluador nunca envía una reserva que exceda el tope persistente."""
import tempfile
import unittest
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from scripts.evaluar_nueva_8_v2 import RegistroPorSolicitud


class PresupuestoNuevaEvaluacionTests(unittest.TestCase):
    def test_prevision_general_no_elude_el_control_antes_del_envio(self):
        with tempfile.TemporaryDirectory() as carpeta:
            with closing(RegistroPorSolicitud('prueba','modelo',Decimal('.30'),Path(carpeta)/'registro.sqlite')) as r:
                r.exigir(Decimal('1'))  # La previsión general no es un envío.
                with self.assertRaisesRegex(ValueError,'presupuesto'):
                    r.reservar('no_enviada','redaccion',Decimal('.31'))
                self.assertEqual(r.cx.execute('SELECT COUNT(*) FROM solicitudes').fetchone()[0],0)

    def test_costes_confirmados_y_reservas_inciertas_cuentan_al_reabrir(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta=Path(carpeta)/'registro.sqlite'
            with closing(RegistroPorSolicitud('prueba','modelo',Decimal('.30'),ruta)) as r:
                r.reservar('completada','interpretacion',Decimal('.10'))
                r.finalizar('completada','completada',Decimal('.08'),{}, {})
                r.reservar('incierta','redaccion',Decimal('.22'))
                r.finalizar('incierta','ambigua')
            with closing(RegistroPorSolicitud('prueba','modelo',Decimal('.30'),ruta)) as r:
                self.assertEqual(r.gasto(),Decimal('.30'))
                with self.assertRaisesRegex(ValueError,'presupuesto'):
                    r.reservar('otro_envio','redaccion',Decimal('.000001'))
                with self.assertRaises(RuntimeError):r.existente('incierta')

    def test_una_sesion_existente_no_reinicia_su_tope(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta=Path(carpeta)/'registro.sqlite'
            RegistroPorSolicitud('prueba','modelo',Decimal('.30'),ruta).close()
            with self.assertRaisesRegex(ValueError,'otro modelo o presupuesto'):
                RegistroPorSolicitud('prueba','modelo',Decimal('.40'),ruta)


if __name__=='__main__':unittest.main()
