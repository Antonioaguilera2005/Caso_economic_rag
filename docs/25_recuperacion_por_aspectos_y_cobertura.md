# Recuperación por aspectos, pertinencia y cobertura

> Registro histórico de la fase que quedó pendiente de crédito. La [recarga y validación final](26_recarga_y_validacion_final.md) ya están completadas, con limitaciones documentadas.

**17 de diciembre de 2026. Segunda revisión del día.** El problema principal no era el tamaño del JSON. Había observaciones recuperables, como el PIB por habitante de China, que no llegaban a la respuesta. También había partes de preguntas históricas que quedaban desplazadas por pasajes con vocabulario parecido de otro periodo.

## Diagnóstico

| Área | Problema observado | Cambio |
| --- | --- | --- |
| Datos numéricos | La similitud de una pregunta compuesta no siempre colocaba el indicador necesario entre las primeras fichas. | Vías de catálogo para PIB, deuda, inflación, desempleo, comercio y exportaciones, además de la búsqueda híbrida y la cobertura real. |
| Búsqueda documental | Una sola pregunta mezclaba países, causas, cronología y cifras. | El único LLM interpreta hasta seis objetivos y hasta cuatro consultas documentales; el código busca cada aspecto. |
| Pertinencia | Pasajes sobre inflación reciente o conceptos generales desplazaban historia específica. | El mismo modelo selecciona IDs de pasajes reales; el código valida que existan y conserva su texto y procedencia. |
| Cobertura de la respuesta | El primer lote podía ser insuficiente aunque hubiera más evidencia local. | Una sola ronda adicional, de hasta dos búsquedas, propuesta durante la selección de evidencia. Sin bucles abiertos ni navegación del modelo. |
| Fuentes | Faltaba historia específica de reformas y mecanismos nacionales. | Seis fuentes nuevas incorporadas al buscador y tres adicionales preparadas en el JSON, pendientes de embeddings. |
| Definición estadística | Se pedía aclarar de nuevo PIB por habitante pese a poder ofrecer una comparación histórica identificada. | Convención explícita de PIB real por habitante de Maddison para esa evolución, si no contradice una unidad o fuente impuesta. |

## Qué datos se han incorporado

Se han añadido fuentes del Banco Mundial sobre las reformas de China y el ajuste nigeriano, del Banco de Japón sobre la transición del crecimiento, del Bundesbank sobre la inflación alemana y dos cronologías oficiales de integración europea. Se conservan idioma, ubicación, original y huella. Las interpretaciones de los autores no se convierten en hechos estadísticos ni en causalidad demostrada.

Las dos descargas nuevas del FMI fallaron y permanecen identificadas como fallidas; no figuran como contenido incorporado. También se conserva el intento fallido de la cronología europea en español; se descargó y utilizó su versión inglesa con otro identificador.

La instantánea consolidada tiene **89 objetos de fuente, 15.207.030 registros y 12.562.840 observaciones**. El JSON ocupa **5.793.354.582 bytes**, con SHA-256 `5c93c4f720120d33c1e1ce31b549f7e58ded2a7b0c268607f500365246dcae91`. El buscador todavía excluye las tres fuentes que esperan vectores. Los números originales no se han reescrito. El informe nigeriano se inspeccionó también mediante páginas renderizadas, no solo por extracción automática.

## Embeddings y tokenización

El índice utiliza **11.677 vectores sobre 10.587 textos o fichas**, incluidos 7.004 fragmentos documentales y 3.583 fichas de datos. Se generaron **242 vectores nuevos**, reutilizando los 11.435 anteriores. El consumo informado para esta ampliación fue 95.621 tokens: **0,01243073 USD** según la tarifa registrada.

Se mantiene `text-embedding-3-large`, 3.072 dimensiones, y `cl100k_base`. Los fragmentos documentales tienen mediana de 503 tokens, percentil 95 de 598 y máximo de 600; el solapamiento permitido sigue siendo hasta 80. La auditoría comprueba tamaños, procedencia, plan y matriz. Ninguna de esas comprobaciones acredita por sí sola el significado de una respuesta.

Cambiar de modelo de embeddings o aumentar las dimensiones no corregía que un pasaje pertinente quedara fuera del contexto final. Por eso se ha mejorado primero la búsqueda y selección. Las cifras siguen en SQL; no se intenta recuperar millones de observaciones por proximidad de vectores.

## Flujo de una pregunta

1. Recuperación híbrida inicial, vías de catálogo y disponibilidad real de las definiciones numéricas.
2. Interpretación estructurada: ruta, consultas SQL permitidas, objetivos y búsquedas por aspecto.
3. Recuperación por código de cada búsqueda en el corpus local. Las etiquetas temáticas priorizan candidatos; no se consideran pruebas de su contenido.
4. Selección de pertinencia con el mismo LLM, exclusivamente entre IDs suministrados. El paquete de selección está medido y acotado a 18.000 tokens de pasajes y 160.000 bytes.
5. Si faltan partes, como máximo dos consultas adicionales y una última selección. No se repite indefinidamente una búsqueda hasta obtener una respuesta deseada.
6. SQL parametrizado y cálculos Decimal, con dimensiones y límites. Redacción a partir de las evidencias finales, seguida de validación literal y, como máximo, una corrección de citas.

La comparación entre países incorpora diferencias calculadas por código cuando coinciden proveedor, indicador, periodo, unidad y dimensiones. Se comprueban sector, frecuencia, base y notas de comparabilidad; no se restan deuda central y deuda de todas las administraciones. Una diferencia entre tasas se expresa en puntos porcentuales y conserva las dos referencias. El paquete tiene un límite explícito de comparaciones e informa si omite alguna; no certifica por sí solo armonización metodológica ni causalidad.

Las formulaciones de búsqueda no se incorporan al corpus ni se citan como evidencia. Se registra cada búsqueda, sus candidatos, los documentos seleccionados, las carencias propuestas y el uso de API. Solo se utiliza el LLM configurado; no se añade un segundo modelo generativo, un agente con navegador ni una búsqueda web durante la respuesta. Las llamadas adicionales son interpretación y selección de pertinencia dentro de ese flujo.

El modelo selecciona referencias cortas como `D001`; la aplicación conserva la correspondencia con los hashes internos. Se descartan y registran duplicados o referencias desconocidas, sin inventar una correspondencia por semejanza. Si la selección técnica es completamente inválida se utiliza el conjunto recuperado válido como respaldo para que la redacción pueda evaluarlo. Una selección vacía deliberada sigue siendo vacía.

Se amplió el espacio de salida de la redacción a 4.800 tokens. Si OpenAI confirma expresamente un corte por `max_output_tokens`, se permite una sola solicitud con un límite mayor, conservando el coste de ambas. No se aplica esa recuperación a conexiones inciertas, rechazos de contenido o causas desconocidas; dos cortes terminan la ejecución sin un bucle. Las cachés de esos intentos se conservan y no vuelven a pagarse al reutilizar la salida completa.

## Validación de esta fase

Las pruebas de código comprueban esquema estricto, IDs inventados, intercalado de aspectos, límite de rondas, conservación de procedencia, selección de medidas y ámbito de solicitudes de embeddings pendientes. Una solicitud histórica incierta no se ha repetido ni borrado: se demostró por su hash y tokens que era una pregunta ajena a los 242 fragmentos nuevos. Las solicitudes nuevas guardan sus entradas para bloquear cualquier reenvío solapado sin bloquear trabajos disjuntos; un alcance desconocido sigue bloqueando.

Se conservan los pilotos fallidos o parciales y sus versiones. La evaluación final repite las 30 preguntas recibidas y utiliza además [12 preguntas fijadas antes de ejecutar la mejora](../data/evaluacion_profesor_reserva_v1.json), con mecanismos, comparaciones, geografía, cifras, ambigüedad y premisas falsas. Son pruebas internas de transferencia, no una evaluación independiente ni una garantía sobre cualquier pregunta imaginable.

La [última pasada completa, v5, con las 30 respuestas y revisión semántica](evaluaciones/revision_mejora_general_v5.md) pasa de **44/60 a 51/60 en completitud**. Obtiene **60/60 en honestidad observada**, sin garantía universal. Corrección y fidelidad son 48/48 sobre 24 casos con afirmaciones evaluables, excluyendo seis sin ellas. Son notas internas de preguntas conocidas. La regresión de X085 se conserva con completitud 0 en esa pasada; la aclaración geográfica posterior no reemplaza esa respuesta histórica.

De las 12 preguntas nuevas, **solo se completaron cuatro** en la primera ejecución: P01 y P02 respondidas, P03 y P04 parciales por lagunas documentales. P05 fue rechazada por crédito; P06–P12 aún no tienen respuesta de API. Esa incidencia no es una abstención económica. Tras observar P03 y P04 se prepararon nuevas fuentes: su futura repetición será una prueba conocida.

La versión posterior añade la diferencia entre países y la guarda geográfica. Se superaron **262 pruebas de código**, la auditoría de unidades (0 fichas pendientes), la integridad de plan/matriz y los límites de tokens. Se reprodujeron **26 respuestas completas sin consumo**: 25 conservan la redacción de v5 y X085 pasa a aclaración geográfica. X011, X043, X048 y X061 necesitan completar llamadas que no están en caché; no se fabrican esas respuestas ni se les asigna una puntuación final. La evaluación completa de esta versión sigue pendiente.

La interfaz se comprobó en escritorio y móvil con transporte de chat simulado y respuestas reales archivadas: citas desplegables, copia íntegra, aviso de saldo separado de abstención, ausencia de controles de presupuesto y conexión automática configurada. La arquitectura muestra también la selección mediante el mismo LLM. Esta comprobación sin consumo no demuestra que la API tenga crédito disponible.

El registro de las sesiones `externas30_general_*` informa **4,07325076 USD de chat y embeddings de preguntas confirmados** y ninguna reserva incierta nueva en esas sesiones. Incluye pilotos y ejecuciones fallidas conservadas; no incluye la fase anterior ni los embeddings del corpus. Los 242 vectores nuevos del corpus consumieron 0,01243073 USD aparte. No se suma una previsión de los 298 pendientes al consumo confirmado. El [resumen verificable](../data/resumen_mejora_general.json) conserva alcances, huellas y pendientes.

## Preparado mientras se recarga

Se descargaron la historia fiscal y monetaria de Japón de su Ministerio de Finanzas, el discurso del BCE sobre desempleo de 2014 y *Transition — The First Ten Years* del Banco Mundial. El último PDF está escaneado: su extracción automática queda excluida. Solo se transcribieron cinco pasajes continuos de tres páginas, cotejados con imágenes y fijados mediante huellas. No se afirma que se haya incorporado todo el libro, sus tablas ni sus cifras a SQL. La transcripción TXT del editor devolvió 403 y no se usó como texto validado.

Los **298 vectores adicionales**, 129.247 tokens y previsión de **0,01680211 USD**, siguen pendientes porque OpenAI devuelve `credit_balance_exhausted`. El JSON conserva esos materiales preparados; el índice publicado mantiene 11.677 vectores completos y las seis fuentes ya incorporadas. El plan ampliado y el SQLite preparado se conservan en `data/processed/mejora_general/pendiente_ampliacion_19/`. El control del índice léxico registra expresamente las exclusiones pendientes. No se insertan vectores cero ni se considera que una descarga ya esté disponible para respuesta.

Al confirmar la recarga se generarán esos vectores reutilizando los existentes, se publicará una matriz coherente, se evaluarán 30+12 preguntas en la misma versión y se comprobará la web con una pregunta nueva real. Hasta entonces se realizan únicamente comprobaciones sin consumo. Las instrucciones están en la [guía de ejecución](23_guion_demo_y_ejecucion.md).

Persisten respuestas cuantitativas incompletas y cautelas demasiado largas en algunas preguntas abiertas. El siguiente ajuste debe medir cobertura de los aspectos preguntados y citas que los respalden, sin castigar al sistema por no resolver cuestiones legales o econométricas que nadie ha solicitado. No se relajan las reglas para inventar un dato ausente. La [revisión anterior](24_evaluacion_externa_y_web_directa.md) conserva sus cifras y respuestas en su propia versión.
