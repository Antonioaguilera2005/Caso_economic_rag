# PIB nominal de JST: unidades de los 18 países

Esta página conserva los resultados de esa revisión. La fase posterior documenta las paridades 0/1 y mejora la selección de notas por país y la validación de códigos: [Paridades: códigos binarios, ceros y ausencias](19_paridades_y_codigos_binarios.md).

**15 de diciembre de 2026.** La revisión amplía las unidades documentadas del PIB nominal de JST de **dos a 18 países**, añadiendo 16 variantes. El registro territorial completo contiene ahora **31 pares de país e indicador**. Se mantiene la revisión anterior de España y Canadá como archivo separado, sin sustituir sus entradas.

La cobertura de 18 economías corresponde a la [Release 6 del proveedor](https://www.macrohistory.net/database/). Las unidades se comprueban en los encabezados de la documentación del mismo original conservado. Se renderizaron y revisaron visualmente las 16 páginas adicionales; las citas y las huellas de página quedan fijadas en el [nuevo complemento de curación](../data/jst_pib_paises_revisados.json).

## Monedas y escalas publicadas

| País | Unidad del PIB nominal almacenado | Página PDF |
| --- | --- | ---: |
| Australia | Millones de AUD | 21 |
| Bélgica | Millones de BEF | 32 |
| Canadá | Miles de millones de CAD | 42, revisión anterior |
| Dinamarca | Miles de millones de DKK | 53 |
| Finlandia | Millones de FIM nuevos | 62 |
| Francia | Miles de millones de FRF nuevos | 71 |
| Alemania | Miles de millones de DM | 85 |
| Irlanda | Millones de IEP | 98 |
| Italia | Miles de millones de ITL | 104 |
| Japón | Billones de JPY | 113 |
| Países Bajos | Millones de NLG | 125 |
| Noruega | Millones de NOK | 135 |
| Portugal | Millones de PTE | 144 |
| España | Millones de ESP | 155, revisión anterior |
| Suecia | Millones de SEK | 164 |
| Suiza | Millones de CHF | 173 |
| Reino Unido | Miles de millones de GBP | 182 |
| Estados Unidos | Miles de millones de USD | 192 |

Se conserva `DM`, el identificador literal del documento, sin presentarlo como un código ISO normalizado. Las monedas históricas se mantienen también en fechas posteriores al euro. Las escalas de las fuentes subyacentes no sustituyen el encabezado de la serie armonizada por JST.

En español, *billions* corresponde a miles de millones y *trillions* a billones. El factor de escala se guarda como metadato descriptivo: la aplicación no multiplica el número ni convierte monedas. La unidad de PIB de un país tampoco se propaga a su cuenta corriente, crédito u otra variable cuya escala no se haya revisado.

## Límites de comparabilidad que se conservan

El capítulo alemán describe empalmes con fuentes de producto nacional neto y producto nacional bruto. El tramo irlandés de 1970-1994 cita una fuente titulada *Expenditure on Gross National Income (excluding FSIM)*, con esa grafía. El capítulo británico señala que no se ajusta la ruptura por Irlanda en 1870-1947. Estas notas se incorporan a las advertencias de la aplicación con sus referencias: documentar la unidad no acredita una definición económica o cobertura territorial constante.

No se construye una comparación de tamaño de economías dividiendo cifras expresadas en monedas distintas. Tampoco se utiliza conocimiento del modelo para convertir el PIB alemán a euros: esa operación no está implementada y no puede presentarse como una conversión realizada por la aplicación.

## Contraste completo con el Excel

Se auditan los **151 periodos anuales de 1870 a 2020 de cada uno de los 18 países**: 2.718 posiciones. Hay **2.641 valores disponibles** y **77 ausencias**, contrastados contra el libro original. El rango de la auditoría describe la fuente; el asistente mantiene su ámbito de preguntas desde 1900.

Las ausencias se distribuyen así: Alemania, 1; Irlanda, 52; Japón, 6; Países Bajos, 12; Noruega, 6. Por ejemplo, documentar la unidad irlandesa no genera un PIB de Irlanda en 1900. No se sustituye una ausencia por cero, por un dato de otro país o por un año próximo.

La igualdad de los valores Excel se exige sobre el patrón binario `float64`, sin tolerancia. Se conservan el literal XML y la grafía del corpus. **1.125 valores** tienen grafías decimales distintas que representan exactamente el mismo número tipado; no se afirma igualdad decimal literal en esos casos. No se corrige ni armoniza ningún valor.

- [Auditoría, celdas, valores, ausencias y referencias fijadas](../data/processed/revision_pib_jst/referencias.json).
- [Programa de contraste completo, sin API](../scripts/auditar_pib_jst.py).

La ficha global de `gdp` queda cubierta para todos sus países mediante unidades territoriales. Sigue careciendo de una unidad monetaria común, porque los países publican monedas y escalas distintas. Por eso se distinguen **24 fichas sin unidad global común** de las **23 fichas que aún tienen revisión de unidades pendiente**. La ficha de PIB ya está documentada por territorio; las demás conservan sus restricciones.

## Evaluación de respuestas y consumo

Se fijaron siete casos antes de llamar al modelo: PIB alemán, escala japonesa, moneda irlandesa, comparación Francia-Italia, conversión a euros no implementada, cuenta corriente alemana sin unidad revisada y PIB irlandés ausente en 1900. Se conservan tres regresiones: escala ordinal de Kenia, mediana mundial de inflación e introducción de NBER 6060.

Pasan **195 pruebas de código** y **10/10 controles de respuesta**, tanto en la primera pasada como en la repetición final desde caché. Los siete casos y las tres regresiones se revisaron internamente. La petición de conversión a euros queda como respuesta parcial; las preguntas por una unidad todavía pendiente o por un periodo ausente mantienen la abstención con su motivo.

La repetición final consume **cero**. El consumo calculado de esta fase es **0,12343626 USD**: **0,00028626 USD** en ocho solicitudes de embeddings, incluidas las siete preguntas nuevas, y **0,123150 USD** en trece solicitudes del LLM. Todas están completadas. Los cuatro vectores nuevos del corpus requieren 1.945 tokens y **0,00025285 USD**; se reutilizan 11.393 vectores. El índice activo contiene **11.397 vectores y 10.345 documentos o fichas**, con fragmentos de hasta 600 tokens y procedencia validada.

El JSON consolidado conserva los **15.206.137 registros** y las **12.562.840 observaciones** originales; esta revisión se incorpora como metadatos complementarios, con copia del prefijo original verificada byte a byte.

Las pruebas de código, las métricas de respuesta, la lectura interna de las afirmaciones y el consumo se registran por separado. Esta revisión no es externa ni ciega y no estima una fiabilidad general. El coste se calcula con el uso declarado y las tarifas documentadas; no descuenta caché del proveedor ni incluye impuestos o cambio de divisa. No es una factura.

- [Preguntas y criterios previos](../data/evaluacion_pib_jst.json).
- [Primera pasada conservada](../data/processed/revision_pib_jst/inicial/resumen.json).
- [Comprobación final desde caché](../data/processed/revision_pib_jst/verificacion_final/resumen.json).
- [Revisión semántica interna](../data/revision_pib_jst.json).
- [Informe de resultados, huellas y consumo](../data/processed/revision_pib_jst/informe_final.json).

## Reproducir

Estos comandos no consumen API:

```powershell
.\.venv\Scripts\python.exe scripts/preparar_metadatos.py
.\.venv\Scripts\python.exe scripts/construir_catalogo_textual.py
.\.venv\Scripts\python.exe scripts/auditar_pib_jst.py
.\.venv\Scripts\python.exe scripts/consolidar_corpus_activo.py
.\.venv\Scripts\python.exe scripts/evaluar_unidades_territoriales.py --revision pib_jst --conjunto data/evaluacion_pib_jst.json
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

El evaluador reutilizable mantiene conjuntos, carpetas y sesiones separados para cada revisión. `--ejecutar-api` habilita expresamente el consumo; `--solo-cache` repite las peticiones compatibles sin nuevos cargos. Se conserva el máximo de 0,44 USD de chat para `revision_pib_jst_2026-12-15`, más un máximo de 0,01 USD para los embeddings del corpus: **0,45 USD como límite conjunto anunciado**.

El índice se reconstruye con `construir_busqueda_local.py`, `preparar_vectores_completos.py`, generación de los vectores que falten y `construir_indice_semantico.py`. El plan valida tokens, offsets y procedencia antes del consumo. El informe se consolida con `informar_unidades_territoriales.py --revision pib_jst`, sin API.

Quedan las unidades de las otras variables y países, el OCR y las tablas todavía pendientes, y la evaluación externa. La interfaz continúa aplazada.
