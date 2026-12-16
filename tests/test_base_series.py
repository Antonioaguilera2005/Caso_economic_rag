"""Datos sintéticos para probar persistencia y consultas; no se incorporan al corpus."""

import csv
import sqlite3
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from scripts.base_series import conectar_lectura, crear_indices, validar_conexion
from scripts.construir_base_series import importar
from scripts.csv_comun import CAMPOS
from scripts.consulta_series import (ErrorConsulta, calcular_cambio, consultar_serie, exportar_resultado, ordinal)
from scripts.verificar_consultas_series import comprobar_catalogo_directo


def fila(**campos):
    return {**dict.fromkeys(CAMPOS, ""), **campos}


class BaseSeriesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = Path(self.tmp.name)
        fuentes = ["WB_WDI", "ESTAT_PARO", "INE_EPA_PARO_65334", "ILO_PARO", "JST_R6", "MPD_2023"]
        self.filas = [fila(registro_id=f"fuente:{f}", fuente_id=f, tipo_registro="fuente", titulo=f"Datos sintéticos {f}",
                           url_origen="https://example.org/prueba", sha256_origen="a" * 64, fecha_descarga="2026-12-13") for f in fuentes]
        secuencia = Counter()

        def agregar(fid, tipo, **campos):
            secuencia[fid] += 1
            self.filas.append(fila(registro_id=f"{fid}:{secuencia[fid]}", fuente_id=fid, tipo_registro=tipo, **campos))

        agregar("WB_WDI", "metadato", atributo="WDISeries.csv", indicador_codigo="PARO", indicador_nombre="Unemployment test",
                unidad="% of total labor force", texto="Definición sintética con comillas; y salto\nde línea.")
        agregar("WB_WDI", "serie", serie_id="wdi:1", indicador_codigo="PARO", indicador_nombre="Unemployment test",
                territorio_codigo="ESP", territorio_nombre="Spain", frecuencia="A", ubicacion="fila matriz 2")
        for periodo, valor in [("2008", "11.25"), ("2015", "22.06"), ("2017", "0")]:
            agregar("WB_WDI", "observacion", serie_id="wdi:1", indicador_codigo="PARO", territorio_codigo="ESP", frecuencia="A",
                    periodo=periodo, valor=valor, valor_original=valor, estado_calidad="original_sin_armonizar", banderas="p")
        agregar("WB_WDI", "ausencia", serie_id="wdi:1", indicador_codigo="PARO", territorio_codigo="ESP", frecuencia="A",
                periodo="2009..2014", cantidad="6", valor_original="..", estado_calidad="dato_ausente")
        for sexo in ("M", "F"):
            agregar("ESTAT_PARO", "serie", serie_id=f"sexo:{sexo}", indicador_codigo="une_rt_a", territorio_codigo="ES",
                    frecuencia="A", unidad="PC_ACT", sexo=sexo, edad="Y15-74", texto=f"sex: {sexo}")
            agregar("ESTAT_PARO", "observacion", serie_id=f"sexo:{sexo}", indicador_codigo="une_rt_a", territorio_codigo="ES",
                    frecuencia="A", unidad="PC_ACT", sexo=sexo, edad="Y15-74", periodo="2020", valor="16.0", valor_original="16.0",
                    estado_calidad="original_sin_armonizar")
        contexto = dict(serie_id="csv:1", indicador_codigo="tasa_paro_EPA", territorio_nombre="Total Nacional",
                        frecuencia="T", unidad="%", sexo="Ambos sexos", edad="Total")
        agregar("INE_EPA_PARO_65334", "serie", **contexto)
        for p, v in [("2020T4", "16.1"), ("2021T1", "16.0")]:
            agregar("INE_EPA_PARO_65334", "observacion", **contexto, periodo=p, valor=v, valor_original=v, estado_calidad="original_sin_armonizar")
        contexto_ilo = dict(serie_id="csv:1", indicador_codigo="PARO", territorio_codigo="ESP", frecuencia="A", unidad="%")
        agregar("ILO_PARO", "serie", **contexto_ilo)
        agregar("ILO_PARO", "observacion", **contexto_ilo, periodo="2027", valor="5", valor_original="5", estado_calidad="revisar_periodo_futuro")
        agregar("JST_R6", "observacion", indicador_codigo="unemp", territorio_codigo="ESP", frecuencia="A", periodo="1900",
                valor="1.2345678901234567890123456789", valor_original="1.2345678901234567890123456789", estado_calidad="original_sin_armonizar")
        for p, v in [("1", "600"), ("10", "700")]:
            agregar("MPD_2023", "observacion", indicador_codigo="gdppc", territorio_codigo="ESP", territorio_nombre="Spain",
                    frecuencia="A", unidad="dólares internacionales de 2011 por habitante", anio_base="2011", periodo=p,
                    valor=v, valor_original=v, estado_calidad="original_sin_armonizar")
        # La vista auxiliar es visible en el CSV pero nunca se suma como otra observación.
        agregar("WB_WDI", "vista_auxiliar", periodo="2008", valor="999")
        self.corpus = self.carpeta / "corpus.csv"
        with self.corpus.open("w", encoding="utf-8-sig", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=CAMPOS, delimiter=";")
            escritor.writeheader()
            escritor.writerows(self.filas)
        conteo = Counter(f["tipo_registro"] for f in self.filas)
        validacion = {"filas": str(len(self.filas)), "sha256_csv": "b" * 64, "ausencias_representadas": "6",
                      **{f"tipo:{k}": str(v) for k, v in conteo.items()}}
        self.bd = self.carpeta / "prueba.sqlite"
        self.cx = sqlite3.connect(self.bd)
        self.addCleanup(self.cx.close)
        importar(self.cx, self.corpus, validacion, lote=2)
        self.cx.commit()
        crear_indices(self.cx)
        self.cx.commit()

    def lectura(self):
        self.cx.row_factory = sqlite3.Row
        return self.cx

    def consulta_paro(self, desde="2008", hasta="2017"):
        return consultar_serie(self.lectura(), "WB_WDI", "PARO", desde, hasta, territorio_codigo="ESP")

    def test_roundtrip_de_todos_los_campos_y_control(self):
        total = validar_conexion(self.cx)
        self.assertEqual(total["observacion"], 11)
        self.assertEqual(self.cx.execute("SELECT valor FROM observaciones WHERE fuente_id='JST_R6'").fetchone()[0],
                         "1.2345678901234567890123456789")
        self.assertEqual(self.cx.execute("SELECT COUNT(*) FROM observaciones WHERE valor='999'").fetchone()[0], 0)

    def test_ausencia_cero_y_sin_registro_son_distintos(self):
        resultado = self.consulta_paro()
        filas = {r["periodo"]: r for r in resultado["resultados"]}
        self.assertEqual(filas["2009"]["estado_resultado"], "dato_ausente")
        self.assertEqual(filas["2016"]["estado_resultado"], "sin_registro_en_corpus")
        self.assertEqual(filas["2017"]["valor"], "0")
        self.assertEqual(filas["2017"]["estado_resultado"], "disponible")
        self.assertEqual(filas["2008"]["unidad"], "% of total labor force")
        self.assertEqual(filas["2008"]["banderas"], "p")
        self.assertTrue(filas["2008"]["referencia_metadatos"])

    def test_calculo_decimal_con_citas_y_puntos_porcentuales(self):
        cambio = calcular_cambio(self.consulta_paro(), "2008", "2015")
        self.assertEqual(cambio["diferencia"], "10.81")
        self.assertEqual(cambio["unidad_diferencia"], "puntos porcentuales")
        self.assertEqual(len(cambio["referencias"]), 2)

    def test_ambiguedad_no_se_resuelve_silenciosamente(self):
        with self.assertRaises(ErrorConsulta) as capturado:
            consultar_serie(self.lectura(), "ESTAT_PARO", "une_rt_a", "2020", "2020", territorio_codigo="ES")
        self.assertEqual(len(capturado.exception.candidatos), 2)
        resultado = consultar_serie(self.cx, "ESTAT_PARO", "une_rt_a", "2020", "2020", territorio_codigo="ES", filtros={"sexo": "M"})
        self.assertEqual(resultado["resultados"][0]["sexo"], "M")

    def test_cambio_de_base_poblacional_bloquea_calculo(self):
        resultado = consultar_serie(self.lectura(), "INE_EPA_PARO_65334", "tasa_paro_EPA", "2020T4", "2021T1",
                                    territorio_nombre="Total Nacional")
        self.assertEqual([r["base_poblacional"] for r in resultado["resultados"]], ["2011", "2021"])
        with self.assertRaisesRegex(ErrorConsulta, "bases poblacionales"):
            calcular_cambio(resultado, "2020T4", "2021T1")

    def test_revision_no_se_presenta_como_valor_disponible(self):
        resultado = consultar_serie(self.lectura(), "ILO_PARO", "PARO", "2027", "2027", territorio_codigo="ESP")
        self.assertEqual(resultado["resultados"][0]["valor"], "")
        self.assertEqual(resultado["resultados"][0]["estado_resultado"], "pendiente_revision")
        with self.assertRaisesRegex(ErrorConsulta, "evidencia suficiente"):
            calcular_cambio(resultado, "2027", "2027")

    def test_unidad_pendiente_bloquea_calculo(self):
        resultado = consultar_serie(self.lectura(), "JST_R6", "unemp", "1900", "1900", territorio_codigo="ESP")
        with self.assertRaisesRegex(ErrorConsulta, "Unidades"):
            calcular_cambio(resultado, "1900", "1900")

    def test_fechas_antiguas_no_se_ordenan_como_texto(self):
        resultado = consultar_serie(self.lectura(), "MPD_2023", "gdppc", "1", "10", territorio_codigo="ESP")
        disponibles = [r["periodo"] for r in resultado["resultados"] if r["estado_resultado"] == "disponible"]
        self.assertEqual(disponibles, ["1", "10"])

    def test_observacion_duplicada_produce_error(self):
        columnas = ",".join(CAMPOS)
        valores = ["'duplicado'" if c == "registro_id" else c for c in CAMPOS]
        self.cx.execute(f"INSERT INTO observaciones({columnas}) SELECT {','.join(valores)} FROM observaciones WHERE fuente_id='WB_WDI' LIMIT 1")
        self.cx.commit()
        with self.assertRaisesRegex(ErrorConsulta, "Más de una observación"):
            self.consulta_paro()

    def test_entrada_sql_se_trata_como_un_parametro(self):
        with self.assertRaisesRegex(ErrorConsulta, "evidencia suficiente"):
            consultar_serie(self.lectura(), "WB_WDI", "PARO", "2008", "2015", territorio_codigo="ESP' OR 1=1 --")

    def test_dimensiones_que_contradicen_el_catalogo_se_rechazan(self):
        self.cx.execute("UPDATE observaciones SET unidad='unidad_distinta' WHERE fuente_id='WB_WDI'")
        self.cx.commit()
        with self.assertRaisesRegex(ErrorConsulta, "contradice"):
            self.consulta_paro()

    def test_catalogo_directo_conserva_las_dimensiones_y_referencias(self):
        self.assertEqual(comprobar_catalogo_directo(self.lectura()), 2)
        self.cx.execute("UPDATE series_directas SET unidad='unidad_inventada' WHERE fuente_id='MPD_2023'")
        self.cx.commit()
        with self.assertRaisesRegex(ValueError, "contradice"):
            comprobar_catalogo_directo(self.cx)

    def test_datos_alterados_y_referencias_rotas_se_detectan(self):
        self.cx.execute("UPDATE observaciones SET valor='123' WHERE fuente_id='JST_R6'")
        self.cx.commit()
        with self.assertRaisesRegex(ValueError, "contenido persistido"):
            validar_conexion(self.cx)
        self.cx.execute("UPDATE observaciones SET serie_id='serie_inexistente' WHERE fuente_id='WB_WDI'")
        self.cx.commit()
        with self.assertRaisesRegex(ValueError, "referencias"):
            validar_conexion(self.cx)

    def test_conexion_publica_requiere_validacion_y_es_solo_lectura(self):
        with self.assertRaisesRegex(ValueError, "validada"):
            conectar_lectura(self.bd)
        self.cx.execute("UPDATE control_ingesta SET valor='correcto' WHERE campo='validacion'")
        self.cx.commit()
        cx = conectar_lectura(self.bd)
        self.addCleanup(cx.close)
        with self.assertRaises(sqlite3.OperationalError):
            cx.execute("DELETE FROM observaciones")

    def test_exportacion_csv_conserva_citas_y_ausencias(self):
        ruta = self.carpeta / "salida.csv"
        exportar_resultado(self.consulta_paro(), ruta)
        with ruta.open(encoding="utf-8-sig", newline="") as archivo:
            filas = list(csv.DictReader(archivo, delimiter=";"))
        self.assertEqual(len(filas), 10)
        self.assertEqual(filas[0]["valor"], "11.25")
        self.assertEqual(filas[1]["valor"], "")
        self.assertEqual(filas[0]["url_origen"], "https://example.org/prueba")

    def test_periodos_invalidos_y_frecuencia_mezclada_se_rechazan(self):
        for periodo, frecuencia in [("2020-13", "M"), ("2020T5", "T"), ("2020-01", "A"), ("0", "A")]:
            with self.assertRaises(ErrorConsulta):
                ordinal(periodo, frecuencia)
        with self.assertRaisesRegex(ErrorConsulta, "Rango"):
            self.consulta_paro("2017", "2008")


if __name__ == "__main__":
    unittest.main()
