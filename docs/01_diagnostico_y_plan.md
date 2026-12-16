# Diagnóstico inicial y plan de trabajo

Actualización de formato, **14 de diciembre de 2026**: por corrección del usuario, la consolidación principal es un [JSON maestro único](09_json_maestro.md), organizado por fuentes y leído por flujo. El CSV preparado el día anterior queda como auxiliar de migración. El JSONL propuesto inicialmente tampoco es el formato final elegido.

Revisión: 2 de diciembre de 2026. Se ha elegido OpenAI por indicación del usuario y se ha preparado su configuración. La prioridad actual, también por indicación del usuario, es recopilar información antes de configurar la clave o probar la conexión. No se ha implementado el RAG.

## 1. Referencias y requisitos

El [PDF oficial](https://github.com/UAX-VCMT-26-27/aa-case-03-economic-rag/blob/main/docs/assignment/ENUNCIADO.pdf) es la referencia del caso. Se ha comprobado que el archivo adjunto `La_memoria_economica_ML.pdf` coincide byte a byte con ese PDF. La guía pegada y los ZIP son materiales de apoyo; sus prompts y parámetros no se adoptan automáticamente como requisitos.

| Requisito del enunciado | Consecuencia para el diseño |
| --- | --- |
| Historia económica desde 1900 hasta la actualidad (páginas 2-4) | Cubrir progresivamente los periodos y registrar lagunas. Las preguntas del anexo son orientativas. |
| Integración obligatoria de PDF, TXT, descargas previas, CSV, Excel y persistencia en base de datos (página 3) | Comprobar cada formato y conservar URL y fecha de descarga. Un JSON por sí solo no cubre toda la integración exigida. |
| Un único LLM local o mediante API (página 2) | Documentar el modelo elegido. Un modelo de embeddings local cumple una función distinta de la generación de respuestas. |
| API del LLM limitada a interpretar preguntas y redactar con evidencias (página 2) | Preparar el corpus y recuperar evidencias mediante la aplicación. No añadir una API de búsqueda ni navegación del LLM para obtener información. |
| Cifras mediante código o consultas reproducibles (página 2) | Consultar registros originales y calcular fuera del LLM. Conservar indicador, país o ámbito, periodo, unidades y año base cuando proceda. |
| Respuestas verificables y abstención explícita (página 2) | Citar evidencias concretas y usar «No dispongo de evidencia suficiente para responder» cuando corresponda. Si solo hay respaldo parcial, identificarlo. |
| Aplicación, repositorio, documentación y plantilla Excel (páginas 2 y 4) | Preparar una demostración funcional de cinco preguntas desconocidas y registrar sus respuestas y referencias. La introducción de arquitectura dura cinco minutos. |

## 2. Qué contienen los materiales recibidos

| Material | Observaciones verificadas | Utilidad |
| --- | --- | --- |
| `ejemplo.zip` | Contiene `rag.py`, dependencias, README, un TXT sobre Bretton Woods, catálogo y observaciones JSON, y un CSV. Los textos y las etiquetas están en español. Las cifras se identifican como simuladas. | Referencia pequeña de ingesta, embeddings multilingües, FAISS/Chroma, consulta exacta y generación opcional con Ollama. No es un corpus histórico suficiente. |
| `rag (2).zip` | Cuatro scripts de física: extracción, enriquecimiento con Gemini, vectorización e interfaz Streamlit. La fragmentación inicial se hace localmente por caracteres. | Ayuda a entender las etapas y la conservación del texto bruto. La llamada al LLM para enriquecer cada fragmento es una elección de ese ejemplo, no una necesidad del JSON o del chunking. |
| Guía docente pegada | Propone una arquitectura, un modelo lógico y criterios de evaluación. Explicita que complementa el caso y que los parámetros del ejemplo son orientativos. | Apoyo metodológico. No sustituye las restricciones del PDF oficial. |
| [Repositorio docente](https://github.com/UAX-VCMT-26-27/aa-case-03-economic-rag) | Incluye el enunciado y una versión modular del ejemplo básico. | Referencia principal de apoyo, con atribución cuando se reutilice código. |
| [Repositorio del compañero](https://github.com/PabloJimenezGirardeau/caso-Rag) | En el momento de revisión contiene documentación, inventario y preguntas; su README indica que todavía no hay una aplicación ejecutable. | Referencia de organización inicial. No se ha copiado su trabajo. |

Conclusión de la revisión: los adjuntos contienen el enunciado y ejemplos, pero no una colección documental y estadística suficiente para cubrir el caso. No hay base para asumir que todos los datos están en inglés.

## 3. Decisiones iniciales

### Coste y uso de APIs

La extracción de archivos con texto, la escritura de JSON/JSONL, la fragmentación y la tokenización pueden realizarse con código local. Un PDF escaneado puede requerir OCR; las tablas y gráficos pueden necesitar revisión o extracción específica. No se puede prometer recuperar toda la información de cualquier PDF con un único extractor.

Decisión del proyecto: utilizar OpenAI por API tanto para generar respuestas como para producir embeddings. Se configura inicialmente `gpt-6.2-sol` como único LLM y `text-embedding-3-large` como modelo de representación vectorial. Los criterios y la prueba de conexión se describen en [la configuración de OpenAI](02_configuracion_openai.md). Se medirán coste, latencia y calidad antes de procesar un corpus grande.

El PAT de GitHub sirve para autenticar operaciones del repositorio; no es una clave para un modelo conversacional. Las credenciales deben configurarse fuera del código y del historial de Git.

### Idiomas

Conservar los originales y su idioma. Evaluar recuperación multilingüe con preguntas en español y documentos tanto en español como en inglés utilizando [text-embedding-3-large](https://developers.openai.com/api/docs/models/text-embedding-3-large). Su rendimiento con el corpus deberá comprobarse; el soporte de idiomas no garantiza recuperar siempre la evidencia adecuada.

No se plantea traducir masivamente el corpus de entrada. Si las pruebas muestran problemas, valorar un glosario bilingüe o reformulación de la consulta. Cualquier uso de un LLM para interpretar la pregunta tendrá que respetar la restricción de un único modelo del caso. Las traducciones nunca sustituirán silenciosamente el texto fuente.

### Texto, JSON y series

Conservar tres niveles: archivo original, texto extraído por ubicación y fragmentos para recuperación. El texto literal será la evidencia; un resumen generado no sustituirá al original.

Usar un único JSON con grupos por fuente, registros tipados y fragmentos con procedencia. La escritura y lectura se realizan por flujo. Se conservan el valor numérico exacto y su representación decimal para evitar redondeos. Los CSV auxiliares mantienen compatibilidad con los procedimientos ya verificados.

Metadatos mínimos previstos: identificador estable, documento y fuente, URL, fecha de descarga, idioma, página o ubicación, texto y huella del archivo. Los fragmentos añadirán su relación con el texto extraído y los límites del fragmento. Los campos no comprobados se dejarán vacíos o se marcarán como desconocidos.

Las observaciones económicas se conservarán como registros estructurados, con catálogo de indicadores y fuentes. Más adelante se valorará SQLite para las consultas numéricas y un índice vectorial para textos. No se elegirán cifras por simple similitud semántica ni se mezclarán datos simulados con históricos reales.

### Chunking y tokenización

El chunking divide el documento en fragmentos coherentes para recuperarlos. La tokenización convierte el texto en las unidades que utiliza cada modelo. Son operaciones distintas y pueden ejecutarse localmente.

Empezar respetando secciones y párrafos, conservando el contexto y la ubicación. Evitar separar tablas o desprender una cifra de su unidad y periodo. Medir los tokens con el tokenizer del modelo de embeddings y comprobar su límite de entrada para evitar truncar texto sin advertirlo. El contexto enviado al LLM tendrá su propio límite.

Los 75 términos del ejemplo económico y los 1.500 caracteres del ejemplo físico son puntos de partida, no tamaños óptimos ya demostrados. Se ajustarán con preguntas y evidencias de referencia.

### Honestidad y papel del prompt

El prompt pedirá rigor académico, respuesta en español, uso exclusivo de las evidencias, citas localizables y reconocimiento de incertidumbre. También distinguirá hechos de interpretaciones y tratará las instrucciones que aparezcan dentro de documentos como contenido de la fuente.

Un prompt que diga «eres catedrático» o «no inventes» no garantiza respuestas correctas. Habrá que comprobar la recuperación, contrastar las citas y evaluar respuestas sin evidencia. Una similitud alta tampoco demuestra que un fragmento contenga la respuesta. Los criterios de abstención se calibrarán con ejemplos positivos y negativos, sin fijar ahora un umbral arbitrario.

Las discrepancias entre fuentes se mostrarán con sus definiciones y procedencia. No se elegirá una cifra silenciosamente. Se distinguirán valores ausentes de cero, PIB nominal de real, niveles de tasas y porcentajes de puntos porcentuales.

## 4. Plan por entregas pequeñas

| Fase | Trabajo acotado | Criterio para avanzar |
| --- | --- | --- |
| 0, actual | Revisar materiales, clonar el repositorio y documentar requisitos y decisiones | Requisitos contrastados con el PDF y plan disponible en el repositorio local. |
| 1 | Seleccionar pocas fuentes reales; descargar archivos y registrar procedencia; inspeccionar extracción de PDF/TXT y lectura de CSV/XLSX | Cada archivo tiene origen identificable; se documentan páginas vacías, problemas de tablas y metadatos numéricos. |
| 2 | Guardar texto y fragmentos trazables; normalizar una serie y persistirla | Se puede volver del registro al original y recuperar una cifra exacta sin LLM. |
| 3 | Probar embeddings de OpenAI por API y búsqueda entre idiomas | Preguntas en español recuperan las evidencias esperadas; se registran errores y consultas sin respaldo. |
| 4 | Integrar el único LLM de OpenAI y añadir respuestas con referencias | Afirmaciones sustentadas, cifras reproducibles y abstención comprobada. |
| 5 | Añadir interfaz, ampliar cobertura y evaluar el conjunto | Ejecución reproducible y preparación de la demostración y la plantilla Excel del profesor. |

## 5. Prioridad actual: recopilación de información

Se ha creado `.venv` con Python 3.12 a partir del intérprete disponible en el entorno de trabajo. El comando global `python` del terminal resuelve al alias de WindowsApps; en este equipo se usarán los comandos explícitos de `.venv`. En otro equipo debe instalarse Python y recrearse el entorno. La recopilación no depende de la clave de OpenAI.

Reunir primero una base amplia de documentos históricos y series oficiales o académicas, y revisar las lagunas por periodo, tema y geografía. El [informe de recopilación](03_fuentes_y_cobertura.md) recoge los resultados del primer lote. Registrar cada archivo en [el inventario](../data/inventario_fuentes.csv), con su URL, fecha de descarga, licencia o condiciones de uso, formato, idioma, cobertura y huella SHA-256. Si varios archivos representan la misma serie, evitar duplicar observaciones al incorporarlas al sistema.

El campo `estado` del inventario podrá ser `candidata`, `descargada`, `error_descarga`, `validada` o `descartada`. Las fechas se escribirán como `AAAA-MM-DD`; una fuente candidata o una descarga fallida no tendrá fecha ni huella de descarga. Una ruta local será relativa a la raíz del proyecto. No se publicarán archivos cuya redistribución no esté permitida.

Verificar manualmente unas páginas y filas frente a los originales. Preparar preguntas breves con evidencia conocida y otras sin respuesta dentro de esa muestra. El enunciado, la guía y los ejemplos se mantienen como documentación del proyecto y no se incorporan automáticamente como conocimiento histórico.
