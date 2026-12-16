import copy
import hashlib
import unittest

from scripts.metadatos_enriquecidos import enriquecer
from scripts.preparar_escalas_jst import validar
from scripts.texto_series import texto_complemento
from scripts.rag_economico import restriccion_cambio_solicitada, resolver_territorio, SinEvidenciaNumerica


class EscalasJstTests(unittest.TestCase):
    def test_notas_del_denominador_se_aplican_solo_al_pais_documentado(self):
        nota = {"desde": 1885, "hasta": 2004, "campo": "cobertura_estadistica", "valor": "GNP", "descripcion": "Denominador GNP", "evidencia_ids": ["jst_iy_114"]}
        datos = {"jst_escalas": {"sha256_datos": "a"*64, "variables": {"iy": {"unidad": "razón", "notas_por_territorio": {"JPN": [nota]}}}}}
        serie = {"fuente_id": "JST_R6", "indicador_codigo": "iy", "sha256_origen": "a"*64}
        self.assertIn("notas_por_territorio", enriquecer(serie, datos))
        self.assertEqual(enriquecer({**serie, "territorio_codigo": "JPN"}, datos)["notas_por_periodo"], [nota])
        self.assertNotIn("notas_por_periodo", enriquecer({**serie, "territorio_codigo": "ESP"}, datos))
        self.assertIn("JPN", datos["jst_escalas"]["variables"]["iy"]["notas_por_territorio"])

    def test_pais_explicito_fuera_de_la_fuente_se_abstiene_sin_sustituirlo(self):
        with self.assertRaises(SinEvidenciaNumerica):
            resolver_territorio("China", {"fuente_id": "JST_R6", "territorios": [{"codigo": "ESP", "nombre": "Spain"}]})

    def test_preguntar_por_unidad_o_significado_no_es_pedir_crecimiento(self):
        c = {"tipo_medida": "instrumento", "calculo_cambio_permitido": False, "motivo_restriccion_cambio": "Sin crecimiento automático."}
        for pregunta in ("¿Qué variación representa JSTtrilemmaIV?", "¿La unidad son puntos porcentuales?"):
            self.assertIsNone(restriccion_cambio_solicitada(pregunta, c))
        for pregunta in ("Calcula su crecimiento porcentual", "¿Cuál es la variación relativa?"):
            self.assertEqual(restriccion_cambio_solicitada(pregunta, c), "Sin crecimiento automático.")

    def test_fuente_y_version_limitan_la_aplicacion_de_la_escala(self):
        datos = {"jst_escalas": {"sha256_datos": "a"*64, "variables": {"pop": {"unidad": "miles de personas", "metodo_unidad": "contraste_independiente_de_escala"}}}}
        original = copy.deepcopy(datos)
        serie = {"fuente_id": "JST_R6", "indicador_codigo": "pop", "sha256_origen": "a"*64}
        self.assertEqual(enriquecer(serie, datos)["unidad"], "miles de personas")
        for cambios in ({"fuente_id": "otra"}, {"sha256_origen": "otro"}, {"indicador_codigo": "otro"}):
            self.assertEqual(enriquecer({**serie, **cambios}, datos), {})
        self.assertEqual(original, datos)

    def test_se_muestra_el_metodo_inferido_y_su_fuente_de_contraste(self):
        c = {"unidad": "miles de personas", "advertencia_interpretacion": "Escala contrastada; no es una unidad transcrita del encabezado JST.",
             "procedencia_unidad": [{"registro_id": "MPD:Notes:B17", "cita_literal": "Population, mid-year (thousands)",
                "ubicacion": "Notes!B17", "url": "https://example.org/mpd", "sha256": "a"*64}]}
        texto = "\n".join(texto_complemento(c))
        self.assertIn("Escala contrastada", texto)
        self.assertIn("Notes!B17", texto)
        self.assertIn("Population, mid-year (thousands)", texto)

    def test_rechaza_un_metodo_no_declarado_o_cita_ajena(self):
        texto = "Synthetic ratio: a / b"
        nombres = {"pop", "rgdpbarro", "iy", "debtgdp", "bond_rate", "capital_tr", "risky_tr", "safe_tr", "JSTtrilemmaIV"}
        entrada = {"unidad": "unidad sintética", "advertencia_interpretacion": "No son datos reales.",
            "metodo_unidad": "analisis_dimensional_documentado", "evidencias": [{"fuente": "JST_METODOLOGIA", "pagina": 6,
                "sha256_texto_pagina": hashlib.sha256(texto.encode()).hexdigest(), "cita_literal": texto}]}
        datos = {"esquema": "economic-rag-escalas-jst-v1", "variables": {c: copy.deepcopy(entrada) for c in nombres}}
        validar(datos, {6: texto})
        datos["variables"]["pop"]["metodo_unidad"] = "deducido_por_apariencia"
        with self.assertRaisesRegex(ValueError, "Método"):
            validar(datos, {6: texto})
        datos["variables"]["pop"] = copy.deepcopy(entrada)
        datos["variables"]["pop"]["evidencias"][0]["cita_literal"] = "inventada"
        with self.assertRaisesRegex(ValueError, "cita"):
            validar(datos, {6: texto})


if __name__ == "__main__":
    unittest.main()
