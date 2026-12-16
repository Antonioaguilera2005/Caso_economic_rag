import copy
import sqlite3
import unittest

from scripts.base_series import crear_esquema, crear_indices
from scripts.construir_catalogo_textual import recopilar
from scripts.csv_comun import CAMPOS
from scripts.texto_series import renderizar_resultado


class TextoSeriesTests(unittest.TestCase):
    def resultado(self):
        return {"serie": {"fuente_id": "X", "indicador_codigo": "I", "indicador_nombre": "Indicador de prueba",
                          "territorio_codigo": "ES", "territorio_nombre": "España", "frecuencia": "A", "unidad": "%",
                          "anio_base": "2011", "registro_id": "X:1", "texto": "sector: S13", "sexo": "Total", "edad": "Total"},
                "fuente": {"titulo": "Fuente de prueba", "institucion": "Instituto", "url_origen": "https://example.org",
                           "fecha_descarga": "2026-12-14", "sha256_origen": "a" * 64},
                "desde": "2020", "hasta": "2023", "resultados": [], "definicion_indicador": None,
                "notas_metodologicas": [], "advertencias": ["Conservar definición y banderas."]}

    def test_numero_preciso_unidad_y_cita_se_conservan_sin_mutar_resultado(self):
        r = self.resultado()
        valor = "0.12345678901234567890123456789"
        r["resultados"] = [{"periodo": "2020", "estado_resultado": "disponible", "valor": valor,
                            "registro_id": "X:2", "banderas": "p", "ubicacion": "fila 2"}]
        antes = copy.deepcopy(r)
        texto = renderizar_resultado(r)
        self.assertIn(valor.replace(".", ","), texto)
        self.assertIn("Unidad publicada: %", texto)
        self.assertIn("[X:2]", texto)
        self.assertIn("Banderas originales: p", texto)
        self.assertEqual(r, antes)

    def test_cero_ausencia_y_revision_tienen_textos_distintos(self):
        r = self.resultado()
        r["resultados"] = [
            {"periodo": "2020", "estado_resultado": "disponible", "valor": "0", "registro_id": "X:2"},
            {"periodo": "2021", "estado_resultado": "dato_ausente", "valor": ""},
            {"periodo": "2022", "estado_resultado": "pendiente_revision", "valor": "999999"},
            {"periodo": "2023", "estado_resultado": "sin_registro_en_corpus", "valor": ""}]
        texto = renderizar_resultado(r)
        self.assertIn("2020: 0;", texto)
        self.assertIn("2021: el proveedor registra un dato ausente", texto)
        self.assertIn("2022: registro pendiente de revisión", texto)
        self.assertIn("2023: no hay registro", texto)
        self.assertNotIn("999999", texto)

    def test_unidad_pendiente_queda_explicita(self):
        r = self.resultado()
        r["serie"]["unidad"] = ""
        r["resultados"] = [{"periodo": "2020", "estado_resultado": "disponible", "valor": "12"}]
        self.assertIn("no evidencia cuantitativa completa", renderizar_resultado(r))

    def test_metodologia_dimensiones_y_bases_poblacionales_no_se_pierden(self):
        r = self.resultado()
        r["notas_metodologicas"] = [{"registro_id": "X:M", "texto": "La muestra cambió."}]
        r["resultados"] = [{"periodo": "2020", "estado_resultado": "disponible", "valor": "1", "base_poblacional": "2011"},
                            {"periodo": "2021", "estado_resultado": "disponible", "valor": "2", "base_poblacional": "2021"}]
        texto = renderizar_resultado(r)
        for esperado in ("sector: S13", "La muestra cambió.", "[X:M]", "Base poblacional: 2011", "Base poblacional: 2021"):
            self.assertIn(esperado, texto)


class CatalogoTextualTests(unittest.TestCase):
    def setUp(self):
        self.cx = sqlite3.connect(":memory:")
        self.cx.row_factory = sqlite3.Row
        self.addCleanup(self.cx.close)
        crear_esquema(self.cx)

        def insertar(tabla, tipo, rid, fid, **campos):
            registro = {**dict.fromkeys(CAMPOS), "registro_id": rid, "tipo_registro": tipo, "fuente_id": fid, **campos}
            self.cx.execute(f"INSERT INTO {tabla}({','.join(CAMPOS)}) VALUES({','.join('?' for _ in CAMPOS)})", [registro[k] for k in CAMPOS])
        for fid in ("ESTAT_TEST", "CATEGORIAS"):
            insertar("fuentes", "fuente", f"fuente:{fid}", fid, titulo="Fuente sintética", url_origen="https://example.org")
        for i, sexo, sector in ((1, "M", "S13"), (2, "F", "S14")):
            insertar("series", "serie", f"ESTAT_TEST:{i}", "ESTAT_TEST", serie_id=f"s:{i}", indicador_codigo="X", territorio_codigo="ES",
                     territorio_nombre="España", frecuencia="A", unidad="%", sexo=sexo, texto=f"sex: {sexo}\nsector: {sector}\ngeo: ES")
            insertar("observaciones", "observacion", f"ESTAT_TEST:{i+2}", "ESTAT_TEST", serie_id=f"s:{i}", indicador_codigo="X",
                     territorio_codigo="ES", frecuencia="A", unidad="%", periodo="2020" if i == 1 else "2027", valor="1",
                     estado_calidad="original_sin_armonizar" if i == 1 else "revisar_periodo_futuro")
        insertar("series", "serie", "ESTAT_TEST:5", "ESTAT_TEST", serie_id="vacia", indicador_codigo="SIN_VALORES", frecuencia="A")
        insertar("categorias", "categoria", "CATEGORIAS:1", "CATEGORIAS", indicador_codigo="regimen", frecuencia="A", texto="PEG")
        self.cx.execute("INSERT INTO series_directas(clave,fuente_id,indicador_codigo,frecuencia,registro_id) VALUES('c','CATEGORIAS','regimen','A','CATEGORIAS:1')")
        self.cx.commit()
        crear_indices(self.cx)

    def test_ficha_agrupa_variantes_sin_afirmar_que_sean_una_serie_homogenea(self):
        fichas = recopilar(self.cx)
        f = next(f for f in fichas if f["indicador_codigo"] == "X")
        self.assertEqual(f["cantidad_series_catalogadas"], 2)
        self.assertEqual(f["clasificaciones"]["sexo"], ["F", "M"])
        self.assertEqual(f["dimensiones_originales"]["sector"], ["S13", "S14"])
        self.assertTrue(any("serie_id" in filtro for filtro in f["filtros_a_concretar"]))
        self.assertIn("no una selección homogénea", f["texto"])

    def test_coverage_cuenta_revision_y_no_promete_continuidad(self):
        f = next(f for f in recopilar(self.cx) if f["indicador_codigo"] == "X")
        self.assertEqual(f["cobertura"]["registros_numericos"], 2)
        self.assertEqual(f["cobertura"]["registros_revision"], 1)
        self.assertEqual(f["cobertura"]["anio_min"], 2020)
        self.assertEqual(f["cobertura"]["anio_max"], 2027)
        self.assertIn("no acredita datos continuos", f["texto"])

    def test_catalogo_sin_valores_y_categorias_no_se_presentan_como_cifras(self):
        fichas = recopilar(self.cx)
        vacia = next(f for f in fichas if f["indicador_codigo"] == "SIN_VALORES")
        categoria = next(f for f in fichas if f["indicador_codigo"] == "regimen")
        self.assertEqual(vacia["estado_cobertura"], "solo_catalogo_sin_valores")
        self.assertEqual(categoria["estado_cobertura"], "categorica")
        self.assertIn("no respalda una cifra", vacia["texto"])
        self.assertIn("no es una magnitud numérica", categoria["texto"])


if __name__ == "__main__":
    unittest.main()
