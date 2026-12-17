"""Controles de la batería fijada con el saldo restante, mismo motor y techo global.

La precomprobación del motor exige además un colchón de 0,12 USD por pregunta.
Aquí se omite solo ese aviso preventivo y se mantiene la reserva estricta antes
de CADA llamada real (chat y embeddings). No se cambia el contenido del motor.
"""
import json
import sys
import time
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.evaluar_nueva_24 import CARPETA, CASOS, LIMITE, SESION, control, guardar
from scripts.comprobar_openai import cargar_configuracion
from scripts.contratos_rag import Redaccion
from scripts.llm_rag import Modelo, Registro
from scripts.rag_economico import Rag, validar_redaccion


class RegistroPorSolicitud(Registro):
    def exigir(self, coste):
        # Aviso de planificación: todavía no se envía ninguna solicitud.
        if not coste.is_finite() or coste < 0:
            raise ValueError("Reserva inválida.")

    def reservar(self, clave, fase, coste):
        # Límite estricto GLOBAL conservado en SQLite antes del envío real.
        Registro.exigir(self, coste)
        return super().reservar(clave, fase, coste)


def probar_limite():
    with TemporaryDirectory() as d:
        ruta = Path(d) / "registro.sqlite"
        with closing(RegistroPorSolicitud("prueba", "modelo", Decimal("1.20"), ruta)) as r:
            r.exigir(Decimal("20"))  # Un aviso de planificación no es consumo.
            r.reservar("a", "chat", Decimal("1.00"))
            r.finalizar("a", "completada", Decimal("0.80"), {}, {})
            r.reservar("b", "embedding_pregunta", Decimal("0.30"))
            try:
                r.reservar("c", "chat", Decimal("0.11"))
            except ValueError:
                pass
            else:
                raise AssertionError("Se permitió superar el techo.")
            assert r.gasto() == Decimal("1.10")
            r.finalizar("b", "completada", Decimal("0.10"), {}, {})
        with closing(RegistroPorSolicitud("prueba", "modelo", Decimal("1.20"), ruta)) as r:
            assert r.gasto() == Decimal("0.90")
            r.reservar("d", "chat", Decimal("0.30"))
            try:
                r.reservar("e", "chat", Decimal("0.000001"))
            except ValueError:
                pass
            else:
                raise AssertionError("El reinicio borró el consumo.")


def main():
    probar_limite()
    prep = json.loads((CARPETA / "preparacion.json").read_text(encoding="utf-8"))
    assert control() == prep["huellas"]
    casos = json.loads(CASOS.read_text(encoding="utf-8"))["casos"]
    orden = ["N21", "N18", "N13", "N14", "N16", "N17", "N19", "N22", "N20", "N12", "N15", "N23", "N24"]
    protocolo = CARPETA / "protocolo_por_solicitud.json"
    assert not protocolo.exists(), "Revisar el registro antes de repetir: no hay reenvío automático."
    guardar(protocolo, {"fecha_fijacion_utc": datetime.now(timezone.utc).isoformat(), "orden": orden,
        "huellas_motor_sin_cambios": control(), "sesion": SESION, "limite_usd": str(LIMITE),
        "politica": "Mismo techo global. Reserva estricta antes de cada envío de chat o embeddings; se omite solo el colchón preventivo global por pregunta. No se repiten respuestas completadas. Los intentos previos de estos casos solo generaron el embedding y fueron detenidos antes de interpretar.",
        "codigo_ejecutor": Path(__file__).read_text(encoding="utf-8")})
    incidencias = []
    config = cargar_configuracion()
    with closing(RegistroPorSolicitud(SESION, config.modelo_chat, LIMITE)) as registro, closing(Rag(Modelo(config, registro, True))) as rag:
        assert not registro.cx.execute("SELECT 1 FROM solicitudes WHERE sesion=? AND estado!='completada'", (SESION,)).fetchone()
        for ident in orden:
            destino = CARPETA / (ident + ".json")
            assert not destino.exists()
            caso = next(c for c in casos if c["id"] == ident)
            print("Evaluando saldo " + ident, flush=True)
            inicio = time.perf_counter()
            try:
                r = rag.preguntar(caso["pregunta"])
            except Exception as error:
                budget = isinstance(error, ValueError) and "presupuesto" in str(error).lower()
                incidencia = {"caso": ident, "tipo": "limite_presupuesto" if budget else type(error).__name__, "consumo": registro.resumen()}
                incidencias.append(incidencia)
                guardar(CARPETA / "incidencias_por_solicitud.json", incidencias)
                print(json.dumps(incidencia), flush=True)
                if not budget:
                    break
                continue
            try:
                validar_redaccion(Redaccion.model_validate(r["redaccion"]), r["evidencias"], r["interpretacion"]["ruta"] in {"numerica", "mixta"})
                literal = True
            except ValueError:
                literal = False
            m = {"id": ident, "estado": r["estado"], "control_literal": literal,
                "segundos": round(time.perf_counter()-inicio, 2), "puntuacion_semantica_pendiente": True}
            guardar(destino, {"caso": caso, "resultado": r, "metrica": m})
            (CARPETA / (ident + ".md")).write_text(r["respuesta"] + "\n", encoding="utf-8")
            print(json.dumps({**m, "consumo": registro.resumen()}), flush=True)
        assert registro.gasto() <= LIMITE
        guardar(CARPETA / "consumo_final.json", registro.resumen())


if __name__ == "__main__":
    main()
