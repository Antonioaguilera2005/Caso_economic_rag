import csv
import tempfile
import unittest
from pathlib import Path

from scripts.construir_csv_maestro import guardar_control
from scripts.construir_fragmentos import construir
from scripts.csv_comun import CAMPOS
from scripts.descargar_fuentes import huella
from scripts.fragmentacion import Configuracion, agrupar, dividir, tokenizador
from scripts.validar_fragmentos import validar_contenido


def fila(**campos):
    return {**dict.fromkeys(CAMPOS, ""), **campos}


def fuente(fid="X"):
    return fila(registro_id=f"fuente:{fid}", tipo_registro="fuente", fuente_id=fid,
                titulo="Historia económica", institucion="Archivo de prueba", idioma="ES",
                url_origen="https://example.org/historia", sha256_origen="a" * 64,
                fecha_descarga="2026-12-13", estado_calidad="descargada")


def texto(n=1, fid="X", **campos):
    return fila(**{"registro_id": f"{fid}:{n}", "fuente_id": fid, "tipo_registro": "texto",
                   "texto": "Un párrafo sobre la historia económica y sus fuentes.",
                   "estado_calidad": "texto_extraido", "ubicacion": f"bloque {n}", "atributo": "p", **campos})


class FragmentacionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enc = tokenizador()

    def test_unicode_y_tokens_especiales_no_se_corrompen(self):
        contenido = ('Inflación, España, 漢字, 👩🏽‍💻 y €; <|endoftext|> es texto de una fuente.\n\n' * 40)
        config = Configuracion(64, 12)
        cortes = list(dividir(contenido, self.enc, config))
        cubierto = 0
        for a, b, cantidad, solapados in cortes:
            self.assertLessEqual(a, cubierto)
            self.assertGreater(b, cubierto)
            self.assertLessEqual(cantidad, 64)
            self.assertLessEqual(solapados, 12)
            self.assertNotIn("\ufffd", contenido[a:b])
            self.assertEqual(cantidad, len(self.enc.encode_ordinary(contenido[a:b])))
            cubierto = b
        self.assertEqual(cubierto, len(contenido))

    def test_sin_espacios_no_pierde_caracteres(self):
        contenido = "漢字🚀á" * 400
        cortes = list(dividir(contenido, self.enc, Configuracion(32, 0)))
        self.assertEqual("".join(contenido[a:b] for a, b, *_ in cortes), contenido)

    def test_prefiere_parrafo_frente_a_cortar_la_frase(self):
        p1 = "The depression changed economic policy. " * 5 + "\n\n"
        p2 = "The recovery depended on institutions. " * 20
        config = Configuracion(len(self.enc.encode_ordinary(p1)) + 15, 0)
        cortes = list(dividir(p1 + p2, self.enc, config))
        self.assertEqual(cortes[0][1], len(p1))

    def test_configuracion_invalida_se_rechaza(self):
        for maximo, solape in ((0, 0), (600, -1), (64, 32), (600, 800)):
            with self.assertRaises(ValueError):
                Configuracion(maximo, solape)

    def test_no_cruza_fuentes_paginas_secciones_ni_tablas(self):
        filas = [fuente(), fuente("Y"),
                 texto(1, referencia="A"), texto(2, referencia="A"),
                 texto(3, referencia="B"),
                 fila(registro_id="X:4", fuente_id="X", tipo_registro="tabla_documental", texto="1900 | 2"),
                 texto(5, referencia="B"),
                 texto(6, ubicacion="pagina 1", atributo="pagina_pdf"),
                 texto(7, ubicacion="pagina 2", atributo="pagina_pdf"),
                 texto(1, fid="Y", referencia="B")]
        revisados = []
        grupos = list(agrupar(filas, {}, lambda f, m: revisados.append((f, m))))
        self.assertEqual([len(g.filas) for g in grupos], [2, 1, 1, 1, 1, 1])
        self.assertEqual(len(revisados), 1)
        self.assertEqual(revisados[0][0]["tipo_registro"], "tabla_documental")

    def test_estados_desconocidos_y_ocr_no_entran_como_evidencias(self):
        filas = [fuente(), texto(1, estado_calidad="revisar_ocr"),
                 texto(2, estado_calidad="nuevo_estado"), texto(3, texto=""), texto(4)]
        revisados = []
        grupos = list(agrupar(filas, {}, lambda f, m: revisados.append(f)))
        self.assertEqual([f["registro_id"] for f in revisados], ["X:1", "X:2", "X:3"])
        self.assertEqual(grupos[0].filas[0]["registro_id"], "X:4")

    def test_sin_procedencia_se_rechaza(self):
        with self.assertRaisesRegex(ValueError, "procedencia"):
            list(agrupar([texto()], {}, lambda *_: None))

    def preparar_fixture(self, carpeta):
        filas = [fuente(), texto(1, texto="Bretton Woods reshaped monetary institutions. " * 40, referencia="Bretton Woods"),
                 texto(2, texto="La cooperación monetaria cambió tras la guerra. " * 30, referencia="Bretton Woods"),
                 texto(3, estado_calidad="revisar_ocr"),
                 texto(4, texto="El contenido posterior se conserva con otra ubicación.")]
        base = carpeta / "base_documental.csv"
        with base.open("w", encoding="utf-8-sig", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=CAMPOS, delimiter=";")
            escritor.writeheader()
            escritor.writerows(filas)
        guardar_control(carpeta / "control_base_documental.csv", {"sha256_base": huella(base), "sha256_corpus": "b" * 64})

    def test_construccion_completa_trazable_y_reproducible(self):
        with tempfile.TemporaryDirectory() as nombre:
            carpeta = Path(nombre)
            self.preparar_fixture(carpeta)
            config = Configuracion(64, 12)
            control = construir(carpeta, config)
            validado = validar_contenido(carpeta, config, self.enc)
            self.assertEqual(validado["registros_texto"], 3)
            self.assertEqual(validado["registros_revision"], 1)
            self.assertEqual(validado["fragmentos"], control["fragmentos"])
            repetido = construir(carpeta, config)
            for campo in control:
                if campo.startswith("sha256:"):
                    self.assertEqual(control[campo], repetido[campo])

    def test_validador_detecta_texto_alterado(self):
        with tempfile.TemporaryDirectory() as nombre:
            carpeta = Path(nombre)
            self.preparar_fixture(carpeta)
            config = Configuracion(64, 12)
            construir(carpeta, config)
            ruta = carpeta / "fragmentos_documentales.csv"
            original = ruta.read_text(encoding="utf-8-sig")
            ruta.write_text(original.replace("Bretton Woods reshaped", "Bretton Woods invented", 1), encoding="utf-8-sig")
            with self.assertRaisesRegex(ValueError, "literalmente"):
                validar_contenido(carpeta, config, self.enc)

    def test_validador_detecta_ultima_referencia_perdida(self):
        with tempfile.TemporaryDirectory() as nombre:
            carpeta = Path(nombre)
            self.preparar_fixture(carpeta)
            config = Configuracion(64, 12)
            construir(carpeta, config)
            ruta = carpeta / "fragmentos_procedencia.csv"
            lineas = ruta.read_text(encoding="utf-8-sig").splitlines(keepends=True)
            ruta.write_text("".join(lineas[:-1]), encoding="utf-8-sig")
            with self.assertRaisesRegex(ValueError, "Referencia"):
                validar_contenido(carpeta, config, self.enc)


if __name__ == "__main__":
    unittest.main()
