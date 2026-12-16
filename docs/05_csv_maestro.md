# CSV maestro del corpus económico

**Actualización del 14 de diciembre de 2026:** este CSV queda como formato auxiliar e histórico de migración. La consolidación principal es ahora el [JSON maestro único](09_json_maestro.md), que conserva todos sus registros y añade los fragmentos y su procedencia. Los datos y límites documentados a continuación siguen describiendo la extracción de origen.

Preparación iniciada el **13 de diciembre de 2026**, siguiendo la elección de usar un CSV como consolidación principal. Los originales se conservan; no se llama a OpenAI ni se traducen, resumen o inventan contenidos con un LLM.

## Resultado de la consolidación

| Medición | Resultado |
| --- | ---: |
| Originales convertidos | 60 |
| Fuentes catalogadas representadas, incluidas las no disponibles | 70 |
| Registros totales del CSV | 15.203.475 |
| Valores numéricos de tipo `observacion` | 12.562.840 |
| Ausencias representadas | 19.174.748 |
| Registros usados para representar esas ausencias | 716.844 |
| Páginas PDF representadas | 3.379 |
| Registros documentales de tipo `texto` | 11.284 |
| Metadatos de WDI | 859.909 |
| Registros de filas Excel originales, incluidas notas y vistas | 138.383 |
| Filas de la vista OIT en español, no independientes | 317.355 |
| Registros señalados para revisión | 6.008 |
| Tamaño del CSV | 2.715.538.480 bytes |

Las 6.008 señales de revisión comprenden **3.915 valores de OIT con periodo 2027**, **1.268 figuras HTML**, **186 filas de tablas HTML** y **639 páginas PDF**. No todos son errores: señalan contenido cuya interpretación o extracción necesita comprobación. La existencia de una fila con texto extraído tampoco acredita una revisión humana completa.

Los datos de Maddison y JST se reconciliaron también con sus controles: **39.241** valores canónicos en Maddison y **111.546** en JST. Las celdas no nulas recorridas de los tres libros suman **1.120.184**. Las pruebas automatizadas del proyecto suman **37 casos superados** con los originales disponibles.

## Archivos

- `data/processed/corpus_maestro.csv`: archivo completo, con textos, series, notas y procedencia.
- `data/processed/muestra_corpus_maestro.csv`: muestra pequeña de fuentes y tipos de registro para inspeccionar el formato.
- `data/processed/resumen_csv_maestro.csv`: conteos por archivo original.
- `data/processed/control_csv_maestro.csv`: fecha, tamaño, SHA-256 y conteos de construcción.
- `data/processed/validacion_csv_maestro.csv`: resultado de releer y validar el archivo completo.
- `data/processed/csv_partes/`: partes verificadas para reanudar la conversión sin perder el trabajo terminado.

Estos archivos se generan localmente y están excluidos de Git. Se conserva el inventario y el código de construcción. Las condiciones de redistribución dependen de cada fuente.

## Qué significa «limpio» en esta entrega

Se normalizan la codificación, los espacios, la estructura y el separador decimal; se conservan los signos, las cifras originales, los párrafos y las referencias. No se modifican precios, unidades, años base ni definiciones para hacerlas parecer comparables. Los valores ausentes no se convierten en cero.

La extracción PDF usa la API Unicode completa de PDFium. Se corrigió y comprobó una incidencia en la que otra API representaba ciertos guiones de final de línea con un carácter especial. La regresión se prueba sobre una página real del informe BDE 2009. Véase la [documentación del lector](https://pypdfium2.readthedocs.io/en/stable/python_api.html#pypdfium2.PdfTextPage.get_text_bounded).

Un PDF puede ser una fuente documental válida, pero su extracción puede fallar. Convertirlo a CSV no recupera automáticamente las cifras de una imagen o la estructura de una tabla. Cada página se representa y las páginas con poco texto, OCR dudoso o errores quedan señaladas. Los datos cuantitativos de los archivos tabulares se exportan como observaciones; las tablas documentales se conservan como texto pendiente de revisión.

Los estados de calidad describen la extracción y preparación. **No certifican que se hayan leído manualmente todas las fuentes ni contrastado todas las cifras.** El CSV no sustituye los originales para verificar gráficos, fórmulas, notas de formato y maquetación.

## Formato y organización

- Codificación: **UTF-8 con BOM**.
- Separador: **punto y coma**.
- Separador decimal de `valor`: **punto**, sin separadores de miles.
- Comillas CSV estándar: los campos que contienen punto y coma, comillas o saltos de línea quedan entrecomillados.
- Primero aparecen las definiciones de las fuentes; después, los registros agrupados por archivo original y en un orden reproducible.
- Cada observación representa un valor publicado, no un agregado calculado por el conversor.
- Los archivos masivos se procesan por flujo, sin cargarlos completos en memoria.

El número de registros CSV no coincide necesariamente con el de líneas físicas: un campo de texto puede contener saltos de línea. Debe usarse un lector CSV, no dividir el archivo por comas ni por líneas.

Por su tamaño, el CSV completo no cabe en una hoja de Excel. Para inspección rápida se proporciona la muestra. Para consultas completas se recomienda lectura por flujo con Python o importación posterior en SQLite; esta entrega no implementa todavía el motor de consultas ni el RAG.

## Tipos de registro

| `tipo_registro` | Significado | Uso |
| --- | --- | --- |
| `fuente` | Catálogo, ruta del original, URL, fecha, huella y estado de adquisición. | Resolver la procedencia de todos los registros por `fuente_id`. Las candidatas y descargas fallidas no aportan observaciones. |
| `metadato` | Definiciones de indicadores, territorios, metodología, licencias y notas de WDI. | Asociar por fuente, código de indicador, territorio y periodo cuando corresponda. |
| `serie` | Identidad, dimensiones y ubicación de una serie en el archivo original. | Resolver `serie_id` dentro de la misma fuente. |
| `observacion` | Valor numérico finito con periodo y contexto. | Es el tipo que se utiliza para consultar cifras. Conservar su definición y versión. |
| `ausencia` | Uno o más periodos sin valor publicado. | Nunca sumarlos ni sustituirlos por cero. |
| `categoria` | Atributo no numérico, como `peg_type` o `peg_base` de JST. | Conservarlo como categoría; no tratarlo como magnitud. |
| `texto` | Página PDF o bloque de contenido HTML. | Recuperación documental, teniendo en cuenta `estado_calidad`. |
| `tabla_documental` | Fila de una tabla HTML conservada como texto. | Revisar su estructura antes de usarla como evidencia numérica. |
| `fila_excel_original` | Celdas no vacías de una fila Excel, con coordenadas de columna. | Conserva las notas, vistas alternativas y fórmulas como texto. No sumar como nuevas observaciones. |
| `vista_auxiliar` | Exportación OIT con etiquetas en español. | Es una vista de `ILO_PARO`; no es una segunda fuente de observaciones independientes. |
| `enlace` | Referencia externa encontrada en el contenido HTML. | Localizar documentación y referencias del original. |
| `figura` | Referencia a una imagen o figura HTML y su texto alternativo disponible. | Requiere revisión; no se han transcrito automáticamente sus datos. |
| `incidencia` | Página no extraíble, fórmula no evaluada o dato no interpretable como número. | Revisar el original; no utilizar como observación validada. |

## Diccionario de columnas

| Columna | Contenido |
| --- | --- |
| `registro_id` | Identificador reproducible: fuente y número de registro. |
| `tipo_registro` | Tipo definido en la tabla anterior. |
| `fuente_id` | Enlace con la fila `fuente` del mismo CSV. |
| `serie_id` | Enlace con la fila `serie` de esa fuente, cuando se usa. |
| `ubicacion` | Página física, bloque HTML, miembro ZIP o fila/columna/hoja. Si se hereda de una serie, consultar su fila `serie`. |
| `indicador_codigo` | Código original del indicador o variable. |
| `indicador_nombre` | Nombre original cuando está disponible; puede heredarse de los metadatos o la serie. |
| `territorio_codigo` | Código original; no todos representan países. |
| `territorio_nombre` | Nombre del proveedor, cuando está disponible. |
| `periodo` | Año, trimestre, mes o rango/lista de ausencias. |
| `frecuencia` | `A` anual, `T` trimestral, `M` mensual o código original. |
| `unidad` | Unidad o tipo original cuando está identificado. Un vacío no significa que todas las series compartan unidad. |
| `anio_base` | Base explícita disponible; no se supone una base común entre proveedores. |
| `valor` | Número con punto decimal, sin redondeo deliberado añadido. |
| `valor_original` | Representación recibida antes de normalizar separador decimal y banderas; también conserva categorías y fórmulas cuando corresponde. |
| `banderas` | Estados o marcas originales del proveedor. |
| `cantidad` | Número de ausencias representadas por un registro `ausencia`. |
| `sexo` | Clasificación original de sexo. |
| `edad` | Clasificación original de edad. |
| `fuente_estadistica` | Fuente o encuesta dentro de una base, especialmente OIT. |
| `atributo` | Tipo de bloque, archivo de metadatos u hoja de procedencia. |
| `texto` | Texto limpio, notas o descripción del registro. |
| `texto_original` | Texto de página PDF previo a la limpieza, para auditar cambios. |
| `estado_calidad` | Estado de adquisición, extracción o revisión; no equivale a validación económica completa. |
| `referencia` | Encabezado de sección, enlace, original duplicado o referencia adicional, según el tipo. |
| `titulo` | Título del recurso en la fila de fuente. |
| `institucion` | Institución de procedencia. |
| `url_origen` | Página canónica de procedencia. |
| `fecha_descarga` | Fecha registrada de adquisición, no fecha de conversión. |
| `sha256_origen` | Huella del archivo original. |
| `idioma` | Idioma original del recurso. |
| `notas` | Límites, advertencias o interpretación del registro. |

Las columnas comunes se dejan vacías cuando no corresponden a ese tipo de fila. Para evitar repetir títulos, URLs y huellas millones de veces, esa información aparece una vez en la fila `fuente`. Las observaciones de WDI heredan nombres y metodología de sus registros de indicador, territorio y serie. El archivo sigue siendo autosuficiente para resolver esas referencias.

## Ausencias sin generar millones de filas vacías

En matrices extensas se agrupan las ausencias que comparten marcador original y bandera. Por ejemplo:

```text
periodo = 1960..1965|1968|1970..1972
cantidad = 10
valor = [vacío]
```

Los extremos son inclusivos y `|` separa rangos o periodos. No implica datos en los años intermedios que no aparecen. También se admiten rangos mensuales y trimestrales, como `2020T4..2021T1`. La columna `cantidad` se comprueba de nuevo en el validador independiente.

## Decisiones para evitar información engañosa

- Se conservan todos los indicadores y ámbitos de WDI, junto con los otros cinco CSV de notas y metadatos incluidos en su ZIP.
- Las banderas de Eurostat se mantienen literalmente. Sus códigos de unidades y sectores requieren consultar la metodología; no se convierten a una definición común por similitud de nombre.
- Se conservan las distintas fuentes, edades y sexos de OIT. Los periodos futuros se señalan; una fecha pasada tampoco acredita por sí sola que un valor sea observado en vez de estimado.
- La vista OIT en español tiene tipo `vista_auxiliar` y referencia `ILO_PARO` para evitar contar dos veces sus cifras.
- Las tablas EPA 4247 y 65334 conservan identificadores de fuente distintos. No se concatenan como una serie homogénea: cambian versiones y bases poblacionales.
- En Excel se conservan las filas originales, incluidas las hojas de notas y vistas alternativas. Las observaciones canónicas se tipan aparte; no se deben sumar las dos representaciones.
- Maddison conserva todos los años del original, incluidos los anteriores a 1900. Las consultas futuras deberán aplicar el alcance temporal pertinente. La población está expresada en miles de personas y el PIB por habitante mantiene la referencia publicada de 2011.
- JST conserva todas sus variables y categorías. Las unidades no se inventan: donde no están asociadas de forma comprobada, se deja constancia de que hay que consultar su documentación.
- Los textos dudosos permanecen visibles y marcados. No se mezclan automáticamente con evidencia documental ya comprobada.

## Construcción y verificación

```powershell
.\.venv\Scripts\python.exe scripts/construir_csv_maestro.py --fecha 2026-12-13
.\.venv\Scripts\python.exe scripts/validar_csv_maestro.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

La construcción comprueba la huella y el tamaño de cada original. Reutiliza partes únicamente cuando coinciden las huellas y el código de conversión. Los conteos de WDI, Eurostat, OIT e INE se reconcilian con la auditoría previa de los mismos archivos; se comprueba que todos los PDF tengan un registro por página y que se recorran las celdas no nulas de todos los libros.

El validador vuelve a leer **todo** el CSV: verifica cabecera, número de columnas, fuentes, secuencia de identificadores, referencias a series, finitud de cifras, ausencias y conteos finales. La sustitución del CSV final se realiza después de construir las partes, mediante un archivo temporal; los originales no se sobrescriben.

## Lectura por flujo

Ejemplo para inspeccionar observaciones sin cargar el archivo entero:

```python
import csv

csv.field_size_limit(2**31 - 1)
with open("data/processed/corpus_maestro.csv", encoding="utf-8-sig", newline="") as archivo:
    for fila in csv.DictReader(archivo, delimiter=";"):
        if (fila["tipo_registro"] == "observacion"
                and fila["fuente_id"] == "WB_WDI"
                and fila["territorio_codigo"] == "ESP"
                and fila["indicador_codigo"] == "SL.UEM.TOTL.NE.ZS"
                and "2008" <= fila["periodo"] <= "2015"):
            print(fila["periodo"], fila["valor"])
```

Este ejemplo selecciona una definición concreta de desempleo. No mezcla estimaciones nacionales y modelizadas, ni calcula una media de series distintas.
