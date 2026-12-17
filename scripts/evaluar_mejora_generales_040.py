"""Comprobación acotada tras ampliar fuentes. Sin consumo salvo --ejecutar-api."""
import argparse
import hashlib
import json
import time
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from openai import APIStatusError

try:
    from .comprobar_openai import cargar_configuracion
    from .llm_rag import Modelo, Registro
    from .rag_economico import Rag, validar_redaccion
    from .contratos_rag import Redaccion
    from .errores_api import diagnosticar
except ImportError:
    from comprobar_openai import cargar_configuracion
    from llm_rag import Modelo, Registro
    from rag_economico import Rag, validar_redaccion
    from contratos_rag import Redaccion
    from errores_api import diagnosticar

RAIZ=Path(__file__).resolve().parents[1]
CARPETA=RAIZ/'data/processed/mejora_generales_040'
SESION='mejora_generales_040_2026_12_17'
LIMITE=Decimal('0.275')
CASOS=[
 {'id':'R06','tipo':'regresion_conocida','pregunta':'¿Por qué la crisis de balanza de pagos de India en 1991 impulsó cambios en su política económica?'},
 {'id':'G01','tipo':'pregunta_nueva_de_conceptos','pregunta':'¿En qué se diferencian el IPC y el deflactor del PIB como medidas de inflación, y por qué pueden evolucionar de forma distinta?'},
 {'id':'R10','tipo':'regresion_conocida','pregunta':'¿Qué mecanismos explican la hiperinflación de Zimbabue en la década de 2000? Distingue la emisión monetaria de los problemas de producción.'}
]


class RegistroPorSolicitud(Registro):
    def exigir(self,coste):
        if not coste.is_finite() or coste<0:raise ValueError('Reserva inválida.')
    def reservar(self,clave,fase,coste):
        Registro.exigir(self,coste)
        return super().reservar(clave,fase,coste)


def guardar(ruta,objeto):
    ruta.parent.mkdir(parents=True,exist_ok=True)
    ruta.write_text(json.dumps(objeto,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def huellas():
    rutas=[*RAIZ.glob('scripts/*.py'),*RAIZ.glob('prompts/*.txt'),RAIZ/'data/indexes/control_indice_semantico.json',RAIZ/'data/processed/control_corpus_activo.json']
    return {p.relative_to(RAIZ).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(rutas)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ejecutar-api',action='store_true')
    p.add_argument('--pasada',default='revision_actual',help='Carpeta nueva de resultados; el gasto global de la fase NO se reinicia.')
    p.add_argument('--casos',help='Identificadores separados por comas.')
    args=p.parse_args()
    if not args.pasada.replace('_','').isalnum():p.error('Nombre de pasada inválido.')
    casos=[c for c in CASOS if not args.casos or c['id'] in args.casos.split(',')]
    if not casos or args.casos and len(casos)!=len(set(args.casos.split(','))):p.error('Caso desconocido.')
    carpeta=CARPETA/args.pasada
    control={'fecha_fijacion_utc':datetime.now(timezone.utc).isoformat(),'casos':casos,'huellas':huellas(),'limite_chat_usd':str(LIMITE),
        'presupuesto_total':'0.30 USD incluyendo como máximo 0.025 USD de embeddings del corpus; equivalente conservador inferior a 0.40 EUR con margen fiscal y cambiario.',
        'alcance':'Dos regresiones conocidas y un contraste conceptual nuevo. No es una evaluación independiente ni sustituye las 24 preguntas anteriores. Se conserva cada primera salida.',
        'politica':'Reserva máxima estricta antes de cada envío de chat y embeddings. No se reinicia gasto al reanudar; sin reenvío de solicitudes inciertas.'}
    preparacion=carpeta/'preparacion.json'
    if preparacion.exists():
        anterior=json.loads(preparacion.read_text(encoding='utf-8'))
        if any(anterior[k]!=control[k] for k in ('casos','huellas','limite_chat_usd')):raise ValueError('Cambió la pasada; conservar resultados anteriores.')
    else:guardar(preparacion,control)
    if not args.ejecutar_api:
        print(json.dumps({'casos':len(casos),'api_utilizada':False,'limite_usd':str(LIMITE),'pasada':args.pasada,'sesion_presupuesto_global':SESION}));return 0
    config=cargar_configuracion();resultados=[]
    with closing(RegistroPorSolicitud(SESION,config.modelo_chat,LIMITE)) as registro,closing(Rag(Modelo(config,registro,True))) as rag:
        for caso in casos:
            destino=carpeta/(caso['id']+'.json')
            if destino.exists():
                resultados.append(json.loads(destino.read_text(encoding='utf-8'))['metrica']);continue
            intento=carpeta/(caso['id']+'.intento.json')
            if intento.exists():raise RuntimeError('Intento anterior sin respuesta final: revisar antes de reenviar.')
            guardar(intento,{'fecha_utc':datetime.now(timezone.utc).isoformat(),'consumo':registro.resumen()})
            print('Comprobando '+caso['id'],flush=True);inicio=time.perf_counter()
            try:r=rag.preguntar(caso['pregunta'])
            except Exception as error:
                limite=isinstance(error,ValueError) and 'presupuesto' in str(error).lower()
                guardar(carpeta/'incidencia.json',{'caso':caso['id'],'tipo':'presupuesto' if limite else type(error).__name__,
                    'diagnostico_api':diagnosticar(error) if isinstance(error,APIStatusError) else None,'consumo':registro.resumen()})
                print(json.dumps({'detenida':caso['id'],'por_presupuesto':limite,'consumo':registro.resumen()}),flush=True);break
            validar_redaccion(Redaccion.model_validate(r['redaccion']),r['evidencias'],r['interpretacion']['ruta'] in {'numerica','mixta'},caso['pregunta'])
            m={'id':caso['id'],'estado':r['estado'],'control_literal_y_ambito':True,'segundos':round(time.perf_counter()-inicio,2),'revision_semantica_pendiente':True}
            guardar(destino,{'caso':caso,'resultado':r,'metrica':m});(carpeta/(caso['id']+'.md')).write_text(r['respuesta']+'\n',encoding='utf-8')
            resultados.append(m);guardar(carpeta/'resumen.json',{'resultados':resultados,'consumo':registro.resumen()})
            print(json.dumps({**m,'consumo':registro.resumen()}),flush=True)
        assert registro.gasto()<=LIMITE
        guardar(carpeta/'consumo_final.json',registro.resumen())
    return 0


if __name__=='__main__':raise SystemExit(main())
