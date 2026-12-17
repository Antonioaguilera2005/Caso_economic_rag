"""Recupera cada aspecto por separado; las reformulaciones nunca son evidencia."""
import re
import unicodedata
import json

def normalizar(s):return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c)).split())

def fuentes_por_tema(pregunta,fuentes):
    """Dos etiquetas coincidentes priorizan una fuente; no acreditan su contenido."""
    t=normalizar(pregunta)
    alias={'cee':['comunidad economica europea','eec'],'uem':['union economica y monetaria','economic and monetary union']}
    stem=lambda x: re.sub(r's\b','',x)
    resultados=[]
    for f in fuentes:
        coincidencias=0
        for tema in set(normalizar(x) for x in f.get('temas',[])):
            alternativas=[tema,*alias.get(tema,[])]
            if any(re.search(r'(?<!\w)'+re.escape(stem(a))+r'(?!\w)',stem(t)) for a in alternativas):coincidencias+=1
        if coincidencias>=2:resultados.append((coincidencias,f['fuente_id']))
    return [fid for _,fid in sorted(resultados,key=lambda x:(-x[0],x[1]))[:3]]

def paquete_seleccion(candidatos,documentos,max_tokens=18000):
    try:from .contexto_rag import medir_tokens
    except ImportError:from contexto_rag import medir_tokens
    try:from .geografia_pasajes import mencionados
    except ImportError:from geografia_pasajes import mencionados
    paquete=[];mapa={}
    for r in candidatos:
        d=documentos[r['documento_id']]
        if d['tipo']!='documental':continue
        alias=f'D{len(paquete)+1:03d}'
        dato={'documento_id':alias,'titulo':d['titulo'],'texto':d['texto'],'paises_mencionados':sorted(mencionados(d['texto'])),
              'fuentes':[{'fuente_id':v['fuente_id'],'ubicacion':v.get('ubicacion_inicial',v.get('ubicacion',''))} for v in d['referencias']]}
        propuesto=[*paquete,dato]
        if medir_tokens(propuesto)<=max_tokens and len(json.dumps(propuesto,ensure_ascii=False).encode())<=160000:
            paquete.append(dato);mapa[alias]=d['documento_id']
    return paquete,mapa

def validar_seleccion(ids,paquete):
    permitidos={d['documento_id'] for d in paquete}
    if len(ids)!=len(set(ids)) or set(ids)-permitidos:raise ValueError('La selección repite o inventa documentos.')
    return [{'documento_id':did} for did in ids]

def consultas_validas(pregunta, consultas):
    vistas={" ".join(pregunta.casefold().split())};salida=[]
    for consulta in consultas:
        if not isinstance(consulta,str):continue
        texto=" ".join(consulta.split())
        if not 4<=len(texto)<=400:continue
        clave=texto.casefold()
        if clave in vistas:continue
        vistas.add(clave);salida.append(texto)
        if len(salida)==4:break
    return salida

def intercalar_aspectos(original, grupos, maximo=48):
    """Reserva posiciones a cada aspecto antes de completar por sus rankings.

    No fusiona textos ni atribuye hechos a una consulta. Cada documento conserva
    su ID y su propia procedencia. La selección final sigue sujeta al tokenizador.
    """
    elegidos=[];vistos=set()
    listas=[original,*grupos]
    for posicion in range(max((len(g) for g in listas),default=0)):
        for grupo in listas:
            if posicion>=len(grupo):continue
            r=grupo[posicion];did=r['documento_id']
            if did in vistos:continue
            vistos.add(did);elegidos.append(r)
            if len(elegidos)>=maximo:return elegidos
    return elegidos
