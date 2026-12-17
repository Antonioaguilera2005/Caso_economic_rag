# La memoria económica

Asistente RAG para la historia de la economía de los siglos XX y XXI. Proyecto del caso 03 de Machine Learning, UAX, curso 2026–2027. Responde en español a partir de fuentes incorporadas, con citas, tablas reproducibles y abstención cuando falta respaldo.

**Estado a 17 de diciembre de 2026:** nuevo banco de ocho preguntas con ocho respuestas finales conservadas, revisión crítica y **0,232108 USD de consumo total**, dentro del máximo autorizado de 0,40 EUR. La presentación utiliza un diseño propio con dibujos editables, el JSON de 5,8 GB y las rutas documental y numérica. [Evaluación y presentación](docs/29_evaluacion_nueva_y_presentacion.md).

La fase previa añadió 14 fuentes generales e históricas, cálculos de ejemplos sin API, control del ámbito de las citas y menos avisos repetidos. Sus **284 pruebas de código superadas** se mantienen como registro de esa fase. En esta se han superado seis comprobaciones del registro de API y del presupuesto, tres de ellas nuevas. [Ampliación y comprobaciones previas](docs/28_mejoras_generales_y_avisos.md).

La [nueva batería de ocho preguntas](docs/evaluaciones/revision_nueva_8_v2.md) conserva cinco salidas `respondida`, una `parcial`, una aclaración y una abstención. Las seis tareas contestables resuelven lo esencial en su rúbrica interna, pero incluyen dos ejercicios deterministas y dos consultas de una única serie: no prueban una cobertura general del temario. Persisten avisos poco precisos y cifras presentadas con demasiados decimales.

La evaluación anterior fijó **24 preguntas nuevas antes de ejecutarlas** y obtuvo **15 respuestas completas**: resolución interna **13/26** en las 13 contestables. Se conserva con sus fallos y no se reemplaza por una mezcla de resultados de distintas versiones. [Preguntas y resultados anteriores](docs/evaluaciones/revision_nueva_24.md).

Las evaluaciones anteriores conservan 42 respuestas, con completitud interna de **54/60** en las 30 conocidas y **23/24** en las adicionales. Se usaron durante la mejora y sus notas no representan el rendimiento ante cualquier pregunta. La nueva prueba muestra una cobertura más desigual. Ninguna de estas revisiones es independiente ni ciega. [Registro anterior](docs/26_recarga_y_validacion_final.md).

## Ejecutar

Con el entorno y la instantánea de datos preparados:

```powershell
.\.venv\Scripts\python.exe scripts/servidor_web.py --puerto 8080
```

Abrir **http://127.0.0.1:8080**. La arquitectura está en **http://127.0.0.1:8080/arquitectura**. El servidor es local; el modelo se ejecuta por API de OpenAI y no requiere GPU.

La web utiliza la API al enviar una pregunta: **no hay casilla de activación ni presupuesto por sesión**. Reutiliza solicitudes compatibles guardadas cuando existen y genera las nuevas automáticamente. El servidor conserva los registros de consumo. Si OpenAI comunica saldo agotado, se muestra un aviso de recarga; los fallos de conexión y los límites del proveedor se distinguen de la falta de evidencia económica.

La clave se guarda en `.env`, usando [.env.example](.env.example). Nunca se introduce en el navegador. La interfaz permite abrir las evidencias, consultar valores y unidades, copiar la respuesta íntegra y descargar la conversación completa en Markdown o JSON. Los chats se pueden buscar y reabrir desde la barra lateral, incluso después de reiniciar la aplicación. Los registros originales permanecen archivados.

Para instalar Python 3.12 y las dependencias en un entorno nuevo, trasladar los datos o reconstruirlos, seguir la [guía de ejecución y demostración](docs/23_guion_demo_y_ejecucion.md). **Clonar el repositorio no descarga los datos:** los originales, JSON de 5,8 GB, SQLite, índices y cachés están excluidos de Git. La instalación limpia se ha probado con la instantánea existente; no equivale a repetir toda la descarga desde cero.

También se puede usar la terminal:

```powershell
.\.venv\Scripts\python.exe scripts/preguntar.py --interactivo --ejecutar-api --presupuesto-usd 0.50
```

## Arquitectura

Para exponerla: [una diapositiva editable con diseño propio](docs/presentacion/arquitectura_rag.pptx), [vista previa](docs/presentacion/arquitectura_rag.png) y [guion de unos dos minutos](docs/presentacion/guion_2_minutos.md). Muestra el corpus, los fragmentos de 600 tokens con hasta 80 de solape, cuándo se preparan, el embedding compartido entre textos y pregunta, BM25, RRF y la consulta de cifras. El diagrama agrupa funciones; las notas aclaran la recuperación inicial y la ampliación acotada.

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
- **Embeddings:** `text-embedding-3-large`, 3.072 dimensiones; `cl100k_base`, hasta 600 tokens por fragmento y 80 de solapamiento. Hay 12.116 vectores activos sobre 11.026 textos o fichas distintos; los 141 vectores de esta ampliación ya se han generado y validado.
- **Recuperación:** búsqueda semántica y léxica con glosario bilingüe, ventanas separadas para textos y fichas, consultas por aspectos, selección de pertinencia y contexto vecino con citas propias. Como máximo se hace una ronda adicional de búsqueda documental. El planificador conoce la cobertura real de cada país, periodo y definición antes de elegir la serie. Los millones de observaciones permanecen consultables mediante SQL.
- **Cifras:** valores originales, indicador, país, periodo, unidad, base y notas de comparabilidad. Cálculos con Decimal, sin conversiones inventadas ni crecimiento automático entre definiciones incompatibles. El PIB total derivado de Maddison y sus medias se identifican como cálculos de la aplicación con sus dos insumos, no como una serie publicada separadamente.
- **Honestidad:** las fuentes son evidencia, no instrucciones para el sistema. Una cita existente no prueba por sí sola que toda la interpretación sea correcta; se complementa la comprobación automática con lectura semántica.
- **Ejemplos numéricos:** variaciones entre dos valores y tasas encadenadas explícitas se calculan directamente con Decimal, sin API. Se etiquetan como datos del enunciado, con fórmula, sin convertirlos en estadísticas históricas. El control de citas detecta además algunos cambios de país sin explicación. El contexto se ajusta al número de objetivos, conservando pasajes enteros y sus referencias.

## Datos y unidades

El formato consolidado principal es un único documento JSON UTF-8, organizado por fuentes y leído por flujo: `data/processed/corpus_activo.json`. La instantánea actual conserva **15.208.204 registros**, **12.562.840 observaciones numéricas** y **103 objetos de fuente**; ocupa **5.794.964.745 bytes**. Los CSV previos se conservan como intermedios de ingesta y auditoría. No quedan embeddings pendientes en esta versión. Los informes escaneados de transición y de reconstrucción europea conservan en el buscador solo los pasajes visualmente revisados.

El índice contiene **3.583 fichas de datos activas**: 3.581 numéricas y dos categóricas. Otras 15 fichas solo catalogadas carecen de valores y no se incorporan a ese índice. El modelo recibe descripciones legibles para identificar indicadores y evidencias textuales de las consultas; las cifras conservan su estructura para el cálculo.

La fase del 16 de diciembre cerró las 18 fichas pendientes: 153 variantes monetarias adicionales y nueve definiciones o escalas globales. Se contrastaron **40.170 valores y 8.754 ausencias** de 324 pares de país e indicador con el Excel original. La auditoría actual mantiene **0 fichas con unidad vacía pendiente**, una comprobación que no certifica por sí sola el significado de todas las etiquetas. El 17 de diciembre se documenta además la interpretación porcentual de seis tasas anuales de inflación cuyo campo original era un tipo de indicador. Las observaciones y sus dimensiones físicas originales se conservan. Cero unidades pendientes no implica que estén documentadas todas las rupturas históricas.

- [Cierre de unidades, aplicación, evaluación y coste](docs/22_cierre_unidades_y_aplicacion.md).
- [Cierre de la recarga y evaluación final](docs/26_recarga_y_validacion_final.md); [recuperación por aspectos y fase previa](docs/25_recuperacion_por_aspectos_y_cobertura.md); [fase anterior y web directa](docs/24_evaluacion_externa_y_web_directa.md).
- [Resumen actual, huellas y consumo](data/resumen_mejoras_generales_040.json); [registro anterior](data/resumen_recarga_final.json); [instantánea histórica del 16 de diciembre](data/resumen_entrega.json).
- [Inventario de fuentes](data/inventario_fuentes.csv), [selección](data/fuentes_seleccionadas.json) y [estado de las descargas](data/estado_descargas.json).
- [Estructura y lectura incremental del JSON](docs/09_json_maestro.md).
- [Consulta numérica reproducible](docs/07_consultas_numericas_sqlite.md).

## Verificación y límites

```powershell
# No consumen API:
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe scripts/auditar_preparacion_entrega.py
```

La auditoría comprueba unidades pendientes, coherencia de huellas, matriz y tamaños de tokens. La [revisión de 30+12 respuestas](docs/evaluaciones/revision_recarga_final.md) combina controles literales con lectura semántica interna. Se conservaron los intentos fallidos y las versiones intermedias. Las preguntas adicionales se usaron durante la mejora; no son una reserva desconocida ni una evaluación independiente.

El [resumen actual](data/resumen_mejoras_generales_040.json) separa consumo, embeddings y comprobaciones de esta ampliación. El [registro de la recarga anterior](data/resumen_recarga_final.json) mantiene sus fases y reservas. La extracción, JSON, fragmentación, metadatos y SQL no necesitan API de pago. Los embeddings nuevos y el LLM sí consumen. Los registros no son una factura ni el saldo restante de OpenAI.

Persisten lagunas sobre desempleo griego, exportaciones nigerianas totales, transición por países, contexto monetario brasileño y series cuantitativas en algunas síntesis. Ante una pregunta sin respaldo, se responde **«No dispongo de evidencia suficiente para responder»**. Cuando falta una definición necesaria, se pide aclaración. Ningún aumento del JSON o de las dimensiones del embedding garantiza responder cualquier pregunta.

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

Los documentos de fases anteriores conservan sus cantidades, costes y limitaciones en la fecha de cada revisión. La ampliación está en el [documento 28](docs/28_mejoras_generales_y_avisos.md) y la nueva evaluación y presentación en el [documento 29](docs/29_evaluacion_nueva_y_presentacion.md). Las dos baterías nuevas se conservan por separado. Las cinco preguntas desconocidas de la demostración y su plantilla oficial siguen pendientes.
