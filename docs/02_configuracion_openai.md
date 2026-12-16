# Configuración inicial de OpenAI

Decisión del usuario: utilizar OpenAI por API. Revisión de documentación y precios: 2 de diciembre de 2026.

Actualización del 14 de diciembre de 2026: el [piloto de embeddings con presupuesto concreto](08_piloto_recuperacion_y_costes.md), preparado el día anterior, se ha ejecutado tras actualizar la clave. Para ese piloto se utiliza la solicitud acotada de embeddings; la prueba combinada `--probar-api`, que también llamaría al chat, sigue separada y no se ha ejecutado en esta fase.

## Modelos y arquitectura

| Función | Configuración inicial | Motivo |
| --- | --- | --- |
| Único LLM para interpretar preguntas y redactar con evidencias | `gpt-6.2-sol`, mediante Responses API | Modelo que OpenAI presenta como equilibrio entre capacidad y coste. Su calidad en este caso se medirá con preguntas y fuentes de referencia. |
| Vectores para recuperación multilingüe | `text-embedding-3-large`, mediante Embeddings API | Modelo orientado a tareas de representación tanto en inglés como en otros idiomas. Se probará con preguntas en español y fuentes en ambos idiomas. |

Los embeddings representan el texto; no constituyen un segundo LLM conversacional ni recuperan datos económicos externos. El buscador operará sobre documentos incorporados al proyecto y su índice. Las series se consultarán mediante código reproducible. La aplicación enviará al LLM las evidencias seleccionadas.

La preparación de archivos, la escritura de JSON/JSONL y el chunking se harán con código de la aplicación. La generación de respuestas y de embeddings se ejecutará mediante la API elegida. No se enviará el corpus a un LLM para resumirlo como sustitución de los textos originales.

La prueba inicial no implementa el RAG: comprueba una respuesta breve basada en un contexto de prueba y la generación de dos vectores. No habilita herramientas de búsqueda o navegación.

## Clave y ejecución

1. Crear la clave desde [API keys](https://platform.openai.com/api-keys), dentro del proyecto de OpenAI elegido.
2. Comprobar el acceso y la facturación de ese proyecto en la plataforma de OpenAI.
3. Copiar `.env.example` a `.env` si todavía no existe, y completar `OPENAI_API_KEY` en el editor. `.env` está excluido de Git. Las variables del proceso tienen prioridad sobre `.env`.
4. Ejecutar primero la comprobación de configuración y después la prueba con API.

```powershell
.\.venv\Scripts\python.exe scripts/comprobar_openai.py
.\.venv\Scripts\python.exe scripts/comprobar_openai.py --probar-api
```

El primer comando no envía solicitudes ni valida la autenticación. El segundo envía una solicitud de chat y otra de embeddings, y muestra los tokens consumidos. No muestra la clave. Si falla la solicitud de chat, no se envía la de embeddings. No se hacen reintentos automáticos. Un error de cuota o de acceso al modelo debe resolverse antes de continuar.

La solicitud de chat limita la salida a 1.024 tokens y utiliza `store=False`. Una respuesta incompleta o distinta del código esperado se informa como fallo. Superar esta prueba solo demuestra acceso a los dos endpoints; no valida todavía recuperación multilingüe, citas ni abstención.

## Coste orientativo

Según las tarifas estándar consultadas, para contextos cortos `gpt-6.2-sol` cuesta 2 USD por millón de tokens de entrada y 10 USD por millón de salida. `text-embedding-3-large` cuesta 0,13 USD por millón de tokens de entrada. Son precios de referencia, sujetos a cambios y condiciones de facturación del proveedor.

Como ejemplo de cálculo, una solicitud de 3.000 tokens de entrada y 500 de salida tendría un coste de texto aproximado de 0,011 USD. Los tokens de razonamiento facturados como salida también cuentan en el consumo. No es una medición del proyecto ni incluye impuestos u otros servicios. Se registrará el uso real antes de indexar grandes cantidades de documentos y se reutilizarán los embeddings ya calculados.

## Reproducir el entorno

En otro equipo, instalar Python 3.12, crear `.venv` e instalar las versiones de `requirements.txt` siguiendo el README. El entorno virtual no se sube a GitHub.

Pruebas sin solicitudes a OpenAI:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Documentación oficial

- [Inicio con la API y configuración de la clave](https://developers.openai.com/api/docs/quickstart).
- [GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol).
- [text-embedding-3-large](https://developers.openai.com/api/docs/models/text-embedding-3-large).
- [Embeddings](https://developers.openai.com/api/docs/guides/embeddings).
- [Tarifas](https://developers.openai.com/api/docs/pricing).
