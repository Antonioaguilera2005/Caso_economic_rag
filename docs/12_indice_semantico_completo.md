# Índice semántico completo y evaluación

Continuación posterior: el [prototipo conversacional](13_rag_conversacional.md) ya conecta esta búsqueda con interpretación, consultas numéricas y redacción con citas. Los estados de integración pendientes descritos aquí corresponden a la fase de indexación.

**14 de diciembre de 2026.** El usuario autorizó ejecutar el plan preparado. La generación ha terminado y el índice ya se puede consultar. Esta fase cubre la recuperación; la interpretación de preguntas, las consultas numéricas automáticas y la redacción del único LLM siguen pendientes de integración.

## Resultado y consumo real registrado

| Medición | Resultado |
| --- | ---: |
| Modelo | `text-embedding-3-large` |
| Dimensiones | 3.072 |
| Entradas semánticas del corpus | **10.678** |
| Vectores reutilizados del piloto | 64 |
| Vectores nuevos | 10.614 |
| Solicitudes completadas en esta ejecución | 129 |
| Solicitudes rechazadas en esta ejecución | 0 |
| Tokens de uso informados por OpenAI | **4.713.886** |
| Coste calculado de esta ejecución | **0,61280518 USD** |
| Límite global fijado para el trabajo | 0,70 USD |

El coste se calcula con la [tarifa estándar oficial del modelo](https://developers.openai.com/api/docs/models/text-embedding-3-large), verificada el mismo día: 0,13 USD por millón de tokens. No sustituye a la factura o sus posibles ajustes. El piloto previo consumió otros 0,00397124 USD; el total calculado de ambas fases es 0,61677642 USD.

La caché compartida conserva **10.698 vectores**: los 10.678 del corpus y las 20 preguntas del piloto. Su nombre histórico continúa siendo `data/indexes/piloto_embeddings.sqlite`. El registro completo contiene 130 solicitudes completadas y el rechazo de autenticación anterior al piloto. Las preguntas de evaluación se reutilizaron sin llamadas adicionales.

- [Estado final del trabajo y consumo](../data/processed/estado_vectores_completos.json).
- [Control del índice publicado](../data/processed/control_indice_semantico.json).
- [Plan ejecutado, textos y procedencia](../data/processed/plan_vectores_completos.json).

## Qué está indexado

El índice representa **9.830 entradas distintas**: 6.247 textos documentales y 3.583 fichas de datos. Algunas descripciones se dividen en varios fragmentos semánticos; al buscar se agrupan por ficha y se conserva la puntuación máxima, evitando repetirla en los resultados.

Se mantienen las 6.282 referencias documentales originales, incluidas las copias exactas de un texto. Cada resultado conserva fuente, registro, URL, huella y ubicación cuando corresponda. Los fragmentos de una descripción incluyen sus posiciones dentro del texto derivado y su relación con la ficha completa.

La matriz contiene vectores normalizados en `float64`, sin reducir las dimensiones ni la precisión almacenada en la caché. Ocupa **262.422.656 bytes** en formato NPY y se carga mediante acceso mapeado a memoria. NumPy realiza la comparación matricial; no se necesita GPU. Los datos económicos y sus cálculos continúan en SQLite.

Se comparan tres métodos:

- **Léxico:** el índice FTS5 y el glosario bilingüe ya preparados.
- **Semántico:** similitud coseno sobre todos los vectores, agrupada por documento o ficha.
- **Híbrido:** fusión RRF de las primeras cien posiciones de cada método, con pesos iguales y constante 60. No se suman directamente BM25 y coseno.

Los pesos y la ventana se fijaron antes de medir estos resultados. La búsqueda semántica es el método predeterminado del nuevo comando; la híbrida está disponible para comparar. No se ha ajustado el sistema para hacer desaparecer los fallos de este conjunto de preguntas.

## Evaluación sobre el corpus completo admitido

Se han utilizado las veinte preguntas conocidas: ocho parejas positivas español–inglés, dos controles sin evidencia esperada y dos preguntas numéricas que requieren SQL. Las métricas de recuperación solo se calculan sobre las dieciséis positivas, con las referencias previamente definidas.

| Método | Español: referencia primera | Español: entre cinco | Inglés: referencia primera | Inglés: entre cinco |
| --- | ---: | ---: | ---: | ---: |
| Léxico | 4/8 | 4/8 | 5/8 | 5/8 |
| Semántico | 1/8 | **7/8** | 5/8 | **8/8** |
| Híbrido | 5/8 | 7/8 | 6/8 | 7/8 |

En conjunto, la referencia prevista aparece entre los cinco primeros resultados semánticos en **15/16 casos**, frente a 9/16 con búsqueda léxica. Las dieciséis aparecen entre los veinte primeros resultados semánticos. La fusión híbrida sitúa la referencia en primer lugar en 11/16 casos, pero recupera 14/16 entre los cinco primeros.

**El orden inicial sigue necesitando mejora**, especialmente en español: que una referencia aparezca entre los cinco primeros no demuestra que el primer pasaje conteste la pregunta. Por ejemplo, la referencia esperada de `P05_es` aparece en la posición 17 semántica y en la 3 híbrida. En `P06_en` sucede lo contrario: posición 1 semántica y 21 híbrida. Los párrafos sobre temas relacionados o periodos distintos pueden adelantarse a la evidencia específica.

Las comparaciones tardaron aproximadamente 0,07–0,38 segundos por pregunta en esta ejecución, una vez cargado el índice. La cifra excluye el arranque, la verificación de archivos y cualquier solicitud de API. No constituye una garantía de latencia en otras máquinas.

- [Métricas por pregunta, método e idioma](../data/processed/evaluacion_corpus_completo.json).
- [Primeros cinco resultados con citas de todas las pruebas](../data/processed/resultados_corpus_completo.json).
- [Ejemplo de pregunta española que recupera evidencia inglesa](../data/processed/ejemplo_busqueda_semantica.json).

### Límites de la evaluación

El conjunto es pequeño y conocido. Las evidencias de referencia se eligieron al preparar el piloto, sin anotación exhaustiva de todos los pasajes alternativos válidos. Esta evaluación amplía el conjunto de candidatos al corpus completo, pero no es una prueba ciega ni una estimación generalizable de calidad.

Las preguntas sin evidencia también recuperan vecinos temáticos. **No se ha demostrado abstención** ni se ha fijado un umbral fiable. Las preguntas numéricas reciben descripciones candidatas; sus cifras deben obtenerse mediante una consulta de serie concreta. El sistema todavía no produce respuestas de chat.

## Consultar sin pagar de nuevo por las pruebas conocidas

Esta pregunta ya tiene un vector en caché:

```powershell
.\.venv\Scripts\python.exe scripts/buscar_semantico.py "¿Qué acontecimiento político en Irán estuvo relacionado con el segundo shock petrolero de los años setenta?" --limite 5

# También hay preguntas en inglés ya preparadas:
.\.venv\Scripts\python.exe scripts/buscar_semantico.py "Which two institutions did the Bretton Woods conference agree to create?" --limite 5

# Comparar la fusión híbrida:
.\.venv\Scripts\python.exe scripts/buscar_semantico.py "Which two institutions did the Bretton Woods conference agree to create?" --metodo hibrida --limite 5

# Filtros explícitos, sin elección automática de fuente:
.\.venv\Scripts\python.exe scripts/buscar_semantico.py "Which two institutions did the Bretton Woods conference agree to create?" --fuente FRH_BRETTON_CREACION
```

Para una pregunta nueva, el comando muestra su previsión y se detiene sin enviar solicitudes. La opción `--ejecutar-api` autoriza vectorizarla con un presupuesto independiente por consulta, de 0,001 USD por defecto. El vector queda guardado para reutilizarse. El método exclusivamente léxico no necesita vectorizar la pregunta.

```powershell
# Previsión de una pregunta nueva: sin API.
.\.venv\Scripts\python.exe scripts/buscar_semantico.py "¿Qué evidencia tenemos sobre el patrón oro?"

# Esta opción sí permite consumo de API para la pregunta nueva:
.\.venv\Scripts\python.exe scripts/buscar_semantico.py "¿Qué evidencia tenemos sobre el patrón oro?" --ejecutar-api --presupuesto-usd 0.001 --salida-json data/processed/busqueda_patron_oro.json
```

Los resultados declaran `candidatos_requieren_verificacion`. Ni la similitud ni el puesto se presentan como probabilidad de verdad. Una ficha de indicador no respalda por sí sola el valor de una observación.

## Reanudación y controles de gasto

El plan se valida contra los textos, los intervalos de fragmentación, las referencias, el tokenizador, los códigos del preparador y las huellas de entrada antes de llamar a OpenAI.

Cada solicitud se registra antes del envío y cada lote completado guarda sus vectores. El trabajo mantiene un presupuesto persistente, de forma que reanudarlo no reinicia el gasto contabilizado. Al terminar se fija el conjunto de solicitudes del trabajo para separarlo de las consultas posteriores.

Un bloqueo del sistema operativo evita dos generaciones completas simultáneas. Las cabeceras públicas de límites permiten espaciar solicitudes. Solo se reintentan rechazos explícitos y temporales por velocidad, de forma acotada; los fallos de autenticación o cuota detienen el proceso. Las solicitudes con resultado ambiguo bloquean la reanudación hasta revisar su uso. Se sigue la [documentación oficial de límites de OpenAI](https://developers.openai.com/api/docs/guides/rate-limits).

La clave se carga desde la configuración local únicamente cuando se autoriza enviar solicitudes. No se registra su valor ni las cabeceras de autenticación. Los originales, las matrices, las bases de datos, los artefactos generados y `.env` continúan excluidos de Git.

```powershell
# Previsión local:
.\.venv\Scripts\python.exe scripts/generar_vectores_completos.py --presupuesto-usd 0.70

# Ejecución o reanudación explícita: puede generar consumo si faltan vectores.
.\.venv\Scripts\python.exe scripts/generar_vectores_completos.py --ejecutar-api --presupuesto-usd 0.70

# Construcción de la matriz y evaluación, sin API:
.\.venv\Scripts\python.exe scripts/construir_indice_semantico.py
.\.venv\Scripts\python.exe scripts/evaluar_corpus_completo.py
```

## Verificación y siguiente fase

Pasan **129 pruebas**. Se cubren el presupuesto global, la reanudación, la exclusión de solicitudes futuras del gasto del trabajo, el bloqueo concurrente, la prohibición de repetir resultados ambiguos, los límites del proveedor, la agrupación de fragmentos, RRF y las consultas sin autorización de API. `pip check` no detecta dependencias incompatibles. El comando de búsqueda real se ha probado con una pregunta española del piloto, conservando las citas y sin nuevas solicitudes.

La siguiente fase integra la interpretación de preguntas con selección de fuente, periodo e indicador; después, las consultas numéricas y la redacción del único LLM con citas, contraste de evidencias y abstención. Se necesita ampliar la evaluación con preguntas nuevas, numéricas, ambiguas y sin respuesta antes de afirmar que el RAG conversacional es fiable.

Las 399 fichas numéricas con unidad pendiente y los problemas documentales recogidos en la fase anterior siguen siendo límites de los datos. El índice incluye el contenido admitido; no transforma automáticamente en evidencia las páginas, tablas o figuras apartadas para revisión.
