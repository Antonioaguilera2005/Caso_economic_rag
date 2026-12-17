# Guion de arquitectura, unos dos minutos

Usar una sola diapositiva: [PowerPoint editable](arquitectura_rag.pptx) o [vista previa](arquitectura_rag.png). Las notas del presentador incluyen también las explicaciones y sus referencias. El tiempo es orientativo: conviene ensayarlo en voz alta. El enunciado reserva cinco minutos para la introducción; esta explicación cubre aproximadamente dos y deja margen para enseñar una pregunta y su fuente.

**0:00–0:20.** «Mi proyecto es un asistente de historia económica. Utiliza RAG: primero busca evidencias entre los materiales incorporados y después redacta una respuesta apoyada en ellas. La parte superior del diagrama muestra la preparación y la inferior, lo que ocurre al preguntar».

**0:20–0:40.** «Los documentos y bases de datos se consolidan en un JSON que conserva el origen, las unidades y el contenido. De ahí salen dos vías: un índice para localizar textos y una base SQLite para consultar cifras».

**0:40–1:00.** «Los textos se dividen en fragmentos de hasta 600 tokens, con 80 de solapamiento. Los embeddings tienen 3.072 dimensiones. Combino similitud semántica con BM25, que busca palabras: así puedo recuperar significado y también nombres o términos concretos».

**1:00–1:25.** «Al recibir la pregunta, un único modelo de lenguaje interpreta la intención. El código recupera pasajes y consulta las series necesarias. Las cifras y sus cálculos se obtienen mediante código, conservando país, periodo y unidad. El mismo modelo redacta después usando ese paquete de evidencias».

**1:25–1:50.** «Antes de mostrar la respuesta, el código comprueba citas y cifras. Puede responder, explicar qué parte falta, pedir una aclaración o abstenerse. Si la evidencia es parcial, el aviso aparece al principio».

**1:50–2:00.** «Comprobar una cita no garantiza que toda interpretación sea correcta. Por eso también evalúo respuestas nuevas y reviso sus fuentes. La prioridad es que el usuario pueda comprobar lo que el sistema afirma».

El diagrama simplifica la secuencia: el código realiza una primera recuperación antes de la interpretación y puede ampliar la búsqueda documental una vez. El LLM también selecciona pasajes pertinentes. No hay un modelo de lenguaje distinto para cada bloque ni navegación web durante las respuestas. El modelo de embeddings cumple una función diferente de la redacción.
