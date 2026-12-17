"""Detecta cambios de ámbito explícitos; no certifica por sí solo causalidad."""
import re
from functools import lru_cache

try:
    from .seleccion_datos import paises_pedidos, normalizar
except ImportError:
    from seleccion_datos import paises_pedidos, normalizar

GENTILICIOS={'THA':r'tailandes[ae]s?|thai(?:land)?','ARG':r'argentin[oa]s?',
             'ESP':r'espanol[ae]s?','MEX':r'mexican[oa]s?','IND':r'indi[oa]s?',
             'ZWE':r'zimbabuens[ea]s?','JPN':r'japones[ae]s?','RUS':r'rus[oa]s?'}


@lru_cache(maxsize=2048)
def mencionados(texto):
    codigos={p['codigo_3'] for p in paises_pedidos(texto)}
    t=normalizar(texto)
    codigos.update(k for k,v in GENTILICIOS.items() if re.search(r'\b(?:'+v+r')\b',t))
    return codigos


def validar_ambito(pregunta, afirmacion, evidencia):
    if evidencia.get('tipo')!='documental':return
    actual=pregunta.rsplit('Seguimiento:',1)[-1]
    pedidos=mencionados(actual) or mencionados(pregunta)
    if not pedidos:return
    pasaje=mencionados(evidencia.get('texto',''))
    if not pasaje or pedidos & pasaje:return
    texto=normalizar(afirmacion)
    # Una comparación nombrada y una inferencia general explícita son admisibles.
    # No se convierte silenciosamente un pasaje argentino en evidencia tailandesa.
    if mencionados(afirmacion) & pasaje:return
    if re.search(r'mecanismo general|relacion general|explicacion general|ejemplo general|no demuestra|no acredita|no establece|no documenta',texto):return
    raise ValueError('La cita trata de otro ámbito geográfico ('+', '.join(sorted(pasaje))+'). Utiliza evidencia del país pedido o identifica expresamente el contexto y la inferencia general.')
