# La memoria económica

Asistente RAG para la historia de la economía de los siglos XX y XXI. Proyecto del caso 03 de Machine Learning, UAX, curso 2026–2027. Responde en español a partir de fuentes incorporadas, con citas, tablas reproducibles y abstención cuando falta respaldo.

**Estado a 17 de diciembre de 2026:** recuperación por aspectos, selección de evidencia con el mismo LLM y **262 pruebas de código superadas**. La última pasada completa de las 30 preguntas conocidas mejora la completitud interna de **44/60 a 51/60**, con honestidad **60/60 en los casos observados**. No es una evaluación independiente ni una garantía universal. [Respuestas y revisión de esa pasada](docs/evaluaciones/revision_mejora_general_v5.md).

**Pendiente de crédito:** OpenAI sigue indicando `credit_balance_exhausted`. Hay tres fuentes adicionales preparadas en el JSON, con **298 embeddings pendientes**; el buscador mantiene la instantánea completa de los 11.677 vectores disponibles. También falta terminar las 12 preguntas nuevas y verificar por API todos los cambios posteriores a la última pasada completa. [Estado, límites y continuación](docs/25_recuperacion_por_aspectos_y_cobertura.md).

## Ejecutar

Con el entorno y la instantánea de datos preparados:

```powershell
.\.venv\Scripts\python.exe scripts/servidor_web.py --puerto 8080
```

Abrir **http://127.0.0.1:8080**. La arquitectura está en **http://127.0.0.1:8080/arquitectura**. El servidor es local; el modelo se ejecuta por API de OpenAI y no requiere GPU.

La web utiliza la API al enviar una pregunta: **no hay casilla de activación ni presupuesto por sesión**. Reutiliza solicitudes compatibles guardadas cuando existen y genera las nuevas automáticamente. El servidor conserva los registros de consumo. Si OpenAI comunica saldo agotado, se muestra un aviso de recarga; los fallos de conexión y los límites del proveedor se distinguen de la falta de evidencia económica.

La clave se guarda en `.env`, usando [.env.example](.env.example). Nunca se introduce en el navegador. La interfaz permite abrir las evidencias, consultar valores y unidades, copiar la respuesta íntegra y descargar la conversación completa en Markdown o JSON.

Para instalar Python 3.12 y las dependencias en un entorno nuevo, trasladar los datos o reconstruirlos, seguir la [guía de ejecución y demostración](docs/23_guion_demo_y_ejecucion.md). **Clonar el repositorio no descarga los datos:** los originales, JSON de 5,8 GB, SQLite, índices y cachés están excluidos de Git. La instalación limpia se ha probado con la instantánea existente; no equivale a repetir toda la descarga desde cero.

También se puede usar la terminal:

```powershell
.\.venv\Scripts\python.exe scripts/preguntar.py --interactivo --ejecutar-api --presupuesto-usd 0.50
```

## Arquitectura

```mermaid
flowchart TD
  F["Originales PDF, TXT, CSV y Excel"] --> J["Ingesta y JSON trazable por fuentes"]
  J --> S["SQLite: observaciones, ausencias y metadatos"]
  J --> I["Textos y fichas: fragmentos y embeddings"]
  P["Pregunta e historial"] --> H["Código: recuperación híbrida BM25 + coseno / RRF"]
  I --> H
  H --> L["Único LLM: interpretación estructurada"]
  L --> V["Código: valida selección y cobertura"]
  V --> B["Código: búsquedas por aspecto y una ampliación acotada"]
  B --> T["Mismo LLM: selecciona IDs de pasajes reales"]
  T --> E
  V --> Q["Código: consulta SQL y cálculos Decimal"]
  S --> Q
  H --> E["Paquete acotado de evidencias con procedencia"]
  Q --> E
  E --> R["Mismo LLM: redacción con citas"]
  R --> C["Código: verificación literal de citas y cifras"]
  C --> A["Respuesta sustentada, parcial o evidencia insuficiente"]
```

- **Un único LLM:** `gpt-6.2-sol`, para interpretar, seleccionar pasajes pertinentes y redactar, incluida una corrección acotada si falla una cita. No genera ni ejecuta SQL y no navega por internet durante la respuesta.
- **Embeddings:** `text-embedding-3-large`, 3.072 dimensiones; `cl100k_base`, hasta 600 tokens por fragmento y 80 de solapamiento. Hay 11.677 vectores activos sobre 10.587 textos o fichas distintos; los 298 vectores pendientes no se cuentan como activos.
- **Recuperación:** búsqueda semántica y léxica con glosario bilingüe, ventanas separadas para textos y fichas, consultas por aspectos, selección de pertinencia y contexto vecino con citas propias. Como máximo se hace una ronda adicional de búsqueda documental. El planificador conoce la cobertura real de cada país, periodo y definición antes de elegir la serie. Los millones de observaciones permanecen consultables mediante SQL.
- **Cifras:** valores originales, indicador, país, periodo, unidad, base y notas de comparabilidad. Cálculos con Decimal, sin conversiones inventadas ni crecimiento automático entre definiciones incompatibles. El PIB total derivado de Maddison y sus medias se identifican como cálculos de la aplicación con sus dos insumos, no como una serie publicada separadamente.
- **Honestidad:** las fuentes son evidencia, no instrucciones para el sistema. Una cita existente no prueba por sí sola que toda la interpretación sea correcta; se complementa la comprobación automática con lectura semántica.

## Datos y unidades

El formato consolidado principal es un único documento JSON UTF-8, organizado por fuentes y leído por flujo: `data/processed/corpus_activo.json`. La instantánea actual conserva **15.207.030 registros**, **12.562.840 observaciones numéricas** y **89 objetos de fuente**; ocupa **5.793.354.582 bytes**. Los CSV previos se conservan como intermedios de ingesta y auditoría. El JSON contiene tres fuentes preparadas que todavía no se publican en el buscador; conservarlas no equivale a afirmar que ya se usan en las respuestas.

El índice contiene **3.583 fichas de datos activas**: 3.581 numéricas y dos categóricas. Otras 15 fichas solo catalogadas carecen de valores y no se incorporan a ese índice. El modelo recibe descripciones legibles para identificar indicadores y evidencias textuales de las consultas; las cifras conservan su estructura para el cálculo.

La fase del 16 de diciembre cerró las 18 fichas pendientes: 153 variantes monetarias adicionales y nueve definiciones o escalas globales. Se contrastaron **40.170 valores y 8.754 ausencias** de 324 pares de país e indicador con el Excel original. La auditoría actual mantiene **0 fichas con unidad vacía pendiente**, una comprobación que no certifica por sí sola el significado de todas las etiquetas. El 17 de diciembre se documenta además la interpretación porcentual de seis tasas anuales de inflación cuyo campo original era un tipo de indicador. Las observaciones y sus dimensiones físicas originales se conservan. Cero unidades pendientes no implica que estén documentadas todas las rupturas históricas.

- [Cierre de unidades, aplicación, evaluación y coste](docs/22_cierre_unidades_y_aplicacion.md).
- [Recuperación por aspectos, fuentes y pendientes](docs/25_recuperacion_por_aspectos_y_cobertura.md); [fase anterior y web directa](docs/24_evaluacion_externa_y_web_directa.md).
- [Resumen actual y pendientes](data/resumen_mejora_general.json); [evaluación de la fase anterior](data/resumen_externas30.json); [instantánea histórica del 16 de diciembre](data/resumen_entrega.json).
- [Inventario de fuentes](data/inventario_fuentes.csv), [selección](data/fuentes_seleccionadas.json) y [estado de las descargas](data/estado_descargas.json).
- [Estructura y lectura incremental del JSON](docs/09_json_maestro.md).
- [Consulta numérica reproducible](docs/07_consultas_numericas_sqlite.md).

## Verificación y límites

```powershell
# No consumen API:
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe scripts/auditar_preparacion_entrega.py
```

La auditoría comprueba unidades pendientes, coherencia de huellas, matriz y tamaños de tokens. La [última revisión completa de 30 respuestas](docs/evaluaciones/revision_mejora_general_v5.md) conserva tanto mejoras como fallos; una cita válida no garantiza una respuesta suficiente. La versión posterior tiene la evaluación final pendiente de crédito. De las [12 preguntas nuevas](data/evaluacion_profesor_reserva_v1.json), se completaron cuatro: dos respondidas y dos parciales. No se cuentan las solicitudes rechazadas como abstenciones económicas.

La fase anterior conserva su [consumo y reservas](data/resumen_externas30.json). El [resumen de esta fase](data/resumen_mejora_general.json) separa su consumo confirmado de las solicitudes inciertas; los registros son estimaciones, no factura ni saldo de OpenAI. Extracción, JSON, fragmentación, metadatos y SQL no necesitan API de pago. Sí consumen los embeddings nuevos y las llamadas al LLM.

Persisten lagunas: desempleo griego durante la crisis soberana, series cuantitativas en algunas síntesis, exportaciones totales nigerianas y reformas monetarias brasileñas. Las fuentes nuevas sobre transición, Japón y desempleo esperan embeddings; no se da por demostrado su efecto sobre la calidad. El código posterior calcula diferencias comparables entre países y exige delimitar “Europa Occidental”; su redacción final debe verificarse con API. Hay además OCR, tablas, figuras y rupturas metodológicas pendientes. Ante una pregunta sin respaldo, se responde **«No dispongo de evidencia suficiente para responder»**. Ningún aumento del JSON o de las dimensiones del embedding garantiza responder cualquier pregunta.

## Documentación y entrega

- [Guion de cinco minutos, instalación y registro de las cinco respuestas reales](docs/23_guion_demo_y_ejecucion.md).
- [Plan de cierre y criterios de aceptación](docs/21_cierre_y_criterios_de_entrega.md).
- [Requisitos y diagnóstico inicial](docs/01_diagnostico_y_plan.md).
- [Tokenización, ampliación y contexto](docs/15_mejoras_fuentes_contexto.md).
- [Índice semántico y primera comparación de recuperación](docs/12_indice_semantico_completo.md).
- [Contratos del RAG y responsabilidades del código](docs/13_rag_conversacional.md).
- [Evaluación ampliada y conservación de fallos](docs/14_evaluacion_ampliada.md).
- [Unidades y OCR](docs/16_unidades_y_ocr.md), [variantes nacionales](docs/17_unidades_por_pais.md), [PIB](docs/18_pib_18_paises.md), [códigos binarios](docs/19_paridades_y_codigos_binarios.md) y [sector exterior](docs/20_sector_exterior_y_comparabilidad.md).
- [Repositorio docente](https://github.com/UAX-VCMT-26-27/aa-case-03-economic-rag) y [enunciado oficial](https://github.com/UAX-VCMT-26-27/aa-case-03-economic-rag/blob/main/docs/assignment/ENUNCIADO.pdf).

Los documentos de fases anteriores conservan sus cantidades, costes y limitaciones en la fecha de cada revisión. El estado actual está en los documentos 23 y 25. Las cinco preguntas desconocidas de la demostración y su plantilla oficial siguen pendientes; no se sustituyen por estas 30 pruebas conocidas.
