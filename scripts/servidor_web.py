"""Interfaz local del RAG; la clave permanece en el servidor y cada sesión tiene límite."""

import argparse
import json
import time
import uuid
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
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
    from .rag_economico import Rag
except ImportError:
    from comprobar_openai import Configuracion, cargar_configuracion
    from construir_csv_maestro import RAIZ, PROCESADOS
    from construir_json_maestro import guardar_json
    from descargar_fuentes import huella
    from llm_rag import Modelo, Registro
    from rag_economico import Rag

WEB = RAIZ / "web"
ARCHIVOS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css"),
            "/mobile.css": ("mobile.css", "text/css"), "/arquitectura": ("arquitectura.html", "text/html"), "/arquitectura.css": ("arquitectura.css", "text/css")}


class Aplicacion:
    def __init__(self, permitir_api=False, presupuesto_maximo=Decimal("1.00")):
        if not presupuesto_maximo.is_finite() or not 0 < presupuesto_maximo <= 10:
            raise ValueError("El presupuesto máximo debe estar entre cero y diez USD.")
        self.permitir_api, self.presupuesto_maximo = permitir_api, presupuesto_maximo
        self.sesiones = {}

    def configuracion(self):
        return {"aplicacion": "memoria-economica", "permite_api": self.permitir_api,
                "presupuesto_maximo_usd": str(self.presupuesto_maximo), "alcance": "Historia económica desde 1900; cobertura según fuente"}

    def crear(self, datos):
        api = datos.get("autorizar_api", False)
        if type(api) is not bool or (api and not self.permitir_api):
            raise ValueError("El servidor no permite consumo de API en esta sesión.")
        try:
            limite = Decimal(str(datos.get("presupuesto_usd", "0.50")))
        except InvalidOperation:
            raise ValueError("Presupuesto inválido.") from None
        if not limite.is_finite() or not 0 < limite <= self.presupuesto_maximo:
            raise ValueError("El presupuesto supera el máximo permitido o no es positivo.")
        if len(self.sesiones) >= 50:
            raise ValueError("Se ha alcanzado el límite de sesiones del servidor; exporta tu conversación antes de reiniciarlo.")
        sid = uuid.uuid4().hex
        self.sesiones[sid] = {"sesion": "web_"+sid, "autorizar_api": api, "presupuesto_usd": str(limite),
                              "coste_o_reserva_usd": "0", "turnos": [], "solicitudes": {}}
        return {"id": sid, "autorizar_api": api, "presupuesto_usd": str(limite), "coste_o_reserva_usd": "0"}

    def obtener(self, sid):
        if not isinstance(sid, str) or sid not in self.sesiones:
            raise ValueError("La sesión no está disponible. Inicia una nueva conversación.")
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
        config = cargar_configuracion() if s["autorizar_api"] else Configuracion(clave="")
        historial = [{"pregunta": t["pregunta"], "respuesta": t["respuesta"][:1800]} for t in s["turnos"][-4:]]
        inicio = time.perf_counter()
        with closing(Registro(s["sesion"], config.modelo_chat, Decimal(s["presupuesto_usd"]))) as registro:
            try:
                with closing(Rag(Modelo(config, registro, s["autorizar_api"]))) as rag:
                    resultado = rag.preguntar(pregunta, historial)
            finally:
                s["coste_o_reserva_usd"] = registro.resumen()["coste_o_reserva_usd"]
        resultado["segundos"] = round(time.perf_counter()-inicio, 2)
        resultado["fecha_utc"] = datetime.now(timezone.utc).isoformat()
        control = PROCESADOS / "control_indice_semantico.json"
        resultado["version_sistema"] = {"sha256_control_indice": huella(control),
            "sha256_rag": huella(RAIZ / "scripts/rag_economico.py"),
            "sha256_prompt_interpretar": huella(RAIZ / "prompts/interpretar.txt"),
            "sha256_prompt_responder": huella(RAIZ / "prompts/responder.txt")}
        # Se conserva la primera respuesta completa, incluidas consultas y evidencias.
        carpeta = PROCESADOS / "conversaciones" / s["sesion"]
        carpeta.mkdir(parents=True, exist_ok=True)
        guardar_json(carpeta / f"{len(s['turnos'])+1:03d}.json", resultado)
        s["turnos"].append(resultado)
        publica = {k: resultado[k] for k in ("pregunta", "estado", "respuesta", "redaccion", "evidencias", "consultas", "limites", "segundos")}
        publica["presupuesto"] = {"presupuesto_usd": s["presupuesto_usd"], "coste_o_reserva_usd": s["coste_o_reserva_usd"]}
        s["solicitudes"][identificador].update(estado="completada", resultado=publica)
        return publica

    def exportar(self, sid, formato):
        s = self.obtener(sid)
        if formato == "json":
            return json.dumps({k: s[k] for k in ("sesion", "autorizar_api", "presupuesto_usd", "coste_o_reserva_usd", "turnos")}, ensure_ascii=False, indent=2).encode(), "application/json"
        bloques = ["# La memoria económica", "Conversación completa con evidencias; las respuestas se conservan tal como se generaron."]
        for n, turno in enumerate(s["turnos"], 1):
            bloques.extend([f"## Pregunta {n}", turno["pregunta"], f"Estado: {turno['estado']}", turno["respuesta"]])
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
            def fallo(mensaje, estado=400):
                carga = {"error": mensaje, "tipo": "error_ejecucion"}
                if isinstance(datos, dict) and isinstance(datos.get("sesion"), str) and datos["sesion"] in aplicacion.sesiones:
                    s = aplicacion.sesiones[datos["sesion"]]
                    carga["presupuesto"] = {"presupuesto_usd": s["presupuesto_usd"], "coste_o_reserva_usd": s["coste_o_reserva_usd"]}
                self.responder(estado, carga)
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
                fallo(f"El proveedor devolvió HTTP {error.status_code}. No se reintenta automáticamente; revisa el consumo antes de repetir.", 502)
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
    p.add_argument("--permitir-api", action="store_true", help="Permite al usuario activar nuevas solicitudes con presupuesto desde la interfaz.")
    p.add_argument("--presupuesto-maximo-usd", type=Decimal, default=Decimal("1.00"))
    args = p.parse_args(argv)
    if not 1024 <= args.puerto <= 65535:
        p.error("El puerto debe estar entre 1024 y 65535.")
    app = Aplicacion(args.permitir_api, args.presupuesto_maximo_usd)
    with HTTPServer(("127.0.0.1", args.puerto), controlador(app)) as servidor:
        print(f"La memoria económica: http://127.0.0.1:{args.puerto} — Ctrl+C para terminar.", flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
