"""Diferencias entre territorios con igual definición; nunca armoniza series."""
import json
import re
from decimal import Decimal,localcontext
from itertools import combinations
try:from .texto_series import firma_comparabilidad
except ImportError:from texto_series import firma_comparabilidad

def firma(serie):
    comp=serie.get('metadatos_complementarios',{})
    if serie.get('fuente_id') not in {'WB_WDI','MPD_2023','ESTAT_DEUDA','ESTAT_PARO'} or comp.get('calculo_cambio_permitido') is False:return None
    dimensiones={}
    for linea in (serie.get('texto') or '').splitlines():
        k,sep,v=linea.partition(': ')
        if sep and k!='geo' and re.fullmatch(r'[a-z_]{1,30}',k):dimensiones[k]=v
    return tuple(serie.get(k) or '' for k in ('fuente_id','indicador_codigo','frecuencia','unidad','anio_base','sexo','edad','fuente_estadistica'))+(json.dumps(dimensiones,sort_keys=True),)

def comparar(consultas,maximo=24):
    salida=[]
    for izq,der in combinations(consultas,2):
        a,b=izq['resultado'],der['resultado'];s,t=a['serie'],b['serie']
        pais_a=s.get('territorio_codigo') or s.get('territorio_nombre');pais_b=t.get('territorio_codigo') or t.get('territorio_nombre')
        if not pais_a or not pais_b or pais_a==pais_b or not s.get('unidad') or firma(s) is None or firma(s)!=firma(t):continue
        izquierda={r['periodo']:r for r in a['resultados'] if r['estado_resultado']=='disponible'}
        derecha={r['periodo']:r for r in b['resultados'] if r['estado_resultado']=='disponible'}
        for periodo in sorted(izquierda.keys() & derecha.keys()):
            x,y=izquierda[periodo],derecha[periodo]
            if x.get('base_poblacional','')!=y.get('base_poblacional','') or firma_comparabilidad(x)!=firma_comparabilidad(y):continue
            with localcontext() as ctx:
                ctx.prec=60;vx,vy=Decimal(x['valor']),Decimal(y['valor'])
                if not vx.is_finite() or not vy.is_finite():continue
                delta=vx-vy
                puntos=s['unidad']=='%' or s['unidad'].startswith('PC_')
                salida.append({'fuente_id':s['fuente_id'],'indicador_codigo':s['indicador_codigo'],'periodo':periodo,
                    'territorio_izquierdo':pais_a,'territorio_derecho':pais_b,'valor_izquierdo':x['valor'],'valor_derecho':y['valor'],
                    'unidad_original':s['unidad'],'diferencia_izquierdo_menos_derecho':format(delta,'f'),
                    'magnitud_diferencia':format(abs(delta),'f'),'sentido_izquierdo_frente_derecho':'mayor' if delta>0 else 'menor' if delta<0 else 'igual',
                    'unidad_diferencia':'puntos porcentuales' if puntos else s['unidad'],
                    'referencias_izquierdas':x.get('registros_entrada',[x['registro_id']]),'referencias_derechas':y.get('registros_entrada',[y['registro_id']])})
    if not salida:return None
    return {'metodo':'Resta Decimal de observaciones del mismo indicador, proveedor, periodo y dimensiones salvo territorio. No armoniza fuentes ni demuestra un efecto causal.',
        'comparaciones':salida[:maximo],'comparaciones_omitidas_por_limite':max(0,len(salida)-maximo)}
