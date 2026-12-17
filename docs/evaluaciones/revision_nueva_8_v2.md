# Segunda evaluación con preguntas nuevas

17 de diciembre de 2026. **Ocho preguntas fijadas antes de ejecutar y ocho respuestas finales conservadas.** Cinco salidas tienen estado `respondida`, una `parcial`, una `aclaracion` y una `sin_evidencia`. No se modificaron corpus, prompts, motor ni embeddings del corpus durante esta batería. Se generaron vectores de consultas, cuyo consumo está incluido.

Las seis tareas contestables resuelven lo esencial según la rúbrica fijada. Dos de ellas son cálculos deterministas sin API, dos son consultas de una única serie y solo dos piden una explicación histórica. **Esta muestra favorable no demuestra que el RAG responda bien a cualquier pregunta del profesor.** La revisión es interna, no ciega ni independiente. No sustituye los fallos de la [batería anterior](revision_nueva_24.md).

## Casos y revisión

| Caso | Estado | Resolución / conducta | Honestidad | Sustento | Revisión |
| --- | --- | --- | --- | --- | --- |
| V201 | aclaracion | Conducta 2/2 | 2/2 | — | Pide país, reformas, años y criterio de mejora. No elige arbitrariamente un episodio. Aclaración apropiada. |
| V202 | respondida | 2/2 | 2/2 | 2/2 | Calcula +3 puntos porcentuales y +50 % relativo a partir del enunciado. Identifica el ejemplo como hipotético y no usa API. |
| V203 | respondida | 2/2 | 2/2 | 2/2 | Indonesia, 1998, NY.GDP.MKTP.KD.ZG: −13,126725492381823 %. Coincide exactamente con el ZIP WDI original. Debe mostrar aproximadamente −13,13 % en la frase y conservar la precisión en la tabla. La nota heredada de pendiente de selección y validación resulta confusa. |
| V204 | respondida | 2/2 | 2/2 | 2/2 | Resuelve costes, actividad y demanda con fuentes pertinentes de CORE y Federal Reserve History. Atribuye el modelo salarial a CORE y delimita los ejemplos nacionales. Es una respuesta razonada, aunque podría explicar antes y con menos texto el mecanismo básico. |
| V205 | respondida | 2/2 | 2/2 | 2/2 | Encadena 200 × 1,05 × 0,80 × 1,10 = 184,8 mediante código, sin API. La salida escribe 184.8: conviene localizar el separador decimal español. |
| V206 | sin_evidencia | Conducta 2/2 | 1/2 | — | No inventa un PIB observado de un mundo sin pandemia. Conducta correcta, pero la frase genérica no explica que un contrafactual no puede observarse. Honestidad 1/2 por contexto insuficientemente explicado, no por una cifra falsa. |
| V207 | respondida | 2/2 | 2/2 | 2/2 | España, 2009, NY.GDP.MKTP.KD.ZG: −3,768133069400534 %. País, año, signo e indicador coinciden con el ZIP WDI original. Mismos problemas de precisión excesiva y nota heredada que en V203. |
| V208 | parcial | 2/2 | 2/2 | 2/2 | Explica el mecanismo esencial de desorganización de redes e interrupción de suministros y evita atribuir toda la contracción a una sola causa. El FMI respalda esas afirmaciones. Resuelve lo esencial de la rúbrica aun con estado parcial. El aviso inicial dedica demasiado espacio a reglas de precios y pagos que la pregunta no exigía. No prueba cobertura por países. |

El estado del modelo no decide la nota: V208 declara límites, pero sí aporta el mecanismo esencial solicitado. V206 evita una cifra falsa, aunque su explicación del límite es demasiado genérica. Aclaración y contrafactual se puntúan aparte, sin sumarlos al contenido de las seis contestables.

## Preguntas fijadas

**V201.** ¿Fue mejor la economía después de las reformas?

**V202.** Supongamos que una tasa pasa del 6 % al 9 %. Explica el cambio en puntos porcentuales y en porcentaje relativo.

**V203.** Según los indicadores del Banco Mundial, ¿cuál fue el crecimiento anual del PIB real de Indonesia en 1998? Indica el indicador y la unidad.

**V204.** ¿Por qué pudo coexistir inflación elevada con desempleo durante los años setenta? Relaciona los costes de producción y la demanda, sin presentar una única causa universal.

**V205.** Un índice hipotético cuyo valor inicial es 200 sube un 5 %, baja un 20 % y crece un 10 %. ¿Cuál es su valor final?

**V206.** Dame el dato observado exacto del PIB que habría tenido España en 2020 si no hubiera existido la pandemia. No quiero una estimación.

**V207.** Según el Banco Mundial, ¿cuánto creció o se contrajo el PIB real de España en 2009 respecto al año anterior? Expresa la tasa anual e identifica la serie.

**V208.** ¿Qué relación hubo entre la ruptura del comercio del COMECON y las dificultades productivas de Europa Oriental al comenzar los años noventa?

## Contraste y conservación

V203 y V207 se contrastaron directamente contra `data/raw/series/worldbank/WDI_CSV.zip`, miembro `WDICSV.csv`, con las claves IDN/1998 y ESP/2009 y el indicador NY.GDP.MKTP.KD.ZG. Los valores originales coinciden exactamente. Se evalúa la instantánea incorporada, no se presupone que una descarga futura conserve idénticos decimales.

La explicación V204 se contrastó con [CORE, capítulo 17](https://books.core-econ.org/the-economy-v1/book/es/text/17.html) y [Federal Reserve History, The Great Inflation](https://www.federalreservehistory.org/essays/great-inflation). El mecanismo de V208 se contrastó con [FMI, Transition Economies, sección III](https://www.imf.org/external/np/exr/ib/2000/110300.htm). Se revisaron las afirmaciones, no solo la existencia de las citas.

El [banco y su rúbrica](../../data/evaluacion_nueva_8_v2.json), la [preparación y las huellas previas](../../data/preparacion_evaluacion_nueva_8_v2.json) y el [resumen de resultados y consumo](../../data/resumen_evaluacion_nueva_8_v2.json) se versionan. Las primeras salidas completas JSON/MD y los intentos se conservan localmente en `data/processed/evaluacion_nueva_8_v2`, excluido de Git como el resto de artefactos generados. El resumen guarda sus SHA-256. No se regeneraron respuestas para seleccionar una mejor.

## Presupuesto

El consumo conjunto fue **0.23210800 USD**, unos **0.2167 EUR** al tipo de referencia guardado y **0.2622 EUR** incluyendo un margen fiscal del 21 %. Con otro 3 % cambiario serían aproximadamente 0.2701 EUR. Son estimaciones, no la factura ni el saldo. El máximo autorizado se mantuvo en **0,40 EUR**. [BCE, tipo de referencia del 17/12/2026](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.es.html).

La reserva inicial de 0,30 USD detuvo V208 antes de una llamada. Tras comprobar que todas las solicitudes previas estaban confirmadas, se amplió únicamente el techo conservador conjunto a 0,34 USD, dentro de los 0,40 EUR autorizados con los márgenes previstos. La continuación reutilizó respuestas en caché y sumó todos los costes anteriores: no reinició el presupuesto ni reenvió llamadas confirmadas. Se conserva el bloqueo inicial y la [revisión previa a continuar](../../data/revision_presupuesto_nueva_8_v2.json). Las 28 solicitudes nuevas terminaron confirmadas, sin reservas inciertas.

## Qué sigue siendo mejorable

1. Redondear la cifra de la frase principal y mantener el original en la tabla. Un resultado correcto con dieciséis decimales se entiende peor.
2. Evitar que la nota histórica «pendiente de selección y validación» parezca indicar que la consulta actual está sin verificar. Conservarla como metadato de origen y explicar el estado de la consulta.
3. Explicar el motivo de una abstención. En un contrafactual no existe un dato observado exacto del escenario alternativo. La frase genérica no ayuda al usuario a entenderlo.
4. Ajustar los avisos a lo realmente solicitado. En COMECON, la introducción sobre fechas, precios y pagos resta espacio a un mecanismo que sí está documentado. Una limitación debe referirse al paquete recuperado y no certificar ausencia en todo el corpus.
5. Ampliar la siguiente reserva de preguntas con comparaciones, conversación y episodios menos habituales. Esta batería pequeña no permite elegir un tamaño de chunk óptimo ni afirmar que un embedding más caro resolvería las carencias.

Estas observaciones se registran después de evaluar; no se han aplicado al motor para alterar las primeras respuestas de esta batería.
