"""Cobertura real y dimensiones para el planificador; no aporta cifras al modelo."""
import json
import re
import unicodedata
from datetime import date
from functools import lru_cache
from pathlib import Path

RAIZ=Path(__file__).resolve().parents[1]
def normalizar(s):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c)).split())

@lru_cache(maxsize=1)
def paises():
    lista=json.loads((RAIZ/'data/paises_es.json').read_text(encoding='utf-8'))['paises']
    alias=json.loads((RAIZ/'data/alias_territorios.json').read_text(encoding='utf-8'))['alias']
    return [{**p,'alias_resolucion':[*p.get('alias_aplicacion',[]),*alias.get(p['codigo_3'],[])]} for p in lista]

def opciones_territorio(territorio):
    buscado=normalizar(territorio)
    for p in paises():
        nombres={normalizar(p[k]) for k in ('nombre_es','codigo_2','codigo_3')}
        nombres.update(normalizar(s) for s in p['alias_resolucion'])
        if buscado in nombres:return nombres,True
    return {buscado},False

def paises_pedidos(pregunta):
    texto=normalizar(pregunta);salida=[]
    for p in paises():
        nombres=[p['nombre_es'],*p['alias_resolucion']]
        # Los códigos de dos letras no se buscan en prosa: «de» no significa Alemania.
        nombres=[n for n in nombres if len(n)>=4]
        coincide=any(re.search(r'(?<!\w)'+re.escape(normalizar(n))+r'(?!\w)',texto) for n in nombres)
        coincide|=bool(re.search(r'(?<!\w)'+re.escape(p['codigo_3'])+r'(?!\w)',pregunta))
        if coincide:salida.append(p)
    return salida

def etiquetas_ficha(f):
    etiquetas=f.get('metadatos_complementarios',{}).get('etiquetas_dimensiones',{})
    return {k:v for k,v in etiquetas.items() if k!='geo'}

def fuente_solicitada(pregunta):
    texto=normalizar(pregunta);fuentes=set()
    if re.search(r'(?<!\w)jst(?:_r6)?(?!\w)',texto):fuentes.add('JST_R6')
    if re.search(r'\bmaddison\b|\bmpd(?:_2023)?\b',texto):fuentes.add('MPD_2023')
    if re.search(r'\bwdi\b',texto):fuentes.add('WB_WDI')
    elif re.search(r'\bbanco mundial\b|\bworld bank\b',texto):fuentes.update(['WB_WDI','WB_INFLACION'])
    if re.search(r'\beurostat\b',texto):fuentes.add('ESTAT_')
    return fuentes

def filtrar_fichas(fichas,pedidos,pregunta,maximo=18):
    fuentes=fuente_solicitada(pregunta)
    opciones=[opciones_territorio(p['codigo_3'])[0] for p in pedidos]
    elegidas=[]
    for f in fichas:
        explicita=any(f['fuente_id']==fid or fid=='ESTAT_' and f['fuente_id'].startswith('ESTAT_') for fid in fuentes)
        if fuentes and not explicita:continue
        if pedidos and not explicita and not any(normalizar(t['codigo']) in op or normalizar(t['nombre']) in op for t in f['territorios'] for op in opciones):continue
        elegidas.append(f)
        if len(elegidas)==maximo:break
    return elegidas

def cobertura_para_plan(conexion,f,pedidos,pregunta):
    if f.get('operacion_derivada')=='pib_real_mpd':
        entradas=[cobertura_para_plan(conexion,x,pedidos,pregunta) for x in f['fichas_entrada']]
        combinadas=[]
        for a,b in zip(*entradas):
            info={**a,'territorio_en_fuente':a['territorio_en_fuente'] and b['territorio_en_fuente'],'opciones':[]}
            if a['opciones'] and b['opciones']:
                x,y=a['opciones'][0],b['opciones'][0]
                if all(z.get(k) for z in (x,y) for k in ('primer_periodo_disponible','ultimo_periodo_disponible')):
                    op={**x,'serie_id':None,'derivacion':'PIB por habitante × población, misma fuente y país',
                        'primer_periodo_disponible':max(x['primer_periodo_disponible'],y['primer_periodo_disponible']),
                        'ultimo_periodo_disponible':min(x['ultimo_periodo_disponible'],y['ultimo_periodo_disponible']),
                        'anios_pedidos_disponibles':sorted(set(x['anios_pedidos_disponibles'])&set(y['anios_pedidos_disponibles']))}
                    if 'anios_ausentes_en_intervalo' in x:op['anios_ausentes_en_intervalo']=sorted(set(x['anios_ausentes_en_intervalo'])|set(y.get('anios_ausentes_en_intervalo',[])))
                    info['opciones'].append(op)
            combinadas.append(info)
        return combinadas
    anios=sorted(set(re.findall(r'\b(?:19|20)\d{2}\b',pregunta)))
    resultado=[]
    etiquetas=etiquetas_ficha(f)
    for p in pedidos:
        opciones,_=opciones_territorio(p['codigo_3'])
        territorios=[t for t in f['territorios'] if normalizar(t['codigo']) in opciones or normalizar(t['nombre']) in opciones]
        info={'pais_solicitado':p['nombre_es'],'codigo_pais':p['codigo_3'],'territorio_en_fuente':bool(territorios),'opciones':[]}
        for t in territorios:
            geo_campo='territorio_codigo' if t['codigo'] else 'territorio_nombre'
            geo_valor=t['codigo'] or t['nombre']
            parametros=[f['fuente_id'],f['indicador_codigo'],geo_valor,f['frecuencia'],f.get('unidad_original_serie',f['unidad']) or '']
            sql=f"""SELECT * FROM catalogo_series WHERE fuente_id=? AND indicador_codigo=?
                AND COALESCE({geo_campo},'')=?
                AND frecuencia=? AND COALESCE(unidad,'')=? LIMIT 16"""
            for fila in conexion.execute(sql,parametros):
                fila=dict(fila);dim={}
                for linea in (fila.get('texto') or '').splitlines():
                    k,sep,v=linea.partition(': ')
                    if sep and k in etiquetas:dim[k]={'codigo':v,'etiqueta':etiquetas[k].get(v,v)}
                where=['fuente_id=?','indicador_codigo=?',f"COALESCE({geo_campo},'')=?",'frecuencia=?',"COALESCE(unidad,'')=?"]
                params=parametros[:]
                if fila.get('serie_id'):
                    where.append('serie_id=?');params.append(fila['serie_id'])
                else:
                    for campo in ('anio_base','sexo','edad','fuente_estadistica'):
                        where.append(f"COALESCE({campo},'')=?");params.append(fila.get(campo) or '')
                registros=[r[0] for r in conexion.execute("SELECT periodo FROM observaciones WHERE "+' AND '.join(where)+" AND estado_calidad='original_sin_armonizar' ORDER BY periodo",params)]
                op={'serie_id':fila.get('serie_id'),'territorio_codigo':t['codigo'],'territorio_nombre':t['nombre'],
                    'dimensiones_documentadas':dim,'sexo':fila.get('sexo'),'edad':fila.get('edad'),'fuente_estadistica':fila.get('fuente_estadistica'),
                    'primer_periodo_disponible':min(registros) if registros else None,'ultimo_periodo_disponible':max(registros) if registros else None,
                    'anios_pedidos_disponibles':[a for a in anios if a in registros]}
                if f['frecuencia']=='A' and len(anios)==2 and 0<=int(anios[-1])-int(anios[0])<160:
                    op['anios_ausentes_en_intervalo']=[str(a) for a in range(int(anios[0]),int(anios[-1])+1) if str(a) not in registros]
                info['opciones'].append(op)
        resultado.append(info)
    return resultado
