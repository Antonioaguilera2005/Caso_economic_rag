# Ampliación general, cálculos y avisos más claros

17 de diciembre de 2026. Se amplía la base documental y se corrigen fallos observados. Se conserva la [evaluación anterior de preguntas nuevas](evaluaciones/revision_nueva_24.md), con sus respuestas incompletas y sus nueve casos sin respuesta final por presupuesto. Esta fase no reescribe sus notas ni presenta una evaluación universal.

## Datos e índice

**14 fuentes nuevas** incorporadas al JSON consolidado: conceptos de PIB, inflación, desempleo, política monetaria y fiscal, reformas estructurales y brecha de producción; más documentos de India, España, Reino Unido, transición económica, proteccionismo, Zimbabue y reconstrucción europea.

El JSON contiene ahora **103 fuentes**, **15,208,204 registros** y **12.562.840 observaciones numéricas**. Ocupa **5,794,964,745 bytes**. Las observaciones originales se conservan; no se han añadido cifras desde los textos. La consolidación verifica la copia de la base y recalcula los recuentos.

**141 vectores nuevos activos**, de **51,059 tokens**, reutilizando los 11.975 anteriores. La revisión final acortó dos extractos y generó otros dos vectores: se contabilizan **143 generaciones y 51,183 tokens reportados** en toda la fase, incluidos los dos reemplazados. El índice activo contiene **12.116 vectores de 3.072 dimensiones**, sobre **11.026 textos o fichas**: 7.443 documentales y 3.583 fichas de datos. Se mantienen `cl100k_base`, hasta 600 tokens y 80 de solapamiento. Las cifras históricas siguen en SQL.

Se corrigió la extracción de tablas usadas para maquetar narraciones: el informe del Reserve Bank of India aparecía casi vacío porque sus párrafos estaban dentro de una tabla HTML. El tratamiento editorial es explícito por fuente y conserva como tablas las filas realmente tabulares. Se retiraron metadatos de navegación de las ediciones HTML modernas del FMI. No se emplean resúmenes redactados para contestar una pregunta como sustitutos del documento.

La publicación escaneada de la OCDE contiene OCR imperfecto y diagramas. Solo se admiten dos extractos continuos muy breves, 24 palabras en total, de las páginas PDF 5 y 6, contrastados con su imagen. El resto de sus 44 páginas, imágenes y tablas no se da por aprobado para recuperación. Se corrigió también un metadato de adquisición: la página vacía del navegador no es la URL final del PDF. Tres URLs nuevas que rechazaban la descarga se conservan como fallidas; sus alternativas oficiales sí se incorporaron.

## Cambios de comportamiento

- **Ejercicios con datos del usuario:** variaciones y tasas encadenadas se calculan con Decimal y una gramática acotada, sin LLM, sin `eval` y sin exigir país o periodo. Se distinguen puntos porcentuales y variación relativa; un inicio cero no permite dividir. Se rechazan signos o datos ambiguos en vez de adivinarlos. Los resultados se identifican como datos del enunciado, con fórmula y procedencia, no estadísticas publicadas.
- **Citas de otros países:** el selector ve los países mencionados en el pasaje completo. Un control adicional detecta ámbitos ajenos y exige contexto extranjero explícito o una inferencia general identificada. La comparación entre países y los mecanismos generales siguen siendo posibles. Esto complementa la comprobación literal, sin certificar causalidad.
- **Menos avisos repetidos:** se retiran el aviso fijo bajo el cuadro de escritura, los rótulos redundantes de la respuesta parcial y el distintivo «Evidencia insuficiente». La carencia real se mantiene una vez, al principio de la respuesta parcial; una abstención completa conserva la fórmula exigida. El prompt concentra las carencias en ese lugar y pide evitar respuestas largas sobre otros episodios cuando no resuelven lo preguntado.
- **Contexto proporcional:** hasta tres objetivos principales usan como máximo 11.000 tokens de selección y 5.000 de evidencia; preguntas más amplias conservan 18.000 y 9.000. Los pasajes se mantienen enteros. Las búsquedas por aspecto y la ampliación acotada se conservan. Este ajuste no se presenta como óptimo para cualquier pregunta.

## Comprobaciones y resultado real

**284 pruebas de código superadas.** La auditoría mantiene cero fichas con unidad pendiente y verifica huellas, forma de la matriz y tamaños de tokens.

Sin consumo adicional se comprobaron los cinco casos de Smoot-Hawley, OECE, España 1959, India 1991 y Zimbabue: la fuente nueva esperada está presente tanto en el paquete de 11.000 como en el de 18.000 tokens. Es una comprobación de recuperación, no cinco respuestas calificadas.

Los ejercicios antes fallidos ya responden sin API: de 12 % a 9 % produce **−3 puntos porcentuales y −25 %**; el índice 100 que sube 10 % y cae 10 % termina en **99**. La prueba web usa el motor real con API deshabilitada e historial temporal; comprueba citas, exportación, consumo cero, aviso parcial único y móvil sin desbordamiento.

La respuesta antigua del seguimiento tailandés se somete al control nuevo y se detecta la cita de Argentina. La respuesta archivada se conserva; no se finge que se ha generado y verificado una nueva versión de ese seguimiento.

Por API se conservaron dos respuestas:

1. **India 1991, antes del ajuste de contexto:** pasa del marco genérico anterior a identificar desequilibrios fiscales y externos, deuda de corto plazo y reformas concretas con el banco central indio. Sigue marcada parcial y advierte que no documenta detalles inmediatos adicionales. La explicación cubre lo esencial mejor que la anterior, aunque su aviso todavía puede afinarse.
2. **IPC frente a deflactor, con el contexto final:** respuesta completa sobre canasta de consumo, producción interior, ponderaciones e importaciones/exportaciones, con CORE y FMI. La lectura semántica interna la considera pertinente y respaldada.

La pregunta de Zimbabue no llegó a una respuesta final por la reserva de presupuesto. Se conserva ese estado; no se cuenta como abstención económica ni como éxito. No se repitieron las 24 preguntas ni se ha probado de nuevo todo el temario. Los resultados de la primera fase y del contexto ajustado se guardan por separado.

## Coste y reproducción

Límite autorizado: **0,40 EUR adicionales**. Consumo registrado: **0.00665379 USD** en embeddings del corpus y **0.17983498 USD** en chat y preguntas, **0.18648877 USD** en total. Aproximadamente **0.17 EUR**, o **0.21 EUR** con un margen fiscal del 21 %. No es factura ni saldo. El techo técnico conjunto es 0,30 USD, con margen respecto del límite en euros.

La reserva preventiva detuvo el primer intento conceptual antes de completar la selección. Se ajustó el contexto, se conservó el intento anterior y se reutilizaron solicitudes compatibles. El mismo registro acumulado mantiene un techo de 0,275 USD para chat y preguntas; los embeddings del corpus tienen otro de 0,025 USD. Cada envío real se reserva antes de llamar y las solicitudes inciertas no se reenvían automáticamente.

Las trazas completas están en `data/processed/mejora_generales_040/`, excluidas de Git. El [resumen verificable](../data/resumen_mejoras_generales_040.json) conserva controles, costes y fuentes; el [presupuesto](../data/presupuesto_mejora_general.json) fija el límite. Las primeras salidas tienen sus huellas. Tras la prueba por API se acortaron los dos extractos de la OCDE y se corrigió el metadato de adquisición: las fuentes citadas en las respuestas de India e IPC/deflactor no cambian. Se conservan el plan y las transcripciones previos. La lógica del motor evaluado no cambia; el evaluador añade argumentos para carpetas nuevas sin reiniciar su gasto global.

Comprobaciones sin consumo:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe scripts/auditar_preparacion_entrega.py
.\.venv\Scripts\python.exe scripts/evaluar_mejora_generales_040.py --casos G01 --pasada comprobacion
```

El último comando fija otra preparación y no llama a la API. Añadir `--ejecutar-api` utiliza el mismo gasto acumulado de esta fase; una carpeta nueva no concede más presupuesto. Las instrucciones para trasladar datos e índices siguen en la [guía de ejecución](23_guion_demo_y_ejecucion.md).

## Fuentes incorporadas

- [Assessment of Reforms: India, 1991–2003](https://www.rbi.org.in/scripts/PublicationReportDetails.aspx?ID=333).
- [El Banco de España en la economía: estabilización y apertura](https://coleccion.bde.es/s/vap_arc/el-banco-de-espana-en-la-economia/).
- [Revisiting the Norman Conquest of $4.86: Britain’s return to gold in 1925](https://www.bankofengland.co.uk/speech/2025/june/andrew-bailey-opening-remarks-at-britains-return-to-the-gold-standard-in-1925-conference).
- [Transition Economies: An IMF Perspective on Progress and Prospects](https://www.imf.org/external/np/exr/ib/2000/110300.htm).
- [Gross Domestic Product: An Economy’s All](https://www.imf.org/en/publications/fandd/issues/series/back-to-basics/gross-domestic-product-gdp).
- [Inflation: Prices on the Rise](https://www.imf.org/en/Publications/fandd/issues/Series/Back-to-Basics/Inflation).
- [Monetary Policy: Stabilizing Prices and Output](https://www.imf.org/en/Publications/fandd/issues/Series/Back-to-Basics/Monetary-Policy).
- [Fiscal Policy: Taking and Giving Away](https://www.imf.org/external/pubs/ft/fandd/basics/36-fiscal-policy.htm).
- [Unemployment: The Curse of Joblessness](https://www.imf.org/external/pubs/ft/fandd/basics/32-unemployment.htm).
- [Structural Policies: Fixing the Fabric of the Economy](https://www.imf.org/external/pubs/ft/fandd/basics/24_strucutral-policies.htm).
- [What Is the Output Gap?](https://www.imf.org/external/pubs/ft/fandd/2013/09/basics.htm).
- [Protectionism in the Interwar Period](https://history.state.gov/milestones/1921-1936/protectionism).
- [Public Information Notice: IMF Executive Board Concludes 2009 Article IV Consultation with Zimbabwe](https://www.imf.org/en/news/articles/2015/09/28/04/53/pn0953).
- [OECD Observer: Marshall Plan, 20th Anniversary (1967)](https://www.oecd.org/content/dam/oecd/en/publications/reports/1967/06/oecd-observer-marshall-plan-20th-anniversary_7d2cd1e1/56b87749-en.pdf).

La ampliación mejora mecanismos y episodios concretos. Persisten lagunas, rupturas históricas y preguntas que necesitan aclaración. Conservar una abstención justificada sigue siendo preferible a completar una explicación sin respaldo.
