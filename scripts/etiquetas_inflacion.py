"""Distingue el tipo de indicador de su unidad; conserva la selección física original."""
import copy
import json
from functools import lru_cache
from pathlib import Path

RAIZ=Path(__file__).resolve().parents[1]
@lru_cache(maxsize=1)
def cargar():return json.loads((RAIZ/'data/etiqueta_inflacion_revisada.json').read_text(encoding='utf-8'))

def aplicable(serie,sha):
    d=cargar()
    regla=d.get('reglas',{}).get(serie.get('indicador_codigo'))
    return bool(regla and serie.get('fuente_id')==d['fuente_id'] and sha==d['sha256_datos']
            and serie.get('frecuencia')==d['frecuencia'] and serie.get('unidad')==regla['etiqueta_original'])

def normalizar_serie(serie,sha):
    if not aplicable(serie,sha):return serie
    d=cargar();s=copy.deepcopy(serie);s['unidad']=d['unidad_interpretada']
    comp=s.setdefault('metadatos_complementarios',{})
    procedencias = d['procedencia'] if serie['indicador_codigo']=='hcpi_a' else [p for p in d['procedencia'] if p['pagina']==31]
    comp.update(unidad=d['unidad_interpretada'],tipo_medida='porcentaje',etiqueta_original=serie['unidad'],
        advertencia_interpretacion=d['metodo'],procedencia_unidad=[{**p,'url':d['documento']['url'],'sha256':d['documento']['sha256']} for p in procedencias])
    return s

def normalizar_ficha(f):
    if not aplicable(f,f.get('sha256_origen')):return f
    d=cargar();s=copy.deepcopy(f);s['unidad_original_serie']=f.get('unidad_original_serie',f['unidad']);s['unidad']=d['unidad_interpretada']
    s['metadatos_complementarios']={**s.get('metadatos_complementarios',{}),'unidad':d['unidad_interpretada'],'interpretacion_de_unidad':d['metodo']}
    return s
