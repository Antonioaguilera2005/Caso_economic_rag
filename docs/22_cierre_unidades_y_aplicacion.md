# Cierre de unidades y aplicación

> Instantánea histórica del 16 de diciembre. La web con API directa y la revisión de 30 preguntas del 17 de diciembre se documentan en [la fase siguiente](24_evaluacion_externa_y_web_directa.md); sus instrucciones sustituyen la antigua activación y presupuesto de la interfaz.

**16 de diciembre de 2026.** Las 18 fichas que quedaban pendientes tienen ahora una unidad o escala justificada. La aplicación dispone de interfaz de navegador, conserva las respuestas completas y permite consultar sus evidencias. La [guía de ejecución y demostración](23_guion_demo_y_ejecucion.md) recoge los pasos para usarla.

## Qué se ha cerrado

| Revisión | Resultado |
| --- | ---: |
| Fichas pendientes de unidad | **0** |
| Variantes monetarias adicionales documentadas | 153 pares de país e indicador |
| Fichas con definición o escala global adicional | 9 |
| Pares auditados en esta fase | 324: 18 indicadores × 18 países |
| Valores contrastados con el Excel original | 40.170 |
| Posiciones ausentes contrastadas | 8.754 |
| Notas adicionales de denominador histórico | 3 |
| Pruebas automáticas de código | **223 superadas** |
| Evaluación conversacional interna final | **22/22 controles**, con criterio U05 corregido |

Los 153 pares completan los nueve indicadores monetarios en los otros 17 países: `bdebt`, `expenditure`, `money`, `narrowm`, `revenue`, `tbus`, `thh`, `tloans` y `tmort`. España ya estaba documentada. El registro territorial reúne ahora 237 pares entre las revisiones acumuladas. Las 13 fichas que carecen de una unidad global común están completamente cubiertas por sus variantes nacionales; esto no es una unidad pendiente.

No se han modificado ni convertido las cifras del Excel. Se contrastan las 48.924 posiciones de 1870–2020 con el original, incluidas las ausencias. El asistente conversacional limita las consultas a partir de 1900, según el ámbito del caso práctico.

## Evidencia y método de cada escala

Las unidades no tienen todas el mismo tipo de respaldo. Se conserva el método en los metadatos y en las evidencias del asistente.

| Indicadores | Justificación y límites |
| --- | --- |
| Nueve monetarios | Encabezado propio o encabezado común de crédito, revisado por país. No se hereda la unidad de `gdp`. El gasto irlandés usa la declaración general del capítulo, porque su título no indica escala. |
| `pop` | Miles de personas, por contraste independiente con MPD: 54 anclas de los 18 países en 2005, 2010 y 2020. MPD indica expresamente miles en `Notes!B17`. Es un contraste de escala, no la transcripción de un encabezado global JST. |
| `rgdpbarro` | Índice 2005=100. Se registra el alias documental `rgdbarro`, distinto del código de datos; los 18 valores de 2005 son exactamente 100. |
| `debtgdp`, `iy` | Cocientes adimensionales según sus definiciones. Se conserva la razón publicada; no se multiplica automáticamente por cien. |
| `bond_rate`, `capital_tr`, `risky_tr`, `safe_tr` | Rendimientos nominales anuales adimensionales, justificados por las fórmulas y composiciones documentadas. No se reinterpretan como niveles de riqueza. |
| `JSTtrilemmaIV` | Puntos porcentuales de variación del tipo base: justificación dimensional y 15 anclas de contraste con diferencias del tipo base. No se reconstruye todo el instrumento ni se estima un efecto causal. |

El contraste de población identifica un único factor de escala compatible entre las alternativas probadas. La diferencia máxima de niveles frente a MPD es aproximadamente **2,89 %**, en Noruega en 2020. No iguala estimaciones, fechas censales o metodologías: JST y MPD conservan sus propios valores. Compartir unidad no permite sustituir una fuente por otra.

Las notas de inversión identifican NNP como denominador alemán en 1870–1913 y 1950–1959, y GNP como denominador japonés en 1885–2004. Se aplican solo al país y tramo correspondientes. La consulta directa Japón 2004–2005 comprueba que el código bloquea un cambio automático al cruzar ese límite; la ausencia de una nota posterior no certifica continuidad metodológica.

Los registros revisables están en [unidades monetarias](../data/jst_monetarias_revisadas.json), [escalas globales](../data/jst_escalas_revisadas.json) y [anclas de contraste](../data/contrastes_escalas_jst_revisados.json). Las páginas documentales llevan localización y huella. Dos PDF oficiales adicionales descargados para investigar las escalas no se han incorporado al índice activo y no se cuentan como evidencias recuperables.

## JSON, arquitectura y embeddings

El JSON consolidado actual es `data/processed/corpus_activo.json`: **5.789.382.147 bytes**, 15.206.137 registros, 80 objetos de fuente y 12.562.840 observaciones numéricas. Su SHA-256 es `379f9e356e388ab347cf00d3452d37eecb91029d0626fb54d96ac92b63adcc92`. Se lee por flujo. SQLite conserva las observaciones para consultar y calcular sin cargar ese JSON completo en cada pregunta.

Los metadatos, el catálogo, el índice léxico y la matriz se han reconstruido de forma coherente. La auditoría comprueba sus huellas, la cantidad de vectores y los límites de tokens. El índice contiene **11.435 vectores de 3.072 dimensiones**, sobre **10.345 textos o fichas distintos**: 6.762 documentales y 3.583 de datos. Una ficha puede ocupar varios fragmentos. Los documentos excluidos por calidad permanecen en el corpus original, sin utilizarse como evidencia recuperable.

Se mantienen `text-embedding-3-large`, `cl100k_base`, hasta **600 tokens por fragmento** y hasta **80 de solapamiento**. Esta fase generó 42 vectores nuevos del corpus y reutilizó los restantes. La búsqueda combina BM25 y coseno mediante RRF, con ventanas separadas para textos y fichas. Los embeddings localizan candidatos; las cifras se extraen mediante consultas SQL parametrizadas. No se vectorizan millones de observaciones para pedir al modelo que adivine una celda.

El único LLM es `gpt-6.2-sol`: interpreta una selección estructurada y redacta con el paquete de evidencias. Puede haber una corrección de citas adicional. Las preguntas nuevas necesitan también un embedding; no es otro LLM generativo. El flujo no garantiza exactamente dos llamadas en todos los casos.

La [página de arquitectura](../web/arquitectura.html), accesible en `/arquitectura` desde el servidor, muestra el orden real: recuperación inicial por código, interpretación, validación, SQL, cálculos, paquete de evidencias, redacción y comprobación. El modelo no dispone de navegación ni herramientas externas durante las respuestas.

## Evaluación: primer resultado y corrección del criterio

Se fijaron 19 preguntas nuevas y se añadieron tres regresiones. El resultado original fue **21/22**. El caso U05 exigía una respuesta numérica para `revenue` de Japón en 2020, aunque el Excel original contiene una ausencia. El asistente se abstuvo correctamente desde el primer intento.

Se conservan el [conjunto original](../data/evaluacion_cierre_unidades.json), sus respuestas y sus referencias. El [conjunto revisado](../data/evaluacion_cierre_unidades_criterios_revisados.json) acepta la abstención de U05 y exige que no se publique una consulta injustificada. El evaluador admite una referencia de ausencia sin obligar a mostrar una tabla vacía **solo cuando todas sus posiciones carecen de dato**. Una prueba rechaza esa excepción si la referencia contiene un valor disponible.

La pasada final obtiene **22/22** reutilizando las mismas respuestas, sin coste adicional. También se conserva la pasada intermedia que corregía solo el estado y seguía exigiendo erróneamente la tabla. No se ha cambiado la pregunta a otro año, completado la ausencia, regenerado una respuesta mejor ni eliminado el fallo inicial del informe.

La [revisión semántica interna de los 22 casos](../data/revision_cierre_unidades.json) comprueba las afirmaciones junto a sus citas. Incluye unidades históricas, fuentes discrepantes de población, rendimientos frente a niveles, datos ausentes, futuro exacto y país fuera de cobertura. **No es una evaluación independiente ni ciega** y no acredita que el asistente nunca alucine.

## Interfaz y ejecución verificadas

La interfaz sirve desde `http://127.0.0.1:8080`. El LLM sigue ejecutándose por API de OpenAI; el servidor local aloja la interfaz, consulta datos y verifica resultados. No requiere GPU.

Ofrece respuestas estructuradas, tablas con valores originales y unidades, notas de comparabilidad, citas desplegables, copia íntegra y descarga en Markdown o JSON. El JSON incluye las consultas y evidencias completas. Cada primera respuesta se archiva en `data/processed/conversaciones/web_<sesion>/`.

La opción de API está desactivada por defecto. Se define un presupuesto por sesión y se muestra consumo o reserva. Una incidencia técnica se presenta como error de ejecución, separada de la falta de evidencia económica. No se reintentan automáticamente solicitudes inciertas ni se envía la clave al navegador.

Se ha probado con Chrome y Playwright en escritorio y móvil: consulta real desde caché, apertura de evidencias, abstención para China fuera de JST, copia íntegra y exportaciones completas. No hubo errores JavaScript ni desbordamiento horizontal móvil. Las capturas y comprobaciones locales están en `tmp/ui/`. Estas pruebas de navegador consumieron **0 USD nuevos**.

Se creó un entorno independiente `.venv_entrega`, se instalaron las dependencias desde PyPI y se ejecutaron **las 223 pruebas**, además de una consulta real desde caché y el bloqueo de comparabilidad japonés. Los datos se compartieron con la instantánea existente: esto verifica instalación y ejecución, no una descarga íntegra desde cero.

## Consumo y reproducción

| Concepto | USD calculados |
| --- | ---: |
| Embeddings, corpus y preguntas | 0,00283569 |
| LLM | 0,46414600 |
| **Total de esta fase** | **0,46698169** |
| Límite anunciado | 1,25 |
| Repetición final desde caché | 0 |

Se cuentan 20 solicitudes de embeddings y 36 al LLM. Los embeddings de preguntas aparecen en dos registros y se cuentan una sola vez. Es un cálculo con `usage` y las tarifas documentadas; no es una factura y no descuenta caché del proveedor, impuestos o cambio de divisa.

Con la instantánea local completa, estos comandos no generan consumo:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe scripts/auditar_preparacion_entrega.py
.\.venv\Scripts\python.exe scripts/evaluar_unidades_territoriales.py --revision cierre_unidades --fecha 2026-12-16 --conjunto data/evaluacion_cierre_unidades_criterios_revisados.json --referencias referencias_criterios_revisados.json --solo-cache --pasada verificacion_final --limite-chat-usd 1.23
.\.venv\Scripts\python.exe scripts/informar_unidades_territoriales.py --revision cierre_unidades
```

Los resultados íntegros están en `data/processed/revision_cierre_unidades/`, excluidos de Git por ser derivados. El [resumen de entrega](../data/resumen_entrega.json) conserva las métricas pequeñas para revisión en el repositorio. Los inventarios, curaciones, preguntas, prompts, código, pruebas e instrucciones sí forman parte de los archivos preparados para Git.

## Qué falta para la entrega final

Quedan las preguntas nuevas del usuario y las cinco consultas reales de la demostración, que todavía no se han recibido. Debe conservarse su primera respuesta antes de modificar el sistema. Las cinco respuestas completas con fuentes se copiarán a la plantilla Excel oficial del profesor; no se sustituyen por respuestas de prueba.

El código, las pruebas y la documentación están publicados en [el repositorio del proyecto](https://github.com/Antonioaguilera2005/Caso_economic_rag). Debe facilitarse el acceso a la instantánea de datos si se quiere ejecutar en otro ordenador. La carpeta Git no incluye automáticamente los GB de JSON, bases e índices. Las instrucciones para trasladar o reconstruir datos están en la [guía de ejecución](23_guion_demo_y_ejecucion.md).

Cero unidades pendientes no elimina las limitaciones de OCR, tablas y figuras sin transcripción validada, cobertura desigual, posibles revisiones de proveedores o rupturas históricas aún no anotadas. La respuesta debe seguir absteniéndose cuando la evidencia disponible no permita sostener lo preguntado.
