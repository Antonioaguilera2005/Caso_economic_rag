# La memoria económica

Asistente de historia económica de los siglos XX y XXI. Responde en español a partir de documentos y series incorporados, muestra sus fuentes y reconoce cuándo no tiene respaldo suficiente. Utiliza OpenAI por API y funciona sin GPU.

## Ejecutarlo en este ordenador

Desde la carpeta del proyecto:

```powershell
.\.venv\Scripts\python.exe scripts/servidor_web.py --puerto 8080
```

Abrir **http://127.0.0.1:8080**. Escribir la pregunta y enviarla. La API está conectada directamente, sin activaciones adicionales. Las preguntas nuevas consumen crédito; las llamadas compatibles guardadas pueden reutilizarse. Los chats se conservan en la barra lateral.

La clave está en `.env`, en `OPENAI_API_KEY`. No se comparte ni se sube a GitHub. Si el puerto ya está ocupado por esta aplicación, utilizar la instancia abierta o detenerla antes con Ctrl+C.

## Instalarlo en otro ordenador

Hace falta Python 3.12 y acceso a los archivos de datos de la versión preparada.

```powershell
git clone https://github.com/Antonioaguilera2005/Caso_economic_rag.git
cd Caso_economic_rag
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
Copy-Item .env.example .env
```

Editar `.env` con una clave válida y crédito de OpenAI. Después, copiar las carpetas de datos de la versión preparada conservando estas rutas:

- `data/databases/`: base SQLite con las series económicas.
- `data/indexes/`: índice de textos, matriz semántica activa y cachés. El nombre de la matriz está en `control_indice_semantico.json`.
- `data/processed/`: catálogo, metadatos, fragmentos, plan de vectores, controles y JSON consolidado. `conversaciones/` contiene el historial privado y puede omitirse al compartir.

**Clonar GitHub no descarga los datos.** Los originales, los archivos generados, los índices y el historial están excluidos por su volumen o contenido privado. Los JSON pequeños de `data/` sí están versionados: contienen fuentes, definiciones y curaciones necesarias. Una copia de datos debe corresponder al mismo plan y sus huellas; la aplicación comprueba esa coherencia.

Con los datos y la clave preparados, ejecutar el comando del primer apartado.

## Qué hemos construido

Se han integrado PDF, TXT, CSV y Excel de 103 fuentes. El JSON consolidado ocupa unos 5,8 GB y conserva aproximadamente 12,6 millones de observaciones con su procedencia. Las bases estadísticas se describen también con fichas legibles para identificar sus indicadores.

La preparación separa el texto en fragmentos de **hasta 600 tokens**, con **hasta 80 de solape**, respetando párrafos y frases. Se realiza al incorporar o actualizar las fuentes. El índice contiene **12.116 vectores de 3.072 dimensiones**, generados con `text-embedding-3-large`. La pregunta utiliza el mismo modelo.

Al preguntar, el código combina **BM25**, que busca términos, y **similitud por coseno**, que busca significado. La fusión **RRF** reúne ambas listas. Las cifras se consultan en **SQLite** y los cálculos se hacen con **Decimal**: no se eligen valores por parecido entre vectores.

Un único LLM, **`gpt-6.2-sol`**, interpreta la pregunta, selecciona pasajes y redacta con el paquete de evidencias. No recibe el JSON completo, no genera SQL ni navega por internet. El código comprueba después las citas, cifras y parte del ámbito geográfico.

El [prompt de respuesta](prompts/responder.txt) exige evidencia, referencias verificables y distinción entre hechos, interpretaciones y carencias. Los [otros prompts](prompts/) organizan la interpretación y selección. Una cita literal válida no garantiza por sí sola que toda explicación causal sea correcta.

## Organización

| Carpeta | Contenido |
| --- | --- |
| `scripts/` | Motor RAG, servidor y preparación necesaria de los datos. |
| `prompts/` | Instrucciones del modelo y contratos de respuesta. |
| `web/` | Interfaz de chat y esquema de arquitectura. |
| `data/` | Fuentes, definiciones y curaciones; los archivos grandes son locales. |
| `tests/` | Comprobaciones esenciales de consultas, recuperación, citas, cálculos e interfaz. |

La [diapositiva de arquitectura](docs/presentacion/presentacion_final_rag.pdf) forma parte de la entrega. Los borradores, guiones, informes de trabajo y resultados históricos se han retirado de la versión actual del repositorio.

## Preparación y comprobación

Los lectores y constructores permiten repetir la descarga, extracción, JSON, fragmentación, metadatos, SQLite e índices. Las fases principales están en `descargar_fuentes.py`, `construir_csv_maestro.py` —intermedio de ingesta—, `construir_json_maestro.py`, `construir_base_series.py`, `construir_fragmentos.py`, `preparar_metadatos.py`, `construir_catalogo_textual.py` y `construir_busqueda_local.py`. Los originales de reconstrucción se guardan en `data/raw/`. Algunas fuentes requieren descarga manual o revisión OCR, y una versión remota nueva debe contrastarse antes de reutilizar las curaciones.

`preparar_vectores_completos.py` prepara el plan sin pagar. `generar_vectores_completos.py` solo genera vectores nuevos con `--ejecutar-api` y un presupuesto explícito. La extracción, JSON y SQL no consumen API.

Estas comprobaciones no consumen crédito:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe scripts/auditar_preparacion_entrega.py
```

## Alcance y límites

El proyecto está preparado para la demostración, con citas, tablas, historial y exportación de respuestas. La cobertura depende de las fuentes: no garantiza responder cualquier pregunta del temario. Puede pedir aclaración, responder solo una parte o abstenerse. Los errores de crédito o conexión se distinguen de la falta de evidencia económica.

La versión limpia supera **157 comprobaciones locales sin API**. En ocho preguntas nuevas se obtuvieron cuatro respuestas completas, dos parciales y dos abstenciones. Entre las seis preguntas de contenido, cuatro se resolvieron, una comparación quedó parcial y no se respondió al caso de la banca japonesa. Los otros dos casos comprobaron que corrigiera una cronología falsa y rechazara inventar una estadística. Los valores de las comparaciones numéricas se contrastaron con el archivo original del Banco Mundial.

Estas evaluaciones son internas, no ciegas ni independientes. La prudencia no equivale a cobertura completa: siguen faltando detalles de algunos episodios y algunos avisos son demasiado extensos. Las cifras de la frase principal también podrían presentarse con menos decimales, conservando el original en las tablas. Las cinco preguntas desconocidas y su plantilla Excel deben completarse durante la demostración real.

Caso práctico: [repositorio docente](https://github.com/UAX-VCMT-26-27/aa-case-03-economic-rag). Las decisiones de modelos y parámetros de este proyecto son propias y no se atribuyen al ejemplo de otro estudiante.
