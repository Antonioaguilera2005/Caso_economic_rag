# Revisión del corpus y ampliación de fuentes

Fecha: **2 de diciembre de 2026**. Este informe actualiza el estado del primer lote. El trabajo sigue en recopilación y verificación; no se ha conectado OpenAI ni generado embeddings.

## Resultado actual

Se han añadido **26 archivos originales** a los 34 del primer lote. Hay **60 archivos descargados**, **606.694.095 bytes** —aproximadamente 607 MB—, **6 descargas fallidas** y **4 referencias generales candidatas**, para un catálogo de 70 entradas. Tres referencias generales ya tienen descargas concretas asociadas; no se cuentan como archivos adicionales.

| Formato | Archivos disponibles | Contenido |
| --- | ---: | --- |
| PDF | 19 | 3.379 páginas |
| XLSX | 3 | Inflación del Banco Mundial, JST y Maddison |
| HTML | 26 | Historia económica, capítulos en español, procedencia y metadatos |
| TSV.GZ | 5 | Tablas completas de Eurostat |
| CSV | 6 | Tres indicadores OIT, una vista en español del mismo indicador y dos versiones EPA |
| ZIP | 1 | Paquete WDI con seis CSV originales |

Los datos originales están en `data/raw/`, excluidos de Git. Las condiciones de uso no son iguales para todas las fuentes; la adquisición local no supone permiso para redistribuirlas.

## Qué se ha comprobado

| Comprobación | Resultado y alcance |
| --- | --- |
| Catálogo y procedencia | Identificadores y destinos únicos, destinos dentro de `data/raw/`, HTTPS y coincidencia de ruta y URL entre catálogo y registro. |
| Integridad de los 60 archivos | Tamaño y SHA-256 coincidentes; sin duplicados de contenido. |
| ZIP y libros XLSX | CRC completo correcto. Las 28 hojas de los tres libros se han recorrido: 1.120.184 celdas no vacías, sin celdas de error ni números no finitos. No se recalculan fórmulas. |
| WDI | 398.468 filas revisadas, 9.053.064 valores numéricos finitos, 17.245.824 ausencias y ninguna clave país-indicador duplicada. Se preservan las ausencias. |
| Eurostat | Descompresión completa con CRC, columnas y dimensiones coherentes, valores numéricos finitos y conservación de banderas y ausencias. |
| OIT e INE | CSV completos revisados, columnas coherentes y valores finitos. Se distingue coma decimal y punto y coma en los archivos del INE. |
| PDF | Se ha intentado extraer texto de las 3.379 páginas y se ha completado la revisión de todas. La página física 77 de `WB_WDR_2020` necesitó `pdfplumber` porque superó el límite de tokens de `pypdf`; el lector alternativo queda registrado. |
| HTML | Decodificación UTF-8 y títulos reconocibles, sin páginas de error detectadas. Esto no sustituye la limpieza del contenido principal. |
| Código | 20 pruebas automatizadas superadas y dependencias compatibles según `pip check`. |

La auditoría termina **sin errores de integridad, estructura o extracción pendientes**. Sin embargo, señala **95 páginas con menos de 100 caracteres**, de las cuales **19 contienen imágenes**. Pueden ser portadas, páginas vacías o contenido que requiera OCR; se conservan sus números para revisión. No se han leído manualmente todas las páginas ni contrastado todas las cifras con fuentes independientes.

Se renderizaron y revisaron visualmente la página 38 de `Global Waves of Debt`, la 40 de `The East Asian Miracle` y la 77 de `World Development Report 2020`. La muestra de Asia permite ver errores de caracteres en la capa OCR. Un texto extraíble, incluso sin caracteres Unicode de reemplazo, puede contener errores de reconocimiento. Los mapas, gráficos y tablas necesitan tratamiento propio antes de incorporarlos como evidencia.

El detalle reproducible está en [auditoria_corpus.json](../data/auditoria_corpus.json). Las mediciones por página se guardan en `data/processed/auditoria_pdf/`, excluidas de Git.

## Ampliación estadística

Los intervalos de Eurostat son periodos presentes en las cabeceras; no garantizan datos para todas las combinaciones. Los códigos geográficos incluyen agregados.

| Recurso | Cobertura y tamaño observados | Precaución para la ingesta |
| --- | --- | --- |
| [Eurostat: PIB y componentes, nama_10_gdp](https://ec.europa.eu/eurostat/databrowser/view/nama_10_gdp/default/table?lang=en) | 1975–2025; 35.458 series y 1.088.100 valores numéricos. | Contiene componentes del PIB y varias unidades, precios corrientes y volúmenes con distintos años de referencia. |
| [Eurostat: cuentas por habitante, nama_10_pc](https://ec.europa.eu/eurostat/databrowser/view/nama_10_pc/default/table?lang=en) | 1975–2025; 4.593 series y 140.541 valores. | Conservar unidad, medida por habitante, precios y referencia de PPA. |
| [Eurostat: desempleo anual, une_rt_a](https://ec.europa.eu/eurostat/databrowser/view/une_rt_a/default/table?lang=en) | 2003–2025; 2.331 series y 38.655 valores. | Distinguir tasas sobre población activa, sobre población total y miles de personas; conservar sexo y edad. |
| [Eurostat: déficit y deuda, gov_10dd_edpt1](https://ec.europa.eu/eurostat/databrowser/view/gov_10dd_edpt1/default/table?lang=en) | 1995–2025; 2.274 series y 56.909 valores. | Identificar sector, concepto y unidad. No equiparar automáticamente deuda de las administraciones públicas con deuda del gobierno central de WDI. |
| [Eurostat: IPCA anual, prc_hicp_aind](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_aind/default/table?lang=en) | 1996–2025; 35.287 series y 602.162 valores. | Diferenciar índices medios, tasas y contribuciones; conservar categorías de consumo y banderas. |
| [OIT: desocupación, UNE_DEAP_SEX_AGE_RT_A](https://rplumber.ilo.org/data/indicator/?id=UNE_DEAP_SEX_AGE_RT_A) | Periodos 1947–2027; 317.355 filas y 304.812 valores. | Mezcla fuentes, sexos y edades; los periodos futuros requieren identificar proyecciones. |
| [OIT: participación, EAP_DWAP_SEX_AGE_RT_A](https://rplumber.ilo.org/data/indicator/?id=EAP_DWAP_SEX_AGE_RT_A) | Periodos 1946–2027; 410.178 filas y 409.966 valores. | Conservar fuente, población de referencia, clasificaciones, estado y notas. |
| [OIT: empleo/población, EMP_DWAP_SEX_AGE_RT_A](https://rplumber.ilo.org/data/indicator/?id=EMP_DWAP_SEX_AGE_RT_A) | Periodos 1947–2027; 316.526 filas y 316.306 valores. | No sustituye a la tasa de paro ni a la tasa de participación. |
| [INE: EPA histórica 4247](https://www.ine.es/jaxiT3/Tabla.htm?t=4247) | 2021T1–2023T4; 5.040 filas, 5.015 valores y 25 ausencias. | La página indica que es histórica y no está actualizada con la base poblacional 2021. |
| [INE: EPA 65334, sucesora enlazada por el proveedor](https://www.ine.es/jaxiT3/Tabla.htm?t=65334) | 2002T1–2026T3; 41.580 filas, 41.409 valores y 171 ausencias. | Las notas distinguen base poblacional 2011 hasta 2020T4 y base 2021 desde 2021T1. No concatenar ambas tablas sin comprobar revisiones. |

Se descargaron además cuatro páginas de metadatos de Eurostat y las páginas originales de ambas tablas EPA. La ruta inicial de metadatos de desempleo devolvía 404; se sustituyó por la página accesible [Labour market: employment and unemployment](https://ec.europa.eu/eurostat/cache/metadata/en/lfsi_esms.htm).

La exportación `ILO_PARO_ES` conserva etiquetas oficiales en español. Es otra representación del mismo indicador que `ILO_PARO`, con las mismas 317.355 filas; **no aporta observaciones independientes**. Sirve de apoyo terminológico y no debe unirse por posición sin verificar las claves.

Las banderas de Eurostat se conservan literalmente, incluidas combinaciones y estados como `@C`; habrá que interpretar sus códigos con los metadatos. Una celda ausente nunca se convierte en cero. Los registros hasta 2027 de OIT tampoco se presentan como observaciones históricas confirmadas.

## Ampliación documental

| Recursos añadidos | Aportación |
| --- | --- |
| [CORE Econ, unidades 13–17 en español](https://books.core-econ.org/the-economy-v1/book/es/text/13.html) | Cinco capítulos sobre fluctuaciones y desempleo, política fiscal, inflación y política monetaria, tecnología y crecimiento, y las grandes crisis. Se conserva el HTML original y sus condiciones de uso. |
| [OMC, World Trade Report 2008](https://www.wto.org/english/res_e/booksp_e/anrep_e/world_trade_report08_e.pdf) | 204 páginas sobre comercio y globalización. |
| [Banco Mundial, The East Asian Miracle](https://documents.worldbank.org/en/publication/documents-reports/documentdetail/975081468244550798) | 402 páginas sobre crecimiento y políticas en Asia oriental. Es un escaneo con OCR que necesita revisión. |
| [CEPAL, The Great Latin American Debt Crisis](https://repositorio.cepal.org/server/api/core/bitstreams/b176af51-b43d-4b14-bb20-11c76e0a27f5/content) | 49 páginas sobre la crisis de deuda latinoamericana y el ajuste. |
| [Banco de España, Money in Spain. New historical statistics. 1830–1998](https://www.bde.es/f/webbde/SES/Secciones/Publicaciones/PublicacionesSeriadas/DocumentosTrabajo/18/Files/dt1806e.pdf) | 68 páginas de historia monetaria y reconstrucción de estadísticas españolas. Conservar método y cambios de definición. |

Los cuatro PDF nuevos suman **723 páginas**. Los capítulos en español se añaden a los cuatro informes del Banco de España que ya estaban disponibles. Los ejercicios e instrucciones que aparezcan dentro de esos documentos son contenido de las fuentes, no instrucciones para el asistente.

## Correcciones y pendientes

- El registro de Maddison incluía una URL final firmada y temporal. Se conserva la URL canónica de adquisición y una referencia final sin parámetros temporales. Las futuras descargas aplican esa normalización.
- El descargador admite TSV comprimido y CSV con punto y coma, rechaza HTTP 202 como archivo terminado y evita rechazar una muestra UTF-8 cortada a mitad de carácter. Actualiza el registro y el inventario mediante archivos temporales.
- El perfil de inflación ahora identifica las cabeceras de las 18 hojas de datos: las mensuales llegan a marzo de 2025 y las anuales a 2024. Las trimestrales llegan a 2024T4 o 2025T1 según la medida. No se debe anunciar disponibilidad anual de 2025 solo por la descripción general de la web.
- Persisten **seis errores de adquisición**: tres recursos WEO del FMI, su artículo sobre Asia y el informe UNCTAD 2020 devuelven 403; la nota CNA 2025 del INE devuelve 404. No se cuentan como descargados. Hay fuentes alternativas disponibles sobre varios de esos temas.
- Siguen pendientes una fuente TXT documental limpia, más documentación sobre África y primeras décadas del siglo XX fuera de Estados Unidos, la base histórica de deuda del FMI y metodología adicional de las series nacionales.
- La extracción definitiva a JSONL, la corrección del OCR, la recuperación multilingüe y la evaluación de respuestas pertenecen a las siguientes fases. Se conservan ahora todos los originales y su procedencia.

## Reproducir la revisión

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/perfilar_fuentes.py --fecha 2026-12-02
.\.venv\Scripts\python.exe scripts/auditar_corpus.py --fecha 2026-12-02
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
```

La fecha debe corresponder al día de la ejecución. El auditor siempre vuelve a comprobar huellas, tamaños y procedencia; reutiliza la revisión profunda de archivos sin cambios. `--sin-cache` fuerza la repetición completa. Estos procedimientos no envían solicitudes a OpenAI.
