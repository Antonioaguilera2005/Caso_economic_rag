# Prototipo conversacional con citas y consultas numéricas

Continuación del 15 de diciembre: la [evaluación ampliada](14_evaluacion_ampliada.md) añade preguntas nuevas, una corrección de citas acotada con el mismo LLM y validación de la ambigüedad del PIB. Los costes y las 147 pruebas de este documento corresponden a la primera integración; el total posterior es de 155 pruebas.

**14 de diciembre de 2026.** Ya se puede conversar desde la terminal con el corpus incorporado. El prototipo interpreta preguntas, recupera pasajes, consulta series mediante código y redacta respuestas con citas. Utiliza **un único LLM: `gpt-6.2-sol`**, para interpretar y redactar. No se ha utilizado otro LLM como alternativa.

## Ejecutarlo

Desde la carpeta del proyecto, con `requirements.txt` instalado y la clave en `.env`:

```powershell
# Autoriza solicitudes nuevas, con límite para toda la sesión.
.\.venv\Scripts\python.exe scripts/preguntar.py --interactivo --ejecutar-api --presupuesto-usd 0.50
```

Escribir `/salir` termina la conversación. El programa imprime el identificador de sesión; `--sesion IDENTIFICADOR` permite conservar su presupuesto contabilizado en otra ejecución. El historial se mantiene durante la ejecución interactiva; no se restaura automáticamente desde ese identificador.

```powershell
# Una sola pregunta, con tabla y traza JSON:
.\.venv\Scripts\python.exe scripts/preguntar.py "Según el Banco Mundial y su estimación nacional de desempleo total, ¿cómo evolucionó la tasa de paro de España entre 2008 y 2015?" --ejecutar-api --presupuesto-usd 0.20 --salida-json data/processed/mi_respuesta_rag.json

# Sin autorización de llamadas nuevas: solo reutiliza peticiones compatibles guardadas.
.\.venv\Scripts\python.exe scripts/preguntar.py "¿Qué dos instituciones se acordó crear en la conferencia de Bretton Woods?"
```

Si falta un vector o una respuesta compatible en caché, la segunda modalidad se detiene sin enviar solicitudes. La reutilización depende de pregunta, historial, fecha, prompts, contexto y modelo. El coste de una pregunta nueva varía; las reservas previas son conservadoras y pueden superar bastante el consumo final. El presupuesto predeterminado es 0,20 USD por sesión; las pruebas de esta fase usaron una sesión de 0,50 USD.

## Arquitectura

```mermaid
flowchart TD
    U[Pregunta e historial] --> V[Vector de pregunta: caché u OpenAI embeddings]
    V --> R[Recuperación sobre el índice local]
    R --> I[gpt-6.2-sol: interpretar y proponer selección]
    I --> P{Validación de ruta y dimensiones}
    P -->|Consulta concreta| S[SQLite de solo lectura y cálculos Decimal]
    P -->|Ambigüedad| A[Pregunta de aclaración]
    P -->|Sin respaldo| N[Abstención]
    S --> E[Evidencias con indicadores, unidades, registros y SQL]
    P -->|Explicación histórica| E
    E --> G[gpt-6.2-sol: redactar afirmaciones citadas]
    G --> C[Comprobar citas literales y cifras]
    C --> O[Respuesta con fuentes y tablas calculadas por la aplicación]
```

Las dos llamadas conversacionales usan el mismo modelo. `text-embedding-3-large` representa texto para localizar candidatos; no redacta respuestas ni recupera hechos de Internet. La recuperación se hace sobre archivos e índices incorporados. Las llamadas de chat tienen `tools=[]` y `store=False`: no hay búsqueda web, navegación ni ejecución de SQL por el LLM.

### Interpretación y selección

El [prompt de interpretación](../prompts/interpretar.txt) recibe pregunta, hasta cuatro turnos anteriores y descripciones candidatas de datos. Devuelve un contrato estructurado: ruta documental, numérica, mixta, aclaración o falta de evidencia; y una selección de ficha, territorio, periodos y filtros cuando procede.

Solo se aceptan fichas candidatas reales, clasificaciones presentes y una selección concreta. Los territorios se resuelven contra los ámbitos de la ficha; hay equivalencias españolas para países y agregados habituales, sin cobertura exhaustiva de todos los nombres. Si hay varias composiciones, se pide concreción. Europa no se convierte automáticamente en Unión Europea o zona euro.

Los seguimientos breves, como «¿y en Francia?», usan las preguntas anteriores para recuperar contexto. El historial ayuda a interpretar la intención, pero no se toma como evidencia económica: los datos se consultan de nuevo.

### Cifras y cálculos

Las cifras proceden de `consultar_serie`, con SQL parametrizado y conexiones de solo lectura. El modelo no genera ni ejecuta SQL. Los filtros de clasificación se aplican antes del límite de series candidatas, conservando el tratamiento de unidades completadas con metadatos.

Los cambios entre extremos, máximos y mínimos se calculan con `Decimal`. Los extremos conservan periodos y registros. No se calculan máximos o mínimos de todo el intervalo cuando faltan observaciones o cambian las bases poblacionales, ni variaciones macroeconómicas de indicadores binarios.

La tabla la construye el código, con valores, unidades, frecuencia, base y referencias. El modelo explica resultados suministrados; no redondea, convierte unidades o crea agregados por su cuenta. Las comparaciones siguen condicionadas por las notas de cada proveedor.

### Redacción, citas y abstención

El [prompt de redacción](../prompts/responder.txt) exige afirmaciones breves con identificadores de evidencia y extractos literales. La aplicación comprueba que las citas existan y que los números de una afirmación aparezcan en sus propias citas. Los números distintos de años históricos requieren evidencia numérica obtenida mediante código.

Una redacción cuya cita no pase la comprobación no se publica como válida. Si hay datos SQL verificados, puede conservarse su tabla como respuesta parcial; sin respaldo utilizable se devuelve **«No dispongo de evidencia suficiente para responder»**. Una pregunta ambigua recibe una aclaración.

Los textos recuperados se tratan como datos, incluidas las órdenes que puedan contener. No pueden autorizar herramientas, cambiar el modelo ni acceder a archivos privados. La clave no se incluye en el contexto del LLM.

**Comprobar una cita literal no demuestra por sí solo que respalde semánticamente toda la afirmación.** Las traducciones, relaciones causales, contradicciones y alcance de cada pasaje siguen requiriendo evaluación. Este control reduce errores verificables, pero no permite afirmar que el sistema nunca alucina.

## Pruebas reales y errores corregidos

Los cinco casos iniciales dieron tres comportamientos esperados y dos respuestas bloqueadas o parciales. Se conservaron esos intentos. Algunas fechas estaban en el contexto, pero no en la cita elegida para esa afirmación, y faltaba suministrar explícitamente el máximo de la serie como cálculo de la aplicación.

Se reforzó la instrucción de citar cada cifra y fecha en su propia afirmación y se añadió el resumen numérico con `Decimal`. Después se repitieron los casos, reutilizando la interpretación en caché. Los intentos iniciales y posteriores permanecen en `data/processed/evaluacion_rag/`; el registro contabiliza también los intentos que no superaron la validación final.

| Caso | Comportamiento final comprobado |
| --- | --- |
| Instituciones de Bretton Woods | Respuesta en español con cita literal del Banco Mundial |
| Acontecimiento político iraní y segundo shock petrolero | Respuesta con evidencia inglesa de Federal Reserve History |
| Paro nacional de España, WDI, 2008–2015 | Ocho observaciones SQL; 11,254 % en 2008 y 22,057 % en 2015; cambio de 10,803 puntos porcentuales y máximo de 26,094 % en 2013 calculados por código |
| Valor exacto del PIB español en 2035 | Abstención con la frase exigida |
| Paro anual español de 2015 sin definir medida | Petición de aclaración entre definiciones disponibles |
| Seguimiento sobre Francia | Conserva definición y años 2008–2015, cambia el país a `FRA` y vuelve a consultar SQL |

Las cifras españolas proceden de `SL.UEM.TOTL.NE.ZS`, estimación nacional publicada en WDI. No se presentan como intercambiables con una estimación modelizada de la OIT o con una selección trimestral de EPA.

- [Resumen e historial de intentos](../data/processed/evaluacion_rag/resumen.json).
- [Respuesta histórica de Bretton Woods](../data/processed/evaluacion_rag/bretton.md).
- [Respuesta sobre el shock petrolero](../data/processed/evaluacion_rag/petroleo.md).
- [Respuesta numérica, tabla y referencias](../data/processed/evaluacion_rag/paro_nacional.md).
- [Traza estructurada de la consulta numérica](../data/processed/evaluacion_rag/paro_nacional.json).
- [Respuesta al seguimiento sobre Francia](../data/processed/evaluacion_rag/seguimiento_francia.md).
- [Comprobación del seguimiento](../data/processed/evaluacion_rag/seguimiento_resumen.json).

Los JSON actuales guardan interpretación, consultas, parámetros SQL, evidencias, citas, historial y parámetros de las peticiones de chat. Estos parámetros incluyen `tools=[]` y no contienen la clave. Los cinco casos se reprodujeron desde caché con la API desactivada, sin aumentar las solicitudes.

El conjunto es pequeño y conocido. Los cambios se hicieron durante su desarrollo: **no es una evaluación ciega ni una estimación general de fiabilidad**. El siguiente conjunto debe incluir preguntas nuevas, contradicciones, falta parcial de datos, unidades incompatibles, preguntas adversariales y comparaciones entre territorios.

## Consumo y presupuesto

| Fase | Solicitudes nuevas | Coste calculado |
| --- | ---: | ---: |
| Interpretación | 6 | 0,052092 USD |
| Redacción, incluidos los intentos iniciales | 7 | 0,117994 USD |
| Embeddings de preguntas nuevas | 2 | 0,00001313 USD |
| **Total** | **15** | **0,17009913 USD** |

El límite de la sesión fue **0,50 USD** y se conserva al reanudarla. El cálculo usa 2 USD por millón de tokens de entrada y 10 USD de salida, según la [tarifa oficial](https://developers.openai.com/api/docs/models/gpt-6.2-sol), verificada el 14 de diciembre de 2026. No descuenta posibles rebajas de entrada en caché ni sustituye a la factura. Las reservas usan una cota por bytes UTF-8 y salida máxima; no afirman disponer de un tokenizador exacto del modelo.

El corpus y el piloto anteriores sumaban 0,61677642 USD calculados. El acumulado de las fases realizadas es aproximadamente **0,78687555 USD**, antes de ajustes de facturación. [Consumo por fase](../data/processed/evaluacion_rag/consumo.json).

Cada solicitud se registra antes del envío. Los fallos ambiguos conservan su reserva y no se repiten con los mismos parámetros. Los resultados completos se guardan por modelo, instrucciones y contexto. Un bloqueo impide conversaciones simultáneas que compitan por el registro durante una pregunta.

## Verificación y límites pendientes

Pasan **147 pruebas** y `pip check` no detecta incompatibilidades. Los nuevos casos cubren citas inventadas, cifras no citadas, prohibición de sustituir SQL por un texto, territorios ambiguos, máximos y mínimos exactos, bases poblacionales, presupuesto persistente, ausencia de autorización de API, respuestas incompletas, caché y contratos que rechazan SQL arbitrario.

Se admiten hasta cuatro consultas de serie y 160 periodos por selección. No se crean agregaciones geográficas, medias anuales a partir de trimestres o conversiones monetarias automáticamente. Algunas consultas extensas superan el contexto admitido y requieren acortar el rango. El historial se limita a cuatro turnos y no tiene memoria persistente entre procesos.

Siguen pendientes las limitaciones de datos anteriores: unidades sin asociar, páginas apartadas, tablas y figuras sin validar y fuentes no descargadas. También faltan una interfaz gráfica, la fuente TXT original requerida, la plantilla Excel de demostración y una evaluación más amplia. La existencia de un chat funcional no completa por sí sola todos los requisitos del caso.
