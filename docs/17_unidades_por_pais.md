# Unidades monetarias por país en JST

Esta página conserva los resultados de la primera revisión territorial. La ampliación posterior cubre el PIB nominal de los 18 países y se documenta en [PIB nominal de JST: unidades de los 18 países](18_pib_18_paises.md).

**15 de diciembre de 2026.** La revisión incorpora **15 pares de país e indicador**: trece variables monetarias de España, su tipo de cambio `xrusd` y el PIB nominal de Canadá. Catorce series antes bloqueadas por su unidad pueden consultarse para esos países. El tipo de cambio español recibe una identificación más precisa.

Las **24 fichas globales pendientes siguen siendo 24**: cada ficha agrupa varios países y no se da por resuelta al revisar solo uno de ellos. El resto de los países conserva sus restricciones. La aplicación no convierte monedas ni modifica los valores originales.

## Qué se ha documentado

| País e indicadores | Unidad de los valores publicados | Evidencia revisada |
| --- | --- | --- |
| España: `gdp`, `ca`, `imports`, `exports`, `narrowm`, `money`, `revenue`, `expenditure` | Millones de ESP, pesetas como unidad de cuenta histórica | Encabezados específicos de las páginas PDF 155 a 158. |
| España: `tloans`, `tmort`, `thh`, `tbus`, `bdebt` | Millones de ESP | Encabezado de crédito de la página 160 y apartados de las páginas 160 y 161. |
| España: `xrusd` | ESP / USD, sin factor de millones | Apartado y nota de la página PDF 158. |
| Canadá: `gdp` | Miles de millones de CAD | Encabezado de PIB de la página PDF 42. |

Las siete páginas utilizadas se renderizaron y contrastaron visualmente. El registro fija la huella del Excel, la del PDF, la del texto de cada página y las citas que justifican las correspondencias. La validación exige que las citas sigan presentes en las páginas revisadas. No aprueba otras páginas por extensión.

La unidad histórica española se conserva también en fechas posteriores a la adopción del euro. Por ejemplo, el PIB nominal de España en 2020 es **186676439,928 millones de ESP** en esta serie; el de Canadá es **2204,905 miles de millones de CAD**. Son los valores originales: no pueden restarse directamente como cantidades de una misma moneda y escala. El inglés *billions* se traduce aquí como *miles de millones*.

Para `xrusd`, la nota del proveedor identifica la conversión peseta-euro de 166,386 cuando procede. Se conserva incluso su error de redacción «Italian Spanish». El tramo 1966-2020 cita tipos de fin de periodo. Los valores españoles de 2019 y 2020 no se etiquetan como EUR/USD ni como una media anual.

- [Unidades, citas, huellas y límites versionados](../data/jst_unidades_territoriales.json).
- [Validador de la revisión territorial](../scripts/preparar_unidades_territoriales.py).

## Valores y ausencias contrastados

Se han contrastado **31 valores** con las celdas del Excel original, y **dos ausencias** de `tmort` español en 2019 y 2020. Documentar la unidad no crea observaciones ausentes. La auditoría comprueba también que Alemania y Estados Unidos no reciban las unidades revisadas de España o Canadá.

La comparación de Excel exige identidad del patrón binario `float64`, sin tolerancia. Se conservan el literal XML y la grafía del corpus. Doce de los 31 valores tienen grafías decimales distintas que representan exactamente el mismo número tipado de Excel; no se presenta esa comprobación como igualdad decimal literal.

La documentación declara que `tmort` español de 1985 es el promedio de 1984 y 1986 debido a una ruptura de origen desconocido. El Excel conserva **2968760**, mientras que la media decimal de **2067854** y **3869665** es **2968759,5**. Se registra la diferencia de 0,5 y se conserva el original. No se afirma que la causa de esa diferencia esté acreditada ni que el dato interpolado sea una observación directa independiente.

- [Consultas de referencia, celdas y discrepancia de 1985](../data/processed/revision_territorial/referencias.json).
- [Auditoría reproducible sin API](../scripts/preparar_evaluacion_territorial.py).

## Integración en las respuestas

Las fichas generales enumeran las variantes revisadas por país sin adoptar una unidad común. El intérprete recibe esas variantes; al resolver el territorio, el código utiliza la unidad correspondiente. Las consultas SQL siguen utilizando las dimensiones originales mediante `seleccion_original`, de modo que añadir una etiqueta no altera la selección física ni multiplica el número almacenado.

Las evidencias textuales y las exportaciones incluyen tanto la referencia a la definición general como las páginas que justifican la unidad territorial. Las notas de extracción antiguas se conservan; los complementos identifican expresamente qué revisión posterior las completa.

El JSON consolidado incorpora esta revisión dentro de sus metadatos complementarios. Conserva los **15.206.137 registros** y las **12.562.840 observaciones** originales; se verifica la copia de su prefijo byte a byte. El índice mantiene sus **11.394 vectores** y **10.345 documentos o fichas**: se reemplazan 14 representaciones modificadas y se reutilizan 11.380 existentes. Los nuevos textos consumen 4.764 tokens, con fragmentos de hasta 600 tokens y procedencia validada.

## Evaluación

Se fijaron seis preguntas antes de llamar al modelo: PIB español, PIB canadiense, comparación de ambas monedas, tipo de cambio español, interpolación hipotecaria y abstención ante el PIB alemán cuya unidad no se ha revisado. Se añaden tres regresiones anteriores: escala ordinal de Kenia, mediana mundial de inflación y recuperación de la introducción de NBER 6060.

Pasan **9/9 controles**, tanto en la primera pasada como en la repetición final desde caché, y **193 pruebas de código**. La repetición final consume cero. La comprobación de cifras y citas se complementa con lectura interna de las afirmaciones; no constituye una evaluación externa o ciega.

La lectura detectó una mejora de presentación: ahora las tablas enlazan directamente las páginas PDF que acreditan su unidad, las notas antiguas de unidad pendiente se identifican como anteriores a la revisión y las abstenciones muestran su motivo. Se conservó la primera pasada; estas mejoras se comprobaron reutilizando las peticiones compatibles.

El consumo calculado de esta fase es **0,14565192 USD**: **0,00064792 USD** en siete solicitudes de embeddings, incluidas las seis preguntas nuevas, y **0,145004 USD** en doce solicitudes del LLM. La actualización del corpus utiliza 4.764 tokens y **0,00061932 USD**; el resto de los embeddings corresponde a preguntas. Todas las solicitudes están completadas. El cálculo usa los registros de consumo y las tarifas documentadas; no descuenta caché del proveedor ni incluye impuestos o cambio de divisa, y no es una factura.

- [Preguntas y criterios previos](../data/evaluacion_unidades_territoriales.json).
- [Primera pasada conservada](../data/processed/revision_territorial/inicial/resumen.json).
- [Comprobación final desde caché](../data/processed/revision_territorial/verificacion_final/resumen.json).
- [Revisión semántica interna](../data/revision_unidades_territoriales.json).
- [Informe con resultados, huellas y consumo](../data/processed/revision_territorial/informe_final.json).

## Reproducir

Estos comandos no consumen API:

```powershell
.\.venv\Scripts\python.exe scripts/preparar_metadatos.py
.\.venv\Scripts\python.exe scripts/construir_catalogo_textual.py
.\.venv\Scripts\python.exe scripts/preparar_evaluacion_territorial.py
.\.venv\Scripts\python.exe scripts/consolidar_corpus_activo.py
.\.venv\Scripts\python.exe scripts/evaluar_unidades_territoriales.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

El evaluador muestra una previsión local por defecto. `--ejecutar-api` habilita el consumo con la sesión `revision_territorial_2026-12-15` y un límite persistente de 0,44 USD, separado del máximo de 0,01 USD para los embeddings modificados del corpus. El límite conjunto anunciado es 0,45 USD. Las preguntas nuevas consumen embeddings dentro del presupuesto de la sesión de chat; el informe evita contarlos dos veces.

La reconstrucción del índice sigue el orden `construir_busqueda_local.py`, `preparar_vectores_completos.py`, generación de los vectores que falten y `construir_indice_semantico.py`. Las pasadas y referencias anteriores no se sobrescriben si sus entradas han cambiado. `--solo-cache` ejecuta las respuestas compatibles sin nuevos cargos; `informar_unidades_territoriales.py` consolida una revisión ya terminada, sin API.

Quedan las unidades de otros países, las variables todavía sin escala acreditada, los pasajes con OCR pendiente y la evaluación externa. La interfaz continúa aplazada para priorizar la calidad de las respuestas.
