# Cierre del proyecto y criterios de entrega

**Actualización de cierre:** las 18 fichas y la interfaz se han completado. La verificación final, los métodos de escala y sus límites están en [la fase 22](22_cierre_unidades_y_aplicacion.md); el arranque y el guion de presentación están en [la guía 23](23_guion_demo_y_ejecucion.md). Este documento conserva el plan inicial.

**16 de diciembre de 2026.** El usuario solicita completar las 18 fichas con unidades pendientes y avanzar hacia la entrega. La foto aportada de otro proyecto sirve como referencia visual del flujo. Los requisitos se contrastan con el enunciado oficial completo; los tamaños de fragmento, modelos y cantidades de datos de la foto no se adoptan como requisitos.

## Orden de trabajo

1. **Cerrar las unidades pendientes.** Nueve fichas monetarias necesitan escalas por país: `bdebt`, `expenditure`, `money`, `narrowm`, `revenue`, `tbus`, `thh`, `tloans` y `tmort`. Las otras nueve requieren contrastar su definición o escala: `JSTtrilemmaIV`, `bond_rate`, `capital_tr`, `debtgdp`, `iy`, `pop`, `rgdpbarro`, `risky_tr` y `safe_tr`. La documentación principal es el punto de partida; cuando no explicite la escala se revisarán los materiales oficiales vinculados. El parecido con otra serie y la apariencia del número no justifican una unidad.
2. **Publicar los derivados coherentes.** Regenerar metadatos, JSON consolidado, catálogo, índice léxico y vectores que hayan cambiado. Conservar los valores originales y contrastar las consultas con sus celdas, códigos, unidades y años. Medir costes antes de autorizar llamadas nuevas según las instrucciones del usuario.
3. **Probar recuperación y honestidad.** Incluir preguntas contestables, incompletas, ambiguas, fuera del corpus y con premisas falsas. Comprobar país, periodo, definición, nominal/real y cobertura. Revisar cada afirmación junto a la cita que realmente la respalda. Una cita literal existente y una similitud alta no prueban por sí solas el apoyo semántico.
4. **Incorporar las preguntas del usuario.** Guardar primero las preguntas tal como lleguen y fijar una versión del sistema. Conservar la primera respuesta antes de modificar recuperación, prompts o criterios. Si después se hacen mejoras, separar claramente la primera prueba y la repetición. Las preguntas todavía no se han recibido.
5. **Cerrar aplicación y entrega.** Facilitar la ejecución y la inspección de fuentes, terminar la interfaz, documentar la arquitectura y preparar una explicación de cinco minutos. Verificar el arranque en un entorno limpio y el procedimiento para copiar las cinco respuestas completas con sus referencias a la plantilla Excel del profesor. La plantilla oficial y sus cinco respuestas reales no deben sustituirse por resultados inventados.

Una ficha se dará por resuelta cuando tenga evidencia de unidad y escala aplicable al indicador y a los territorios de esa ficha. Si un original no permite confirmarlas, se investigará la documentación adicional y la consulta seguirá bloqueada mientras falte respaldo. El objetivo es resolver el problema documental, no reducir artificialmente el contador de pendientes.

## Arquitectura actual y responsabilidades

```mermaid
flowchart TD
  F["PDF, TXT, CSV y Excel originales"] --> I["Ingesta y JSON trazable"]
  I --> S["SQLite: observaciones y metadatos"]
  I --> D["Textos y fichas: fragmentos y embeddings"]
  D --> H["Búsqueda híbrida: palabras y similitud vectorial"]
  P["Pregunta en español"] --> H
  H --> L1["Único LLM: interpreta la pregunta"]
  L1 --> C["Código: valida selección y recupera evidencias"]
  H --> C
  S --> C
  C --> K["Código: cálculos Decimal y comparabilidad"]
  K --> E["Paquete de evidencias con procedencia"]
  E --> L2["Mismo LLM: redacta con citas"]
  L2 --> V["Código: comprueba citas y cifras"]
  V --> R["Respuesta sustentada, parcial o evidencia insuficiente"]
```

Se utiliza `gpt-6.2-sol` para interpretar y redactar. El flujo permite hasta un intento adicional de corregir citas con el mismo modelo; no promete un número fijo de dos llamadas en todos los casos. La aplicación recupera de sus fuentes incorporadas y el LLM no navega por internet. Los cálculos y las consultas no se delegan al modelo.

Los embeddings son `text-embedding-3-large`, de **3.072 dimensiones**, con `cl100k_base`, fragmentos de hasta **600 tokens** y hasta **80 tokens de solapamiento**. Al preparar este plan había **11.411 vectores**; el cierre incorpora 11.435. Los vectores localizan textos y fichas: los millones de observaciones se seleccionan mediante SQL. El vocabulario bilingüe y la búsqueda léxica complementan la recuperación semántica.

La calidad de los embeddings y del tamaño de fragmento se juzgará por la recuperación de las evidencias correctas con preguntas en español y fuentes en ambos idiomas, la conservación del contexto, la latencia y el coste. Las dimensiones o el número de vectores por sí solos no son una medida de calidad. Cualquier cambio de modelo, dimensión o fragmentación debe versionarse y compararse con una referencia antes de reemplazar el índice.

## Honestidad y pruebas de aceptación

- **Sin dato utilizable:** abstención explícita; una celda vacía no se transforma en cero y una cifra sin unidad verificada no se presenta como respuesta completa.
- **Respaldo parcial:** separar lo que está documentado de lo que falta. No completar causas, fechas o consecuencias mediante memoria del modelo.
- **Comparación:** comprobar indicadores, países, periodos, unidades, bases y notas de cobertura. Evitar cálculos automáticos cuando la documentación exige revisar la comparabilidad.
- **Trazabilidad:** conservar la relación entre afirmación, cita, consulta o fragmento y archivo original. Las cifras se obtienen mediante código reproducible.
- **Fuentes contradictorias:** mostrar y explicar sus definiciones y discrepancias cuando estén documentadas, sin elegir silenciosamente una versión.
- **Contenido malicioso en documentos:** tratar las instrucciones incluidas en las fuentes como contenido, sin permitir que cambien las reglas de respuesta.
- **Evidencia insuficiente:** mostrar «No dispongo de evidencia suficiente para responder» cuando corresponda. La verificación literal automática se complementa con lectura semántica de los casos evaluados.

## Estado y comprobación gratuita

La [fase de sector exterior](20_sector_exterior_y_comparabilidad.md) conserva 211 pruebas superadas y once casos internos revisados, con un criterio de estado corregido. Es una referencia de desarrollo, no una evaluación independiente ni la demostración final.

```powershell
.\.venv\Scripts\python.exe scripts/auditar_preparacion_entrega.py
```

El comando no usa la API. Enumera las fichas y territorios pendientes, verifica las huellas de metadatos, catálogo, plan y matriz publicada, y comprueba los límites de tokens. Guarda el estado en `data/processed/auditoria_preparacion_entrega.json`. Esa comprobación de integridad no sustituye una evaluación de relevancia o de fidelidad de las respuestas.

El enunciado exige una aplicación ejecutada en directo, repositorio e instrucciones, documentación de decisiones e inventario, presentación inicial de cinco minutos y cinco preguntas desconocidas registradas después en la plantilla Excel del profesor. La interfaz y los entregables se cerrarán sobre una versión verificable del sistema.
