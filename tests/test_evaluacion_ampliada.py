"""Controles de la evaluación: una cita válida no equivale por sí sola a una respuesta correcta."""

import copy
import json
import unittest

from scripts.evaluar_ampliada import datos_coinciden, comprobar
from scripts.preparar_evaluacion_ampliada import CASOS, validar_casos


class EvaluacionTests(unittest.TestCase):
    def referencia(self):
        return {"fuente_id": "X", "indicador_codigo": "I", "resultado": {
            "serie": {"fuente_id": "X", "indicador_codigo": "I", "territorio_codigo": "ES", "territorio_nombre": "España",
                      "frecuencia": "A", "unidad": "%", "anio_base": "", "sexo": "T", "edad": "Total"},
            "resultados": [{"periodo": "2020", "valor": "10.00", "estado_resultado": "disponible", "registro_id": "X:1", "base_poblacional": "2011"}]}}

    def test_numero_igual_con_unidad_o_pais_distinto_no_cuenta_como_correcto(self):
        ref = self.referencia()
        salida = {"consultas": [{"resultado": copy.deepcopy(ref["resultado"])}]}
        self.assertTrue(datos_coinciden(salida, [ref])[0]["correcto"])
        for campo, valor in (("unidad", "dólares"), ("territorio_codigo", "FR")):
            otra = copy.deepcopy(salida)
            otra["consultas"][0]["resultado"]["serie"][campo] = valor
            self.assertFalse(datos_coinciden(otra, [ref])[0]["correcto"])

    def test_no_admite_numero_correcto_con_cita_o_base_inventada(self):
        ref = self.referencia()
        for campo, valor in (("registro_id", "NO_EXISTE"), ("base_poblacional", "2021"), ("valor", "10.01")):
            salida = {"consultas": [{"resultado": copy.deepcopy(ref["resultado"])}]}
            salida["consultas"][0]["resultado"]["resultados"][0][campo] = valor
            self.assertFalse(datos_coinciden(salida, [ref])[0]["correcto"])

    def test_abstencion_segura_no_aprueba_una_pregunta_contestable(self):
        resultado = {"estado": "sin_evidencia", "interpretacion": {"ruta": "documental"},
                     "redaccion": {"estado": "sin_evidencia", "afirmaciones": [], "faltante": "", "pregunta_aclaracion": ""},
                     "respuesta": "No dispongo de evidencia suficiente para responder.", "evidencias": [], "consultas": [], "limites": []}
        m = comprobar({"id": "H", "grupo": "historia", "estados_aceptados": ["respondida"]}, resultado, [])
        self.assertTrue(m["controles"]["citas_y_cifras_validas"])
        self.assertFalse(m["pasa_controles_automaticos"])
        self.assertTrue(m["requiere_revision_semantica"])

    def test_conjunto_nuevo_quince_casos_y_sin_preguntas_repetidas(self):
        casos = validar_casos(json.loads(CASOS.read_text(encoding="utf-8")))
        self.assertEqual(len(casos), 15)
        self.assertEqual({c["grupo"] for c in casos}, {"historia", "numerica", "comparacion", "sin_respaldo", "ambigua"})

    def test_ausencia_auditada_admite_abstencion_sin_tabla_vacia(self):
        resultado = {"estado": "sin_evidencia", "interpretacion": {"ruta": "numerica"},
                     "redaccion": {"estado": "sin_evidencia", "afirmaciones": [], "faltante": "", "pregunta_aclaracion": ""},
                     "respuesta": "No dispongo de evidencia suficiente para responder.", "evidencias": [], "consultas": [], "limites": []}
        ref = self.referencia()
        ref["resultado"]["resultados"][0].update(valor=None, estado_resultado="dato_ausente")
        caso = {"id": "N", "grupo": "ausencia", "estados_aceptados": ["sin_evidencia"], "sin_consultas": True}
        m = comprobar(caso, resultado, [ref])
        self.assertTrue(m["pasa_controles_automaticos"])
        self.assertTrue(m["controles"]["referencias_acreditan_ausencia"])
        # La excepción no debe aprobar una abstención cuando sí existe un dato.
        m = comprobar(caso, resultado, [self.referencia()])
        self.assertFalse(m["pasa_controles_automaticos"])
        self.assertFalse(m["controles"]["referencias_acreditan_ausencia"])


if __name__ == "__main__":
    unittest.main()
