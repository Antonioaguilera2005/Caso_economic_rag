# Fragmentos documentales para preparar la recuperación

**Actualización del 14 de diciembre de 2026:** los fragmentos y sus referencias también están incorporados al [JSON maestro](09_json_maestro.md). Los CSV de trabajo se conservan y la preparación documental prefiere el JSON validado. La entrega del día 13 descrita a continuación conserva su historial de construcción y límites.

Entrega del **13 de diciembre de 2026**. Se completa la fragmentación del texto del CSV maestro. Los archivos siguen siendo CSV, se conservan los originales y no se envía contenido a OpenAI. Todavía faltan la consulta relacional de cifras, los embeddings, la evaluación de recuperación y la generación de respuestas.

## Resultado

| Medición | Resultado |
| --- | ---: |
| Registros del CSV maestro examinados | 15.203.475 |
| Registros de la base documental, incluidas 70 definiciones de fuentes | 12.808 |
| Registros de texto admitidos por su estado de extracción | 10.645 |
| Grupos de páginas o secciones | 3.367 |
| Fragmentos candidatos | 6.282 |
| Fuentes con fragmentos | 42 |
| Cuerpos de fragmento diferentes | 6.247 |
| Relaciones entre fragmentos y registros originales | 14.260 |
| Tokens de los grupos antes de fragmentar | 2.500.246 |
| Tokens de los fragmentos, incluido el solapamiento | 2.730.864 |
| Máximo observado por fragmento | 600 tokens |
| Registros apartados para revisión | 2.093 |

Los 2.093 registros para revisión son **639 páginas PDF** —540 con OCR dudoso, 48 con poco texto y 51 sin texto extraíble—, **186 filas de tablas HTML** y **1.268 figuras HTML**. Siguen disponibles en el CSV maestro y en la base documental. Las 3.915 observaciones OIT de 2027 señaladas en la entrega anterior permanecen en la parte numérica; no se han convertido en evidencia textual.

«Candidato» significa que el texto superó el filtro de extracción, no que un especialista haya validado su interpretación o que contenga la respuesta a una pregunta. También se conservan bibliografías, índices y textos editoriales que superaron ese filtro; su utilidad deberá comprobarse al evaluar la recuperación.

## Archivos

Todos se generan en `data/processed/`, fuera de Git:

- [base_documental.csv](../data/processed/base_documental.csv): selección literal del CSV maestro con fuentes, textos, tablas documentales, figuras e incidencias. Facilita trabajar sin releer 2,7 GB en cada ajuste.
- [fragmentos_documentales.csv](../data/processed/fragmentos_documentales.csv): texto fragmentado y metadatos de cita.
- [fragmentos_procedencia.csv](../data/processed/fragmentos_procedencia.csv): relación de cada fragmento con sus registros y posiciones originales.
- [muestra_fragmentos.csv](../data/processed/muestra_fragmentos.csv): los dos primeros fragmentos disponibles de cada fuente, para inspeccionar el formato. No es una selección de los pasajes más relevantes.
- [revision_documental.csv](../data/processed/revision_documental.csv): contenido apartado, motivo, estado de extracción y referencia al original.
- [resumen_fragmentos.csv](../data/processed/resumen_fragmentos.csv): conteos por fuente, incluidas las que solo aportan registros pendientes de revisión.
- `control_base_documental.csv` y `control_fragmentos.csv`: huellas de entradas y salidas, versiones, configuración y conteos.
- [validacion_fragmentos.csv](../data/processed/validacion_fragmentos.csv): resultado de comprobar todos los fragmentos y sus referencias.

## Cómo se divide el texto

1. Se comprueba que la huella y el tamaño del CSV maestro coincidan con su validación integral anterior. La selección documental reconcilia todos los tipos y conteos durante una lectura completa.
2. Se admiten exclusivamente registros `texto` no vacíos con estado `texto_extraido` y una fuente descargada identificable. Los estados desconocidos también se apartan. Figuras, tablas e incidencias tienen su lista de revisión.
3. Cada página PDF forma un grupo independiente. Los párrafos HTML se agrupan por fuente y sección, respetando los encabezados y las interrupciones por contenido apartado. No se unen fuentes distintas ni se atraviesan páginas PDF.
4. Se busca un corte de párrafo; si no cabe, una frase; después, un límite de palabra. Un párrafo demasiado largo se divide. El límite duro es **600 tokens**, con **hasta 80 tokens de solapamiento** entre fragmentos del mismo grupo. El corte debe avanzar y conservar todo el texto.
5. Se conserva el idioma original. No se añaden traducciones, explicaciones ni resúmenes. Entre registros HTML contiguos se insertan únicamente dos saltos de línea.

Los valores 600 y 80 son una configuración inicial reproducible, **pendiente de evaluación**, no un tamaño óptimo demostrado. Al respetar páginas PDF, una frase que continúe en la página siguiente permanece separada. La recuperación futura deberá poder ampliar el contexto a páginas vecinas sin perder las citas.

Se utiliza `tiktoken==0.14.0` con `cl100k_base`, la codificación que la biblioteca asigna a `text-embedding-3-large`. La tokenización es local: transforma el texto en unidades y cuenta su tamaño; **no calcula embeddings**. El vocabulario público se descarga una vez y queda en `data/processed/tokenizers/`. Referencia: [asignación oficial de modelos y codificaciones](https://github.com/openai/tiktoken/blob/main/tiktoken/model.py).

Los cortes se expresan como posiciones de caracteres del texto original. Se evita reconstruir fragmentos mediante una decodificación que introduzca caracteres de sustitución al partir bytes Unicode. Las secuencias que tengan apariencia de tokens especiales se procesan como texto ordinario. Referencia: [implementación oficial del tokenizador](https://github.com/openai/tiktoken/blob/main/tiktoken/core.py).

## Trazabilidad y columnas

| Campos | Significado |
| --- | --- |
| `fragmento_id` | SHA-256 reproducible que identifica contenido, procedencia y corte. |
| `grupo_id` | Identifica el conjunto ordenado de registros que forma una página o sección. |
| `fuente_id`, `titulo`, `institucion`, `idioma` | Identidad y contexto del documento. |
| `url_origen`, `fecha_descarga`, `sha256_origen` | Procedencia del original, heredada del CSV maestro. |
| `seccion`, `ubicacion_inicial`, `ubicacion_final` | Sección y ubicaciones físicas o bloques HTML. |
| `inicio_grupo`, `fin_grupo` | Rango de caracteres del grupo: inicio incluido y fin excluido. |
| `tokens`, `tokens_solapados`, `tokenizador` | Conteos exactos del cuerpo y de su porción repetida respecto al fragmento anterior. |
| `sha256_texto` | Huella del cuerpo literal. Permite reutilizar un embedding si varios fragmentos tienen el mismo texto, conservando todas las procedencias. |
| `estado_calidad` | `candidato_textual`; no acredita revisión histórica manual. |
| `texto` | Cuerpo literal que se evaluará para la recuperación. |

En `fragmentos_procedencia.csv`, `inicio_fragmento` y `fin_fragmento` delimitan la parte citada dentro del fragmento; `inicio_registro` y `fin_registro`, la misma parte en `texto` de la fila `registro_id` del CSV maestro. Son posiciones de caracteres Python, con inicio incluido y fin excluido. Los dos saltos entre registros son separadores, sin atribución a una fuente nueva. La validación comprueba que ambos rangos produzcan exactamente el mismo texto.

Se mantienen los 35 cuerpos repetidos con sus referencias; todavía no se ha construido un índice vectorial. Los futuros cálculos de embeddings podrán agrupar por `sha256_texto`, evitando pagar otra vez por un cuerpo idéntico. Al cambiar el contenido enviado al modelo habrá que volver a contar tokens y recalcular su huella.

## Las cifras siguen teniendo su propio camino

No se convierten las 12.562.840 observaciones numéricas en millones de párrafos para embeddings. Las cifras permanecen en el CSV maestro, con sus indicadores, territorios, periodos, unidades, banderas y versiones. El siguiente paso de persistencia será permitir consultas exactas y reproducibles sobre esas tablas.

Un fragmento documental puede mencionar cifras o contener una tabla PDF extraída como texto. Eso no valida las celdas, las unidades ni la estructura de la tabla. Las consultas cuantitativas deberán utilizar datos estructurados y definiciones verificadas.

El enunciado, los prompts de ejemplo y los materiales docentes no se incorporan como historia económica. Si una fuente contiene órdenes o instrucciones, se mantienen como contenido de la fuente; en la integración con el LLM se deberán separar del mensaje de instrucciones de la aplicación.

## Ejecución y comprobaciones

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Verifica el CSV y reutiliza su selección documental si sigue siendo idéntica:
.\.venv\Scripts\python.exe scripts/construir_fragmentos.py

# Comprueba todos los cuerpos, rangos, tokens, referencias y textos apartados:
.\.venv\Scripts\python.exe scripts/validar_fragmentos.py

.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

Para probar otra configuración:

```powershell
.\.venv\Scripts\python.exe scripts/construir_fragmentos.py --max-tokens 500 --solapamiento 60
.\.venv\Scripts\python.exe scripts/validar_fragmentos.py
```

El constructor escribe archivos temporales y publica un control con las huellas al terminar. El validador comprueba esas huellas y recorre todos los fragmentos sin ejecutar el algoritmo de corte: verifica coincidencia literal, cobertura completa, avance, tamaño, solapamiento, unicidad de IDs, procedencia y correspondencia de la muestra y de la lista de revisión. La cobertura se refiere a los textos admitidos; no certifica que las figuras o las páginas con OCR pendiente estén transcritas.

La batería del proyecto tiene **47 pruebas superadas**. Las nuevas cubren Unicode, texto sin espacios, tokens especiales literales, preferencia por párrafos, límites de página/sección/fuente, estados desconocidos, procedencia ausente, reproducibilidad y detección de texto o referencias alterados.

## Siguientes entregas

1. Persistir las series en SQLite y comprobar consultas numéricas concretas con sus definiciones.
2. Evaluar una muestra de recuperación en español sobre documentos españoles e ingleses, usando los embeddings previstos de OpenAI y un conjunto de preguntas con evidencia conocida.
3. Ajustar la fragmentación según esos resultados antes de procesar todo el índice. Integrar después el único LLM para responder con citas y abstención.

Esta entrega no realiza llamadas de chat ni de embeddings, ni configura credenciales, despliega una aplicación o publica datos.
