"""Vías de catálogo para conceptos macroeconómicos; no contiene respuestas."""
import re
import unicodedata

def normalizar(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))

def candidatas_conceptuales(pregunta,fichas):
    t=normalizar(pregunta);codigos=[]
    if re.search(r'\b(inflacion|inflation|ipc)\b',t):codigos+=['hcpi_a','FP.CPI.TOTL.ZG']
    if re.search(r'\b(desempleo|paro|unemployment)\b',t):codigos+=['SL.UEM.TOTL.ZS','une_rt_a','unemp']
    if re.search(r'\b(deuda|debt)\b',t):codigos+=['GD','debtgdp','GC.DOD.TOTL.GD.ZS']
    if re.search(r'\b(exportacion|exportaciones|exports)\b',t):
        codigos+=['TX.VAL.MRCH.CD.WT','TX.QTY.MRCH.XD.WD'] if re.search(r'mercancias|merchandise',t) else ['NE.EXP.GNFS.CD','NE.EXP.GNFS.KD','TX.VAL.MRCH.CD.WT','NE.EXP.GNFS.ZS']
    if re.search(r'\b(comercio|trade)\b',t):codigos+=['NE.TRD.GNFS.ZS']
    if re.search(r'\b(pib|gdp)\b',t) and not re.search(r'\b(deuda|debt|deficit|deflactor)\b',t):
        if re.search(r'habitante|capita',t):codigos+=['gdppc','NY.GDP.PCAP.KD','NY.GDP.PCAP.CD','NY.GDP.PCAP.PP.KD']
        else:codigos+=['NY.GDP.MKTP.KD.ZG','NY.GDP.MKTP.KD','NY.GDP.MKTP.CN','NY.GDP.MKTP.CD','PIB_REAL_TOTAL_DERIVADO']
    posiciones={c:i for i,c in enumerate(dict.fromkeys(codigos))}
    candidatos=[f for f in fichas if f['indicador_codigo'] in posiciones and f['frecuencia']=='A']
    return sorted(candidatos,key=lambda f:(posiciones[f['indicador_codigo']],f['fuente_id'],f['ficha_id']))

def evolucion_por_habitante(pregunta):
    t=normalizar(pregunta)
    return bool(re.search(r'\b(pib|gdp)\b',t) and re.search(r'habitante|capita',t)
                and re.search(r'evoluc|desde|creci|cambi|cayeron|aument|compar',t)
                and not re.search(r'nominal|corriente|dolares|moneda|banco mundial|world bank|wdi|jst|eurostat',t))
