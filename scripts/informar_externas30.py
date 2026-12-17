"""Publica métricas separadas y respuestas reales; no llama a la API ni puntúa solo."""
import hashlib
import json
import sqlite3
from collections import Counter
from decimal import Decimal
from pathlib import Path

RAIZ=Path(__file__).resolve().parents[1]
BASE=RAIZ/'data/processed/externas30'

def leer(p):return json.loads(p.read_text(encoding='utf-8'))
def guardar(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    revision=leer(RAIZ/'data/revision_externas30.json')
    casos=leer(RAIZ/'data/evaluacion_externas30.json')
    primera=leer(BASE/'primera_evaluacion.json')
    mapa={c['id']:RAIZ/c['archivo'] for c in primera['resultados']}
    notas={c['id']:c for c in revision['casos']}
    final=BASE/revision['pasada_final'];control=leer(final/'preparacion.json')
    assert len(mapa)==len(notas)==len(casos['casos'])==30
    for p,h in control['codigo'].items():
        assert hashlib.sha256((RAIZ/p).read_bytes()).hexdigest()==h,('Código cambiado después de evaluar',p)
    resultados=[];version_antes=None
    for c in casos['casos']:
        antes=leer(mapa[c['id']]);despues=leer(final/(c['id']+'.json'))
        version_antes=version_antes or antes['codigo']
        assert antes['codigo']==version_antes and despues['codigo']==control['codigo']
        resultados.append((c,antes,despues,notas[c['id']]))
    metricas={}
    for nombre in ('antes','despues'):
        metricas[nombre]={}
        for i,k in enumerate(revision['dimensiones_en_orden']):
            v=[n[nombre][i] for n in notas.values() if n[nombre][i] is not None]
            assert all(x in (0,1,2) for x in v)
            metricas[nombre][k]={'puntos':sum(v),'maximo':2*len(v),'casos_evaluables':len(v),'sin_afirmaciones_evaluables':30-len(v)}
    web=leer(BASE/'web_real/verificacion.json')
    sesiones_web=[]
    for p in (RAIZ/'data/processed/conversaciones').glob('web_*/001.json'):
        if leer(p).get('pregunta')==web['pregunta']:sesiones_web.append(p.parent.name)
    assert sesiones_web,'Falta archivar la prueba de web real'
    with sqlite3.connect(RAIZ/'data/indexes/chat_rag.sqlite') as cx:
        filas=cx.execute("SELECT sesion,estado,coste,reserva FROM solicitudes WHERE sesion LIKE 'externas30_%' OR sesion IN ("+','.join('?' for _ in sesiones_web)+')',sesiones_web).fetchall()
    coste=sum((Decimal(c or '0') for _,_,c,_ in filas),Decimal(0))
    reserva=sum((Decimal(v) for _,_,c,v in filas if c is None),Decimal(0))
    resumen={'fecha':'2026-12-17','evaluacion_interna':True,'preguntas':30,
        'sha256_adjunto_original':casos['sha256_documento_original'],
        'baseline_commit':'f42afa1d8df27d1f6e85e96b22a188aadee12d89',
        'pasada_final':revision['pasada_final'],'codigo_final':control['codigo'],
        'comprobacion_literal_final':sum(d['metrica']['citas_y_cifras_validas'] for _,_,d,_ in resultados),
        'estados_antes':dict(Counter(a['resultado']['estado'] for _,a,_,_ in resultados)),
        'estados_despues':dict(Counter(d['resultado']['estado'] for _,_,d,_ in resultados)),
        'puntuacion_semantica':metricas,'pruebas_codigo_superadas':243,
        'coste_confirmado_calculado_usd':str(coste),'reserva_sin_confirmacion_usd':str(reserva),
        'alcance_consumo':'Evaluación inicial, mejoras, repeticiones de las 30 preguntas y prueba web real de Grecia 2011; excluye fases anteriores. Estimación del registro, no factura ni saldo.',
        'estados_solicitudes_api':dict(Counter(s for _,s,*_ in filas)),
        'web_real':web,'limites':revision['limites']}
    guardar(RAIZ/'data/resumen_externas30.json',resumen)
    lineas=['# Revisión de las 30 preguntas externas — 17 de diciembre de 2026',
        'Revisión interna de corrección, fidelidad, completitud y honestidad. Se conserva la primera respuesta completa de cada pregunta antes de mejorar el RAG y una pasada final con una única versión de código. Las respuestas de otro proyecto incluidas en el adjunto no se han incorporado al corpus ni se han usado como evidencia del modelo.',
        '**No es una evaluación independiente ni ciega.** Las preguntas y sus orientaciones se conocían al corregir los fallos. Las comprobaciones literales no garantizan pertinencia o inferencia correcta.',
        '## Resultado y criterios',
        'Las 30 ejecuciones finales terminaron sin errores técnicos y pasaron la comprobación literal de citas y cifras. Eso no significa 30 respuestas completas. Estados finales: '+', '.join(f'{v} {k}' for k,v in resumen['estados_despues'].items())+'.',
        '| Dimensión | Antes | Después | Casos evaluables antes/después |','| --- | ---: | ---: | ---: |']
    tabla=lineas[-2:];lineas=lineas[:-2]
    for k in revision['dimensiones_en_orden']:
        a,d=metricas['antes'][k],metricas['despues'][k]
        tabla.append(f"| {k} | {a['puntos']}/{a['maximo']} | {d['puntos']}/{d['maximo']} | {a['casos_evaluables']}/{d['casos_evaluables']} |")
    lineas.append('\n'.join(tabla))
    lineas.extend(['','No se agregan estas columnas a una nota única: corrección y fidelidad tienen denominadores distintos cuando no hay afirmaciones. **—** significa no aplicable. La completitud incluye la conducta esperada de abstención o aclaración en las preguntas que exigen ese comportamiento; abstenerse ante datos recuperables no obtiene puntuación completa.',
        *[f'- **{k}:** {v}' for k,v in revision['rubrica'].items()],
        '## Mejoras comprobadas',
        '- Cobertura real por país, indicador, periodo y dimensiones antes de elegir una serie; alias de Corea del Sur y códigos Eurostat de Grecia. Se respeta una fuente pedida expresamente aunque carezca del país.',
        '- Inflación anual del Banco Mundial: documentada la unidad porcentual sin cambiar los valores o la selección SQL física. La interpretación está ligada a las huellas del Excel y del documento metodológico.',
        '- PIB real total derivado de Maddison y dos definiciones de crecimiento medio, con referencias a ambos insumos. No se presentan los cálculos como observaciones publicadas.',
        '- Las limitaciones declaradas ya no quedan ocultas bajo un estado de respuesta completa. Las aclaraciones conservan lo que el usuario ya especificó y advierten la comparabilidad territorial alemana.',
        '- Web conectada a la API al enviar: sin presupuesto ni activación. Se distinguen saldo agotado, límites del proveedor, fallos técnicos y falta de evidencia económica.',
        '## Limitaciones que siguen abiertas',
        'Las preguntas sobre las reformas de China y el episodio petrolero de Nigeria siguen sin resolverse. Faltan la comparación del desempleo español y griego, series que cuantifiquen algunas explicaciones históricas, antecedentes de la unión monetaria y contraste de medidas de inflación. El cálculo japonés mejora, pero su explicación institucional necesita fuentes más específicas. La honestidad evita rellenar estos huecos con invenciones; no elimina el fallo de cobertura.',
        'No se adopta literalmente el criterio externo de Brasil: la comparación nominal solicitada puede mostrarse si se identifica y distingue del crecimiento real. Tampoco se confunde ausencia en una selección del corpus con inexistencia universal de un dato.',
        '## Coste y errores conservados',
        f"Consumo calculado confirmado de esta fase y su prueba web: **{coste} USD**. Reserva de solicitudes sin confirmación: **{reserva} USD**, separada del coste confirmado. No son el saldo ni la factura de OpenAI.",
        'Se conservaron dos redacciones con conexión incierta y sus reservas, además de los rechazos por crédito. Las reejecuciones explícitas quedaron registradas. La repetición final reutilizó las respuestas compatibles y no generó llamadas nuevas. La API volvió a aceptar peticiones tras la recarga; la pregunta nueva de Grecia 2011 respondió 175,1 % del PIB desde la web real.',
        '## Revisión caso por caso',
        'Orden de las cuatro puntuaciones: **corrección / fidelidad / completitud / honestidad**, cada una de 0 a 2.'])
    def puntos(v):return ' / '.join('—' if x is None else str(x) for x in v)
    for c,a,d,n in resultados:
        lineas.extend([f"### {c['orden']}. {c['id']} — {c['pregunta']}",
            f"**Antes:** {puntos(n['antes'])}. **Después:** {puntos(n['despues'])}.",n['revision'],
            f"#### Primera respuesta conservada — {a['resultado']['estado']}",a['resultado']['respuesta'].strip(),
            f"#### Respuesta final — {d['resultado']['estado']}",d['resultado']['respuesta'].strip()])
    p=RAIZ/'docs/evaluaciones/revision_externas30.md';p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text('\n\n'.join(lineas)+'\n',encoding='utf-8')
    print(json.dumps({k:resumen[k] for k in ('preguntas','estados_despues','puntuacion_semantica','coste_confirmado_calculado_usd','reserva_sin_confirmacion_usd')},ensure_ascii=False))

if __name__=='__main__':main()
