"""Evalúa unidades y transcripciones con criterios previos y presupuesto persistente."""

import argparse
import json
from contextlib import closing
from decimal import Decimal

try:
    from .comprobar_openai import Configuracion,cargar_configuracion
    from .construir_csv_maestro import RAIZ
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .evaluar_ampliada import comprobar as comprobar_base
    from .evaluar_mejoras_respuestas import codigo_actual
    from .llm_rag import Modelo,Registro
    from .preparar_evaluacion_unidades import CASOS,CARPETA
    from .rag_economico import Rag
except ImportError:
    from comprobar_openai import Configuracion,cargar_configuracion
    from construir_csv_maestro import RAIZ
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from evaluar_ampliada import comprobar as comprobar_base
    from evaluar_mejoras_respuestas import codigo_actual
    from llm_rag import Modelo,Registro
    from preparar_evaluacion_unidades import CASOS,CARPETA
    from rag_economico import Rag

SESION = 'revision_unidades_ocr_2026-12-15'
ARCHIVOS_EXTRA = ('scripts/metadatos_enriquecidos.py','scripts/texto_series.py','scripts/transcripciones_revisadas.py',
    'scripts/preparar_unidades_documentadas.py','scripts/preparar_metadatos.py',
    'data/jst_variables_revisadas.json','data/curacion_unidades_wdi.json','data/transcripciones_revisadas.json',
    'data/processed/metadatos_enriquecidos.json','data/processed/catalogo_datos_textual.json','data/paises_es.json')


def codigo():
    return {**codigo_actual(),**{p:huella(RAIZ / p) for p in ARCHIVOS_EXTRA}}


def comprobar(caso,resultado,referencias):
    m=comprobar_base(caso,resultado,referencias)
    if caso.get('sin_cambio'):
        m['controles']['escala_ordinal_sin_cambio_porcentual']=not any(q.get('cambio') for q in resultado['consultas'])
    if caso.get('requiere_transcripcion'):
        usados={c['evidencia_id'] for a in resultado['redaccion']['afirmaciones'] for c in a['citas']}
        m['controles']['cita_transcripcion_revisada']=any(e['evidencia_id'] in usados and any(
            r.get('fuente_id')==caso['fuente_esperada'] and r.get('tipo_procedencia')=='transcripcion_visual_revisada'
            for r in e['referencias']) for e in resultado['evidencias'])
    m['pasa_controles_automaticos']=all(m['controles'].values())
    return m


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    modo=p.add_mutually_exclusive_group();modo.add_argument('--ejecutar-api',action='store_true');modo.add_argument('--solo-cache',action='store_true')
    p.add_argument('--pasada',default='inicial');p.add_argument('--casos')
    args=p.parse_args(argv)
    if not args.pasada.replace('_','').isalnum():p.error('Pasada inválida.')
    casos=json.loads(CASOS.read_text(encoding='utf-8'))['casos']
    if args.casos:
        ids=set(args.casos.split(','));casos=[c for c in casos if c['id'] in ids]
        if len(casos)!=len(ids):p.error('Caso desconocido.')
    if not args.ejecutar_api and not args.solo_cache:
        print(json.dumps({'casos':len(casos),'api_utilizada':False,'presupuesto_chat_usd':'0.94'}));return 0
    fichero_refs=CARPETA / 'referencias.json';refs=json.loads(fichero_refs.read_text(encoding='utf-8'))
    if refs['sha256_casos']!=huella(CASOS):raise ValueError('Cambió el conjunto fijado antes de responder.')
    carpeta=CARPETA / args.pasada;carpeta.mkdir(parents=True,exist_ok=True)
    control={'codigo':codigo(),'sha256_casos':huella(CASOS),'sha256_referencias':huella(fichero_refs)}
    inicio=carpeta / 'preparacion.json'
    if inicio.exists():
        if json.loads(inicio.read_text(encoding='utf-8'))!=control:raise ValueError('Esta pasada pertenece a otra versión; no se sustituye.')
    else:guardar_json(inicio,control)
    config=cargar_configuracion() if args.ejecutar_api else Configuracion(clave='')
    metricas=[]
    with closing(Registro(SESION,config.modelo_chat,Decimal('.94'))) as registro,closing(Rag(Modelo(config,registro,args.ejecutar_api))) as rag:
        gasto=registro.gasto()
        for caso in casos:
            destino=carpeta / (caso['id']+'.json')
            if destino.exists():
                previo=json.loads(destino.read_text(encoding='utf-8'))
                if previo['codigo']!=control['codigo']:raise ValueError('No se mezclan versiones de respuestas.')
                metricas.append(previo['metrica']);continue
            print('Evaluando',caso['id'],flush=True)
            r=rag.preguntar(caso['pregunta'])
            m=comprobar(caso,r,[r for r in refs['consultas'] if r['caso']==caso['id']])
            guardar_json(destino,{'caso':caso,'codigo':control['codigo'],'resultado':r,'metrica':m})
            (carpeta / (caso['id']+'.md')).write_text(r['respuesta']+'\n',encoding='utf-8')
            metricas.append(m)
            guardar_json(carpeta / 'resumen.json',{'codigo':control['codigo'],'casos':metricas,
                'controles_superados':sum(m['pasa_controles_automaticos'] for m in metricas),
                'sesion':registro.resumen(),'consumo_esta_ejecucion_usd':str(registro.gasto()-gasto),
                'limite':'Estos controles requieren revisión semántica interna; no certifican fiabilidad general.'})
            print(json.dumps(m,ensure_ascii=False),flush=True)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
