# Paridades: códigos binarios, ceros y ausencias

> Resultado histórico de la fase 19. La cobertura actual incorpora después las [unidades y notas de sector exterior](20_sector_exterior_y_comparabilidad.md). Sus referencias de evaluación y sus comprobaciones sobre indicadores pendientes corresponden a la instantánea descrita aquí.

**15 de diciembre de 2026.** Se documenta la escala de `peg` y `peg_strict` para los 18 países JST. Las fichas con unidades todavía pendientes bajan de **23 a 21**. Se añaden dos notas territoriales de España; el registro territorial conserva las anteriores y contiene ahora **33 pares de país e indicador**.

## Evidencia y alcance

La [página oficial de JST, sección VARIABLES OVERVIEW > Peg Data](https://www.macrohistory.net/database/), identifica ambos campos como indicadores 0/1. Se conserva una copia HTML con su huella y se verifica el texto visible de la sección. Los scripts y estilos no se utilizan para obtener la definición. El significado detallado de cada categoría requiere las notas del país; un código no es un porcentaje ni una probabilidad.

La página PDF 159 de la documentación principal se renderizó y contrastó visualmente. Para **España en 1940-2020** distingue:

| Indicador | Código 1 | Código 0 | Alcance de la definición |
| --- | --- | --- | --- |
| `peg` | Categorías 1 y 2 de la clasificación citada | Categorías 3 a 6 | Paridad amplia, incluidos *crawling pegs*. |
| `peg_strict` | Categoría 1 | Categorías 2 a 6 | Paridad estricta, excluidos *crawling pegs*. |

Las correspondencias detalladas no se extienden a otros países ni al tramo español anterior a 1940. Un cero en `peg_strict` no demuestra por sí solo flotación libre: agrupa categorías distintas de la paridad estricta. Esta última conclusión se identifica como interpretación de la aplicación a partir de la codificación publicada.

La descarga exploratoria del Stata oficial R6 no proporcionó etiquetas de unidad adicionales para estos campos. Se conserva el original, pero no se deducen las unidades restantes por la apariencia de sus cifras. Esta descarga y la copia de la web son gratuitas y no utilizan OpenAI.

- [Definición global, fuente y límites](../data/jst_codificaciones_revisadas.json).
- [Codificación española, citas y página revisada](../data/jst_paridades_espana.json).
- [Verificación de la copia oficial de variables](../scripts/preparar_codificaciones_jst.py).

## Contraste completo con el Excel

Se comprueban los 151 periodos de 1870 a 2020 de ambos indicadores en los 18 países: **5.436 posiciones**. Hay **5.336 códigos disponibles y 100 ausencias**. El rango describe la fuente auditada; el asistente mantiene su ámbito desde 1900.

| Indicador | Ceros disponibles | Unos disponibles | Ausencias |
| --- | ---: | ---: | ---: |
| `peg` | 1.010 | 1.658 | 50 |
| `peg_strict` | 1.264 | 1.404 | 50 |

Todos los códigos se contrastan como decimales exactos contra el literal XML de su celda. No se aplica una tolerancia ni se convierte una celda vacía en cero. Las selecciones SQL siguen utilizando los campos originales y las observaciones no se reescriben.

- [Celdas, valores, ausencias y referencias fijadas](../data/processed/revision_paridades_jst/referencias.json).
- [Auditoría reproducible sin API](../scripts/auditar_paridades_jst.py).

## Comportamiento del asistente

El cálculo de crecimiento automático de estos códigos queda bloqueado con un motivo específico para medidas binarias. Las puntuaciones ordinales conservan su propio motivo. Los resúmenes numéricos automáticos tampoco tratan estos estados como magnitudes macroeconómicas.

Se distingue preguntar por el «tipo de cambio» de pedir un «crecimiento porcentual» del indicador. Preguntar si los códigos son porcentajes tampoco activa por sí solo un cálculo ni un bloqueo de la respuesta conceptual.

Las evidencias y exportaciones mantienen separadas la definición general del PDF, la unidad documentada en la web y la nota territorial de la página 159. Las respuestas enlazan cada procedencia. La unidad de estos dos campos no se propaga a población, cuenta corriente u otros indicadores pendientes.

Se fijaron seis casos antes de llamar al modelo: diferencia entre paridad amplia y estricta en España, bloqueo del crecimiento, significado limitado de un cero, ausencias irlandesas, ceros disponibles estadounidenses y población española con unidad todavía pendiente. Se añaden las tres regresiones anteriores de escala ordinal, mediana mundial de inflación e introducción de NBER 6060. La lectura semántica es interna, no externa ni ciega.

La primera pasada se conserva con **7/9 controles**. Uno de los fallos era del control: exigía los años intermedios aunque se habían pedido solo dos extremos. La otra pregunta era condicional, por lo que exigir una consulta SQL tampoco era necesario; la revisión manual detectó que había citado una página del capítulo italiano. Se corrigieron los criterios sin cambiar ninguna pregunta y se añadió una comprobación explícita de la cita española.

Las notas revisadas por país pueden recuperarse como definiciones independientes, sin inventar una observación numérica. Una pasada intermedia obtuvo **8/9**: el validador todavía rechazaba los códigos de categoría por exigirles SQL. La versión final distingue estos códigos de las cantidades estadísticas. La excepción solo admite números etiquetados y citados de una definición categórica revisada; porcentajes, cantidades y observaciones fechadas conservan sus restricciones. La respuesta conceptual se formula condicionalmente y utiliza ahora la página española 159.

La comprobación final supera **9/9 controles revisados** y **204 pruebas de código**. La repetición desde caché cuesta cero. Esta mejora de controles no se presenta como una subida de precisión estimada; la evaluación externa sigue pendiente.

El consumo calculado de esta fase es **0,24801741 USD**: **0,00013741 USD** en siete solicitudes de embeddings, incluidas las seis preguntas nuevas, y **0,247880 USD** en dieciséis solicitudes del LLM. Incluye las pasadas fallidas y sus correcciones. Todas las solicitudes están completadas. Los dos vectores modificados del corpus consumen 866 tokens y **0,00011258 USD**; se reutilizan 11.395 vectores. El índice mantiene **11.397 vectores y 10.345 documentos o fichas**, con fragmentos de hasta 600 tokens y procedencia validada.

El JSON consolidado conserva los **15.206.137 registros** y las **12.562.840 observaciones** originales; las nuevas codificaciones y sus fuentes se incluyen como complementos. El coste usa los registros de consumo y tarifas documentadas, sin descontar caché del proveedor ni incluir impuestos o cambio de divisa; no es una factura.

- [Preguntas y criterios previos](../data/evaluacion_paridades_jst.json).
- [Criterios revisados, preguntas sin cambios](../data/evaluacion_paridades_jst_revisada.json).
- [Primera pasada conservada](../data/processed/revision_paridades_jst/inicial/resumen.json).
- [Comprobación final desde caché](../data/processed/revision_paridades_jst/verificacion_final/resumen.json).
- [Revisión semántica interna](../data/revision_paridades_jst.json).
- [Informe con resultados, huellas y consumo](../data/processed/revision_paridades_jst/informe_final.json).

## Reproducir

Estos comandos no consumen API:

```powershell
.\.venv\Scripts\python.exe scripts/preparar_codificaciones_jst.py
.\.venv\Scripts\python.exe scripts/preparar_metadatos.py
.\.venv\Scripts\python.exe scripts/construir_catalogo_textual.py
.\.venv\Scripts\python.exe scripts/auditar_paridades_jst.py
.\.venv\Scripts\python.exe scripts/consolidar_corpus_activo.py
.\.venv\Scripts\python.exe scripts/evaluar_unidades_territoriales.py --revision paridades_jst --conjunto data/evaluacion_paridades_jst.json
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Si falta la copia HTML, `preparar_codificaciones_jst.py --descargar` intenta adquirirla gratuitamente. Una huella remota distinta se detiene para revisar esa versión; no se sustituye automáticamente la copia conservada ni se inventa una unidad nueva.

El evaluador muestra una previsión local por defecto. `--ejecutar-api` habilita expresamente el consumo con la sesión `revision_paridades_jst_2026-12-15` y un máximo persistente de 0,44 USD de chat, separado de un máximo de 0,01 USD para embeddings del corpus: **0,45 USD como límite conjunto anunciado**. `--solo-cache` repite las peticiones compatibles sin nuevos cargos.

La verificación final utiliza `--conjunto data/evaluacion_paridades_jst_revisada.json --referencias referencias_revisadas.json --solo-cache --pasada verificacion_final`. Las referencias originales, la primera pasada y las intermedias se conservan; no se sustituyen para aparentar que los criterios iniciales habían pasado.

El índice se reconstruye con `construir_busqueda_local.py`, `preparar_vectores_completos.py`, generación de los vectores que falten y `construir_indice_semantico.py`. El informe se consolida con `informar_unidades_territoriales.py --revision paridades_jst`, sin API.

Quedan las 21 fichas con unidades aún pendientes, los pasajes con OCR o tablas sin revisar y la evaluación externa. La interfaz continúa aplazada.
