# Nuevo banco de preguntas y presentación propia

17 de diciembre de 2026. Se fijaron ocho preguntas antes de ejecutarlas y se conservaron sus ocho respuestas finales. Durante la evaluación no cambiaron el motor, los prompts ni el corpus. El [informe crítico](evaluaciones/revision_nueva_8_v2.md) separa las tareas contestables de los controles de ambigüedad y contrafactual. Es una revisión interna pequeña, no una evaluación independiente ni una nota universal.

El consumo conjunto fue **0,232108 USD**, aproximadamente **0,2622 EUR** con un margen fiscal del 21 %, dentro del máximo autorizado de **0,40 EUR**. Incluye las llamadas intermedias y los embeddings de las consultas. La reserva inicial detuvo una pregunta, que se terminó reutilizando las llamadas confirmadas bajo un techo conjunto de 0,34 USD. El registro conserva ambos pasos y suma sus costes. [Resumen verificable](../data/resumen_evaluacion_nueva_8_v2.json).

Se han superado seis pruebas locales del registro de API y del evaluador, tres de ellas nuevas. Verifican que el envío respeta el tope, que los costes confirmados y las reservas inciertas persisten al reabrir y que no se reinicia una sesión con otro presupuesto. No consumen API.

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_evaluacion_nueva_8 tests.test_api_directa -q
```

La [diapositiva editable](presentacion/arquitectura_rag.pptx) utiliza una composición propia centrada en el JSON y las dos formas de recuperar evidencia, con una [vista previa](presentacion/arquitectura_rag.png) y un [guion de dos minutos](presentacion/guion_2_minutos.md). Se cambian la paleta, la distribución y las ilustraciones respecto a la fotografía. No reproduce su gráfico de puntos ni sus tres listas de RRF.

Los datos visibles proceden del proyecto: **5.794.964.745 bytes de JSON**, **103 fuentes**, **12.562.840 observaciones** y **12.116 vectores de 3.072 dimensiones**. Los volúmenes del JSON y las observaciones se redondean para exponerlos. No representan millones de textos vectorizados. El troceado se prepara al incorporar o actualizar las fuentes: máximo 600 tokens y hasta 80 de solape, respetando párrafos o frases. No es un corte fijo cada 520 tokens ni se repite todo el proceso por pregunta.

El dibujo conserva el modelo compartido entre textos y consulta, BM25, coseno, RRF con k=60, el paquete acotado y la vía SQLite/Decimal para cifras. Agrupa los usos del mismo LLM y simplifica conexiones para evitar cruces. Las notas explican la recuperación previa a la interpretación, la ampliación acotada y los límites de 12/16 pasajes. Los identificadores de cita y la pregunta dibujada son ilustrativos. No hay un umbral de coseno universal tomado de la referencia.

Se ha abierto la única diapositiva en PowerPoint y se ha inspeccionado su exportación. Los textos y dibujos son objetos editables. Las comprobaciones de citas y cifras descritas no garantizan por sí solas que toda explicación causal sea correcta.
