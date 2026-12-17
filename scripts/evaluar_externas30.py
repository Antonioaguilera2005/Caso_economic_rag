"""Conserva cada primera respuesta y sus fuentes. La puntuación semántica es posterior."""
import argparse
import json
import time
from collections import Counter
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from openai import APIStatusError, APIConnectionError
try:
    from .comprobar_openai import Configuracion,cargar_configuracion
    from .contratos_rag import Redaccion
    from .descargar_fuentes import huella
    from .evaluar_unidades_territoriales import codigo as codigo_rag
    from .llm_rag import Modelo,Registro
    from .rag_economico import Rag,validar_redaccion
    from .errores_api import diagnosticar
except ImportError:
    from comprobar_openai import Configuracion,cargar_configuracion
    from contratos_rag import Redaccion
    from descargar_fuentes import huella
    from evaluar_unidades_territoriales import codigo as codigo_rag
    from llm_rag import Modelo,Registro
    from rag_economico import Rag,validar_redaccion
    from errores_api import diagnosticar

RAIZ=Path(__file__).resolve().parents[1]
CASOS=RAIZ/"data/evaluacion_externas30.json"
CARPETA=RAIZ/"data/processed/externas30"

def guardar(ruta,objeto):
    ruta.write_text(json.dumps(objeto,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def clasificar_error(error):
    if isinstance(error,APIStatusError):return diagnosticar(error)["tipo"]
    cuerpo=getattr(error,"body",{}) or {}
    if isinstance(cuerpo,dict) and isinstance(cuerpo.get("error"),dict):cuerpo=cuerpo["error"]
    codigo=cuerpo.get("code") if isinstance(cuerpo,dict) else None
    if codigo=="insufficient_quota":return "saldo_o_cuota_insuficiente"
    if isinstance(error,APIStatusError):return "limite_temporal" if error.status_code==429 else "error_proveedor"
    return "conexion_sin_confirmar" if isinstance(error,APIConnectionError) else "error_ejecucion"

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--pasada",required=True)
    p.add_argument("--ejecutar-api",action="store_true");p.add_argument("--casos")
    p.add_argument("--archivo-casos",type=Path,default=CASOS)
    args=p.parse_args(argv)
    if not args.pasada.replace("_","").isalnum():p.error("Nombre de pasada inválido.")
    archivo_casos=args.archivo_casos.resolve()
    if not archivo_casos.is_relative_to((RAIZ/'data').resolve()):p.error('El conjunto de casos debe estar en data/.')
    casos=json.loads(archivo_casos.read_text(encoding="utf-8"))["casos"]
    if args.casos:
        ids=set(args.casos.split(","));casos=[c for c in casos if c["id"] in ids]
        if len(casos)!=len(ids):p.error("Caso desconocido.")
    carpeta=CARPETA/args.pasada;carpeta.mkdir(parents=True,exist_ok=True)
    codigo={**codigo_rag(),**{p:huella(RAIZ/p) for p in ("scripts/evaluar_externas30.py","scripts/seleccion_datos.py","scripts/series_derivadas.py","scripts/etiquetas_inflacion.py","scripts/errores_api.py","scripts/catalogo_conceptos.py","scripts/recuperacion_aspectos.py","scripts/comparar_consultas.py","scripts/embeddings_piloto.py","scripts/vectores_completos.py","scripts/ampliar_fuentes_documentales.py","prompts/seleccionar_evidencias.txt","prompts/interpretar_premisas.txt","prompts/responder_premisas.txt","data/fuentes_seleccionadas.json","data/ampliacion_fuentes.json","data/etiqueta_inflacion_revisada.json","data/alias_territorios.json")}}
    control={"codigo":codigo,"archivo_casos":archivo_casos.relative_to(RAIZ).as_posix(),"sha256_casos":huella(archivo_casos),"casos":[c["id"] for c in casos],"fecha":"2026-12-17",
             "contaminacion": "El adjunto no entra en las evidencias del modelo; solo se utiliza el texto de cada pregunta."}
    preparacion=carpeta/"preparacion.json"
    if preparacion.exists() and json.loads(preparacion.read_text(encoding="utf-8"))!=control:
        raise ValueError("Cambió una entrada de esta pasada; conservarla y usar un nombre nuevo.")
    guardar(preparacion,control)
    config=cargar_configuracion() if args.ejecutar_api else Configuracion(clave="")
    metricas=[];sesion="externas30_"+args.pasada+"_2026_12_17"
    # Límite técnico del evaluador muy superior al lote previsto; no es un
    # presupuesto pedido al usuario ni una barrera de la interfaz.
    with closing(Registro(sesion,config.modelo_chat,Decimal("10000"))) as registro,closing(Rag(Modelo(config,registro,args.ejecutar_api))) as rag:
        for caso in casos:
            destino=carpeta/(caso["id"]+".json")
            if destino.exists():
                metricas.append(json.loads(destino.read_text(encoding="utf-8"))["metrica"]);continue
            print("Evaluando",caso["id"],flush=True);inicio=time.perf_counter()
            try:r=rag.preguntar(caso["pregunta"])
            except Exception as error:
                incidencia={"caso":caso["id"],"tipo":clasificar_error(error),"http":getattr(error,"status_code",None),
                            "clase":type(error).__name__,"detalle_local":str(error) if not isinstance(error,(APIStatusError,APIConnectionError)) else "Ver código de error del proveedor; no se registra su cuerpo.",
                            "diagnostico_api":diagnosticar(error) if isinstance(error,APIStatusError) else None,
                            "causa_conexion":type(error.__cause__).__name__ if isinstance(error,APIConnectionError) and error.__cause__ else None,
                            "consumo":registro.resumen(),"nota":"Error de ejecución; no se puntúa como abstención económica."}
                guardar(carpeta/"incidencia.json",incidencia);print(json.dumps(incidencia,ensure_ascii=False),flush=True);return 2
            try:
                validar_redaccion(Redaccion.model_validate(r["redaccion"]),r["evidencias"],r["interpretacion"]["ruta"] in {"numerica","mixta"})
                citas_validas=True
            except ValueError:citas_validas=False
            m={"id":caso["id"],"estado":r["estado"],"citas_y_cifras_validas":citas_validas,"consultas":len(r["consultas"]),
               "segundos":round(time.perf_counter()-inicio,2),"requiere_puntuacion_semantica":True}
            guardar(destino,{"caso":caso,"codigo":codigo,"resultado":r,"metrica":m})
            (carpeta/(caso["id"]+".md")).write_text(r["respuesta"]+"\n",encoding="utf-8")
            metricas.append(m)
            guardar(carpeta/"resumen.json",{"codigo":codigo,"casos":metricas,"estados":dict(Counter(m["estado"] for m in metricas)),
                    "completados":len(metricas),"sesion":registro.resumen(),"limite":"Las comprobaciones literales no puntúan significado ni pertinencia."})
            print(json.dumps(m,ensure_ascii=False),flush=True)
    return 0

if __name__=="__main__":raise SystemExit(main())
