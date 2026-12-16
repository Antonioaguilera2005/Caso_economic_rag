# Recopilación de fuentes y cobertura inicial

Este documento conserva la fotografía del primer lote. El [informe de revisión y ampliación](04_revision_y_ampliacion.md) recoge las descargas y comprobaciones posteriores; sus cifras y pendientes describen el estado actual.

Fecha de adquisición y revisión: 2 de diciembre de 2026. La prioridad actual es reunir y organizar información. La conexión con OpenAI queda para una fase posterior y no es un requisito para esta recopilación.

## Resultado del primer lote

Se han catalogado **43 fuentes o recursos**. Hay **34 archivos originales descargados**, **5 descargas fallidas** y **4 fuentes candidatas** pendientes de selección concreta. Los originales ocupan **373.622.522 bytes**, aproximadamente **374 MB**.

| Formato de los archivos descargados | Cantidad | Contenido |
| --- | ---: | --- |
| PDF | 15 | 2.656 páginas en total |
| Excel XLSX | 3 | Bases Maddison, JST e inflación del Banco Mundial |
| HTML | 15 | Artículos históricos y documentos institucionales originales |
| ZIP | 1 | WDI completo con seis CSV de datos, fuentes, países y notas |

Estas cifras describen archivos adquiridos, no evidencias ya listas para responder. Se han verificado las huellas SHA-256, la apertura de los libros y la estructura de los PDF. La extracción de PDF se ha muestreado en tres páginas por documento: primera, central y última. La revisión de todas las páginas, tablas, notas e imágenes sigue pendiente.

## Bases estadísticas adquiridas

| Base | Cobertura observada en el archivo | Uso previsto y límites |
| --- | --- | --- |
| [World Development Indicators](https://datatopics.worldbank.org/world-development-indicators/) | 1.498 indicadores, 266 códigos de economías y agregados, columnas 1960-2025. 398.468 filas de combinaciones y 9.053.064 celdas no vacías. | Amplia base internacional de PIB, precios, empleo, comercio, población y desarrollo. Los 266 códigos incluyen agregados: no son 266 países. La presencia de columnas no implica datos para todas las series. |
| [Maddison Project Database 2023](https://doi.org/10.34894/INZBF2) | 169 países, datos no vacíos entre el año 1 y 2022. La hoja `Full data` contiene 23.280 filas con PIB por habitante o población; 21.366 valores de PIB por habitante y 17.875 de población. | Extiende la cobertura anterior a 1960. Se conservará el original completo, aunque el proyecto se centra en 1900 en adelante. Los años antiguos son dispersos y la cobertura cambia por país. El PIB por habitante está expresado en precios de 2011 conforme a la hoja original; revisar notas y PPA antes de comparar. |
| [JST Macrohistory R6](https://www.macrohistory.net/database/) | 18 países, 1870-2020, 2.718 filas país-año y 59 columnas, incluidos identificadores. | Permite estudiar variables reales, financieras, crédito, deuda, precios de vivienda y crisis. Hay huecos por variable. Se conservan además cinco PDF de documentación y cronología. Su cobertura se concentra en economías avanzadas. |
| [Global Database of Inflation](https://www.worldbank.org/en/brief/2025/05/04/inflation-database) | Libro de 20 hojas con diferentes indicadores y frecuencias. La página del proveedor anuncia cobertura 1970-2025, que aún debe contrastarse hoja por hoja. | Ampliación específica para inflación general, subyacente, alimentos, energía, precios de producción y deflactor. No mezclar tasas, niveles y frecuencias. |

Los seis CSV originales de WDI permanecen dentro del ZIP. No se ha eliminado ningún indicador, país o nota del paquete descargado. Los registros de Maddison incluyen muchas filas sin valores; no deben contarse como observaciones ni convertirse en ceros.

## Documentación histórica adquirida

| Bloque | Recursos |
| --- | --- |
| Inicios del siglo XX y Primera Guerra Mundial | Federal Reserve History: pánico de 1907 y papel de la Reserva Federal en la Primera Guerra Mundial. Perspectiva principalmente estadounidense. |
| Patrón oro y Gran Depresión | Artículos de Federal Reserve History y trabajos originales de Bernanke y James, y de Eichengreen y Temin, disponibles en NBER. |
| Bretton Woods e instituciones | Artículos de Federal Reserve History y exposición documental de los archivos del Banco Mundial. |
| Posguerra y desarrollo | Informe completo de Naciones Unidas de 2017 sobre setenta años de análisis del desarrollo; incluye reconstrucción, comercio, crisis de deuda y globalización. |
| Petróleo e inflación | Artículos sobre 1973-1974, 1978-1979 y la Gran Inflación, complementados con las bases de precios. |
| Deuda latinoamericana, crisis asiática y globalización | Artículos históricos, libro completo `Global Waves of Debt` y `World Development Report 2020` sobre cadenas globales de valor. |
| Crisis de 2008 y deuda europea | Informe Anual 2009 y estudio de la crisis bancaria española de 2008-2014 del Banco de España; estudio del BCE sobre tres crisis; artículo sobre la Gran Recesión; discurso original de Mario Draghi de julio de 2012. |
| Pandemia y periodo reciente | Informes Anuales 2020 y 2025 del Banco de España y estudio del BCE sobre las crisis financiera, soberana y de COVID-19. |

Se han conservado **cuatro informes completos en español del Banco de España**. No se ha traducido ni resumido el contenido para sustituir los originales. Las interpretaciones de un banco central, un organismo multilateral y un artículo académico pueden diferir; la futura ingesta deberá conservar autor y contexto.

Los artículos de Federal Reserve History se han guardado en su HTML original. Todavía no se han convertido en TXT limpio, para evitar incorporar menús y enlaces como si fueran contenido histórico.

## Cobertura comprobada para preguntas del caso

Se han revisado **336 combinaciones de 12 indicadores prioritarios y 28 ámbitos de WDI**. El detalle está en [cobertura_series_wdi.csv](../data/cobertura_series_wdi.csv). Es una revisión de disponibilidad; no se han validado todavía todas las cifras frente a cada proveedor nacional.

| Consulta | Disponibilidad o limitación detectada |
| --- | --- |
| Evolución del desempleo español 2008-2015 | La serie WDI de estimación modelada OIT para España tiene valores anuales entre 1991 y 2025, sin huecos en ese intervalo. Se incorporará EPA/INE para contar con la fuente nacional y contrastar definiciones. |
| PIB real español durante la pandemia | WDI contiene niveles de PIB real español entre 1960 y 2025 y tasas de crecimiento entre 1961 y 2025. Hay documentación contemporánea del Banco de España. |
| PIB por habitante España frente a zona euro | La serie en PPA y precios constantes de 2021 tiene valores 1990-2025 en ambos ámbitos. No intercambiar esta unidad con precios constantes de 2015 en USD. |
| Crecimiento mundial frente a Europa y Asia | Hay agregados mundiales, de zona euro, UE y regiones del Banco Mundial. Debe definirse la composición de Europa y Asia; zona euro, UE, Asia oriental y Asia meridional no son equivalentes a continentes completos. |
| Deuda pública | La serie WDI priorizada mide deuda del gobierno central. España tiene 37 años con datos entre 1970 y 2024, con 18 huecos entre los extremos. Esa serie carece de valores para los agregados mundial y zona euro revisados. Es prioritario incorporar deuda de las administraciones públicas con definición y cobertura adecuadas. |

La referencia de cada indicador, unidad, método de agregación, notas y licencia se conserva en [metadatos_indicadores_wdi.json](../data/metadatos_indicadores_wdi.json), extraída del fichero de metadatos incluido por el proveedor. Las doce series seleccionadas son una prioridad de revisión, no un recorte de la base original.

## Descargas pendientes y lagunas

| Fuente | Situación y siguiente acción |
| --- | --- |
| FMI WEO octubre 2026: Excel, informe y apéndice | Los enlaces públicos localizados devuelven HTTP 403 al descargador. Están registrados sin fecha de descarga ni huella de archivo. Obtener los originales por el canal oficial disponible; al incorporarlos, separar datos, estimaciones y previsiones. |
| FMI: artículo de la crisis asiática de 1998 | La descarga devuelve HTTP 403. Ya hay otras fuentes sobre el episodio, pero conviene ampliar las perspectivas. |
| INE: nota anual 2025 en PDF | El enlace publicado devuelve HTTP 404. La serie nacional completa y su metodología siguen siendo una prioridad. |
| Eurostat | Seleccionar y descargar cuentas nacionales, desempleo y deuda para España, UE y zona euro, con sus indicadores y banderas. |
| OIT / ILOSTAT | Elegir series de empleo y desempleo con población, edades y metodología identificables. |
| FMI Historical Public Debt | Página identificada; descarga del archivo y documentación pendientes. |
| Desarrollo y regiones antes de 1960 | Ampliar especialmente África, Asia y América Latina. Maddison aporta cantidades históricas, pero no sustituye documentos sobre causas, instituciones o políticas. |
| 1900-1913 y entreguerras fuera de Estados Unidos | Reforzar historia monetaria, Primera Guerra Mundial y sus consecuencias en Europa y otras regiones. |
| 2026 | Incorporar publicaciones y series verificables del año en curso, distinguiendo lo observado de lo provisional y proyectado. |
| TXT documental | Seleccionar transcripciones o discursos y, si se derivan de HTML, conservar la relación exacta con el original y revisar la limpieza. |

Una descarga fallida no se cuenta como información disponible. Un documento relacionado con un tema tampoco demuestra que responda todas las preguntas de ese tema.

## Organización y reproducción

- [Catálogo de recursos seleccionados](../data/fuentes_seleccionadas.json): URLs, condiciones de uso, formatos, temas y cobertura prevista.
- [Inventario](../data/inventario_fuentes.csv): estado de adquisición, ruta, fecha y SHA-256 cuando existe el original.
- [Registro de descargas](../data/estado_descargas.json): enlace de descarga y URL final, tamaño, cabeceras útiles y errores.
- [Perfil de los archivos](../data/perfil_corpus.json): mediciones de cobertura, estructura y muestreo de extracción.
- `data/raw/`: originales completos, excluidos de Git. Las condiciones de redistribución varían por fuente; guardar localmente un documento no autoriza a publicarlo en GitHub.

Para repetir la adquisición con la fecha correspondiente:

```powershell
.\.venv\Scripts\python.exe scripts/descargar_fuentes.py --fecha 2026-12-02
.\.venv\Scripts\python.exe scripts/perfilar_fuentes.py --fecha 2026-12-02
```

El descargador reutiliza originales cuya huella y URL coinciden, no sobrescribe archivos de procedencia incierta y comprueba el tipo de archivo recibido. Un HTTP 200 con HTML no se acepta como PDF o Excel. La verificación TLS permanece activada. La revisión utiliza `fonttools` para las codificaciones tipográficas que lo requieren.

El siguiente lote se orientará a las lagunas identificadas. Después se revisará la extracción completa y se prepararán los registros trazables y los fragmentos. No se han generado embeddings ni realizado llamadas al LLM.
