# Recarga, fuentes activas y evaluación final

17 de diciembre de 2026. La recarga se ha comprobado con solicitudes reales. Esta fase cierra los embeddings pendientes y evalúa 30 preguntas conocidas y 12 adicionales en la misma versión. La revisión es interna y las preguntas se usaron durante la mejora; no constituye una evaluación independiente ni garantiza responder cualquier pregunta.

## Resultado verificable

- **266 pruebas de código superadas**. La auditoría mantiene **0 fichas con unidad vacía pendiente** y comprueba plan, matriz y límites de tokens.
- **42 respuestas conservadas**, con controles literales de citas y cifras válidos y un mismo conjunto de huellas de código e índice. Esa comprobación no basta para acreditar significado o completitud.
- En las 30 conocidas, la completitud pasa de **51/60 a 54/60** respecto a la pasada v5; antes de esa fase era 44/60. La honestidad observada es **60/60**.
- En las 12 adicionales, la completitud es **23/24** y la honestidad observada **24/24**. El contraste con Europa Oriental sigue parcial.

Corrección y fidelidad se puntúan solo en casos con afirmaciones económicas: 48/48 sobre 24 casos en las 30 conocidas, y 18/18 sobre nueve casos en las adicionales. Las abstenciones y aclaraciones necesarias no reciben una exactitud ficticia. Son notas del desarrollador, sin verificador independiente. Las [42 respuestas completas y sus observaciones](evaluaciones/revision_recarga_final.md), la [revisión estructurada](../data/revision_recarga_final.json) y el [resumen de huellas y consumo](../data/resumen_recarga_final.json) permiten comprobar las decisiones.

## Fuentes y embeddings

Se generaron **298 vectores nuevos**, reutilizando los 11.677 existentes. Fueron 129.247 tokens y **0,01680211 USD** según el uso y la tarifa registrados. Se conservan también los dos rechazos de crédito anteriores a la recarga; no se contabilizan como lotes generados.

El índice activo contiene **11.975 vectores de 3.072 dimensiones**, sobre **10.885 textos o fichas**: 7.302 documentales y 3.583 fichas de datos. Sigue usando `text-embedding-3-large`, `cl100k_base`, hasta 600 tokens y 80 de solapamiento. Las cifras se consultan en SQL, no se confían a la proximidad de vectores.

Quedaron disponibles las fuentes preparadas sobre transición en Europa Oriental, historia fiscal y monetaria japonesa y desempleo en la eurozona. El PDF escaneado de transición conserva la exclusión de extracción automática: solo se incorporan cinco pasajes revisados visualmente de tres páginas, sin aprobar todo el libro, sus tablas o su OCR.

El JSON consolidado conserva **89 objetos de fuente, 15.207.030 registros y 12.562.840 observaciones**, en 5.793.354.582 bytes. Su huella sigue siendo `5c93c4f720120d33c1e1ce31b549f7e58ded2a7b0c268607f500365246dcae91`. El plan activo es `0b85a8461463ad3574cab7dc85a2e8bb0c90963923b3024693fa21deb8e07bb2` y la matriz `0e6ed3c133067e6b21c92e7321032025732f90bde1c2d71a1397cad8d07d7993`. Los originales y los artefactos grandes permanecen fuera de Git.

## Fallos corregidos y límites conservados

La primera ejecución de Nigeria recuperaba evidencia útil, pero terminaba absteniéndose: `1980s` no coincidía con «años 1980» en el verificador. Ahora se acepta esa equivalencia únicamente en una expresión explícita de década. No se convierte en el año exacto 1980 ni autoriza porcentajes documentales sin SQL. Las pruebas incluyen esos rechazos.

Otra pregunta invertía la relación entre instituciones al interpretarla. Se añadieron instrucciones generales para preguntas de creación institucional: conservar sujeto y objeto, priorizar la pregunta original frente a un objetivo interpretado erróneamente y distinguir acuerdo de creación de constitución formal. La corrección utiliza cronologías y autorías afirmativas documentadas. No se han codificado nombres institucionales ni respuestas de una pregunta en el código. Los suplementos solo se aplican cuando la pregunta o su seguimiento trata de creación; las demás llamadas compatibles se reutilizan.

Se conservan las pasadas v8, v9 y v10 y sus primeras respuestas, además de la final v11. P05 fallaba en v8 y P11 seguía invirtiendo la relación en v10. Las pruebas particulares y las repeticiones consumidas no se ocultan ni se sustituyen por resultados nuevos bajo la misma versión. La revisión compara la final con las anteriores y no mezcla respuestas de distintos códigos.

La mejora japonesa ya explica ahorro, intermediación bancaria, inversión y funciones institucionales con evidencia del Ministerio de Finanzas. China combina reformas y PIB real por habitante; la diferencia griega-irlandesa se calcula como **45,1 puntos porcentuales** con referencias a ambos países. La pregunta nigeriana sobre vulnerabilidad ahora responde sin inventar cifras.

Persisten carencias: trayectoria y efectos sobre el desempleo griego; exportaciones nigerianas totales de bienes y servicios, frente a las mercancías disponibles; comparación de las transiciones por país; series cuantitativas en algunas síntesis y contexto de las reformas monetarias brasileñas. Varias respuestas siguen parciales o requieren aclaración. Ni un JSON mayor ni un embedding distinto eliminan por sí solos esas lagunas.

## Contrastes y web real

Se comprobaron directamente los originales: MPD China 1978 = 1744 y 1990 = 2982, cambio calculado **70,986239 %**; Eurostat Irlanda S13/GD/PC_GDP, 2011 = **109,7 %**; y la celda vacía de WDI para Corea del Norte en 1998. Una ausencia no se convierte en cero ni en datos de Corea del Sur.

La web se verificó con una pregunta nueva real: deuda de las administraciones públicas de Irlanda en 2010, **86,3 % del PIB**. Pasaron cita desplegable, exportación completa, ausencia de errores JavaScript y adaptación móvil. La conexión a API sigue siendo automática, sin controles de activación o presupuesto. La clave permanece en el servidor. El registro interno de la conversación conserva también las huellas de los nuevos prompts.

El consumo confirmado registrado de esta recarga, incluyendo las pasadas v8–v11, pruebas de premisas, embeddings nuevos y prueba web, es **2.68369448 USD**. La separación por fase y las reservas están en el resumen; no es una factura ni el saldo restante de OpenAI. La fase anterior mantiene sus propias cifras y solicitudes inciertas. La disponibilidad se ha comprobado al ejecutar, sin afirmar cuánto crédito queda.

La aplicación se abre en http://127.0.0.1:8080. Para trasladar los datos o reconstruir el índice, consultar la [guía de ejecución](23_guion_demo_y_ejecucion.md). La demostración oficial con preguntas desconocidas y su plantilla sigue siendo una fase distinta de estas pruebas conocidas.
