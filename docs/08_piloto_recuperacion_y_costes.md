# Piloto de recuperación y momento de activar la API

**Referencia histórica del piloto.** El estado actual, los nuevos vectores y el consumo de la última ampliación están en [la fase 28](28_mejoras_generales_y_avisos.md).

La fase posterior ya ha [completado el índice semántico y su evaluación](12_indice_semantico_completo.md). Las cantidades de vectores y consumo de este documento corresponden al piloto inicial.

Preparación del **13 de diciembre de 2026**, inicialmente sin ejecutar la API por indicación del usuario. **Actualización del 14 de diciembre:** el usuario configuró la clave y se completó el piloto real. Hubo un primer intento rechazado por autenticación y una solicitud completada tras actualizar `.env`. Hay **84 vectores en caché**. OpenAI informó de **30.548 tokens**, con coste calculado de **0,00397124 USD** según la tarifa consultada. [Resultados y representación textual de los datos](10_datos_en_texto_y_resultado_piloto.md).

## Qué está preparado

| Elemento | Resultado |
| --- | ---: |
| Fragmentos de la muestra | 64 |
| Fuentes representadas | 42 |
| Fragmentos en inglés / español | 44 / 20 |
| Preguntas | 20 |
| Preguntas positivas con evidencia conocida | 16: ocho pares español–inglés |
| Controles sin evidencia esperada | 2: pregunta sobre el valor exacto del PIB en 2035, en ambos idiomas |
| Controles para consulta numérica | 2: desempleo anual de España en 2015, en ambos idiomas |
| Relaciones entre preguntas y fragmentos esperados | 22 |
| Tokens de los documentos | 30.131 |
| Tokens de las preguntas | 417 |
| Total de tokens sin caché | 30.548 |

Las preguntas positivas cubren la Gran Depresión, Bretton Woods, los shocks petroleros, el compromiso del BCE de preservar el euro, recesión y desempleo, estabilizadores automáticos y el impacto provincial de la pandemia. Cinco temas tienen evidencia en inglés y tres en español, lo que permite observar recuperación entre idiomas en ambos sentidos.

La muestra incluye **11 fragmentos con evidencia de referencia**, **34 para completar la cobertura de fuentes** y **19 distractores adicionales**, seleccionados mediante un orden reproducible. Las evidencias conocidas se incorporan deliberadamente: es un diagnóstico pequeño para comprobar el funcionamiento, **no una evaluación ciega del corpus completo**. Las referencias alternativas o solapadas se aceptan como respaldo de la misma pregunta. No se presupone que todas las demás sean irrelevantes.

Los controles numéricos deben resolverse con las consultas SQLite ya disponibles. La cercanía de un texto sobre desempleo no acredita una cifra de 2015. Los controles sobre 2035 sirven para inspeccionar resultados relacionados que no permiten conocer un valor futuro exacto; todavía no se mide abstención conversacional ni se fija un umbral de similitud.

## Archivos

- [Preguntas revisables](../data/evaluacion_recuperacion.csv): pares bilingües, tipo de consulta y pasajes de referencia.
- [Tarifa registrada](../data/tarifa_embeddings.csv): modelo, precio, fecha y fuente oficial.
- [Muestra documental](../data/processed/piloto_recuperacion/muestra.csv).
- [Motivo de selección de cada fragmento](../data/processed/piloto_recuperacion/seleccion.csv).
- [Preguntas con tokens](../data/processed/piloto_recuperacion/preguntas.csv).
- [Evidencias esperadas](../data/processed/piloto_recuperacion/evidencias_esperadas.csv).
- [Presupuesto y huellas](../data/processed/piloto_recuperacion/control_piloto.csv).
- [Validación de la preparación](../data/processed/piloto_recuperacion/validacion_preparacion.csv).

Los archivos preparados están en `data/processed/piloto_recuperacion/`. Los vectores se guardarán localmente en `data/indexes/piloto_embeddings.sqlite`, excluido de Git. Las preguntas y la tarifa de referencia sí forman parte del código reproducible del proyecto.

## Cuándo empieza el consumo y cuánto se estima

La extracción, el CSV, SQLite, la fragmentación, la tokenización, la selección de esta muestra y sus validaciones se ejecutan localmente. **La primera llamada facturable de esta prueba será la petición de embeddings a OpenAI**, que se habilita expresamente con `--ejecutar-api`.

Se mantiene `text-embedding-3-large`. La tarifa estándar consultada es **0,13 USD por millón de tokens de entrada**. Para esta muestra: `30.548 × 0,13 / 1.000.000 = 0,00397124 USD`, aproximadamente **0,004 USD**. Es una estimación de consumo de embeddings, antes de impuestos y de posibles condiciones de cuenta. [Modelo y tarifa oficial](https://developers.openai.com/api/docs/models/text-embedding-3-large).

Como referencia para una fase posterior, los 2.730.864 tokens de los cuerpos de los 6.282 fragmentos documentales anteriores costarían aproximadamente **0,355 USD**, antes de deduplicar. Esa cifra no incluye las nuevas fichas descriptivas de datos, nuevas preguntas, generación de respuestas, otros modelos ni servicios. Las 12,5 millones de observaciones numéricas seguirán consultándose en SQLite.

Si necesitas comprar créditos prepago, OpenAI establece una **compra mínima de 5 USD**. La compra añade saldo; esta prueba consumiría una fracción de ese saldo. Comprueba primero si tu organización ya tiene créditos disponibles. La configuración de prepago incluye opciones de recarga automática que conviene revisar al elegir cómo financiar la cuenta. [Facturación prepago oficial](https://help.openai.com/en/articles/8264644-setting-up-and-managing-prepaid-api-billing).

La facturación de la API es independiente de la suscripción de ChatGPT. Los créditos promocionales, si tu cuenta dispone de ellos, se consultan en la organización de API correspondiente. [Facturación de ChatGPT y de API](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform).

## Preparación y previsión gratuitas

```powershell
.\.venv\Scripts\python.exe scripts/preparar_piloto_recuperacion.py
.\.venv\Scripts\python.exe scripts/validar_preparacion_piloto.py
.\.venv\Scripts\python.exe scripts/evaluar_piloto_recuperacion.py
```

El último comando muestra el coste de las entradas todavía no guardadas, sin crear un cliente de API ni comprobar credenciales en el servidor. No calcula ni inventa puntuaciones de recuperación.

La preparación comprueba el SHA-256 de los fragmentos validados. La validación confirma que las 64 filas coincidan literalmente con el corpus, que cubran sus 42 fuentes candidatas, que cada pregunta positiva tenga evidencia presente y que cada par bilingüe use la misma referencia. También vuelve a comprobar los tokens y el coste calculado.

## Ejecución explícita con coste de API

La clave de OpenAI se configura en `OPENAI_API_KEY` del archivo `.env`, siguiendo [la configuración existente](02_configuracion_openai.md). El token de GitHub cumple otra función. La clave se escribe en el editor local y se mantiene fuera del chat y de Git.

El comando que **sí produce consumo de API** será:

```powershell
.\.venv\Scripts\python.exe scripts/evaluar_piloto_recuperacion.py --ejecutar-api --presupuesto-usd 0.01
```

Ese comando se ejecutó el 14 de diciembre con el presupuesto indicado. Los vectores ya están guardados: repetir la evaluación con `--solo-cache` no produce nuevas llamadas. Las nuevas fichas descriptivas de bases de datos todavía no están vectorizadas.

El programa comprueba el presupuesto antes de crear el cliente. El límite inicial es **0,01 USD estimados por ejecución**, usando la tarifa registrada, y **40.000 tokens pendientes** como máximo. Es un control de esta herramienta basado en la tarifa consultada; los impuestos, otros usos de la cuenta y los cambios de precio se gestionan por separado. La tarifa debe revisarse si se retoma el proyecto más adelante.

Se enviaría una única petición con **84 entradas distintas**: 64 cuerpos de fragmentos y 20 preguntas. Los pasajes de referencia y las etiquetas de evaluación no se envían como pistas. No se llama al modelo conversacional ni a herramientas de búsqueda. El buscador posterior compara vectores sobre esta muestra local.

## Caché, comprobaciones y resultados pendientes

La clave de caché depende del modelo, las dimensiones y la huella del texto exacto. Los textos ya representados se reutilizan. Se solicitan 3.072 dimensiones y se normalizan los vectores para calcular similitud coseno. Antes de guardar una respuesta se comprueban modelo, cantidad, índices, dimensiones, finitud y norma de todos los vectores. La escritura completa es transaccional.

El cliente no realiza reintentos automáticos. Si una llamada queda sin confirmar, el lote se registra como ambiguo y se evita repetirlo automáticamente: puede haber uso en el proveedor aunque no se haya recibido la respuesta. El registro local conserva tokens previstos, uso reportado e identificador de solicitud, sin guardar la clave.

Después de una ejecución real, se podrán recalcular las métricas sin nuevas llamadas:

```powershell
.\.venv\Scripts\python.exe scripts/evaluar_piloto_recuperacion.py --solo-cache
```

Cuando existan los vectores, la evaluación generará `recuperados.csv`, `metricas.csv`, `resumen_metricas.csv` y `resultado_piloto.csv`. Comparará acierto en el primer resultado, acierto entre los cinco primeros y rango recíproco medio para las preguntas positivas, por idioma. Los controles se inspeccionarán por separado. Una similitud alta no demuestra que un pasaje contenga una respuesta.

Las métricas reales del piloto están en `data/processed/piloto_recuperacion/`: acierto en el primer resultado y entre los cinco primeros de **8/8 preguntas positivas en español y 8/8 en inglés**, con rango recíproco medio 1 en ambos grupos. Los controles se inspeccionan por separado y no representan una medición de abstención. La batería local completa suma ahora **98 pruebas superadas**; sus pruebas de API utilizan clientes simulados y no consumen créditos.
