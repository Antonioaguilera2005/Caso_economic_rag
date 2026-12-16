# Metadatos revisados y búsqueda sobre el conjunto completo

Actualización del **14 de diciembre de 2026**. Esta fase mejora la interpretación de las series y prepara la recuperación sobre todo el contenido admitido. **No ha generado consumo adicional de OpenAI.**

**Continuación posterior del mismo día:** el usuario autorizó ejecutar el plan y ya se completó el índice semántico. El estado y presupuesto de preparación que se describen aquí son históricos. Ver [consumo real, búsqueda y evaluación completa](12_indice_semantico_completo.md).

## Mejoras incorporadas

### Diccionarios oficiales y unidades de JST

Se han descargado ocho diccionarios de Eurostat: `age`, `coicop`, `freq`, `geo`, `na_item`, `sector`, `sex` y `unit`. Contienen **7.302 etiquetas**. Los **642 códigos distintos por dimensión** utilizados por nuestras series tienen correspondencia: 51 territorios, 55 partidas de contabilidad nacional, 6 sectores, 52 unidades, 467 categorías COICOP, 7 grupos de edad, 3 sexos y una frecuencia.

Los códigos originales permanecen disponibles junto a la etiqueta oficial en inglés. Cada diccionario conserva URL, fecha, huella y copia local. El procedimiento sigue la [documentación oficial de Eurostat](https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/sdmx2-1/structure-queries).

Las páginas 6 y 7 del diccionario JST estaban apartadas por el filtro automático de calidad. Se renderizaron y contrastaron visualmente. De ellas se han asociado **54 nombres de variables** y **28 unidades o codificaciones** a los códigos presentes en la versión descargada.

Ejemplos: `unemp` se expresa en porcentaje; `cpi`, como índice 1990=100; y `rgdpmad`, en dólares internacionales de 1990 por habitante, en PPA. Las fórmulas documentales permiten identificar determinadas rentabilidades como razones decimales. Los indicadores binarios describen codificación o calidad y sus variaciones macroeconómicas automáticas quedan bloqueadas.

La tabla escribe `rgdbarro`, mientras que el archivo contiene `rgdpbarro`. Esta correspondencia sigue pendiente. Tampoco se deduce una escala monetaria o porcentual a partir de un nombre ambiguo. Las revisiones de estas dos páginas no aprueban automáticamente otras páginas del documento.

La [curación JST](../data/jst_variables_revisadas.json) fija las huellas del Excel y del PDF, la página y el registro de referencia. Los complementos solo se aplican si coincide la versión del dato de origen.

### Aplicación en las consultas y fichas

Los complementos enriquecen **1.983 de las 3.598 fichas** del catálogo. También se incluyen en las consultas numéricas y en su representación textual. Se mantiene una selección original independiente para ejecutar SQL: completar una unidad o un nombre no puede cambiar las dimensiones con las que se recupera una observación.

Las cifras continúan en el JSON maestro y SQLite. Los complementos se guardan en un derivado JSON enlazado por huellas; **no se han insertado en los registros del JSON maestro de 5,8 GB**. Este conserva su identidad y sus controles anteriores. La preparación de metadatos, las fichas y los índices tienen sus propios controles.

- [Ejemplos legibles con metadatos revisados](../data/processed/ejemplos_metadatos_revisados.txt).
- [Consultas estructuradas, SQL y referencias](../data/processed/consultas_metadatos_revisados.json).
- [Auditoría de etiquetas y unidades pendientes](../data/processed/revision_metadatos.json).
- [Estado de las descargas de diccionarios](../data/estado_metadatos.json).

## Búsqueda completa disponible sin llamadas a la API

Se ha construido un índice SQLite FTS5 con BM25 y un glosario de equivalencias español–inglés. El glosario amplía términos de consulta; no traduce documentos ni aporta evidencia económica.

| Contenido | Cantidad |
| --- | ---: |
| Fragmentos documentales originales representados | 6.282 |
| Textos documentales distintos tras agrupar copias exactas | 6.247 |
| Fichas de indicadores con registros numéricos | 3.581 |
| Fichas de variables categóricas | 2 |
| Entradas distintas en el índice | **9.830** |

Las copias de un texto conservan todas sus referencias. Cada resultado identifica su fuente y los registros de procedencia. Las fichas contienen descripciones y filtros; recuperar una cifra exige consultar una definición concreta en SQLite.

Se excluyen de la búsqueda de datos **15 fichas sin observaciones numéricas**, entre ellas notas metodológicas de Excel que la extracción había catalogado como series. Se conservan en el catálogo para su revisión. Los registros documentales pendientes de calidad continúan apartados.

```powershell
.\.venv\Scripts\python.exe scripts/buscar_corpus.py "pánicos bancarios y Gran Depresión" --tipo documental
.\.venv\Scripts\python.exe scripts/buscar_corpus.py "unemployment rate" --tipo datos --salida-json data/processed/busqueda_desempleo.json
```

El resultado declara `candidatos_requieren_verificacion`. La puntuación BM25 no es una probabilidad de verdad. Una pregunta sobre un valor futuro puede recuperar textos relacionados sin que contengan la respuesta; el buscador no genera una cifra ni una respuesta conversacional.

### Medición sobre el índice completo

Se han reutilizado las ocho parejas positivas del piloto, conservando las referencias previamente definidas. La búsqueda se ejecuta ahora entre las **9.830 entradas**, sin restringir los candidatos a la muestra de 64 fragmentos.

| Idioma | Preguntas positivas | Referencia esperada en primer lugar | Entre las cinco primeras |
| --- | ---: | ---: | ---: |
| Español | 8 | 4/8 | 4/8 |
| Inglés | 8 | 5/8 | 5/8 |

Este resultado describe una búsqueda léxica sobre un corpus mayor. **No se compara directamente con el 16/16 del piloto semántico**, que utilizaba otro método y una muestra reducida con evidencias incorporadas deliberadamente. El conjunto de preguntas es pequeño y conocido; además, otros pasajes válidos pueden no estar anotados como referencia. No se modificaron pesos ni glosario para corregir estos fallos después de medirlos.

- [Métricas y limitaciones](../data/processed/evaluacion_busqueda_local.json).
- [Primeros resultados de las veinte preguntas, incluidos controles](../data/processed/resultados_busqueda_local.json).
- [Control y huellas del índice](../data/processed/control_busqueda_local.json).

## Preparación de la búsqueda semántica y coste siguiente

Está preparado el plan para vectorizar los documentos y las descripciones de indicadores con `text-embedding-3-large`, 3.072 dimensiones y fragmentos de hasta 600 tokens. Las descripciones conservan definiciones y unidades; los listados geográficos completos y las observaciones se resuelven mediante filtros y consultas, sin vectorizar millones de cifras.

| Medición del plan | Resultado |
| --- | ---: |
| Entradas semánticas distintas | 10.678 |
| Vectores reutilizables del piloto | 64 |
| Entradas pendientes | 10.614 |
| Tokens documentales pendientes | 2.698.864 |
| Tokens de descripciones de datos pendientes | 2.015.022 |
| Tokens pendientes totales | **4.713.886** |
| Lotes propuestos, hasta 37.000 tokens | 129 |
| Coste de entrada calculado | **0,61280518 USD** |

La tarifa estándar de **0,13 USD por millón de tokens** se ha vuelto a consultar el 14 de diciembre de 2026 en la [página oficial del modelo](https://developers.openai.com/api/docs/models/text-embedding-3-large). El importe es una estimación de consumo, no una factura; excluye preguntas nuevas, llamadas de chat y posibles ajustes de facturación.

**El plan no se ha ejecutado.** Su preparador no carga la clave ni crea un cliente de API. Comprueba los vectores existentes mediante una conexión de solo lectura. El registro de uso continúa con una solicitud completada, una anterior rechazada y 84 vectores del piloto.

- [Presupuesto y alcance](../data/processed/presupuesto_vectores_completos.json).
- [Plan de entradas, textos, procedencia y lotes](../data/processed/plan_vectores_completos.json).

El siguiente trabajo es ejecutar la generación con un límite global de gasto, registrar cada lote y evaluar recuperación semántica e híbrida sobre el corpus completo. Después corresponde integrar la interpretación de preguntas, las consultas numéricas y la redacción con citas y abstención.

## Limitaciones que siguen abiertas

Quedan **399 fichas numéricas sin unidad asociada de forma verificada**: 25 de JST, 73 de la base de inflación y 301 de WDI. Sus cifras se conservan; los cálculos automáticos siguen bloqueados cuando falta la unidad. Las etiquetas nuevas no armonizan series ni certifican comparabilidad entre proveedores, países o bases.

La extracción documental mantiene **639 páginas señaladas**, 186 filas de tablas HTML pendientes de estructura y 1.268 referencias a figuras sin transcripción validada. Los complementos de JST aprovechan información revisada de dos páginas, sin cambiar en bloque esos estados. Continúan pendientes las seis descargas fallidas, la incorporación de una fuente TXT original y la evaluación conversacional del RAG.

## Reproducir y verificar

```powershell
# Descarga pública de diccionarios ausentes; no usa OpenAI.
.\.venv\Scripts\python.exe scripts/preparar_metadatos.py --descargar --fecha 2026-12-14

# Con los originales y diccionarios ya descargados: operaciones locales.
.\.venv\Scripts\python.exe scripts/construir_catalogo_textual.py
.\.venv\Scripts\python.exe scripts/verificar_mejoras_datos.py
.\.venv\Scripts\python.exe scripts/construir_busqueda_local.py
.\.venv\Scripts\python.exe scripts/evaluar_busqueda_local.py
.\.venv\Scripts\python.exe scripts/preparar_vectores_completos.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Si una descarga remota difiere de su huella registrada, se detiene. Adoptar una nueva versión exige `--descargar --actualizar` y regenerar las fichas, el índice y el plan. Cambiar la versión de JST requiere revisar su correspondencia documental.

**Verificación realizada:** 113 pruebas pasan; 24 cifras adicionales de JST coinciden con sus celdas Excel originales. Se comprueban unidades completadas, selección SQL original, referencias, bloqueo de variaciones binarias, versiones de metadatos, límites de lotes, caché de solo lectura, búsqueda bilingüe, separación de fichas y pasajes y tratamiento seguro de la sintaxis de consulta.
