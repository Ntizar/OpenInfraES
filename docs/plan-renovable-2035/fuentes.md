# Fuentes y trazabilidad — Plan Renovables 2035 (W5)

Cada fuente con URL, fecha de acceso, tipo (MEDIDO/MODELO) y licencia cuando aplica. Acceso:
2026-12-06. Credenciales vistas → [REDACTED], no se reproducen.

---

## A. Fuentes MEDIDO — oficiales / primarias

### Electricity balance y sistema
- **REE — Informe del Sistema Eléctrico Español (ISE) 2025.** Balance 2025: demanda 256.086 GWh,
  potencia 142.558 MW, intercambios −12.794 GWh, bombeo 3.427 MW, generación 272.200,6 GWh.
  PDF: https://www.sistemaelectrico-ree.es/sites/default/files/informes/2026/ise-2025.pdf
  (1.513.651 B; extraído vía `web_extract`, 31.450 chars). *Licencia: REE.*
- **REE — Informe de las Renovables en España 2025.** Vertidos 19,7 TWh (+55 %), precio medio
  83,45 €/MWh. PDF: https://www.sistemaelectrico-ree.es/sites/default/files/informes/2026/informe-renovables-2025.pdf
  (1.157.102 B; `web_extract`, 20.990 chars).
- **MITECO — Estadística de la Industria de la Energía Eléctrica. Datos 2025.** Potencia neta y
  generación por tecnología. PDF: https://www.miteco.gob.es/content/dam/miteco/es/energia/files-1/balances/Publicaciones/Documents/ele-2025/Estadística%20de%20la%20Industria%20de%20la%20Energía%20Eléctrica.%20Datos%202025_V0.pdf
  (1.363.759 B; `web_extract`). *Licencia: MITECO (CC BY).*

### Registro de plantas y red (OpenInfraES)
- **OpenInfraES** (repo `~/Projects/OpenInfraES`), MCP `scripts/mcp_openinfra.py`:
  - `datos/plantas.geojson` — registro RAIPEE cruzado con ELECTRA. 5.797 objetos. Campos:
    `installed_capacity_mw`, `technology_normalized`, `province`, `municipality`, `status`.
    Potencia 2025 sin desmanteladas: 125.331 MW.
  - `datos/lineas_hv.geojson` — 4.929 tramos (220 kV: 3.176; 400 kV: 1.752). Fuente OSM/IGN.
  - `datos/oficial/electricidad-interconexiones.geojson` — 5 ejes (Portugal, Francia×2, Andorra,
    Marruecos).
  - `datos/simplificado/agua-embalsada.geojson` — capacidad 56.486 hm³, almacenado 31.261 hm³
    (55,3 %), fecha dato 2026-11-10. Campos `capacidad_hm3`, `agua_actual_hm3`, `demarcacion`.
  - `datos/red_natura.geojson` — Red Natura 2000 / ZEPAs. Campos `tipo`, `designacion`.
  - Capa subestaciones: 659 objetos (IGN BTN Continua).
  - **AVISO:** capa `red-electrica` CADUCADA (TTL 30 días; dato 2026-08-07). Capa `embalses` TTL 7 días.
  - Licencia capas: IGN CC BY 4.0; © scne.es.

### OMIE (medición W6)
- **OMIE `curva_pbc`** (curvas de casación reales, 7 días): 70–87 % de la energía ofertada a
  ≤0 €/MWh; precio lo fija el 0,1–1,6 % superior de la pila. **Medición de W6**, documentada en
  `docs/plan-renovable-2035/mercado-y-pagos.md` y en el skill `sistema-energetico`. *No recalculado.*

### CAPEX yred
- **IRENA — Renewable Power Generation Costs in 2024** (jul-2025). TIC 2024 (USD/kW): FV 691,
  eólica terrestre 1.041, eólica marina 2.852, CSP 3.677, hidráulica 2.267, baterías 192 USD/kWh
  (BESS, −93 % desde 2010). LCOE: eólica 0,034, FV 0,043 USD/kWh. O&M: eólica 13,1 USD/kW·año,
  FV ≈7 USD/kW·año. Proyección 2029: FV <400 USD/kW (Europa/Asia), eólica 1.100–1.300 USD/kW.
  https://www.irena.org/Digital-Report/Renewable-Power-Generation-Costs-in-2024
  Resumen: https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2025/Jul/IRENA_TEC_RPGC_in_2024_Summary_2025.pdf
- **BNEF 2025** (vía IRENA): baterías turnkey ≈140 USD/kWh (mínimo histórico); 247 GWh añadidas en
  2025 (casi doble que 2024).
- **CNMC — Circular 7/2025, de 16 de diciembre** (valores unitarios de referencia de red,
  peninsular, aplicable 2026-01-01). Línea aérea 400 kV dúplex simple 339.622 €/km; doble 574.744;
  220 kV simplex simple 238.803 €/km (+486.094 fijo); subterránea 220 kV Cu 1.100 mm² 1.802.928 €/km;
  O&M 400 kV 2.827 €/km·circuito. Subestación 400 kV equipadas ≈1.334.846 €/UUFF (propuesta, memoria).
  BOE: https://www.boe.es/buscar/doc.php?lang=es&id=BOE-A-2025-26676
  Memoria CNMC: https://www.cnmc.es/sites/default/files/6336097.pdf
- **IDAE — BORALMAC (bombeo reversible).** Convocatoria 1 (2024): 100 M€, 4 proyectos, ≈2.000 MW /
  28.849 MWh (Alcántara-Cedillo «J.M. de Oriol II» 44,9 M€; Navaleo Torre del Bierzo 35,3 M€; Velilla
  del Río Carrión 10,7 M€; EcoEbre La Fatarella 9,1 M€). Convocatoria 2 (2025-2026): 165 M€, 7
  proyectos, 2.071 MW / 21.091 MWh, inversión subvencionable 755,5 M€ (Meirama/Cerceda 440 MW/3.520
  MWh 30 M€; Los Guajares 357/2.969 23,1 M€; TORREALII 33/991 5 M€; Grandas de Salime 247/3.810 45
  M€; Dehesa de Ganaderos/La Muela 95/772 7,1 M€; Baells 545/4.290 6 M€; La Barca 354/4.739 48,8 M€).
  **Costes referencia IDAE:** greenfield 1.100.000 €/MW + 150.000 €/MWh; brownfield 800.000 €/MW +
  110.000 €/MWh. 31 proyectos públicos seleccionados: 7,5 GW / 77,6 GWh.
  https://gvanext.gva.es/ca-es-valencia/contenido/2669/... · https://sede.idae.gob.es/eu/node/235 ·
  Resolución: https://sede.idae.gob.es/sites/default/files/documentos/2026/Almacenamiento/BORALMAC2/_411_resol_coad_conv_boralmac_ii.pdf
- **Enagás — Observatorio Tecnológico Hidrógeno (dic-2025).** CAPEX electrolizador 1.600 €/kW isla
  completa (agua, stacks, BoP, subestación, conexión, EPC), planta 50 MW 50 % PEM + 50 % ALK, 4.500 h
  equivalentes. SOEC 4.000–5.000 €/kW. IPCEI 2025: ALK/PEM ≈480–1.000 €/kW (stack/istema).
  https://www.enagas.es/content/dam/enagas/es/ficheros/transicion-energetica/red-hidrogeno/observatorio-tecnologico-hidrogeno/oth-informe-produccion-electrolisis-dic2025-esp.pdf
  IPCEI: https://ipcei.observatory.clean-hydrogen.europa.eu/hydrogen-landscape/production-trade-and-cost/electrolyser-cost
- **Hydrogen Bank UE (subastas H₂).** 2023: 7 proyectos, ≈1.502 MW (España 595 MW), 5,8 €/kg, prima
  0,37–0,48 €/kg. 2025: 15 proyectos, 2.336 MW (España 891 MW), 5,5 €/kg, prima 0,20–0,60 €/kg.
- **Orden TED/966/2026, de 15 de septiembre** — crea el mercado de capacidad del sistema eléctrico
  peninsular; retribuye potencia firme vía subasta competitiva; coeficientes de firmeza por tecnología
  pendientes de definir.
- **MACSE Italia (Terna, sep-2025)** — referencia almacenamiento: 10 GWh, precio medio ponderado
  12.959 €/MWh·año (techo 37.000 €/MWh·año).
- **Subastas REER (CNMC).** FV ≈24,47–31,60 €/MWh, eólica terrestre ≈27,90 €/MWh (strike CfD);
  292 MW ≤21 €/MWh. Tabla PNIEC (MW): eólica 2020 28.033 → 2030 50.333; FV 9.071 → 39.181; CSP
  2.303 → 7.303; hidráulica 14.109 → 14.609; total 54.129 → 112.914.
  https://www.cnmc.es/sites/default/files/4872899.pdf · https://www.cnmc.es/sites/default/files/3408659_14.pdf
- **Tipo de cambio.** 1 EUR = 1,08 USD (media 2024). IRS: https://www.irs.gov/es/individuals/international-taxpayers/yearly-average-currency-exchange-rates
  · Fed (ALFRED CCUSMA02EZA618N): 2024 0,92462 EUR/USD.

---

## B. Fuentes MODELO — simulación propia (NO son medición)

- **ERA5 (Open-Meteo archive-api)** — reanálisis climático. 22 localizaciones, 8.760 h (año 2025),
  `wind_speed_100m` + `shortwave_radiation`, timezone Europe/Madrid.
  https://archive-api.open-meteo.com/v1/archive
- **modelo.py** — curvas de potencia eólica (cut-in 2,5; rated 10; cut-out 25 m/s) y FV; calibración
  k≈1,19 a CF medidos (eólica 20,8 %, FV 19,3 %). Genera perfiles horarios.
- **simulacion.py** — despacho horario 8.760 h: nuclear base must-run, hidráulica (tope diario/anual),
  eólica/FV por disponibilidad, CSP/baterías/bombeo/H₂ con round-trip, import/export, DR, vertido y
  energía no servida. Cierre energético ±1 % (residual ΔSOC).
- **resultados_simulacion.json** — escenarios B_recomendado, B_firmeza_completa, A_sin_nuclear,
  B_demanda_baja, B_demanda_alta.
- **presupuesto.json** — CAPEX por partida con fuente y rango.

**CF medidos usados en calibración [MEDIDO]:** eólica 20,8 %, FV 19,3 %, nuclear 83 % (registro
REE/MITECO 2025). Estacionalidad eólica [MODELO calibrado]: invierno CF 27,4 % vs verano 20,6 %;
punta neta invernal 58 GW; 4 episodios de estrés >24 h (máx. 43 h).

---

## C. Fuentes secundarias (demanda 2035, contexto)

- **Escenarios de demanda 2035 (EY/ITT):** 377–480 TWh. Impulsores: data centers/IA, VE, bombas de
  calor, reindustrialización. *Consultado vía web_search (dic-2026); cifra secundaria, no primaria.*
- **OMIE / OMIClear — Informe anual 2025:** cuotas de mercado España 2025 (FV 19,6→22,4 %, hidráulica
  14,5→14,8 %); 256,7 TWh España. https://www.omiclear.pt/sites/default/files/2026-03/informe-anual-2025_2.pdf
- **nTeaser (precios baterías ready-to-build España):** ≈65.000 €/MW medio (Q4-2025), máx
  105.000–110.000 €/MW. *Dato de mercado; usado solo cualitativamente (unidades dudosas vs IRENA).*
  https://elperiodicodelaenergia.com/las-baterias-ya-son-maduras-en-espana-...
- **FEDER almacenamiento (Iberdrola, dic-2025):** 170 M€ para baterías/bombeo/almacén térmico en
  Extremadura, Galicia, CyL, Asturias, Andalucía, C. Valenciana.
  https://www.iberdrolaespana.com/es/sala-comunicacion/noticias/subasta-ayudas-feder-almacenamiento-energia-bess

---

## D. Datos descartados o bloqueados (traza de lo que NO se usó)

- **Energy-Charts (api.energy-charts.info/public_power?bzn=ES):** DESCARTADO. Series vacías 2025;
  2026 incoherente (lignito ≈11 GW, demanda ≈56 GW vs real ≈30 GW).
- **ESIOS:** sin clave (exigida desde nov-2025). **ENTSO-E:** sin token (buscado en `~/Projects`,
  `~/.hermes`, systemd, `.env`, crontab — no hay).
- **Open-Meteo `forecast` / `renewables` / `power-api`:** forecast limitado a 2026-09-04…2026-12-21;
  renewables/power-api no resuelven (curl exit 6). Solo `archive-api` (ERA5) sirve para 2025.
- **`datos/entsoe_mix.json`:** no existe (exit 2).
- **Repo `SistemaEnergetico`:** ausente en la VM (solo PC Windows).
- **Capas de recurso (viento/irradiación) en OpenInfraES:** no existen → recurso vía ERA5 (modelo).
- **`pdftotext`:** no instalado en la VM → PDFs vía `web_extract`.

---

## E. Credenciales

Ninguna credencial utilizada ni reproducida. Cualquier token/API key visto durante el trabajo →
**[REDACTED]**. Secretos solo en `.env`, nunca en notas, commits ni chat.

---

## F. Nuclear (variantes — §14 y `variantes-nucleares.md`)

**Parque y calendario (MEDIDO):**
- **CSN** — Informe Resumen congreso diputados 2025: fin de vida diseño y de explotación por reactor;
  generación 2025 (Almaraz I 7.648,7 GWh CF 86,69 %; Ascó I 7.991,3 CF 92,19 %; total ≈51,6 TWh).
  https://www.csn.es/documents/d/portal-csn/informe-resumen-congreso-de-los-diputados-csn-2025_web
- **Foro Nuclear** — datos a 31-may-2025 (autorizaciones de explotación; calendario 2019); Resumen
  ejecutivo 2024/2025. https://www.foronuclear.org/wp-content/uploads/energia2025/cap.3/03.02.htm
- **Orden TED/864/2026** (BOE 14-ago-2026) — Almaraz I+II hasta **8-jun-2030**; CSN informe favorable
  16-jul-2026. https://www.boe.es/buscar/doc.php?id=BOE-A-2026-17057
- **Orden TED/1269/2024** (BOE 17-nov-2024) — Trillo hasta **16-nov-2034**.
  https://www.boe.es/buscar/doc.php?id=BOE-A-2024-23942
- **Protocolo ENRESA-eléctricas mar-2019** — calendario de cese 2027-2035; inversión extensión flota→2035
  hasta **1.445 M€** (Almaraz 605, Ascó 360, Vandellós 480). El Mundo 23-mar-2019.
- **OpenInfraES** — `datos/plantas.geojson`: parque nuclear real (7 reactores, 7.117 MW).

**Combustible gastado y residuos (MEDIDO):**
- **7º PGRR** — BOE-A-2024-440 (8-ene-2024): ATI/ATD en cada central, AGP previsto 2072; coste
  2024-2100 **20.220 M€** (total 1985-2100 28.156 M€). https://www.boe.es/diario_boe/txt.php?id=BOE-A-2024-440
- **ENRESA** — Estado Información No Financiera 2024: fondo **8.677 M€** (2024); tasa residuos
  **10,36 €/MWh** (jun-2024); desmantelamiento **17.520 M€**, residuos/gastado **2.847 M€**. xataka 2024.
- **MITECO/CSN** — Octavo Informe Nacional Convención Seguridad Combustible Gastado (piscinas→seco).

**Coste nuclear y extensión (MEDIDO):**
- **CASME/IEA** — «El coste real de renunciar a la energía nuclear en España» (abr-2025): LTO <40 €/MWh;
  combustible 5, O&M 15, inv. recurrentes 10, amortización 10 €/MWh.
- **Endesa 2023 / Lazard 2025 / observatorio2030 / fundaciónrenovables** — coste nuclear España:
  63 €/MWh (Endesa), 71 $/MWh (Lazard existente), **141-220 $/MWh nuclear nueva** (Lazard), >65 €/MWh (sector).
- **Jefferies / Goldman Sachs / eldiario / Expansion / Onda Cero / econoniadigital / elsaltodiario** —
  extensión: 150 M€ Almaraz→2030; 3.414-4.378 M€ valor prórroga 10 años; +500-700 M€/año EBITDA;
  sobrecoste sistémico Sanz/García 3.831 M€ + 26.129 M€ pérdidas renovables; Fabra/CEMFI subida precio.

**SMR (MEDIDO):**
- **Energy for Growth Hub (sep-2025) / Kudos DFO (Noruega) / WNISR 2025 / nuclearsummitexpolat / IAEA /
  NEA SMR Dashboard** — estado SMR: BWRX-300 Darlington (licencia CNSC abr-2025, red 2028-2030, ≈18 k$/kW);
  NuScale (certificado NRC may-2025, Idaho cancelado nov-2023, ENTRA1+TVA 6 GWe sep-2025, ≈20 k$/kW);
  Rolls-Royce (GDA Step 3 dic-2026, early 2030s, £2.500 M UK); Holtec SMR-300 (mid-2030s, Palisades).
- **Fundación Bankinter / CSN Alfa 65 / ABC (24-feb-2025) / CELEX 52026DC0117 / eldiario** — SMR España:
  sin programa autorizado; I+D (Ciemat, ENSA, Enusa, IDOM, Empresarios Agrupados); Alianza Industrial
  Europea SMR (340 miembros, 12 españoles, despliegue ≥2030); Ceiden grupo SMR (Xavier Jardí).

**Nuevas centrales grandes (MEDIDO):**
- **urgewald Debt/Delays/Dependencies (abr-2026) / reality-of-nuclear-plants.xyz / IEEFA (feb-2023) /
  greenenergy.net / EANF / nuclearenergyisnotthesolution.com** — Olkiluoto 3 (+14 años, €3→11 bn,
  ≈6.900 €/kW); Flamanville (+12, €3,3→13-20 bn, ≈8.000-11.600 €/kW); Hinkley C (+5-6, £18→35 bn,
  ≈10.200-12.800 €/kW); Vogtle (+7, $14→30-35 bn, ≈12.600-14.700 €/kW); Barakah/Corea serie (5-8 años,
  ≈3.000-5.000 €/kW).

---

*Generado por Leo (W5), 2026-12-06. Trazabilidad de cada cifra del plan en §1-§14 de
`plan-renovable-2035.md` y de `variantes-nucleares.md` apunta a esta lista.*