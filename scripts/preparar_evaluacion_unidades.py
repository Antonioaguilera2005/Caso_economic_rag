"""Fija referencias y verifica CSV exacto o valores Excel tipados, sin LLM."""

import csv
import io
import json
import struct
from contextlib import closing
from decimal import Decimal
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import openpyxl

try:
    from .base_series import conectar_lectura
    from .consulta_series import consultar_serie
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
except ImportError:
    from base_series import conectar_lectura
    from consulta_series import consultar_serie
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella

CASOS = RAIZ / "data/evaluacion_unidades_ocr.json"
CARPETA = PROCESADOS / "revision_unidades"
NS = {'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


def celdas_originales(ruta,hoja):
    with ZipFile(ruta) as z:
        libro=ET.fromstring(z.read('xl/workbook.xml'))
        relaciones=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        objetivos={r.attrib['Id']:r.attrib['Target'] for r in relaciones}
        s=next(s for s in libro.find('s:sheets',NS) if s.attrib['name']==hoja)
        destino=objetivos[s.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']]
        destino=destino.lstrip('/') if destino.startswith('/') else 'xl/'+destino
        xml=ET.fromstring(z.read(destino))
        return {c.attrib['r']:c.find('s:v',NS).text for c in xml.findall('.//s:c',NS) if c.find('s:v',NS) is not None}


def mismo_numero_excel(original, corpus):
    # El lector XLSX existente conserva el valor double de Excel con la grafía
    # decimal mínima que permite volver al mismo double. No conserva siempre la
    # grafía del literal XML: ambas representaciones se registran en el informe.
    return struct.pack('>d',float(original)) == struct.pack('>d',float(corpus))


def preparar():
    casos=json.loads(CASOS.read_text(encoding='utf-8'))['casos']
    referencias=[]
    with closing(conectar_lectura()) as c:
        for caso in casos:
            if 'consulta' in caso:
                q=caso['consulta'];r=consultar_serie(c,**q)
                referencias.append({'caso':caso['id'],'fuente_id':q['fuente_id'],'indicador_codigo':q['indicador_codigo'],'resultado':r})
    estados=json.loads((RAIZ / 'data/estado_descargas.json').read_text(encoding='utf-8'))
    comprobados=[]
    with ZipFile(RAIZ / estados['WB_WDI']['ruta_local']) as z:
        with z.open(next(n for n in z.namelist() if n.endswith('WDICSV.csv'))) as b,io.TextIOWrapper(b,encoding='utf-8-sig',newline='') as t:
            esperados={(r['resultado']['serie']['territorio_codigo'],r['indicador_codigo'],f['periodo']):f['valor']
                       for r in referencias if r['fuente_id']=='WB_WDI' for f in r['resultado']['resultados']}
            for fila in csv.DictReader(t):
                for k in [k for k in esperados if k[:2]==(fila['Country Code'],fila['Indicator Code'])]:
                    if Decimal(fila[k[2]]) != Decimal(esperados[k]):
                        raise ValueError('Valor WDI diferente del original.')
                    comprobados.append({'fuente_id':'WB_WDI','clave':k,'valor':esperados.pop(k),'verificacion':'Decimal exacto desde el CSV original'})
                if not esperados:
                    break
            if esperados:
                raise ValueError('Faltan datos WDI.')
    for ref,src,hoja in [(next(r for r in referencias if r['caso']=='D05'),'WB_INFLACION','Aggregate'),
                         (next(r for r in referencias if r['caso']=='D06'),'JST_R6','Sheet1')]:
        ruta=RAIZ / estados[src]['ruta_local']
        libro=openpyxl.load_workbook(ruta,read_only=True,data_only=True)
        try:
            if hoja not in libro.sheetnames:
                hoja=libro.sheetnames[0]
            rows=libro[hoja].iter_rows();header=next(rows)
            if src=='WB_INFLACION':
                coords={str(c.value):openpyxl.utils.get_column_letter(c.column)+'2' for c in header if str(c.value) in ['2019','2020']}
            else:
                labels={c.value:c.column for c in header};coords={}
                for row in rows:
                    if row[labels['iso']-1].value=='ESP' and str(row[labels['year']-1].value) in ['2019','2020']:
                        coords[str(row[labels['year']-1].value)]=row[labels['xrusd']-1].coordinate
            valores=celdas_originales(ruta,hoja)
            for f in ref['resultado']['resultados']:
                original=valores[coords[f['periodo']]]
                if not mismo_numero_excel(original,f['valor']):
                    raise ValueError(f'Valor tipado de Excel no coincide: {src}.')
                comprobados.append({'fuente_id':src,'hoja':hoja,'celda':coords[f['periodo']],
                    'literal_xml':original,'valor_corpus':f['valor'],
                    'igualdad_decimal_literal':Decimal(original)==Decimal(f['valor']),
                    'verificacion':'Mismo patrón binario float64; no es una comparación con tolerancia decimal'})
        finally:
            libro.close()
    datos={'sha256_casos':huella(CASOS),'consultas':referencias,'valores_contrastados_con_originales':comprobados}
    destino=CARPETA / 'referencias.json'
    if destino.exists():
        if json.loads(destino.read_text(encoding='utf-8')) != json.loads(json.dumps(datos)):
            raise ValueError('No se sustituyen referencias fijadas previamente.')
    else:
        guardar_json(destino,datos)
    print(json.dumps({'consultas':len(referencias),'valores_verificados':len(comprobados),
        'excel_con_grafia_decimal_distinta':sum(not x.get('igualdad_decimal_literal',True) for x in comprobados)},ensure_ascii=False))
    return datos


if __name__ == '__main__':
    preparar()
