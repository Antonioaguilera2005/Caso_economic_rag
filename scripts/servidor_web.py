"""Interfaz del RAG conectada directamente a la API; sin presupuesto de usuario."""

import argparse
import json
import re
import time
import uuid
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from openai import APIStatusError, APIConnectionError

try:
    from .comprobar_openai import Configuracion, cargar_configuracion
    from .construir_csv_maestro import RAIZ, PROCESADOS
    from .construir_json_maestro import guardar_json
    from .descargar_fuentes import huella
    from .llm_rag import Modelo, Registro
    from .rag_economico import Rag, renderizar
    from .contratos_rag import Redaccion
    from .errores_api import diagnosticar
except ImportError:
    from comprobar_openai import Configuracion, cargar_configuracion
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from llm_rag import Modelo, Registro
    from rag_economico import Rag, renderizar
    from contratos_rag import Redaccion
    from errores_api import diagnosticar

WEB = RAIZ / "web"
ARCHIVOS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css"),
            "/mobile.css": ("mobile.css", "text/css"), "/arquitectura": ("arquitectura.html", "text/html"), "/arquitectura.css": ("arquitectura.css", "text/css")}


def presentar_turno(turno):
    claves = ("pregunta", "estado", "respuesta", "redaccion", "evidencias", "consultas", "limites", "segundos")
    salida = {k: turno[k] for k in claves if k in turno}
    if turno.get('estado') == 'parcial' and turno.get('redaccion'):
        salida['respuesta'] = renderizar(Redaccion.model_validate(turno['redaccion']), turno.get('evidencias', []),
                                         turno.get('consultas', []), turno.get('limites', []))
    return salida


class Aplicacion:
    def __init__(self, solo_cache=False, ruta_conversaciones=None):
        self.solo_cache = solo_cache  # Modalidad de pruebas por CLI; no es una opción de la página.
        self.ruta = Path(ruta_conversaciones) if ruta_conversaciones is not None else PROCESADOS / 'conversaciones'
        self.ruta.mkdir(parents=True, exist_ok=True)
        self.sesiones = {}
        self.recuperar()

    def recuperar(self):
        for carpeta in self.ruta.glob('web_*'):
            sid = carpeta.name.removeprefix('web_')
            if not carpeta.is_dir() or not re.fullmatch('[a-f0-9]{32}', sid):
                continue
            archivos = sorted((p for p in carpeta.glob('*.json') if p.stem.isdigit()), key=lambda p: int(p.stem))
            meta = carpeta / 'chat.json'
            if not archivos and not meta.exists():
                continue
            try:
                datos = json.loads(meta.read_text(encoding='utf-8')) if meta.exists() else {}
                turnos = [json.loads(p.read_text(encoding='utf-8')) for p in archivos]
                if not isinstance(datos, dict) or not isinstance(datos.get('solicitudes', {}), dict):
                    raise ValueError('Metadatos incompletos')
                if any(not isinstance(t, dict) or not isinstance(t.get('pregunta'), str) or not isinstance(t.get('respuesta'), str) for t in turnos):
                    raise ValueError('Registro incompleto')
                solicitudes = datos.get('solicitudes', {})
                for archivo, turno in zip(archivos, turnos):
                    if turno.get('solicitud_web'):
                        solicitudes[turno['solicitud_web']] = {'pregunta': turno['pregunta'], 'estado': 'completada',
                            'archivo': archivo.name, 'resultado': presentar_turno(turno)}
                fecha = datetime.fromtimestamp(carpeta.stat().st_mtime, timezone.utc).isoformat()
                self.sesiones[sid] = {'sesion': carpeta.name, 'autorizar_api': not self.solo_cache, 'turnos': turnos,
                    'registro_api': datos.get('registro_api', carpeta.name+'_continuacion'),
                    'solicitudes': solicitudes, 'titulo': datos.get('titulo') or (turnos[0]['pregunta'][:80] if turnos else 'Nueva conversación'),
                    'creada': datos.get('creada') or (turnos[0].get('fecha_utc', fecha) if turnos else fecha),
                    'actualizada': datos.get('actualizada') or (turnos[-1].get('fecha_utc', fecha) if turnos else fecha),
                    'coste_o_reserva_usd': datos.get('coste_o_reserva_usd', turnos[-1].get('presupuesto', {}).get('coste_o_reserva_usd', '0') if turnos else '0'),
                    'siguiente_turno': max((int(p.stem) for p in archivos), default=0)+1}
            except (ValueError, KeyError, TypeError, OSError):
                # No se sobrescribe ni continúa un chat cuyo historial no se pudo leer completo.
                self.sesiones[sid] = {'sesion': carpeta.name, 'titulo': 'Chat pendiente de revisión', 'turnos': [],
                    'creada': '', 'actualizada': '', 'error_historial': True}

    def persistir(self, sid):
        s = self.sesiones[sid]
        carpeta = self.ruta / s['sesion']
        carpeta.mkdir(parents=True, exist_ok=True)
        meta = {k: s[k] for k in ('titulo', 'creada', 'actualizada', 'coste_o_reserva_usd', 'registro_api')}
        meta['solicitudes'] = {k: {a: b for a, b in v.items() if a != 'resultado'} for k, v in s['solicitudes'].items()}
        guardar_json(carpeta / 'chat.json', meta)

    def listar(self):
        return {'conversaciones': sorted([{'id': sid, 'titulo': s['titulo'], 'creada': s['creada'],
            'temas_busqueda': ' '.join(t['pregunta'] for t in s['turnos']),
            'actualizada': s['actualizada'], 'turnos': len(s['turnos']), 'error_historial': s.get('error_historial', False)}
            for sid, s in self.sesiones.items()], key=lambda s: s['actualizada'], reverse=True)}

    def detalle(self, sid):
        s = self.obtener(sid)
        pendientes = [v['pregunta'] for v in s['solicitudes'].values() if v.get('estado') in {'iniciada', 'error'}]
        return {'id': sid, 'titulo': s['titulo'], 'turnos': [presentar_turno(t) for t in s['turnos']], 'pendientes': pendientes}

    def configuracion(self):
        return {"aplicacion": "memoria-economica", "conexion": "api_directa" if not self.solo_cache else "cache_de_pruebas",
                "alcance": "Historia económica desde 1900; cobertura según fuente"}

    def crear(self, datos):
        sid = uuid.uuid4().hex
        fecha = datetime.now(timezone.utc).isoformat()
        self.sesiones[sid] = {"sesion": "web_"+sid, "autorizar_api": not self.solo_cache,
                              'registro_api': 'web_'+sid,
                              "coste_o_reserva_usd": "0", "turnos": [], "solicitudes": {},
                              'titulo': 'Nueva conversación', 'creada': fecha, 'actualizada': fecha, 'siguiente_turno': 1}
        self.persistir(sid)
        return {"id": sid}

    def obtener(self, sid):
        if not isinstance(sid, str) or sid not in self.sesiones:
            raise ValueError("La sesión no está disponible. Inicia una nueva conversación.")
        if self.sesiones[sid].get('error_historial'):
            raise ValueError('No se pudo leer completo este historial. Sus archivos se conservan; inicia otro chat mientras se revisa.')
        return self.sesiones[sid]

    def preguntar(self, datos):
        s = self.obtener(datos.get("sesion"))
        pregunta, identificador = datos.get("pregunta"), datos.get("solicitud")
        if not isinstance(pregunta, str) or not pregunta.strip() or len(pregunta) > 4000:
            raise ValueError("Escribe una pregunta de hasta 4.000 caracteres.")
        if not isinstance(identificador, str) or not 1 <= len(identificador) <= 64:
            raise ValueError("La solicitud necesita un identificador válido.")
        if identificador in s["solicitudes"]:
            previa = s["solicitudes"][identificador]
            if previa["pregunta"] != pregunta:
                raise ValueError("No se reutiliza el identificador de otra pregunta.")
            if "resultado" in previa:
                return previa["resultado"]
            raise ValueError("La solicitud anterior no se confirmó. Se conserva su estado; revisa el consumo antes de repetirla.")
        s["solicitudes"][identificador] = {"pregunta": pregunta, "estado": "iniciada"}
        if not s['turnos']:
            s['titulo'] = ' '.join(pregunta.split())[:80]
        s['actualizada'] = datetime.now(timezone.utc).isoformat()
        self.persistir(datos['sesion'])
        config = cargar_configuracion() if s["autorizar_api"] else Configuracion(clave="")
        historial = [{"pregunta": t["pregunta"], "respuesta": presentar_turno(t)["respuesta"][:1800]} for t in s["turnos"][-4:]]
        inicio = time.perf_counter()
        with closing(Registro(s['registro_api'], config.modelo_chat, None)) as registro:
            try:
                with closing(Rag(Modelo(config, registro, s["autorizar_api"]))) as rag:
                    resultado = rag.preguntar(pregunta, historial)
            finally:
                s["coste_o_reserva_usd"] = registro.resumen()["coste_o_reserva_usd"]
                if 'resultado' not in s['solicitudes'][identificador]:
                    s['solicitudes'][identificador]['estado'] = 'error'
                self.persistir(datos['sesion'])
        resultado["segundos"] = round(time.perf_counter()-inicio, 2)
        resultado["fecha_utc"] = datetime.now(timezone.utc).isoformat()
        control = PROCESADOS / "control_indice_semantico.json"
        resultado["version_sistema"] = {"sha256_control_indice": huella(control),
            "sha256_rag": huella(RAIZ / "scripts/rag_economico.py"),
            "sha256_prompt_interpretar": huella(RAIZ / "prompts/interpretar.txt"),
            "sha256_prompt_responder": huella(RAIZ / "prompts/responder.txt"),
            "sha256_prompt_seleccionar": huella(RAIZ / "prompts/seleccionar_evidencias.txt"),
            "sha256_prompt_interpretar_premisas": huella(RAIZ / "prompts/interpretar_premisas.txt"),
            "sha256_prompt_responder_premisas": huella(RAIZ / "prompts/responder_premisas.txt")}
        # Se conserva la primera respuesta completa, incluidas consultas y evidencias.
        carpeta = self.ruta / s["sesion"]
        carpeta.mkdir(parents=True, exist_ok=True)
        archivo = f"{s['siguiente_turno']:03d}.json"
        if (carpeta / archivo).exists():
            raise RuntimeError('Ya existe ese turno; se conserva el historial sin sobrescribirlo.')
        resultado['solicitud_web'] = identificador
        guardar_json(carpeta / archivo, resultado)
        s['siguiente_turno'] += 1
        s["turnos"].append(resultado)
        publica = presentar_turno(resultado)
        s["solicitudes"][identificador].update(estado="completada", resultado=publica, archivo=archivo)
        s['actualizada'] = resultado['fecha_utc']
        self.persistir(datos['sesion'])
        return publica

    def exportar(self, sid, formato):
        s = self.obtener(sid)
        if formato == "json":
            datos = {k: s[k] for k in ("sesion", 'registro_api', "coste_o_reserva_usd", "turnos")}
            datos['alcance_coste'] = 'Registro API actual; cada turno conserva el consumo y la sesión originales. Los registros anteriores no se reinician.'
            return json.dumps(datos, ensure_ascii=False, indent=2).encode(), "application/json"
        bloques = ["# La memoria económica", "Conversación completa con evidencias y límites al principio. Los registros originales se conservan en la exportación JSON."]
        for n, turno in enumerate(s["turnos"], 1):
            bloques.extend([f"## Pregunta {n}", turno["pregunta"], f"Estado: {turno['estado']}", presentar_turno(turno)["respuesta"]])
        return ("\n\n".join(bloques)+"\n").encode(), "text/markdown"


def controlador(aplicacion):
    class Controlador(BaseHTTPRequestHandler):
        def responder(self, estado, cuerpo, tipo="application/json", nombre=None):
            if isinstance(cuerpo, dict):
                cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode()
            self.send_response(estado)
            self.send_header("Content-Type", tipo+"; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            if nombre:
                self.send_header("Content-Disposition", f'attachment; filename="{nombre}"')
            self.end_headers()
            try:
                self.wfile.write(cuerpo)
            except (BrokenPipeError, ConnectionResetError):
                pass  # La respuesta ya está archivada; el identificador evita repetirla.

        def origen_valido(self):
            esperados = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
            origen = self.headers.get("Origin")
            return self.headers.get("Host") in esperados and (not origen or urlparse(origen).netloc in esperados)

        def do_GET(self):
            if not self.origen_valido():
                return self.responder(403, {"error": "Origen no permitido."})
            ruta = urlparse(self.path)
            if ruta.path in ARCHIVOS:
                archivo, tipo = ARCHIVOS[ruta.path]
                return self.responder(200, (WEB / archivo).read_bytes(), tipo)
            if ruta.path == "/api/config":
                return self.responder(200, aplicacion.configuracion())
            if ruta.path == '/api/conversaciones':
                return self.responder(200, aplicacion.listar())
            if ruta.path == '/api/conversacion':
                try:
                    sid = parse_qs(ruta.query).get('sesion', [''])[0]
                    return self.responder(200, aplicacion.detalle(sid))
                except ValueError as error:
                    return self.responder(400, {'error': str(error)})
            if ruta.path == "/api/exportar":
                try:
                    q = parse_qs(ruta.query)
                    formato = q.get("formato", ["json"])[0]
                    if formato not in {"json", "md"}:
                        raise ValueError("Formato de exportación desconocido.")
                    cuerpo, tipo = aplicacion.exportar(q.get("sesion", [""])[0], formato)
                    return self.responder(200, cuerpo, tipo, "memoria-economica."+formato)
                except ValueError as error:
                    return self.responder(400, {"error": str(error)})
            self.responder(404, {"error": "Ruta no disponible."})

        def do_POST(self):
            if not self.origen_valido():
                return self.responder(403, {"error": "Origen no permitido."})
            datos = {}
            def fallo(mensaje, estado=400, tipo="error_ejecucion"):
                self.responder(estado, {"error": mensaje, "tipo": tipo})
            try:
                longitud = int(self.headers.get("Content-Length", "0"))
                if not 0 < longitud <= 16384:
                    raise ValueError("Solicitud vacía o demasiado grande.")
                datos = json.loads(self.rfile.read(longitud))
                if not isinstance(datos, dict):
                    raise ValueError("Se esperaba un objeto de solicitud.")
                accion = {"/api/sesion": aplicacion.crear, "/api/preguntar": aplicacion.preguntar}.get(self.path)
                if accion is None:
                    return self.responder(404, {"error": "Ruta no disponible."})
                self.responder(200, accion(datos))
            except (ValueError, RuntimeError) as error:
                fallo(str(error))
            except APIStatusError as error:
                info = diagnosticar(error)
                carpeta = PROCESADOS / "alertas_api"
                carpeta.mkdir(parents=True, exist_ok=True)
                guardar_json(carpeta / (uuid.uuid4().hex+".json"), {"fecha_utc": datetime.now(timezone.utc).isoformat(), **info})
                fallo(info["error"], info["http"], info["tipo"])
            except APIConnectionError:
                fallo("No se pudo confirmar la solicitud al proveedor. No se repite automáticamente; revisa el consumo antes de continuar.", 502)
            except Exception as error:
                print("Error de ejecución:", type(error).__name__, flush=True)
                fallo("No se pudo completar la consulta. Se conserva el estado de las solicitudes; revisa el registro antes de repetir.", 500)

        def log_message(self, formato, *args):
            # No se registran preguntas, parámetros de exportación ni credenciales.
            print(self.command, urlparse(self.path).path, flush=True)

    return Controlador


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--puerto", type=int, default=8080)
    p.add_argument("--permitir-api", action="store_true", help=argparse.SUPPRESS)  # Compatible con el comando anterior.
    p.add_argument("--solo-cache", action="store_true", help="Modalidad de pruebas sin llamadas nuevas; por defecto se utiliza la API directamente.")
    args = p.parse_args(argv)
    if not 1024 <= args.puerto <= 65535:
        p.error("El puerto debe estar entre 1024 y 65535.")
    app = Aplicacion(solo_cache=args.solo_cache)
    with HTTPServer(("127.0.0.1", args.puerto), controlador(app)) as servidor:
        print(f"La memoria económica: http://127.0.0.1:{args.puerto} — Ctrl+C para terminar.", flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
