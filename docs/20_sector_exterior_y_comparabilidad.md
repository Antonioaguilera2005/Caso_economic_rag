# Sector exterior JST: unidades, cobertura y comparabilidad

**Estado histórico:** la revisión posterior cierra las 18 fichas que aquí seguían pendientes. El estado actual y sus límites están en [cierre de unidades y aplicación](22_cierre_unidades_y_aplicacion.md). Los resultados siguientes corresponden a la fase de sector exterior.

**16 de diciembre de 2026.** Se completan las unidades de cuenta corriente (`ca`), importaciones (`imports`) y exportaciones (`exports`) en los **18 países de JST R6**. España ya estaba documentada: se añaden **51 pares de país e indicador** y el registro territorial pasa de **33 a 84**. Las fichas con unidades pendientes pasan de **21 a 18**.

## Qué se ha comprobado

Se renderizaron y revisaron visualmente 22 páginas de la documentación R6. Cada encabezado se transcribe con su página, cita y huella del texto extraído. Las unidades se leen para estos indicadores; no se heredan del PIB ni se deducen por la apariencia de las cifras.

| País | Unidad de los tres indicadores | Página PDF revisada |
| --- | --- | --- |
| Australia | millones de AUD | 24 |
| Bélgica | millones de BEF | 35 |
| Canadá | miles de millones de CAD | 45 |
| Dinamarca | miles de millones de DKK | 55 |
| Finlandia | millones de FIM, marcos nuevos | 65 |
| Francia | miles de millones de FRF, francos nuevos | 74 |
| Alemania | miles de millones de DM | 88 y 89 |
| Irlanda | millones de IEP | 100 |
| Italia | miles de millones de ITL | 107 |
| Japón | billones de JPY, *trillions* en el original | 116 |
| Países Bajos | millones de NLG | 128 |
| Noruega | millones de NOK | 136 y 137 |
| Portugal | millones de PTE | 147 |
| Suecia | millones de SEK | 166 y 167 |
| Suiza | millones de CHF | 175 y 176 |
| Reino Unido | miles de millones de GBP | 184 |
| Estados Unidos | miles de millones de USD | 194 y 195 |
| España, revisión anterior | millones de ESP | 157 |

Son unidades de cuenta publicadas para series históricas. No se afirma que la moneda siguiera en circulación en cada fecha, ni se convierten importes a euros u otra moneda. El factor de escala se conserva como metadato descriptivo y no se vuelve a multiplicar sobre los valores publicados.

- [Curación nueva: encabezados, citas y notas por periodo](../data/jst_sector_exterior_revisado.json).
- [Curación anterior, incluida España](../data/jst_unidades_territoriales.json).
- [Documentación original R6](https://www.macrohistory.net/app/download/9834516169/JST_documentationR6.pdf?t=1676279836).

## Las notas metodológicas acompañan a cada año

Se incorporan **36 notas aplicables a pares de país e indicador**: 30 sobre cobertura estadística, cuatro sobre método y dos sobre ámbito territorial. Varias comparten una misma cita. Cada nota lleva inicio y fin inclusivos, campo, significado, descripción y referencias. El validador rechaza intervalos inválidos, evidencias inexistentes y notas contradictorias del mismo campo que se solapen.

Ejemplos que afectan a las respuestas:

- **Bélgica, importaciones y exportaciones de 1950–1997:** la fuente citada comprende Bélgica y Luxemburgo conjuntamente, aunque la serie tenga el código `BEL`. Fuera de ese intervalo no se extiende esa nota ni se presume continuidad.
- **Bélgica, cuenta corriente de 1870–1946, 1949 y 1952–1953:** el proveedor iguala el saldo de cuenta corriente al comercial. Esta construcción no acredita un desglose completo de la cuenta corriente moderna. Los años sin datos continúan ausentes.
- **Portugal, cuenta corriente de 1870–1947:** se calcula como exportaciones menos importaciones.
- **Suecia desde 1994 y Japón desde 1948:** las fuentes revisadas de comercio identifican bienes, con exportaciones FOB e importaciones CIF. El registro contiene también los intervalos correspondientes de otros nueve países.
- **Estados Unidos desde 1950, Italia desde 2012 y Portugal en 1954–1969 y 1970–2020:** las fuentes citadas incluyen bienes y servicios.

El resultado SQL añade `contexto_comparabilidad` con las notas del periodo. El texto enviado al modelo y la tabla presentada al usuario incluyen su descripción y procedencia. Una exportación auxiliar CSV conserva estas estructuras como JSON válido en su celda; el formato principal del corpus continúa siendo JSON.

El cálculo de cambio revisa **todo el intervalo solicitado**, incluidos los tramos intermedios: no basta con que los extremos compartan unidad. Si cambian las notas de ámbito, cobertura o método, se bloquea el cálculo automático. Los resúmenes de máximos y mínimos tampoco atraviesan esos cambios. Notas con intervalos o citas diferentes pero el mismo significado no se consideran una ruptura por ese solo motivo. La ausencia de una nota no certifica continuidad metodológica.

## Contraste con el Excel original

Se contrastan **54 series × 151 años = 8.154 posiciones** de 1870 a 2020: **7.695 valores y 459 ausencias**. El asistente mantiene su ámbito desde 1900; la auditoría inspecciona el intervalo completo del archivo.

Los valores se comparan contra la celda del XLSX y su literal XML. Se verifica la identidad del número binario de 64 bits que representa Excel y se registra por separado si la escritura decimal coincide exactamente. No se presentan las distintas escrituras decimales equivalentes como si fueran una transcripción decimal literal idéntica.

La auditoría comprueba además que:

- La selección SQL conserva las dimensiones originales, incluida la unidad vacía que tenía el registro físico; la unidad revisada se incorpora después, sin perder observaciones.
- Las ausencias no pasan a ser ceros.
- Los saldos negativos conservan su signo; una base inicial negativa permite la diferencia absoluta, pero no genera una variación relativa porcentual automática.
- La comparación de exportaciones belgas entre 1997 y 1998 se bloquea al cruzar el límite de la nota territorial. Dentro del tramo revisado se conserva la aritmética ordinaria y su advertencia de comparabilidad.
- La unidad de `tloans` de Alemania continúa pendiente y no hereda la del sector exterior.

[Auditoría de las series y referencias de evaluación](../scripts/auditar_sector_exterior_jst.py). Las referencias detalladas se guardan en `data/processed/revision_sector_exterior_jst/referencias.json`.

## Verificación y límites

Pasan **211 pruebas automatizadas**, incluidas las nuevas comprobaciones de intervalos, citas, cambios de ámbito en tramos intermedios, notas equivalentes y conservación de estructuras al exportar. Las preguntas para la prueba conversacional se fijan en [evaluacion_sector_exterior_jst.json](../data/evaluacion_sector_exterior_jst.json) antes de llamar a la API; se añaden tres regresiones anteriores.

La primera pasada obtiene **10/11 controles**. El único fallo es un criterio de estado excesivamente restrictivo en C07: exigía «parcial» cuando la pregunta pedía calcular **solo si** era comparable. La respuesta ya mostraba ambos importes y explicaba por qué no calcular. Se conserva esa primera pasada y se acepta también «respondida», manteniendo intactas las preguntas, las referencias numéricas y las respuestas. [Criterios revisados y explicación](../data/evaluacion_sector_exterior_jst_criterios_revisados.json).

La comprobación final obtiene **11/11 controles**, desde caché y con **0 USD de consumo adicional**. Se revisan las afirmaciones y citas, además de los controles automáticos. Las tres regresiones conservan exactamente sus afirmaciones y citas anteriores.

| Caso | Comprobación revisada |
| --- | --- |
| C01 | Saldos negativos estadounidenses, diferencia absoluta y límite de la tasa relativa. |
| C02 | Cuenta corriente alemana en DM, sin conversión a euros. |
| C03 | Billones de JPY, importaciones de bienes CIF y exportaciones FOB. |
| C04 | Suecia: bienes; Estados Unidos: bienes y servicios, con monedas distintas. |
| C05 | Abstención ante la cuenta corriente irlandesa ausente en 1900. |
| C06 | Cuenta corriente belga aproximada mediante saldo comercial. |
| C07 | Tramo Bélgica-Luxemburgo y ausencia de crecimiento calculado. |
| C08 | Abstención ante la unidad pendiente de préstamos alemanes. |
| D04, D05, D09 | Escala ordinal, mediana mundial y pasaje revisado del patrón oro. |

En C07 el modelo decidió omitir el cálculo al interpretar la nota; no activó `calcular_cambio`. El bloqueo del código se comprueba por separado en la auditoría directa y las pruebas de intervalos. [Lectura semántica y límites de cada respuesta](../data/revision_sector_exterior_jst.json). Las respuestas y controles originales y finales están en `data/processed/revision_sector_exterior_jst/`.

La revisión es interna y las preguntas se diseñaron conociendo las fuentes. No estima la exactitud general del asistente. Las unidades documentadas no armonizan fronteras, fuentes, métodos o convenciones contables. Las notas por periodo cubren los pasajes revisados y no forman un inventario exhaustivo de todas las rupturas de JST.

Quedan pendientes las unidades de 18 fichas: `JSTtrilemmaIV`, `bdebt`, `bond_rate`, `capital_tr`, `debtgdp`, `expenditure`, `iy`, `money`, `narrowm`, `pop`, `revenue`, `rgdpbarro`, `risky_tr`, `safe_tr`, `tbus`, `thh`, `tloans` y `tmort`. Algunas tienen documentación para España, sin cobertura completa de los demás países.

## Artefactos y reproducción

El [JSON consolidado](../data/processed/corpus_activo.json) contiene **15.206.137 registros**, incluidas **12.562.840 observaciones numéricas**, con 80 objetos de fuente. Su tamaño en esta revisión es **5.789.283.520 bytes** y su SHA-256 es `bc96eaadfe64d47addd893153df507e2c7f0e98df2f414bb4e834bd2fce4c6ed`.

Preparación gratuita, sin OpenAI:

```powershell
.\.venv\Scripts\python.exe scripts/preparar_metadatos.py
.\.venv\Scripts\python.exe scripts/auditar_sector_exterior_jst.py
.\.venv\Scripts\python.exe scripts/construir_catalogo_textual.py
.\.venv\Scripts\python.exe scripts/construir_busqueda_local.py
.\.venv\Scripts\python.exe scripts/preparar_vectores_completos.py
.\.venv\Scripts\python.exe scripts/consolidar_corpus_activo.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

La generación de vectores faltantes y las respuestas nuevas requieren API. Se ha anunciado un límite total de **0,45 USD** para esta fase: hasta 0,01 USD para vectores del corpus y 0,44 USD para la sesión conversacional, incluidos sus vectores de preguntas. El informe suma los vectores una sola vez. Las tarifas se conservan con fecha de verificación; el coste calculado no es una factura y no descuenta caché del proveedor ni incorpora impuestos o conversión monetaria.

El índice actual contiene **11.411 vectores**, con fragmentos de hasta **600 tokens** y hasta 80 de solapamiento. Se generan 17 entradas del corpus —9.590 tokens— y se reutilizan las demás. El plan comprueba los límites de tokens y conserva la procedencia de cada fragmento.

| Consumo calculado de esta fase | USD |
| --- | ---: |
| Embeddings del corpus y de las ocho preguntas nuevas | 0,00129597 |
| LLM: 11 interpretaciones y seis redacciones nuevas | 0,252960 |
| **Total** | **0,25425597** |
| Límite anunciado | 0,45 |

[Informe final y consumo comprobado](../data/processed/revision_sector_exterior_jst/informe_final.md). La repetición final utiliza `--solo-cache`:

```powershell
.\.venv\Scripts\python.exe scripts/evaluar_unidades_territoriales.py --revision sector_exterior_jst --fecha 2026-12-16 --conjunto data/evaluacion_sector_exterior_jst_criterios_revisados.json --referencias referencias_criterios_revisados.json --solo-cache --pasada verificacion_final --limite-chat-usd 0.44
.\.venv\Scripts\python.exe scripts/informar_unidades_territoriales.py --revision sector_exterior_jst
```

Los informes de las fases anteriores se conservan como resultados históricos. Sus comprobaciones sobre indicadores que entonces carecían de unidad no describen necesariamente la cobertura actual; esta fase fija referencias propias.
