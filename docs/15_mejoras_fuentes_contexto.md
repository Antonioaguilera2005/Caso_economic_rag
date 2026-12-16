# Fuentes, tokenización y calidad de respuestas

La revisión posterior de unidades y OCR se conserva en [la fase siguiente](16_unidades_y_ocr.md). Las cifras y controles de esta página describen su versión histórica.

**15 de diciembre de 2026.** Se amplían las fuentes y se revisa el tratamiento de contexto, recuperación y cifras antes de desarrollar la interfaz. Pasan **171 pruebas**. Diez preguntas sobre fuentes nuevas y quince de regresión superan sus controles automáticos; se ha realizado también una revisión interna de sus afirmaciones y citas. El consumo calculado de esta fase es **0,74965731 USD**, dentro del máximo anunciado de 1 USD.

## Fuentes incorporadas

Se han adquirido **10 originales adicionales**, con **513 fragmentos**: siete fuentes en inglés y tres en español. El catálogo completo tiene 81 entradas: 70 originales descargados, siete errores de descarga y cuatro candidatas. Una descarga no certifica por sí sola el contenido.

La [auditoría de archivos actualizada](../data/auditoria_corpus.json) vuelve a comprobar huellas y tamaños de los **70 originales**, unos 608 MB, sin errores de integridad. Reutiliza los análisis completos anteriores cuando coincide la huella y audita los archivos nuevos. Los lectores de la cadena general incorporan también el TXT y la codificación declarada de los HTML; se ha comprobado que el lector compartido reproduce exactamente los registros del TXT ya incorporado.

| Fuente | Aportación al corpus |
| --- | --- |
| [Federal Reserve History: fin de la convertibilidad del dólar](https://www.federalreservehistory.org/essays/gold-convertibility-ends) | Relato institucional sobre la decisión de 1971 y el desmantelamiento de Bretton Woods. |
| [Federal Reserve History: recesión de 1981–1982](https://www.federalreservehistory.org/essays/recession-of-1981-82) | Política de Volcker, expectativas, crédito y recesión. |
| [National Archives: Plan Marshall](https://www.archives.gov/milestone-documents/marshall-plan) | Introducción y transcripción documental sobre reconstrucción europea. |
| [BCE: características técnicas de las OMT](https://www.ecb.europa.eu/press/pr/date/2012/html/pr120906_1.en.html) | Condicionalidad y funcionamiento del marco anunciado. |
| [BCE: Informe Anual 2022 en español](https://www.ecb.europa.eu/press/annual-reports-financial-statements/annual/html/ecb.ar2022~8ae51d163b.es.html) | Oferta, energía, reapertura y política monetaria durante ese año. |
| [Banco de España: historia institucional](https://www.bde.es/wbe/es/sobre-banco/mision/historia-del-banco/) | Contexto español, Plan de Estabilización y evolución del banco. |
| [OMC: aprobación de la adhesión de China](https://www.wto.org/spanish/news_s/pres01_s/pr252_s.htm) | Comunicado original en español; distingue aprobación y entrada posterior. |
| [NBER: Bernanke y James, resumen original](https://www.nber.org/papers/w3488) | Versión legible del resumen sobre patrón oro, deflación y crédito. |
| [NBER: Eichengreen y Temin, resumen original](https://www.nber.org/papers/w6060) | Interpretación de la persistencia del patrón oro. |
| [Keynes: The Economic Consequences of the Peace, TXT de Project Gutenberg](https://www.gutenberg.org/ebooks/15776) | Obra original de 1919 y formato TXT genuino. Se trata como interpretación del autor. |

El intento adicional de adquirir el artículo del FMI sobre la crisis asiática devolvió un error HTTP. Está registrado como pendiente y no se presenta como incorporado. Los resúmenes HTML de NBER no sustituyen por sí solos todo el contenido de los respectivos estudios.

Los originales permanecen en `data/raw/documentos/ampliacion/`. Se registran URL, fecha, tamaño, SHA-256 y codificación. Para NBER se selecciona el bloque del resumen; para National Archives, el bloque documental. Si desaparece un selector, la extracción falla en lugar de aceptar el menú de la página. El HTML antiguo de la OMC se decodifica con su codificación declarada. El TXT conserva posiciones de caracteres y texto original; su cabecera y licencia editorial no se ofrecen como evidencia histórica.

## Un único JSON consolidado

El archivo de entrega actualizado es [corpus_activo.json](../data/processed/corpus_activo.json), de **5.788.607.226 bytes**, con **15.206.137 registros** y **80 objetos de fuente**. Incluye las **12.562.840 observaciones numéricas originales** y los **6.795 fragmentos documentales**. Las 80 fuentes del JSON incluyen las entradas de la instantánea base; no significan 80 originales descargados. El nuevo intento fallido del FMI figura en el catálogo, pero no aporta un objeto documental adquirido.

Se conserva [corpus_maestro.json](../data/processed/corpus_maestro.json) como instantánea validada de la migración anterior. La ampliación se prepara en [ampliacion_documental.json](../data/processed/ampliacion_documental.json) y se incorpora después al JSON consolidado. La recuperación utiliza los derivados de esa misma base y ampliación; las series numéricas siguen en SQLite. El JSON consolidado es la representación completa exportable, no se carga entero en el contexto del LLM.

La consolidación copia el prefijo original byte a byte, añade objetos JSON y recalcula el resumen. Relee la copia del prefijo y la ampliación para comprobar su identidad. Así conserva los literales decimales sin pasarlos por `float`. Esta verificación se apoya en la validación integral previa de la base y en la validación de los objetos añadidos; no se presenta como otra auditoría historiográfica de todos los registros.

- [Control de consolidación y SHA-256](../data/processed/control_corpus_activo.json).
- [Configuración versionada de las fuentes nuevas](../data/ampliacion_fuentes.json).
- [Control de la ampliación y descargas pendientes](../data/processed/control_ampliacion_documental.json).

## Tokenización y contexto

La [auditoría reproducible](../data/processed/mejoras_respuestas/auditoria_tokenizacion.json) comprueba los **6.795 fragmentos**: conteos coherentes, huellas correctas, máximo de **600 tokens**, mediana de 503 y ningún carácter de sustitución Unicode. Los enlaces de procedencia de la ampliación se contrastan con sus registros literales. Hay 285 fragmentos de menos de 80 tokens; incluyen encabezados y secciones cortas, que no se rellenan con texto artificial.

Se conserva el solapamiento de hasta 80 tokens y el tokenizador `cl100k_base`, correspondiente al [modelo de embeddings utilizado](https://developers.openai.com/api/docs/guides/embeddings). El TXT agrupa párrafos por capítulo antes de fragmentar. No se ha demostrado que 600/80 sea la configuración óptima; se mantiene para reutilizar los vectores existentes y evitar cambiar simultáneamente fragmentación y recuperación sin un contraste controlado.

El contexto documental se limita ahora a **9.000 tokens medidos**, incluidos sus metadatos, y un máximo de 16 pasajes enteros. Los documentos y las fichas de datos tienen ventanas de recuperación separadas. Para los primeros candidatos se pueden añadir fragmentos adyacentes del mismo grupo, con sus propias citas y referencias. Nunca se fabrica una cita uniendo páginas o pasajes separados. Solo se omite un texto cuando ya está contenido íntegramente en otro admitido: la semejanza de redacción no permite descartar una negación, cifra o fecha diferente.

La entrada de redacción tiene un límite de 22.000 tokens medidos y una cota adicional de bytes. El conteo con `cl100k_base` es exacto para ese tokenizador; se registra como aproximación al contexto del modelo de chat. El consumo real se calcula con `usage` de la API. Se amplía asimismo el glosario español/inglés con países y expresiones completas; «patrón» aislado no activa la traducción «gold standard».

En las 16 preguntas positivas conocidas del piloto, la referencia prevista sigue entrando en el contexto en **16/16** casos. Entre los primeros cinco pasajes, se mantienen **7/8 en español y 8/8 en inglés**. Estos resultados no demuestran una mejora general del ranking. [Comparación anterior](../data/processed/mejoras_respuestas/recuperacion_antes.json), [comparación final](../data/processed/mejoras_respuestas/recuperacion_despues.json).

## OCR, citas y honestidad

Se excluyen del buscador dos fragmentos concretos de las páginas iniciales de NBER 3488 por OCR ilegible. Sus originales siguen conservados; el resto del estudio no se descarta en bloque. Las exclusiones tienen identificador, huella y motivo en [revision_calidad_documental.json](../data/revision_calidad_documental.json). La ausencia de caracteres de sustitución no garantiza un buen OCR: los errores también pueden estar formados por letras ordinarias.

La validación admite fechas históricas completas respaldadas por documentos. A la vez, exige que **cada cifra estadística** de una afirmación aparezca en una cita SQL de esa misma afirmación. Una cita SQL ajena no legitima un porcentaje tomado de un documento. Se comprueban también la notación científica y el signo menos Unicode; un positivo no puede convertirse en negativo por ese cambio de carácter.

El prompt distingue testimonio, interpretación, anuncio y efectos documentados. Por ejemplo, la crítica de Keynes se atribuye al autor; anunciar las OMT no prueba que se realizaran compras. Sigue usándose un solo LLM para interpretación y redacción, con una corrección de citas acotada. El modelo no dispone de navegación ni herramientas externas; las fuentes se incorporan previamente mediante código.

## Evaluación y coste

| Conjunto | Resultado final |
| --- | ---: |
| Diez preguntas sobre fuentes nuevas, con criterios fijados antes de responder | 10/10 controles |
| Regresión de las quince preguntas anteriores | 15/15 controles |
| Pruebas automáticas de código | 171 superadas |

La regresión conserva la variante **N01b**, que pide explícitamente cada uno de los años 2020 y 2021. No se presenta como una nueva prueba ciega. Las preguntas nuevas se diseñaron conociendo las fuentes. Se ha leído el contenido de las respuestas y sus citas, pero la revisión la realiza el mismo asistente de desarrollo y no es independiente.

La última revisión endurece la selección para conservar posibles contradicciones. Cambió el contexto del caso de EPA, que requirió una nueva redacción: sigue respondiendo parcialmente y bloqueando un cálculo comparable entre bases poblacionales distintas. Se conserva el intento previo de verificación sin API que detectó la petición ausente de caché; no fue un fallo de evidencia económica ni generó consumo. La comprobación final reutiliza las respuestas compatibles.

- [Conjunto nuevo y criterios](../data/evaluacion_mejoras_respuestas.json).
- [Resultados finales de fuentes nuevas](../data/processed/mejoras_respuestas/verificacion_final/resumen.json).
- [Regresión final](../data/processed/evaluacion_ampliada/regresion_mejoras_final/resumen.json).
- [Repetición final de la regresión desde caché: 15/15, consumo nuevo cero](../data/processed/evaluacion_ampliada/comprobacion_final_cache/resumen.json).
- [Revisión interna de los 25 casos](../data/revision_mejoras_respuestas.json).
- [Informe estructurado de calidad, huellas y consumo](../data/processed/mejoras_respuestas/informe_final.json).

El consumo calculado es **0,74965731 USD**: **0,02785731 USD** en embeddings —incluidas diez preguntas— y **0,7218 USD** en llamadas al LLM. Los embeddings de preguntas figuran en dos registros de control y se cuentan una sola vez. Los 512 vectores nuevos del corpus consumieron 213.888 tokens, **0,02780544 USD**; se reutilizaron 10.676 vectores anteriores. Hay **11.188 vectores activos** y **10.340 documentos o fichas** en el índice.

Las tarifas se verificaron en las páginas oficiales del [modelo de embeddings](https://developers.openai.com/api/docs/models/text-embedding-3-large) y de [precios de la API](https://developers.openai.com/api/docs/pricing). El cálculo usa los tokens declarados, sin descontar entradas servidas desde caché del proveedor, impuestos ni conversión de moneda. No es una factura.

## Reproducir

Estos comandos trabajan localmente y no generan cargos:

```powershell
.\.venv\Scripts\python.exe scripts/ampliar_fuentes_documentales.py
.\.venv\Scripts\python.exe scripts/auditar_tokenizacion.py
.\.venv\Scripts\python.exe scripts/consolidar_corpus_activo.py
.\.venv\Scripts\python.exe scripts/evaluar_contexto.py
.\.venv\Scripts\python.exe scripts/informar_mejoras_respuestas.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

`ampliar_fuentes_documentales.py --descargar` realiza descargas públicas. La reconstrucción del índice requiere, en orden, `construir_busqueda_local.py`, `preparar_vectores_completos.py`, la generación de los vectores que falten y `construir_indice_semantico.py`. El generador muestra una previsión sin coste por defecto; `--ejecutar-api` habilita expresamente el consumo con presupuesto persistente. Si se incorporan nuevas versiones, deben regenerarse los controles y repetir las pruebas correspondientes.

## Límites pendientes

Se mantienen las páginas PDF ya señaladas para revisión, tablas y figuras sin transcripción validada y las **399 fichas numéricas con unidad pendiente**. No se han inventado unidades ni corregido OCR mediante conjeturas. Tampoco se ha demostrado cobertura completa de todos los países, periodos y corrientes historiográficas.

La validación literal puede comprobar presencia de citas y números, pero no demuestra por sí sola que cada frase se deduzca de su fuente. La prioridad posterior es una evaluación externa con preguntas variadas y revisión de esos metadatos y contenidos pendientes, conservando las abstenciones cuando no haya respaldo.
