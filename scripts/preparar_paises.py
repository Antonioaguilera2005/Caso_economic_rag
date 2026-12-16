"""Descarga etiquetas oficiales de países en español; excluye agregados geográficos."""

import argparse
import json
import ssl
from urllib.request import Request,urlopen

import truststore

try:
    from .construir_csv_maestro import RAIZ
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
except ImportError:
    from construir_csv_maestro import RAIZ
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella

URL='https://api.worldbank.org/v2/es/country?per_page=400&format=json'
RUTA=RAIZ / 'data/paises_es.json'
ORIGINAL=RAIZ / 'data/raw/metadatos/worldbank/paises_es.json'


def convertir(datos):
    if not isinstance(datos,list) or len(datos)!=2 or datos[0]['pages']!=1:
        raise ValueError('Respuesta incompleta o inesperada del catálogo de países.')
    paises=[];vistos=set()
    for r in datos[1]:
        if r['region']['id']=='NA':
            continue  # No convertir Europa, mundo o agrupaciones de renta en países.
        codigo,nombre,iso2=r['id'],r['name'],r['iso2Code']
        if len(codigo)!=3 or len(iso2)!=2 or not nombre or codigo in vistos:
            raise ValueError('Código o nombre duplicado o incompleto.')
        vistos.add(codigo)
        paises.append({'codigo_3':codigo,'codigo_2':iso2,'nombre_es':nombre,
                       'alias_aplicacion':['Kenia'] if codigo=='KEN' else []})
    return paises


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--descargar',action='store_true');args=p.parse_args(argv)
    if args.descargar:
        contexto=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        with urlopen(Request(URL,headers={'User-Agent':'EconomicRAG-academic-corpus/0.1'}),context=contexto,timeout=45) as r:
            cuerpo=r.read(1024*1024)
        datos=json.loads(cuerpo.decode('utf-8-sig'));convertir(datos)
        ORIGINAL.parent.mkdir(parents=True,exist_ok=True)
        temporal=ORIGINAL.with_suffix('.json.part');temporal.write_bytes(cuerpo);temporal.replace(ORIGINAL)
    datos=json.loads(ORIGINAL.read_text(encoding='utf-8-sig'))
    paises=convertir(datos)
    guardar_json(RUTA,{'fecha_adquisicion':'2026-12-15','url_origen':URL,'sha256_original':huella(ORIGINAL),
                      'uso':'Etiquetas para resolver países y territorios, no evidencia económica ni composición de agregados.',
                      'nomenclatura':'Códigos publicados por el Banco Mundial: ISO cuando están disponibles y códigos propios para algunas entradas.',
                      'nota_alias':'Kenia es un alias de la aplicación para la etiqueta original Kenya; no se atribuye esa grafía al proveedor.',
                      'paises':paises})
    print(json.dumps({'paises':len(paises),'agregados_excluidos':len(datos[1])-len(paises)},ensure_ascii=False))


if __name__=='__main__':main()
