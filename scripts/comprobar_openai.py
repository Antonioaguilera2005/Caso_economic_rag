"""Comprueba la configuración; --probar-api envía dos solicitudes pequeñas."""

import argparse
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)

RAIZ = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Configuracion:
    clave: str = field(repr=False)
    modelo_chat: str = "gpt-6.2-sol"
    modelo_embeddings: str = "text-embedding-3-large"


def cargar_configuracion() -> Configuracion:
    load_dotenv(RAIZ / ".env", override=False)
    clave = os.getenv("OPENAI_API_KEY", "").strip()
    if not clave:
        raise ValueError("Falta OPENAI_API_KEY. Añade tu clave de OpenAI en .env.")
    if clave.startswith(("github_pat_", "ghp_")):
        raise ValueError("OPENAI_API_KEY contiene un token de GitHub; utiliza una clave de OpenAI.")
    chat = os.getenv("OPENAI_CHAT_MODEL", "gpt-6.2-sol").strip()
    embeddings = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large").strip()
    if not chat or not embeddings:
        raise ValueError("Los nombres de los modelos de chat y embeddings no pueden estar vacíos.")
    return Configuracion(clave, chat, embeddings)


def probar_api(configuracion: Configuracion) -> None:
    with OpenAI(
        api_key=configuracion.clave,
        base_url="https://api.openai.com/v1",
        timeout=45.0,
        max_retries=0,
    ) as cliente:
        respuesta = cliente.responses.create(
            model=configuracion.modelo_chat,
            instructions="Devuelve únicamente el código indicado en el contexto proporcionado.",
            input="Contexto de prueba: el código de conexión es API_OK. ¿Cuál es el código?",
            tools=[],
            max_output_tokens=1024,
            store=False,
        )
        if respuesta.status != "completed" or respuesta.output_text.strip() != "API_OK":
            raise RuntimeError("La prueba de chat no devolvió el resultado completo esperado.")
        print("Chat: correcto (API_OK).")
        if respuesta.usage:
            print(f"Tokens de chat: entrada={respuesta.usage.input_tokens}, salida={respuesta.usage.output_tokens}.")

        vectores = cliente.embeddings.create(
            model=configuracion.modelo_embeddings,
            input=["Historia económica", "Economic history"],
            encoding_format="float",
        )
        if len(vectores.data) != 2 or any(not item.embedding for item in vectores.data):
            raise RuntimeError("La prueba de embeddings no devolvió dos vectores válidos.")
        print(f"Embeddings: correctos ({len(vectores.data[0].embedding)} dimensiones).")
        print(f"Tokens de embeddings: {vectores.usage.total_tokens}.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--probar-api",
        action="store_true",
        help="Envía una solicitud de chat y otra de embeddings a OpenAI, con coste de API.",
    )
    args = parser.parse_args(argv)
    try:
        configuracion = cargar_configuracion()
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2
    print(f"Modelo de chat: {configuracion.modelo_chat}")
    print(f"Modelo de embeddings: {configuracion.modelo_embeddings}")
    print("Clave de OpenAI: configurada (valor oculto; autenticación pendiente de prueba).")
    if not args.probar_api:
        print("Configuración comprobada. No se han enviado solicitudes a OpenAI.")
        return 0
    try:
        probar_api(configuracion)
    except AuthenticationError:
        print("OpenAI rechazó la clave. Revisa OPENAI_API_KEY en .env.", file=sys.stderr)
    except RateLimitError:
        print("OpenAI indica un límite o cuota insuficiente. Revisa uso y facturación del proyecto.", file=sys.stderr)
    except APIConnectionError:
        print("No se pudo completar la conexión con OpenAI. Revisa la red y vuelve a intentarlo.", file=sys.stderr)
    except APIStatusError as error:
        print(f"OpenAI devolvió HTTP {error.status_code}. Revisa el modelo y los permisos del proyecto.", file=sys.stderr)
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
    else:
        print("Prueba de conexión completada. La calidad del RAG se evaluará por separado.")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
