# JSON maestro único del corpus

**Estado posterior, 17 de diciembre:** el consolidado activo es `corpus_activo.json`, con 103 fuentes y las observaciones originales conservadas. [Ampliación e índice actuales](28_mejoras_generales_y_avisos.md). Las cantidades siguientes documentan la migración inicial del día 14.

El **14 de diciembre de 2026** el usuario corrigió su elección del día anterior: la consolidación principal debe ser un JSON grande. Se migra el corpus completo a `data/processed/corpus_maestro.json`, conservando los identificadores, las cifras, los textos, los estados de calidad y sus referencias. La conversión no utiliza una API.

## Contenido

| Elemento | Cantidad |
| --- | ---: |
| Fuentes catalogadas | 70 |
| Archivos originales convertidos | 60 |
| Registros del corpus | 15.203.475 |
| Observaciones numéricas | 12.562.840 |
| Series publicadas | 586.791 |
| Metadatos de indicadores, territorios y metodología | 859.909 |
| Registros de ausencia | 716.844 |
| Posiciones sin valor representadas | 19.174.748 |
| Fragmentos documentales incorporados | 6.282 |
| Referencias de procedencia de esos fragmentos | 14.260 |
| Tamaño del JSON completo | 5.784.074.886 bytes, aproximadamente 5,8 GB |

También se conservan las categorías, todas las filas Excel de conservación, las vistas auxiliares, los bloques HTML, las páginas PDF, los enlaces y las figuras. Las fuentes candidatas o con descargas fallidas permanecen en el catálogo, con su estado y sin inventarles datos.

## Archivos

- [corpus_maestro.json](../data/processed/corpus_maestro.json): consolidación principal completa.
- [muestra_corpus_maestro.json](../data/processed/muestra_corpus_maestro.json): vista pequeña con la misma estructura para inspeccionar el formato.
- [control_json_maestro.json](../data/processed/control_json_maestro.json): huella del archivo, tamaño, conteos y huellas de todos los campos migrados.
- [validacion_json_maestro.json](../data/processed/validacion_json_maestro.json): resultado de la relectura completa.
- [vinculo_json_maestro.json](../data/databases/vinculo_json_maestro.json): relación comprobada con los derivados existentes de consulta y fragmentación.

El JSON completo es **un único documento válido**, con un objeto raíz y sus arrays anidados. No es JSONL, una colección de documentos independientes ni una extensión cambiada de nombre. Los archivos generados permanecen excluidos de Git por su volumen y las condiciones de uso de las fuentes.

La muestra ocupa aproximadamente **780 KB** y contiene **402 registros y 83 fragmentos**, con las 70 fuentes catalogadas. Sus referencias apuntan a los IDs del corpus completo; el registro citado puede estar fuera de la selección de muestra.

## Organización

El objeto raíz contiene:

- `metadatos`: versión, fecha de generación, contrato de campos, tratamiento de números y huella del CSV utilizado en la migración.
- `fuentes`: array de grupos, uno por fuente catalogada.
- `resumen`: conteos incluidos en el propio documento.

Cada elemento de `fuentes` contiene:

- `contexto.fuente_id`: identidad del grupo.
- `contexto.catalogo`: ficha original del catálogo, incluidos temas, cobertura, institución, URLs y condiciones de uso.
- `contexto.adquisicion`: estado de descarga, fecha, ruta, tamaño, huella y demás datos de adquisición disponibles.
- `registros`: registros tipados de esa fuente. El primero es su registro normalizado de tipo `fuente`; después aparecen series, observaciones, textos, notas, ausencias y otras representaciones en su orden original.
- `fragmentos_documentales`: fragmentos de esa fuente, con un array `procedencia` dentro de cada uno. Sus referencias conducen a los identificadores y rangos de texto originales.

Los tipos de registro y los significados de los 32 campos se mantienen según el [diccionario de extracción](05_csv_maestro.md). Para evitar millones de campos vacíos, se omiten las propiedades sin contenido. El lector de la aplicación reconstruye esos vacíos cuando necesita el contrato tabular anterior. Los campos conocidos y sus tipos se comprueban al leer; una propiedad inesperada produce un error.

Se mantienen los identificadores, aunque al agrupar por fuente cambia la posición global de los registros `fuente`. El orden de los registros de cada tipo y de cada fuente se conserva; las referencias se resuelven por ID, no por una línea física del archivo.

## Números, fechas y ausencias

`valor` es un **número JSON**, escrito desde `Decimal`, sin pasar por un `float` de Python. `valor_decimal` conserva además la representación textual exacta que tenía ese campo en el corpus de origen. El lector exige que ambos sean matemáticamente iguales y utiliza la representación textual para las consultas decimales y la comprobación de equivalencia.

Así se mantienen tanto ceros como valores con muchos decimales o exponentes. `valor_original` sigue conservando la representación publicada por el proveedor antes de normalizar separadores y banderas.

`cantidad` se guarda como entero positivo. Las posiciones y los conteos de fragmentos y procedencias también son enteros, incluidos los ceros de inicio. Los periodos, códigos, unidades y años base permanecen como texto para conservar sus convenciones originales. La fecha de generación del JSON no sustituye las fechas de descarga de los originales.

Un dato ausente no incorpora un `valor` numérico. Sus marcadores, periodos y cantidades permanecen en el registro `ausencia`. Los rangos inclusivos, como `1960..1965|1968`, mantienen el significado documentado en el corpus anterior.

Un consumidor externo que convierta automáticamente los números decimales a coma flotante puede redondearlos. Para conservar precisión debe utilizar `Decimal` o el campo `valor_decimal`. La aplicación incluida ya lo hace.

## Construcción y verificación

```powershell
.\.venv\Scripts\python.exe scripts/construir_json_maestro.py --fecha 2026-12-14

# Repetir la verificación completa cuando cambie el archivo o se necesite auditarlo:
.\.venv\Scripts\python.exe scripts/validar_json_maestro.py

# Comprobar la relación con los derivados existentes:
.\.venv\Scripts\python.exe scripts/verificar_integracion_json.py
```

El constructor comprueba primero las huellas del CSV y de los fragmentos validados. Escribe `corpus_maestro.json.part`, recorre todas las fuentes sin cargar sus registros completos en memoria y verifica el resultado antes de publicar el archivo definitivo.

La validación relee **todos los registros** y compara sus 32 campos reconstruidos mediante SHA-256 por tipo, además de conteos por fuente y tipo. Comprueba secuencias de IDs, series referenciadas, cifras, rangos de ausencia y cantidades. También relee todos los fragmentos, sus referencias y los contextos de catálogo y adquisición. De este modo no basta con que coincida el número de registros: se detecta una cifra, nota o referencia alterada aunque el conteo sea idéntico.

La lectura incremental utiliza `ijson==3.6.0`, instalado en `requirements.txt`. Referencia: [documentación del parser](https://github.com/ICRAR/ijson). Se debe instalar el entorno del proyecto antes de ejecutar estos comandos.

## Lectura por flujo

El archivo completo ocupa varios GB. Para procesarlo se utiliza lectura incremental; la muestra pequeña sí puede abrirse en un editor o cargarse para inspección.

```python
from pathlib import Path
from scripts.json_corpus import iterar_registros

for registro in iterar_registros(Path("data/processed/corpus_maestro.json")):
    if (registro["tipo_registro"] == "observacion"
            and registro["fuente_id"] == "WB_WDI"
            and registro["territorio_codigo"] == "ESP"
            and registro["indicador_codigo"] == "SL.UEM.TOTL.NE.ZS"
            and registro["periodo"] == "2015"):
        print(registro["registro_id"], registro["valor"])
        break
```

Para leer los objetos JSON tipados directamente:

```python
import ijson

with open("data/processed/corpus_maestro.json", "rb") as archivo:
    for registro in ijson.items(archivo, "fuentes.item.registros.item"):
        # ijson conserva los decimales como Decimal de forma predeterminada.
        if registro.get("tipo_registro") == "observacion":
            print(registro["valor"], registro["valor_decimal"])
            break
```

## Compatibilidad con el trabajo anterior

La preparación documental y el importador de SQLite prefieren el JSON cuando existe y está validado. Si un JSON publicado no coincide con sus controles, la ejecución informa del error; no lo ignora para utilizar silenciosamente otro archivo. Los lectores conservan compatibilidad con los CSV auxiliares utilizados en las primeras fases y en las pruebas.

Los archivos CSV anteriores permanecen como respaldo y formatos de trabajo derivados. La base SQLite y los fragmentos que ya estaban verificados pueden reutilizarse porque el JSON reconstruye exactamente sus registros y referencias. La identidad histórica de contenido —la huella del CSV de migración— se conserva separada de `sha256_json`, que identifica físicamente el nuevo archivo. Esa separación evita invalidar cachés por un cambio de formato sin confundir las dos huellas.

La comprobación de integración compara las huellas de filas declaradas en las seis tablas principales de la auditoría previa de SQLite con las del JSON; comprueba el uso de una consulta real y la equivalencia de los fragmentos. No se repite innecesariamente la reconstrucción de los millones de valores de SQLite.

En un entorno nuevo sin los auxiliares anteriores, el procedimiento inicial de extracción sigue siendo: descargar y auditar los originales, construir y validar el CSV intermedio, construir y validar los fragmentos, y generar después el JSON principal. Una vez migrado, los consumidores de documentos y series pueden trabajar desde el JSON sin necesitar el CSV grande.

## Límites que se conservan

El cambio de formato no corrige el OCR dudoso ni transcribe gráficos. Los **6.008 registros señalados para revisión** siguen identificados: incluyen las páginas problemáticas, las tablas y figuras pendientes y las observaciones OIT de 2027. La vista OIT en español sigue separada de las observaciones canónicas para evitar duplicaciones.

Los materiales docentes, las preguntas del piloto y los prompts de ejemplo permanecen fuera del conocimiento histórico del corpus. La migración no consumió créditos de OpenAI. Posteriormente, el 14 de diciembre, se ejecutó el [piloto de embeddings](10_datos_en_texto_y_resultado_piloto.md) tras configurar la clave; sus resultados son independientes de la conversión de formato.

En la validación de esta migración se superaron **91 pruebas**. Sus nuevos casos verifican decimales y ceros, Unicode, campos exactos, JSON único frente a truncamientos o JSONL, procedencia de fragmentos, detección de alteraciones y funcionamiento documental y SQLite desde JSON aun cuando se elimina el CSV del entorno de prueba. Las ampliaciones posteriores se documentan en sus entregas respectivas.
