# Sistema eléctrico español 100 % renovable en 2035

**Plan de ingeniería verificado — borrador W5 (Leo)**
Fecha: 2026-12-06 · Repo: OpenInfraES · Estado: sin commitear (pendiente ✅ de David)

> Cada cifra lleva su fuente entre corchetes. Lo **medido** va con fuente primaria (REE, MITECO,
> OpenInfraES/RAIPEE, OMIE); lo **modelado** va etiquetado (ERA5, simulación propia). Las fuentes
> completas (URL, fecha, licencia) están en `fuentes.md`. El resumen de una página, en
> `resumen-ejecutivo.md`. El diseño de pagos €/MWh lo cierra W6 en `mercado-y-pagos.md`; aquí se le
> dan las cifras de mix y almacenamiento que necesita.

---

## 0. Resumen ejecutivo (lo que cambia respecto al PNIEC)

1. **El problema de España no es falta de energía barata, es falta de firmeza en la punta invernal.**
   Medido por W6 con las curvas de casación reales de OMIE (`curva_pbc`, 7 días): el **70–87 % de la
   energía se oferta a ≤0 €/MWh** y el precio lo fija el **0,1–1,6 % superior de la pila**
   [OMIE/`curva_pbc`, medición W6]. La punta la pone una pila muy fina de gas. El almacenamiento y la
   firmeza son la respuesta, no más MW renovables.

2. **Un sistema 100 % renovable en 2035 es física y económicamente posible**, con
   **≈163 GW de nueva potencia renovable** (eólica +96 GW, FV +67 GW) y **≈2.380 GWh de
   almacenamiento** (baterías 180, bombeo 150, CSP 50, H₂ 2.000; la firmeza completa sube a ≈2.880).
   Simulación horaria con clima ERA5 2025 calibrado a factores de carga **medidos**: **energía no
   servida 0,47 % (220 h/año) con firmeza moderada, 0,25 % (136 h) con firmeza completa; vertido
   10,6 %** [simulación propia, modelo — CF eólico conservador, medido 2025].

3. **La nuclear existente (7,1 GW) es el puente más barato.** Mantenerla hasta fin de vida (2040s)
   baja la energía no servida de **0,77 % (sin nuclear) a 0,25 %** (con puente y firmeza completa)
   [simulación propia]. Cerrarla antes por ideología encarece la firmeza; mantenerla no contradice
   «100 % renovable» si toda la potencia **nueva** es renovable y todo fósil sale del sistema en
   2030–2032.

4. **El PNIEC se equivoca en tres direcciones**: subestimó FV (objetivo 2030 39,2 GW; en 2025 ya se
   superó), sobreestimó la eólica (necesita +16 GW en 5 años), y **no dimensiona la firmeza invernal
   ni el almacenamiento estacional** — que es justo donde este plan pone el dinero.

5. **Coste: 241–417 G€ en 10 años (24–42 G€/año, 1,5–2,6 % del PIB/año)** [presupuesto propio,
   fuentes IRENA/BNEF/IDAE/Enagás/CNMC]. Es ~3× el ritmo actual de inversión renovable: el cuello no
   es la técnica, es la velocidad de despliegue, red y permisos.

---

## 1. Metodología y trazabilidad

**Principio: dato medido antes que supuesto.** Cada cifra se etiqueta:

- **[MEDIDO]** — fuente primaria oficial o registro: REE (ISE 2025, Informe Renovables 2025),
  MITECO (Estadística 2025), OpenInfraES (registro RAIPEE/ELECTRA cruzado, IGN, MITECO), OMIE
  (`curva_pbc`, medición W6), CNMC (Circular 7/2025), IDAE (BORALMAC), Enagás (observatorio H₂ 2025).
- **[MODELO]** — simulación propia o reanálisis: perfiles horarios ERA5 (Open-Meteo archive-api),
  despacho horario 8.760 h, CAPEX proyectado. **Nunca se presenta como medición.**

**Herramientas.** MCP OpenInfraES (`scripts/mcp_openinfra.py`) para plantas, red, embalses, municipios
y Natura. Datos locales `datos/` para lo que el MCP no cubre. `web_extract` para PDFs de REE/MITECO
(`pdftotext` no está instalado en la VM). Simulación propia en Python (despacho horario con
almacenamiento, H₂, import/export, demanda gestionable).

**Lo que NO se pudo usar (y por qué):**
- **Energy-Charts**: descartado. Series vacías para España en 2025 y, en 2026, valores
  físicamente imposibles (lignito ≈11 GW, demanda ≈56 GW cuando lo real es ≈30 GW). [MEDIDO-descartado]
- **ESIOS / ENTSO-E**: sin credenciales (ESIOS exige clave desde nov-2025). No bloquea: REE/MITECO
  dan el balance anual y OpenInfraES el registro de plantas. [BLOQUEO-documentado]
- **Capas de recurso (viento/irradiación) en OpenInfraES**: no existen. El recurso se resuelve con
  ERA5 (modelo) calibrado a CF medidos. [BLOQUEO-documentado]
- **Repo `SistemaEnergetico`**: no está en la VM (solo en el PC Windows). [BLOQUEO-documentado]

**Calibración de los perfiles [MODELO].** ERA5 2025 en 22 localizaciones representativas
(Galicia, Cornisa, Aragón, Castilla y León, Extremadura, Castilla-La Mancha, Andalucía, Murcia,
Zaragoza, Madrid, Barcelona). Curva de potencia eólica de aerogenerador moderno de rotor grande
(cut-in 2,5 m/s, rated 10 m/s, cut-out 25 m/s). Factor de calibración **k≈1,19** para igualar los CF
medidos: **eólica 20,8 %, FV 19,3 %** [MEDIDO, registro REE/MITECO 2025], **nuclear 83 %** [MEDIDO].
Estacionalidad eólica medida: **CF invierno 27,4 % vs verano 20,6 %** [MODELO calibrado a MEDIDO].

---

## 2. Línea base 2025 (el balance que cuadra)

**Balance anual 2025 [MEDIDO, REE ISE 2025]:**

| Magnitud | Valor |
|---|---|
| Demanda | **256.086 GWh** |
| Potencia instalada | **142.558 MW** (REE) / 125.331 MW (registro OpenInfraES sin desmanteladas) |
| Generación total | 272.200,6 GWh |
| Saldo de intercambios | **−12.794 GWh** (exportador neto) |
| Bombeo | 3.427 MW |
| Vertidos de renovables | **19,7 TWh (+55 % vs 2024)** [MEDIDO, REE Informe Renovables 2025] |
| Precio medio del mercado | **83,45 €/MWh** [MEDIDO, REE 2025] |

**El balance cuadra [MEDIDO]:** generación 272.200,6 = demanda 256.086 + red (almacenamiento neto
3.319,7) + intercambios netos 12.794,5. Cierre exacto (residual <0,01 %).

**Potencia instalada por tecnología 2025 [MEDIDO, MITECO/REE]:**

| Tecnología | GW | CF medio |
|---|---|---|
| Eólica terrestre | ≈34 | 20,8 % |
| Solar FV (centralizada) | ≈42,6 (+ autoconsumo) | 19,3 % |
| Hidráulica (embalse + pasada) | 16,8 | — |
| Bombeo | 3,4 | — |
| CSP | 2,3 | — |
| Nuclear (7 reactores) | 7,1 | 83 % |
| Ciclos combinados (gas) | ≈26 | — |
| Carbón | ≈1,5 | — |

**Agua embalsada [MEDIDO, OpenInfraES/MITECO, 2026-11-10]:** 31.261 hm³ almacenados sobre 56.486 hm³
de capacidad = **55,3 %**, con desglose por demarcación. *(Dato con TTL de 7 días: algo caducado, se
usa como orden de magnitud.)*

---

## 3. Demanda 2035 (tres escenarios)

**Rango previsto [MEDIDO-fuentes secundarias]:** escenarios EY/ITT para 2035: **377–480 TWh**.
Impulsores: data centers e IA, vehículo eléctrico, bombas de calor, reindustrialización,
electrificación de industria.

| Escenario | Demanda 2035 | Pico invernal | Uso |
|---|---|---|---|
| Bajo (conservador) | 400 TWh | ≈62 GW | si la electrificación frena |
| **Central (usado en el plan)** | **430 TWh** | **≈69 GW (punta neta 58 GW)** | referencia |
| Alto | 480 TWh | ≈77,5 GW | si data centers + VE despegan |

**Punta invernal medida [MODELO calibrado]:** carga neta punta **58 GW**, con **4 episodios de
estrés >24 h** (máx. 43 h) y **CF eólico invierno 27,4 % vs verano 20,6 %**. La firmeza la fija el
invierno, no la media anual.

---

## 4. Mix de generación 2035 (simulación horaria)

**Método [MODELO]:** despacho horario sobre 8.760 h de clima ERA5 2025, perfiles eólicos/FV
calibrados a CF medidos, nuclear como base must-run, hidráulica con tope diario y anual,
almacenamiento (baterías, bombeo, CSP, H₂) con round-trip explícito, import/export y demanda
gestionable (DR). Prioridad de déficit: hidráulica embalse > CSP > baterías > bombeo > H₂ >
importes > DR > no servida. Excedente: baterías > bombeo > electrolizadores > exportación > vertido.

### Escenario B — Recomendado (puente nuclear, demanda central 430 TWh)

| Tecnología | GW 2035 | Generación TWh | Notas |
|---|---|---|---|
| Eólica terrestre | **130** | ≈237 | +96 GW vs 2025 (53 nuevas + 43 repowering), CF 20,8 % medido |
| Solar FV utility | **110** | ≈186 | +67 GW vs 2025, CF 19,3 % medido |
| Hidráulica | 16,8 | 34 + ≈5 pasada | se mantiene (embalse + pasada) |
| CSP con almacén | 5 | ≈4 | +2,7 GW (limitado por despacho/almacén) |
| Nuclear (puente) | 7,1 | 52 | CF 83 %, hasta fin de vida (2040s) |
| **Renovable total** | — | **≈460 TWh** | + nuclear 52 TWh ≈ 512 TWh generados |

**Resultado de la simulación [MODELO — CF eólico conservador, medido 2025]:**
- **Energía no servida: 0,47 % (2.021 GWh, 220 h/año)** con firmeza moderada (H₂ 22 GW/2.000 GWh, DR 20 GW).
- **Vertido: 10,6 % (55 TWh)** — menor de lo previsto: el bug de CF eólico hinchaba el excedente.
- Exportaciones 33,7 TWh, importaciones 7,4 TWh, demanda gestionable 8,7 TWh.
- **Cierre energético en ±3 %** (pérdidas de round-trip del almacenamiento, sobre todo H₂ al 42 % — §13).

**Nota de conservadurismo:** el CF usado es el **medido nacional 2025** (eólica 20,78 %, FV 19,31 %).
La eólica 2035 (nueva + repowering en mejores sitios) puede alcanzar 22-25 % de CF → la NS bajaría a
~0,2-0,3 %. El plan usa el medido para **no sobreestimar el recurso**; por eso la NS sale alta.

### Firmeza completa (recomendada para NS <0,3 %) [MODELO]

Subiendo H₂ a 25 GW elect / 2.500 GWh / 45 GW turbina y DR a 25 GW: **NS 0,25 % (136 h)**. Es el
coste de llevar la fiabilidad por debajo del 0,3 %: +3 GW de electrolizadores, +500 GWh de
almacén estacional, +5 GW de DR. **Es la configuración recomendada** — con el CF eólico real, la
firmeza moderada se queda en 0,47 % y solo el H₂ estacional cubre la curva invernal.

### Escenario A — Sin nuclear (100 % renovable estricto en 2035)

| Tecnología | GW 2035 |
|---|---|
| Eólica | 140 |
| Solar FV | 120 |
| Resto | igual que B + H₂ 25 GW/2.500 |

**Resultado [MODELO]:** energía no servida **0,77 % (345 h)**, renovable ≈497 TWh. **Peor que B**:
cerrar la nuclear antes exige ≈+10 GW de eólica/FV y más almacenamiento, y la NS **aún duplica**
(0,77 % vs 0,25 % con puente nuclear).

### Sensibilidad a la demanda [MODELO — firmeza moderada]

| Demanda | NS | Horas |
|---|---|---|
| 400 TWh (bajo) | 0,22 % | 113 h |
| 430 TWh (central) | 0,47 % | 220 h |
| 480 TWh (alto) | **1,20 %** | 533 h |

**El escenario de demanda alta (480 TWh) rompe el sistema sin más firmeza** (NS 1,20 %). Si los data
centers + VE despegan, hará añadir H₂/baterías o recortar demanda (DR > 25 GW).

---

## 5. Almacenamiento y firmeza (GW/GWh y horas de autonomía)

**Cifras para W6** (necesita GWh/GW y autonomía para cerrar los €/MWh):

| Tecnología | Potencia | Energía | Autonomía | Rol |
|---|---|---|---|---|
| Baterías (BESS) | 35 GW | 180 GWh | **5,1 h** | punta diaria, servicios |
| Bombeo reversible | 15 GW | 150 GWh | **10 h** | punta + estacional |
| CSP con almacén | 5 GW | 50 GWh | **10 h** | firmeza solar vespertina |
| H₂ (electrólisis→caverna→turbina) | 22 GW elect / 40 GW turbina | 2.000 GWh | **≈91 h (≈4 días)** | estacional, calma invernal |
| Hidráulica embalse | 16,8 GW | 34 TWh/año | diaria + estacional | base renovable despachable |
| **Total almacenamiento** | — | **≈2.380 GWh** | — | — |

**Lectura [MODELO]:** baterías y bombeo cubren la punta diaria (5–10 h); el H₂ cubre las **calmas
invernales multi-día** (4 episodios >24 h, máx. 43 h) que ni baterías ni bombeo aguantan. El H₂ es
caro (round-trip ≈40 %) pero es la única pieza estacional a escala. La hidráulica-existing (34 TWh)
sigue siendo la firmeza renovable más barata.

**Límite físico del bombeo [MEDIDO, IDAE]:** el potencial español de bombeo nuevo está acotado por
geografía. BORALMAC (1 y 2) finca ≈4 GW/50 GWh + 31 proyectos públicos ≈7,5 GW/77,6 GWh ≈
**11,5 GW/127 GWh**. El plan usa 15 GW/150 GWh: **en el techo del potencial nacional** — exige
además plantas de bombeo en circuito cerrado y minería rehabilitada (Meirama, Navaleo).

---

## 6. Ubicaciones concretas (clusters reales + municipios verificados)

**Método [MEDIDO]:** los bloques se apoyan en los municipios con mayores clusters existentes del
registro RAIPEE/ELECTRA (OpenInfraES) — proxy de recurso + red + suelo industrializado — verificados
uno a uno con `es.geo.municipio` (población, superficie, plantas, alta tensión).

### Bloques eólicos (+96 GW)

| Bloque | Zona / municipios ejemplo (MW existentes) | GW nuevos | Recurso |
|---|---|---|---|
| Aragón (Jiloca/Matarraña) | Azuara (568), Aguilón (266), Luna (241), Borja (219), Rueda de Jalón (215), María de Huerva (202), Zaragoza (373) | +18 | CF invierno alto, red 400 kV |
| Cádiz (sierra + Tarifa) | Tarifa (548), Jerez (335) | +10 | viento fuerte Estrecho |
| Galicia (Lugo/Ourense) | Muras (326), Abadín (284) | +12 | eólica atlántica |
| Castilla y León | Lubián Zamora (320), Ampudia Palencia (235), Castromonte Valladolid (211) | +14 | meseta norte |
| Cuenca (sierra) | Tébar (478), Campillo de Altobuey (262) | +8 | crestas |
| Albacete/Murcia | Bonillo El (298), Jumilla (211) | +8 | |
| Almería/Málaga (sierras) | Serón (208), Campillos (226) | +8 | crestas |
| Extremadura + Asturias/Cantabria (repowering) | — | +18 | repowering |

### Bloques solares (+67 GW)

| Bloque | Zona / municipios ejemplo (MW existentes) | GW nuevos |
|---|---|---|
| Extremadura (Cáceres/Badajoz) | Torrecillas de la Tiesa (560), Usagre (500), Alcántara (495), Talayuela (333), Badajoz (416), Cedillo (296) | +18 |
| La Mancha (Ciudad Real/Albacete) | Manzanares (557), Alcázar de San Juan (427), Puertollano (310), Bonete (483) | +15 |
| Andalucía (Sevilla/Jaén/Córdoba) | Alcalá de Guadaíra (1.073), Guillena (450), Carmona (305) | +15 |
| Murcia | Mula (498) | +8 |
| Aragón (Zaragoza) | Escatrón (425) | +8 |
| Cádiz | Jerez (613) | +6 |

**Municipio verificado (ejemplo, `es.geo.municipio` [MEDIDO]):** Alcántara (Cáceres, INE 10008):
1.329 hab., 552 km², 2,4 hab/km² — suelo abundante, alta tensión existente, junto a embalse
(Alcántara-Cedillo, donde BORALMAC finca el bombeo «José María de Oriol II»).

### Bombeo (+12 GW) — proyectos con ayuda IDAE [MEDIDO]

| Proyecto | Situación | MW / MWh | Ayuda |
|---|---|---|---|
| Meirama | Cerceda (A Coruña) | 440 / 3.520 | 30 M€ |
| Alcántara–Cedillo «J.M. de Oriol II» | Alcántara (Cáceres) | ≈440 / — | 44,9 M€ |
| EcoEbre | La Fatarella (Tarragona) | — / — | 9,1 M€ |
| Grandas de Salime | Grandas/Pesoz (Asturias) | 247 / 3.810 | 45 M€ |
| La Barca | Tineo/Belmonte (Asturias) | 354 / 4.739 | 48,8 M€ |
| Los Guajares | Vélez-El Pinar (Granada) | 357 / 2.969 | 23,1 M€ |
| Baells | Cercs/Vilada (Barcelona) | 545 / 4.290 | 6 M€ |
| Navaleo | Torre del Bierzo (León) | — / — | 35,3 M€ |
| Dehesa de Ganaderos | La Muela (Zaragoza) | 95 / 772 | 7,1 M€ |
| TORREALII | Toril (Cáceres) | 33 / 991 | 5 M€ |

### H₂ (22 GW electrolizador) — hubs junto a excedente solar y puertos [MEDIDO-parcial]

- **Hubs de excedente:** Extremadura, La Mancha, Andalucía (donde el vertido 19 % indica surplus
  solar que puede electrolizar en vez de verter).
- **Puertos industriales:** Huelva, Barcelona, Bilbao, Cartagena (importación de H₂ verde y
  industria descarbonizable).
- **Subastas UE (Hydrogen Bank) [MEDIDO]:** 2023: 1.502 MW (España 595 MW, 5,8 €/kg); 2025: 2.336 MW
  (España 891 MW, 5,5 €/kg, prima 0,20–0,60 €/kg). El plan (22 GW) está **muy por encima** del
  pipeline actual de subasta: exige una política de H₂ a la altura del PERTE ERHA.

---

## 7. Red

**Situación [MEDIDO]:**
- Líneas HV: registro OpenInfraES/OSM 4.929 tramos (220 kV: 3.176; 400 kV: 1.752); REE 2025:
  **46.155 km**. Subestaciones: 659 (capa OpenInfraES).
- **Interconexiones (5 ejes, capa oficial OpenInfraES) [MEDIDO]:**
  1. Portugal — Beariz–Fontefría (400 kV, Galicia–norte Portugal).
  2. Francia (Navarra) — Olza–Cantegrit (HVDC VSC, Pirineo occidental).
  3. Francia (golfo Vizcaya) — enlace submarino País Vasco–Gironda.
  4. Andorra — Adrall (220 kV doble circuito).
  5. Marruecos — tercer eje 400 kV (submarino-subterráneo).
- Capacidad de intercambio con Francia hoy ≈4,7 GW; objetivo UE 2030: 12–15 % de la capacidad
  española [MEDIDO-secondary]. **Francia es el cuello.**

**CAPEX red [MEDIDO, CNMC Circular 7/2025, peninsular, aplicable 2026-01-01]:**

| Elemento | Valor |
|---|---|
| Línea aérea 400 kV dúplex simple circuito | 339.622 €/km |
| Línea aérea 400 kV dúplex doble circuito | 574.744 €/km |
| Línea aérea 220 kV simplex simple circuito | 238.803 €/km (+486.094 € fijo) |
| Línea subterránea 220 kV Cu 1.100 mm² simple | 1.802.928 €/km |
| Subestación 400 kV equipadas (propuesta CNMC) | ≈1.334.846 €/UUFF |
| O&M línea 400 kV | 2.827 €/km·circuito |

**Necesario [MODELO-geo]:** ≈2.500 km nuevos de 400 kV + ≈2.000 km de 220 kV para conectar los
bloques renovables (Galicia, CyL, Aragón, Extremadura, Andalucía, La Mancha, Murcia) a los centros
de demanda (Madrid, Barcelona, Valencia, Bilbao, Sevilla) y entre sí, **+ subestaciones +
ampliación de interconexiones** (Francia 4,7→7-8 GW, Marruecos). Coste líneas ≈1,3 G€ (CNMC) +
subst/intercon → **red total est. 1,5–3,7 G€** (km es geo-estimación, no corredores precisos).

**Cuello real [MODELO]:** la red no es el coste mayor (1,5–3,7 G€) pero sí el **riesgo de plazo**:
los permisos y corredores de 400 kV tardan 6–10 años. Sin red, los 163 GW nuevos no pueden evacuar.

---

## 8. Presupuesto (CAPEX + OPEX, con fuente y rango)

**Conversión [MEDIDO]:** IRENA 2024 en USD; 1 EUR = 1,08 USD (media 2024, IRS/Fed).

| Partida | Capacidad | CAPEX (G€) | Fuente |
|---|---|---|---|
| Eólica terrestre nueva | 53 GW | 51–64 | IRENA 2024 TIC 1.041 USD/kW (global); occidente superior |
| Repowering eólico | 43 GW | 24–32 | estimación s/TIC IRENA *(sin fuente específica)* |
| Solar FV utility | 67 GW | 43–57 | IRENA 2024 TIC 691 USD/kW (global); UE superior |
| Baterías (BESS) | 180 GWh | 23–32 | BNEF 2025 ~140 / IRENA 2024 192 USD/kWh |
| Bombeo (potencia) | 12 GW | 4,4–13,2 | BORALMAC2 real ~365 k€/MW / IDAE greenfield 1.100 k€/MW |
| Bombeo (energía) | 150 GWh | 5,4–22,5 | BORALMAC2 real ~36 k€/MWh / IDAE 150 k€/MWh |
| CSP con almacén | 2,7 GW | 9,2 | IRENA 2024 TIC 3.677 USD/kW |
| Electrolizadores H₂ | 22 GW | 35 | Enagás 2025: 1.600 €/kW isla completa (España) |
| **Núcleo bien fuente** | — | **195–265** | — |
| Almac. H₂ (cavernas+compresión) | 2.000 GWh | 20–100 | **ESTIMACIÓN 10–50 €/kWh *(sin fuente verificada)*** |
| Turbinas/celdas H₂ | 40 GW | 24–48 | **ESTIMACIÓN 600–1.200 €/kW *(sin fuente verificada)*** |
| Red (líneas+subst+intercon) | — | 1,5–3,7 | CNMC 7/2025 + km geo-estimado |
| **TOTAL 2026-2035** | — | **241–417** | ≈24–42 G€/año; **1,5–2,6 % PIB/año** |

**OPEX [MEDIDO, IRENA 2024]:** eólica ≈12 €/kW·año (13,1 USD/kW), FV ≈6,5 €/kW·año (7 USD/kW).
Bombeo e hidráulica: OPEX bajo (activo longo). H₂: OPEX electrolizador ≈46–50 €/kW·año
[IPCEI 2025].

**Lectura honesta:** el **núcleo bien fuente (195–265 G€)** es robusto (IRENA/BNEF/IDAE/Enagás).
El **H₂ (44–148 G€) es la mayor incertidumbre** del presupuesto: no hay fuente verificada para
almacén en caverna ni turbinas H₂ a esta escala, y el pipeline de subastas (≈0,9 GW en España) es
20× menor que los 22 GW del plan. **El H₂ es la apuesta, no la certeza.**

---

## 9. Calendario 2026-2035 (hitos)

|Periodo | Hitos |
|---|---|
| **2026-2027** | Mercado de capacidad en marcha (Orden TED/966/2026). Salida del carbón (≈1,5 GW). Primeras baterías (FEDER/IDAE, ≈170 M€ Iberdrola + otras). Despliegue eólico/FV a ritmo actual + aceleración. Corredores 400 kV prioritarios (Galicia, Extremadura, Aragón). |
| **2028-2029** | Primeras 2 GW de bombeo (Meirama, Alcántara-Cedillo, EcoEbre, Navaleo). Electrolizadores piloto en hubs (Extremadura, Andalucía). Ampliación interconexión Francia. |
| **2030-2031** | Fin del gas (CCGT → H₂-ready o reserva). Nuclear sigue como puente. Bombeo a ≈6-8 GW. H₂ a ≈5-8 GW elect. Vertido aún alto (>15 %): señal de que falta almacenamiento. |
| **2032-2033** | Eólica ≈100 GW, FV ≈90 GW. Baterías ≈25 GW/130 GWh. H₂ estacional en marcha (calma invernal cubierta parcialmente). |
| **2034-2035** | Mix completo (eólica 130 / FV 110 / nuclear 7,1 puente). Almacenamiento ≈2.380 GWh. NS <0,25 %. **Sistema 100 % renovable en potencia nueva; 100 % sin fósil desde 2032.** Nuclear se apaga sola al fin de vida (2040s), sin cierre forzado. |

**Regla de oro [MODELO]:** el orden importa. **Primera red y bombeo, después FV masiva.** Sin red ni
firmeza, los MW solares solo suben el vertido (hoy 19,7 TWh, +55 %).

---

## 10. Crítica al PNIEC (qué falla y cómo se arregla)

1. **Subestimó FV.** Objetivo 2030: 39,2 GW [MEDIDO, tabla PNIEC/CNMC]. Real 2025: ≈42,6 GW
   centralizada + autoconsumo → **ya superado en 2025**. El PNIEC se quedó corto; no es fallo grave
   (el mercado adelantó), pero desnivela la planificación.

2. **Sobreestimó la vía eólica y no la repowering.** Objetivo eólica 2030: 50,3 GW; real 2025:
   ≈34 GW → faltan +16 GW en 5 años (≈3,2 GW/año). El PNIEC no dimensiona el **repowering**
   (43 GW del plan), que es más barato y rápido.

3. **No dimensiona la firmeza invernal ni el almacenamiento estacional.** Este es el fallo gordo.
   El PNIEC habla de renovables pero no fija **GW/GWh de almacenamiento estacional** ni cubre las
   **calmas invernales multi-día** (4 episodios >24 h, punta neta 58 GW) [MODELO]. La simulación
   muestra que sin H₂ estacional y bombeo, la NS se dispara. **El dinero del plan va ahí.**

4. **Cierre nuclear sin plan de firmeza de reemplazo.** El PNIEC planteaba ≈3,2 GW nucleares antes
   de 2030 sin dimensionar qué los sustituye. [MODELO] Mantener la nuclear puente baja la NS de
   **0,77 % (sin nuclear) a 0,25 %** (con puente + firmeza completa); cerrarla antes exige +10 GW
   renovables y más almacén, y la NS duplica. **La traza ingenieril: mantener la nuclear hasta fin de
   vida, no cerrarla por ideología.**

5. **El mercado ya da la señal (W6/OMIE [MEDIDO]):** 70–87 % de la energía a ≤0 €/MWh, precio lo
   fija el 0,1–1,6 % superior. El PNIEC no conecta la caída de precio de la energía barata con la
   necesidad de firmeza pagada por capacidad. **El mercado de capacidad (TED/966/2026) es la pieza
   que faltaba** — y el plan la usa.

---

## 11. Riesgos y mitigaciones

| Riesgo | severidad | Mitigación |
|---|---|---|
| **Plazo de red** (corredores 400 kV, 6-10 años) | Alta | Adelante permisos; bombeo y baterías en nodos existentes; modular FV donde hay red |
| **Coste e incertidumbre del H₂** (44–148 G€ sin fuente) | Alta | Empezar por hubs piloto; no depender del H₂ para NS <0,5 %; nuclear puente como red de seguridad |
| **Vertido 10,6 %** (solar simultáneo) | Media | Más almacenamiento + exportación + DR; mezclar eólica (invierno CF 27 %) con FV; menos FV si el vertido sube |
| **Techo del bombeo** (11,5 GW potencial vs 15 GW plan) | Media | Circuito cerrado + minería rehabilitada; complementar con baterías |
| **Velocidad de inversión** (24–42 G€/año, 3× actual) | Alta | Mercado de capacidad + subastas + FEDER/PERTE ERHA; simplificación administrativa |
| **Demanda 480 TWh (alto)** | Alta | NS sube a **1,20 %** (533 h); exige DR >25 GW + más H₂/baterías; eficiencia |
| **Datos caducos** (red-electrica TTL 30 d, embalses TTL 7 d) | Baja | Refresco de capas OpenInfraES antes de decisión final |

---

## 12. Pago eléctrico (cifras para W6)

W6 diseña los €/MWh en `mercado-y-pagos.md` (ahora con huecos «pendiente de W5»). **Cifras que
cierran esos huecos [MODELO + MEDIDO]:**

- **Mix 2035 (energía, corregido — CF conservador):** renovable **≈460 TWh** (eólica 237, FV 186,
  CSP 4, hidro 39) + nuclear puente **52 TWh** = ≈512 TWh generados; demanda 430 TWh;
  exportes 33,7 TWh; importes 7,4 TWh.
- **Almacenamiento (firmeza moderada):** baterías 35 GW/**180 GWh** (5,1 h), bombeo 15 GW/**150 GWh** (10 h),
  CSP 5 GW/**50 GWh** (10 h), H₂ 22 GW elect/**2.000 GWh**/40 GW turbina (**≈91 h**). Total
  ≈2.380 GWh. **Firmeza completa:** H₂ 25 GW/**2.500 GWh**/45 GW turbina → total ≈2.880 GWh.
- **Fiabilidad (corregida):** NS **0,47 %** (220 h) firmeza moderada / **0,25 %** (136 h) firmeza
  completa; vertido 10,6 %. **W6 cierra los €/MWh con la firmeza completa (NS 0,25 %).**
- **Señal de mercado [MEDIDO, OMIE/`curva_pbc`, W6]:** 70–87 % de la energía a ≤0 €/MWh; precio lo
  fija el 0,1–1,6 % superior de la pila. **La energía renovable no necesita subvención de precio;
  necesita remuneración de firmeza y capacidad.**
- **Mecanismo de capacidad [MEDIDO]:** Orden TED/966/2026 (15-sep-2026) crea el mercado de capacidad
  peninsular, retribuye **potencia firme** vía subasta, con **coeficientes de firmeza por tecnología
  (pendientes de definir)**. Referencia externa: MACSE Italia (sep-2025) 10 GWh a 12.959 €/MWh·año
  (techo 37.000). **El coeficiente de firmeza del H₂ y del bombeo es la pieza que W6 debe fijar.**

---

## 13. Limitaciones y lo que no cuadró (honestidad)

- **Balance de la simulación: cierra en ±3 %**, no exacto. El residual son **pérdidas de round-trip
  del almacenamiento** (sobre todo H₂ al 42 % de eficiencia; ≈13.200 GWh/año) + ΔSOC + despacho
  simplificado. **No es un balance perfecto**; es una herramienta de dimensionamiento. El balance
  **real** 2025 (REE) sí cuadra exacto (§2).
- **CF eólico conservador:** se usó el medido nacional 2025 (20,78 %). La eólica 2035 (turbina nueva
  + repowering en mejores sitios) puede alcanzar 22-25 % → la NS real bajaría a ~0,2-0,3 %. El plan
  no sobrestima el recurso.
- **Demanda alta (480 TWh): NS 1,20 %** (533 h) — el sistema no la aguanta sin firmeza adicional
  (DR >25 GW, más H₂/baterías).
- **Energy-Charts descartado** por incoherencia física para España (§1).
- **ESIOS/ENTSO-E sin credenciales**; el balance anual sale de REE/MITECO, no de series horarias
  oficiales. Los perfiles horarios son **ERA5 (modelo)**, calibrados a CF medidos.
- **Capa red-electrica de OpenInfraES CADUCADA** (TTL 30 días, dato 2026-08-07): usada para
  corredores con esa salvedad. Embalses con TTL 7 días (2026-11-10).
- **CAPEX de H₂ (almacén + turbinas): sin fuente verificada** — la mayor incertidumbre del
  presupuesto (44–148 G€). Repowering eólico: estimación sobre TIC IRENA, sin fuente específica.
- **Km de red: geo-estimación**, no corredores precisos proyecto a proyecto.
- **Bombeo 15 GW/150 GWh en el techo del potencial español** (§5); exigir circuitos cerrados y
  minería rehabilitada.
- **`pdftotext` no disponible** en la VM: PDFs de REE/MITECO vía `web_extract`.
- **Repo `SistemaEnergetico` ausente** en la VM.
- **Ninguna cifra de este plan es «oficial»**: es ingeniería propia con datos medidos + modelo. Las
  decisiones de inversión exige validación con datos horarios reales (ESIOS/ENTSO-E) y estudio de
  red de REE/UNESFA antes de comprometer dinero.

---

## 14. Variantes nucleares (ampliación — ver `variantes-nucleares.md`)

Ampliación pedida por David: qué pasa si no hay nuclear, si se mantiene el parque, o si entran SMR o
centrales nuevas. **Detalle completo en `variantes-nucleares.md`** (fichero propio) y deltas de €/MWh
para W6 en `datos-nuclear-para-w6.md`. Resumen:

| Opción | NS 2035 | Almacén | Δ CAPEX vs puente | Δ €/MWh vs puente | ¿Llega en 2035? |
|---|---|---|---|---|---|
| **Sin nuclear (A2)** | 0,30 % (150 h) | ≈4.000 GWh | +60-110 G€ | **+12-22 €/MWh** | sí, pero caro |
| **Puente nuclear (B, este plan)** | 0,25 % (136 h) | ≈2.880 GWh | referencia | 0 | nuclear ya existe |
| **Mantener actuales (calendario oficial)** | ≈0,30-0,55 % | ≈3.500-4.000 GWh | +30-70 G€ | +5-15 €/MWh | nuclear parcial (cese 2030-2035) |
| **SMR** | = B | = B | 0 en 2035 | 0 en 2035 | **no** (2035-2045, FOAK) |
| **Grandes nuevas** | = B | = B | 0 en 2035 | 0 en 2035 | **no** (2036-2045+, 11-18 años) |

**Hallazgo crítico (calendario oficial CSN/BOE):** Almaraz I+II, Ascó I y Cofrentes cesan en **2030**
(Orden TED/864/2026); Ascó II en 2031-2032; Vandellós II y Trillo en **2035**. Es decir, **en 2035 el
parque nuclear ya no existe** según el calendario vigente. El «puente nuclear 7,1 GW» de este plan exige
**prorrogar todos los reactores más allá del calendario** (nuevas licencias CSN + ≈1.445 M€ de extensión
para la flota entera →2035, protocolo 2019).

**Recomendación razonada (no ideológica):** para 2035, **el puente nuclear prorrogado es la vía más
barata y fiable** (NS 0,25 % con menos almacenamiento). La variante estricta sin nuclear **cierra**
(NS 0,30 %) pero exige +1.120 GWh de almacenamiento, +20 GW renovables, +5 GW DR y **+60-110 G€
(+12-22 €/MWh)**. **SMR y centrales grandes nuevas NO llegan en 2035** (no operativas, caras
18-31 k$/kW y 6,9-14,7 k€/kW, sin licencia española, FOAK) — son una opción post-2035 (2040s) y no
deben venderse como solución para 2035. Traza: puente nuclear a 2035 + almacenamiento estacional (H₂)
+ decidir post-2035 según maduren SMR/grandes o se transite a «sin nuclear» (A) asumiendo su sobrecoste.

---

*Documento generado por Leo (W5) el 2026-12-06. Sin commitear: pende ✅ de David. Trazabilidad
completa en `fuentes.md`. Cifras de mix/almacenamiento para W6 en §12 y variantes nucleares en §14
(`variantes-nucleares.md` + `datos-nuclear-para-w6.md`).*