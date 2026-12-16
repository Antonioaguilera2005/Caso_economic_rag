# Unidades documentadas y recuperación de OCR

Esta página conserva los resultados de esa fase. La revisión posterior de unidades por país, con 193 pruebas de código y nueve casos de respuesta, se documenta en [Unidades monetarias por país en JST](17_unidades_por_pais.md).

**15 de diciembre de 2026.** Se han documentado **375 fichas numéricas** que no tenían unidad asociada: las pendientes bajan de **399 a 24**. Se incorporan también **cinco pasajes revisados visualmente**, etiquetas de países y mejoras para recuperar la obra que nombra el usuario. Pasan **186 pruebas**. El consumo calculado de esta fase es **0,46969704 USD**, dentro del límite anunciado de 1 USD.

## Qué unidades se han resuelto

| Fuente | Fichas documentadas | Evidencia |
| --- | ---: | --- |
| WDI | 301 | Nombre y definición del indicador en `WDISeries.csv` dentro del ZIP original. |
| Base de inflación del Banco Mundial | 73 | Encabezados «percent» de los bloques de `Aggregate`, las filas originales y la nota `top!D33`. |
| JST R6 | 1 | Etiqueta de `xrusd` en la tabla de la página PDF 6, contrastada visualmente. |

No se sustituyen los campos físicos de las observaciones. Las unidades se añaden como complementos versionados, vinculados a la huella del original; las consultas siguen utilizando las dimensiones almacenadas mediante `seleccion_original`. Se conservan las notas de extracción anteriores, aunque describan una unidad que entonces estaba pendiente.

Las reglas automáticas admiten únicamente patrones explícitos: moneda, denominador de un porcentaje, base de un índice o unidad publicada. Las correspondencias revisadas —por ejemplo, alumnos por docente o salidas turísticas— fijan además el nombre y la huella de la definición original. Un paréntesis cualquiera no se convierte en una unidad.

Se distinguen porcentajes, razones, conteos, índices y escalas ordinales. Las puntuaciones ordinales pueden mostrarse, pero se bloquea su interpretación como crecimiento porcentual macroeconómico. Las salidas turísticas son movimientos: no se convierten en personas únicas. En JST, «moneda local» designa la unidad de la serie histórica y no autoriza a etiquetar automáticamente el valor como EUR/USD ni a convertirlo.

Las 73 series agregadas mantienen su método publicado. Mediana, media y media ponderada por PIB no son intercambiables. La nota del Excel indica variaciones de medias anuales salvo indicación contraria; esto no debe confundirse con promediar tasas mensuales. La explicación matemática de esas etiquetas se identifica expresamente como una glosa de la aplicación, separada del texto original del proveedor. No se calcula otro agregado.

- [Auditoría de las 375 fichas y lista de las 24 pendientes](../data/processed/revision_unidades/auditoria_unidades.json).
- [Unidades y referencias documentales](../data/processed/unidades_documentadas.json).
- [Curación versionada de las correspondencias WDI](../data/curacion_unidades_wdi.json).
- [Variables JST revisadas](../data/jst_variables_revisadas.json).

## Países y obras concretas

Se ha adquirido el catálogo del Banco Mundial solicitado en español: **217 entradas de países y territorios**, excluyendo **79 agregados**. Las etiquetas permiten resolver nombres contra los códigos que realmente existen en cada ficha. Algunos códigos son propios del Banco Mundial, no ISO; se conserva esa distinción. La API sigue llamando «Kenya» a esa entrada: «Kenia» se añade como alias explícito de la aplicación, sin atribuir esa grafía al proveedor.

Esta lista resuelve etiquetas, no composición histórica de agregados. No convierte «Europa» en Unión Europea, zona euro o Europa y Asia Central. Las particularidades de códigos y traducciones están documentadas por el Banco Mundial en [Country API Queries](https://datahelpdesk.worldbank.org/knowledgebase/articles/898590-country-api-queries) y [API Basic Call Structures](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581-api-basic-call-structures).

La recuperación reserva candidatos de una obra cuando su título aparece expresamente en la pregunta. Conserva también otros candidatos pertinentes. Así, un trabajo que cita a Eichengreen y Temin no sustituye a la introducción de la obra que se ha pedido. Esta preferencia se basa en los títulos del catálogo local y no requiere otra llamada al LLM.

- [Etiquetas, códigos, procedencia y alias](../data/paises_es.json).

## Cinco pasajes recuperados

Las páginas se renderizaron y se contrastaron visualmente. Se admiten pasajes concretos de cuatro páginas:

| Original | Página física PDF | Contenido admitido |
| --- | ---: | --- |
| NBER 6060 | 3 | Introducción: interpretación del patrón oro como mecanismo de transmisión. |
| The East Asian Miracle | 20 | Fundamentos, estabilidad macroeconómica, ahorro y educación. |
| The East Asian Miracle | 21 | Límites de identificación causal y ausencia de un contrafactual riguroso. |
| The East Asian Miracle | 24 | Dos pasajes: interpretaciones neoclásica y revisionista. |

Cada transcripción tiene identificador, huella del PDF, huella del texto revisado, página física, página impresa y límites. Las citas identifican su procedencia como transcripción visual revisada. Los originales con extracción defectuosa se conservan; no se aprueba el resto del OCR ni los gráficos de esas páginas por extensión.

Se deja una herramienta de OCR de Windows para obtener candidatos locales. Utiliza el motor disponible en el equipo, actualmente español, y marca sus resultados como pendientes de revisión. Su salida no entra automáticamente en el buscador. El motor y sus límites se describen en la [documentación de Microsoft](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr.ocrengine).

- [Pasajes, huellas y criterios de revisión](../data/transcripciones_revisadas.json).

## Evaluación: fallos conservados y correcciones

Se fijaron diez preguntas y sus criterios antes de generar respuestas. Se prepararon seis consultas de referencia y se contrastaron doce valores: ocho contra el CSV original de WDI y cuatro contra celdas del Excel original.

En Excel se distingue la grafía del literal XML del valor numérico tipado. Dos de los cuatro literales contrastados tienen una grafía decimal distinta de la utilizada en el corpus, pero representan exactamente el mismo patrón binario `float64`. Por ejemplo, `2.2546909999999998` y `2.254691` corresponden al mismo valor tipado de Excel. Se registran ambas grafías: no se presenta esa comprobación como igualdad decimal literal ni como una comparación con tolerancia. Los valores WDI se comparan como decimales exactos del CSV.

| Pasada | Controles nuevos superados |
| --- | ---: |
| Inicial, conservada | 7/10 |
| Tras resolver país, intención y obra citada | 10/10 |
| Versión final, con explicaciones reforzadas y comprobación desde caché | 10/10 |

Los tres fallos iniciales fueron una aclaración innecesaria ante «Kenia», una aclaración de PIB activada por «ponderación por PIB» y la falta de recuperación de la introducción solicitada. En este último caso la respuesta se declaró parcial y delimitó que había recuperado otro estudio; no afirmó disponer del pasaje pedido. La revisión manual añadió después respaldo explícito a las explicaciones de escala ordinal y de agregación.

La regresión anterior mantiene **15/15 controles**, con la variante N01b ya utilizada en la fase previa. Se conservan las abstenciones, las aclaraciones y la respuesta parcial ante bases poblacionales distintas. Las 25 respuestas finales se han revisado internamente; no constituyen una prueba externa ciega ni una estimación general de fiabilidad. La repetición final desde caché genera **cero consumo nuevo**.

- [Preguntas y criterios previos](../data/evaluacion_unidades_ocr.json).
- [Referencias y comprobaciones contra originales](../data/processed/revision_unidades/referencias.json).
- [Primera pasada, incluidos los tres fallos](../data/processed/revision_unidades/inicial/resumen.json).
- [Diez comprobaciones finales](../data/processed/revision_unidades/verificacion_final/resumen.json).
- [Regresión final de quince casos](../data/processed/evaluacion_ampliada/unidadesocr_cache_final/resumen.json).
- [Revisión interna de las afirmaciones](../data/revision_unidades_ocr.json).
- [Informe completo con huellas y consumo](../data/processed/revision_unidades/informe_final.json).

## Coste, índice y JSON consolidado

El coste calculado es **0,46969704 USD**: **0,03824704 USD** en embeddings, incluidas las diez preguntas, y **0,431450 USD** en llamadas al LLM. Hubo 18 solicitudes de embeddings y 38 del LLM, todas completadas. Los vectores nuevos del corpus consumieron 293.680 tokens y **0,0381784 USD**; se reutilizaron 10.706 vectores existentes. La comprobación evita contar dos veces los embeddings de preguntas que aparecen en ambos registros de control.

El índice actual contiene **11.394 vectores** y **10.345 documentos o fichas**. Se conserva el modelo de embeddings, el único LLM y la separación entre búsqueda local, consultas SQL y cálculos Decimal. No se aplica una tarifa adicional por el OCR local o por descargar etiquetas públicas.

El [JSON consolidado](../data/processed/corpus_activo.json) contiene las fuentes anteriores, los metadatos complementarios, las cinco transcripciones revisadas y las etiquetas geográficas. Conserva los **15.206.137 registros** y **12.562.840 observaciones** originales; las revisiones aparecen como complementos explícitos. El prefijo original se verifica byte a byte. El [control de consolidación](../data/processed/control_corpus_activo.json) registra la versión y sus huellas.

El importe se calcula con el uso declarado y las tarifas documentadas; no descuenta entradas servidas desde caché del proveedor ni incluye impuestos o conversión de moneda. No es una factura.

## Reproducir y continuar

Las auditorías y la preparación no consumen API:

```powershell
.\.venv\Scripts\python.exe scripts/preparar_metadatos.py
.\.venv\Scripts\python.exe scripts/construir_catalogo_textual.py
.\.venv\Scripts\python.exe scripts/auditar_unidades.py
.\.venv\Scripts\python.exe scripts/transcripciones_revisadas.py
.\.venv\Scripts\python.exe scripts/preparar_evaluacion_unidades.py
.\.venv\Scripts\python.exe scripts/informar_unidades_ocr.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Los índices deben reconstruirse en el orden de [la fase anterior](15_mejoras_fuentes_contexto.md). La generación de vectores muestra una previsión sin coste por defecto; `--ejecutar-api` habilita expresamente el consumo con su límite persistente. `preparar_paises.py --descargar` descarga etiquetas públicas sin usar OpenAI.

Quedan **24 fichas JST**: trece variables monetarias que requieren escalas y unidades de cuenta por país; dos razones; población; cinco variables de tipos, instrumentos o rendimientos; dos indicadores de paridad; y una correspondencia de nombre pendiente (`rgdbarro` en la documentación frente a `rgdpbarro` en los datos). También permanecen los restantes pasajes con OCR dudoso, tablas y gráficos no validados. Las próximas correcciones deben mantener esa separación entre lo documentado y lo que aún necesita revisión.
