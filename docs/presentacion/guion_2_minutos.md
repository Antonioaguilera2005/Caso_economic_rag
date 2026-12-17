# Guion de arquitectura, unos dos minutos

Usar la [presentación final](presentacion_final_rag.pptx), también guardada como [arquitectura del RAG](arquitectura_rag.pptx), o su [vista previa](arquitectura_rag.png). Es una sola diapositiva. Los tiempos son orientativos: conviene ensayarla en voz alta. Las notas del presentador incluyen también las referencias.

**0:00–0:20.** «Mi proyecto es un asistente de historia económica. Parte de un JSON maestro de 5,8 GB que conserva el contenido y la procedencia de 103 fuentes. Las bases de datos aportan unos 12,6 millones de observaciones, que consulto mediante SQLite».

**0:20–0:40.** «El bloque superior representa la preparación de los textos. Se hace al incorporar o actualizar las fuentes. Los fragmentos tienen como máximo 600 tokens y hasta 80 de solape, respetando párrafos o frases. El naranja representa el texto que reaparece para conservar contexto».

**0:40–1:05.** «Los fragmentos y las fichas se representan mediante 12.116 vectores de 3.072 dimensiones. Uso text-embedding-3-large tanto para los textos como para la pregunta. Así puedo comparar su significado, también cuando la consulta está en español y la fuente en inglés».

**1:05–1:30.** «La pregunta alimenta dos búsquedas. El coseno encuentra significado parecido. BM25 busca palabras y nombres, con un glosario bilingüe. RRF combina las posiciones de ambas listas, sumando uno dividido entre 60 más cada puesto. Después selecciono un paquete limitado de pasajes pertinentes».

**1:30–1:50.** «Para cifras, SQLite y Decimal conservan país, periodo y unidad y permiten cálculos reproducibles. El mismo modelo gpt-6.2-sol interpreta la petición, selecciona pasajes y redacta con las evidencias. No recibe el JSON completo. El código comprueba después las citas y las cifras».

**1:50–2:00.** «Si falta respaldo, el sistema explica el límite o pide aclaración. Las comprobaciones automáticas ayudan, pero no garantizan toda explicación causal. Por eso también reviso las respuestas y sus fuentes».

El dibujo agrupa funciones: hay una recuperación inicial antes de interpretar y una ampliación acotada posterior. No representa todos los usos del LLM como una única llamada al final. Para hasta tres objetivos admite 12 pasajes y 5.000 tokens; en consultas amplias, 16 pasajes y 9.000 tokens. RRF considera hasta 100 candidatos por vía. No existe un umbral de coseno universal tomado de la fotografía. El troceado no implica cortar siempre cada 520 tokens ni reprocesar todos los documentos en cada pregunta. No hay navegación web durante las respuestas.
