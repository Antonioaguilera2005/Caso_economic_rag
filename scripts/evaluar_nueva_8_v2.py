"""Nueva batería fijada antes de ejecutar, con techo persistente de 0,30 USD."""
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
CASOS=RAIZ/'data/evaluacion_nueva_8_v2.json'
CARPETA=RAIZ/'data/processed/evaluacion_nueva_8_v2'
SESION='evaluacion_nueva_8_v2_2026_12_17'
LIMITE=Decimal('0.30')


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
    rutas=[*RAIZ.glob('scripts/*.py'),*RAIZ.glob('prompts/*.txt'),CASOS,RAIZ/'data/indexes/control_indice_semantico.json',RAIZ/'data/processed/control_corpus_activo.json']
    return {p.relative_to(RAIZ).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(rutas)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ejecutar-api',action='store_true');args=p.parse_args()
    casos=json.loads(CASOS.read_text(encoding='utf-8'))['casos'];h=huellas();prep=CARPETA/'preparacion.json'
    if prep.exists():
        control=json.loads(prep.read_text(encoding='utf-8'))
        if control['huellas']!=h:raise ValueError('Cambió el conjunto o el código: no mezclar versiones ni reiniciar gasto.')
    else:
        control={'fecha_fijacion_utc':datetime.now(timezone.utc).isoformat(),'huellas':h,'casos':[c['id'] for c in casos],
            'techo_usd':str(LIMITE),'limite_usuario_eur':'0.40','usd_por_eur':'1.0711',
            'nota_cambio':'Tipo BCE del 17/12/2026; 0,30 USD dejan margen para 21 % fiscal y 3 % cambiario dentro de 0,40 EUR.',
            'politica':'Reserva máxima estricta antes de cada envío de chat y embeddings; sin reiniciar gasto. No se modifica el RAG durante la batería. Los criterios no se envían al modelo.'}
        guardar(prep,control);guardar(RAIZ/'data/preparacion_evaluacion_nueva_8_v2.json',control)
    if not args.ejecutar_api:
        print(json.dumps({'casos_fijados':len(casos),'api_utilizada':False,'techo_usd':str(LIMITE)}));return 0
    config=cargar_configuracion();resultados=[];incidencias=[]
    with closing(RegistroPorSolicitud(SESION,config.modelo_chat,LIMITE)) as reg,closing(Rag(Modelo(config,reg,True))) as rag:
        for caso in casos:
            ident=caso['id'];destino=CARPETA/(ident+'.json');intento=CARPETA/(ident+'.intento.json')
            if destino.exists():
                resultados.append(json.loads(destino.read_text(encoding='utf-8'))['metrica']);continue
            if intento.exists():raise RuntimeError('No se reenvía un intento sin respuesta final sin revisar su registro.')
            guardar(intento,{'fecha_utc':datetime.now(timezone.utc).isoformat(),'consumo':reg.resumen()})
            print('Evaluando '+ident,flush=True);inicio=time.perf_counter()
            try:r=rag.preguntar(caso['pregunta'])
            except Exception as error:
                presupuesto=isinstance(error,ValueError) and 'presupuesto' in str(error).lower()
                incidencia={'caso':ident,'tipo':'limite_presupuesto' if presupuesto else type(error).__name__,
                    'diagnostico_api':diagnosticar(error) if isinstance(error,APIStatusError) else None,'consumo':reg.resumen()}
                incidencias.append(incidencia);guardar(CARPETA/'incidencias.json',incidencias);print(json.dumps(incidencia),flush=True)
                if not presupuesto:break
                continue
            validar_redaccion(Redaccion.model_validate(r['redaccion']),r['evidencias'],r['interpretacion']['ruta'] in {'numerica','mixta'},caso['pregunta'])
            m={'id':ident,'estado':r['estado'],'control_literal_y_ambito':True,'segundos':round(time.perf_counter()-inicio,2),'revision_semantica_pendiente':True}
            guardar(destino,{'caso':caso,'resultado':r,'metrica':m});(CARPETA/(ident+'.md')).write_text(r['respuesta']+'\n',encoding='utf-8')
            resultados.append(m);guardar(CARPETA/'resumen.json',{'resultados':resultados,'incidencias':incidencias,'consumo':reg.resumen()})
            print(json.dumps({**m,'consumo':reg.resumen()}),flush=True)
        assert reg.gasto()<=LIMITE
        guardar(CARPETA/'consumo_final.json',reg.resumen())
    return 0


if __name__=='__main__':raise SystemExit(main())
