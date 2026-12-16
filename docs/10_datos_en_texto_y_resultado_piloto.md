# Datos en texto y primer piloto real

Actualización del **14 de diciembre de 2026**. El usuario aclaró que la dificultad se refería a interpretar bases de datos sin contexto. Se añade una representación textual de sus definiciones y resultados. Los controles de extracción PDF se mantienen porque sus incidencias de OCR ya estaban identificadas.

Ampliación posterior del mismo día: los [metadatos revisados y la búsqueda completa](11_mejoras_metadatos_y_busqueda_completa.md) añaden etiquetas oficiales, unidades JST, una evaluación sobre todo el índice y el presupuesto semántico actualizado. Las 98 pruebas descritas al final de este documento corresponden a esta fase inicial; el total posterior es de 113.

## Qué significa pasar una base de datos a texto

Se mantienen tres representaciones relacionadas:

1. **JSON maestro y SQLite:** conservan cifras, unidades, códigos, periodos, banderas e identificadores originales. Los cálculos y filtros se resuelven mediante código.
2. **Fichas descriptivas:** explican qué contiene cada indicador, sus unidades, frecuencia, clasificaciones, territorios, cobertura y referencias. Sirven para localizar posibles datos y concretar una consulta.
3. **Evidencia textual de una consulta:** presenta los valores recuperados con sus etiquetas, unidades, periodos y citas. Este texto puede entregarse posteriormente al único LLM para que redacte con contexto.

Las frases se construyen mediante plantillas deterministas. No se utiliza una API para interpretar o reescribir millones de cifras durante la preparación, ni se convierten porcentajes, bases o definiciones por similitud de nombre.

## Catálogo textual preparado

| Medición | Resultado |
| --- | ---: |
| Fichas por fuente, indicador, unidad, frecuencia y base | 3.598 |
| Variantes de serie representadas | 588.119 |
| Observaciones cuya cobertura se reconcilia | 12.562.840 |
| Fichas con registros numéricos | 3.581 |
| Fichas categóricas | 2 |
| Fichas solo catalogadas, sin observaciones numéricas | 15 |

Archivos:

- [Muestra legible de fichas](../data/processed/muestra_catalogo_textual.txt).
- [Muestra estructurada de fichas](../data/processed/muestra_catalogo_textual.json).
- [Catálogo completo en TXT](../data/processed/catalogo_datos_textual.txt), aproximadamente 20 MB.
- [Catálogo completo en JSON](../data/processed/catalogo_datos_textual.json), aproximadamente 73 MB.
- [Control de cobertura y huellas](../data/processed/control_catalogo_textual.json).

Una ficha agrupa variantes de un indicador, **no una serie homogénea ya seleccionada**. Conserva los posibles territorios y las clasificaciones de sexo, edad y fuente estadística. En Eurostat también se mantienen las demás dimensiones originales, como sector o posición financiera cuando estén presentes. Cuando no basta con los filtros expuestos, debe concretarse el `serie_id` original.

Las coberturas temporal y numérica de las fichas son globales para sus variantes. No acreditan valores continuos en cada país o clasificación. Se identifican los registros con estados de revisión y las fichas sin valores. Las categorías de régimen monetario de JST no se presentan como magnitudes numéricas.

Los nombres, códigos y definiciones originales se conservan en su idioma. Los encabezados explicativos están en español. Si falta un nombre, unidad o base asociada, se indica; no se inventa una etiqueta. En WDI se utilizan los metadatos `WDISeries.csv`, con su referencia, para completar las unidades disponibles.

```powershell
# Operación local, sin llamadas a la API:
.\.venv\Scripts\python.exe scripts/construir_catalogo_textual.py
```

Estas fichas son un derivado adicional del corpus y de SQLite; el JSON maestro conserva sus datos originales. **Las fichas nuevas todavía no se han enviado a embeddings.** Su fragmentación, evaluación e indexación requerirán un presupuesto propio antes de llamar a la API.

## Resultados numéricos en texto

Las consultas ahora devuelven un campo `texto_evidencia`. Incluye indicador, territorio, fuente, frecuencia, unidad, base explícita, filtros, valores por periodo, estado, banderas, referencias y notas. Se distingue entre cero, ausencia explícita, falta de registro y contenido pendiente de revisión.

Para lectura en español se utiliza coma decimal, conservando todos los dígitos de la cifra recuperada. La representación estructurada original y los cálculos `Decimal` no se modifican. Las unidades desconocidas quedan señaladas y siguen bloqueando los cálculos automáticos.

- [Desempleo español anual 2008–2015, definición nacional WDI](../data/processed/consultas_series/paro_espana_2008_2015.txt).
- [Crecimiento del PIB español 2019–2023](../data/processed/consultas_series/crecimiento_pib_espana_2019_2023.txt).
- [Crecimiento del PIB mundial 2019–2023](../data/processed/consultas_series/crecimiento_pib_mundial_2019_2023.txt).
- [EPA española trimestral 2008–2015](../data/processed/consultas_series/paro_epa_espana_2008_2015_trimestral.txt).
- [PIB por habitante de Maddison](../data/processed/consultas_series/pib_habitante_maddison_espana_2019_2022.txt).

```powershell
.\.venv\Scripts\python.exe scripts/consultar_series.py --fuente WB_WDI --indicador SL.UEM.TOTL.NE.ZS --territorio ESP --desde 2008 --hasta 2015 --formato texto --salida-texto data/processed/paro_espana_legible.txt
```

Los cinco ejemplos se han vuelto a contrastar contra sus ZIP, CSV y Excel originales: **54 cifras coincidentes**. La nueva capa no añade respuestas causales, estimaciones ni cifras que no devuelva la consulta reproducible.

## Prueba real de OpenAI

La primera configuración de clave fue rechazada por autenticación. Ese resultado no permitía determinar si existía crédito disponible. Después de guardar la configuración actualizada, OpenAI completó la solicitud de embeddings.

| Medición | Resultado |
| --- | ---: |
| Modelo | `text-embedding-3-large` |
| Vectores guardados | 84: 64 documentos y 20 preguntas |
| Solicitudes completadas | 1 |
| Intentos previos rechazados | 1 |
| Tokens de uso informados por OpenAI | 30.548 |
| Coste calculado con la tarifa consultada | 0,00397124 USD |

La tarifa estándar verificada es **0,13 USD por millón de tokens de entrada**. El coste indicado se calcula a partir del uso informado y no sustituye la factura o los ajustes de la cuenta. [Tarifa oficial del modelo](https://developers.openai.com/api/docs/models/text-embedding-3-large).

La muestra contiene ocho pares de preguntas positivas español–inglés, dos controles sobre un valor futuro exacto y dos preguntas numéricas que deben ir a SQLite. Las evidencias de referencia se incorporaron deliberadamente a la muestra: es una prueba de diagnóstico de 64 fragmentos, no una evaluación ciega del corpus completo.

| Idioma de pregunta | Positivas | Acierto primero | Acierto entre cinco | Rango recíproco medio |
| --- | ---: | ---: | ---: | ---: |
| Español | 8 | 8/8 | 8/8 | 1 |
| Inglés | 8 | 8/8 | 8/8 | 1 |

- [Resultados recuperados y referencias](../data/processed/piloto_recuperacion/recuperados.csv).
- [Métricas por pregunta](../data/processed/piloto_recuperacion/metricas.csv).
- [Resumen por idioma](../data/processed/piloto_recuperacion/resumen_metricas.csv).
- [Uso de API registrado](../data/processed/piloto_recuperacion/uso_api.csv).
- [Informe estructurado](../data/processed/piloto_recuperacion/informe_resultado.json).

Los controles también devuelven vecinos semánticos aunque esos pasajes no resuelvan la pregunta. Por tanto, este resultado no demuestra abstención ni permite fijar un umbral fiable. Tampoco mide respuestas redactadas por el LLM. Sigue pendiente evaluar el corpus completo, la selección de indicadores y la generación con citas.

La evaluación se ha repetido desde la caché sin nuevas solicitudes:

```powershell
.\.venv\Scripts\python.exe scripts/evaluar_piloto_recuperacion.py --solo-cache
```

## Verificación local

Las **98 pruebas del proyecto pasan**. Los nuevos casos cubren precisión y citas en el texto, distinción de estados, unidades pendientes, bases poblacionales, notas metodológicas y clasificación de fichas sin valores o categóricas. También comprueban que las variantes con dimensiones distintas no se presenten como una selección única.

La creación de fichas y la serialización de consultas no consumen API. Esta entrega no ha vectorizado el catálogo nuevo ni el resto de los documentos; el uso real corresponde únicamente a la muestra del piloto.
