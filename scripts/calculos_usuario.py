"""Ejercicios numéricos explícitos: gramática acotada y Decimal, sin LLM ni eval."""
import re
import unicodedata
from decimal import Decimal, localcontext

NUMERO = r"[+\-−]?\d{1,20}(?:[.,]\d{1,12})?"


def normalizar(texto):
    return ''.join(c for c in unicodedata.normalize('NFKD', texto.casefold()) if not unicodedata.combining(c))


def numero(texto):
    return Decimal(texto.replace(',', '.').replace('−', '-'))


def formato(valor):
    if valor == 0:return '0'
    return format(valor, 'f').rstrip('0').rstrip('.') if '.' in format(valor, 'f') else format(valor, 'f')


def resolver(pregunta):
    """No verifica cifras históricas ni ejecuta fórmulas o código del usuario.

    Si el enunciado es ambiguo o contiene más operandos de los reconocidos,
    devuelve None y deja actuar al RAG habitual. Los años no son operandos.
    """
    texto = normalizar(pregunta)
    if not re.search(r'hipotetic|ejemplo|supong|imagina|simula|con (?:estos|esos|los siguientes) datos|usa solo.*datos', texto):
        return None
    with localcontext() as contexto:
        contexto.prec = 100
        pares = list(re.finditer(rf'\b(?:del?|desde)\s+({NUMERO})\s*(%|por ciento)?\s*(?:al?|hasta)\s+({NUMERO})\s*(%|por ciento)?(?!\w|[.,]\d)', texto))
        if len(pares) == 1:
            m = pares[0]
            a, b = numero(m[1]), numero(m[3])
            if bool(m[2]) != bool(m[4]):
                return None
            # No resolver una parte ignorando otras tasas o cantidades relevantes.
            restantes = texto[:m.start()] + texto[m.end():]
            if re.search(rf'{NUMERO}\s*(?:%|por ciento)', restantes):
                return None
            diferencia = b-a
            unidad = 'puntos porcentuales' if m[2] else 'unidades del ejemplo'
            datos = f'Valores aportados: inicial={formato(a)}; final={formato(b)}. Diferencia=final-inicial={formato(diferencia)} {unidad}.'
            afirmacion = f'Con los valores del ejemplo, el cambio es de {formato(diferencia)} {unidad}.'
            resultado = {'operacion':'variacion', 'inicial':formato(a), 'final':formato(b), 'diferencia':formato(diferencia), 'unidad_diferencia':unidad}
            if a:
                relativa = (b/a-1)*100
                # El redondeo explícito se calcula aquí, nunca en el LLM.
                mostrado = relativa.quantize(Decimal('0.000001'))
                aproximado = mostrado != relativa
                datos += f' Variación relativa=(final/inicial-1)*100={formato(mostrado)} %; redondeo a seis decimales={aproximado}.'
                afirmacion += f' La variación relativa es {"aproximadamente " if aproximado else ""}{formato(mostrado)} %.'
                resultado['variacion_relativa_pct'] = formato(mostrado)
                resultado['redondeado'] = aproximado
            else:
                afirmacion += ' La variación porcentual relativa no está definida porque el valor inicial es cero.'
                datos += ' La variación porcentual relativa no está definida porque el valor inicial es cero.'
            return empaquetar(pregunta, afirmacion, datos, resultado)
        base = re.search(rf'\b(?:vale|valor inicial (?:es|de)|inicialmente (?:vale|es)|parte de|empieza en)\s+({NUMERO})(?!\w|[.,]\d)', texto)
        tasas = list(re.finditer(rf'\b(crece|aumenta|sube|cae|baja|disminuye|se reduce)\s+(?:(?:un|el|en)\s+)?({NUMERO})\s*(?:%|por ciento)', texto))
        if base and 1 <= len(tasas) <= 12:
            porcentajes = list(re.finditer(rf'{NUMERO}\s*(?:%|por ciento)', texto))
            if len(porcentajes) != len(tasas) or any(t.start()<base.end() for t in tasas):
                return None
            inicial = numero(base[1]); final = inicial; factores = []; cambios = []
            for tasa in tasas:
                magnitud = numero(tasa[2])
                if magnitud < 0:  # Evitar interpretar «cae -10 %» por intuición.
                    return None
                cambio = -magnitud if tasa[1] in {'cae','baja','disminuye','se reduce'} else magnitud
                if cambio < -100 or abs(cambio)>100000:
                    return None
                factor = 1+cambio/100
                final *= factor; factores.append(formato(factor)); cambios.append(formato(cambio))
            mostrado = final.quantize(Decimal('0.000001'))
            aproximado = mostrado != final
            formula = formato(inicial)+' × '+' × '.join(factores)+' = '+formato(mostrado)
            datos = 'Datos aportados: inicial='+formato(inicial)+'; tasas sucesivas (%)='+', '.join(cambios)+'. Cálculo Decimal: '+formula+'.'
            afirmacion = f'Con los valores del ejemplo, el valor final es {"aproximadamente " if aproximado else ""}{formato(mostrado)}. Las tasas se aplican sucesivamente sobre el valor de cada etapa, por eso no se suman directamente.'
            return empaquetar(pregunta, afirmacion, datos, {'operacion':'tasas_encadenadas','inicial':formato(inicial),'tasas_pct':cambios,'formula':formula,'resultado':formato(mostrado),'redondeado':aproximado})
    return None


def empaquetar(pregunta, afirmacion, datos, calculo):
    return {'afirmacion':afirmacion, 'texto_evidencia':datos+' Son datos del enunciado, no observaciones históricas verificadas.',
            'calculo':calculo,'origen':'datos_aportados_por_usuario','pregunta_original':pregunta}
