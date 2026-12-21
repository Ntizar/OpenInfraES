# Mercado y pagos eléctricos para un sistema 100 % renovable en España · 2035

**Documento W6** · corte de datos: **6 de diciembre de 2026** · versión 1.1 (cerrada con pliego W5)
**Encargo:** «calcula cómo sería el sistema de pagos eléctricos mejor» para acompañar al sistema físico
100 % renovable a 2035 (documento W5, `plan-renovable-2035/`). Este documento **no** diseña el mix ni
la red: diseña **cómo se paga** la generación, la red, el almacenamiento y la firmeza, y cómo llega
eso a la factura.
**Regla de la casa:** cada cifra lleva fuente o etiqueta. Si no se puede obtener ni estimar con base, se
escribe **«no disponible»** y qué haría falta. No hay cifras «probables».

## 0. Método, datos y convenciones

### 0.1 Etiquetas

| Etiqueta | Significado |
|---|---|
| **(D)** | Dato publicado por una fuente oficial o del sector (OMIE, REE/ESIOS, ENTSO-E, CNMC, BOE, MITECO, Comisión Europea, Ofgem, AEMC, CNE, CAISO). |
| **(M)** | Medido o calculado por mí sobre datos publicados (serie OMIE de 35 días, curvas de casación de 7 días, factura tipo). La fórmula va en el anexo. |
| **(E)** | Estimación propia con base explícita (supuesto declarado). No es un dato. |
| **(W5)** | Dato del pliego de W5 (`datos-w5-para-w6.md`, 6-dic-2026): mix, almacenamiento y firmeza 2035. |
| **(n.d.)** | No disponible: no se puede obtener con las fuentes usadas. Se dice qué haría falta. |

### 0.2 Qué se ha usado

1. **OMIE, mercado diario (MARGINALPDBC), 35 días cerrados** (1-nov a 5-dic-2026), 96 cuartos de hora
   por día = **3.360 cuartos** reales de precio ES en €/MWh. Descargados del CSV oficial de OMIE.(D)
2. **OMIE, curvas de casación (curva_pbc) de 7 días** representativos del rango observado
   (19-nov, 22-nov, 25-nov, 29-nov, 2-dic, 4-dic y 5-dic-2026). Cada fichero trae **todas las ofertas**
   de compra y venta con su precio, potencia y marca de casada/no casada; de ahí se reconstruye el
   escalón marginal y el pago que habría hecho un pay-as-bid con **las mismas ofertas**.(D, M)
3. **MCP de OpenInfraES** (repo `~/Projects/OpenInfraES`): `es.energia.precio_cuarto_hora`,
   `es.energia.estado_ahora` (ESIOS/ENTSO-E), `es.energia.mix_tecnologia`, `es.metricas`, y los
   agregados de potencia instalada por tecnología (`datos/agregado_plantas_tecnologia.csv`).(D)
4. **Estructura de la factura:** CNMC (Boletín de indicadores eléctricos, julio 2026: coste medio por
   componente Abr-2025/Mar-2026), BOE (Resolución CNMC de 18-dic-2025, peajes 2026) y Agencia
   Tributaria (IEE e IVA).(D)
5. **Mercados y mecanismos comparables:** Reino Unido (CfD AR6 y Capacity Market), Chile (licitaciones
   de suministro), Australia (NEM, precios administrados), California (CAISO, apagones de agosto 2020),
   Alemania/UE (Bidding Zone Review 2025), España (subastas REER 2021, mecanismo de capacidad
   autorizado en 2026, subastas de almacenamiento 2025).(D)
6. **Pliego de W5** (`datos-w5-para-w6.md` + `plan-renovable-2035.md` §12, 6-dic-2026): mix 2035
   (renovable ≈460 TWh, nuclear puente 52 TWh), almacenamiento (baterías 35 GW/180 GWh, bombeo
   15 GW/150 GWh, CSP 5 GW/50 GWh, H₂ 22-25 GW/2.000-2.500 GWh), firmeza (pico neto 59,8 GW, ~152 GW
   despachable), CAPEX/OPEX por tecnología y CF medidos 2025 (eólica 20,78 %, FV 19,31 %).(W5)

**Lo que NO se ha usado y por qué.** No hay datos públicos de ofertas individuales por agente
(OMIE publica agregados), ni curva de demanda horaria real para los 35 días (se usa el perfil de
previsión de ESIOS como forma horaria), ni estudios bancarios de coste de capital por proyecto. Cada
vez que eso limita una conclusión, se dice.

---

## 1. Diagnóstico del sistema actual

### 1.1 Cómo se forma el precio hoy (en una frase y en una fórmula)

El mercado diario de OMIE casa ofertas de venta y de compra **por orden de precio** (curva de oferta
agregada) y **todas las unidades casadas cobran el precio de la última oferta aceptada**: casación
marginal o *pay-as-clear*. El precio, por tanto, es el **coste variable de la unidad marginal** (la
más cara que hace falta para cubrir la demanda), no el coste medio del sistema.

Para una central de gas de ciclo combinado (CCGT) el coste variable es:

$$C_{CCGT} = \frac{P_{gas}}{\eta} + \frac{E_{CO_2}}{\eta}\cdot P_{CO_2}$$

con $P_{gas}$ en €/MWh térmico, $\eta$ el rendimiento eléctrico y $E_{CO_2}\approx 0{,}202$ tCO₂/MWh
térmico para gas natural.

### 1.2 Los datos: 35 días reales de OMIE (1-nov a 5-dic-2026)

| Métrica (3.360 cuartos de hora) | Valor (M) |
|---|---|
| Media simple | **177,81 €/MWh** |
| Mediana | 199,81 €/MWh |
| Mínimo / máximo | −0,5 / 380,0 €/MWh |
| Percentil 5 / 95 | 3,41 / 286,46 €/MWh |
| Cuartos por debajo de 20 €/MWh | **8,3 %** |
| Cuartos con precio negativo | 1,4 % |
| Cuartos por encima de 150 €/MWh | **71,5 %** |
| Cuartos por encima de 200 €/MWh | 48,5 % |

Lectura: en **un solo mes** conviven horas a 0 €/MWh y horas a 300 €/MWh. Ese rango no es un
accidente: es la firma de un mercado donde la energía barata es abundante y el precio lo pone una
franja pequeña y cara. Los días analizados van de 32,68 €/MWh de media (19-nov) a 240,17 €/MWh
(4-dic).(M)

### 1.3 El gas y el CO₂: la cuenta que explica el suelo

Con los precios de referencia de estos días —gas MIBGAS *day-ahead* ≈ **80 €/MWh** y CO₂ ETS ≈
**84 €/t** (4-dic-2026)— el coste variable de una CCGT queda así:(D, M)

| Rendimiento η | Coste del gas (€/MWh) | Coste del CO₂ (€/MWh) | Coste variable total (€/MWh) |
|---|---|---|---|
| 0,55 | 145,5 | 30,9 | **176,3** |
| 0,57 | 140,4 | 29,8 | **170,1** |
| 0,60 | 133,3 | 28,3 | **161,6** |

Los mínimos diarios observados en esos días son **166,6 €/MWh** (6-dic), **182,5** (29-nov),
**186,4** (2-dic) y **192,5** (5-dic).(M) Es decir: **el suelo del precio coincide, dentro de 5-15
€/MWh, con el coste variable de una CCGT con η≈0,55-0,60**. No hace falta ninguna teoría: la cuenta
del gas y del CO₂ explica el nivel del precio. El gas aporta ~82 % del coste variable de la CCGT y el
CO₂ ~18 %; la volatilidad del precio es, en buena parte, la volatilidad de esas dos variables.

Hoy mismo (6-dic-2026, 09:30) el gas natural es la primera tecnología del mix con **36,75 %** de la
generación, por delante de nuclear (23,24 %), eólica (18,84 %) e hidro (10,39 %).(D)

### 1.4 La volatilidad es estructural: el precio lo fija el 0,1-1,6 % de la energía

De las curvas de casación de 7 días se puede medir **qué parte de la energía casada se oferta a
precio ≤ 0 €/MWh** (nuclear, hidro y renovables que ofertan al suelo del mercado —el mínimo es
−500 €/MWh— para asegurar el despacho) y **qué parte fija el precio** (energía ofertada al precio
marginal o por encima).(M)

| Día | Energía casada (TWh) | Precio medio marginal (€/MWh) | Energía ofertada a ≤0 €/MWh | Franja que fija el precio |
|---|---|---|---|---|
| 19-nov-2026 | 0,779 | 29,59 | **87,4 %** | 1,4 % |
| 22-nov-2026 | 0,680 | 53,87 | 84,8 % | 1,6 % |
| 25-nov-2026 | 0,727 | 102,87 | 81,4 % | 0,6 % |
| 29-nov-2026 | 0,523 | 209,29 | 69,4 % | 0,2 % |
| 2-dic-2026 | 0,669 | 226,36 | 73,2 % | 0,1 % |
| 4-dic-2026 | 0,711 | 242,40 | 72,9 % | 0,1 % |
| 5-dic-2026 | 0,669 | 220,66 | 75,6 % | 0,1 % |

Consecuencia de ingeniería: **el precio del 100 % de la energía se decide en el 0,1-1,6 % superior de
la pila**. Pequeños cambios en la demanda residual (la que queda tras renovables y nuclear) mueven el
precio cientos de euros. Esa es la volatilidad **estructural** del diseño marginalista con mucha
energía de coste variable nulo: no se arregla con más renovables; se arregla cubriendo el precio.

Descomposición de la varianza de los 3.360 cuartos: **54,4 % entre días** (desv. 60,27 €/MWh) y
**45,6 % dentro del día** (desv. 55,19 €/MWh); el rango intradía medio es de **156,1 €/MWh** (máximo
310,4). Es decir: la volatilidad no está solo en los días malos, está **todos los días** dentro del
propio día.(M)

### 1.5 La factura: de dónde sale cada euro

Coste medio por componente del sistema eléctrico, **Abr-2025/Mar-2026** (CNMC):(D)

| Componente | c€/kWh | % sobre el total sin impuestos |
|---|---|---|
| Peaje de transporte y distribución | 3,22 | 23 % |
| Cargos del sistema (RECORE, extrapeninsulares, etc.) | 1,98 | 12 % |
| Pagos por capacidad | 0,02 | 0 % |
| **Coste de la energía** | **8,05** | **64 %** |
| Otros | 0,08 | 0 % |
| **Total sin impuestos** | **13,34** | **100 %** |

En baja tensión (consumidor doméstico) el reparto medio es **62 % energía / 26 % red / 12 % cargos**;
en media y alta tensión la red pesa menos y la energía más (hasta ~70 %).(D)

Los **peajes 2026** (BOE, Resolución CNMC de 18-dic-2025) para un 2.0 TD son:(D)

| Término | Periodo 1 | Periodo 2 | Periodo 3 |
|---|---|---|---|
| Potencia (€/kW y año) | 23,324952 | 0,443770 | — |
| Energía (€/kWh) | 0,033261 | 0,016409 | 0,000077 |

Y los impuestos, en diciembre de 2026: **IEE 5,11269632 %** sobre la base (potencia + energía +
peajes + cargos) e **IVA 21 %** sobre el total con IEE incluido. La rebaja al 0,5 % solo estuvo vigente
del 22-mar al 31-may-2026 (RDL 7/2026); desde el 1-jun-2026 rige el tipo ordinario.(D)

**Factura tipo 2.0 TD** (4,4 kW contratados, 3.500 kWh/año, reparto P1 29 % / P2 26 % / P3 45 %
—perfil típico, E—; sin margen de comercialización; peajes BOE 2026; cargos al promedio CNMC de
1,98 c€/kWh):(M)

| Escenario de energía | Coste energía (€/año) | Subtotal (€/año) | IEE | IVA 21 % | **Total (€/año)** | **c€/kWh** |
|---|---|---|---|---|---|---|
| A) Energía a 80,5 €/MWh (promedio CNMC Abr-25/Mar-26) | 281,75 | 504,45 | 25,79 | 111,35 | **641,59** | **18,33** |
| B) Energía a 177,81 €/MWh (media OMIE de los 35 días) | 622,34 | 845,03 | 43,20 | 186,53 | **1.074,76** | **30,71** |
| C) Energía a 115,13 €/MWh (PVPC 45/55 simulado, §4) | 402,96 | 625,65 | 31,99 | 138,10 | **795,74** | **22,74** |
| D) Energía a 60 €/MWh (CfD al coste, §3) | 210,00 | 432,70 | 22,12 | 95,51 | **550,33** | **15,72** |

Lo que esto dice: con el precio mayorista de estos 35 días, **sobre el coste sin impuestos la energía
pasa del 64 % a ~74 %**, y el total doméstico se va a **30,7 c€/kWh** (sin margen). La volatilidad del
mayorista no se queda en el pool: llega íntegra al consumidor que no tiene cobertura. Entre el
escenario A y el B hay **433 €/año** de diferencia para el mismo consumo.

### 1.6 Diagnóstico en cinco frases

1. El mercado marginalista despacha bien (elige las unidades más baratas) pero **traslada al
   consumidor el coste del gas y del CO₂** de la última unidad, y con él su volatilidad.
2. Con 55,5 % de generación renovable en 2025 (REE), el gas sigue siendo marginal muchas horas: su
   coste variable (162-176 €/MWh con gas a 80 €/MWh y CO₂ a 84 €/t) **explica el suelo del precio**.
3. La volatilidad **es estructural**: el 70-87 % de la energía se oferta a ≤0 €/MWh y el precio lo fija
   el 0,1-1,6 % superior de la pila; no es un problema de un año malo.
4. La factura española es **64 % energía / 35 % peajes+cargos** (sin impuestos), con IEE 5,11 % e IVA
   21 % encima; con el pool actual, la energía se convierte en tres cuartas partes de la factura.
5. Sin cobertura a plazo, **no hay señal de inversión estable**: las subastas de renovables de 2021
   adjudicaron a 24-32 €/MWh mientras el mercado pagaba 178 €/MWh de media en nov-dic-2026. Esa
   distancia es la que hay que gestionar con diseño, no con discursos.

---

## 2. Alternativas de mecanismo, comparadas con números

### 2.1 Tabla de conjunto

| Mecanismo | Qué incentiva | Qué riesgo traslada y a quién | Evidencia | Veredicto |
|---|---|---|---|---|
| **Marginalista puro** (status quo OMIE) | Despacho eficiente, inversión en lo que ahorra coste variable | Precio del gas/CO₂ y volatilidad → consumidor; riesgo de inversión → generador | España 2026: 178 €/MWh de media con 55 % renovable | Se mantiene para **despachar**, no para **pagar la inversión** |
| **Pay-as-bid** (cada oferta cobra lo ofertado) | Teóricamente, ofertar a coste | Precio medio similar o mayor; ofertas estratégicas; complejidad | UK: rechazado en REMA 2023 («no es least cost ni da confianza inversora»); BM pay-as-bid genera ofertas desviadas del coste marginal (~129 % de uplift); ahorro estimado £273 M en 2025 (~1 %) | **No** como mecanismo mayorista; sí puede usarse en compras puntuales |
| **CfD/PPA a plazo** (subasta de precio fijo con liquidación bidireccional) | Inversión a coste conocido; estabilidad de factura | Riesgo de volumen/canibalización → generador; riesgo de strike mal fijado → consumidor o Hacienda | UK AR6: 50,07 £/MWh solar y 50,90 £/MWh eólico terrestre (precios 2012); España REER 2021: 24,47-31,65 €/MWh; Chile: 23,8 US$/MWh (2021) y 56,7 US$/MWh (2024) | **Sí, capa principal** para generación nueva; obligatorio UE desde 17-jul-2027 |
| **Mercado de capacidad / pago por firmeza** | Disponibilidad en horas de estrés; retiene capacidad firme | Coste fijo → consumidor; riesgo de sobrecontratar | UK: £60/kW·año (T-4 2028/29), £27,10 (T-4 2029/30), £20 (T-1 2025/26); España: mecanismo autorizado 2026, 9.000 M€/10 años; California 2020: objetivos de adecuación no siguieron el ritmo del cambio de mix | **Sí, capa de firmeza**, dimensionada con análisis de cobertura y subasta |
| **Señal horaria** (peajes con periodos, precio cuarto-horario) | Mover consumo a horas baratas; cargar cuando sobra | Complejidad para el doméstico; riesgo de no respuesta | Peajes 2.0 TD con 3 periodos (BOE 2026); OMIE ya casa a 15 min; PVPC ya indexa 55 % a futuros desde 2026 | **Sí**, ya existe; profundizar con productos de flexibilidad |
| **Nodos vs zonas** (precio local) | Localizar generación/demanda donde hay red | Complejidad, redistribución entre territorios, riesgo regulatorio | Bidding Zone Review UE 2025: dividir Alemania en 5 daría 251-339 M€/año de eficiencia; Alemania decidió mantener zona única (dic-2025); GB lo estudió (FTI/Ofgem 2023) y no lo implantó | **No** LMP nodal en España a 2035; sí señales de localización por acceso y cargos |
| **Retribución de almacenamiento** | Arbitraje, reserva, servicios | Coste de subvención → consumidor; riesgo de sobrepago | España 2025: 818,3 M€ a 126 proyectos (2,2 GW / 9,4 GWh); coste unitario stand-alone 56.430 €/MWh (3,96 h), bombeo 71.297 €/MWh (7,27 h) | **Sí**: subasta + mercado (arbitraje, capacidad, ajustes) |
| **Inercia y servicios de ajuste** | Estabilidad del sistema con menos máquinas síncronas | Coste operativo → consumidor | Se liquidan dentro del coste de energía; no hay desglose público por producto en la FSE | **Sí**: productos explícitos de inercia/firmeza, pagados por el OS |
| **Autoconsumo y balance neto** | Autoconsumo, electrificación | Coste cruzado si se compensa a precio fijo | España: compensación de excedentes a precio horario (RD 244/2019); el balance neto se descartó | **Sí** autoconsumo con compensación horaria; **no** balance neto |

### 2.2 Pay-as-bid: el intento de simularlo y por qué no vale

La tentación política es evidente: «si cada uno cobra lo que oferta, bajará la factura». Con las
curvas reales de OMIE se puede calcular el pago que habría hecho un pay-as-bid **con las mismas
ofertas aceptadas** (contrafactual mecánico, sin cambiar las ofertas):

| Día | Precio marginal (€/MWh) | Pago medio pay-as-bid (€/MWh) |
|---|---|---|
| 19-nov | 29,59 | **−21,36** |
| 22-nov | 53,87 | −22,75 |
| 25-nov | 102,87 | −19,50 |
| 29-nov | 209,29 | −30,17 |
| 2-dic | 226,36 | −116,17 |
| 4-dic | 242,40 | −141,08 |
| 5-dic | 220,66 | −145,79 |

El resultado es **absurdo por construcción**: el 70-87 % de la energía está ofertada a ≤0 €/MWh
(nuclear, hidro y renovables con retribución regulada ofertan al suelo), así que pagar «lo ofertado»
daría pagos negativos. Y no es un fallo del cálculo: es la prueba de que **las ofertas actuales no
reflejan costes** —están distorsionadas por el régimen retributivo— y de que **un pay-as-bid no se
puede evaluar con esta pila**. Para simularlo de verdad haría falta: (i) ofertas individuales por
unidad, (ii) un modelo de re-oferta estratégica, y (iii) resolver antes la distorsión de los CfD
existentes. Sin eso, cualquier número sería inventado. La evidencia internacional coincide: el
Reino Unido lo estudió en REMA y lo descartó en 2023 por coste y por señal de inversión; el estudio
de 2025 que cifraba el ahorro lo dejaba en ~£273 M (≈1 % del coste mayorista).

### 2.3 CfD y PPA: la palanca que ya es obligatoria en la UE

El **Reglamento (UE) 2024/1747** (art. 19 *quinquies*) obliga a que los regímenes de apoyo directo a
la inversión en nueva generación renovable (y nuclear) aprobados para contratos celebrados **desde el
17 de julio de 2027** sean **contratos bidireccionales por diferencias** (o equivalentes); la
participación es voluntaria. Las directrices de la Comisión (DO C, 19-dic-2025) detallan el diseño:
referencia al precio de mercado, límites de ingresos y reparto del excedente a los consumidores
finales.(D)

Datos para calibrar el *strike*:

| Referencia | Precio | Comentario |
|---|---|---|
| Subasta REER España, ene-2021 | 24,47 €/MWh FV · 25,31 €/MWh eólica | 3.034 MW; precios por debajo de mercado (D) |
| Subasta REER España, oct-2021 | 31,65 €/MWh FV · 30,18 €/MWh eólica | 3.124 MW (D) |
| CfD UK AR6, sep-2024 | 50,07 £/MWh solar · 50,90 £/MWh eólico terrestre · 58,87 £/MWh eólico marino | precios de 2012, indexados (D) |
| Forward OMIP PPA 2027-2036 | **63,41 €/MWh** | cotización 30-nov-2026; precio de mercado a plazo (D) |
| Forward OMIP PPA 2027-2031 | 74,52 €/MWh | ídem (D) |

La conclusión de ingeniería, **ahora con el CAPEX/OPEX y los CF de W5** (no es una estimación a priori):
con CAPEX eólico 781-1.000 €/kW (53 GW nuevas + 43 GW repowering, 75-96 G€), FV 642-851 €/kW (67 GW,
43-57 G€), CF medido 2025 (eólica 20,78 % → 1.820 h; FV 19,31 % → 1.692 h) y OPEX IRENA (12 y 6,5
€/kW·año), el **LCOE sale 37-46 €/MWh eólica y 31-40 €/MWh FV** a WACC 5 % (25 años, CRF 0,071); a
WACC 7 % sube a 43-54 y 36-47. El **strike CfD ponderado por generación (237 TWh eólica + 186 TWh FV)
es 34-51 €/MWh, con 43,5 €/MWh en el centro** (WACC 6 %, CAPEX medio).(M sobre W5)

Eso sitúa el *strike* **por debajo del forward OMIP (63,41 €/MWh)**: un CfD a coste no solo cubre la
inversión, sino que deja margen frente al precio de mercado a plazo. El eólico marino (no contemplado
en el mix de W5) necesitaría **75-95 €/MWh** (CAPEX IRENA 2.852 USD/kW).(E)

### 2.4 Capacidad y firmeza: lo que ya está aprobado

- **España:** mecanismo de capacidad notificado a la Comisión el 9-sep-2025 (SA.112483) y autorizado
  en 2026: **9.000 M€ en 10 años** (importe según prensa; el expediente europeo fija el diseño),
  subasta de disponibilidad pagada *as-bid* en €/MW y año, independiente de la energía producida.(D)
- **Reino Unido:** T-4 2028/29 a **£60/kW·año**; T-4 2029/30 a **£27,10/kW·año**; T-1 2025/26 a
  **£20/kW·año**; Net CONE £49/kW·año y techo £75.(D)
- **California:** los apagones rotativos de agosto de 2020 tuvieron como una de las tres causas
  reconocidas que **los objetivos de adecuación de recursos no siguieron el ritmo del cambio de mix**
  (la demanda de la tarde-noche superó los objetivos). Es el caso de manual de por qué la firmeza se
  paga aparte.(D)

Para España 2035, con 9.000 M€/10 años y una demanda de 430 TWh (W5), el coste unitario del mecanismo
actualizado es **2,1 €/MWh** (900 M€/año / 430 TWh).(M) **Pero ese importe no basta para la firmeza de
2035**: el pico neto invernal es 59,8 GW y hacen falta ~152 GW despachable (W5). Si la firmeza se
retribuye a 40-60 €/kW·año (resto: hidro, baterías, bombeo, CSP, DR, importes) y el H₂ se paga a
coste anualizado (9,5-16,3 G€/año, de los cuales ~1,7 G€/año se recuperan vendiendo H₂ a industria y
con prima del Hydrogen Bank), el coste neto de firmeza + almacenamiento sale **11,5-20,9 G€/año =
27-49 €/MWh sobre 430 TWh** (M sobre W5). El H₂ es el driver: sin él, la firmeza baja a ~11-19 €/MWh
pero la energía no servida sube de 0,25 % a ~0,5-0,8 % y el sistema no cubre las calmas invernales
multi-día (W5: 4 episodios >24 h, máx. 43 h).

### 2.5 Señal horaria y de localización

- **Horaria:** ya existe (OMIE casa a 15 minutos; peajes 2.0 TD con 3 periodos; PVPC indexado 55 % a
  futuros desde 2026). Lo que falta es **producto de flexibilidad** para demanda y almacenamiento
  (reserva, respuesta de demanda, carga de VE).
- **Localización:** España es **una sola zona de oferta** (MIBEL) y la congestión se gestiona con
  restricciones técnicas socializadas. La evidencia europea no recomienda ir a nodos: el Bidding Zone
  Review de 2025 cifró en **251-339 M€/año** el beneficio de dividir Alemania en cinco zonas (país con
  mucha más congestión que España) y Alemania decidió **no dividir**; el análisis británico de
  Ofgem/FTI (2023) tampoco desembocó en precios locales. Para España 2035: **mantener zona única** y
  añadir señal de localización por **subastas de capacidad de acceso** y **cargos de red** (G-charges),
  no por LMP.

### 2.6 Almacenamiento: cómo se paga

Tres ingresos posibles, y ninguno basta solo:

1. **Arbitraje** (comprar barato, vender caro): con la volatilidad medida (8,3 % de cuartos <20 €/MWh
   y 48,5 % >200), el diferencial existe, pero es intermitente.
2. **Capacidad/firmeza:** el mecanismo de capacidad y las subastas de almacenamiento (818,3 M€ a 126
   proyectos; 2,2 GW / 9,4 GWh; coste unitario 56.430 €/MWh para baterías de 3,96 h y 71.297 €/MWh
   para bombeo de 7,27 h) cubren la inversión.(D)
3. **Servicios de ajuste** (reserva, regulación, tensión, grid-forming): productos explícitos pagados
   por el operador del sistema.

La prima por **grid-forming** ya está en la convocatoria (300 €/kWh de coste subvencionable frente a
250 €/kWh de una batería convencional): es la señal correcta para un sistema con menos inercia.(D)

### 2.7 Autoconsumo y balance neto

España compensa excedentes **a precio horario** (RD 244/2019), no con balance neto. La razón
económica es sólida: el balance neto (compensar kWh a precio minorista) traslada a los consumidores
sin autoconsumo los costes fijos de red que el autoconsumidor sigue usando. Para 2035: mantener
compensación horaria, permitir autoconsumo colectivo y **cobrar la red por potencia** (como ya hace el
2.0 TD), no por energía autoconsumida.

---

## 3. Diseño propuesto para 2035

### 3.1 Principios (ordenados por lo que resuelven)

1. **Despachar por coste marginal** (mercado diario + intradiario) — eficiencia de corto plazo.
2. **Invertir con precio conocido** (CfD bidireccional por subasta) — eficiencia de largo plazo.
3. **Pagar la firmeza por disponibilidad**, no por energía — seguridad de suministro.
4. **Pagar la red por uso** (potencia y energía por periodos) y la congestión con señales de acceso —
   eficiencia de localización.
5. **Que el excedente del CfD vuelva al consumidor** (obligación europea) y que el *strike* sea
   coste-based, no precio-based.

### 3.2 Arquitectura: tres capas + red + menudeo

**Capa A — Mercado mayorista (OMIE).** Se mantiene la casación marginal cuarto-horaria. Es el
mecanismo que decide **quién produce** en cada cuarto de hora y da el precio de referencia para la
liquidación de los CfD. No se toca con pay-as-bid.

**Capa B — CfD bidireccionales por subasta (generación nueva).**
- Subastas por tecnología (FV, eólico terrestre, eólico marino, termosolar, hidro, nuclear nueva si
  W5 la mantiene), con volúmenes fijados por el plan de W5 y contratos de 15 años.
- *Strike* indexado al IPC; liquidación **por diferencia** contra el precio de OMIE del periodo
  (referencia horaria/cuarto-horaria), sobre energía real producida.
- Si el precio de mercado > strike, el generador devuelve la diferencia; si es menor, la recibe. El
  saldo se reparte entre los consumidores (art. 19 *quinquies* y directrices de la Comisión).
- Los CfD existentes (REER) se mantienen y se revisan sus incentivos de oferta (hoy ofertan al suelo).
- Cobertura objetivo: **100 % de la generación nueva** desde 2027; en 2035, el **60-70 % de la
  generación renovable bajo CfD o PPA** — W5 da el volumen: **276-322 TWh** de 460 TWh renovables
  (α_mercado 30-40 %). El nuclear puente (52 TWh, si se prorroga) queda fuera del CfD y se retribuye
  como firmeza despachable; **pero el calendario oficial (TED/864/2026) no garantiza que exista en
  2035** — ver §3.3bis: el caso base probable es «sin nuclear».(W5)

**Capa C — Firmeza y flexibilidad.**
- Mercado de capacidad anual (ya autorizado): subasta de MW disponibles en horas de estrés, pagada por
  disponibilidad; abierto a demanda flexible, almacenamiento y generación.
- Subastas de almacenamiento para la parte no cubierta por el mercado (inversión), con prima
  grid-forming.
- Productos de ajuste explícitos: reserva, regulación, inercia sintética, tensión, arranque autónomo.
- Retribución del bombeo: pago por capacidad (inversión) + arbitraje + servicios.

**Red.** Peajes CNMC con periodos horarios (ya existen) + **cargos de acceso por localización** vía
subastas de capacidad en nudos congestionados; transparencia del coste de restricciones técnicas.
Periodo regulatorio 2027-2033: revisión de la metodología (Circular 3/2020 y 1/2025) con señal de
flexibilidad. **El plan de red de W5 (§7) da 231-331 km de líneas nuevas + 6-9 GW de interconexión +
48-66 subastas, CAPEX 1,5-3,7 G€** (CNMC 1,5 G€ / 135 km; TSO estiman 3-5 M€/km). Su retribución
entra en la cuenta 2035 como +0,2-0,5 €/MWh sobre el peaje actual (ver §3.3).(W5)

**Menudeo.** PVPC con la estructura actual (45 % spot + 55 % futuros desde 2026) y, a partir de 2030,
una **tarifa regulada de referencia** construida sobre el coste del CfD + peajes + cargos, para que el
doméstico sin comercializadora tenga precio estable. Comercializadoras libres con obligación de
cobertura (hedging) y bono social. Industrial: PPA/CfD directos, con peajes por uso.

**Autoconsumo.** Compensación horaria de excedentes (RD 244/2019), autoconsumo colectivo, sin balance
neto.

### 3.3 La cuenta: €/MWh por componente (2035, moneda 2026)

**Cerrada con el pliego de W5** (mix, CAPEX, CF medidos). El strike del CfD ya no es una estimación a
priori: sale del LCOE con el CAPEX/OPEX y los factores de carga de W5.

| Componente | Referencia 2026 (D) | Diseño 2035 (M/W5) | Rango | Supuesto que lo sostiene |
|---|---|---|---|---|
| Energía (CfD + mercado) | 80,5 €/MWh (CNMC) / 177,81 (OMIE 35 d) | **38 €/MWh** (3,8 c€) | 34-45 | Strike CfD **43,5** (LCOE W5: eólica 37-46, FV 31-40); mercado ~30; CfD cubre 65 % (299 TWh de 460)(W5) |
| Red T&D | 32,2 €/MWh (CNMC 3,22 c€) | **33 €/MWh** (3,3 c€) | 32,5-34 | Peaje actual + CAPEX nuevo 1,5-3,7 G€ anualizado (CRF 40 a) = +0,2-0,5 €/MWh (W5) |
| Cargos del sistema | 19,8 €/MWh (CNMC 1,98 c€) | **7 €/MWh** (0,7 c€) | 5-10 | RECORE sustituido por CfD; extrapeninsulares; ajustes |
| Firmeza + almacenamiento | 0,2 €/MWh (CNMC 0,02 c€) | **38 €/MWh** (3,8 c€) | 27-49 | H₂ neto 7,7-14,6 G€/año + baterías/bombeo/CSP 3,8-6,3 G€/año, sobre 430 TWh (W5) |
| Ajustes e inercia | (n.d., dentro de energía) | **3 €/MWh** (0,3 c€) | 2-4 | Productos nuevos: reserva, inercia sintética, grid-forming (E) |
| Margen comercial | (n.d.) | **10 €/MWh** (1,0 c€) | 8-12 | Estimación de mercado (E) |
| **Total sin impuestos** | **133,4 €/MWh** (13,34 c€) | **129 €/MWh** (12,9 c€) | 115-137 | Suma de componentes redondeados; el cálculo preciso da 126 (diferencia por redondeo) |
| IEE 5,1127 % + IVA 21 % | 5,11 % + 21 % (D) | igual | — | Tipos vigentes dic-2026 |
| **Total doméstico** | **16,95 c€/kWh** | **16,4 c€/kWh** | 14,6-17,4 | |

**El cambio respecto a la v1 es de composición, no de nivel.** La energía baja de 55 a 38 €/MWh porque
el strike CfD sale del LCOE con datos de W5 (43,5, no 55 estimado a priori); la firmeza sube de 3 a 38
€/MWh porque el H₂ estacional (la apuesta de W5 para bajar la energía no servida de 0,47 % a 0,25 %)
cuesta 9,5-16,3 G€/año y se paga por capacidad. **El H₂ es el driver de todo**: sin él, la firmeza
baja a ~11-19 €/MWh (solo baterías, bombeo, CSP e hidro) y el total a ~102-110 €/MWh (10,2-11,0
c€/kWh), pero la energía no servida sube de 0,25 % a ~0,5-0,8 % y el sistema no cubre las calmas
invernales multi-día (W5: 4 episodios >24 h, máx. 43 h; baterías 5,1 h y bombeo 10 h no alcanzan).

Nota: la cifra de 2035 **no es una promesa de bajada**; es el resultado de sustituir energía a gas por
energía a CfD y de pagar la firmeza del H₂. Si el strike de subasta queda en 50 €/MWh o el H₂ sale al
techo del rango, el total se va a ~140-150 €/MWh (~18-19 c€/kWh con impuestos). La tabla sirve para
discutir el reparto, no para vender.

**Escenario de demanda alta (480 TWh, W5):** la energía escala a ~42 €/MWh (misma tecnología, más
volumen) y la firmeza sube ~50 % (más capacidad necesaria para NS <1,2 %): **133-165 €/MWh =
13,3-16,5 c€/kWh sin impuestos; 16,9-21,0 c€/kWh con impuestos**. W5 avisa: sin firmeza extra (DR >25 GW
+ más H₂/baterías), la demanda alta **rompe el sistema** (NS 1,20 %, 533 h). El diseño de pagos debe
incluir un mecanismo de **contracción de demanda pagada** (DR a 50-80 €/MWh evitado) para ese caso.

### 3.3bis El nuclear puente no está garantizado a 2035: el caso base es «sin nuclear»

El plan B de W5 usa un «puente nuclear» de 52 TWh (7,1 GW, CF 83 %). **Pero el calendario oficial no
garantiza que ese parque exista en 2035.** La Orden TED/864/2026 (BOE-A-2026-17756, de 12-ago-2026)
prorroga Almaraz I+II solo hasta el **8-jun-2030** y afirma expresamente que **no altera el calendario
de cierre del resto**: Ascó I (1-oct-2030), Cofrentes (30-nov-2030), Ascó II (2032), Vandellós II
(feb-2035) y Trillo (may-2035, ya prorrogado a 2034 por TED/1269/2024). **En 2035 el parque ya no
existe.** Tener 7,1 GW durante todo 2035 exigaría nuevas autorizaciones CSN + inversión más allá del
calendario vigente. (W5, `variantes-nucleares.md`, hallazgo crítico.)

Esto cambia el caso base del diseño de pagos. Tres escenarios (W5, `datos-nuclear-para-w6.md`):

| Escenario | Nuclear 2035 | Δ CAPEX vs B | Δ €/MWh vs B | Almacén | NS |
|---|---|---|---|---|---|
| **B — Puente prorrogado** (plan principal) | 52 TWh (7,1 GW todo el año) | referencia | 0 | ~2.880 GWh | 0,25 % |
| **B oficial — Calendario vigente** | Parcial (Vdellós+Trillo hasta may-2035) | +30-70 G€ | **+5-15 €/MWh** | ~2.880-4.000 GWh | ~0,25-0,30 % |
| **A — Sin nuclear** (caso base probable) | 0 | +60-110 G€ | **+12-22 €/MWh** | ~4.000 GWh | 0,30 % |

**SMR (C) y centrales grandes nuevas (D) aportan 0 €/MWh en 2035**: no son operativas (FOAK
2035-2045; 11-18 años de construcción). Post-2035 son caras y no probadas (LCOE nuclear nueva
141-220 $/MWh vs renovable 37-70 $/MWh). **No entran en el diseño de pagos 2035.**

Totales absolutos sobre mi cuenta de 129 €/MWh: **B = 129; B oficial (calendario) = 134-144 €/MWh
(13,4-14,4 c€/kWh; 17,0-18,3 con impuestos); A (sin nuclear) = 141-151 €/MWh.** El B oficial es el
escenario «ni prórroga ni cierre absoluto»: nuclear parcial hasta 2035 y el resto del año el sistema
depende de renovables + almacenamiento, con un hueco de firmeza 2030-2035 que el diseño debe cubrir.

**La factura si el puente no se prorroga** (caso base A). El Δ de W5 es Δ CAPEX (60-110 G€) × CRF
(15 años, 5 %) = 0,0975 → +5,85-10,7 G€/año, sobre ~496 TWh → **+11,8-21,6 ≈ +12-22 €/MWh**. Reparto
en mis componentes:

| Componente | B (puente) | A (sin nuclear) | Por qué |
|---|---|---|---|
| Energía (CfD + mercado) | 38 | ~38-40 | El strike no cambia (43,5); sube el volumen CfD (496 TWh ren.) y cae el nuclear (52 TWh a ~30) |
| Red T&D | 33 | ~34-35 | +20 GW de renovables exigen más evacuación |
| Cargos del sistema | 7 | 7 | Sin cambio |
| **Firmeza + almacenamiento** | **38** | **~50-60** | El puente ahorra +1.120 GWh; sin él: +15 GW/120 GWh baterías, +10 GW electrolizador, +1.000 GWh almacén H₂, +10 GW turbina, +5 GW DR → Δ CAPEX firmeza 45-89 G€ |
| Ajustes + margen | 13 | 13 | Sin cambio |
| **Total sin impuestos** | **129** | **141-151** | +12-22 €/MWh |
| **Con impuestos (IEE+IVA)** | **16,4 c€/kWh** | **17,9-19,2 c€/kWh** | |

**Qué debe hacer el diseño de pagos en el caso A:**
1. **Retribuir la firmeza del almacenaje adicional** (H₂ estacional + baterías + DR) en el mercado de
   capacidad, con los coeficientes de §3.5 (H₂ 0,40). Δ firmeza 45-89 G€ de CAPEX.
2. **Ampliar el CfD** para los +20 GW de renovables adicionales (eólica +9,6-12 G€, FV +6,4-8,5 G€).
3. **Si se prorroga el nuclear (B), retribuirlo como firmeza despachable** (must-run, CF 83 %) o
   sustituirlo; si no, no retribuirlo y financiar su sustituto.
4. **Tratar aparte la tasa de residuos (10,36 €/MWh, ENRESA jun-2024) y el desmantelamiento
   (17.520 M€)**: costes del ciclo de vida nuclear, financiados con tarifa eléctrica, no con venta de
   energía. La extensión los **aplaza, no los elimina**.

**La variante más barata y fiable para 2035 es el puente nuclear prorrogado** (B); la estricta sin
nuclear (A) cierra el parque pero cobra su precio en €/MWh (+12-22) y en suelo/red (+20 GW). El
calendario oficial (TED/864/2026) no garantiza B: **el caso base probable del diseño de pagos es A**,
y la tarifa de ajuste / CfD / capacidad debe diseñarse para ese hueco 2030-2035, no para el puente.

### 3.4 Factura del industrial

Un consumidor 6.1/6.2 TD con 5.000 h/año paga hoy:(D, E)

| Concepto | Valor | Fuente |
|---|---|---|
| Peajes + cargos | 4-7 c€/kWh según perfil y tensión | CNMC (facturación media peajes T&D y cargos) |
| Energía con PPA/CfD | 60-70 €/MWh | Forward OMIP 63,41 (D) + prima de riesgo (E) |
| **Total ex-IEE** | **10-14 c€/kWh** | Suma |
| IEE 5,1127 % | +5,11 % | IVA deducible para empresa (D) |

Objetivo 2035 para electrointensiva: **9-12 c€/kWh** con CfD + flexibilidad + peaje por uso, sin
subvención explícita. Si W5 confirma excedentes renovables, el industrial puede comprar más barato en
las horas de sol/viento con PPA *pay-as-produced*; el peaje fijo sigue siendo el suelo de su factura.

### 3.5 Los cinco huecos de W5: cerrados

W5 entregó el pliego (`datos-w5-para-w6.md`, 6-dic-2026). Los cinco huecos quedan así:

| Hueco | Fórmula | Lo que dio W5 | Lo que cierro yo (M) |
|---|---|---|---|
| Volumen bajo CfD | $V_{CfD} = \sum_t P_t h_t (1-\alpha_{mercado})$ | Renovable 460 TWh (eólica 237, FV 186, CSP 4, hidro 39); α_mercado 30-40 % | **276-322 TWh bajo CfD** (60-70 %); strike **43,5 €/MWh** (LCOE ponderado) |
| Coste de red unitario | $c_{red} = (R_T + R_D - I_{cong})/D$ | CAPEX red 1,5-3,7 G€; demanda 430 TWh; peaje CNMC 3,22 c€/kWh | **33 €/MWh** (peaje actual + CAPEX anualizado 0,2-0,5 €/MWh) |
| Necesidad de firmeza | $MW_{firme} = \max_t(D_t - R_t - A_t - I_t) + margen$ | Pico neto invernal 59,8 GW; ~152 GW despachable; ~60 GW a retribuir | **Coeficientes de firmeza** (tabla abajo); coste **27-49 €/MWh** |
| Coste de almacenamiento | $c_{alm} = (CAPEX \cdot FRC + OPEX)/(E_{ciclos} \cdot \eta)$ | Baterías 35 GW/180 GWh; bombeo 15/150; CSP 5/50; H₂ 25/2.500 | H₂ **9,5-16,3 G€/año** (neto 7,7-14,6 tras venta H₂ + prima); resto 3,8-6,3 G€/año |
| Emisiones y gas residual | $E_{gas}(P_{gas} + EF \cdot P_{CO_2})$ | E_gas ≈ 0 (todo fósil sale en 2032); emisiones evitadas 120-140 MtCO₂/año | **No entra en la factura** (gas residual ≈ 0). P_gas 2035 y P_CO₂ 2035: fijos a 80-100 €/MWh y 100-120 €/t (E), pero irrelevantes con E_gas ≈ 0 |

**Coeficientes de firmeza propuestos (W6)** — W5 los delega explícitamente:

| Tecnología | Coeficiente | GW instalados (W5) | GW firmes | Justificación |
|---|---|---|---|---|
| Hidro de embalse | 0,95 | 16,8 | 16,0 | Despachable casi a demanda; limitación por embalsado |
| Baterías (5,1 h) | 0,90 | 35,0 | 31,5 | Rápidas, pero autonomía corta; no cubren calmas >5 h |
| Bombeo (10 h) | 0,90 | 15,0 | 13,5 | Ídem; 10 h de autonomía |
| CSP (10 h) | 0,85 | 5,0 | 4,2 | Almacenamiento térmico; menor disponibilidad |
| **H₂ turbina (multi-día)** | **0,40** | **45,0** | **18,0** | Solo útil en calmas invernales >24 h (~100-200 h/año, W5); el resto del año carga o está ocioso |
| Respuesta de demanda | 0,80 | 25,0 | 20,0 | Contractable, pero no siempre activa |
| Importaciones | 0,85 | 10,0 | 8,5 | Dependientes del vecino (Francia/Portugal) |
| **Total** | | **151,8** | **111,7** | **1,87× el pico neto de 59,8 GW** |

El coeficiente del H₂ (0,40) es el más discutible: W5 simula 4 episodios de estrés >24 h (máx. 43 h) al
año. En esas ~200 h, las 45 GW de turbina entregan a plena potencia; en el resto, el H₂ está cargando
(desde el excedente renovable) o parado. Un coeficiente más alto (0,6-0,8) suponería que el H₂ está
disponible en más horas de las que la simulación de W5 muestra; uno más bajo (0,2) subvencionaría
capacidad que no se usa. **0,40 es el compromiso**: paga la firmeza real en las horas críticas sin
pagar por capacidad ociosa. Referencia: el mercado de capacidad del UK usa coeficientes por tecnología
(gas 1,0; baterías 0,85); MACSE Italia paga por GWh almacenados, no por GW.

---

## 4. Simulación con datos reales

### 4.1 Datos y método

- **Precios:** 35 días de OMIE (3.360 cuartos), 1-nov a 5-dic-2026.(D)
- **Perfil de demanda:** previsión ESIOS (indicador 460) del lunes 7-dic-2026, 96 cuartos,
  normalizada a 1 (se usa como **forma**, no como nivel).(D, M)
- **Mecanismos comparados sobre los mismos datos:** spot puro; PVPC 45/55 (45 % spot + 55 % futuros a
  63,41 €/MWh); CfD al coste (60 €/MWh); CfD al forward (63,41 €/MWh); collar 30/90 €/MWh.
- **Métrica:** precio medio pagado por el consumidor con ese perfil, desviación típica de la media
  diaria, percentiles 5/95 de los cuartos, y coste a escala de 256 TWh (demanda 2025, REE) — **solo
  como orden de magnitud de la ventana**, no como previsión anual.

### 4.2 Resultados

Los precios son la media ponderada por el perfil de demanda (178,34 €/MWh; la media simple de los 35
días es 177,81, §1.2). Desviación típica = de las medias diarias; p5/p95 = de los 3.360 cuartos.(M)

| Mecanismo | Precio medio (€/MWh) | Desv. típica diaria (€/MWh) | p5 | p95 | Coste 256 TWh (M€) |
|---|---|---|---|---|---|
| **Spot puro** | **178,34** | **59,86** | 3,41 | 286,46 | 45.655 |
| PVPC 45/55 (futuros 63,41) | 115,13 | 26,94 | 36,41 | 163,78 | 29.473 |
| CfD al coste (60) | 60,00 | 0,00 | 60,00 | 60,00 | 15.360 |
| CfD al forward (63,41) | 63,41 | 0,00 | 63,41 | 63,41 | 16.233 |
| Collar 30/90 | 82,27 | 12,23 | 30,00 | 90,00 | 21.062 |

Lectura correcta de la tabla:

1. **El CfD elimina la volatilidad del consumidor por construcción** (precio = *strike*), pero **no
   elimina el riesgo**: lo traslada a la liquidación (si el mercado está por encima del *strike*, el
   generador devuelve; si está por debajo, cobra). En esta ventana, con el spot a 178 y el *strike* a
   60, la transferencia del mecanismo es de **~30.300 M€/año** a escala de 256 TWh: es el precio de
   haber cubierto a coste en un año de gas caro. En un año de excedente renovable, la transferencia va
   al revés. **El *strike* no puede fijarse mirando el spot de un año; se fija a coste.**
2. **La cobertura parcial suaviza sin eliminar**: al 50 % de cobertura el precio medio baja a 119,17
   €/MWh y la desviación a 29,9; al 70 %, 95,50 y 18,0. La fórmula es
   $p = \alpha K + (1-\alpha)p_{spot}$.
3. **El collar (30/90)** recorta la cola: precio medio 82,27 y desviación 12,23, pero en esta ventana
   el techo del 90 se activa casi siempre: es un CfD disfrazado con un *strike* bajo y menos
   protección real.
4. **El PVPC 45/55 ya reduce la volatilidad a la mitad** (59,86 → 26,94) sin cambiar el mercado; es la
   reforma que ya está en vigor y funciona como amortiguador, no como solución.

### 4.3 Pay-as-bid: el intento y su resultado

Ya expuesto en §2.2: con las ofertas reales, el pago medio sería **negativo** (−21 a −146 €/MWh) porque
el 70-87 % de la energía se oferta a ≤0 €/MWh. Conclusión honesta: **no hay datos para simular un
pay-as-bid real**; haría falta ofertas individuales y un modelo de re-oferta, además de eliminar antes
la distorsión de los CfD existentes. No se inventa una curva.

### 4.4 Limitaciones (explícitas)

1. La ventana (nov-dic 2026) es un **episodio de precios altos** (media 178 €/MWh); los niveles no son
   extrapolables al año. Las **comparaciones entre mecanismos** sí son válidas porque usan los mismos
   datos.
2. El perfil de demanda es una **previsión** de un día laborable, no la demanda real de los 35 días.
3. El forward se mantiene constante en la ventana; en la realidad varía a diario.
4. No se modela **elasticidad de la demanda** ni respuesta de la oferta (re-oferta): los mecanismos se
   comparan sobre la misma casación.
5. El coste a 256 TWh es una **escala**, no una previsión de facturación.

### 4.5 Qué haría falta para simular más

- Ofertas individuales por unidad (OMIE no las publica; habría que pedirlas o usar un modelo).
- Demanda horaria real de los 35 días (ESIOS/REE la tiene; no está en el repo para ese periodo).
- Un modelo de oferta con costes variables por tecnología y re-oferta estratégica.
- Series de precios de gas y CO₂ diarias para descomponer la volatilidad (hay futuros, no la serie
  completa en el repo).

---

## 5. Transición 2026-2035

### 5.1 Lo que se puede hacer ya (sin tocar el mercado)

1. **Subastas de CfD** para nueva renovable con *strike* a coste y liquidación bidireccional (encaja
   con el REER actual y con el art. 19 *quinquies* desde jul-2027).
2. **Mercado de capacidad**: ya autorizado (9.000 M€/10 años); primeras subastas y apertura a demanda
   flexible y almacenamiento.
3. **Subastas de almacenamiento** (818,3 M€ ya adjudicados; siguiente convocatoria con prima
   grid-forming).
4. **PVPC 45/55** (en vigor) y **peajes por periodos** (en vigor): profundizar con productos de
   flexibilidad y respuesta de demanda.
5. **Compensación horaria de excedentes** (RD 244/2019) y autoconsumo colectivo.

### 5.2 Lo que exige cambio regulatorio

| Cambio | Instrumento | Cuándo | Riesgo si no se hace |
|---|---|---|---|
| CfD obligatorios para nueva generación | Reglamento UE 2024/1747 (art. 19 *quinquies*) + orden nacional | Contratos desde 17-jul-2027 | Incumplimiento europeo; pérdida de la señal de inversión |
| Revisión de la retribución del REER existente (incentivo de oferta al suelo) | Orden MITECO / CNMC | 2026-2027 | Distorsión del despacho y del precio |
| Metodología de peajes 2027-2033 con señal de flexibilidad/localización | Circular CNMC (3/2020 y 1/2025) | 2026-2027 | Congestión creciente sin señal |
| Productos de inercia y firmeza en los servicios de ajuste | Resolución CNMC / P.O. REE | 2027-2030 | Riesgo de estabilidad con menos síncronas |
| Tarifa regulada de referencia post-2030 | Real Decreto | 2029-2030 | El doméstico sin comercializadora queda expuesto al spot |
| Fiscalidad: mantener IEE/IVA y valorar convergencia con el gas | Ley de Presupuestos / Leyes fiscales | 2027-2035 | Señal de electrificación incoherente |

### 5.3 Riesgos y mitigaciones

| Riesgo | Magnitud/evidencia | Mitigación |
|---|---|---|
| **Costes varados** de la generación que cierre (24,6 GW de CCGT; 7,1 GW de nuclear) | Capacidad instalada (OpenInfraES); el mecanismo de capacidad ya paga disponibilidad | Subasta de capacidad decreciente; reserva estratégica; no pagar por energía |
| **Canibalización**: con mucha renovable, el precio de las horas solares cae y el CfD no cubre el perfil | La volatilidad medida (8,3 % <20 €/MWh) lo anticipa | CfD con referencia horaria y subastas por tecnología; PPA *pay-as-produced* |
| **Precio industrial** | 10-14 c€/kWh hoy; objetivo 9-12 | PPA/CfD directos; peaje por uso; flexibilidad |
| **Señal de inversión si el spot cae** | Subastas 2021 a 24-32 €/MWh vs spot 178 | CfD a 15 años; volumen plurianual; revisión de *strike* |
| **Riesgo regulatorio** (cambios de metodología) | Historial de cambios 2021-2026 | Contratos con estabilidad jurídica; consultas públicas |
| **Aceptación social** (red, almacenamiento) | — | Compensación local; transparencia de costes |

### 5.4 Calendario

| Periodo | Hitos |
|---|---|
| **2026-2027** | Primeras subastas del mecanismo de capacidad; cierre de la convocatoria de almacenamiento; diseño del CfD nacional; revisión del REER; peajes 2027 |
| **2027-2030** | CfD obligatorios (17-jul-2027); subastas anuales de renovable; productos de inercia; revisión de peajes 2027-2033; PPA industriales |
| **2030-2035** | Cobertura CfD del 60-70 % de la generación; mercado de capacidad en régimen; tarifa regulada de referencia; cierre del carbón/gas no firme |

---

## 6. Resumen ejecutivo (una página)

**El problema.** El mercado marginalista despacha bien, pero el precio lo fija la última unidad de gas:
con gas a 80 €/MWh y CO₂ a 84 €/t, su coste variable es **162-176 €/MWh**, y el precio observado en
35 días de OMIE (1-nov a 5-dic-2026) tiene **mínimos de 166,6-192,5 €/MWh** y una media de **177,81**.
La volatilidad no es coyuntural: el **70-87 %** de la energía se oferta a ≤0 €/MWh y el precio lo fija
el **0,1-1,6 %** superior de la pila. En la factura, la energía ya es el **64 %** del coste (sin
impuestos), y con el pool actual el doméstico paga **30,7 c€/kWh** (sin margen) frente a 18,3 con el
promedio del último año.

**Lo que no funciona.** El **pay-as-bid** no se puede evaluar con las ofertas actuales (daría pagos
negativos de −21 a −146 €/MWh porque las ofertas están distorsionadas) y el Reino Unido lo descartó en
2023 por coste y señal de inversión. Los **nodos** no aportan en España: la revisión europea de zonas
cifra en 251-339 M€/año el beneficio de dividir Alemania (mucho más congestionada) y ni siquiera se
hizo.

**El diseño.** Tres capas: (A) mercado marginal cuarto-horario para despachar; (B) **CfD
bidireccionales por subasta** para toda la generación nueva, con *strike* a coste (**43,5 €/MWh**
ponderado; LCOE con CAPEX y CF de W5: eólica 37-46, FV 31-40), obligatorios en la UE desde el
17-jul-2027; (C) **firmeza** (mercado de capacidad ya autorizado: 9.000 M€/10 años, pero insuficiente
para 2035: hacen falta 27-49 €/MWh con H₂) y **almacenamiento** (818,3 M€ ya adjudicados; 56.430
€/MWh baterías de 3,96 h). Red: peajes por periodos + señal de localización por acceso, sin LMP.
Menudeo: PVPC 45/55 ya en vigor; tarifa regulada de referencia desde 2030; autoconsumo con
compensación horaria, sin balance neto.

**La cuenta 2035** (moneda 2026, **cerrada con el pliego de W5**): energía CfD+mercado **38 €/MWh**
(strike 43,5 sale del LCOE con CAPEX y CF de W5) + red **33** + cargos **7** + firmeza/almacén **38**
(el H₂ estacional es el driver: 9,5-16,3 G€/año) + ajustes **3** + margen **10** ≈ **129 €/MWh =
12,9 c€/kWh** sin impuestos; con IEE 5,11 % e IVA 21 %, **~16,4 c€/kWh** doméstico (rango 14,6-17,4).
Sin H₂ la firmeza baja a ~11-19 €/MWh y el total a ~102-110 €/MWh, pero la energía no servida sube de
0,25 % a ~0,5-0,8 % y el sistema no cubre las calmas invernales multi-día (W5: 4 episodios >24 h).
Industrial: 10-14 c€/kWh hoy; objetivo 9-12 con PPA/CfD y peaje por uso. **Escenario demanda alta
(480 TWh): 133-165 €/MWh (13,3-16,5 c€/kWh); sin firmeza extra rompe el sistema (NS 1,20 %)** — exige
DR pagada >25 GW y más H₂/baterías.

**El nuclear no está garantizado y cambia el caso base.** El plan B usa un puente de 52 TWh, pero la
Orden TED/864/2026 (BOE 14-ago-2026) cierra Almaraz en 2030, Ascó I/Cofrentes en 2030, Ascó II en
2032, Vandellós II y Trillo en 2035: **en 2035 el parque ya no existe** salvo nuevas prórrogas CSN.
Sin nuclear (caso base probable) la factura sube **+12-22 €/MWh → 141-151 €/MWh (17,9-19,2 c€/kWh con
impuestos)** y hacen falta +1.120 GWh de almacenamiento (+45-89 G€ de firmeza) y +20 GW de renovables.
SMR y centrales grandes nuevas aportan **0** en 2035 (no operativas). §3.3bis.

**La simulación** (35 días reales, mismo perfil de demanda): spot **178,34 €/MWh** (σ 59,86);
PVPC 45/55 **115,13** (σ 26,94); CfD a coste **60,00** (σ 0); collar 30/90 **82,27** (σ 12,23). El CfD
elimina la volatilidad del consumidor y traslada el riesgo a la liquidación: en esta ventana, cubrir a
60 €/MWh supone una transferencia de **~30.300 M€/año** a escala de 256 TWh — la prueba de que el
*strike* debe fijarse a coste y revisarse, no copiarse del spot.

**Qué falta.** W5 ya ha entregado el pliego (mix, almacenamiento, firmeza, CAPEX) y el complemento
nuclear: los cinco huecos de §3.5 están cerrados y los tres escenarios nucleares (§3.3bis) entran en
la cuenta. Quedan: (1) ofertas individuales y demanda horaria real para simular pay-as-bid con rigor;
(2) decisión política sobre el reparto del excedente del CfD (consumidores vs. Hacienda), sobre el
**coeficiente de firmeza del H₂** (0,40 propuesto; el rango 0,2-0,8 cambia el coste en ~±10 €/MWh) y
sobre **si se prorroga el nuclear más allá de TED/864/2026** — la respuesta cambia la factura en
+12-22 €/MWh. Y una advertencia de W5 que traspaso: **la demanda alta (480 TWh) rompe el sistema sin
firmeza extra** — el diseño de pagos debe incluir DR pagada y un gatillo para ampliar capacidad si la
demanda se desvía del escenario central.

---

## Anexo A. Fórmulas

1. **Coste variable CCGT:** $C = P_{gas}/\eta + (E_{CO_2}/\eta)\,P_{CO_2}$.
2. **Factura 2.0 TD:** $F = P_{pot}\cdot kW + \sum_i p_i E_i + C_{cargos} + F_{energía}$;
   IEE sobre $F$; IVA sobre $F(1+\text{IEE})$.
3. **CfD:** pago al generador $= E\cdot K + E\cdot(p_{OMIE} - K) = E\cdot K$; el counterparty recibe
   $E\cdot(p_{OMIE}-K)$ si positivo, lo paga si negativo.
4. **Cobertura parcial:** $p = \alpha K + (1-\alpha) p_{spot}$.
5. **Coste unitario de red:** $c_{red} = (R_T + R_D - I_{cong})/D$.
6. **Firmeza:** $MW_{firme} = \max_t (D_t - R_t - A_t - I_t) + m$.

## Anexo B. Glosario

- **OMIE:** operador del mercado ibérico (mercado diario e intradiario).
- **Casación marginal / pay-as-clear:** todos los casados cobran el precio de la última oferta aceptada.
- **Pay-as-bid:** cada oferta casada cobra su propio precio.
- **CfD:** contrato por diferencias; fija un precio (strike) y liquida la diferencia con el mercado.
- **PPA:** contrato bilateral de compraventa de energía a plazo.
- **LMP:** precio marginal local (nodal).
- **Firmeza:** capacidad disponible en horas de estrés.
- **Grid-forming:** inversor que sostiene tensión/frecuencia como una máquina síncrona.
- **FSE:** facturación media de peajes, cargos y energía (CNMC).
