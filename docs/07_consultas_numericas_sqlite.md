# Series en SQLite y consultas numéricas reproducibles

**Actualización del 14 de diciembre de 2026:** la consolidación principal es el [JSON maestro](09_json_maestro.md). El importador de SQLite ya admite ese JSON y conserva los 32 campos del contrato. La base creada el día 13 sigue siendo utilizable: las cifras y los identificadores se conservan en la migración. El apartado siguiente documenta su construcción original.

Entrega del **13 de diciembre de 2026**. Las series del CSV maestro se incorporan a una base relacional local, conservando las cifras y la procedencia. La aplicación puede seleccionar una definición concreta, consultar sus periodos y calcular cambios mediante código decimal. No se utiliza un LLM para elegir cifras, hacer operaciones o consultar fuentes externas.

## Alcance de esta entrega

| Tabla original persistida | Registros |
| --- | ---: |
| `fuentes` | 70 |
| `series` | 586.791 |
| `metadatos` | 859.909 |
| `observaciones` | 12.562.840 |
| `ausencias` | 716.844 |
| `categorias` | 5.436 |
| Total de registros procedentes del CSV | 14.731.890 |

Los registros de ausencia representan **19.174.748 posiciones sin valor**, sin convertirlas en ceros. Las observaciones proceden de **14 fuentes estadísticas**, con sus versiones y definiciones separadas. La base ocupa aproximadamente **4,1 GB**, incluidos los índices.

Los textos documentales, los fragmentos y las filas Excel de conservación permanecen en sus archivos anteriores. La vista OIT en español sigue identificada como representación auxiliar y no se añade como otro conjunto de observaciones. El CSV maestro continúa siendo la consolidación completa del corpus.

## Archivos

- [series_economicas.sqlite](../data/databases/series_economicas.sqlite): base relacional e índices.
- [control_series_sqlite.csv](../data/databases/control_series_sqlite.csv): huella del CSV de entrada, versiones, conteos y huellas del contenido persistido.
- [validacion_series_sqlite.csv](../data/databases/validacion_series_sqlite.csv): resultado de la comprobación completa de la base.
- [consultas_series/](../data/processed/consultas_series/): ejemplos CSV con referencias, SQL y parámetros reproducibles.
- [validacion_consultas.csv](../data/processed/consultas_series/validacion_consultas.csv): resultados del contraste con los originales y de los casos de rechazo.

La base, sus controles y los resultados de consulta están excluidos de Git. Se versionan los procedimientos de construcción, consulta y verificación. SQLite forma parte de Python; esta etapa no necesita credenciales, GPU ni llamadas de pago.

## Persistencia y verificación

Cada una de las seis tablas principales conserva las **32 columnas del CSV**. Los campos vacíos se representan como `NULL` y vuelven a vacío al comprobarlos. Los campos `valor` y `valor_original` se guardan como **texto**, sin convertirlos a coma flotante binaria ni redondearlos. Se conservan las banderas del proveedor, los estados de preparación y las notas.

Las fuentes se relacionan por `fuente_id`. Las series publicadas tienen una clave compuesta por fuente y `serie_id`; las observaciones que la incluyen deben referirse a una definición existente. Se conservan las categorías monetarias de JST como categorías.

Para los registros JST y Maddison que no tenían `serie_id` en el CSV, `series_directas` construye un catálogo con las dimensiones explícitas —indicador, territorio, frecuencia, unidad, base, sexo, edad y fuente estadística—, citando un registro original de ese grupo. La vista `catalogo_series` permite explorar tanto las series publicadas como esos grupos. El catálogo no cambia las cifras originales ni acredita que dos definiciones sean comparables.

El catálogo directo contiene **1.328 grupos**. Se ha comprobado que todas sus claves, dimensiones, ubicaciones y notas coincidan con los registros originales persistidos.

El constructor trabaja en `series_economicas.sqlite.part`. Comprueba primero el CSV validado, importa por lotes, crea índices y ejecuta:

1. `PRAGMA integrity_check` sobre la base y sus índices.
2. `PRAGMA foreign_key_check` sobre las referencias a fuentes y series.
3. Relectura de **todos los registros de las seis tablas**, comparando sus 32 campos mediante SHA-256 con los leídos del CSV, además de conteos por tipo y fuente.
4. Reconciliación de las ausencias representadas y del catálogo de series directas.

La base definitiva se publica cuando esas comprobaciones terminan correctamente. Las conexiones de consulta se abren en modo de solo lectura y exigen que la ingesta figure como validada. Si se modifica la base con otra herramienta, se debe repetir el verificador antes de confiar en ella.

## Cómo se selecciona una serie

La consulta exige fuente, indicador, territorio o serie identificable y rango temporal. Puede precisar frecuencia, unidad, año base, sexo, edad y fuente estadística. Los códigos de territorio pertenecen a cada proveedor: España es `ESP` en WDI y `ES` en Eurostat. Los nombres se conservan como los publica la fuente; no se traducen códigos por aproximación.

Cuando coinciden varias definiciones, la consulta devuelve un error con sus dimensiones para concretar la selección. No elige la primera, suma sexos o edades ni combina fuentes. También rechaza observaciones repetidas para un mismo periodo dentro de la definición seleccionada y contradicciones entre la observación y su catálogo.

En WDI, las unidades y los nombres que falten en una observación se resuelven desde su serie y el registro `WDISeries.csv` del mismo código. Se conserva la referencia de ese metadato y las notas metodológicas aplicables por territorio y periodo. Las unidades desconocidas permanecen vacías y bloquean los cálculos automáticos.

Cada periodo solicitado tiene un estado explícito:

| `estado_resultado` | Significado |
| --- | --- |
| `disponible` | Hay una observación con el estado de preparación admitido; conserva su valor original, banderas y referencia. No certifica que sea observada en vez de estimada. |
| `dato_ausente` | El proveedor publicó una ausencia, conservada en el CSV. |
| `sin_registro_en_corpus` | No hay observación ni ausencia explícita para ese periodo y definición en los archivos incorporados. |
| `pendiente_revision` | Existe un registro señalado para revisión; su cifra no se entrega como valor disponible. |

La existencia de un valor no garantiza su comparabilidad con otra fuente o periodo. Las notas y banderas del proveedor acompañan la consulta. La recuperación de definiciones y el criterio de abstención se integrarán posteriormente con el LLM.

## Cálculos

`calcular_cambio` utiliza `Decimal` y dos extremos disponibles de la misma selección. Devuelve las dos cifras, la diferencia, las referencias y la fórmula. La diferencia entre porcentajes se etiqueta como puntos porcentuales cuando la unidad lo indica de forma explícita o usa uno de los códigos de porcentaje admitidos. Las demás diferencias conservan su unidad.

La variación relativa se calcula como `(final / inicial - 1) * 100` solo con un valor inicial positivo. Se presenta con seis decimales y redondeo `ROUND_HALF_UP`; las cifras fuente no se redondean. Con un inicial cero o negativo, la variación relativa queda sin calcular. Se puede calcular una diferencia entre extremos aunque falten periodos intermedios; eso no completa la serie ni calcula una media.

Se bloquean los cálculos si falta un extremo válido, la unidad es desconocida o las bases explícitas difieren. Para la tabla INE 65334 se conserva además la base poblacional 2011 hasta 2020T4 y 2021 desde 2021T1: un cambio que atraviese ese límite requiere revisar comparabilidad y no se calcula automáticamente. Esta protección concreta no detecta todas las posibles rupturas metodológicas de todos los proveedores.

El agregado WDI `WLD` se consulta como una serie publicada por el proveedor. En esta entrega no se calculan medias regionales, agregados propios ni crecimientos del PIB a partir de tasas o niveles de definiciones diferentes.

## Ejecución

```powershell
# Construye y verifica toda la base. Requiere el CSV maestro previamente validado:
.\.venv\Scripts\python.exe scripts/construir_base_series.py

# Repite la verificación completa si cambian los datos o se necesita una nueva auditoría:
.\.venv\Scripts\python.exe scripts/validar_base_series.py

# Contrasta cinco consultas con los archivos originales y exporta sus resultados:
.\.venv\Scripts\python.exe scripts/verificar_consultas_series.py

.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

Si una construcción se interrumpe, el archivo `.part` queda sin publicar y el constructor informa de su existencia. Se debe comprobar que ya no hay una construcción ejecutándose antes de eliminar exclusivamente ese archivo temporal y repetir. La base definitiva anterior y los originales se mantienen durante la construcción.

Ejemplo de desempleo anual, estimación nacional de WDI:

```powershell
.\.venv\Scripts\python.exe scripts/consultar_series.py --fuente WB_WDI --indicador SL.UEM.TOTL.NE.ZS --territorio ESP --desde 2008 --hasta 2015 --cambio --salida data/processed/paro_espana.csv
```

Ejemplo de crecimiento anual del PIB real, expresado como porcentaje publicado:

```powershell
.\.venv\Scripts\python.exe scripts/consultar_series.py --fuente WB_WDI --indicador NY.GDP.MKTP.KD.ZG --territorio ESP --desde 2019 --hasta 2023 --salida data/processed/crecimiento_pib_espana.csv
```

Ejemplo de EPA trimestral, especificando todas las clasificaciones relevantes:

```powershell
.\.venv\Scripts\python.exe scripts/consultar_series.py --fuente INE_EPA_PARO_65334 --indicador tasa_paro_EPA --territorio-nombre "Total Nacional" --sexo "Ambos sexos" --edad Total --desde 2008T1 --hasta 2015T4 --salida data/processed/paro_epa_espana.csv
```

Estas herramientas requieren códigos y filtros explícitos. Todavía no interpretan preguntas en lenguaje natural. Los parámetros se enlazan mediante el controlador SQLite; el texto de una pregunta o filtro no se ejecuta como SQL.

## Ejemplos y límites de validación

`verificar_consultas_series.py` contrasta el paro anual español 2008–2015, el crecimiento del PIB español y mundial 2019–2023, la EPA trimestral española 2008–2015 y el PIB por habitante de Maddison 2019–2022 contra sus respectivos originales ZIP, CSV y Excel. Comprueba también el rechazo de un indicador inexistente, una selección ambigua de desempleo de Eurostat y un cálculo entre bases poblacionales distintas.

Cada ejemplo exporta los datos en CSV, las consultas SQL con parámetros y, cuando hay metadatos WDI aplicables, un CSV de definiciones y notas. Los archivos `.parametros.csv` incluyen el número de consulta, nombre, tipo y valor de cada parámetro. La igualdad comprobada con un original garantiza que se ha leído y recuperado esa cifra; no supone un contraste independiente de la estimación económica del proveedor.

La ejecución completa ha terminado correctamente: **54 cifras contrastadas en las cinco consultas**, **tres rechazos esperados** y **63 pruebas automatizadas superadas**. Las pruebas nuevas cubren precisión decimal, referencias, estados de ausencia, ambigüedad, duplicados, periodos antiguos, cambios de base, registros pendientes de revisión, parámetros SQL, acceso de solo lectura y detección de alteraciones en datos y catálogos.

Para inspeccionar resultados concretos:

- [Desempleo anual español 2008–2015, definición nacional WDI](../data/processed/consultas_series/paro_espana_2008_2015.csv).
- [Crecimiento del PIB español 2019–2023](../data/processed/consultas_series/crecimiento_pib_espana_2019_2023.csv).
- [Crecimiento del PIB mundial 2019–2023](../data/processed/consultas_series/crecimiento_pib_mundial_2019_2023.csv).
- [EPA española trimestral 2008–2015](../data/processed/consultas_series/paro_epa_espana_2008_2015_trimestral.csv).
- [PIB por habitante de Maddison, España 2019–2022](../data/processed/consultas_series/pib_habitante_maddison_espana_2019_2022.csv).
- [Cálculo verificado del cambio entre extremos del desempleo anual WDI](../data/processed/consultas_series/cambios_verificados.csv).

El siguiente paso será evaluar una muestra de recuperación documental con embeddings de OpenAI, junto con estas consultas exactas. Seguirán pendientes la interpretación de preguntas por el único LLM, la redacción con citas, la abstención conversacional, la interfaz y la ampliación de la cobertura.
