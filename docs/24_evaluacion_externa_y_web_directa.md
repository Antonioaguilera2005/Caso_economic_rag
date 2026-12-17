# Evaluación externa y web conectada directamente a la API

> Registro histórico de la primera fase del 17 de diciembre. El [estado posterior y sus pendientes](25_recuperacion_por_aspectos_y_cobertura.md) conserva nuevas mejoras y otra evaluación.

**17 de diciembre de 2026.** La revisión utiliza las 30 preguntas de `puntuar_externas_30.md`. El archivo también incluía respuestas de otro sistema: se conservaron aparte y no se incorporaron al índice ni al contexto de respuesta. Su orientación no se considera verdad de referencia automática.

## Resultado medido

Se conserva una evaluación inicial completa de una misma versión, anterior a las mejoras, y la pasada final `final_cierre`. Las interrupciones de conexión y los rechazos por crédito se mantienen como incidencias técnicas; no se puntúan como abstenciones económicas. Dos solicitudes de redacción sin confirmación mantienen su reserva de consumo.

| Medida | Antes | Después |
| --- | ---: | ---: |
| Completitud, 30 casos | 35/60 | 44/60 |
| Honestidad, 30 casos | 57/60 | 59/60 |
| Casos con afirmaciones económicas evaluables | 19 | 23 |
| Pruebas de código superadas | 223 en la fase anterior | 243 |

Las afirmaciones revisadas se juzgaron correctas y respaldadas en ambos grupos evaluables; las abstenciones sin contenido no reciben puntos de corrección/fidelidad y tienen denominador separado. No se convierte esta medición en una nota única ni en una garantía de ausencia de alucinaciones. Las preguntas eran conocidas al corregir el sistema, por lo que la repetición no constituye una prueba independiente de generalización.

Los estados de las 30 respuestas finales son 18 `respondida`, 5 `parcial`, 3 `aclaracion` y 4 `sin_evidencia`. Esos estados no sustituyen la revisión semántica: por ejemplo, la respuesta china conserva un pasaje fiel de 2013 pero no resuelve las reformas de 1978 ni la evolución del PIB por habitante.

- [Revisión por pregunta y respuestas íntegras anteriores y finales](evaluaciones/revision_externas30.md).
- [Preguntas y origen del archivo](../data/evaluacion_externas30.json).
- [Puntuación manual y justificación](../data/revision_externas30.json).
- [Resumen, coste y huellas de código y datos](../data/resumen_externas30.json).

## Recuperación y arquitectura

El modelo interpreta candidatos enriquecidos con la disponibilidad real por país, año y dimensiones. Esa fase no recibe valores de observaciones. Después, el código valida la selección y ejecuta SQL parametrizado. Esto corrige la elección de JST para Grecia y distingue el sector de administraciones públicas S13 de otros sectores Eurostat. Los alias resuelven Corea del Sur como KOR y Grecia en sus códigos de cada proveedor. Si se pide expresamente JST y no existe el país, no se sustituye silenciosamente la fuente.

El índice mantiene 11.435 vectores de 3.072 dimensiones sobre 10.345 textos o fichas. Se han verificado su huella, la coherencia de las entradas y los límites de 600 tokens y hasta 80 de solapamiento. Las mejoras de hoy actúan en selección, interpretación de metadatos y cálculos; no se afirma haber regenerado o añadido miles de embeddings. El documento metodológico descargado se usa como respaldo de una curación revisada, no como un texto nuevo enteramente indexado.

El PIB real total de Maddison se deriva como PIB por habitante por población de la misma fuente, país y periodo. La población está en miles de personas y el PIB por habitante en dólares internacionales de 2011: el producto queda en miles de dólares internacionales de 2011. Se guardan las dos consultas y las referencias de cada insumo. No se crean observaciones físicas del proveedor ni se interpolan huecos.

Con niveles reales anuales positivos y completos, el código calcula por separado la media aritmética de tasas interanuales y la tasa anual compuesta (CAGR). Se bloquean series incompletas, tasas usadas como niveles, valores no positivos o notas de comparabilidad distintas. El resultado japonés 1955–1973 usa 19 niveles y 18 variaciones; las medias se redondean explícitamente a 12 decimales con Decimal. La precisión de cálculo no convierte los niveles históricos estimados en valores exactos de la realidad.

## Unidad de las tasas de inflación

El Excel original usa el campo `Indicator Type` con etiquetas `Inflation` o `Rate`. Son tipos, no unidades físicas. Se documenta `%` para seis medidas anuales, manteniendo el número y la etiqueta física original para la consulta. La regla solo se aplica a la huella exacta del Excel revisado; no se extiende a índices mensuales.

El respaldo combina las celdas `(percent)` de los agregados en el Excel actual con la metodología de la [base de inflación del Banco Mundial](https://documents1.worldbank.org/curated/en/287091627411399489/pdf/One-Stop-Source-A-Global-Database-of-Inflation.pdf): tabla 3, página PDF 25, y figura 1, página PDF 31. El artículo es de 2021 y el archivo de datos se descargó en 2026; no se trasladan cifras, cobertura ni toda la clasificación histórica de variables. Las páginas se renderizaron e inspeccionaron. La regla y las huellas están en [etiqueta_inflacion_revisada.json](../data/etiqueta_inflacion_revisada.json).

La inflación argentina de 1989 pasa a recuperarse desde `hcpi_a`: 3079,81005859375 %, promedio anual, registro `WB_INFLACION:81482`. No se confunde con una tasa diciembre contra diciembre. Una prueba de integración verifica consulta real en una base sintética, unidad de salida, conservación del valor y rechazo de contradicciones en la dimensión original.

## Honestidad y carencias

Un borrador que declara un faltante ya no se muestra como respuesta completa. La limitación se conserva en pantalla y exportación, incluso si el modelo propuso un estado incoherente. Cuando hay una pregunta histórica y una serie aún ambigua, se permite conservar la parte respaldada e indicar exactamente qué definición falta, respetando lo que el usuario ya especificó.

Queda mejorar la recuperación documental de las reformas chinas, Nigeria en 1986 y las instituciones japonesas; completar el paro comparado español y griego y las series de algunas respuestas cualitativas; contrastar medidas/proveedores de inflación; y ampliar antecedentes históricos de la unión monetaria. La pregunta de exportaciones chilenas pide aclarar volumen frente a valor monetario: tener USD corrientes no autoriza a presentarlos como volumen físico.

El criterio externo sobre Brasil se revisa críticamente: una comparación nominal etiquetada no es matemáticamente inválida. La respuesta debe distinguir nominal y real y explicar sus límites; el contexto inflacionario y monetario todavía puede mejorarse. Tampoco una ausencia local demuestra que un dato nunca haya existido en ninguna fuente.

## Interfaz, API y validación

La web se inicia con `python scripts/servidor_web.py --puerto 8080`. Usa la clave del servidor al enviar, sin activación ni límite financiero por sesión. La clave no se envía al navegador. Hay citas desplegables, tablas con valores originales, copia completa y exportación Markdown/JSON. Las pruebas visuales cubren escritorio y móvil; se inspeccionaron las capturas.

Una prueba adicional utiliza navegador, servidor y API reales, sin interceptar el chat: una pregunta nueva por Grecia en 2011 obtiene 175,1 % del PIB, despliega su cita y verifica la exportación íntegra. La prueba visual previa simulaba solo el transporte HTTP con una respuesta real archivada; se distingue de esta comprobación de extremo a extremo.

Se distinguen saldo agotado, límites de gasto del proveedor, frecuencia temporal y autenticación, según la [documentación de errores de OpenAI](https://developers.openai.com/api/docs/guides/error-codes). Un error de crédito no se presenta como falta de evidencia económica. No se repiten automáticamente solicitudes cuyo envío o respuesta puedan haber sido aceptados: solo se permite un reintento acotado ante un fallo comprobado de conexión previa al envío.

Consumo confirmado calculado de esta fase y su prueba web: **1,84896626 USD**, más **0,2429275 USD de reservas sin confirmación**. No es una factura ni el saldo disponible. La API volvió a aceptar solicitudes tras la recarga; los errores anteriores siguen registrados.

## Repetir la verificación

```powershell
# Sin consumo:
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe scripts/auditar_preparacion_entrega.py

# Puede consumir API; usar un nombre nuevo si cambió el código:
.\.venv\Scripts\python.exe scripts/evaluar_externas30.py --pasada nueva_revision --ejecutar-api
```

El evaluador conserva una única primera respuesta completa por caso y pasada, con código, entradas, consultas, evidencias y errores. Rechaza mezclar distintas versiones en la misma carpeta. El límite técnico del evaluador es muy superior al lote previsto; no es una opción o barrera de la web. `informar_externas30.py` recompone el informe desde los resultados locales y las notas manuales sin consumir API; comprueba que las huellas del código siguen correspondiendo a la pasada evaluada.

Los originales, bases, cachés e índices siguen fuera de Git. La [guía de ejecución](23_guion_demo_y_ejecucion.md) indica qué trasladar a otro equipo. La plantilla oficial y sus cinco preguntas desconocidas siguen pendientes: las 30 pruebas no las sustituyen.
