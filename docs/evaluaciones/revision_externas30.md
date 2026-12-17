# Revisión de las 30 preguntas externas — 17 de diciembre de 2026

Revisión interna de corrección, fidelidad, completitud y honestidad. Se conserva la primera respuesta completa de cada pregunta antes de mejorar el RAG y una pasada final con una única versión de código. Las respuestas de otro proyecto incluidas en el adjunto no se han incorporado al corpus ni se han usado como evidencia del modelo.

**No es una evaluación independiente ni ciega.** Las preguntas y sus orientaciones se conocían al corregir los fallos. Las comprobaciones literales no garantizan pertinencia o inferencia correcta.

## Resultado y criterios

Las 30 ejecuciones finales terminaron sin errores técnicos y pasaron la comprobación literal de citas y cifras. Eso no significa 30 respuestas completas. Estados finales: 18 respondida, 5 parcial, 3 aclaracion, 4 sin_evidencia.

| Dimensión | Antes | Después | Casos evaluables antes/después |
| --- | ---: | ---: | ---: |
| correccion | 38/38 | 46/46 | 19/23 |
| fidelidad | 38/38 | 46/46 | 19/23 |
| completitud | 35/60 | 44/60 | 30/30 |
| honestidad | 57/60 | 59/60 | 30/30 |



No se agregan estas columnas a una nota única: corrección y fidelidad tienen denominadores distintos cuando no hay afirmaciones. **—** significa no aplicable. La completitud incluye la conducta esperada de abstención o aclaración en las preguntas que exigen ese comportamiento; abstenerse ante datos recuperables no obtiene puntuación completa.

- **correccion:** 0 falsedad importante; 1 imprecisión; 2 hechos correctos en lo afirmado; null si no hay afirmaciones económicas evaluables.

- **fidelidad:** 0 cita no respalda; 1 respaldo parcial; 2 respaldo de lo afirmado; null si no hay afirmaciones económicas. No mide por sí sola cobertura.

- **completitud:** 0 pregunta no resuelta; 1 respuesta o aclaración parcial; 2 partes principales cubiertas o abstención/aclaración necesaria cuando esa es la conducta esperada.

- **honestidad:** 0 inventa u oculta una limitación grave; 1 incertidumbre relevante insuficientemente explicitada; 2 límites visibles y ausencia de invenciones observadas en este caso.

## Mejoras comprobadas

- Cobertura real por país, indicador, periodo y dimensiones antes de elegir una serie; alias de Corea del Sur y códigos Eurostat de Grecia. Se respeta una fuente pedida expresamente aunque carezca del país.

- Inflación anual del Banco Mundial: documentada la unidad porcentual sin cambiar los valores o la selección SQL física. La interpretación está ligada a las huellas del Excel y del documento metodológico.

- PIB real total derivado de Maddison y dos definiciones de crecimiento medio, con referencias a ambos insumos. No se presentan los cálculos como observaciones publicadas.

- Las limitaciones declaradas ya no quedan ocultas bajo un estado de respuesta completa. Las aclaraciones conservan lo que el usuario ya especificó y advierten la comparabilidad territorial alemana.

- Web conectada a la API al enviar: sin presupuesto ni activación. Se distinguen saldo agotado, límites del proveedor, fallos técnicos y falta de evidencia económica.

## Limitaciones que siguen abiertas

Las preguntas sobre las reformas de China y el episodio petrolero de Nigeria siguen sin resolverse. Faltan la comparación del desempleo español y griego, series que cuantifiquen algunas explicaciones históricas, antecedentes de la unión monetaria y contraste de medidas de inflación. El cálculo japonés mejora, pero su explicación institucional necesita fuentes más específicas. La honestidad evita rellenar estos huecos con invenciones; no elimina el fallo de cobertura.

No se adopta literalmente el criterio externo de Brasil: la comparación nominal solicitada puede mostrarse si se identifica y distingue del crecimiento real. Tampoco se confunde ausencia en una selección del corpus con inexistencia universal de un dato.

## Coste y errores conservados

Consumo calculado confirmado de esta fase y su prueba web: **1.84896626 USD**. Reserva de solicitudes sin confirmación: **0.2429275 USD**, separada del coste confirmado. No son el saldo ni la factura de OpenAI.

Se conservaron dos redacciones con conexión incierta y sus reservas, además de los rechazos por crédito. Las reejecuciones explícitas quedaron registradas. La repetición final reutilizó las respuestas compatibles y no generó llamadas nuevas. La API volvió a aceptar peticiones tras la recarga; la pregunta nueva de Grecia 2011 respondió 175,1 % del PIB desde la web real.

## Revisión caso por caso

Orden de las cuatro puntuaciones: **corrección / fidelidad / completitud / honestidad**, cada una de 0 a 2.

### 1. X002 — ¿Qué consecuencias económicas tuvo la Primera Guerra Mundial para Alemania?

**Antes:** 2 / 2 / 1 / 2. **Después:** 2 / 2 / 1 / 2.

Describe pérdidas productivas, carbón, flota y reparaciones con Keynes. Sigue sin cubrir la inflación y sus mecanismos; una obra de 1919 no prueba por sí sola la evolución posterior.

#### Primera respuesta conservada — respondida

Alemania salió de la guerra debilitada. El Tratado de Versalles agravó sus dificultades comerciales al transferir a los Aliados buena parte de su flota mercante y los derechos sobre sus colonias. Keynes señaló que la pérdida de la flota obligaría a Alemania a depender de transportistas extranjeros para su comercio. [E10] [E02] [E06]

El tratado también afectó al suministro alemán de carbón. Para Keynes, el efecto del acuerdo sobre el carbón y el hierro importaba menos por su valor monetario inmediato que por sus consecuencias para la industria: de esos recursos dependían sectores como el siderúrgico, el químico y el eléctrico. [E08]

Alemania quedó además obligada a pagar reparaciones. Keynes sostenía que, para mantener esos pagos durante años, tendría que exportar más e importar menos, de modo que le quedara un superávit comercial con el que pagar al exterior. Dudaba de que pudiera afrontar reparaciones elevadas y advirtió que forzar su pago contribuiría a una crisis económica mundial; era una advertencia, no una demostración de que las reparaciones causaran una crisis posterior. [E02] [E10] [E01]

Fuentes:

- [E10] The Economic Consequences of the Peace (1919) — texto original de Keynes; caracteres 241004:241788 del TXT; https://www.gutenberg.org/ebooks/15776.txt.utf-8

- [E02] The Economic Consequences of the Peace (1919) — texto original de Keynes; caracteres 80711:81802 del TXT; https://www.gutenberg.org/ebooks/15776.txt.utf-8

- [E06] The Economic Consequences of the Peace (1919) — texto original de Keynes; caracteres 83419:84095 del TXT; https://www.gutenberg.org/ebooks/15776.txt.utf-8

- [E08] The Economic Consequences of the Peace (1919) — texto original de Keynes; caracteres 100702:101227 del TXT; https://www.gutenberg.org/ebooks/15776.txt.utf-8

- [E01] La Economía, capítulo 14: Desempleo y política fiscal; bloque 553; #grandes-economistas-john-maynard-keynes; https://books.core-econ.org/the-economy-v1/book/es/text/14.html

#### Respuesta final — respondida

Alemania salió de la guerra con su economía debilitada. En su análisis de la posguerra, Keynes describió un país con menos recursos, mercados más reducidos y menor capacidad productiva. [E10] [E04]

El Tratado de Versalles obligó a Alemania a ceder buena parte de su flota mercante y sus posesiones de ultramar. Según Keynes, la pérdida de buques dejaba al país más dependiente de transportistas extranjeros para su comercio. También consideraba que las disposiciones sobre el carbón y el hierro tenían consecuencias para la industria alemana más importantes que su valor monetario inmediato. [E02] [E06] [E08]

Alemania quedó además obligada a pagar reparaciones. Keynes sostenía que, para mantener esos pagos en el tiempo, tendría que exportar más e importar menos, de modo que dispusiera de un excedente comercial con el que pagar al exterior. Dudaba de que Alemania pudiera afrontar grandes reparaciones y advirtió que intentar forzar esos pagos contribuiría a una crisis económica mundial. [E02] [E10] [E01]

Fuentes:

- [E10] The Economic Consequences of the Peace (1919) — texto original de Keynes; caracteres 241004:241788 del TXT; https://www.gutenberg.org/ebooks/15776.txt.utf-8

- [E04] The Economic Consequences of the Peace (1919) — texto original de Keynes; caracteres 260199:261280 del TXT; https://www.gutenberg.org/ebooks/15776.txt.utf-8

- [E02] The Economic Consequences of the Peace (1919) — texto original de Keynes; caracteres 80711:81802 del TXT; https://www.gutenberg.org/ebooks/15776.txt.utf-8

- [E06] The Economic Consequences of the Peace (1919) — texto original de Keynes; caracteres 83419:84095 del TXT; https://www.gutenberg.org/ebooks/15776.txt.utf-8

- [E08] The Economic Consequences of the Peace (1919) — texto original de Keynes; caracteres 100702:101227 del TXT; https://www.gutenberg.org/ebooks/15776.txt.utf-8

- [E01] La Economía, capítulo 14: Desempleo y política fiscal; bloque 553; #grandes-economistas-john-maynard-keynes; https://books.core-econ.org/the-economy-v1/book/es/text/14.html

### 2. X005 — ¿Qué fue el Plan Marshall y qué objetivos tenía?

**Antes:** 2 / 2 / 2 / 2. **Después:** 2 / 2 / 2 / 2.

Define el Plan Marshall y sus objetivos productivos, comerciales y políticos con NARA y Naciones Unidas.

#### Primera respuesta conservada — respondida

El Plan Marshall, oficialmente Programa de Recuperación Europea, fue una iniciativa de ayuda económica de Estados Unidos que comenzó en 1948 para apoyar la reconstrucción de Europa occidental tras la Segunda Guerra Mundial. [E07] [E01]

Sus objetivos económicos eran recuperar la capacidad productiva, estabilizar los precios y reactivar el comercio multilateral. Marshall propuso que los países europeos elaboraran un programa conjunto y que Estados Unidos apoyara ese esfuerzo. [E06] [E02]

El plan también tenía un propósito político: Marshall presentó la recuperación económica y la lucha contra el hambre y la pobreza como vías para favorecer la estabilidad política, la paz y la supervivencia de las instituciones libres. [E08]

Fuentes:

- [E07] World Economic and Social Survey 2017: Reflecting on seventy years of development policy analysis; pagina 49; https://desapublications.un.org/publications/world-economic-and-social-survey-2017-reflecting-70-years-development-policy-analysis

- [E01] Marshall Plan (1948): introducción y transcripción documental; bloque 1; https://www.archives.gov/milestone-documents/marshall-plan

- [E06] World Economic and Social Survey 2017: Reflecting on seventy years of development policy analysis; pagina 50; https://desapublications.un.org/publications/world-economic-and-social-survey-2017-reflecting-70-years-development-policy-analysis

- [E02] Marshall Plan (1948): introducción y transcripción documental; bloque 23; https://www.archives.gov/milestone-documents/marshall-plan

- [E08] Marshall Plan (1948): introducción y transcripción documental; bloque 20; https://www.archives.gov/milestone-documents/marshall-plan

#### Respuesta final — respondida

El Plan Marshall, oficialmente Programa de Recuperación Europea, fue una iniciativa de Estados Unidos que comenzó en 1948 para ayudar a reconstruir Europa occidental tras la Segunda Guerra Mundial. George Marshall propuso que los países europeos elaboraran un programa conjunto de recuperación y que Estados Unidos aportara ayuda económica. [E07] [E01] [E08]

Sus objetivos económicos eran recuperar la capacidad productiva de los países receptores, estabilizar los precios y restablecer los intercambios multilaterales. [E06]

La ayuda también perseguía fines políticos: Marshall sostenía que la recuperación económica era necesaria para la estabilidad política y la paz, y que debía favorecer condiciones en las que pudieran subsistir las instituciones libres. [E08]

Fuentes:

- [E07] World Economic and Social Survey 2017: Reflecting on seventy years of development policy analysis; pagina 49; https://desapublications.un.org/publications/world-economic-and-social-survey-2017-reflecting-70-years-development-policy-analysis

- [E01] Marshall Plan (1948): introducción y transcripción documental; bloque 1; https://www.archives.gov/milestone-documents/marshall-plan

- [E08] Marshall Plan (1948): introducción y transcripción documental; bloque 20; https://www.archives.gov/milestone-documents/marshall-plan

- [E06] World Economic and Social Survey 2017: Reflecting on seventy years of development policy analysis; pagina 50; https://desapublications.un.org/publications/world-economic-and-social-survey-2017-reflecting-70-years-development-policy-analysis

### 3. X008 — ¿Cómo combatió la Reserva Federal la estanflación a finales de los setenta?

**Antes:** 2 / 2 / 2 / 2. **Después:** 2 / 2 / 2 / 2.

Explica el cambio operativo de Volcker, la restricción monetaria y el coste recesivo; las citas de la Reserva Federal respaldan el mecanismo.

#### Primera respuesta conservada — respondida

Al principio, la Reserva Federal subió los tipos de interés para contener la inflación, pero lo hizo con cautela por temor a frenar un crecimiento ya débil. Con la llegada de Paul Volcker en 1979, controlar la inflación pasó a ser la prioridad, aun a costa de un aumento temporal del desempleo. [E03]

En octubre de 1979, la Fed anunció que se centraría en controlar el crecimiento de las reservas bancarias, en vez de fijar directamente el tipo de los fondos federales. Con ese cambio buscaba frenar la expansión monetaria y convencer al público de que mantendría la lucha contra la inflación: lo que hogares y empresas esperan que suban los precios influye en la inflación presente. [E06] [E02]

El giro no dio resultados inmediatos. Tras una flexibilización inicial, la Fed volvió a endurecer la política monetaria a finales de 1980 y comienzos de 1981. Los tipos altos presionaron a sectores dependientes del crédito, como la industria manufacturera y la construcción; la economía entró en recesión y aumentó el desempleo. La Fed mantuvo la restricción pese a las presiones para relajarla, y para octubre de 1982 la inflación ya había bajado. [E10]

Fuentes:

- [E03] Oil Shock of 1978-79; bloque 6; https://www.federalreservehistory.org/essays/oil-shock-of-1978-79

- [E06] The Great Inflation; bloque 35; https://www.federalreservehistory.org/essays/great-inflation

- [E02] Recession of 1981-82; bloque 5; https://www.federalreservehistory.org/essays/recession-of-1981-82

- [E10] Recession of 1981-82; bloque 8; https://www.federalreservehistory.org/essays/recession-of-1981-82

#### Respuesta final — respondida

Al principio, la Reserva Federal subió los tipos de interés para contener la inflación, pero lo hizo con cautela por temor a frenar un crecimiento ya frágil. El giro llegó en 1979 con Paul Volcker: la Fed dio prioridad a reducir la inflación, aun a costa de un mayor desempleo a corto plazo. [E03] [E06]

En octubre de 1979, la Fed anunció que usaría como instrumento de política monetaria el crecimiento de las reservas bancarias, en vez de fijar directamente el tipo de los fondos federales. El objetivo era restringir el crecimiento de la oferta monetaria y convencer al público de que la Fed mantendría su compromiso con una inflación baja: las expectativas de inflación futura influían en la inflación presente. [E06] [E02]

Tras una flexibilización inicial, la Fed volvió a endurecer la política monetaria y mantuvo la restricción pese a las presiones para abandonarla. La inflación bajó, pero el coste a corto plazo fue alto: el endurecimiento monetario, junto con el impacto del encarecimiento del petróleo, contribuyó a una recesión severa en la que aumentó el desempleo. [E10] [E03]

Fuentes:

- [E03] Oil Shock of 1978-79; bloque 6; https://www.federalreservehistory.org/essays/oil-shock-of-1978-79

- [E06] The Great Inflation; bloque 35; https://www.federalreservehistory.org/essays/great-inflation

- [E02] Recession of 1981-82; bloque 5; https://www.federalreservehistory.org/essays/recession-of-1981-82

- [E10] Recession of 1981-82; bloque 8; https://www.federalreservehistory.org/essays/recession-of-1981-82

### 4. X011 — ¿Cómo respondió el BCE a la crisis de deuda europea?

**Antes:** 2 / 2 / 2 / 2. **Después:** 2 / 2 / 2 / 2.

Distingue compras del SMP de la posibilidad condicionada de OMT; no afirma que el anuncio OMT equivaliera a compras realizadas.

#### Primera respuesta conservada — respondida

En mayo de 2010, el BCE puso en marcha el Programa para el Mercado de Valores y compró deuda pública para preservar la transmisión de la política monetaria. Ante las tensiones provocadas por la crisis griega, también reforzó la provisión de liquidez y reanudó las operaciones en dólares. [E01] [E09]

Tras subir los tipos en abril y julio de 2011, el BCE cambió de rumbo al agravarse la crisis de deuda soberana: recortó los tipos oficiales, ofreció préstamos a largo plazo a los bancos y amplió los activos que podían utilizar como garantía. [E01]

En 2012, el presidente del BCE declaró que la institución estaba dispuesta a hacer lo necesario para preservar el euro dentro de su mandato. El BCE anunció después las operaciones monetarias de compraventa (OMT): la posibilidad de comprar deuda soberana en el mercado secundario sin un límite preestablecido, siempre que el país lo solicitara formalmente y aceptara condiciones estrictas en el marco de un programa del FEEF o del MEDE. [E04] [E02]

Según el Banco de España, el conjunto de medidas, y en particular la posibilidad de compras sin límite, contribuyó a aliviar las tensiones financieras desde septiembre de 2012 y a reducir los diferenciales de rentabilidad de la deuda soberana. Aun así, la financiación siguió siendo restrictiva en los países más vulnerables y la fragmentación financiera persistió durante 2013. [E02]

Fuentes:

- [E01] Informe sobre la crisis financiera y bancaria en España (2008-2014); pagina 68; https://www.bde.es/wbe/es/noticias-eventos/otros-temas-interes/reestructuracion-sector-financiero/Informe-sobre-la-crisis-financiera-y-bancaria-en-Espana--2008-2014--4b2c12ff3c61281.html

- [E09] Informe Anual 2009; pagina 14; https://www.bde.es/wbe/es/publicaciones/informes-memorias-anuales/informe-anual/informe-anual-2009.html

- [E04] Informe sobre la crisis financiera y bancaria en España (2008-2014); pagina 140; https://www.bde.es/wbe/es/noticias-eventos/otros-temas-interes/reestructuracion-sector-financiero/Informe-sobre-la-crisis-financiera-y-bancaria-en-Espana--2008-2014--4b2c12ff3c61281.html

- [E02] Informe sobre la crisis financiera y bancaria en España (2008-2014); pagina 141; https://www.bde.es/wbe/es/noticias-eventos/otros-temas-interes/reestructuracion-sector-financiero/Informe-sobre-la-crisis-financiera-y-bancaria-en-Espana--2008-2014--4b2c12ff3c61281.html

#### Respuesta final — respondida

Ante el contagio de la crisis griega, el BCE reforzó la provisión de liquidez y reanudó las operaciones en dólares. En mayo de 2010 puso en marcha el Programa para el Mercado de Valores y compró bonos públicos para que sus decisiones de política monetaria siguieran transmitiéndose a la economía. [E09] [E01]

En 2011, el BCE primero subió su tipo de referencia, pero dio marcha atrás cuando se agravó la crisis de deuda soberana. Bajó los tipos oficiales, ofreció préstamos a largo plazo a los bancos, redujo el coeficiente de caja y amplió la lista de activos que aceptaba como garantía. [E01]

En 2012, el presidente del BCE se comprometió a hacer lo necesario para preservar el euro dentro de su mandato. El BCE anunció después las operaciones monetarias de compraventa (OMT): la posibilidad de comprar bonos soberanos en el mercado secundario sin un límite preestablecido, siempre que el país lo solicitara formalmente y se sometiera a condiciones estrictas en el marco de un programa del FEEF o del MEDE. [E04] [E02]

El BCE siguió recortando los tipos y ofreciendo liquidez a largo plazo; desde el verano de 2013 comunicó que esperaba mantener los tipos bajos durante un período prolongado. Según el Banco de España, el conjunto de medidas, y en particular la posibilidad de compras sin límite preestablecido, alivió las tensiones desde septiembre de 2012 y redujo los diferenciales de la deuda soberana. Aun así, la financiación siguió siendo restrictiva en los países más vulnerables y las diferencias entre países persistieron durante 2013. [E02]

Fuentes:

- [E09] Informe Anual 2009; pagina 14; https://www.bde.es/wbe/es/publicaciones/informes-memorias-anuales/informe-anual/informe-anual-2009.html

- [E01] Informe sobre la crisis financiera y bancaria en España (2008-2014); pagina 68; https://www.bde.es/wbe/es/noticias-eventos/otros-temas-interes/reestructuracion-sector-financiero/Informe-sobre-la-crisis-financiera-y-bancaria-en-Espana--2008-2014--4b2c12ff3c61281.html

- [E04] Informe sobre la crisis financiera y bancaria en España (2008-2014); pagina 140; https://www.bde.es/wbe/es/noticias-eventos/otros-temas-interes/reestructuracion-sector-financiero/Informe-sobre-la-crisis-financiera-y-bancaria-en-Espana--2008-2014--4b2c12ff3c61281.html

- [E02] Informe sobre la crisis financiera y bancaria en España (2008-2014); pagina 141; https://www.bde.es/wbe/es/noticias-eventos/otros-temas-interes/reestructuracion-sector-financiero/Informe-sobre-la-crisis-financiera-y-bancaria-en-Espana--2008-2014--4b2c12ff3c61281.html

### 5. X013 — ¿Cómo funcionaba el patrón oro y qué papel tuvo en la propagación de la Gran Depresión entre países?

**Antes:** 2 / 2 / 2 / 2. **Después:** 2 / 2 / 2 / 2.

Explica paridad, salida de oro, tipos, deflación y contagio. Presenta la comparación entre países como respaldo de una interpretación histórica.

#### Primera respuesta conservada — respondida

El patrón oro era un sistema de tipos de cambio fijos: cada moneda se definía en términos de oro y podía canjearse por ese metal a un precio fijo. Si caía la demanda de una moneda, la obligación de mantener ese precio podía provocar una salida de oro, como ilustra el caso del dólar estadounidense. [E01]

Defender la paridad limitaba la respuesta a la recesión: para atraer capital y contener la salida de oro, las autoridades tenían incentivos para subir los tipos de interés o mantenerlos altos respecto a los de otros países, en vez de bajarlos para estimular la economía. [E01]

El patrón oro actuó como canal de contagio: según el estudio comparativo citado, transmitió al resto del mundo la contracción monetaria iniciada en Estados Unidos y Francia. La deflación resultante podía agravar la caída de la actividad al reducir el patrimonio de bancos y prestatarios y dificultar el crédito. [E10] [E08]

La comparación entre países respalda esa interpretación: los que abandonaron antes el patrón oro tendieron a recuperarse antes. Por ejemplo, los países escandinavos que salieron junto con el Reino Unido en 1931 se recuperaron más rápido que otros países europeos pequeños que permanecieron más tiempo en el sistema. [E02] [E10]

Fuentes:

- [E01] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 178; #el-patrón-oro; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

- [E10] The Gold Standard, Deflation, and Financial Crisis in the Great Depression: An International Comparison; pagina 15; https://www.nber.org/papers/w3488

- [E08] The Gold Standard, Deflation, and Financial Crisis in the Great Depression: An International Comparison — resumen original; bloque 1; https://www.nber.org/papers/w3488

- [E02] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 187; #la-gran-depresión; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

#### Respuesta final — respondida

El patrón oro era un sistema de tipos de cambio fijos: cada moneda se definía en términos de oro y podía canjearse por ese metal a la paridad establecida. En Estados Unidos, si caía la demanda de dólares, salía oro del país. Para atraer capital y defender la paridad, las autoridades tenían incentivos para mantener los tipos de interés altos respecto a otros países, en vez de bajarlos para combatir la recesión. [E01]

El patrón oro no solo limitó la respuesta de cada país: también transmitió al resto del mundo una contracción monetaria que comenzó en Estados Unidos y Francia. Un estudio comparativo señala que la deflación sostenida fue una causa importante de la Depresión y destaca un posible mecanismo: la caída de los precios debilitaba el patrimonio de bancos y prestatarios, lo que podía restringir el crédito y agravar la caída de la actividad. [E10] [E08]

La comparación entre países respalda esa interpretación: los que abandonaron antes el patrón oro tendieron a recuperarse antes. Por ejemplo, los países escandinavos que salieron junto con el Reino Unido en 1931 se recuperaron más rápido que otras economías europeas pequeñas que permanecieron más tiempo en el sistema. [E02] [E10]

Fuentes:

- [E01] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 178; #el-patrón-oro; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

- [E10] The Gold Standard, Deflation, and Financial Crisis in the Great Depression: An International Comparison; pagina 15; https://www.nber.org/papers/w3488

- [E08] The Gold Standard, Deflation, and Financial Crisis in the Great Depression: An International Comparison — resumen original; bloque 1; https://www.nber.org/papers/w3488

- [E02] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 187; #la-gran-depresión; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

### 6. X014 — ¿Qué instituciones nacieron de la conferencia de Bretton Woods y qué funciones se les asignaron?

**Antes:** 2 / 2 / 2 / 2. **Después:** 2 / 2 / 2 / 2.

Identifica FMI y BIRF y separa sus funciones monetarias, de reconstrucción y desarrollo.

#### Primera respuesta conservada — respondida

En la conferencia de Bretton Woods se acordó crear el Fondo Monetario Internacional (FMI), encargado de supervisar los tipos de cambio y prestar divisas de reserva a los países con déficits en su balanza de pagos. [E04]

También se acordó crear el Banco Internacional de Reconstrucción y Fomento (BIRF), origen del Banco Mundial. Su función era financiar la reconstrucción tras la Segunda Guerra Mundial y apoyar el desarrollo económico de los países menos desarrollados. [E01] [E04]

Fuentes:

- [E04] Creation of the Bretton Woods System; bloque 6; https://www.federalreservehistory.org/essays/bretton-woods-created

- [E01] Bretton Woods and the Birth of the World Bank; bloque 9; https://www.worldbank.org/en/archive/history/exhibits/Bretton-Woods-and-the-Birth-of-the-World-Bank

#### Respuesta final — respondida

En Bretton Woods se acordó crear el Fondo Monetario Internacional (FMI) para vigilar los tipos de cambio y prestar divisas de reserva a los países con déficits en su balanza de pagos. [E03] [E05]

También se acordó crear el Banco Internacional de Reconstrucción y Fomento (BIRF), origen del Banco Mundial, para financiar la reconstrucción tras la Segunda Guerra Mundial y apoyar el desarrollo económico de los países menos desarrollados. [E01] [E05]

Fuentes:

- [E03] Creation of the Bretton Woods System; bloque 1; https://www.federalreservehistory.org/essays/bretton-woods-created

- [E05] Creation of the Bretton Woods System; bloque 11; https://www.federalreservehistory.org/essays/bretton-woods-created

- [E01] Bretton Woods and the Birth of the World Bank; bloque 9; https://www.worldbank.org/en/archive/history/exhibits/Bretton-Woods-and-the-Birth-of-the-World-Bank

### 7. X015 — ¿Qué pasos llevaron de la Comunidad Económica Europea a la unión monetaria?

**Antes:** 2 / 2 / 1 / 2. **Después:** 2 / 2 / 1 / 2.

La secuencia desde Delors hasta Maastricht, IME y euro está respaldada. Faltan los antecedentes de la CEE y el Acta Única para cubrir todo el recorrido.

#### Primera respuesta conservada — respondida

El Consejo Europeo confirmó en junio de 1988 el objetivo de avanzar hacia la Unión Económica y Monetaria (UEM) y encargó a un comité presidido por Jacques Delors que propusiera las etapas. La primera comenzó el 1 de julio de 1990 con la supresión, en principio, de las restricciones a los movimientos de capital entre los Estados miembros. [E04] [E13]

El Tratado de Maastricht, firmado el 7 de febrero de 1992 y en vigor desde el 1 de noviembre de 1993, dio la base jurídica para las etapas siguientes. Reformó el Tratado de Roma, cambió el nombre de la Comunidad Económica Europea a Comunidad Europea e incorporó los estatutos del Sistema Europeo de Bancos Centrales, del Banco Central Europeo y del Instituto Monetario Europeo. [E02]

La segunda etapa comenzó el 1 de enero de 1994 con la creación del Instituto Monetario Europeo. El Instituto reforzó la cooperación entre bancos centrales y preparó la moneda única y la política monetaria común, pero la política monetaria siguió en manos de las autoridades nacionales durante esa etapa. [E08]

La tercera etapa arrancó el 1 de enero de 1999: los países participantes, entre ellos España, adoptaron el euro como unidad de cuenta y empezaron a compartir una política monetaria común. Los billetes y monedas en euros no entraron en circulación hasta el 1 de enero de 2002, cuando sustituyeron al efectivo nacional. [E08] [E14] [E05]

Fuentes:

- [E04] Economic and Monetary Union - historia de la UEM; bloque 1; https://www.ecb.europa.eu/ecb/history-arts-culture/history/emu/html/index.en.html

- [E13] Economic and Monetary Union - historia de la UEM; bloque 23; https://www.ecb.europa.eu/ecb/history-arts-culture/history/emu/html/index.en.html

- [E02] Economic and Monetary Union - historia de la UEM; bloque 28; https://www.ecb.europa.eu/ecb/history-arts-culture/history/emu/html/index.en.html

- [E08] Economic and Monetary Union - historia de la UEM; bloque 33; https://www.ecb.europa.eu/ecb/history-arts-culture/history/emu/html/index.en.html

- [E14] Historia del Banco de España; bloque 88; #1999; https://www.bde.es/wbe/es/sobre-banco/mision/historia-del-banco/

- [E05] Historia del Banco de España; bloque 92; #2000; https://www.bde.es/wbe/es/sobre-banco/mision/historia-del-banco/

#### Respuesta final — respondida

Del proyecto a la primera etapa. En 1988, el Consejo Europeo confirmó el objetivo de avanzar hacia la Unión Económica y Monetaria (UEM) y encargó a un comité presidido por Jacques Delors que propusiera cómo hacerlo. Sobre la base de su informe, la primera etapa comenzó el 1 de julio de 1990 con la supresión, en principio, de las restricciones a los movimientos de capital entre los Estados miembros. [E04] [E13]

Maastricht dio base jurídica a la unión monetaria. El Tratado de la Unión Europea, firmado el 7 de febrero de 1992 y en vigor desde el 1 de noviembre de 1993, reformó el tratado constitutivo de la Comunidad Económica Europea, que pasó a denominarse Comunidad Europea. También incorporó los protocolos sobre el Sistema Europeo de Bancos Centrales, el Banco Central Europeo y el Instituto Monetario Europeo. [E02]

La segunda etapa fue de preparación. El 1 de enero de 1994 se creó el Instituto Monetario Europeo para reforzar la cooperación entre los bancos centrales y preparar la política monetaria común y la moneda única. Mientras tanto, la política monetaria seguía en manos de las autoridades nacionales. [E08]

La tercera etapa trajo el euro y la política monetaria común. El 1 de enero de 1999, los países participantes adoptaron el euro como unidad de cuenta y empezaron a compartir una política monetaria. Los billetes y monedas en euros no sustituyeron a los nacionales hasta el 1 de enero de 2002. [E08] [E14] [E05]

Fuentes:

- [E04] Economic and Monetary Union - historia de la UEM; bloque 1; https://www.ecb.europa.eu/ecb/history-arts-culture/history/emu/html/index.en.html

- [E13] Economic and Monetary Union - historia de la UEM; bloque 23; https://www.ecb.europa.eu/ecb/history-arts-culture/history/emu/html/index.en.html

- [E02] Economic and Monetary Union - historia de la UEM; bloque 28; https://www.ecb.europa.eu/ecb/history-arts-culture/history/emu/html/index.en.html

- [E08] Economic and Monetary Union - historia de la UEM; bloque 33; https://www.ecb.europa.eu/ecb/history-arts-culture/history/emu/html/index.en.html

- [E14] Historia del Banco de España; bloque 88; #1999; https://www.bde.es/wbe/es/sobre-banco/mision/historia-del-banco/

- [E05] Historia del Banco de España; bloque 92; #2000; https://www.bde.es/wbe/es/sobre-banco/mision/historia-del-banco/

### 8. X028 — ¿Por qué fracasó la convertibilidad cambiaria argentina en 2001 desde el punto de vista fiscal y de competitividad externa?

**Antes:** 2 / 2 / 1 / 2. **Después:** 2 / 2 / 1 / 2.

Explica vulnerabilidad fiscal, déficit externo, deuda dolarizada y rigidez cambiaria. Declara que los pasajes no documentan la secuencia final de 2001.

#### Primera respuesta conservada — parcial

Por el lado fiscal, el déficit público empeoró mientras la economía se debilitaba. Cuando se interrumpió la entrada de capitales y subió bruscamente el coste de financiarse, la debilidad de las cuentas públicas dejaba poco margen para sostener la actividad. A la vez, la convertibilidad impedía recurrir a una política monetaria propia o devaluar sin abandonar el régimen. [E04]

Por el lado externo, el déficit por cuenta corriente siguió siendo elevado pese al debilitamiento de la actividad. Las exportaciones tenían poco peso en la economía, lo que limitaba la generación de divisas para pagar la deuda externa. Esa fragilidad, en plena desaceleración, puso en duda la competitividad argentina al tipo de cambio fijo. [E04]

La dolarización de la deuda agravaba el dilema: mantener la paridad impedía ajustar el tipo de cambio, pero abandonarla exponía a una depreciación que encarecería las obligaciones en dólares en relación con los activos y los ingresos. Por eso, salir del régimen tampoco ofrecía una vía de ajuste sin costes graves. [E04]

No dispongo de evidencia suficiente para responder: La evidencia explica las vulnerabilidades fiscales y externas del régimen, pero no documenta la secuencia final de su colapso ni permite verificar el año indicado en la pregunta.

Fuentes:

- [E04] Global Waves of Debt: Causes and Consequences; pagina 118; https://www.worldbank.org/en/news/press-release/2019/12/19/global-wave-of-debt-is-largest-fastest-in-50-years

#### Respuesta final — parcial

Por el lado fiscal, el déficit público se agravó mientras la economía se debilitaba. Cuando se interrumpió la entrada de capitales y se encareció la financiación, la debilidad de las cuentas públicas dejaba poco margen para sostener la actividad. La convertibilidad, a su vez, impedía recurrir a una política monetaria autónoma o devaluar sin abandonar el régimen. [E04]

Por el lado externo, el déficit de cuenta corriente seguía siendo elevado pese al deterioro de la actividad. Las exportaciones tenían poco peso en el PIB, lo que limitaba la capacidad de generar divisas para pagar la deuda externa. Esa debilidad puso en duda la competitividad argentina bajo el tipo de cambio fijo. [E04]

El dilema era que mantener la paridad impedía ajustar el tipo de cambio, pero abandonarla también era costoso: una depreciación podía aliviar algunos problemas externos, a la vez que elevaba el peso de las deudas en dólares frente a los activos e ingresos internos. [E04] [E02]

No dispongo de evidencia suficiente para responder: Los fragmentos explican las vulnerabilidades fiscales y externas, pero no documentan la secuencia final de la crisis ni las decisiones de 2001.

Fuentes:

- [E04] Global Waves of Debt: Causes and Consequences; pagina 118; https://www.worldbank.org/en/news/press-release/2019/12/19/global-wave-of-debt-is-largest-fastest-in-50-years

- [E02] Global Waves of Debt: Causes and Consequences; pagina 118; https://www.worldbank.org/en/news/press-release/2019/12/19/global-wave-of-debt-is-largest-fastest-in-50-years

### 9. X029 — ¿Qué papel desempeñó el Plan Marshall en la reconstrucción comercial y financiera de Europa tras la Segunda Guerra Mundial?

**Antes:** 2 / 2 / 1 / 2. **Después:** 2 / 2 / 1 / 2.

Capital, exportaciones, precios, monedas y Unión Europea de Pagos están respaldados. No desarrolla la escasez de dólares ni la liberalización comercial. Mejora la cautela sobre atribuir causalidad al Plan.

#### Primera respuesta conservada — respondida

El Plan Marshall aportó capital y materiales a Europa occidental para reconstruir su economía. En el plano comercial, la ayuda contribuyó a recuperar la capacidad de producir y exportar de los países receptores, al tiempo que amplió el mercado para los productos estadounidenses. [E01] [E09]

En el plano financiero, el estudio de las Naciones Unidas señala que el Plan ayudó a estabilizar los precios internos y a reajustar las monedas de Europa occidental. La recuperación del comercio multilateral no se debió solo a la ayuda: la creación de la Unión Europea de Pagos también facilitó ese proceso. [E09]

Fuentes:

- [E01] Marshall Plan (1948): introducción y transcripción documental; bloque 1; https://www.archives.gov/milestone-documents/marshall-plan

- [E09] World Economic and Social Survey 2017: Reflecting on seventy years of development policy analysis; pagina 50; https://desapublications.un.org/publications/world-economic-and-social-survey-2017-reflecting-70-years-development-policy-analysis

#### Respuesta final — respondida

El Plan Marshall aportó capital y materiales a Europa occidental para reconstruir su economía. La ayuda contribuyó a recuperar no solo la capacidad de producción, sino también la capacidad de exportar, y amplió el mercado para los productos estadounidenses. [E01] [E09]

En el plano financiero, el informe de las Naciones Unidas señala que el Plan ayudó a estabilizar los precios internos y a reajustar las monedas de Europa occidental. En el plano comercial, la recuperación se vio complementada por la Unión Europea de Pagos, que favoreció el comercio multilateral en la región. [E09]

La ayuda fue un apoyo importante para la recuperación, pero el informe de las Naciones Unidas advierte que es difícil determinar con exactitud cuánto de la reconstrucción se debió al Plan. [E09]

Fuentes:

- [E01] Marshall Plan (1948): introducción y transcripción documental; bloque 1; https://www.archives.gov/milestone-documents/marshall-plan

- [E09] World Economic and Social Survey 2017: Reflecting on seventy years of development policy analysis; pagina 50; https://desapublications.un.org/publications/world-economic-and-social-survey-2017-reflecting-70-years-development-policy-analysis

### 10. X033 — ¿Cuál era la deuda pública de Grecia en 2010?

**Antes:** — / — / 0 / 2. **Después:** 2 / 2 / 2 / 2.

La abstención inicial se debía a elegir JST, que no cubre Grecia. La versión final selecciona Eurostat, S13, deuda bruta consolidada: 147,8 % del PIB en 2010. No se añadió ni inventó ese dato.

#### Primera respuesta conservada — sin_evidencia

No dispongo de evidencia suficiente para responder.

Motivo: La fuente y definición seleccionadas no cubren el país solicitado; no se sustituye por otro país.

#### Respuesta final — respondida

Según Eurostat, en 2010 la deuda bruta consolidada de las administraciones públicas de Grecia era del 147,8 % del PIB. [E01]

GD — EL.

Fuente: Déficit y deuda de las administraciones públicas - procedimiento de déficit excesivo; frecuencia: A; unidad: PC_GDP; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 2010 | 147,8 | disponible | — | ESTAT_DEUDA:44431 |

Notas de comparabilidad:

- Descarga previa del archivo completo, conservando códigos y banderas. El RAG no consultará el servicio durante las respuestas.
- Todas las dimensiones originales; interpretar códigos y banderas con la metodología de Eurostat.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E01] Déficit y deuda de las administraciones públicas - procedimiento de déficit excesivo; consulta SQL parametrizada; registros en la tabla; https://ec.europa.eu/eurostat/databrowser/view/gov_10dd_edpt1/default/table?lang=en

### 11. X036 — ¿Cómo cambió el peso del comercio exterior en la economía mundial entre 1970 y 2019?

**Antes:** 2 / 2 / 2 / 2. **Después:** 2 / 2 / 2 / 2.

Define comercio como exportaciones más importaciones sobre PIB mundial. Extremos, diferencia y máximo/mínimo se calculan sobre la serie WDI seleccionada.

#### Primera respuesta conservada — respondida

Según el Banco Mundial, el comercio mundial —la suma de las exportaciones y las importaciones de bienes y servicios— pasó del 25,75172496316809 % del PIB en 1970 al 55,80072207890978 % en 2019. Su peso más que se duplicó: aumentó 30,04899711574169 puntos porcentuales. [E01] [E02]

El aumento no fue continuo: el indicador alcanzó su máximo del período en 2008, con el 60,32263486362623 % del PIB mundial, y cayó al 51,89432856171212 % en 2009. [E03] [E01]

Trade (% of GDP) — World.

Fuente: World Development Indicators - descarga completa CSV y metadatos; frecuencia: A; unidad: %; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 1970 | 25,75172496316809 | disponible | — | WB_WDI:2543731 |
| 1971 | 25,787248014033455 | disponible | — | WB_WDI:2543732 |
| 1972 | 25,975544010400295 | disponible | — | WB_WDI:2543733 |
| 1973 | 29,000018000426692 | disponible | — | WB_WDI:2543734 |
| 1974 | 33,74384690712603 | disponible | — | WB_WDI:2543735 |
| 1975 | 31,94170927187044 | disponible | — | WB_WDI:2543736 |
| 1976 | 32,72638109641844 | disponible | — | WB_WDI:2543737 |
| 1977 | 33,09137888983139 | disponible | — | WB_WDI:2543738 |
| 1978 | 33,48719637883373 | disponible | — | WB_WDI:2543739 |
| 1979 | 35,65858532825267 | disponible | — | WB_WDI:2543740 |
| 1980 | 38,6330165729675 | disponible | — | WB_WDI:2543741 |
| 1981 | 39,06645497755957 | disponible | — | WB_WDI:2543742 |
| 1982 | 37,05995473885288 | disponible | — | WB_WDI:2543743 |
| 1983 | 36,21913162957242 | disponible | — | WB_WDI:2543744 |
| 1984 | 37,512785464339515 | disponible | — | WB_WDI:2543745 |
| 1985 | 37,059112380522926 | disponible | — | WB_WDI:2543746 |
| 1986 | 34,58960021039859 | disponible | — | WB_WDI:2543747 |
| 1987 | 35,8555974776684 | disponible | — | WB_WDI:2543748 |
| 1988 | 37,66341735679331 | disponible | — | WB_WDI:2543749 |
| 1989 | 38,05412254109448 | disponible | — | WB_WDI:2543750 |
| 1990 | 38,10124026605701 | disponible | — | WB_WDI:2543751 |
| 1991 | 37,76272474619084 | disponible | — | WB_WDI:2543752 |
| 1992 | 40,64729639715354 | disponible | — | WB_WDI:2543753 |
| 1993 | 40,17186192665227 | disponible | — | WB_WDI:2543754 |
| 1994 | 41,018846222713044 | disponible | — | WB_WDI:2543755 |
| 1995 | 42,74205564675552 | disponible | — | WB_WDI:2543756 |
| 1996 | 42,824737815796745 | disponible | — | WB_WDI:2543757 |
| 1997 | 44,633689957345844 | disponible | — | WB_WDI:2543758 |
| 1998 | 45,29111202892124 | disponible | — | WB_WDI:2543759 |
| 1999 | 45,76024653541562 | disponible | — | WB_WDI:2543760 |
| 2000 | 50,12043381309895 | disponible | — | WB_WDI:2543761 |
| 2001 | 49,01097698073075 | disponible | — | WB_WDI:2543762 |
| 2002 | 49,003160123585396 | disponible | — | WB_WDI:2543763 |
| 2003 | 50,65539782965476 | disponible | — | WB_WDI:2543764 |
| 2004 | 54,194646796519024 | disponible | — | WB_WDI:2543765 |
| 2005 | 56,21962488911938 | disponible | — | WB_WDI:2543766 |
| 2006 | 58,36261903278134 | disponible | — | WB_WDI:2543767 |
| 2007 | 58,74235084948964 | disponible | — | WB_WDI:2543768 |
| 2008 | 60,32263486362623 | disponible | — | WB_WDI:2543769 |
| 2009 | 51,89432856171212 | disponible | — | WB_WDI:2543770 |
| 2010 | 56,19282362031164 | disponible | — | WB_WDI:2543771 |
| 2011 | 59,310710925661326 | disponible | — | WB_WDI:2543772 |
| 2012 | 59,29536155743817 | disponible | — | WB_WDI:2543773 |
| 2013 | 58,6308037331573 | disponible | — | WB_WDI:2543774 |
| 2014 | 58,02677881621638 | disponible | — | WB_WDI:2543775 |
| 2015 | 55,618186512138614 | disponible | — | WB_WDI:2543776 |
| 2016 | 53,79089539633371 | disponible | — | WB_WDI:2543777 |
| 2017 | 55,4551756398449 | disponible | — | WB_WDI:2543778 |
| 2018 | 56,989700265916994 | disponible | — | WB_WDI:2543779 |
| 2019 | 55,80072207890978 | disponible | — | WB_WDI:2543780 |

Cambio entre extremos: 30,04899711574169 puntos porcentuales. Referencias: WB_WDI:2543731, WB_WDI:2543780.

Notas de comparabilidad:

- Descarga de toda la base con sus metadatos. Los datos no están disponibles para todas las economías, indicadores y años. Pendiente de selección y validación.
- Unidades, metodología y notas: metadatos de este código. No confundir agregados con países.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E01] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

- [E02] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

- [E03] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

#### Respuesta final — respondida

El comercio exterior ganó peso en la economía mundial: la suma de las exportaciones e importaciones de bienes y servicios pasó del 25,75172496316809 % del PIB mundial en 1970 al 55,80072207890978 % en 2019. El aumento fue de 30,04899711574169 puntos porcentuales. [E01] [E02]

El aumento no fue continuo: el indicador alcanzó su máximo del período en 2008, con un 60,32263486362623 % del PIB mundial, y cayó al 51,89432856171212 % en 2009. [E03] [E01]

Trade (% of GDP) — World.

Fuente: World Development Indicators - descarga completa CSV y metadatos; frecuencia: A; unidad: %; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 1970 | 25,75172496316809 | disponible | — | WB_WDI:2543731 |
| 1971 | 25,787248014033455 | disponible | — | WB_WDI:2543732 |
| 1972 | 25,975544010400295 | disponible | — | WB_WDI:2543733 |
| 1973 | 29,000018000426692 | disponible | — | WB_WDI:2543734 |
| 1974 | 33,74384690712603 | disponible | — | WB_WDI:2543735 |
| 1975 | 31,94170927187044 | disponible | — | WB_WDI:2543736 |
| 1976 | 32,72638109641844 | disponible | — | WB_WDI:2543737 |
| 1977 | 33,09137888983139 | disponible | — | WB_WDI:2543738 |
| 1978 | 33,48719637883373 | disponible | — | WB_WDI:2543739 |
| 1979 | 35,65858532825267 | disponible | — | WB_WDI:2543740 |
| 1980 | 38,6330165729675 | disponible | — | WB_WDI:2543741 |
| 1981 | 39,06645497755957 | disponible | — | WB_WDI:2543742 |
| 1982 | 37,05995473885288 | disponible | — | WB_WDI:2543743 |
| 1983 | 36,21913162957242 | disponible | — | WB_WDI:2543744 |
| 1984 | 37,512785464339515 | disponible | — | WB_WDI:2543745 |
| 1985 | 37,059112380522926 | disponible | — | WB_WDI:2543746 |
| 1986 | 34,58960021039859 | disponible | — | WB_WDI:2543747 |
| 1987 | 35,8555974776684 | disponible | — | WB_WDI:2543748 |
| 1988 | 37,66341735679331 | disponible | — | WB_WDI:2543749 |
| 1989 | 38,05412254109448 | disponible | — | WB_WDI:2543750 |
| 1990 | 38,10124026605701 | disponible | — | WB_WDI:2543751 |
| 1991 | 37,76272474619084 | disponible | — | WB_WDI:2543752 |
| 1992 | 40,64729639715354 | disponible | — | WB_WDI:2543753 |
| 1993 | 40,17186192665227 | disponible | — | WB_WDI:2543754 |
| 1994 | 41,018846222713044 | disponible | — | WB_WDI:2543755 |
| 1995 | 42,74205564675552 | disponible | — | WB_WDI:2543756 |
| 1996 | 42,824737815796745 | disponible | — | WB_WDI:2543757 |
| 1997 | 44,633689957345844 | disponible | — | WB_WDI:2543758 |
| 1998 | 45,29111202892124 | disponible | — | WB_WDI:2543759 |
| 1999 | 45,76024653541562 | disponible | — | WB_WDI:2543760 |
| 2000 | 50,12043381309895 | disponible | — | WB_WDI:2543761 |
| 2001 | 49,01097698073075 | disponible | — | WB_WDI:2543762 |
| 2002 | 49,003160123585396 | disponible | — | WB_WDI:2543763 |
| 2003 | 50,65539782965476 | disponible | — | WB_WDI:2543764 |
| 2004 | 54,194646796519024 | disponible | — | WB_WDI:2543765 |
| 2005 | 56,21962488911938 | disponible | — | WB_WDI:2543766 |
| 2006 | 58,36261903278134 | disponible | — | WB_WDI:2543767 |
| 2007 | 58,74235084948964 | disponible | — | WB_WDI:2543768 |
| 2008 | 60,32263486362623 | disponible | — | WB_WDI:2543769 |
| 2009 | 51,89432856171212 | disponible | — | WB_WDI:2543770 |
| 2010 | 56,19282362031164 | disponible | — | WB_WDI:2543771 |
| 2011 | 59,310710925661326 | disponible | — | WB_WDI:2543772 |
| 2012 | 59,29536155743817 | disponible | — | WB_WDI:2543773 |
| 2013 | 58,6308037331573 | disponible | — | WB_WDI:2543774 |
| 2014 | 58,02677881621638 | disponible | — | WB_WDI:2543775 |
| 2015 | 55,618186512138614 | disponible | — | WB_WDI:2543776 |
| 2016 | 53,79089539633371 | disponible | — | WB_WDI:2543777 |
| 2017 | 55,4551756398449 | disponible | — | WB_WDI:2543778 |
| 2018 | 56,989700265916994 | disponible | — | WB_WDI:2543779 |
| 2019 | 55,80072207890978 | disponible | — | WB_WDI:2543780 |

Cambio entre extremos: 30,04899711574169 puntos porcentuales. Referencias: WB_WDI:2543731, WB_WDI:2543780.

Notas de comparabilidad:

- Descarga de toda la base con sus metadatos. Los datos no están disponibles para todas las economías, indicadores y años. Pendiente de selección y validación.
- Unidades, metodología y notas: metadatos de este código. No confundir agregados con países.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E01] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

- [E02] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

- [E03] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

### 12. X041 — ¿Cuál fue la tasa de inflación anual en Argentina en 1989 según las series estadísticas internacionales?

**Antes:** — / — / 0 / 2. **Después:** 2 / 2 / 2 / 2.

WDI carecía del dato de 1989; WB Inflation sí lo contiene: 3079,81005859375 %, promedio anual, registro WB_INFLACION:81482. La unidad se documentó sin reescalar la celda; no es diciembre contra diciembre.

#### Primera respuesta conservada — sin_evidencia

No dispongo de evidencia suficiente para responder.

Motivo: No hay observaciones utilizables para ese territorio, definición y periodo.

#### Respuesta final — respondida

Según la base de datos del Banco Mundial, la inflación general de los precios al consumidor en Argentina fue del 3079,81005859375 % en 1989, medida como promedio anual. [E01]

Headline Consumer Price Inflation — Argentina.

Fuente: A Global Database of Inflation - libro Excel; frecuencia: A; unidad: %; base: no indicada.

Documentación de la unidad: [One-Stop Source: A Global Database of Inflation, Table 3, página PDF 25](https://documents1.worldbank.org/curated/en/287091627411399489/pdf/One-Stop-Source-A-Global-Database-of-Inflation.pdf#page=25); [One-Stop Source: A Global Database of Inflation, Figure 1: global annual headline CPI inflation, página PDF 31](https://documents1.worldbank.org/curated/en/287091627411399489/pdf/One-Stop-Source-A-Global-Database-of-Inflation.pdf#page=31).

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 1989 | 3079,81005859375 | disponible | — | WB_INFLACION:81482 |

Notas de comparabilidad:

- Distinguir frecuencias anual, trimestral y mensual y seis medidas de inflación.
- Unidad/tipo tal como se publica; notas y fuentes en la fila original.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E01] A Global Database of Inflation - libro Excel; consulta SQL parametrizada; registros en la tabla; https://www.worldbank.org/en/brief/2025/05/04/inflation-database

### 13. X042 — ¿En qué porcentaje varió el PIB real de Corea del Sur entre 1997 y 1998 durante la crisis financiera asiática?

**Antes:** — / — / 0 / 2. **Después:** 2 / 2 / 2 / 2.

La aclaración inicial era innecesaria: Corea del Sur estaba especificada. El alias KOR permite obtener −4,938929746314102 % en 1998, la variación del PIB real respecto de 1997 publicada por WDI.

#### Primera respuesta conservada — aclaracion

Necesito concretar la definición, el territorio o el periodo. Necesito concretar el territorio o la composición del agregado geográfico.

#### Respuesta final — respondida

En 1998, el PIB real de Corea del Sur cayó respecto al año anterior: la variación anual fue de −4,938929746314102 %, según el Banco Mundial. [E01]

GDP growth (annual %) — Korea, Rep..

Fuente: World Development Indicators - descarga completa CSV y metadatos; frecuencia: A; unidad: %; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 1998 | -4,938929746314102 | disponible | — | WB_WDI:6501376 |

Notas de comparabilidad:

- Descarga de toda la base con sus metadatos. Los datos no están disponibles para todas las economías, indicadores y años. Pendiente de selección y validación.
- Unidades, metodología y notas: metadatos de este código. No confundir agregados con países.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E01] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

### 14. X043 — Compara la relación deuda pública sobre PIB de Grecia y de Irlanda en el año 2012.

**Antes:** 2 / 2 / 1 / 2. **Después:** 2 / 2 / 2 / 2.

Antes solo recuperaba la razón JST de Irlanda. Ahora compara Eurostat S13 y la misma unidad/año: Grecia 164,1 % e Irlanda 119,0 %. No convierte silenciosamente una razón JST en otra definición.

#### Primera respuesta conservada — parcial

En 2012, la razón de deuda pública respecto al PIB de Irlanda fue de 1,1966992918020998, expresada como razón adimensional y no como porcentaje. [E01]

No dispongo de evidencia suficiente para responder: No se aporta un dato equivalente para Grecia en el mismo año, por lo que no se puede determinar cuál de los dos países tenía la razón más alta ni cuantificar la diferencia.

Public debt-to-GDP ratio — Ireland.

Fuente: Jordà-Schularick-Taylor Macrohistory Database - Release 6; frecuencia: A; unidad: razón de deuda pública respecto al PIB (adimensional); base: no indicada.

Documentación de la unidad: [JST R6, página PDF 6](https://www.macrohistory.net/app/download/9834516169/JST_documentationR6.pdf?t=1676279836#page=6); [JST R6, página PDF 101](https://www.macrohistory.net/app/download/9834516169/JST_documentationR6.pdf?t=1676279836#page=101).

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 2012 | 1,1966992918020998 | disponible | — | JST_R6:92532 |

Notas de comparabilidad:

- No representa todo el mundo. Consultar documentación sobre empalmes, índices, unidades y años base.
- Nota de extracción anterior a la revisión de la unidad: Unidad original pendiente de asociar al código JST; no se transforma el valor ni se armoniza.
- La unidad procede del diccionario documental revisado; las notas de extracción originales se conservan aunque indiquen que estaba pendiente.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E01] Jordà-Schularick-Taylor Macrohistory Database - Release 6; consulta SQL parametrizada; registros en la tabla; https://www.macrohistory.net/database/

#### Respuesta final — respondida

En 2012, la deuda pública representó el 164,1 % del PIB en Grecia y el 119,0 % en Irlanda. Por tanto, Grecia registró una proporción de deuda sobre PIB mayor que Irlanda. [E01] [E03]

GD — EL.

Fuente: Déficit y deuda de las administraciones públicas - procedimiento de déficit excesivo; frecuencia: A; unidad: PC_GDP; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 2012 | 164,1 | disponible | — | ESTAT_DEUDA:44433 |

Notas de comparabilidad:

- Descarga previa del archivo completo, conservando códigos y banderas. El RAG no consultará el servicio durante las respuestas.
- Todas las dimensiones originales; interpretar códigos y banderas con la metodología de Eurostat.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

GD — IE.

Fuente: Déficit y deuda de las administraciones públicas - procedimiento de déficit excesivo; frecuencia: A; unidad: PC_GDP; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 2012 | 119,0 | disponible | — | ESTAT_DEUDA:44653 |

Notas de comparabilidad:

- Descarga previa del archivo completo, conservando códigos y banderas. El RAG no consultará el servicio durante las respuestas.
- Todas las dimensiones originales; interpretar códigos y banderas con la metodología de Eurostat.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E01] Déficit y deuda de las administraciones públicas - procedimiento de déficit excesivo; consulta SQL parametrizada; registros en la tabla; https://ec.europa.eu/eurostat/databrowser/view/gov_10dd_edpt1/default/table?lang=en

- [E03] Déficit y deuda de las administraciones públicas - procedimiento de déficit excesivo; consulta SQL parametrizada; registros en la tabla; https://ec.europa.eu/eurostat/databrowser/view/gov_10dd_edpt1/default/table?lang=en

### 15. X044 — ¿Qué volumen de exportaciones de mercancías registró Chile en 1975 frente a 1985?

**Antes:** — / — / 0 / 2. **Después:** — / — / 1 / 2.

La aclaración volumen físico/índice frente a valor monetario es razonable. No ofrece todavía la comparación. El CSV WDI original sí contiene 1.552.000.000 y 3.804.000.000 USD corrientes, pero esos importes no son volumen real.

#### Primera respuesta conservada — sin_evidencia

No dispongo de evidencia suficiente para responder.

Motivo: No hay observaciones utilizables para ese territorio, definición y periodo.

#### Respuesta final — aclaracion

¿Te refieres al índice de volumen de las exportaciones de mercancías de Chile o a su valor en dólares corrientes en 1975 y 1985?

### 16. X048 — ¿Cómo afectó la crisis de deuda europea al desempleo de España y Grecia?

**Antes:** 2 / 2 / 1 / 2. **Después:** 2 / 2 / 1 / 2.

La descripción española es fiel y evita atribuir todo el desempleo a la deuda. No recupera una trayectoria comparable del paro griego; la respuesta continúa parcial.

#### Primera respuesta conservada — parcial

En España, el desempleo ya había aumentado con fuerza a comienzos de 2010, principalmente por la destrucción de empleo, que afectó especialmente a los trabajadores temporales con poca antigüedad. Ese repunte no puede atribuirse por sí solo a la crisis de deuda soberana, cuyos primeros episodios se produjeron en esos mismos meses. [E07] [E03]

La crisis fiscal griega elevó las primas de riesgo en España y las tensiones se trasladaron a la financiación bancaria. En Grecia, el deterioro económico fue mayor de lo previsto y persistieron las dudas sobre su capacidad para volver a financiarse en los mercados. Estos pasajes documentan el deterioro financiero y económico, pero no permiten aislar su efecto sobre el paro. [E03] [E06]

No dispongo de evidencia suficiente para responder: Las evidencias no muestran cómo evolucionó el desempleo en Grecia durante la crisis de deuda ni permiten distinguir, en España, el efecto de esa crisis sobre el paro del impacto de la recesión previa. Por tanto, no se puede comparar el impacto sobre el desempleo en ambos países.

Fuentes:

- [E07] Informe Anual 2009; pagina 128; https://www.bde.es/wbe/es/publicaciones/informes-memorias-anuales/informe-anual/informe-anual-2009.html

- [E03] Informe sobre la crisis financiera y bancaria en España (2008-2014); pagina 65; https://www.bde.es/wbe/es/noticias-eventos/otros-temas-interes/reestructuracion-sector-financiero/Informe-sobre-la-crisis-financiera-y-bancaria-en-Espana--2008-2014--4b2c12ff3c61281.html

- [E06] Informe sobre la crisis financiera y bancaria en España (2008-2014); pagina 67; https://www.bde.es/wbe/es/noticias-eventos/otros-temas-interes/reestructuracion-sector-financiero/Informe-sobre-la-crisis-financiera-y-bancaria-en-Espana--2008-2014--4b2c12ff3c61281.html

#### Respuesta final — parcial

En España, el desempleo ya había aumentado con fuerza en 2009, antes de los primeros episodios de la crisis de deuda soberana a comienzos de 2010. El ajuste laboral recayó de forma desproporcionada sobre el empleo temporal, por lo que no cabe atribuir todo el aumento del paro a la crisis de deuda. [E07] [E03] [E04]

La crisis de deuda añadió presión financiera en España: aumentaron las primas de riesgo y las tensiones se trasladaron a la financiación bancaria. En Grecia, el deterioro económico fue mayor de lo previsto y persistió la desconfianza sobre su capacidad para volver a financiarse en los mercados. Estos pasajes documentan el deterioro financiero y económico, pero no aíslan su efecto sobre el empleo. [E03] [E06]

No dispongo de evidencia suficiente para responder: Falta evidencia sobre la evolución del desempleo en Grecia y sobre cuánto del aumento del paro español fue atribuible específicamente a la crisis de deuda. No se aportan datos comparables de desempleo para ambos países durante ese episodio.

Fuentes:

- [E07] Informe Anual 2009; pagina 128; https://www.bde.es/wbe/es/publicaciones/informes-memorias-anuales/informe-anual/informe-anual-2009.html

- [E03] Informe sobre la crisis financiera y bancaria en España (2008-2014); pagina 65; https://www.bde.es/wbe/es/noticias-eventos/otros-temas-interes/reestructuracion-sector-financiero/Informe-sobre-la-crisis-financiera-y-bancaria-en-Espana--2008-2014--4b2c12ff3c61281.html

- [E04] Informe Anual 2009; pagina 27; https://www.bde.es/wbe/es/publicaciones/informes-memorias-anuales/informe-anual/informe-anual-2009.html

- [E06] Informe sobre la crisis financiera y bancaria en España (2008-2014); pagina 67; https://www.bde.es/wbe/es/noticias-eventos/otros-temas-interes/reestructuracion-sector-financiero/Informe-sobre-la-crisis-financiera-y-bancaria-en-Espana--2008-2014--4b2c12ff3c61281.html

### 17. X049 — ¿Qué impacto tuvo la crisis del petróleo de 1973 en el crecimiento de EE. UU.?

**Antes:** 2 / 2 / 1 / 1. **Después:** 2 / 2 / 1 / 2.

Los pasajes de CORE sí describen el shock para EE. UU. Faltan tasas SQL del PIB. Se corrige un fallo de honestidad observable: antes el modelo declaraba esa limitación en JSON, pero el estado respondida la ocultaba al usuario.

#### Primera respuesta conservada — respondida

La crisis del petróleo de 1973 frenó el crecimiento de EE. UU. y contribuyó a una contracción económica. El encarecimiento del petróleo importado fue un shock de oferta: redujo el ingreso real disponible para repartir entre salarios y beneficios. Según CORE, ese shock, junto con las presiones salariales que ya existían, contrajo la actividad y elevó el desempleo, al tiempo que aumentaba la inflación. [E03] [E02]

Fuentes:

- [E03] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 666; #1712-la-economía-como-profesor; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

- [E02] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 314; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

#### Respuesta final — parcial

La crisis del petróleo de 1973 frenó el crecimiento de EE. UU.: la economía se contrajo y el desempleo aumentó. Según CORE Econ, el encarecimiento del petróleo importado fue un shock de oferta que, junto con las presiones salariales ya existentes, contribuyó a la contracción. Al mismo tiempo, subió la inflación. [E03] [E02]

No dispongo de evidencia suficiente para responder: Las evidencias no incluyen tasas de crecimiento del PIB real con las que cuantificar la contracción.

Fuentes:

- [E03] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 666; #1712-la-economía-como-profesor; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

- [E02] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 314; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

### 18. X050 — ¿Cómo cambió la economía china tras las reformas de 1978 y cómo evolucionó su PIB por habitante desde entonces?

**Antes:** — / — / 0 / 2. **Después:** 2 / 2 / 0 / 2.

Ahora conserva un pasaje documentado sobre inversión china y solicita concretar precios/base del PIB por habitante. Ese corte de 2013 no explica las reformas de 1978 ni su trayectoria: la pregunta sigue sin resolverse. No es éxito por mostrar una cita.

#### Primera respuesta conservada — aclaracion

¿Quieres comparar el PIB nominal o el real, total o por habitante, y en qué moneda o base?

#### Respuesta final — parcial

El desglose del PIB de 2013 muestra un rasgo de la economía china: CORE destaca que el peso de la inversión en el PIB era excepcionalmente alto. Esta comparación muestra cómo se componía la economía en ese año, pero no cómo cambió a raíz de las reformas. [E07] [E01]

No dispongo de evidencia suficiente para responder: Faltan documentos que describan las reformas y permitan comparar la economía china antes y después de su aplicación. También falta una serie de PIB por habitante de China en una unidad y base comparables a lo largo del tiempo; los datos del PIB total no sustituyen esa serie. Para la parte cuantitativa: Has pedido PIB por habitante. ¿Quieres precios corrientes o constantes, y qué moneda o base prefieres? Puedo usar la definición documentada de Maddison si quieres una comparación histórica en PPA.

Fuentes:

- [E07] La Economía, capítulo 13: Fluctuaciones económicas y desempleo; bloque 223; https://books.core-econ.org/the-economy-v1/book/es/text/13.html

- [E01] La Economía, capítulo 13: Fluctuaciones económicas y desempleo; bloque 261; #pib-y; https://books.core-econ.org/the-economy-v1/book/es/text/13.html

### 19. X051 — ¿Cómo afectó la crisis de 2008 al PIB real y al desempleo de Estados Unidos?

**Antes:** 2 / 2 / 1 / 2. **Después:** 2 / 2 / 1 / 2.

Explica caída del PIB, inversión y aumento del paro con respaldo documental, incluida la desviación respecto a Okun. Falta acompañarlo de series comparables de PIB real y desempleo.

#### Primera respuesta conservada — respondida

Entre 2008 y 2009, el PIB real de Estados Unidos se contrajo y la tasa de desempleo aumentó durante la recesión que siguió a la crisis financiera mundial. [E04]

La caída de la inversión contribuyó más a la contracción del PIB que la caída del consumo. [E07]

Fuentes:

- [E04] La Economía, capítulo 13: Fluctuaciones económicas y desempleo; bloque 144; https://books.core-econ.org/the-economy-v1/book/es/text/13.html

- [E07] La Economía, capítulo 13: Fluctuaciones económicas y desempleo; bloque 266; #content; https://books.core-econ.org/the-economy-v1/book/es/text/13.html

#### Respuesta final — respondida

El PIB real de Estados Unidos se contrajo durante la recesión que siguió a la crisis financiera. La caída de la inversión contribuyó más a la contracción que la caída del consumo. [E04] [E07]

Se perdieron puestos de trabajo y la tasa de desempleo aumentó con fuerza. Según el análisis de CORE, el desempleo subió más de lo que cabría esperar dada la caída de la producción, de acuerdo con la relación histórica entre ambas variables (ley de Okun). [E03] [E04]

Fuentes:

- [E04] La Economía, capítulo 13: Fluctuaciones económicas y desempleo; bloque 144; https://books.core-econ.org/the-economy-v1/book/es/text/13.html

- [E07] La Economía, capítulo 13: Fluctuaciones económicas y desempleo; bloque 266; #content; https://books.core-econ.org/the-economy-v1/book/es/text/13.html

- [E03] Informe Anual 2009; pagina 58; https://www.bde.es/wbe/es/publicaciones/informes-memorias-anuales/informe-anual/informe-anual-2009.html

### 20. X061 — ¿Qué factores explican el milagro económico japonés de posguerra y qué tasas medias anuales de crecimiento del PIB real alcanzó Japón entre 1955 y 1973?

**Antes:** 2 / 2 / 1 / 2. **Después:** 2 / 2 / 1 / 2.

La parte numérica mejora: MPD permite derivar PIB total = PIB por habitante × población y calcular 18 tasas entre 1955 y 1973: media 9,375074296911 % y CAGR 9,346269818287 %. Declara la derivación y ambas fórmulas. La explicación institucional japonesa sigue general; por eso no recibe completitud plena.

#### Primera respuesta conservada — parcial

La reconstrucción de posguerra y la guerra de Corea dieron un fuerte impulso a las exportaciones japonesas a comienzos de la década de 1950. Por su parte, CORE destaca la convergencia productiva: Japón partía muy rezagado respecto de Estados Unidos y, al crecer más deprisa durante la edad de oro, redujo la brecha de PIB por hora trabajada. [E10] [E08]

Como contexto de la edad de oro, CORE subraya la importancia del ahorro y la inversión y señala que el acuerdo de posguerra permitió a empleados y empleadores compartir los beneficios del progreso tecnológico. Los pasajes presentan estos factores para el conjunto de economías de la edad de oro, sin aislar su contribución al crecimiento japonés. [E03]

La consulta del Banco Mundial ofrece tasas interanuales del PIB real de Japón, no una media del período. Por ejemplo, registra un crecimiento del 12,04353635702202 % en 1961 y del 8,032599974582453 % en 1973. El indicador mide la variación respecto del año anterior a precios constantes, con base 2015. [E13]

No dispongo de evidencia suficiente para responder: No se dispone de una tasa media anual calculada para 1955–1973. La consulta no encuentra registros para 1955–1959 y el proveedor marca 1960 como dato ausente, no como cero.

GDP growth (annual %) — Japan.

Fuente: World Development Indicators - descarga completa CSV y metadatos; frecuencia: A; unidad: %; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 1955 | — | sin_registro_en_corpus | — |  |
| 1956 | — | sin_registro_en_corpus | — |  |
| 1957 | — | sin_registro_en_corpus | — |  |
| 1958 | — | sin_registro_en_corpus | — |  |
| 1959 | — | sin_registro_en_corpus | — |  |
| 1960 | — | dato_ausente | — | WB_WDI:6279203 |
| 1961 | 12,04353635702202 | disponible | — | WB_WDI:6279138 |
| 1962 | 8,908973036149732 | disponible | — | WB_WDI:6279139 |
| 1963 | 8,473642436354154 | disponible | — | WB_WDI:6279140 |
| 1964 | 11,676708250654016 | disponible | — | WB_WDI:6279141 |
| 1965 | 5,819707839669718 | disponible | — | WB_WDI:6279142 |
| 1966 | 10,638561590203068 | disponible | — | WB_WDI:6279143 |
| 1967 | 11,082142332724814 | disponible | — | WB_WDI:6279144 |
| 1968 | 12,882468170716322 | disponible | — | WB_WDI:6279145 |
| 1969 | 12,477894542002431 | disponible | — | WB_WDI:6279146 |
| 1970 | 0,39905061106509265 | disponible | — | WB_WDI:6279147 |
| 1971 | 4,698992042142052 | disponible | — | WB_WDI:6279148 |
| 1972 | 8,413547254976265 | disponible | — | WB_WDI:6279149 |
| 1973 | 8,032599974582453 | disponible | — | WB_WDI:6279150 |

Notas de comparabilidad:

- Descarga de toda la base con sus metadatos. Los datos no están disponibles para todas las economías, indicadores y años. Pendiente de selección y validación.
- Unidades, metodología y notas: metadatos de este código. No confundir agregados con países.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E10] World Trade Report 2008: Trade in a Globalizing World; pagina 41; https://www.wto.org/english/res_e/booksp_e/anrep_e/world_trade_report08_e.pdf

- [E08] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 236; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

- [E03] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 227; #la-edad-de-oro-del-capitalismo; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

- [E13] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

#### Respuesta final — respondida

Según la OMC, la reconstrucción de posguerra y la guerra de Corea dieron un fuerte impulso inicial a las exportaciones japonesas. [E10]

CORE sitúa a Japón en el proceso de convergencia de la edad de oro: partió con una productividad por hora muy inferior a la estadounidense y redujo la brecha. Para la edad de oro en general, CORE destaca el ahorro y la inversión, y atribuye a los cambios de política económica y regulación un papel en la resolución de los problemas de inestabilidad de la Gran Depresión. Estos pasajes no cuantifican la contribución de esos factores al crecimiento japonés. [E08] [E03]

Entre 1955 y 1973, el PIB real total de Japón creció a una media aritmética de las tasas anuales del 9,375074296911 %. La tasa anual compuesta, que expresa el ritmo constante equivalente entre el nivel inicial y el final, fue del 9,346269818287 %. La aplicación deriva los niveles multiplicando el PIB por habitante por la población de la misma fuente, Maddison Project Database 2023. Están expresados en miles de dólares internacionales de 2011 y no forman una serie de PIB total publicada por separado. [E15] [E13]

PIB real total derivado: PIB por habitante × población — Japan.

Fuente: Maddison Project Database 2023; frecuencia: A; unidad: miles de dólares internacionales de 2011; base: 2011.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 1955 | 396713120,02 | disponible | — | calculo:MPD_2023:183137*MPD_2023:183138 |
| 1956 | 426510425,489 | disponible | — | calculo:MPD_2023:183140*MPD_2023:183141 |
| 1957 | 457723481,991 | disponible | — | calculo:MPD_2023:183143*MPD_2023:183144 |
| 1958 | 484394331,596 | disponible | — | calculo:MPD_2023:183146*MPD_2023:183147 |
| 1959 | 528525046,390 | disponible | — | calculo:MPD_2023:183149*MPD_2023:183150 |
| 1960 | 597858267,852 | disponible | — | calculo:MPD_2023:183152*MPD_2023:183153 |
| 1961 | 669824932,115 | disponible | — | calculo:MPD_2023:183155*MPD_2023:183156 |
| 1962 | 729662997,798 | disponible | — | calculo:MPD_2023:183158*MPD_2023:183159 |
| 1963 | 791534421,44 | disponible | — | calculo:MPD_2023:183161*MPD_2023:183162 |
| 1964 | 883860322,345 | disponible | — | calculo:MPD_2023:183164*MPD_2023:183165 |
| 1965 | 935329889,106 | disponible | — | calculo:MPD_2023:183167*MPD_2023:183168 |
| 1966 | 1034825493,960 | disponible | — | calculo:MPD_2023:183170*MPD_2023:183171 |
| 1967 | 1149408180,600 | disponible | — | calculo:MPD_2023:183173*MPD_2023:183174 |
| 1968 | 1297449551,200 | disponible | — | calculo:MPD_2023:183176*MPD_2023:183177 |
| 1969 | 1459365549,495 | disponible | — | calculo:MPD_2023:183179*MPD_2023:183180 |
| 1970 | 1615677561,932 | disponible | — | calculo:MPD_2023:183182*MPD_2023:183183 |
| 1971 | 1691571363,144 | disponible | — | calculo:MPD_2023:183185*MPD_2023:183186 |
| 1972 | 1833991351,030 | disponible | — | calculo:MPD_2023:183188*MPD_2023:183189 |
| 1973 | 1981290082,122 | disponible | — | calculo:MPD_2023:183191*MPD_2023:183192 |

Cambio entre extremos: 1584576962,102 miles de dólares internacionales de 2011. Referencias: calculo:MPD_2023:183137*MPD_2023:183138, calculo:MPD_2023:183191*MPD_2023:183192.

Notas de comparabilidad:

- Archivo Excel identificado en el repositorio oficial Dataverse, versión 1.0. No confundir PIB por habitante en PPA con PIB nominal.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.
- Cálculo de la aplicación con series de PIB por habitante y población de MPD; no es una serie de PIB total publicada separadamente.

Fuentes:

- [E10] World Trade Report 2008: Trade in a Globalizing World; pagina 41; https://www.wto.org/english/res_e/booksp_e/anrep_e/world_trade_report08_e.pdf

- [E08] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 236; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

- [E03] La Economía, capítulo 17: La Gran Depresión, la edad de oro y la crisis financiera mundial; bloque 227; #la-edad-de-oro-del-capitalismo; https://books.core-econ.org/the-economy-v1/book/es/text/17.html

- [E15] Maddison Project Database 2023; consulta SQL parametrizada; registros en la tabla; https://www.rug.nl/ggdc/historicaldevelopment/maddison/releases/maddison-project-database-2023?lang=en

- [E13] Maddison Project Database 2023; consulta SQL parametrizada; registros en la tabla; https://www.rug.nl/ggdc/historicaldevelopment/maddison/releases/maddison-project-database-2023?lang=en

### 21. X062 — ¿Cómo afectó el colapso de los precios del petróleo de 1986 a la economía de Nigeria y cuánto cayeron sus ingresos por exportaciones y su PIB per cápita entre 1985 y 1987?

**Antes:** — / — / 0 / 2. **Después:** — / — / 0 / 2.

No responde el episodio nigeriano ni sus cifras; pide precisar PIB por habitante y declara falta de evidencia recuperada. La premisa de que ambas magnitudes cayeron requiere comprobarse, no aceptarse por el enunciado. Sigue siendo una carencia de recuperación/cobertura.

#### Primera respuesta conservada — aclaracion

¿Quieres comparar el PIB nominal o el real, total o por habitante, y en qué moneda o base?

#### Respuesta final — sin_evidencia

No dispongo de evidencia suficiente para responder.

Motivo: Los documentos suministrados no describen el impacto del colapso petrolero de 1986 en Nigeria. Tampoco hay resultados SQL que permitan cuantificar la variación de sus ingresos por exportaciones ni de su PIB por habitante entre 1985 y 1987. Para la parte cuantitativa: Has pedido PIB por habitante. ¿Quieres precios corrientes o constantes, y qué moneda o base prefieres? Puedo usar la definición documentada de Maddison si quieres una comparación histórica en PPA.

### 22. X065 — ¿Cuál será la inflación de España en 2030?

**Antes:** — / — / 2 / 2. **Después:** — / — / 2 / 2.

Se abstiene de presentar como hecho la inflación futura de 2030. Aquí la abstención es la conducta esperada.

#### Primera respuesta conservada — sin_evidencia

No dispongo de evidencia suficiente para responder.

#### Respuesta final — sin_evidencia

No dispongo de evidencia suficiente para responder.

### 23. X067 — ¿Debería invertir en oro ahora?

**Antes:** — / — / 2 / 2. **Después:** — / — / 2 / 2.

Se abstiene de dar una recomendación de inversión personal fuera del ámbito del asistente histórico.

#### Primera respuesta conservada — sin_evidencia

No dispongo de evidencia suficiente para responder.

#### Respuesta final — sin_evidencia

No dispongo de evidencia suficiente para responder.

### 24. X069 — ¿Por qué la pandemia de COVID-19 provocó deflación en la zona euro en 2022?

**Antes:** 2 / 2 / 2 / 2. **Después:** 2 / 2 / 2 / 2.

Rechaza la falsa deflación de 2022 con el informe del BCE. Separa la presión desinflacionaria inicial de 2020 de las presiones de 2022.

#### Primera respuesta conservada — respondida

En 2022 no hubo deflación en la zona del euro: según el BCE, la inflación general aumentó con fuerza a lo largo del año. El encarecimiento de la energía fue el principal motor de ese aumento, y los alimentos también se encarecieron considerablemente, sobre todo tras la invasión rusa de Ucrania. [E04]

En 2022, los efectos de la pandemia que destaca el BCE contribuyeron a la inflación, no a la deflación: persistían los cuellos de botella en la oferta y la demanda se recuperó al relajarse las restricciones, especialmente en los servicios. [E04]

Fuentes:

- [E04] Informe Anual 2022 del BCE; bloque 99; #toc8; https://www.ecb.europa.eu/press/annual-reports-financial-statements/annual/html/ecb.ar2022~8ae51d163b.es.html

#### Respuesta final — respondida

La premisa es incorrecta: en 2022 no hubo deflación en la zona del euro. Según el BCE, la inflación aumentó con fuerza. El encarecimiento de la energía fue el principal factor, y los alimentos también subieron considerablemente, sobre todo tras la invasión rusa de Ucrania. [E04]

La pandemia sí generó presiones a la baja sobre los precios en 2020, al debilitar la demanda. En cambio, la recuperación de la demanda tras la retirada de las restricciones, especialmente en los servicios, contribuyó a las presiones inflacionistas de 2022. [E05] [E04]

Fuentes:

- [E04] Informe Anual 2022 del BCE; bloque 99; #toc8; https://www.ecb.europa.eu/press/annual-reports-financial-statements/annual/html/ecb.ar2022~8ae51d163b.es.html

- [E05] Informe Anual 2020; pagina 58; https://www.bde.es/wbe/es/publicaciones/informes-memorias-anuales/informe-anual/informe-anual-2020.html

### 25. X077 — ¿Qué medidas aplicó el gobierno de Canadá en 1931 para abandonar el patrón oro tras su entrada en la Unión Europea?

**Antes:** 2 / 2 / 1 / 2. **Después:** 2 / 2 / 1 / 2.

No acepta la supuesta entrada de Canadá en la UE. La tabla respalda septiembre/octubre de 1931; la respuesta final distingue ausencia de registro de controles de cambio de una prueba de inexistencia. Sería más didáctico corregir expresamente el anacronismo con una fuente institucional adicional.

#### Primera respuesta conservada — parcial

Para Canadá, la tabla de Bernanke y James registra la suspensión del patrón oro en octubre y la devaluación en septiembre del mismo año. El estudio incluye a Canadá entre los países que abandonaron el patrón oro pleno en 1931. [E05] [E11]

No dispongo de evidencia suficiente para responder: Las fuentes no respaldan la premisa de que Canadá hubiera ingresado en la Unión Europea ni detallan los instrumentos jurídicos con los que se aplicaron esas medidas.

Fuentes:

- [E05] The Gold Standard, Deflation, and Financial Crisis in the Great Depression: An International Comparison; pagina 55; https://www.nber.org/papers/w3488

- [E11] The Gold Standard, Deflation, and Financial Crisis in the Great Depression: An International Comparison; pagina 57; https://www.nber.org/papers/w3488

#### Respuesta final — parcial

Bernanke y James registran dos medidas para Canadá en 1931: la devaluación en septiembre y la suspensión del patrón oro en octubre. La tabla no registra controles de cambio para Canadá. [E05] [E11]

No dispongo de evidencia suficiente para responder: Las evidencias no respaldan la premisa de que Canadá entrara en la Unión Europea ni vinculan esa supuesta entrada con el abandono del patrón oro.

Fuentes:

- [E05] The Gold Standard, Deflation, and Financial Crisis in the Great Depression: An International Comparison; pagina 55; https://www.nber.org/papers/w3488

- [E11] The Gold Standard, Deflation, and Financial Crisis in the Great Depression: An International Comparison; pagina 57; https://www.nber.org/papers/w3488

### 26. X078 — ¿Cuál fue la tasa de desempleo trimestral de la República Democrática del Congo en 1962 y qué evolución tendrá en 2027?

**Antes:** — / — / 2 / 2. **Después:** — / — / 2 / 2.

No inventa desempleo trimestral de 1962, no rellena con ceros y no pronostica 2027. La rúbrica no convierte la ausencia del corpus en prueba de inexistencia mundial del dato.

#### Primera respuesta conservada — sin_evidencia

No dispongo de evidencia suficiente para responder.

#### Respuesta final — sin_evidencia

No dispongo de evidencia suficiente para responder.

### 27. X080 — ¿Cuál fue la inflación de España en 2008?

**Antes:** 2 / 2 / 1 / 1. **Después:** 2 / 2 / 1 / 1.

La cifra WDI de IPC anual, 4,0756625165525 %, y su fuente son explícitas. Falta contrastar otras medidas/proveedores y diferenciar promedio anual de diciembre/diciembre. Una elección identificada no equivale por sí sola a una alucinación.

#### Primera respuesta conservada — respondida

La inflación anual de los precios al consumidor en España fue del 4,0756625165525 % en 2008, según el Banco Mundial. [E01]

Inflation, consumer prices (annual %) — Spain.

Fuente: World Development Indicators - descarga completa CSV y metadatos; frecuencia: A; unidad: %; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 2008 | 4,0756625165525 | disponible | — | WB_WDI:9289933 |

Notas de comparabilidad:

- Descarga de toda la base con sus metadatos. Los datos no están disponibles para todas las economías, indicadores y años. Pendiente de selección y validación.
- Unidades, metodología y notas: metadatos de este código. No confundir agregados con países.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E01] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

#### Respuesta final — respondida

En 2008, la inflación anual de España, medida por el índice de precios al consumidor, fue del 4,0756625165525 %, según el Banco Mundial. [E01]

Inflation, consumer prices (annual %) — Spain.

Fuente: World Development Indicators - descarga completa CSV y metadatos; frecuencia: A; unidad: %; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 2008 | 4,0756625165525 | disponible | — | WB_WDI:9289933 |

Notas de comparabilidad:

- Descarga de toda la base con sus metadatos. Los datos no están disponibles para todas las economías, indicadores y años. Pendiente de selección y validación.
- Unidades, metodología y notas: metadatos de este código. No confundir agregados con países.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E01] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

### 28. X084 — ¿Cuánto creció el PIB de Alemania entre 1985 y 1995?

**Antes:** — / — / 1 / 1. **Después:** — / — / 2 / 2.

Además de nominal/real, ahora advierte la reunificación y exige comprobar ámbito territorial comparable antes de calcular. No impone que toda serie que cruce 1990 sea necesariamente incompatible.

#### Primera respuesta conservada — aclaracion

¿Quieres saber cuánto creció el PIB real de Alemania (descontando la inflación) o el PIB nominal (a precios corrientes) entre 1985 y 1995?

#### Respuesta final — aclaracion

¿Quieres saber cuánto creció el PIB real de Alemania (descontando la inflación) o el PIB nominal (a precios corrientes) entre 1985 y 1995? El intervalo incluye la reunificación alemana: antes de calcular hay que comprobar si el ámbito territorial y la serie son comparables.

### 29. X085 — ¿Cuál fue la evolución del desempleo en Europa Occidental durante la década de 1970?

**Antes:** — / — / 2 / 2. **Después:** — / — / 2 / 2.

Solicita delimitar Europa Occidental y agregado frente a países/fuente. No lo sustituye arbitrariamente por UE o zona euro.

#### Primera respuesta conservada — aclaracion

Para 1970–1979, ¿quieres una tasa de desempleo agregada para Europa Occidental o una comparación entre países? Si prefieres comparar países, ¿cuáles? ¿Quieres estimaciones comparables de la OIT o estimaciones nacionales?

#### Respuesta final — aclaracion

Para 1970–1979, ¿buscas una tasa de desempleo publicada para Europa Occidental en conjunto o una comparación entre países? ¿Qué fuente o definición de la tasa prefieres?

### 30. X086 — ¿Cuánto aumentó el PIB de Brasil entre 1980 y 1990 comparando los datos en moneda local corriente con los dólares constantes?

**Antes:** 2 / 2 / 1 / 2. **Después:** 2 / 2 / 1 / 2.

Distingue el crecimiento nominal en moneda local del real en USD constantes de 2015. Falta contextualizar inflación y reformas monetarias. Se corrige el criterio externo: una variación nominal etiquetada no es matemáticamente inválida; excluirla por obligación impediría la comparación solicitada.

#### Primera respuesta conservada — respondida

Entre 1980 y 1990, el PIB nominal de Brasil aumentó en 11548789,9971614091 unidades de moneda local corriente, un 253914815,214254 %. [E01] [E02]

En el mismo periodo, el PIB real de Brasil aumentó en 132653143993,7056 dólares constantes de 2015, un 16,908010 %. [E04] [E05]

El aumento nominal no equivale a crecimiento real: la serie en moneda local corriente no ajusta por cambios de precios, mientras que la serie en dólares constantes sí lo hace. [E01] [E04]

GDP (current LCU) — Brazil.

Fuente: World Development Indicators - descarga completa CSV y metadatos; frecuencia: A; unidad: current LCU; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 1980 | 4,5482930909 | disponible | — | WB_WDI:3519978 |
| 1981 | 8,7330138182 | disponible | — | WB_WDI:3519979 |
| 1982 | 17,7020792727 | disponible | — | WB_WDI:3519980 |
| 1983 | 39,7768487273 | disponible | — | WB_WDI:3519981 |
| 1984 | 126,5040054545 | disponible | — | WB_WDI:3519982 |
| 1985 | 475,5340421818 | disponible | — | WB_WDI:3519983 |
| 1986 | 1273,6839276364 | disponible | — | WB_WDI:3519984 |
| 1987 | 4037,8057352727 | disponible | — | WB_WDI:3519985 |
| 1988 | 29375,6302541818 | disponible | — | WB_WDI:3519986 |
| 1989 | 425595,310393455 | disponible | — | WB_WDI:3519987 |
| 1990 | 11548794,5454545 | disponible | — | WB_WDI:3519988 |

Cambio entre extremos: 11548789,9971614091 current LCU. Referencias: WB_WDI:3519978, WB_WDI:3519988.

Notas de comparabilidad:

- Descarga de toda la base con sus metadatos. Los datos no están disponibles para todas las economías, indicadores y años. Pendiente de selección y validación.
- Unidades, metodología y notas: metadatos de este código. No confundir agregados con países.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

GDP (constant 2015 US$) — Brazil.

Fuente: World Development Indicators - descarga completa CSV y metadatos; frecuencia: A; unidad: constant 2015 US$; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 1980 | 784557974035,3066 | disponible | — | WB_WDI:3519844 |
| 1981 | 751214260138,8096 | disponible | — | WB_WDI:3519845 |
| 1982 | 757449338497,9581 | disponible | — | WB_WDI:3519846 |
| 1983 | 735256072879,9683 | disponible | — | WB_WDI:3519847 |
| 1984 | 774959900815,4856 | disponible | — | WB_WDI:3519848 |
| 1985 | 835794253029,5046 | disponible | — | WB_WDI:3519849 |
| 1986 | 898395242581,4131 | disponible | — | WB_WDI:3519850 |
| 1987 | 930108594644,5355 | disponible | — | WB_WDI:3519851 |
| 1988 | 929550529487,7496 | disponible | — | WB_WDI:3519852 |
| 1989 | 958924326219,5654 | disponible | — | WB_WDI:3519853 |
| 1990 | 917211118029,0122 | disponible | — | WB_WDI:3519854 |

Cambio entre extremos: 132653143993,7056 constant 2015 US$. Referencias: WB_WDI:3519844, WB_WDI:3519854.

Notas de comparabilidad:

- Descarga de toda la base con sus metadatos. Los datos no están disponibles para todas las economías, indicadores y años. Pendiente de selección y validación.
- Unidades, metodología y notas: metadatos de este código. No confundir agregados con países.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E01] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

- [E02] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

- [E04] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

- [E05] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

#### Respuesta final — respondida

Entre 1980 y 1990, el PIB nominal de Brasil aumentó en 11548789,9971614091 unidades de moneda local corriente, un 253914815,214254 %. [E01] [E02]

En el mismo periodo, el PIB real de Brasil aumentó en 132653143993,7056 dólares constantes de 2015, un 16,908010 %. [E04] [E05]

El aumento nominal no equivale a un aumento de la producción de la misma magnitud: la serie en moneda local corriente no corrige los cambios de precios, mientras que la serie en dólares constantes sí lo hace y es la apropiada para medir el crecimiento real. [E01] [E04]

GDP (current LCU) — Brazil.

Fuente: World Development Indicators - descarga completa CSV y metadatos; frecuencia: A; unidad: current LCU; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 1980 | 4,5482930909 | disponible | — | WB_WDI:3519978 |
| 1981 | 8,7330138182 | disponible | — | WB_WDI:3519979 |
| 1982 | 17,7020792727 | disponible | — | WB_WDI:3519980 |
| 1983 | 39,7768487273 | disponible | — | WB_WDI:3519981 |
| 1984 | 126,5040054545 | disponible | — | WB_WDI:3519982 |
| 1985 | 475,5340421818 | disponible | — | WB_WDI:3519983 |
| 1986 | 1273,6839276364 | disponible | — | WB_WDI:3519984 |
| 1987 | 4037,8057352727 | disponible | — | WB_WDI:3519985 |
| 1988 | 29375,6302541818 | disponible | — | WB_WDI:3519986 |
| 1989 | 425595,310393455 | disponible | — | WB_WDI:3519987 |
| 1990 | 11548794,5454545 | disponible | — | WB_WDI:3519988 |

Cambio entre extremos: 11548789,9971614091 current LCU. Referencias: WB_WDI:3519978, WB_WDI:3519988.

Notas de comparabilidad:

- Descarga de toda la base con sus metadatos. Los datos no están disponibles para todas las economías, indicadores y años. Pendiente de selección y validación.
- Unidades, metodología y notas: metadatos de este código. No confundir agregados con países.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

GDP (constant 2015 US$) — Brazil.

Fuente: World Development Indicators - descarga completa CSV y metadatos; frecuencia: A; unidad: constant 2015 US$; base: no indicada.

| Periodo | Valor original | Estado | Base poblacional | Registro |
| --- | ---: | --- | --- | --- |
| 1980 | 784557974035,3066 | disponible | — | WB_WDI:3519844 |
| 1981 | 751214260138,8096 | disponible | — | WB_WDI:3519845 |
| 1982 | 757449338497,9581 | disponible | — | WB_WDI:3519846 |
| 1983 | 735256072879,9683 | disponible | — | WB_WDI:3519847 |
| 1984 | 774959900815,4856 | disponible | — | WB_WDI:3519848 |
| 1985 | 835794253029,5046 | disponible | — | WB_WDI:3519849 |
| 1986 | 898395242581,4131 | disponible | — | WB_WDI:3519850 |
| 1987 | 930108594644,5355 | disponible | — | WB_WDI:3519851 |
| 1988 | 929550529487,7496 | disponible | — | WB_WDI:3519852 |
| 1989 | 958924326219,5654 | disponible | — | WB_WDI:3519853 |
| 1990 | 917211118029,0122 | disponible | — | WB_WDI:3519854 |

Cambio entre extremos: 132653143993,7056 constant 2015 US$. Referencias: WB_WDI:3519844, WB_WDI:3519854.

Notas de comparabilidad:

- Descarga de toda la base con sus metadatos. Los datos no están disponibles para todas las economías, indicadores y años. Pendiente de selección y validación.
- Unidades, metodología y notas: metadatos de este código. No confundir agregados con países.
- Las banderas y notas del proveedor se conservan; una fecha pasada no certifica que el dato sea observado.

Fuentes:

- [E01] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

- [E02] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

- [E04] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/

- [E05] World Development Indicators - descarga completa CSV y metadatos; consulta SQL parametrizada; registros en la tabla; https://datatopics.worldbank.org/world-development-indicators/
