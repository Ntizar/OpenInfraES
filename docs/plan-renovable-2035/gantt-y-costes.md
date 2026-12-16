# Plan Renovable 2035 — qué hay que hacer, cuándo y cuánto cuesta

**Documento para quien decide y no es del sector.** Es la pieza de plazos y costes del plan: el Gantt 2026-2040, lo que paga una empresa, lo que paga una casa y lo que cuesta no cerrar la fiabilidad. Todo lo que aparece aquí está sacado del informe maestro (`informe-final.md`), de la simulación (`resultados_v2.json`) o de fuente oficial citada. Cada cifra lleva su etiqueta: **[MEDIDO]** si está en un registro oficial, **[MODELO]** si sale de la simulación o de una construcción propia declarada.

---

## En una frase

**Invertir cuesta 26-45 mil millones al año. No invertir cuesta 138-280 mil millones cada año.** El plan es construible, su presupuesto está cerrado (255-454 G€ en 2026-2035) y la factura de la luz baja con él, de 25,1 a 16,4 c€/kWh **[MODELO]**. La única pieza que no llega a tiempo es la firmeza de invierno: la nuclear nueva que la cierra son ~30 GW y tarda 11-18 años; lo único que llega a 2035 es la reserva de gas, y su combustible cuesta 9,5-29,2 G€ al año. Ese es el dilema real, y no es de dinero: es de calendario.

---

## 1. Qué hay que hacer y cuándo

![Gantt fase inicial 2026-2028](figuras-gantt-costes/gantt_2026_2028_movil.png)

![Gantt despliegue I: red e interconexiones 2029-2030](figuras-gantt-costes/gantt_2029_2030_movil.png)

![Gantt despliegue II: renovables y almacenamiento 2031-2032](figuras-gantt-costes/gantt_2031_2032_movil.png)

![Gantt cierre 2033-2035](figuras-gantt-costes/gantt_2033_2035_movil.png)

![Gantt post-2035](figuras-gantt-costes/gantt_2036_2040_movil.png)

**Qué dice la figura.** Cada barra es una partida con su ventana realista, su dueño y su CAPEX. La banda gris es el decenio del plan; la línea de 2035 es el objetivo. Las barras rayadas son las que **no llegan aunque empiecen hoy**: nuclear nueva (11-18 años) y almacén masivo (6-15).

**Las cuatro cosas que no se pueden esperar:**

1. **Prórroga nuclear ante el CSN (2026-2028, 1,4 G€).** Sin ella, Almaraz cierra el 8-jun-2030, Ascó I el 2-oct-2030, Cofrentes el 30-nov-2030 y Ascó II el 2-oct-2031 **[MEDIDO, BOE-A-2026-17756]**. En 2035 no queda parque. Es la decisión más barata del plan y la que más cambia el resultado.
2. **Reserva de gas (CCGT/H₂-ready) 13-18 GW, 2026-2030, 9-18 G€.** Es **lo único que llega en plazo** (3-5 años). Su coste real no es la planta: es el combustible (ver §3).
3. **Firmeza limpia: 25 GW nucleares cierran la brecha (2027-2045, 144-270 G€).** El barrido lo dice sin ambigüedad: **15 GW dejan 197 h de LOLE; 20 GW, 22 h; 25 GW, 0 h en los cinco años**; con 20 GW más 400 GWh de baterías y 400 GWh de bombeo se queda en 2 h **[MODELO, `sweep_f5.json`]**. Pero son 11-18 años: llega en 2038-2045, no en 2035. Y 25 GW no son sitiables sin resolver agua de refrigeración, sísmica y aceptación social.
4. **Permisos de los corredores de 400 kV (2026-2031).** La red es el cuello de botella del cronograma: 6-10 años entre permiso y línea energizada. Si no se pide en 2026, no hay red en 2034.
5. **Arrancar ya los pilotos de H₂ y bombeo (2027).** No llegan a 2035 a escala, pero su coste real es lo que decide si la ruta limpia (c) es 540 o 1.150 G€.

**Lo que el Gantt no dice.** No dice dónde está el déficit (el modelo es nacional, no hay flujo de potencia) ni resuelve la estabilidad de la red. Es un plan de plazos y dinero, no de emplazamientos.

---

## 2. Cuánto cuesta el plan, año a año

![Coste acumulado por ruta](figuras-gantt-costes/fig6_coste_acumulado.png)

| Tramo | Qué se paga | Acumulado |
|---|---|---|
| 2026-2028 | Prórroga nuclear, permisos de red, subasta de gas, primeros parques | 79-128 G€ |
| 2029-2032 | Despliegue: red, eólica, FV, bombeo, baterías, electrolizadores | +124-222 G€ |
| 2033-2035 | Cierre de la red, H₂, termosolar, resto de almacén | +53-104 G€ |
| **Total 2026-2035** | **§6 del informe** | **255-454 G€** |

*Lo que se compromete después de 2035 (H₂ a escala, nuclear nueva) no está en este total y va aparte.*

**[MODELO — reparto propio]** El perfil anual no está en el informe: se ha construido repartiendo cada partida del Gantt, a partes iguales, dentro de su ventana, y escalando el total al rango del §6. No es un plan de tesorería; sirve para ver el orden de magnitud y el momento del pico (2029-2033).

**Total reconciliado: 255-454 G€** en una sola configuración —electrolizadores 25 GW, almacén H₂ 2.500 GWh, turbinas 45 GW, red 3,0-5,2 G€— con la suma de las 11 partidas verificada al decimal (254,6 / 454,3) **[`presupuesto_v2.json`]**. Gasto medio: **26-45 G€/año**. La horquilla no es incertidumbre de cálculo, es la diferencia entre comprar a precio de hoy y a precio de 2030: **la mitad del total (51 %) son tres partidas** —almacén H₂, eólica y FV— cuyo coste unitario puede caer.

---

## 3. La ruta del gas: barata de construir, cara de operar

| Concepto | Valor | Etiqueta |
|---|---|---|
| CAPEX de la planta (13-18 GW) | 9-18 G€ | MODELO (§13.8, 700-1.000 €/kW) |
| Combustible + CO₂ | **9,5-29,2 G€/año** | MODELO (57-152 TWh × 166-192 €/MWh) |
| Acumulado 2030-2040 (11 años de operación) | **114-339 G€** | MODELO |
| Gas quemado | 57-152 TWh/año | MODELO (CF 50 %) |
| Emisiones | **20-53 MtCO₂/año** | MODELO (0,35 t/MWh) |

**La lectura.** El gas es la opción más barata en el año uno y la más cara al final del horizonte: su CAPEX es menos de una décima parte del plan (9-18 G€ frente a 255-454), pero en once años de operación cuesta **114-339 G€, del mismo orden que el plan entero**, y sin dejar una sola central renovable. Y emite **20-53 MtCO₂ al año: entre tres cuartas partes y el doble de lo que emite hoy todo el sistema eléctrico español** (27,0 Mt en 2024, REE) **[MODELO]**.

**No es un seguro gratis ni una trampa:** es la única palanca que cabe en el calendario. Si se elige, hay que decirlo con el CO₂ en la mano, no esconderlo en el CAPEX.

---

## 4. Lo que paga una empresa

![Coste para empresas](figuras-gantt-costes/fig3_coste_empresas.png)

**Primero, el dato que rompe el relato habitual.** La industria española **no** paga la luz más cara de Europa: paga un **25-31 % menos que la media UE** y un **32-39 % menos que Alemania** **[MEDIDO, Eurostat nrg_pc_205, 2026-S1, sin IVA recuperable]**.

| €/MWh | España | Portugal | Francia | UE-27 | Alemania |
|---|---|---|---|---|---|
| Pyme (0,5-2 GWh) | **133,6** | 127,3 | 156,7 | 180,0 | 205,8 |
| Gran industria (2-20 GWh) | **117,7** | 113,5 | 123,9 | 155,9 | 174,2 |
| Electrointensivo (>150 GWh) | **77,7** | 66,6 | 72,2 | 112,8 | 126,7 |

**Y en 2035 [MODELO]:** con el plan B, la gran industria paga **108-126 €/MWh** (prácticamente donde está); con el plan sin nuclear, **130-148**; el electrointensivo, 65-90 con el plan B y 87-112 sin nuclear. El plan **no encarece** a la industria: la deja donde está. Lo caro sería ejecutarlo sin nuclear.

**Por tonelada producida** (a precio de gran industria, 117,7 €/MWh hoy):

| Sector | Consumo eléctrico | Coste hoy | 2035 plan B | 2035 sin nuclear |
|---|---|---|---|---|
| Acero (horno de arco) | 450-530 kWh/t | 53,0-62,4 €/t | 48,6-66,8 €/t | 58,5-78,4 €/t |
| Aluminio primario | 13.000-14.600 kWh/t | 1.530-1.718 €/t | 1.404-1.840 €/t | 1.690-2.161 €/t |
| Cemento (solo electricidad) | 85-100 kWh/t | 10,0-11,8 €/t | 9,2-12,6 €/t | 11,1-14,8 €/t |

*Consumos: LBNL 2007 (acero), International Aluminium Institute 2025 (aluminio), IEA/CSI (cemento). En el aluminio, los contratos con interrumpibilidad pueden estar por debajo del precio de banda; aquí se usa el medido.*

**Lo que cuesta un corte.** El valor oficial de la energía no servida es **22.879 €/MWh** **[MEDIDO, BOE-A-2025-14438, Resolución de 7-jul-2025]**. Una planta de 100 MW parada una hora pierde **2,29 M€** de valor; la electricidad que no consume en esa hora vale **11.800 €**. El corte cuesta **194 veces** lo que la luz. Por eso la fiabilidad no es un lujo: es la partida más grande de la factura industrial, aunque no aparezca en la factura.

---

## 5. Lo que paga una casa

![Factura doméstica](figuras-gantt-costes/fig4_coste_personas.png)

Perfil tipo: tarifa 2.0TD, 3.500 kWh/año, 4,6 kW contratados.

| | c€/kWh con impuestos | €/año | Etiqueta |
|---|---|---|---|
| **Hoy (2026-S1)** | **25,09** | **878** | MEDIDO (Eurostat nrg_pc_204) |
| Plan B 2035 | 16,41 (14,6-17,4) | 574 (511-609) | MODELO (§9.9) |
| Plan A 2035 (sin nuclear) | 18,57 (17,9-19,2) | 650 (627-672) | MODELO (§9.9) |
| Ruta gas 2035 | 18,00 | 630 | MODELO (+10-15 €/MWh, §13.8) |

**De qué está hecha la factura.** Hoy, de los 25,09 c€/kWh, **solo 11,6 son energía**; los otros 13,5 son red (4,6), cargos del sistema (3,0), contador y bono social (0,5), impuesto eléctrico (1,0) e IVA (4,4) **[MEDIDO, peajes CNMC 18-dic-2025 y cargos TED/1524/2025]**. En 2035, con el plan, la energía baja a 3,8 y la firmeza cuesta 3,8: el precio total cae porque el sistema deja de pagar el gas caro de las horas punta.

**El plan baja la factura un 35 %** respecto a 2026 (878 → 574 €/año). Es la conclusión que se sostiene con los números medidos: **no la duplica**. (El informe sencillo compara 129-165 €/MWh *sin* impuestos con 17-19 c€/kWh *sin* impuestos y concluye que «la duplica»; la comparación correcta es 17,82 → 12,9 €/MWh sin impuestos y 25,09 → 16,4 c€/kWh con impuestos.)

**Quién lo nota más.**

![Peso en la renta](figuras-gantt-costes/fig5_coste_deciles.png)

El decil 1 dedica el **8,3 % de su renta** a energía (438 €/año sobre 5.296 €); el hogar medio, el **4,9 %** (1.072 € sobre 21.759 €) **[MEDIDO, MITECO/ENPE 2025 sobre INE-EPF 2024]**. Una bajada del 35 % son 304 €/año en el hogar medio; en el decil 1, entre 150 y 175 €, que pesan más porque su renta es cuatro veces menor.

> **Límite del dato.** No hay factura eléctrica desagregada por decil publicada. Se usa el gasto energético total del hogar como cota superior; la cifra real de electricidad será algo menor.

---

## 6. El coste de no cerrar la fiabilidad

![Coste de la energía no servida](figuras-gantt-costes/fig2_coste_no_hacer_nada.png)

**La cuenta, verificada en la fuente y en las unidades.** Valor de la carga perdida (VOLL) = **22.879 €/MWh** (22,879 M€/GWh) **[MEDIDO, BOE-A-2025-14438, Resolución de la Dirección General de Política Energética y Minas de 7-jul-2025]**; la propia memoria del MITECO lo califica de **límite inferior** del valor real. La energía no servida (EENS) sale del modelo, en GWh, y se pasa a MWh multiplicando por 1.000:

`coste (G€) = EENS (GWh) × 1.000 × 22.879 €/MWh ÷ 10⁹`

| Año ERA5 | Plan B: EENS / LOLE | Coste B | Plan A: EENS / LOLE | Coste A |
|---|---|---|---|---|
| 2021 | 6.015 GWh / 365 h | 137,6 G€ | 4.772 GWh / 272 h | 109,2 G€ |
| 2022 | 10.422 GWh / 596 h | 238,4 G€ | 8.960 GWh / 464 h | 205,0 G€ |
| 2023 | 8.221 GWh / 465 h | 188,1 G€ | 6.540 GWh / 357 h | 149,6 G€ |
| 2024 (peor) | 12.235 GWh / 665 h | **279,9 G€** | 11.513 GWh / 568 h | **263,4 G€** |
| 2025 | 9.824 GWh / 590 h | 224,8 G€ | 8.212 GWh / 443 h | 187,9 G€ |

**Si la demanda se va a 480 TWh** (el escenario alto de EY/IIT, ya simulado): **LOLE 1.177 h/año, EENS 21.990 GWh (4,6 % de la demanda), vertido 47,3 TWh**, y el coste de la energía no servida sube a **503,1 G€ en un año** **[MODELO, reejecucion_completa_v3.json, sens_demanda]**.

**Y la brecha se puede cerrar.** El barrido de firmeza lo cuantifica: **≈30 GW de nuclear** dejan el LOLE en **0 h en los cinco años**; con 25 GW son 2 h (peor año 2024) y con 25 GW más 400 GWh de baterías y bombeo, 0 h **[MODELO, `reejecucion_completa_v3.json`]**. Es decir: el déficit de §6 no es un destino, es una decisión. Cada año que se tarde en tomarla cuesta 138-280 G€ valorados como manda la ley.

**Cómo se lee esto sin engañarse.** El VOLL no es una factura que pague nadie: es lo que la sociedad pierde cuando no hay luz, y es el mismo valor con el que la ley fija el estándar de 1,5 h. Comparado con él, **un solo año malo (138-280 G€) cuesta entre 3 y 11 veces el CAPEX anual del plan (26-45 G€)**. La decisión no es «gastar o no gastar»: es **cuándo** se gasta y **quién** asume el déficit mientras no se gasta.

**Lo que este cálculo no dice.** Que toda la energía no servida se valore a VOLL es una convención regulatoria, no una descripción de lo que pasa: un corte de 20 minutos en una fábrica no cuesta lo mismo que una semana sin luz en un hospital. El orden de magnitud, sin embargo, no cambia: el déficit es la partida más grande de todas.

---

## 7. Quién paga qué

| Concepto | Quién lo paga | Cómo | €/MWh (2035) |
|---|---|---|---|
| Red (4.500 km, subestaciones) | Todos los consumidores | Peajes de transporte y distribución | 33 |
| Renovables y repowering | Todos los consumidores | Precio de la energía / CfD | 38 |
| Almacén, H₂ y firmeza | Todos los consumidores | Cargos del sistema + CfD | 38 |
| Cargos del sistema | Todos los consumidores | Recibo | 7 |
| Ajustes e inercia | Todos los consumidores | Recibo | 3 |
| Margen comercial | Cada cliente | Factura | 10 |
| **Gas (si se elige)** | Todos los consumidores | Coste del gas en horas de escasez + pago por capacidad | 9,5-29,2 G€/año |

**Quién decide qué:**

| Decisión | Quién | Cuándo | Si no se toma |
|---|---|---|---|
| Prórroga nuclear | CSN + Gobierno | 2026-2028 | El plan B se convierte en A: +12-22 €/MWh y 650 €/año de factura |
| Subasta de reserva de gas | MITECO / REE | 2026-2027 | No hay firmeza en 2030; el déficit se paga a VOLL |
| Corredores 400 kV | MITECO / REE / CCAA | 2026 | La red no llega a 2034 |
| Nuclear nueva / SMR | Gobierno + empresas | 2026-2027 | Llega en 2038-2045, no en 2035 |
| Estándar de fiabilidad | MITECO (revisión) | 2027 | Se mantiene 1,5 h y no se cumple |

---

## 8. Cómo se ha calculado y qué queda pendiente

| Cifra | Origen | Etiqueta |
|---|---|---|
| VOLL 22.879 €/MWh | BOE-A-2025-14438, Resolución 7-jul-2025 (verificada en el BOE) | MEDIDO |
| EENS y LOLE por año | `reejecucion_completa_v3.json`, ERA5 2021-2025 | MODELO |
| Demanda 480 TWh | `sens_demanda`, `resultados_v2.json` | MODELO |
| CAPEX del plan 255-454 G€ | `informe-final.md` §6 | MODELO |
| Factura doméstica hoy | Eurostat nrg_pc_204, 2026-S1 | MEDIDO |
| Precios industriales | Eurostat nrg_pc_205, 2026-S1 | MEDIDO |
| Peajes y cargos 2026 | CNMC 18-dic-2025; Orden TED/1524/2025 | MEDIDO |
| Gasto energético por decil | MITECO/ENPE 2025 (INE-EPF 2024) | MEDIDO |
| Calendario nuclear | BOE-A-2026-17756 y órdenes previas | MEDIDO |
| Coste 2035 por componente | `informe-final.md` §9.9 | MODELO |
| Plazos de construcción | §7, §8 y §13.8 | MODELO |
| Firmeza: 25 GW → 0 h; 20 GW → 22 h | `sweep_f5.json`, 11 configuraciones × 5 años | MODELO |
| Total 255-454 G€ / 26-45 G€/año | `presupuesto_v2.json`, 11 partidas | MODELO |

**Pendiente, y se dice para que nadie lo dé por cerrado:**

1. **El factor de capacidad nuclear.** El 83 % es realista para la flota existente y optimista para una nueva; para nueva se usa **75-80 %**. Con 75 %, la misma potencia firme exige más GW: el CAPEX de la ruta (a) se queda corto, no largo, y 25 GW dejan de ser un techo cómodo.
2. **Los 25 GW no están sitiados.** Ninguno de los análisis resuelve agua de refrigeración (la sequía de 2023 ya recortó 3 TWh), sismicidad ni aceptación local. El número de potencia es correcto; el de emplazamientos, no existe todavía.
3. **El componente de energía de 2035 (38 €/MWh)** supone renovables con CfD a ese precio. Si el mercado no baja ahí, la factura de 2035 no baja. Es la hipótesis más frágil de todo el cálculo y la que conviene testear primero.
4. **No hay tarifa industrial 2035 publicada.** Las cifras de §4 son una construcción sobre los componentes del §9.9 con la estructura de red actual, no una predicción.

---

## Fuentes

- **BOE-A-2025-14438** — Resolución de 7 de julio de 2025, de la Dirección General de Política Energética y Minas, por la que se fijan el valor de la carga perdida y el estándar de fiabilidad (22.879 €/MWh; 1,5 h). Verificada en boe.es el 6-dic-2026.
- **BOE-A-2026-17756** — Orden TED/864/2026, de 12 de agosto, sobre el calendario nuclear (Almaraz hasta 8-jun-2030; no altera el resto).
- **Eurostat** — `nrg_pc_204` (hogares, banda 2.500-4.999 kWh) y `nrg_pc_205` (empresas, bandas 0,5-2 GWh, 2-20 GWh y >150 GWh), 2026-S1, consultados por API el 6-dic-2026.
- **CNMC** — Resolución de 18 de diciembre de 2025 (peajes de acceso 2026); **Orden TED/1524/2025** (cargos del sistema 2026).
- **MITECO** — *Indicadores de pobreza energética 2022-2024, balance y cierre ENPE 19-24* (gasto energético por decil y renta).
- **INE** — Encuesta de Presupuestos Familiares 2024 (renta por unidad de consumo).
- **REE** — *Informe del Sistema Eléctrico Español 2024*: 27,0 MtCO₂e de emisiones asociadas a la generación eléctrica nacional.
- **LBNL (2007)**, **International Aluminium Institute (2025)**, **IEA/CSI** — consumos eléctricos por tonelada de acero, aluminio y cemento.
- **`informe-final.md`** §6 (presupuesto), §8 (nuclear), §9.9 (componentes de la factura), §12.1 (fiabilidad), §13.8 (rutas de firmeza).
- **`reejecucion_completa_v3.json`** — simulación horaria ERA5 2021-2025 (motor v3, hidro estacional) y sensibilidad de demanda.
- **`sweep_f5.json`** — barrido de firmeza: 11 configuraciones × 5 años (15/20/25/30/40 GW nucleares; 20 GW + 400 GWh de baterías y bombeo; 10/15/20 GW con 150 GW de eólica y FV).
- **`presupuesto_v2.json`** — 11 partidas, total 254,6-454,3 G€, configuración de 25 GW de electrolizadores.

*Figuras: 300 dpi, paleta Aurora v10.10.0 (`figuras-gantt-costes/`).*
