"""Informe de unidades, revisión, regresión y consumo sin acceso a la API."""

import json
import sqlite3
from contextlib import closing
from decimal import Decimal

try:
    from .construir_csv_maestro import RAIZ,PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .evaluar_unidades_ocr import codigo,CARPETA,SESION
    from .preparar_evaluacion_ampliada import huellas_codigo
except ImportError:
    from construir_csv_maestro import RAIZ,PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from evaluar_unidades_ocr import codigo,CARPETA,SESION
    from preparar_evaluacion_ampliada import huellas_codigo


def informar():
    inicial=json.loads((CARPETA / 'inicial/resumen.json').read_text(encoding='utf-8'))
    final=json.loads((CARPETA / 'verificacion_final/resumen.json').read_text(encoding='utf-8'))
    regresion=json.loads((PROCESADOS / 'evaluacion_ampliada/unidadesocr_cache_final/resumen.json').read_text(encoding='utf-8'))
    revision=json.loads((RAIZ / 'data/revision_unidades_ocr.json').read_text(encoding='utf-8'))
    if final['codigo']!=codigo() or regresion['codigo']!=huellas_codigo():
        raise ValueError('Las comprobaciones finales no corresponden al código actual.')
    if ({m['id'] for m in final['casos']} | {m['id'] for m in regresion['casos']}) != {r['id'] for r in revision['casos']}:
        raise ValueError('Faltan revisiones manuales.')
    inicio=json.loads((CARPETA / 'consumo_inicial.json').read_text(encoding='utf-8'))
    with closing(sqlite3.connect((RAIZ / 'data/indexes/piloto_embeddings.sqlite').resolve().as_uri()+'?mode=ro',uri=True)) as c:
        vectores=[r for r in c.execute('SELECT id,estado,coste_estimado_usd FROM solicitudes') if r[0] not in inicio['solicitudes_embeddings_antes']]
    with closing(sqlite3.connect((RAIZ / 'data/indexes/chat_rag.sqlite').resolve().as_uri()+'?mode=ro',uri=True)) as c:
        llamadas=list(c.execute('SELECT fase,estado,coste FROM solicitudes WHERE sesion=?',(SESION,)))
    if any(r[1]!='completada' for r in [*vectores,*llamadas]):
        raise ValueError('Hay solicitudes no completadas; revisar antes de cerrar el consumo.')
    coste_vector=sum((Decimal(r[2] or '0') for r in vectores),Decimal(0))
    coste_llm=sum((Decimal(r[2] or '0') for r in llamadas if r[0]!='embedding_pregunta'),Decimal(0))
    total=coste_vector+coste_llm
    if total > Decimal('1'):
        raise ValueError('Se supera el límite global anunciado.')
    informe={'fecha':'2026-12-15','codigo':codigo(),
        'unidades':json.loads((CARPETA / 'auditoria_unidades.json').read_text(encoding='utf-8')),
        'evaluacion':{'casos_nuevos':len(final['casos']),'superados_inicialmente':inicial['controles_superados'],
            'superados_finales':final['controles_superados'],'regresion_casos':len(regresion['casos']),
            'regresion_superados':regresion['controles_automaticos_superados'],'variante_conservada':'N01b',
            'consumo_comprobaciones_finales_usd':str(Decimal(final['consumo_esta_ejecucion_usd'])+Decimal(regresion['consumo_esta_ejecucion_usd']))},
        'revision_interna':revision,
        'referencias':json.loads((CARPETA / 'referencias.json').read_text(encoding='utf-8')),
        'consolidacion':json.loads((PROCESADOS / 'control_corpus_activo.json').read_text(encoding='utf-8')),
        'consumo':{'embeddings_usd':str(coste_vector),'llm_usd':str(coste_llm),'total_usd':str(total),
            'solicitudes_embeddings':len(vectores),'solicitudes_llm':sum(r[0]!='embedding_pregunta' for r in llamadas),
            'doble_conteo_preguntas_evitado':True,'limite_global_usd':'1.00',
            'nota':'Cálculo con usage y tarifas documentadas; sin descontar caché del proveedor, impuestos ni conversión. No es una factura.'},
        'sha256_revision':huella(RAIZ / 'data/revision_unidades_ocr.json')}
    guardar_json(CARPETA / 'informe_final.json',informe)
    texto=(f"# Unidades y OCR: resultado final\n\n"
           f"Unidades pendientes: {informe['unidades']['pendientes_iniciales']} → {informe['unidades']['pendientes_actuales']}. "
           f"Se documentaron {informe['unidades']['resueltas']} fichas.\n\n"
           f"Controles nuevos: {inicial['controles_superados']}/10 inicialmente; {final['controles_superados']}/10 al final. "
           f"Regresión: {regresion['controles_automaticos_superados']}/15, con N01b.\n\n"
           f"Consumo calculado: {total} USD.\n\n"
           "Revisión interna de desarrollo; no certifica fiabilidad general. "
           "El JSON conserva criterios, huellas, referencias originales y límites.\n")
    (CARPETA / 'informe_final.md').write_text(texto,encoding='utf-8')
    print(json.dumps({'evaluacion':informe['evaluacion'],'consumo':informe['consumo']},ensure_ascii=False))
    return informe


if __name__=='__main__':informar()
