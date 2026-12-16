# La memoria económica

Asistente RAG para la historia de la economía de los siglos XX y XXI. Proyecto del caso 03 de Machine Learning, UAX, curso 2026–2027. Responde en español a partir de fuentes incorporadas, con citas, tablas reproducibles y abstención cuando falta respaldo.

**Estado a 16 de diciembre de 2026:** aplicación web y CLI operativas, **0 fichas pendientes de unidad**, **223 pruebas de código superadas** y **22/22 controles conversacionales internos**, tras corregir un criterio que exigía una cifra para un dato ausente. El código y la documentación están publicados en este repositorio. Quedan las preguntas nuevas del usuario y las cinco respuestas reales en la plantilla del profesor. La evaluación es interna y no garantiza ausencia universal de alucinaciones.

## Ejecutar

Con el entorno y la instantánea de datos preparados:

```powershell
.\.venv\Scripts\python.exe scripts/servidor_web.py --puerto 8080 --permitir-api
```

Abrir **http://127.0.0.1:8080**. La arquitectura está en **http://127.0.0.1:8080/arquitectura**. El servidor es local; el modelo se ejecuta por API de OpenAI y no requiere GPU.

La opción **Permitir nuevas respuestas con API** está desactivada por defecto. Para preguntas nuevas, activarla antes de empezar y fijar un presupuesto por sesión. Sin esa opción solo se reutilizan solicitudes compatibles guardadas. Un error de caché o conexión se distingue de una abstención por falta de evidencia.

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
  V --> Q["Código: consulta SQL y cálculos Decimal"]
  S --> Q
  H --> E["Paquete acotado de evidencias con procedencia"]
  Q --> E
  E --> R["Mismo LLM: redacción con citas"]
  R --> C["Código: verificación literal de citas y cifras"]
  C --> A["Respuesta sustentada, parcial o evidencia insuficiente"]
```

- **Un único LLM:** `gpt-6.2-sol`, para interpretar y redactar, incluida una corrección acotada si falla una cita. No genera ni ejecuta SQL y no navega por internet durante la respuesta.
- **Embeddings:** `text-embedding-3-large`, 3.072 dimensiones; `cl100k_base`, hasta 600 tokens por fragmento y 80 de solapamiento. Hay 11.435 vectores activos sobre 10.345 textos o fichas distintos.
- **Recuperación:** búsqueda semántica y léxica con glosario bilingüe, ventanas separadas para textos y fichas, y contexto vecino con citas propias. Los millones de observaciones permanecen consultables mediante SQL.
- **Cifras:** valores originales, indicador, país, periodo, unidad, base y notas de comparabilidad. Cálculos con Decimal, sin conversiones inventadas ni crecimiento automático entre definiciones incompatibles.
- **Honestidad:** las fuentes son evidencia, no instrucciones para el sistema. Una cita existente no prueba por sí sola que toda la interpretación sea correcta; se complementa la comprobación automática con lectura semántica.

## Datos y unidades

El formato consolidado principal es un único documento JSON UTF-8, organizado por fuentes y leído por flujo: `data/processed/corpus_activo.json`. La instantánea actual conserva **15.206.137 registros**, **12.562.840 observaciones numéricas** y **80 objetos de fuente**; ocupa **5.789.382.147 bytes**. Los CSV previos se conservan como intermedios de ingesta y auditoría.

El índice contiene **3.583 fichas de datos activas**: 3.581 numéricas y dos categóricas. Otras 15 fichas solo catalogadas carecen de valores y no se incorporan a ese índice. El modelo recibe descripciones legibles para identificar indicadores y evidencias textuales de las consultas; las cifras conservan su estructura para el cálculo.

La última fase cierra las 18 fichas pendientes: 153 variantes monetarias adicionales y nueve definiciones o escalas globales. Se han contrastado **40.170 valores y 8.754 ausencias** de 324 pares de país e indicador con el Excel original. Se distinguen unidades publicadas, análisis dimensional y escalas contrastadas: por ejemplo, la población JST se calibra frente a MPD sin sustituir sus estimaciones. Cero unidades pendientes no implica que estén documentadas todas las rupturas históricas.

- [Cierre de unidades, aplicación, evaluación y coste](docs/22_cierre_unidades_y_aplicacion.md).
- [Resumen pequeño de entrega y huellas](data/resumen_entrega.json).
- [Inventario de fuentes](data/inventario_fuentes.csv), [selección](data/fuentes_seleccionadas.json) y [estado de las descargas](data/estado_descargas.json).
- [Estructura y lectura incremental del JSON](docs/09_json_maestro.md).
- [Consulta numérica reproducible](docs/07_consultas_numericas_sqlite.md).

## Verificación y límites

```powershell
# No consumen API:
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe scripts/auditar_preparacion_entrega.py
```

La auditoría comprueba unidades pendientes, coherencia de huellas, matriz y tamaños de tokens. La revisión de respuestas utiliza [preguntas fijadas](data/evaluacion_cierre_unidades.json), [criterios corregidos conservando el original](data/evaluacion_cierre_unidades_criterios_revisados.json) y [lectura semántica de los 22 casos](data/revision_cierre_unidades.json). La primera pasada obtuvo 21/22 por el criterio erróneo de Japón; la repetición final conserva las mismas respuestas y no genera coste nuevo.

El consumo calculado de esta fase es **0,46698169 USD**, dentro del límite de 1,25 USD. La extracción, JSON, fragmentación, metadatos y SQL no necesitan una API de pago. Sí consumen los embeddings nuevos y las llamadas al LLM. El presupuesto, los registros y las tarifas documentadas sirven para controlar gasto; el cálculo no es una factura.

La cobertura depende del proveedor y del periodo. Persisten OCR, tablas o figuras sin transcripción validada y rupturas metodológicas aún no anotadas. Se conservan las ausencias y las discrepancias entre fuentes. Ante una pregunta sin respaldo, se responde **«No dispongo de evidencia suficiente para responder»**. Las 223 pruebas y los 22 casos internos no constituyen una evaluación independiente del corpus completo.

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

Los documentos de fases anteriores conservan sus cantidades, costes y limitaciones en la fecha de cada revisión. El estado actual está en los documentos 22 y 23. Las preguntas nuevas del usuario y las cinco preguntas desconocidas de la demostración deben evaluarse conservando la primera respuesta; la plantilla oficial se completará con esas respuestas reales y sus referencias.
