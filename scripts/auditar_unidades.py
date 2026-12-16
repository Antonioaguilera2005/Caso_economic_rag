"""Reconciliación de fichas enriquecidas y pendientes, sin llamadas a la API."""

import json
from collections import Counter

try:
    from .construir_csv_maestro import PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
except ImportError:
    from construir_csv_maestro import PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella


def auditar():
    carpeta=PROCESADOS / 'revision_unidades'
    antes=json.loads((carpeta / 'pendientes_iniciales.json').read_text(encoding='utf-8'))
    ruta=PROCESADOS / 'catalogo_datos_textual.json'
    fichas=json.loads(ruta.read_text(encoding='utf-8'))['fichas']
    por_id={f['ficha_id']:f for f in fichas}
    corregidas=[]
    for inicial in antes['fichas']:
        f=por_id[inicial['ficha_id']]
        if f['sha256_origen'] != inicial['sha256_origen']:
            raise ValueError('Cambió el dato de origen de una ficha revisada.')
        if f['unidad']:
            complemento=f.get('metadatos_complementarios',{})
            if not complemento.get('registro_id') or f['unidad'] != complemento.get('unidad'):
                raise ValueError('Unidad nueva sin correspondencia documental.')
            corregidas.append({'ficha_id':f['ficha_id'],'fuente_id':f['fuente_id'],'indicador_codigo':f['indicador_codigo'],
                'unidad':f['unidad'],'registro_definicion':complemento['registro_id'],
                'tipo_medida':complemento.get('tipo_medida','unidad documental JST')})
    pendientes=[f for f in fichas if f['estado_cobertura']=='con_registros_numericos' and not f['unidad']]
    if len(corregidas)+len(pendientes) != antes['total']:
        raise ValueError('No se reconcilian las unidades resueltas y pendientes.')
    resultado={'fecha':'2026-12-15','resultado':'correcto','api_utilizada':False,
        'pendientes_iniciales':antes['total'],'resueltas':len(corregidas),'pendientes_actuales':len(pendientes),
        'resueltas_por_fuente':dict(Counter(f['fuente_id'] for f in corregidas)),
        'corregidas':corregidas,
        'pendientes':[{'fuente_id':f['fuente_id'],'indicador_codigo':f['indicador_codigo'],'nombres_originales':f['nombres_originales']} for f in pendientes],
        'sha256_catalogo':huella(ruta),
        'limite':'Unidad documentada no equivale a armonización de monedas, escalas, metodologías o composición de agregados.'}
    guardar_json(carpeta / 'auditoria_unidades.json',resultado)
    print(json.dumps({k:resultado[k] for k in ('resultado','pendientes_iniciales','resueltas','pendientes_actuales','resueltas_por_fuente')},ensure_ascii=False))
    return resultado


if __name__=='__main__':auditar()
