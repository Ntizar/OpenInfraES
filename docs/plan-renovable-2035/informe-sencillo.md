# Plan Renovable 2035 — el problema, las soluciones y lo que cuesta

**Documento para quien decide y no es del sector.** Explica qué pasa cuando el sol y el viento no dan durante días, por qué el almacén no lo resuelve, cuánto cuestan las soluciones y qué pasa si no se decide nada. Va con el Gantt 2026-2040, el desglose de la factura para empresas y personas, y los anexos técnicos para quien quiera auditar cada cifra.

Cada número lleva su etiqueta: **[MEDIDO]** si está en un registro oficial, **[MODELO]** si sale de una simulación o de una construcción propia declarada. Cuando algo no se puede saber, se escribe «no disponible» y qué haría falta para saberlo.

---

## 1. El titular

**Ninguna ruta limpia cumple a la vez «1,5 horas de fiabilidad» y «llegar en 2035». El techo no es la física, ni la geología, ni el suelo: es el plazo de despliegue.**

| Ruta | Déficit (peor año) | CAPEX del sistema completo | Plazo | Llega en | ¿Cabe en 2035? |
|---|---|---|---|---|---|
| Nuclear nueva, 30 GW | 0 h | 255-454 G€ | 11-18 años | 2037-2044 | No |
| ×2,2 renovables + almacén moderado | 0 h | ~530-540 G€ | 20-29 años | 2045-2054 | No |
| ×3 renovables puro | 0 h | ~970-976 G€ | 63-91 años | 2088-2116 | No |
| Almacenamiento masivo solo | 575 h | ~1.000 G€ | — | — | No |
| Reserva de gas (CCGT) | cumple | 9-18 G€ + 9,5-29,2 G€/año | 3-5 años | 2029-2031 | Sí, pero es fósil |

[MODELO, motor de simulación ERA5 2021-2025; CAPEX de sistema completo: renovables + firmeza + almacén + red]

Y lo que cuesta no cerrar la firmeza: **138-280 G€ cada año** (§8), al precio oficial de la energía no servida. Ese coste no depende de la ruta: es el precio de no cerrar el déficit. Cerrarlo cuesta entre 9 y 976 G€ según la ruta, y ninguna de las limpias está lista en 2035.

**Tres frases y se acaba el resumen:**

1. El plan tal como está sufre entre 272 y 693 horas al año de déficit; el estándar español es **1,5 h** [MEDIDO, BOE-A-2025-14438].
2. Se probó la ruta sin nuclear nueva (baterías, embalses, desalación y sobrecapacidad renovable): es físicamente viable y da cero horas de déficit, pero necesita 201-635 GW de despliegue y tarda 20-91 años.
3. La única ruta que cabe en 2035 es la reserva de gas. La factura, en cambio, baja con el plan: de 25,1 a 16,4 c€/kWh, un 35 % menos [MODELO].

---

> **Volumen de respaldo.** Este documento es el que se lee. El detalle técnico completo — las cinco variantes nucleares, el mercado y los pagos (§9), las ubicaciones concretas (§5.3-5.7), el PNIEC (§11) y el análisis extendido de fiabilidad (§12) — está en el informe técnico `plan-renovable-2035.pdf`, que se referencia desde aquí. No hay dos versiones con cifras distintas: las cifras de este documento son las del informe técnico, resumidas.

## 2. El problema en una página

### 2.1 Qué es la fiabilidad

El sistema eléctrico no guarda electricidad: la producción tiene que igualar al consumo segundo a segundo. Si falta, se desconecta. Por eso no basta con instalar muchos parques: hay que poder cubrir la punta en las horas en que el sol y el viento no dan.

España fija un estándar de fiabilidad: **no más de 1,5 horas al año de déficit** [MEDIDO, BOE-A-2025-14438]. Es un estándar bajo: equivale a un día y medio de cortes en toda una década. El plan, tal como está, no lo cumple.

### 2.2 Dos palabras antes de usarlas

- **LOLE** (pérdida de carga esperada): cuántas horas al año se espera que la demanda supere a lo que el sistema puede dar. Es la *frecuencia* del problema.
- **EENS** (energía no servida): cuánta energía, en GWh, no se sirve cuando falta. Es la *magnitud* del problema.

Un sistema puede tener pocas horas de LOLE y mucho EENS (pocas horas, pero muchas plantas paradas), o lo contrario. Los dos se usan juntos: el LOLE dice si se cumple el estándar, el EENS dice cuánto se pierde.

### 2.3 Qué pasa cuando no hace viento ni sol durante días

En invierno hay periods de **calma renovable**: días y semanas con poco sol y poco viento. En los cinco años simulados, la calma dura entre **422 y 737 horas al año** (17 a 31 días seguidos) [MODELO, ERA5 2021-2025].

Esas horas son las que deciden. En 2024, con un factor de capacidad eólico alto (24 % anual), el peor año fue precisamente el de la calma de invierno. El recurso no se sobrestima: el dimensionado se hace por el peor escenario estacional, no por la media.

![Despacho semanal en la semana crítica y en una semana estival](graficos/fig16_despacho_semanal.png)

### 2.4 Por qué el almacén no lo resuelve

El plan incluye hidrógeno (2.500 GWh), baterías (180 GWh) y bombeo nuevo (150 GWh). Su autonomía es de **50-56 horas** en el caso del hidrógeno [MODELO]. La calma invernal dura de 422 a 737 horas. El almacén estacional baja el déficit en decenas de horas, no en cientos.

Subir el hidrógeno a 20 veces lo previsto (50.000 GWh) cuesta más de lo que cuesta todo el resto del plan y no llega en plazo [MODELO, barrido `fig13_h2_barrido`].

![Asíntota del hidrógeno: coste y LOLE al multiplicar el almacén por veinte](graficos/fig13_h2_barrido.png)

### 2.5 Cuánto déficit hay en el papel

| Escenario | Déficit (h/año) | ¿Cumple el estándar de 1,5 h? |
|---|---|---|
| Plan A — sin nuclear | **272-568 h** | No |
| Plan B — con puente nuclear | **365-665 h** | No |
| Plan B con demanda gestionable cero | **693 h** | No |
| Demanda 480 TWh (escenario alto) | **1.177 h** | No |

Todos los casos simulados incumplen el estándar. La restricción no es la ausencia de nuclear: es la calma renovable invernal.

---

## 3. Lo que hay hoy y lo que propone el plan

### 3.1 El sistema de 2025

| Magnitud | Valor | Etiqueta |
|---|---|---|
| Demanda | 256.086 GWh | [MEDIDO, REE ISE 2025] |
| Potencia instalada | 142.558 MW | [MEDIDO, REE] |
| Generación total | 272.200 GWh | [MEDIDO, REE] |
| Precio medio del mercado | 83,45 €/MWh | [MEDIDO, REE] |
| Vertidos de renovables | 19,7 TWh (+55 % vs 2024) | [MEDIDO, REE] |
| Nuclear (7 reactores) | 7,1 GW, CF 83 % | [MEDIDO, CSN] |
| Eólica terrestre | ≈34 GW, CF 20,8 % | [MEDIDO] |
| Solar FV | ≈42,6 GW, CF 19,3 % | [MEDIDO] |

### 3.2 Lo que propone el plan para 2035

| Tecnología | GW 2035 | Generación TWh |
|---|---|---|
| Eólica terrestre | 130 | ≈240 |
| Solar FV | 110 | ≈190 |
| Hidráulica (embalse + pasada) | 16,8 | 18-35 + ≈5 (variable, REE) |
| Termosolar con almacén | 5 | ≈4 |
| Nuclear (puente, fin de vida) | 7,1 | 52 |
| Renovable total | — | ≈486 |

Además: 35 GW de baterías (180 GWh), 25 GW de electrolizadores con 2.500 GWh de almacén de hidrógeno y 45 GW de turbina, 12 GW de bombeo nuevo, 4.500 km de red nueva y respuesta de demanda de 6-25 GW.

**Resultado [MODELO]:** el sistema genera 513,0 TWh, sirve 416,3 TWh de demanda, vierte 76-119 TWh y exporta 10-14 TWh. El balance cierra a ±0,001 TWh (anexo B).

![El sistema sobre la red existente: emplazamientos, demanda y generación](graficos/fig18_mapa_sistema.png)

![Corredores de bombeo y su capacidad](graficos/fig19_mapa_corredores.png)

![Interconexiones con Francia, Portugal y Marruecos](graficos/fig20_mapa_interconexiones.png)

![Hubs de hidrógeno: electrolizadores y almacén](graficos/fig21_mapa_h2.png)

### 3.3 Lo que cambia respecto al PNIEC vigente

El PNIEC vigente no incluye el hidrógeno estacional a escala, ni el bombeo nuevo, ni la respuesta de demanda defendible. El plan de este informe sí, y por eso cuesta más y tarda más.

---

## 4. Las soluciones posibles

Se probaron cinco rutas en el mismo motor (ERA5 2021-2025, cinco años, 22 localizaciones), con el mismo perímetro de coste: CAPEX del sistema completo (renovables + firmeza + almacén + red). No se supone nada: cada ruta se simuló.

### 4.1 La ruta sin nuclear nueva: viable en física, no en plazo

![Sobrecapacidad renovable: LOLE y GW a instalar según el factor de multiplicación](graficos/fig_renovable_sobrecapacidad.png)

La pregunta fue: ¿se puede llegar a cero horas de déficit sin nuclear nueva, ampliando baterías, embalses y renovables? La respuesta es sí en física, no en plazo.

| Configuración | Renovables (eólica/FV) | Déficit peor año | GW a instalar | Plazo real |
|---|---|---|---|---|
| ×2,0 | 260/220 GW | 41 h | 175 GW | 18-25 años |
| ×2,2 + almacén moderado | 286/242 GW | 0 h | 201 GW | 20-29 años |
| ×3,0 | 390/330 GW | 0 h | 635 GW | 63-91 años |

[MODELO, barrido de 36 configuraciones, `ruta-sin-nuclear.md`]

La configuración mínima viable es ×2,2 con almacén moderado: 286 GW de eólica y 242 GW de FV, cero horas de déficit, ~530-540 G€. Pero necesita instalar 201 GW. A la tasa real de España —6-10 GW/año [MEDIDO, REE 2022-2025]— eso tarda 20-29 años. La IEA proyecta 7 GW/año para 2026-2031, lo que no cambia el resultado.

El suelo no es el cuello: ×3 pide 5.800-8.500 km² y hay ~250.000 km² disponibles tras excluir Red Natura [MODELO].

### 4.2 Por qué el almacenamiento solo no llega

![Almacenamiento sin nuclear nueva: LOLE según el tamaño del almacén](graficos/fig_almacenamiento_sin_nuclear.png)

Ampliar baterías y embalses sin sobrecapacidad renovable no basta: 575 horas de déficit, con ~1.000 G€ invertidos.

![Recarga del almacén durante la calma invernal](graficos/fig_recarga_calma.png)

El cuello no es el tamaño del depósito: es la recarga durante la calma invernal. Entre calmas el almacén se llena; durante la calma, no hay ni viento ni sol que lo llene. La desalación absorbe excedente cuando sobra energía, pero no devuelve energía en una calma.

### 4.3 Nuclear nueva: la ruta limpia más rápida y barata, y aún no llega

El barrido de firmeza nuclear dice cuánta hace falta para cerrar el déficit [MODELO, `reejecucion_completa_v3.json` + `reejecucion_extra_v3.json`, 11 configuraciones × 5 años]:

| Configuración | Nuclear (GW) | Baterías (GWh) | Bombeo (GWh) | LOLE máx (h) | Peor año | EENS máx (GWh) | Cumple |
|---|---|---|---|---|---|---|---|
| nuclear 15 GW + plan ren/almac | 15 | 180 | 150 | 197 | 2025 | 2.862 | No |
| nuclear 20 GW + plan ren/almac | 20 | 180 | 150 | 18 | 2024 | 406 | No |
| nuclear 25 GW + plan ren/almac | 25 | 180 | 150 | 2 | 2024 | 23 | No |
| nuclear 30 GW + plan ren/almac | 30 | 180 | 150 | 0 | 2021 | 0 | Sí |
| nuclear 40 GW + plan ren/almac | 40 | 180 | 150 | 0 | 2021 | 0 | Sí |
| nuclear 15 GW + batt400 pump400 | 15 | 400 | 400 | 173 | 2025 | 2.589 | No |
| nuclear 20 GW + batt400 pump400 | 20 | 400 | 400 | 7 | 2024 | 185 | No |
| nuclear 25 GW + batt400 pump400 | 25 | 400 | 400 | 0 | 2021 | 0 | Sí |
| nuclear 10 GW + eol150 fv150 | 10 | 180 | 150 | 150 | 2025 | 2.430 | No |
| nuclear 15 GW + eol150 fv150 | 15 | 180 | 150 | 17 | 2024 | 382 | No |
| nuclear 20 GW + eol150 fv150 | 20 | 180 | 150 | 1 | 2024 | 4 | Sí |

**Entre 25 y 30 GW está la diferencia entre incumplir y cumplir.** Con 25 GW son 2 horas (peor año 2024); con 30 GW, cero.

| Concepto | Valor |
|---|---|
| Potencia que cierra la brecha | ≈30 GW (con 25 GW se queda en 2 h; con 20 GW no basta) |
| Coste del sistema completo | 255-454 G€ |
| Plazo | 11-18 años: llega en 2037-2044 |
| Factor de capacidad | 83 % para la flota existente; 75-80 % para nueva |

Es la ruta limpia más rápida y la más barata por MWh entregado, y aún no llega a 2035. Además, los 30 GW no están sitiados: falta resolver agua de refrigeración, sismicidad y aceptación social.

### 4.4 Gas de reserva: la única que cabe en 2035

| Concepto | Valor |
|---|---|
| Coste de planta (13-18 GW) | **9-18 G€** [MODELO] |
| Combustible + CO₂ | **9,5-29,2 G€/año** [MODELO] |
| Gas quemado | 57-152 TWh/año |
| Emisiones | **20-53 MtCO₂/año** |
| Referencia | todo el sistema eléctrico español emitió **27,0 MtCO₂e en 2024** [MEDIDO, REE] |
| Plazo | **3-5 años**: es lo único que llega a 2035 |

Es la única opción que llega en plazo y la única que contamina de forma estructural: duplica o triplica las emisiones de todo el sector eléctrico. El coste acumulado de construir y operar de 2030 a 2040 es de **114-339 G€**, por encima del CAPEX de la propia planta.

### 4.5 Lo que no llega aunque se empiece hoy

Respuesta de demanda, desalación flexible e importaciones. Son piezas útiles y baratas, pero no cierran la brecha: con respuesta de demanda de 20 GW el déficit sigue en 268-328 h.

### 4.6 Coste por MWh entregado (no es LCOE)

| Configuración | CAPEX sistema completo | Entregado | CAPEX/MWh |
|---|---|---|---|
| ×2,2 + almacén moderado | ~530 G€ | 459 TWh/año | ~115 €/MWh |
| ×3,0 + red | ~970 G€ | 462 TWh/año | ~210 €/MWh |
| Nuclear (sistema completo) | 255-454 G€ | 513 TWh/año | ~50-89 €/MWh |

El método es CAPEX del sistema completo ÷ 10 años (amortización explícita) ÷ energía anual entregada. No es LCOE: no incluye OPEX ni tasa de descuento. El LCOE real del informe (IRENA/CASME) va aparte y rotulado: nuclear <40 €/MWh, renovables 30-50 €/MWh asumiendo vertido bajo (~10-20 %). La diferencia es que ×2,2 y ×3 tienen vertido del 55-66 %, lo que encarece cada MWh entregado.

---

## 5. El Gantt 2026-2040

![Gantt 2026-2040](figuras-gantt-costes/fig1_gantt_2026_2040.png)

### 5.1 Quién hace qué

| Bloque | Años | Quién | Coste | Ruta crítica |
|---|---|---|---|---|
| Prórroga nuclear ante el CSN (7,1 GW hasta 2035) | 2026-2028 | Gobierno/CSN | 1,4 G€ | Sí |
| Reserva CCGT / H₂-ready (13-18 GW) | 2026-2030 | Gobierno + REE | 9-18 G€ | Sí |
| Permisos corredores 400 kV (6-10 años) | 2026-2032 | REE | en red | Sí |
| Construcción red: 4.500 km + subestaciones | 2028-2034 | REE | 3,0-5,2 G€ | Sí |
| Interconexiones: Francia (2028) y Marruecos | 2026-2030 | REE | 0,5-1,5 G€ | Sí |
| Bombeo: Alcántara II + 12 GW / 150 GWh | 2026-2033 | Generadores | 9,8-35,7 G€ | Sí |
| Baterías: 35 GW / 180 GWh | 2026-2033 | Generadores | 23-32 G€ | Sí |
| Electrolizadores H₂: 25 GW | 2027-2035 | Generadores | 40 G€ | Sí |
| Almacén H₂ 2.500 GWh + turbinas 45 GW | 2028-2036 | Generadores | 52-179 G€ | Sí |
| Eólica: +96 GW (hasta 130) | 2026-2035 | Generadores | 51-64 G€ | Sí |
| FV: +67 GW (hasta 110) | 2026-2035 | Generadores | 43-57 G€ | Sí |
| Repowering eólico: 43 GW | 2026-2034 | Generadores | 24-32 G€ | Sí |
| Termosolar: 2,7 GW | 2028-2034 | Generadores | 9,2 G€ | Sí |
| Desalación flexible: 1.000-2.000 MW | 2027-2030 | Confederaciones/industria | 0,5-1,4 G€ | Sí |
| Respuesta de demanda (6-25 GW) | 2026-2030 | REE/industria | OPEX | Sí |
| Firmeza limpia nueva: +18 GW (nuclear / SMR) | 2026-2045 | Gobierno + generadores | 144-270 G€ ★ | Sí |
| Almacén masivo + renovables (ruta c) | 2026-2041 | Generadores | +285-700 G€ | Sí |
| Ruta ×2,2 sin nuclear nueva (201 GW de despliegue) | 2026-2054 | Generadores | ~530-540 G€ | No |

### 5.2 La ruta crítica

Tres decisiones de 2026-2028 deciden todo lo demás:

1. **Prórroga nuclear ante el CSN (2026-2028, 1,4 G€).** Sin ella, Almaraz cierra el 8-jun-2030, Ascó I el 2-oct-2030, Cofrentes el 30-nov-2030 y Ascó II el 2-oct-2031 [MEDIDO, BOE-A-2026-17756]. En 2035 no queda parque.
2. **Reserva de gas (13-18 GW, 9-18 G€).** Es lo único que llega en plazo.
3. **Permisos de los corredores de 400 kV (2026-2031).** La red es el cuello de botella: 6-10 años entre permiso y línea energizada.

Lo que no arranca en 2026-2027 no llega: nuclear nueva 11-18 años, hidrógeno a escala 6-15 años, red 6-10 años. La ruta ×2,2 sin nuclear nueva (201 GW de despliegue a 6-10 GW/año) llega en 2045-2054, fuera del horizonte 2040 del plan.

### 5.3 Cuánto cuesta y cuándo

| Tramo | Qué se paga | Acumulado |
|---|---|---|
| 2026-2028 | Prórroga nuclear, permisos de red, subasta de gas, primeros parques | 79-128 G€ |
| 2029-2032 | Despliegue: red, eólica, FV, bombeo, baterías, electrolizadores | +124-222 G€ |
| 2033-2035 | Cierre de la red, H₂, termosolar, resto de almacén | +53-104 G€ |
| **Total 2026-2035** | **Configuración recomendada** | **255-454 G€** |

---

## 6. Lo que cuesta a las empresas

### 6.1 Dónde está España hoy

| Perfil de consumo | España | Alemania | Francia | Portugal | UE-27 |
|---|---|---|---|---|---|
| Pyme (0,5-2 GWh) | **133,6 €/MWh** | 205,8 | 156,7 | 127,3 | 180,0 |
| Gran industria (2-20 GWh) | **117,7 €/MWh** | 174,2 | 123,9 | 113,5 | 155,9 |
| Electrointensivo (>150 GWh) | **77,7 €/MWh** | 126,7 | 72,2 | 66,6 | 112,8 |

[MEDIDO, Eurostat nrg_pc_205, 2026-S1, sin IVA recuperable]

![Curva de duración del precio OMIE: el precio lo fija el 0,1-1,6 % de la energía](graficos/fig12_omie_duracion.png)

España ya es competitiva: paga entre 40 y 70 €/MWh menos que la media europea en todos los perfiles.

### 6.2 Lo que paga en 2035

| Perfil | Hoy | Plan B | Plan A (sin nuclear) | Ruta gas |
|---|---|---|---|---|
| Pyme | 133,6 | 125-145 | 147-167 | 150-175 |
| Gran industria | 117,7 | 108-126 | 130-148 | 133-156 |
| Electrointensivo | 77,7 | 65-90 | 87-112 | 92-117 |

[MODELO, construcción sobre los componentes del precio de 2035 con la estructura de red actual]

### 6.3 Por tonelada

| Sector | Consumo | Hoy | 2035 · B |
|---|---|---|---|
| Acero (horno de arco) | 450-530 kWh/t | 53,0-62,4 €/t | 48,6-66,8 €/t |
| Aluminio primario | 13.000-14.600 kWh/t | 1.530-1.718 €/t | 1.404-1.840 €/t |
| Cemento (solo electricidad) | 85-100 kWh/t | 10,0-11,8 €/t | 9,2-12,6 €/t |

### 6.4 Lo que cuesta un corte

El precio oficial de la energía no servida es **22.879 €/MWh** [MEDIDO, BOE-A-2025-14438]. Una planta de 100 MW parada una hora pierde **2,29 M€** en energía no servida. Es 194 veces el valor de la electricidad consumida: para un consumidor industrial, la fiabilidad es la partida más cara, aunque no aparezca en la factura.

---

## 7. Lo que cuesta a las personas

### 7.1 La factura de hoy

| Concepto | c€/kWh |
|---|---|
| Energía (mercado) | 11,6 |
| Red (peaje de energía y potencia) | 4,6 |
| Cargos del sistema | 3,0 |
| Bono social y contador | 0,5 |
| Impuesto especial (5,11 %) | 1,0 |
| IVA (21 %) | 4,4 |
| **Total** | **25,09** |

[MEDIDO, Eurostat nrg_pc_204, 2026-S1, banda 2.500-4.999 kWh; el reparto es MODELO sobre tarifas CNMC 2026]

Para un hogar de 3.500 kWh al año, eso son **878 €/año** (73 €/mes).

### 7.2 La factura en 2035

| Escenario | c€/kWh | €/año |
|---|---|---|
| Hoy (2026, medido) | 25,09 | 878 |
| Plan B 2035 | **16,41** | **574** |
| Plan A 2035 (sin nuclear) | 18,57 | 650 |
| Ruta gas 2035 | 18,00 | 630 |

**La factura baja un 35 %**, de 25,09 a 16,41 c€/kWh. No se duplica: baja. La energía barata compensa con creces el coste de la firmeza.

### 7.3 Quién lo nota más

El decil 1 dedica el **8,3 %** de su renta a energía; el hogar medio, el **4,6 %** [MEDIDO, MITECO ENPE 2024]. Una bajada de 305 €/año en la luz es una proporción mayor para quien menos gasta.

![Factura de una casa](figuras-gantt-costes/fig4_coste_personas.png)

---

## 8. El coste de no hacer nada

![Coste de la energía no servida](figuras-gantt-costes/fig2_coste_no_hacer_nada.png)

Cada año que el sistema sufra el déficit del plan, esa energía no servida tiene un precio oficial: **22.879 €/MWh** [MEDIDO, BOE-A-2025-14438]. Multiplicado por la energía no servida de cada año simulado:

| Año | Déficit (h) | Energía no servida | Coste |
|---|---|---|---|
| 2021 | 365 | 6.015 GWh | 138 G€ |
| 2022 | 596 | 10.422 GWh | 238 G€ |
| 2023 | 465 | 8.221 GWh | 188 G€ |
| 2024 | 665 | 12.235 GWh | 280 G€ |
| 2025 | 590 | 9.824 GWh | 225 G€ |

[MODELO, `reejecucion_completa_v3.json` × VOLL oficial]

![LOLE y EENS por año climático: cada año por encima del estándar de 1,5 h](graficos/fig15_lole_eens.png)

**El rango es 138-280 G€ al año.** Si la demanda sube a 480 TWh, el coste de un solo año es de **503 G€**.

![Coste acumulado por ruta](figuras-gantt-costes/fig6_coste_acumulado.png)

---

## 9. Lo que no se sabe

Declara lo que el informe no puede responder, sin maquillarlo:

1. **El motor es un agregado nacional.** No puede decir *dónde* está el déficit. Para un plan de emplazamientos es una limitación de primer orden: haría falta un modelo de flujo de potencia con la red real de 220/400 kV.
2. **No modela la red interna ni la estabilidad.** Ni inercia, ni reservas de servicio, ni rampas, ni congestión. Un sistema 100 % renovable necesita todo eso, y no se ve en un balance energético.
3. **Los plazos de la nuclear nueva son una estimación.** 11-18 años es el rango internacional para SMR y grandes reactores nuevos; España no tiene experiencia reciente que lo contradiga ni que lo confirme.
4. **La aceptación social no está modelada.** Los 30 GW no están sitiados: agua de refrigeración (la sequía de 2023 ya recortó 3 TWh), sismicidad y oposición local son decisiones políticas, no técnicas.
5. **Cinco años de clima no bastan.** El estándar de fiabilidad estacional usa 20-35 años; aquí se usan 5 (2021-2025). El LOLE resultante es una estimación con ese margen.
6. **El precio de 2035 depende de un supuesto.** El componente de energía (38 €/MWh) supone renovables con contratos por diferencias a ese precio. Si el mercado no baja ahí, la factura no baja.
7. **No hay tarifa industrial 2035 publicada.** Las cifras del §6.2 son una construcción declarada, no una predicción.

---

## 10. Qué decidir en 2026-2028

Las cinco decisiones que cambian el resultado:

1. **Prórroga nuclear (1,4 G€).** Sin ella, en 2035 no queda parque nuclear.
2. **Reserva de gas (9-18 G€).** Es lo único que llega en plazo. Si se rechaza, hay que aceptar cientos de horas de déficit o acelerar nuclear a cualquier coste.
3. **Permisos de red (2026).** Sin permiso en 2026, no hay red en 2034.
4. **Pilotos de hidrógeno y bombeo (2027).** No llegan a 2035 a escala, pero su coste decide si la ruta limpia es 540 o 1.150 G€.
5. **Cómo se paga la firmeza.** Un contrato por diferencias a 38 €/MWh o una subasta de capacidad. El diseño cambia quién paga.

**Qué haría cambiar de opinión:** un estudio de flujo de potencia con la red real que muestre dónde se congestiona; datos de precio a 20 años; una decisión sobre el emplazamiento de los 30 GW; y una revisión del factor de capacidad de la nuclear nueva con 75-80 % en vez de 83 %.

---

> **Qué no está en los anexos de este documento.** Las variantes nucleares (§8), el mercado y pagos (§9), las ubicaciones concretas (§5.3-5.7), el PNIEC (§11) y el análisis extendido de fiabilidad (§12) no se reproducen aquí: están en el informe técnico `plan-renovable-2035.pdf`. Los anexos de este documento llevan el balance cerrado, la metodología, las tablas de presupuesto y déficit, el catálogo de figuras y las fuentes.

## Anexo A. Metodología

**Principio: dato medido antes que supuesto.** Cada cifra se etiqueta [MEDIDO] o [MODELO].

**Herramientas.** Registro OpenInfraES (plantas, red, embalses, municipios, Natura 2000); datos oficiales de REE y MITECO para el balance anual; simulación propia en Python.

**La simulación [MODELO].** Despacho horario sobre 8.760 horas de clima ERA5 multi-año (2021-2025), en 22 localizaciones representativas, anclado a los factores de capacidad medidos 2025: eólica 20,8 %, FV 19,3 %, nuclear 83 %. Factor de calibración k≈1,19. Hidráulica con perfil estacional real por año (REE 2021-2025, aportación 18-35 TWh) y tope diario; almacenamiento (baterías, bombeo, termosolar, hidrógeno) con rendimiento de ida y vuelta explícito y cierre de estado de carga; importación y exportación con tope real (5 GW y 4 GW); respuesta de demanda de 0 a 10 GW.

**Rendimientos del almacenamiento.** Hidrógeno 40 %, baterías 88 %, bombeo 78 %, termosolar 85 %.

**Interconexión.** Tope de importación 5 GW y de exportación 4 GW, frente a los 15/8 GW que asumía la versión anterior. La interconexión real total es de ~7,7 GW (Francia ~2,8, Portugal ~4, Marruecos ~0,9), pero no es sostenida en una sola dirección.

**Lo que no se pudo usar.** Energy-Charts (series vacías o imposibles para España 2025-2026); ESIOS y ENTSO-E (sin credenciales); capas de recurso de viento e irradiancia en el registro propio (se resuelve con ERA5 calibrado).

## Anexo B. Balance cerrado

El balance cierra por identidad, a cero (residuo < 0,01 TWh):

**Generación + importaciones = demanda servida + pérdidas de almacenamiento + exportaciones + vertido**

| Término | Plan B (puente nuclear) | Plan A (sin nuclear) | Fuente / criterio |
|---|---|---|---|
| Generación (renovable + nuclear) | 513,0 | 566,8 | simulación ERA5 2021-2025 |
| + Importaciones | 3,6 | 2,6 | tope 5 GW |
| **= Suministro** | **516,6** | **569,4** |  |
| Demanda servida | 416,3 | 418,9 | 430 TWh − energía no servida |
| + Pérdidas de almacenamiento | 14,5 | 18,0 | H₂ 40 %, baterías 88 %, bombeo 78 %, CSP 85 % |
| + Exportaciones | 10,1 | 12,1 | tope 4 GW |
| + Vertido | 75,7 | 120,4 | excedente tras almacén y exportación |
| **= Uso** | **516,6** | **569,4** |  |
| **Residuo** | **−0,001** | **+0,000** | **cierra a cero** |

## Anexo C. Tablas completas

### C.1 Presupuesto del plan

| Partida | Cantidad | Mín (G€) | Máx (G€) | Fuente |
|---|---|---|---|---|
| Eólica terrestre nueva | 53 GW | 50.9 | 64.1 | IRENA 2024 TIC 960-1.210 €/kW (media 1.041 USD/kW × 1,08 USD/EUR) |
| Repowering eólico | 43 GW | 23.6 | 32.2 | estimación s/TIC IRENA |
| Solar FV utility | 67 GW | 42.9 | 57.0 | IRENA 2024 TIC 640-850 €/kW (media 691 USD/kW × 1,08 USD/EUR) |
| Baterías BESS | 180 GWh | 23.2 | 31.9 | BNEF 2025 ~140 USD/kWh / IRENA 2024 192 USD/kWh; 129-177 €/kWh |
| Bombeo (potencia) | 12 GW | 4.4 | 13.2 | BORALMAC2 real ~365 k€/MW / IDAE greenfield 1.100 k€/MW |
| Bombeo (energía) | 150 GWh | 5.4 | 22.5 | BORALMAC2 real ~36 k€/MWh / IDAE 150 k€/MWh |
| CSP c/almacén | 2,7 GW | 9.2 | 9.2 | IRENA 2024 TIC 3.400 €/kW (3.677 USD/kW × 1,08) |
| Electrolizadores H₂ | 25 GW | 40.0 | 40.0 | Enagás 2025: 1.600 €/kW (España) × 25 GW = 40 G€ |
| **Almacén H₂ (2.500 GWh)** | — | 25,0 | 125,0 | estimación propia |
| **Turbinas H₂ (45 GW)** | — | 27,0 | 54,0 | estimación propia |
| **Red (4.500 km + subestaciones)** | — | 3,0 | 5,2 | REE / estimación propia |
| **Total** |  | **254,6** | **454,3** | suma verificada |

### C.2 Déficit por año y escenario

| Año | B (h) | B EENS (GWh) | B coste (G€) | A (h) | A EENS (GWh) | A coste (G€) |
|---|---|---|---|---|---|---|
| 2021 | 365 | 6.015 | 138 | 272 | 4.772 | 109 |
| 2022 | 596 | 10.422 | 238 | 464 | 8.960 | 205 |
| 2023 | 465 | 8.221 | 188 | 357 | 6.540 | 150 |
| 2024 | 665 | 12.235 | 280 | 568 | 11.513 | 263 |
| 2025 | 590 | 9.824 | 225 | 443 | 8.212 | 188 |

### C.3 Componentes del precio en 2035 (plan B, moneda 2026)

| Componente | €/MWh |
|---|---|
| Energía (contratos + mercado) | 38 |
| Firmeza y almacenamiento | 38 |
| Red (transporte y distribución) | 33 |
| Cargos del sistema | 7 |
| Ajustes e inercia | 3 |
| Margen comercial | 10 |
| **Subtotal sin impuestos** | **129** |
| Impuesto especial (5,11 %) | 6,6 |
| IVA (21 %) | 28,5 |
| **Total con impuestos** | **164,1 €/MWh = 16,41 c€/kWh** |

[MODELO, componentes del precio de 2035]

### C.4 Mix de generación 2035

| Tecnología | GW 2035 | Generación TWh | Notas |
|---|---|---|---|
| Eólica terrestre | 130 | ≈240 | +96 GW vs 2025 (53 nuevas + 43 repowering), CF 20,8 % |
| Solar FV utility | 110 | ≈190 | +67 GW vs 2025, CF 19,3 % |
| Hidráulica | 16,8 | 18-35 + ≈5 pasada (variable, REE) | se mantiene |
| CSP con almacén | 5 | ≈4 | +2,7 GW |
| Nuclear (puente) | 7,1 | 52 | CF 83 %, hasta fin de vida |
| **Renovable total** | — | **≈486** | la servida y el vertido, en el anexo B |

## Anexo D. Catálogo de figuras

El catálogo lista las 30 figuras del documento completo: las 21 del informe técnico (`plan-renovable-2035.pdf`), 6 del Gantt y los costes, y 3 nuevas de la ruta sin nuclear. El PDF sencillo embebe 15 de ellas (4 mapas, 8 gráficos de costes y fiabilidad, 3 de la ruta sin nuclear). El resto está en el informe técnico.

| Figura | Contenido | Archivo |
|---|---|---|
| 1 | Desglose de demanda por impulsor | fig09_waterfall_demanda.png |
| 2 | Despacho semanal (semana crítica + estival) | fig16_despacho_semanal.png |
| 3 | Mix del escenario B recomendado | fig1_mix_2035.png |
| 4 | Estado de carga del H₂ a lo largo de 5 años | fig17_soc_h2.png |
| 5 | Resumen del almacenamiento | fig2_almacenamiento.png |
| 6 | Mapa de emplazamientos | fig18_mapa_sistema.png |
| 7 | Mapa de hubs H₂ | fig21_mapa_h2.png |
| 8 | Mapa de interconexiones | fig20_mapa_interconexiones.png |
| 9 | Mapa de corredores de bombeo | fig19_mapa_corredores.png |
| 10 | Cobertura de la brecha estacional (obra nueva) | fig_obra_nueva.png |
| 11 | CAPEX por partida y rutas de firmeza | fig10_capex_rutas.png |
| 12 | Sensibilidad del presupuesto | fig7_sensibilidad.png |
| 13 | CAPEX y EENS por variante nuclear | fig3_nuclear_escenarios.png |
| 14 | Curva de duración del mercado (OMIE) | fig12_omie_duracion.png |
| 15 | Pila de ofertas (día típico) | fig4_omie_7dias.png |
| 16 | Comparación de mecanismos de mercado | fig5_mecanismos.png |
| 17 | Desglose de la factura 2035 | fig6_factura.png |
| 18 | Comparación con el PNIEC | fig11_pniec_hueco.png |
| 19 | LOLE y EENS por año climático | fig15_lole_eens.png |
| 20 | Sensibilidad a la respuesta de demanda | fig14_dr.png |
| 21 | Barrido de almacenamiento de H₂ | fig13_h2_barrido.png |
| G1 | Gantt 2026-2040 con CAPEX y ruta crítica | fig1_gantt_2026_2040.png |
| G2 | Coste de la energía no servida por año | fig2_coste_no_hacer_nada.png |
| G3 | Coste por sector industrial | fig3_coste_empresas.png |
| G4 | Factura de una casa | fig4_coste_personas.png |
| G5 | Esfuerzo energético por decil de renta | fig5_coste_deciles.png |
| G6 | Coste acumulado por ruta | fig6_coste_acumulado.png |
| N1 | Sobrecapacidad renovable: LOLE y GW a instalar | fig_renovable_sobrecapacidad.png |
| N2 | Almacenamiento sin nuclear nueva: LOLE según el tamaño | fig_almacenamiento_sin_nuclear.png |
| N3 | Recarga del almacén durante la calma invernal | fig_recarga_calma.png |

## Anexo E. Fuentes

**Oficiales (MEDIDO).** REE, Informe del Sistema Eléctrico 2025 e Informe Renovables 2025; MITECO, Estadística 2025 y ENPE 2024; CNMC, Circular 7/2025 y tarifas 2.0TD de 2026 (Orden TED/1524/2025); BOE-A-2025-14438, Resolución de 7-jul-2025 (estándar de fiabilidad y valor de la energía no servida); BOE-A-2026-17756 (prórroga de Almaraz, Ascó, Cofrentes, Vandellós y Trillo); CSN; IDAE (BORALMAC); Enagás (observatorio del hidrógeno 2025); Eurostat nrg_pc_204 y nrg_pc_205, 2026-S1; INE, Encuesta de Presupuestos Familiares 2024.

**Simulación y modelos propios (MODELO).** Perfiles horarios ERA5 2021-2025 (Open-Meteo archive-api); despacho horario con almacenamiento, hidrógeno, importación/exportación y respuesta de demanda; motor `sim_v3.py` (hidro estacional por año, REE 2021-2025, aportación 18-35 TWh); `reejecucion_completa_v3.json` (matriz v3: configs B/B+/A/stress, DR 0-20 GW, demanda 400/430/480 TWh, barrido nuclear 15-40 GW, rutas); `reejecucion_extra_v3.json` (×2,2/×2,5/×2,8/×3 almacén moderado, F5b/F5c, balance 2025); `hidro_estacional.json` (perfiles mensuales REE 2021-2025); `resultados_v2.json` (matriz histórica v2); `escenarios_corregidos.json`; `presupuesto_v2.json` (11 partidas, total 254,6-454,3 G€); `sweep_f5.json` (barrido de firmeza v2, 11 configuraciones × 5 años); `ruta-sin-nuclear.md` (barrido de 36 configuraciones sin nuclear nueva, sobrecapacidad renovable ×2,0-×3,0, desalación y escenarios de nuclear existente).

**Descartadas.** Energy-Charts (datos imposibles); ESIOS y ENTSO-E (sin acceso).

## Anexo F. Glosario

- **LOLE:** horas al año en que se espera que la demanda supere la oferta disponible.
- **EENS:** energía que no se sirve (GWh).
- **VOLL:** valor de la energía no servida; el precio oficial que la ley fija para cuantificar un corte.
- **Calma renovable:** periodo con poco sol y poco viento durante el que la generación renovable cae.
- **Firmeza:** capacidad que está disponible cuando hace falta, no la que hay instalada.
- **CfD (contrato por diferencias):** contrato que fija un precio y liquida la diferencia con el mercado.
- **Vertido:** energía que se produce y no se puede absorber ni almacenar.
- **SMR:** reactor modular pequeño.
- **CCGT:** ciclo combinado de gas; planta que quema gas y aprovecha el calor de escape.
- **Peaje:** lo que se paga por usar la red (transporte y distribución).
- **2.0TD:**tarifa de dos periodos de potencia (contratada y consumida) desde 2026.

---

*Documento compuesto el 6 de diciembre de 2026. Todas las cifras salen de los documentos fuentes del proyecto o de registros oficiales citados. Ninguna cifra es «oficial» por sí misma: es ingeniería propia sobre datos medidos y modelo. Antes de comprometer dinero, validar con datos horarios reales y un estudio de red.*
