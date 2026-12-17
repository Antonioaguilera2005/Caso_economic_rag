# Ejecución y guion de la demostración

**Versión comprobada: 17 de diciembre de 2026, Windows y Python 3.12.** El sistema utiliza OpenAI por API para generación y embeddings. No necesita GPU. La aplicación web y los datos se ejecutan localmente. [Ampliación y comprobaciones actuales](28_mejoras_generales_y_avisos.md); [historial e interfaz](27_interfaz_con_historial_y_limites.md); [evaluación anterior de preguntas nuevas](evaluaciones/revision_nueva_24.md).

## Arranque en este ordenador

Desde la carpeta del proyecto:

```powershell
.\.venv\Scripts\python.exe scripts/servidor_web.py --puerto 8080
```

Abrir `http://127.0.0.1:8080`. La página `http://127.0.0.1:8080/arquitectura` sirve para explicar el diseño. Si el puerto ya está ocupado por esta aplicación, utilizar la instancia abierta o detenerla con Ctrl+C en su terminal antes de arrancar otra.

Escribir y enviar la pregunta. La web está conectada a la API por defecto, sin casillas ni presupuesto por sesión. La caché evita repetir llamadas compatibles; las preguntas nuevas consumen la API automáticamente. El registro interno conserva costes, reservas y estado de cada solicitud. El modo `--solo-cache` es una opción técnica de pruebas del servidor, no un paso para utilizar la web normal.

La clave debe estar en `.env`, en `OPENAI_API_KEY`; el modelo configurado debe coincidir con `gpt-6.2-sol` y los embeddings con `text-embedding-3-large`. La clave no se introduce en la página, no se copia al repositorio y no se incluye en las exportaciones. Una clave y el crédito disponible se comprueban al llamar al proveedor; tener un `.env` no garantiza que la cuenta permita solicitudes.

La barra lateral permite reabrir y buscar los chats anteriores. Recargar la página conserva el chat activo; reiniciar el servidor recupera el historial guardado. **Nuevo chat** inicia una conversación independiente. Los originales se conservan en `data/processed/conversaciones/`; el Markdown y la copia muestran los límites al principio y el JSON conserva los registros originales. Abrir un chat no repite solicitudes al modelo.

## Entorno nuevo y datos necesarios

```powershell
git clone https://github.com/Antonioaguilera2005/Caso_economic_rag.git
cd Caso_economic_rag
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
Copy-Item .env.example .env
```

Completar `.env` en el editor. Estos pasos instalan el código; **también hacen falta los artefactos de datos**. No basta con clonar el repositorio, porque `data/raw`, `data/processed`, `data/indexes` y `data/databases` están excluidos por su volumen y las condiciones de las fuentes.

Para trasladar la misma versión, conservar las rutas relativas de los siguientes archivos de ejecución:

| Archivo | Función |
| --- | --- |
| `data/databases/series_economicas.sqlite` | Observaciones, ausencias, fuentes y selecciones exactas; aproximadamente 4,1 GB. |
| `data/indexes/busqueda_local.sqlite` | Textos, referencias y búsqueda léxica. |
| `data/indexes/control_indice_semantico.json` | Identidad de la matriz y de sus entradas. |
| `data/indexes/matriz_semantica_0b85a8461463ad35.npy` | Matriz activa de esta instantánea. No hacen falta las matrices históricas. |
| `data/indexes/piloto_embeddings.sqlite` | Caché validada de embeddings, incluidas preguntas. |
| `data/processed/plan_vectores_completos.json` | Correspondencia de vectores y procedencia. |
| `data/processed/catalogo_datos_textual.json` | Fichas de indicadores candidatas. |
| `data/processed/metadatos_enriquecidos.json` | Unidades, definiciones, códigos y notas por país y periodo. |
| `data/processed/control_indice_semantico.json` | Copia del control para archivar la versión de cada respuesta. |

El JSON completo `data/processed/corpus_activo.json` y su control se conservan para inspección, entrega y reconstrucción; no se carga el JSON de 5,8 GB en cada consulta. Para repetir auditorías y reconstrucciones hacen falta además los originales, controles y derivados descritos en las fases correspondientes.

`data/indexes/chat_rag.sqlite` permite repetir llamadas de chat compatibles sin pagar de nuevo, pero contiene respuestas de conversaciones: revisarlo antes de compartirlo. Sin esa caché se pueden generar respuestas nuevas con API. El repositorio por sí solo no contiene los resultados pagados. La caché depende de fecha, pregunta, historial, modelo, contexto y prompts; una pregunta guardada puede dejar de ser compatible otro día. No prometer una demostración gratuita en una fecha distinta.

La instalación limpia se ha comprobado con estos mismos datos existentes. El código de descarga permite reconstruir la ingesta, pero los proveedores pueden cambiar versiones o disponibilidad; sus huellas fijadas impiden aplicar una curación antigua a un archivo nuevo sin revisarla.

`.gitattributes` conserva los bytes exactos al publicar y descargar los archivos. No aplicar conversiones masivas de finales de línea: los controles y algunas curaciones verifican SHA-256 de los archivos, incluidos sus saltos de línea.

## Reconstrucción por fases

No ejecutar toda la reconstrucción sobre la carpeta de la demostración inmediatamente antes de presentar. Conservar su instantánea. La siguiente relación documenta las dependencias; los registros históricos detallan cada validación y las fuentes con descarga pendiente.

1. **Fuentes y extracción:** `descargar_fuentes.py`, `perfilar_fuentes.py`, `auditar_corpus.py`, `construir_csv_maestro.py` y `validar_csv_maestro.py`. El CSV es un intermedio histórico de ingesta; el formato consolidado principal es JSON. Véanse [fuentes](03_fuentes_y_cobertura.md) y [contrato de extracción](05_csv_maestro.md).
2. **JSON y fragmentos base:** `preparar_base_documental.py`, `construir_fragmentos.py`, `validar_fragmentos.py`, `construir_json_maestro.py` y `validar_json_maestro.py`. Véanse [fragmentación](06_fragmentacion_documental.md) y [JSON](09_json_maestro.md).
3. **Series consultables:** `construir_base_series.py` y `validar_base_series.py`. Véase [persistencia numérica](07_consultas_numericas_sqlite.md).
4. **Complementos y ampliación:** `preparar_metadatos.py --descargar`, `preparar_paises.py`, `ampliar_fuentes_documentales.py --descargar`, `construir_catalogo_textual.py` y `consolidar_corpus_activo.py`. Las curaciones comprueban las versiones originales; si una huella difiere, revisar la nueva fuente antes de publicarla.
5. **Recuperación:** `construir_busqueda_local.py`, `preparar_vectores_completos.py`, `generar_vectores_completos.py` y `construir_indice_semantico.py`. El generador muestra por defecto una previsión sin coste. **Solo `--ejecutar-api` autoriza nuevos embeddings**, con presupuesto explícito. Reutilizar la caché compatible evita volver a pagar vectores del corpus.
6. **Aceptación:** pruebas de código, auditorías de números/unidades/índice, lectura de citas y preguntas nuevas, conservando el primer resultado. No ejecutar evaluaciones históricas que esperan otro código como si fueran una medición de la versión actual.

Los comandos de preparación, JSON, fragmentación y SQL no necesitan una API de pago. Solo las llamadas de embeddings y del LLM consumen OpenAI. Las descargas de fuentes son una fase previa de adquisición; no se usan como herramienta del LLM durante la respuesta.

## Comprobación antes de presentar

Con la instantánea completa:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe scripts/auditar_preparacion_entrega.py
```

Se esperan 284 pruebas y ninguna ficha con unidad vacía pendiente en esta versión. La auditoría comprueba integridad y límites de tokens; no evalúa por sí sola el significado de las respuestas. Abrir la interfaz y comprobar una pregunta conocida. Una respuesta desde caché no verifica la disponibilidad actual de la API. Los ejercicios explícitos con dos valores o tasas encadenadas pueden resolverse mediante código sin llamar al modelo. Las comprobaciones por API y sus fases están en el documento 28.

Para revisar la respuesta conocida del mismo día, preguntar «¿Cuál era la deuda pública de Grecia en 2010?», mostrar la tabla y desplegar **Fuente 1**. La caché debe coincidir con fecha, historial, código de preparación y prompts; no se promete coste cero otro día. Otra conversación nueva puede comprobar la abstención con «Según JST R6, ¿cuál es tloans de China en 2020?». Explicar que son pruebas conocidas, no preguntas del profesor. Si falta crédito, la interfaz muestra un aviso específico y no lo presenta como falta de evidencia económica.

## Explicación inicial de cinco minutos

Para la explicación visual solicitada se ha preparado **una sola diapositiva**: [PowerPoint editable](presentacion/arquitectura_rag.pptx), [vista previa](presentacion/arquitectura_rag.png) y [guion de unos dos minutos](presentacion/guion_2_minutos.md). El resto del tiempo puede dedicarse a enseñar una pregunta y su evidencia. La [evaluación nueva de 24 preguntas](evaluaciones/revision_nueva_24.md) obtuvo 15 respuestas dentro del presupuesto y mantiene los fallos sin reajustar el motor; sus resultados sustituyen a las pruebas conocidas como referencia más reciente de calidad.

| Tiempo | Qué mostrar y explicar |
| --- | --- |
| 0:00–0:40 | Objetivo: historia económica desde 1900, respuestas en español y evidencia localizable. Mostrar la interfaz y el ámbito real de las fuentes. |
| 0:40–1:30 | Arquitectura, preparación: originales PDF/TXT/CSV/Excel, procedencia, JSON por fuentes y SQLite para cifras. Diferenciar conservar un original de admitirlo como evidencia. |
| 1:30–2:20 | Embeddings: búsqueda semántica multilingüe y léxica, RRF, 600/80 tokens, metadatos y vecinos para contexto. Los vectores localizan textos y fichas; SQL recupera los números. |
| 2:20–3:10 | Responsabilidad del único LLM: interpretar y redactar. El código valida dimensiones, ejecuta SQL, calcula con Decimal y comprueba citas y cifras. Puede haber una corrección acotada. |
| 3:10–4:10 | Consulta conocida: enseñar país, periodo, unidad original, referencia y evidencia. Explicar por qué DM puede ser unidad de cuenta de una serie moderna sin afirmar que sea la moneda en circulación. |
| 4:10–5:00 | Abstención y límites: un país fuera de cobertura o un dato ausente no se rellena. Distinguir las pruebas de código y las revisiones internas de una evaluación independiente. Enseñar copia completa y exportación. |

La fotografía de referencia orienta la presentación, pero sus modelos, cantidades de datos y tamaño de fragmento no son requisitos del enunciado. Deben explicarse las decisiones y resultados reales de este sistema.

## Cinco preguntas desconocidas y plantilla Excel

1. Conservar el texto exacto de cada pregunta. Indicar si se hace una aclaración posterior y conservar también ese intercambio.
2. Ejecutarla sobre la versión presentada. No modificar recuperación o prompts entre preguntas para ocultar el primer resultado.
3. Usar **Copiar respuesta completa** después de cada respuesta y guardarla, con sus fuentes y tablas, en la ubicación correspondiente de la plantilla oficial. El botón conserva el texto completo generado.
4. Descargar el Markdown y el JSON de la conversación antes de cerrar. El archivo JSON guarda las consultas y evidencias para revisar los resultados; el Markdown permite revisar el texto copiado.
5. Comprobar que son las cinco respuestas reales, con las preguntas y referencias correspondientes, incluidas abstenciones o respuestas parciales. Guardar la plantilla oficial como Excel según indique el profesor.

La plantilla y las cinco preguntas todavía no se han aportado a esta fase. No se crea una plantilla alternativa ni se rellenan respuestas ficticias. Si una celda de la plantilla no permite conservar la respuesta íntegra, hay que resolver ese formato con la plantilla concreta antes de entregar, manteniendo el original exportado.

## Cierre de la entrega

La versión incluye aplicación, CLI, prompts, inventario, curaciones, pruebas, documentación de decisiones, arquitectura y esta guía. Queda facilitar los datos fuera de Git si se necesita otro equipo y completar el registro oficial de las preguntas reales. La [evaluación actual y sus pendientes](../data/resumen_recarga_final.json) y la [última revisión completa de las 30 preguntas](evaluaciones/revision_recarga_final.md) distinguen resultados completos, carencias y honestidad. Los GB de datos y las credenciales se gestionan por separado.

## Comprobación tras la recarga

El 17 de diciembre se generaron los 298 vectores pendientes. El índice activo contiene 11.975 vectores y la evaluación final conserva 30+12 respuestas en la misma versión. La última prueba web real consultó la deuda irlandesa de 2010: 86,3 % del PIB, con cita y exportación completa. No se afirma cuánto saldo queda; si el proveedor vuelve a rechazar por crédito se mostrará el aviso específico.

La pausa anterior y las fuentes entonces pendientes se conservan en el [registro histórico](25_recuperacion_por_aspectos_y_cobertura.md). La [validación final y sus limitaciones](26_recarga_y_validacion_final.md) es la referencia actual. Para repetir la evaluación tras cambiar código o datos, usar una pasada nueva y conservar sus primeras respuestas; no sustituir los resultados históricos.

Para trasladar también el historial, conservar `data/processed/conversaciones/` junto con sus metadatos `chat.json`. La caché y el historial contienen conversaciones y quedan fuera de Git. La aplicación conserva los identificadores de solicitudes para impedir reenvíos al reabrir un chat.
