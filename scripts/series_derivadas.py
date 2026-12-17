"""Operaciones económicas predefinidas por código, con entradas y fórmulas trazables."""
import copy
from decimal import Decimal,localcontext,ROUND_HALF_UP

try:
    from .consulta_series import consultar_serie,ErrorConsulta
    from .texto_series import renderizar_resultado,firma_comparabilidad
except ImportError:
    from consulta_series import consultar_serie,ErrorConsulta
    from texto_series import renderizar_resultado,firma_comparabilidad

ID_PIB='derivada:MPD_2023:PIB_REAL_TOTAL'

def ficha_pib_mpd(fichas):
    por_codigo={f['indicador_codigo']:f for f in fichas if f['fuente_id']=='MPD_2023'}
    if not {'gdppc','pop'}<=por_codigo.keys():return None
    pc,pop=por_codigo['gdppc'],por_codigo['pop']
    if pc['unidad']!='dólares internacionales de 2011 por habitante' or pc['anio_base']!='2011' or pop['unidad']!='miles de personas':return None
    compartidos={t['codigo'] for t in pop['territorios']}
    f=copy.deepcopy(pc)
    f.update(ficha_id=ID_PIB,indicador_codigo='PIB_REAL_TOTAL_DERIVADO',
        nombres_originales=[],nombre_aplicacion='PIB real total derivado de Maddison: PIB por habitante × población',
        unidad='miles de dólares internacionales de 2011',unidad_original_serie='',operacion_derivada='pib_real_mpd',
        cobertura={'tipo':'calculable_con_entradas','registros_materializados':0,'anio_min':max(pc['cobertura']['anio_min'],pop['cobertura']['anio_min']),'anio_max':min(pc['cobertura']['anio_max'],pop['cobertura']['anio_max'])},
        territorios=[t for t in pc['territorios'] if t['codigo'] in compartidos],filtros_a_concretar=['territorio'],
        fichas_entrada=[pc,pop],metadatos_complementarios={'tipo_medida':'nivel_real_derivado','es_derivada':True,
            'formula_derivacion':'PIB por habitante en dólares internacionales de 2011 × población en miles de personas',
            'advertencia_interpretacion':'Cálculo de la aplicación con dos series de MPD, no una observación publicada de PIB total. No mezcla fuentes ni rellena años ausentes.'})
    return f

def consultar_pib_mpd(conexion,desde,hasta,territorio):
    pc=consultar_serie(conexion,'MPD_2023','gdppc',desde,hasta,**territorio)
    pop=consultar_serie(conexion,'MPD_2023','pop',desde,hasta,**territorio)
    if pc['serie']['unidad']!='dólares internacionales de 2011 por habitante' or pc['serie']['anio_base']!='2011' or pop['serie']['unidad']!='miles de personas':
        raise ErrorConsulta('Las unidades o la base de las entradas no permiten la derivación documentada.')
    if pc['serie']['territorio_codigo']!=pop['serie']['territorio_codigo'] or pc['serie']['frecuencia']!='A' or pop['serie']['frecuencia']!='A':
        raise ErrorConsulta('Las entradas no corresponden al mismo territorio y frecuencia anual.')
    r=copy.deepcopy(pc);r['es_derivada']=True;r['entradas_derivacion']=[pc,pop]
    s=r['serie'];s.update(indicador_codigo='PIB_REAL_TOTAL_DERIVADO',indicador_nombre='PIB real total derivado: PIB por habitante × población',
        unidad='miles de dólares internacionales de 2011',serie_id=None,
        metadatos_complementarios={'tipo_medida':'nivel_real_derivado','es_derivada':True,
            'advertencia_interpretacion':'Cálculo de la aplicación con series de PIB por habitante y población de MPD; no es una serie de PIB total publicada separadamente.'})
    poblacion={x['periodo']:x for x in pop['resultados']}
    r['consultas']=[*pc['consultas'],*pop['consultas']]
    r['advertencias']=list(dict.fromkeys([*pc['advertencias'],*pop['advertencias'],s['metadatos_complementarios']['advertencia_interpretacion']]))
    trazas=[]
    for fila in r['resultados']:
        entrada=next(x for x in pc['resultados'] if x['periodo']==fila['periodo'])
        otra=poblacion.get(fila['periodo'])
        fila.update(indicador_codigo=s['indicador_codigo'],indicador_nombre=s['indicador_nombre'],unidad=s['unidad'],valor='',valor_original='',
            registros_entrada=[entrada['registro_id'],otra['registro_id'] if otra else ''])
        if not otra or entrada['estado_resultado']!='disponible' or otra['estado_resultado']!='disponible':
            fila.update(estado_resultado='dato_ausente',registro_id='');continue
        x,y=Decimal(entrada['valor']),Decimal(otra['valor'])
        if x<0 or y<0:raise ErrorConsulta('Entradas negativas no admisibles para esta reconstrucción de PIB.')
        with localcontext() as contexto:
            contexto.prec=max(60,len(x.as_tuple().digits)+len(y.as_tuple().digits)+4)
            fila['valor']=str(x*y)
        fila['registro_id']='calculo:'+entrada['registro_id']+'*'+otra['registro_id']
        trazas.append(f"{fila['periodo']}: PIB por habitante {entrada['valor']} [{entrada['registro_id']}] × población {otra['valor']} miles [{otra['registro_id']}] = {fila['valor']} miles de dólares internacionales de 2011.")
    r['texto_evidencia']=('CÁLCULO REPRODUCIBLE DE LA APLICACIÓN; NO ES UNA OBSERVACIÓN PUBLICADA DE PIB TOTAL.\n'
        'Fórmula: PIB por habitante × población en miles; misma fuente, país y periodo. No se imputan ausencias.\n'
        +renderizar_resultado(r).replace('Unidad publicada:','Unidad del cálculo:')+'\nEntradas y procedencia por periodo:\n'+'\n'.join(trazas))
    return r

def crecimiento_medio(resultado):
    """Media aritmética de variaciones anuales y CAGR; nunca promedio de niveles."""
    s=resultado['serie'];filas=resultado['resultados']
    es_nivel_real=(resultado.get('es_derivada') or (s.get('fuente_id')=='WB_WDI' and s.get('indicador_codigo')=='NY.GDP.MKTP.KD'))
    if not es_nivel_real or s.get('frecuencia')!='A' or len(filas)<2 or any(f['estado_resultado']!='disponible' for f in filas):return None
    if len({firma_comparabilidad(f) for f in filas})!=1:return None
    anios=[int(f['periodo']) for f in filas]
    if anios!=list(range(anios[0],anios[-1]+1)):return None
    valores=[Decimal(f['valor']) for f in filas]
    if any(v<=0 for v in valores):return None
    with localcontext() as c:
        c.prec=60;n=Decimal(len(valores)-1)
        tasas=[(b/a-1)*100 for a,b in zip(valores,valores[1:])]
        media=(sum(tasas)/n).quantize(Decimal('.000000000001'),rounding=ROUND_HALF_UP)
        cagr=(((valores[-1]/valores[0]).ln()/n).exp()-1)*100
        cagr=cagr.quantize(Decimal('.000000000001'),rounding=ROUND_HALF_UP)
    return {'desde':filas[0]['periodo'],'hasta':filas[-1]['periodo'],'numero_variaciones_anuales':int(n),
        'media_aritmetica_tasas_anuales_pct':str(media),'tasa_compuesta_anual_cagr_pct':str(cagr),
        'formula_media':'media de (valor[t] / valor[t-1] - 1) * 100 para los intervalos anuales entre los extremos',
        'formula_cagr':'((valor_final / valor_inicial) ** (1 / numero_intervalos_anuales) - 1) * 100',
        'precision':'12 decimales, ROUND_HALF_UP; cálculo Decimal con 60 dígitos internos',
        'referencias':list(dict.fromkeys(ref for f in filas for ref in f.get('registros_entrada',[f['registro_id']]) if ref)),
        'advertencia':'La media aritmética y el crecimiento anual compuesto son medidas distintas. No se extrapola ni se atribuye causalidad.'}
