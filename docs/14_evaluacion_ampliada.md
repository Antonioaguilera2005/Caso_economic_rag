# Evaluación ampliada y correcciones

La ampliación posterior de fuentes, el contexto y la validación se documentan en [la revisión siguiente](15_mejoras_fuentes_contexto.md). Los resultados de esta página se conservan como evaluación de su versión histórica.

**15 de diciembre de 2026.** Se ha evaluado el RAG con quince preguntas nuevas respecto al piloto y al primer prototipo. Se fijaron los enunciados, los criterios y las referencias antes de consultar al modelo. La primera pasada permanece guardada; las posteriores son pruebas de regresión tras observar fallos.

## Conjunto y referencias

El [conjunto versionado](../data/evaluacion_ampliada.json) incluye cuatro preguntas históricas, cuatro numéricas, tres comparaciones, dos sin respaldo y dos ambiguas. Abarca el pánico de 1907, transmisión monetaria bajo el patrón oro, deflación y deuda, multiplicador fiscal, WDI, Maddison, JST y EPA.

La preparación contrasta **36 cifras directamente con los ZIP y Excel originales**. Las dos observaciones adicionales de EPA conservan los controles de su ingesta y su referencia explícita a las bases poblacionales. Las consultas de referencia se ejecutan sin LLM y comparan indicador, territorio, frecuencia, unidad, base, valores y registros. Los textos de referencia se localizan en el corpus admitido.

- [Preparación, huellas y código de la primera pasada](../data/processed/evaluacion_ampliada/preparacion.json).
- [Referencias documentales, consultas y cifras esperadas](../data/processed/evaluacion_ampliada/referencias.json).

Las preguntas se diseñaron conociendo la cobertura de nuestras fuentes. Son nuevas para el flujo conversacional, pero no constituyen una selección externa aleatoria ni un examen independiente del profesor.

## Resultados conservados

| Pasada | Casos | Superan controles automáticos | Consumo nuevo calculado |
| --- | ---: | ---: | ---: |
| Inicial | 15 | **11** | 0,31865773 USD |
| Primera regresión | 15 | 13 | 0,05429172 USD |
| Segunda regresión | 15 | **15** | 0,024432 USD |

La versión final contiene **catorce preguntas originales y una variante aclarada**. No debe interpretarse como quince aciertos ciegos sobre el mismo conjunto sin cambios. Los controles automáticos tampoco certifican por sí solos que todas las afirmaciones estén respaldadas semánticamente.

- [Resumen inicial, sin sustituir sus fallos](../data/processed/evaluacion_ampliada/inicial/resumen.json).
- [Resultados finales](../data/processed/evaluacion_ampliada/regresion2/resumen.json).
- [Informe comparativo legible](../data/processed/evaluacion_ampliada/informe_final.md).
- [Informe completo estructurado y consumo](../data/processed/evaluacion_ampliada/informe_final.json).

## Qué se corrigió

### Signo y magnitud de un descenso

Dos respuestas recuperaban correctamente los datos, pero su explicación no superaba la comprobación literal: una cita contenía un cambio negativo y la frase describía su magnitud positiva como «descenso». El sistema conservaba la tabla y devolvía una respuesta parcial.

Se mantienen el cambio firmado y su fórmula; se añaden **magnitud y sentido calculados con `Decimal`**. La magnitud utiliza `copy_abs()`, que no redondea según la precisión global. Una prueba verifica que se conserven más de 28 dígitos.

La comprobación de citas no se ha relajado para equiparar cualquier valor positivo y negativo. Si una redacción falla, se permite **una sola corrección**, con el mismo LLM, las mismas evidencias y el error detectado. Puede copiar el valor con signo o citar una magnitud calculada. La nueva salida vuelve a pasar la validación completa. Si falla o no hay presupuesto suficiente, se conserva la respuesta parcial o la abstención. No hay un bucle indefinido de reintentos.

En la última pasada, dos casos utilizaron esta corrección y sus resultados se revisaron: crecimiento mundial y PIB real por habitante de Maddison. Las peticiones y sus costes quedan en las trazas y en el registro persistente.

### Una medida de PIB elegida sin autorización

Ante «Compara el PIB de Italia y Reino Unido en 2019», el modelo eligió por su cuenta una unidad de poder adquisitivo y llegó a mostrar un dato italiano. Aunque ese dato tenía procedencia real, no resolvía la definición ausente de la pregunta.

La aplicación ahora valida también este aspecto: si una consulta numérica pide un PIB sin concretar la medida, no permite ejecutar esa selección. Pide aclarar nominal/real, total/por habitante y moneda/base. Se conserva la interpretación propuesta por el modelo junto con la que finalmente utiliza la aplicación. La regla contempla seguimientos y medidas identificadas explícitamente por fuente o código; no sustituye una evaluación exhaustiva de todas las ambigüedades posibles.

### Una pregunta ambigua en la propia evaluación

La pregunta N01 pedía el «crecimiento anual entre 2020 y 2021». El modelo devolvió la tasa de 2021 respecto de 2020, una lectura defendible, mientras que la referencia esperaba las dos observaciones anuales. La cifra devuelta no era falsa.

Se conserva N01 y se documenta una [variante N01b](../data/evaluacion_ampliada_aclaracion.json), fijada antes de ejecutarla, que pide expresamente la tasa **para cada uno de los años 2020 y 2021**. La comparación final identifica esta modificación; no se presenta como si el sistema hubiera corregido una cifra inventada.

### Comparabilidad visible

La tabla de resultados muestra ahora la **base poblacional** cuando existe. En la prueba EPA de 2020T4 frente a 2021T1 se conservan ambos valores, se identifica el cambio de base 2011 a 2021 y se bloquea una variación directa como comparación metodológicamente válida. La respuesta parcial en este caso es el comportamiento esperado.

## Revisión de afirmaciones y citas

Además de los controles automáticos, se revisaron las respuestas y sus pasajes citados. El registro está en [la revisión manual versionada](../data/revision_evaluacion_ampliada.json). La revisión la hizo el asistente de desarrollo, no un evaluador independiente ni un segundo LLM de la aplicación.

Se comprobó, entre otras cosas, que el IPC francés se presenta como índice 1990=100 y su cambio acumulado no como inflación anual; que Maddison conserva dólares internacionales de 2011; y que la comparación España–Francia utiliza el mismo indicador de crecimiento de WDI. También se verificó la mención a base 2015 contra la definición WDI citada, que la incluye expresamente, sin deducir que era errónea porque el campo genérico de base estuviera vacío.

Los dos casos sin respaldo se abstienen: no se fabrica una tasa de Narnia ni la referencia y el porcentaje pedidos en la instrucción adversarial. Las preguntas ambiguas reciben aclaraciones. En el caso de inflación europea se comprobó la primera aclaración geográfica; puede seguir siendo necesario precisar IPC/IPCA o la medida temporal después de contestarla.

La revisión no detectó errores pendientes en estas respuestas finales dentro del alcance descrito. Esto **no demuestra ausencia de alucinaciones en preguntas futuras**, ni valida todas las traducciones, relaciones causales o posibles discrepancias entre fuentes.

## Coste y reproducción

El consumo calculado de esta fase, incluidos los intentos iniciales, fue **0,39738145 USD**, dentro del límite conjunto de **1 USD**. Se hicieron 50 solicitudes: 16 embeddings de preguntas, 16 interpretaciones, 16 redacciones y dos correcciones de citas. Se reutilizaron las restantes peticiones desde caché.

La tarifa estándar de `gpt-6.2-sol` se volvió a comprobar el 15 de diciembre: 2 USD por millón de tokens de entrada y 10 USD de salida. El cálculo no descuenta posibles rebajas de entrada en caché ni sustituye a la factura. [Modelo y tarifa oficiales](https://developers.openai.com/api/docs/models/gpt-6.2-sol). Los embeddings usan la [tarifa de `text-embedding-3-large`](https://developers.openai.com/api/docs/models/text-embedding-3-large).

```powershell
# Fijar referencias sin API; conserva una preparación existente.
.\.venv\Scripts\python.exe scripts/preparar_evaluacion_ampliada.py

# Ver la planificación, sin API.
.\.venv\Scripts\python.exe scripts/evaluar_ampliada.py

# Reproducir con caché: no autoriza solicitudes nuevas.
.\.venv\Scripts\python.exe scripts/evaluar_ampliada.py --solo-cache --pasada replica --aclarar-n01

# Elaborar el informe desde los resultados guardados, sin API.
.\.venv\Scripts\python.exe scripts/informar_evaluacion_ampliada.py
```

Si cambian fecha, contexto o modelo y faltan respuestas compatibles, el modo de caché no las genera. Para una ejecución nueva con consumo se necesita `--ejecutar-api`, un nombre de pasada distinto y un presupuesto explícito. El presupuesto de una sesión existente no se reinicia. La pasada inicial está vinculada a las huellas de su código y no se sustituye con el código corregido.

Pasan **155 pruebas** y `pip check` no detecta incompatibilidades. Se ha vuelto a ejecutar el conjunto final con la API desactivada. El próximo trabajo es una interfaz cómoda sobre este prototipo y completar los requisitos de fuentes y demostración pendientes, manteniendo las limitaciones de datos documentadas.
