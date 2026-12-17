# Respuestas parciales e historial de conversaciones

17 de diciembre de 2026. Revisión de las dos preguntas probadas por el usuario y actualización de la aplicación. Esta fase cambia presentación e historial; no añade fuentes ni atribuye al corpus una cobertura nueva.

## Valoración crítica

La respuesta sobre Volcker funciona mejor porque identifica la decisión de política monetaria y explica su mecanismo en dos párrafos, con citas concretas. No necesita añadir una larga introducción ni un inventario de cautelas para esa pregunta puntual.

La respuesta sobre la Unión Soviética es honesta, pero más débil: documenta una desaceleración y una secuencia política, sin identificar los mecanismos específicos del colapso. Esas dos cosas no equivalen a contestar qué factores lo causaron. Además, repite sus carencias en los párrafos y al final, de modo que el lector llega tarde al alcance real de la respuesta.

El criterio adoptado es **límite concreto primero y contenido respaldado después**. Por ejemplo: «Falta evidencia específica sobre los mecanismos del deterioro soviético al final de la década. Con ese límite, las fuentes sí documentan una desaceleración previa y sitúan la disolución en 1991». Es una propuesta de presentación, no una causa nueva ni un texto incorporado al corpus.

## Presentación

Las respuestas parciales comienzan con la carencia declarada y continúan con «Con ese límite, las fuentes respaldan lo siguiente». No terminan con una fórmula que parezca negar lo que sí se acaba de aportar. Cuando no existe una respuesta sustentable, se mantiene «No dispongo de evidencia suficiente para responder».

Se conserva el texto de las afirmaciones, sus citas, las tablas y las unidades. La presentación de chats antiguos se reconstruye desde sus campos estructurados: no se reescriben los archivos originales. La copia y el Markdown usan el orden actualizado; la exportación JSON conserva los registros originales. Al continuar un chat parcial, la limitación queda también al principio del contexto que recibe el intérprete.

## Interfaz

La aplicación tiene barra lateral con conversaciones, búsqueda por título y por las preguntas del chat, botón de nuevo chat, chat activo recordado y navegación sin nuevas llamadas al modelo. El diseño utiliza una zona de lectura central, mensajes del usuario discretos, compositor fijo fuera del área de desplazamiento y fuentes desplegables. En móvil, la barra lateral se abre sobre el chat y se cierra al elegir una conversación o pulsar Escape.

El historial se restaura desde `data/processed/conversaciones/`, incluyendo las conversaciones anteriores a esta interfaz. Los metadatos de cada chat y los identificadores de solicitudes se guardan por separado de las respuestas. Abrir o recargar un chat no reenvía preguntas. Se comprueba también el caso de un reinicio entre guardar una respuesta y actualizar su diario, para no volver a generar una respuesta ya obtenida.

Las conversaciones antiguas con presupuestos finitos continúan con un registro API nuevo sin límite, conservando el registro anterior y sus costes. La web sigue conectada directamente a la API, sin controles de activación o presupuesto. Si un archivo del historial no puede leerse completo, no se sobrescribe ni se continúa como si estuviera vacío.

## Comprobaciones y límites

- **273 pruebas de código superadas**, incluidas persistencia, continuidad del contexto, recuperación de registros anteriores e idempotencia tras reinicio.
- **42 respuestas anteriores verificadas sin modificar afirmaciones o citas**; en las parciales cambia el orden de presentación. No es una nueva evaluación del contenido ni una muestra independiente.
- Pruebas de navegador con servidor real y modelo simulado: navegación, búsqueda, copia, exportación, citas, error de saldo separado de abstención, ausencia de controles de gasto y vistas de 1440, 390 y 320 píxeles.
- Reinicio de la aplicación real: **8 conversaciones recuperadas**, incluidas las dos preguntas del usuario; **9 registros originales sin modificar**.
- Reproducción de las dos preguntas con el motor real y caché, incluida la continuación tras reabrir el chat. Las redacciones originales se mantienen y no se realizan llamadas nuevas al proveedor.

Las comprobaciones de esta fase no consumieron API. El [resumen verificable](../data/resumen_interfaz_chats.json) diferencia pruebas simuladas, consulta del historial real y motor real desde caché. La [última evaluación semántica completa](26_recarga_y_validacion_final.md) conserva sus cifras y limitaciones.

La respuesta soviética sigue incompleta. Una interfaz más clara y una abstención bien colocada no sustituyen fuentes específicas ni validan una explicación causal que no está en la evidencia.
