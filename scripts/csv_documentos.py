"""Extracción documental para CSV; tablas y OCR no se convierten en cifras."""

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from urllib.parse import urljoin

import pypdfium2 as pdfium

try:
    from .csv_comun import limpiar_texto
except ImportError:
    from csv_comun import limpiar_texto

COMUNES = set("the of and to in a is that for it as was with be by on not his but are this have from or their de la que el en y a los del se las por un para con no una su al como sus entre cuando sin sobre desde".split())
OMITIR = {"script", "style", "nav", "header", "footer", "aside", "form", "noscript", "button", "select", "head", "template"}
VACIOS_HTML = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
BLOQUES = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre", "dt", "dd", "tr", "figcaption"}


@dataclass
class Nodo:
    tag: str
    attrs: dict = field(default_factory=dict)
    hijos: list = field(default_factory=list)


class ArbolHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz = Nodo("documento")
        self.pila = [self.raiz]

    def handle_starttag(self, tag, attrs):
        nodo = Nodo(tag, dict(attrs))
        self.pila[-1].hijos.append(nodo)
        if tag not in VACIOS_HTML:
            self.pila.append(nodo)

    def handle_endtag(self, tag):
        for i in range(len(self.pila) - 1, 0, -1):
            if self.pila[i].tag == tag:
                del self.pila[i:]
                break

    def handle_data(self, data):
        self.pila[-1].hijos.append(data)


def nodos(nodo):
    yield nodo
    for hijo in nodo.hijos:
        if isinstance(hijo, Nodo):
            yield from nodos(hijo)


def oculto(nodo):
    clase = (nodo.attrs.get("class") or "").lower()
    return nodo.tag in OMITIR or nodo.attrs.get("aria-hidden") == "true" or "hidden" in nodo.attrs or any(
        marca in clase for marca in ("cookie-banner", "cookie-consent", "breadcrumb", "table-of-contents")
    )


def visible(nodo):
    if isinstance(nodo, str):
        return nodo
    if oculto(nodo):
        return ""
    if nodo.tag == "br":
        return "\n"
    return " ".join(visible(hijo) for hijo in nodo.hijos)


def hay_bloques(nodo):
    return not oculto(nodo) and (nodo.tag in BLOQUES or any(hay_bloques(h) for h in nodo.hijos if isinstance(h, Nodo)))


def bloques(nodo, tablas_maquetacion=False):
    if oculto(nodo):
        return
    tabla_narrativa = tablas_maquetacion and any(n.tag in {'p','h1','h2','h3','h4','h5','h6'} for n in nodos(nodo))
    if nodo.tag == "tr" and not tabla_narrativa:
        celdas = [limpiar_texto(visible(h)) for h in nodo.hijos if isinstance(h, Nodo) and h.tag in {"td", "th"}]
        if any(celdas):
            yield "tabla", " | ".join(celdas), nodo.attrs.get("id", "")
        return
    interiores = any(hay_bloques(h) for h in nodo.hijos if isinstance(h, Nodo))
    if nodo.tag in BLOQUES and not interiores:
        texto = limpiar_texto(visible(nodo))
        if texto:
            yield nodo.tag, texto, nodo.attrs.get("id", "")
        return
    pendientes = []
    for hijo in nodo.hijos:
        if isinstance(hijo, str):
            pendientes.append(hijo)
        elif hay_bloques(hijo):
            texto = limpiar_texto(" ".join(pendientes))
            if texto:
                yield "texto", texto, nodo.attrs.get("id", "")
            pendientes = []
            yield from bloques(hijo, tablas_maquetacion)
        else:
            pendientes.append(visible(hijo))
    texto = limpiar_texto(" ".join(pendientes))
    if texto:
        yield "texto", texto, nodo.attrs.get("id", "")


def exportar_html(ruta, fuente, salida):
    original = ruta.read_bytes()
    try:
        html = original.decode(fuente.get("codificacion_html", "utf-8-sig"))
    except UnicodeDecodeError as error:
        raise ValueError("HTML no UTF-8: declarar la codificación antes de convertir.") from error
    parser = ArbolHTML()
    parser.feed(html)
    todos = list(nodos(parser.raiz))
    transcripcion = next((n for n in todos if "transcript-inner" in (n.attrs.get("class") or "").split()), None)
    candidatos = [n for n in todos if n.tag == "main"] or [n for n in todos if n.tag == "article"]
    cuerpo = transcripcion or (max(candidatos, key=lambda n: len(visible(n))) if candidatos else next((n for n in todos if n.tag == "body"), parser.raiz))
    selector = fuente.get("selector_html")
    if selector:
        seleccionados = [n for n in todos if
                        ("id" not in selector or n.attrs.get("id") == selector["id"]) and
                        ("clase" not in selector or selector["clase"] in (n.attrs.get("class") or "").split())]
        if len(seleccionados) != 1:
            raise ValueError("El selector documental no identifica un único bloque; revisar el original.")
        cuerpo = seleccionados[0]
    encabezado = ""
    iniciado = not fuente.get('contenido_desde_primer_h3', False)
    fin_encabezados = set(fuente.get('contenido_hasta_encabezados', []))
    for i, (tag, texto, ancla) in enumerate(bloques(cuerpo, fuente.get('tablas_de_maquetacion',False)), 1):
        if not iniciado:
            if tag != 'h3':continue
            iniciado = True
        if tag in {'h2','h3'} and texto in fin_encabezados:break
        if tag.startswith("h") and len(tag) == 2 and tag[1].isdigit():
            encabezado = texto
        salida.escribir("tabla_documental" if tag == "tabla" else "texto", ubicacion=f"bloque {i}" + (f"; #{ancla}" if ancla else ""),
                        atributo=tag, texto=texto, referencia=encabezado,
                        estado_calidad="revisar_tabla" if tag == "tabla" else "texto_extraido",
                        notas="Texto principal; no es una interpretación ni una traducción.")
    if not iniciado:raise ValueError('No se encontró el inicio editorial configurado; revisar el HTML.')
    vistos = set()
    for n in nodos(cuerpo):
        if n.tag == "a" and n.attrs.get("href"):
            url = urljoin(fuente["url_origen"], n.attrs["href"])
            if url.startswith(("http://", "https://")) and url not in vistos:
                vistos.add(url)
                salida.escribir("enlace", atributo="href", texto=limpiar_texto(visible(n)), referencia=url, estado_calidad="metadato_original")
        if n.tag in {"img", "svg"}:
            salida.escribir("figura", texto=limpiar_texto(n.attrs.get("alt") or n.attrs.get("aria-label") or "Figura sin transcripción comprobada"),
                            referencia=urljoin(fuente["url_origen"], n.attrs.get("src", "")), estado_calidad="revisar_figura",
                            notas="Se conserva la referencia; no se han inventado los datos de la imagen.")


def exportar_txt(ruta, fuente, salida):
    original = ruta.read_text(encoding="utf-8-sig")
    inicio = re.search(r"\*\*\* START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\*\*\*", original)
    fin = re.search(r"\*\*\* END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK", original)
    if not inicio or not fin or inicio.end() >= fin.start():
        raise ValueError("El TXT no conserva los delimitadores esperados de la edición.")
    cuerpo = original[inicio.end():fin.start()]
    seccion = "Texto de Keynes (1919); perspectiva del autor"
    offset = inicio.end()
    for bloque in re.finditer(r"\S[\s\S]*?(?=\n\s*\n|\Z)", cuerpo):
        texto = limpiar_texto(bloque.group())
        if texto.startswith("CHAPTER") and len(texto) < 160:
            seccion = texto
        salida.escribir("texto", ubicacion=f"caracteres {offset+bloque.start()}:{offset+bloque.end()} del TXT",
                        atributo="parrafo_txt", texto=texto, texto_original=bloque.group(), referencia=seccion,
                        estado_calidad="texto_extraido", notas=fuente.get("nota_fuente", ""))


def calidad_pdf(texto, fuente_id):
    if not texto.strip():
        return "sin_texto_extraible"
    if len(texto.strip()) < 100:
        return "revisar_poco_texto"
    palabras = re.findall(r"[^\W\d_]+", texto.lower())
    proporcion = sum(p in COMUNES for p in palabras) / max(len(palabras), 1)
    if fuente_id == "WB_MILAGRO_ASIA" or (len(palabras) >= 50 and proporcion < 0.1):
        return "revisar_ocr"
    if "\ufffd" in texto:
        return "revisar_codificacion"
    return "texto_extraido"


def exportar_pdf(ruta, fuente, salida):
    documento = pdfium.PdfDocument(ruta)
    try:
        for i in range(len(documento)):
            pagina = documento[i]
            texto_pagina = None
            try:
                texto_pagina = pagina.get_textpage()
                # La API acotada admite Unicode completo y evita el marcador U+FFFE
                # que get_text_range puede insertar al tratar guiones de fin de línea.
                original = texto_pagina.get_text_bounded()
                limpio = limpiar_texto(original)
                salida.escribir("texto", ubicacion=f"pagina {i + 1}", atributo="pagina_pdf", texto=limpio,
                                texto_original=original, estado_calidad=calidad_pdf(limpio, fuente["fuente_id"]),
                                notas="Motor PDFium; página física del PDF. No valida tablas, gráficos ni exactitud del OCR.")
            except Exception as error:
                salida.escribir("incidencia", ubicacion=f"pagina {i + 1}", texto=str(error)[:400], estado_calidad="error_extraccion")
            finally:
                if texto_pagina is not None:
                    texto_pagina.close()
                pagina.close()
            if (i + 1) % 100 == 0:
                print(f"{fuente['fuente_id']}: {i + 1} páginas convertidas.", flush=True)
    finally:
        documento.close()
