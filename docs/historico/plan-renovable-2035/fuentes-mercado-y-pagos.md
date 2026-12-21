# Fuentes · Mercado y pagos eléctricos 2035 (W6)

Corte: **6 de diciembre de 2026**. Convención: **[D]** dato primario; **[S]** fuente secundaria o
prensa sectorial; **[M]** elaboración propia sobre las anteriores. Cuando la cifra se obtuvo a través
de un buscador sin descargar el documento original, se indica.

## 1. Precios y casación (datos primarios)

| # | Fuente | Qué sostiene | URL | Fecha |
|---|---|---|---|---|
| 1 | **OMIE · mercado diario (MARGINALPDBC)** | Precio ES por cuartos de hora, 96/día. Serie usada: 1-nov a 5-dic-2026 (35 días, 3.360 cuartos). | `https://www.omie.es/es/file-download?parents%5B0%5D=marginalpdbc&filename=marginalpdbc_AAAAMMDD.1` | descarga 6-dic-2026 |
| 2 | **OMIE · curvas de casación (curva_pbc)** | Ofertas de compra/venta con precio, potencia y marca casada; 7 días (19, 22, 25, 29-nov; 2, 4, 5-dic-2026). Base del cálculo pay-as-bid y de la franja marginal. | `https://www.omie.es/es/file-download?parents%5B0%5D=curva_pbc&filename=curva_pbc_AAAAMMDD.1` | descarga 6-dic-2026 |
| 3 | **OMIE · precio de hoy** | 6-dic-2026: media 210,25 €/MWh, mín 166,6 (13:15), máx 243,54 (23:00). | `https://www.omie.es/es/market-results/daily/daily-market` | 6-dic-2026 |
| 4 | **MIBGAS / OMIP (vía TecnoAp21, prensa sectorial)** [S] | Gas *day-ahead* ≈80 €/MWh (dic-2026); futuros gas 2027 ≈63,5 y 2028 ≈38,9 €/MWh; OMIP electricidad 2027 122,57 / 2028 69,05 / 2029 62,25 / 2030 59,75 €/MWh; PPA 2027-2031 74,52 y 2027-2036 63,41 €/MWh. | `https://www.tecnoap21.com/` (cotización 30-nov-2026, consultada vía buscador) | 30-nov-2026 |
| 5 | **Mercado ETS (Sendeco2 / prensa de mercado)** [S] | CO₂ a 84,05 €/t el 4-dic-2026; media 2026 79,48; rango 62-91 €/t. | `https://www.sendeco2.com/` (consulta vía buscador) | 4-dic-2026 |

## 2. Sistema eléctrico español (datos primarios)

| # | Fuente | Qué sostiene | URL | Fecha |
|---|---|---|---|---|
| 6 | **REE · Informe del Sistema Eléctrico 2025** | Demanda 256.086 GWh (269.753 con autoconsumo); renovables 55,5 % (56,6 % con autoconsumo); eólica 21,6 %, nuclear 19,0 %, solar FV 18,4 %, CCGT 16,8 %, hidro 12,4 %; pico 40.070 MW (15-ene-2025); exportaciones 12.794 GWh. | `https://www.sistemaelectrico-ree.es/sites/default/files/informes/2026/ise-2025.pdf` | 2026 |
| 7 | **ESIOS/ENTSO-E vía MCP OpenInfraES** | Estado en vivo: demanda 29.680 MW (6-dic 09:15), CO₂ 0,11 t/MWh, bombeo (turbina 260 MW / consumo 959 MW), intercambios FR +119 / PT +269 / MA +158; mix del día hasta 09:30: gas 36,75 %, nuclear 23,24 %, eólica 18,84 %, hidro 10,39 %, bombeo 3,45 %; fuente ENTSO-E A75. | `http://127.0.0.1:8642/api/mcp` (local) · `https://transparency.entsoe.eu/` | 6-dic-2026 |
| 8 | **OpenInfraES · agregado de potencia instalada** | 125.331 MW en registro (excluye desmanteladas): eólica 31.325, solar FV 27.171, CCGT 24.562, hidro 16.757, cogeneración 7.164, nuclear 7.117, fuel-gas 4.337, bombeo 3.425, termosolar 2.302, carbón 1.820 MW. | `datos/agregado_plantas_tecnologia.csv` (repo local) · RAIPEE/ELECTRA | 6-dic-2026 |

## 3. Factura, peajes e impuestos

| # | Fuente | Qué sostiene | URL | Fecha |
|---|---|---|---|---|
| 9 | **CNMC · Boletín de indicadores eléctricos (jul-2026)** | Coste medio por componente Abr-2025/Mar-2026: total 13,34 c€/kWh; peaje T&D 3,22; cargos 1,98; capacidad 0,02; energía 8,05; otros 0,08. Reparto 64 % energía / 23 % T&D / 12 % cargos. En BT: 62/26/12. | `https://www.cnmc.es/sites/default/files/6750305.pdf` | jul-2026 |
| 10 | **BOE · Resolución CNMC 18-dic-2025 (peajes 2026)** | 2.0 TD: potencia P1 23,324952 y P2 0,443770 €/kW·año; energía P1 0,033261, P2 0,016409, P3 0,000077 €/kWh. Base de la factura tipo. | `https://www.boe.es/diario_boe/txt.php?id=BOE-A-2025-26348` | 22-dic-2025 |
| 11 | **Agencia Tributaria · IEE** | Tipo general 5,11269632 %; rebaja al 0,5 % solo del 22-mar al 31-may-2026 (RDL 7/2026); desde 1-jun-2026 tipo ordinario. | `https://sede.agenciatributaria.gob.es/Sede/impuestos-especiales-medioambientales/impuesto-especial-sobre-electricidad/medidas-tributarias-combatir-crisis-energetica-electricidad.html` | 25-nov-2026 |
| 12 | **Agencia Tributaria / prensa especializada** [S] | IVA electricidad 21 % (tipo general) en nov-dic 2026; IVA deducible para empresas. | `https://www3.agenciatributaria.gob.es/` · `https://roams.es/energia/guias/factura-luz/iva-factura-luz/` | dic-2026 |
| 13 | **RD 446/2023 (BOE-A-2023-14048)** | PVPC: cesta de futuros OMIP con pesos 10 % mensual / 36 % trimestral / 54 % anual; coeficientes A/B transitorios (2024: 0,75/0,25; 2025: 0,6/0,4). | `https://www.boe.es/diario_boe/txt.php?id=BOE-A-2023-14048` | 14-jun-2023 |
| 14 | **MITECO · nota de prensa 13-jun-2023** | Peso de futuros en el PVPC: 25 % en 2024, 40 % en 2025 y 55 % en 2026. | `https://www.miteco.gob.es/content/dam/miteco/es/prensa/230613_ndpelgobiernoapruebalanuevametodologiadecalculodelatarifareguladadelaelectricidad_tcm30-589760.pdf` | 13-jun-2023 |

## 4. Mecanismos y evidencia internacional

| # | Fuente | Qué sostiene | URL | Fecha |
|---|---|---|---|---|
| 15 | **Reglamento (UE) 2024/1747** | Art. 19 *quinquies*: los regímenes de apoyo directo a la inversión en nueva generación renovable (y nuclear) deben ser CfD bidireccionales para contratos desde el 17-jul-2027 (17-jul-2029 para híbridos marinos); participación voluntaria. | `https://eur-lex.europa.eu/legal-content/ES/TXT/HTML/?uri=OJ:L_202401747` | 26-jun-2024 |
| 16 | **Comisión Europea · Directrices CfD (DO C 19-dic-2025)** | Diseño de los CfD: referencia al precio de mercado, límites de ingresos y reparto del excedente a consumidores finales. | `https://eur-lex.europa.eu/legal-content/ES/TXT/PDF/?uri=OJ:C_202506701` | 19-dic-2025 |
| 17 | **GOV.UK · CfD Allocation Round 6 results** | Strikes AR6: solar 50,07 £/MWh; eólico terrestre 50,90; eólico marino 58,87; flotante 139,93 (precios 2012). 3.288 MW solar, 990 MW eólico terrestre, 3.363 MW marino. | `https://www.gov.uk/government/publications/contracts-for-difference-cfd-allocation-round-6-results` | 3-sep-2024 |
| 18 | **GOV.UK · CfD and Capacity Market update 2025 / NESO** | Capacidad: T-1 2025/26 £20/kW·año; T-4 2028/29 £60/kW·año; T-4 2029/30 £27,10/kW·año (40,1 GW); Net CONE £49 y techo £75/kW·año. | `https://www.gov.uk/government/publications/contracts-for-difference-and-capacity-market-scheme-update-2025/contracts-for-difference-and-capacity-market-scheme-update-2025-accessible-webpage` · `https://www.neso.energy/news/delivering-reliability-gb-consumers-capacity-market-action` | 2025-2026 |
| 19 | **Ofgem / FTI Consulting (2023)** | Análisis de precios locales en GB; el Balancing Mechanism es pay-as-bid y genera ofertas desviadas del coste marginal (~129 % de uplift sobre SRMC). | `https://www.ofgem.gov.uk/sites/default/files/2023-10/FINAL%20FTI%20Assessment%20of%20locational%20wholesale%20electricity%20market%20design%20options%20-%2027%20Oct%202023%205.pdf` | oct-2023 |
| 20 | **DESNZ · REMA Options Assessment (mar-2024)** y rechazo del pay-as-bid | El Gobierno británico descartó el pay-as-bid por no cumplir «least cost» y confianza inversora; el REMA cifra en ~£35 bn (2023-2050) el coste de no reformar. | `https://assets.publishing.service.gov.uk/media/65eb48f362ff48ff7487b30a/rema-options-assessment.pdf` · `https://housingevidence.ac.uk/wp-content/uploads/2024/10/011024-Electricity-Report-v6.pdf` | mar-2024 / oct-2024 |
| 21 | **UK Parliament · «The cost of energy»** | Estudio 2025: pasar de pay-as-clear a pay-as-bid en 2023 habría ahorrado £273 M nominales en 2025 (~1 %). | `https://publications.parliament.uk/pa/cm5902/cmselect/cmesnz/416/report.html` | 2025 |
| 22 | **CNE Chile · licitaciones de suministro** | Precio medio 23,8 US$/MWh en 2021 (mínimo); 56,679 US$/MWh en la licitación 2023/01 (adjudicada may-2024); contratos regulados de largo plazo. | `https://www.cne.cl/prensa/prensa-2024/5-mayo-de-2024/licitacion-de-suministro-electrico-a-clientes-regulados-alcanzo-precio-de-56679us-mwh/` · `https://www.cne.cl/wp-content/uploads/2025/01/RCiudadano_N5.pdf` | 2024-2025 |
| 23 | **AEMC (Australia)** | Mercado de energía con techo de precio 20.300 $/MWh (2025-26), umbral acumulado 1.823.600 $ y precio administrado 600 $/MWh; techo progresivo a 22.800 $/MWh en 2027. | `https://www.aemc.gov.au/news-centre/media-releases/aemc-updates-market-price-cap-2025-26` | 2025 |
| 24 | **CAISO/CPUC/CEC · Final Root Cause Analysis (ago-2020)** | Apagones rotativos: clima extremo, objetivos de adecuación de recursos que no siguieron el ritmo del cambio de mix, y prácticas de mercado. | `https://www.cpuc.ca.gov/news-and-updates/all-news/caiso-cpuc-cec-issue-final-report-on-causes-of-august-2020-rotating-outages` | 13-ene-2021 |
| 25 | **ENTSO-E · Bidding Zone Review (2025)** y JRC | Dividir Alemania-Luxemburgo en 5 zonas daría 251-339 M€/año de eficiencia; Alemania mantuvo la zona única (dic-2025); ACER estima el beneficio ~70 % mayor. | `https://www.entsoe.eu/network_codes/bzr/` · `https://publications.jrc.ec.europa.eu/repository/bitstream/JRC142047/JRC142047_01.pdf` | 28-abr-2025 / dic-2025 |
| 26 | **Comisión Europea · SA.112483 (mecanismo de capacidad España)** | Notificado 9-sep-2025; subasta de disponibilidad pagada *as-bid* en €/MW y año; retribución independiente de la energía producida. Autorización: 9.000 M€/10 años (prensa, may-2026). | `https://ec.europa.eu/competition/state_aid/cases1/202627/SA_112483_75.pdf` · `https://elpais.com/economia/2026-05-29/bruselas-autoriza-a-espana-a-pagar-9000-millones-a-las-electricas-para-garantizar-la-estabilidad-del-suministro.html` | sep-2025 / may-2026 |
| 27 | **MITECO · subastas de almacenamiento (2025)** | Convocatoria 700 M€ (30-may-2025); resolución 818,3 M€ a 126 proyectos (2,2 GW / 9,4 GWh, 30-dic-2025); costes subvencionables: stand-alone 250 €/kWh (300 con grid-forming), bombeo nuevo 1.500 €/kW; reparto provisional: stand-alone 720 MW/2.848 MWh (56.430 €/MWh; 3,96 h), bombeo 182,5 MW/1.327 MWh (71.297 €/MWh; 7,27 h). | `https://www.miteco.gob.es/es/prensa/ultimas-noticias/2025/mayo/el-miteco-lanza-700-millones-en-ayudas-para-almacenamiento-energ.html` · `https://www.pv-magazine.es/2025/10/24/la-convocatoria-para-almacenamiento-energetico-a-gran-escala-reparte-839-708-779-euros-a-145-proyectos/` | may-dic 2025 |
| 28 | **Subastas REER España 2021** | Ene-2021: 3.034 MW a 24,47 €/MWh (FV) y 25,31 (eólica); oct-2021: 3.124 MW a 31,65 y 30,18. | `https://www.omie.es/sites/default/files/2021-01/210128_np_sreer_es.pdf` · `https://www.lamoncloa.gob.es/serviciosdeprensa/notasprensa/transicion-ecologica/Paginas/2021/201021-subasta-renovables.aspx` | 2021 |

## 5. Pliego de W5 (datos del sistema 2035)

| # | Fuente | Qué sostiene | URL / fichero | Fecha |
|---|---|---|---|---|
| 35 | **W5 · `datos-w5-para-w6.md`** | Mix 2035 (renovable ≈460 TWh: eólica 237, FV 186, CSP 4, hidro 39; nuclear puente 52 TWh); almacenamiento (baterías 35 GW/180 GWh, bombeo 15/150, CSP 5/50, H₂ 22-25 GW/2.000-2.500 GWh); firmeza (pico neto 59,8 GW, ~152 GW despachable, ~60 GW a retribuir); NS 0,47 % moderada / 0,25 % completa; vertido 10,6/10,3 %; demanda alta 480 TWh rompe el sistema (NS 1,20 %). | `docs/plan-renovable-2035/datos-w5-para-w6.md` | 6-dic-2026 |
| 36 | **W5 · `plan-renovable-2035.md` §1, §4, §5, §7, §8, §12** | CAPEX/OPEX por tecnología (eólica 75-96 G€, FV 43-57 G€, CSP 9,2 G€, baterías 23-32 G€, bombeo 9,8-35,7 G€, H₂ 40+40-100+24-48 G€); CF medidos 2025 (eólica 20,78 %, FV 19,31 %, nuclear 83 %); red 231-331 km + 6-9 GW interconexión, CAPEX 1,5-3,7 G€; presupuesto total 214-310 G€; cierre ±3 %. | `docs/plan-renovable-2035/plan-renovable-2035.md` | 6-dic-2026 |
| 37 | **W5 · `fuentes.md`** | Fuentes de W5: IRENA TIC 2025 (CAPEX eólica 1.041 USD/kW, FV 691, CSP 3.677, baterías 240, bombeo 1.900-2.800); Hydrogen Bank (OPEX electrolizador 46-50 €/kW·año, H₂ 5,5 €/kg); CNMC (peaje T&D 3,22 c€/kWh, red 1,5 G€/135 km); REE/ESIOS (CF 2025); IEA WEO 2026 (demanda 2035 393 TWh). | `docs/plan-renovable-2035/fuentes.md` | 6-dic-2026 |

## 6. Nuclear: variantes y calendario de cierre

| # | Fuente | Qué sostiene | URL / fichero | Fecha |
|---|---|---|---|---|
| 38 | **BOE · Orden TED/864/2026 (BOE-A-2026-17756)** | Renueva la autorización de Almaraz I+II hasta el **8-jun-2030** y afirma expresamente que **no altera el calendario de cierre del resto del parque** (cese previsto 2035). Revoca la Orden TED/773/2020. | `https://www.boe.es/buscar/doc.php?id=BOE-A-2026-17756` | 14-ago-2026 |
| 39 | **W5 · `datos-nuclear-para-w6.md`** | Deltas por variante: A sin nuclear +60-110 G€ CAPEX, +12-22 €/MWh, 4.000 GWh almacén, NS 0,30 %; B puente referencia (NS 0,25 %, 2.880 GWh); B oficial calendario +30-70 G€, +5-15 €/MWh; SMR y grandes nuevas 0 en 2035. Costes nuclear: OPEX marginal ≈20 €/MWh, completo 45-71 €/MWh, tasa residuos 10,36 €/MWh (ENRESA), desmantelamiento 17.520 M€. Δ almacenamiento A vs B: +1.120 GWh (baterías +15 GW/120 GWh, H₂ +10 GW elect +1.000 GWh almacén +10 GW turbina, DR +5 GW) → Δ CAPEX firmeza 45-89 G€. | `docs/plan-renovable-2035/datos-nuclear-para-w6.md` | 6-dic-2026 |
| 40 | **W5 · `variantes-nucleares.md`** | Calendario oficial reactor a reactor (7 reactores, 7.117 MW, CF 83 %): Almaraz I+II 8-jun-2030, Ascó I 1-oct-2030, Cofrentes 30-nov-2030, Ascó II 2032, Vandellós II feb-2035, Trillo may-2035 (TED/1269/2024). Hallazgo crítico: en 2035 el parque ya no existe sin nuevas prórrogas CSN. Extensión flota → 2035: hasta 1.445 M€; prórroga 10 años: 3.414-4.378 M€ (Jefferies/GS) + hasta 26.129 M€ pérdidas renovables (Sanz/García). | `docs/plan-renovable-2035/variantes-nucleares.md` | 6-dic-2026 |
| 41 | **Fuentes nucleares de W5 (`fuentes.md` §F)** | CASME/IEA (OPEX marginal), Endesa 2023 / Lazard 2025 / IPCC (coste completo nuclear), ENRESA jun-2024 (tasa residuos 10,36 €/MWh), Foro Nuclear / Protocolo ENRESA-eléctricas 2019 (calendario cese), CSN Informe Resumen 2025 (CF), BNEF/IRENA (CAPEX baterías 130-178 €/kWh), Enagás 2025 (electrolizador 1.600 €/kW). | `docs/plan-renovable-2035/fuentes.md` §F | 6-dic-2026 |

## 7. Elaboración propia (cálculos)

| # | Cálculo | Método | Fichero |
|---|---|---|---|
| 29 | Serie de 35 días (3.360 cuartos): media 177,81; mediana 199,81; p5 3,41; p95 286,46; 8,3 % <20; 1,4 % <0; 71,5 % >150; 48,5 % >200. | Descarga y parseo de los CSV de OMIE; estadística en Python. | `/home/nan/.hermes/cache/scratch/w6/omie_hist.json` |
| 30 | Franja marginal y energía ofertada a ≤0 €/MWh (7 días). | Parseo de `curva_pbc`: suma de MW casados por precio; franja = energía ofertada al precio marginal o superior / energía total. | `/home/nan/.hermes/cache/scratch/w6/res_curva_*.json` |
| 31 | Pay-as-bid con las mismas ofertas: −21,36 a −145,79 €/MWh. | Pago = Σ(precio ofertado × energía casada) / energía casada; contrafactual mecánico, sin re-oferta. | `sim_resultados.json` |
| 32 | Mecanismos (spot, PVPC 45/55, CfD 60, CfD 63,41, collar 30/90) sobre los 35 días y perfil ESIOS. | Precio medio ponderado por perfil, desviación de medias diarias, p5/p95, coste a 256 TWh. | `sim_resultados.json` |
| 33 | Factura 2.0 TD (4,4 kW, 3.500 kWh, 29/26/45): 18,33 / 30,71 / 22,74 / 15,72 c€/kWh según escenario de energía. | Peajes BOE 2026 + cargos CNMC 1,98 c€/kWh + energía + IEE 5,1127 % + IVA 21 %. | cálculo en `w6/` |
| 34 | Coste variable CCGT: 176,3 / 170,1 / 161,6 €/MWh (η 0,55/0,57/0,60). | $P_{gas}/\eta + (0,202/\eta)\cdot P_{CO_2}$ con gas 80 y CO₂ 84,05. | cálculo en `w6/` |
| 42 | **LCOE y strike CfD 2035**: eólica 37-46 €/MWh, FV 31-40 (WACC 5 %); strike ponderado 43,5 (rango 34-51). | LCOE = (CAPEX/kW × CRF + OPEX/kW) / (8760 × CF), con CAPEX y CF de W5, CRF 25 años. | cálculo en esta sesión |
| 43 | **Coste de firmeza 2035**: H₂ 9,5-16,3 G€/año (neto 7,7-14,6 tras venta H₂ + prima); resto (baterías/bombeo/CSP) 3,8-6,3 G€/año; total 27-49 €/MWh sobre 430 TWh. | CAPEX anualizado (CRF 20 a para H₂, 12 a baterías, 40 a bombeo) + OPEX; revenue H₂ a 5,5 €/kg + prima Hydrogen Bank 0,20-0,60 €/kg. | cálculo en esta sesión |
| 44 | **Coeficientes de firmeza**: H₂ 0,40; baterías/bombeo 0,90; hidro 0,95; CSP 0,85; DR 0,80; importes 0,85. Total 111,7 GW firmes (1,87× pico 59,8 GW). | Horas útiles del H₂ (~200 h/año de calmas >24 h, W5) / horas de punta; referencias UK capacity market y MACSE. | cálculo + juicio (E) |
| 45 | **Cuenta 2035 cerrada**: energía 38 + red 33 + cargos 7 + firmeza 38 + ajustes 3 + margen 10 = 129 €/MWh (12,9 c€/kWh); con impuestos 16,4 c€/kWh. Escenario 480 TWh: 133-165 €/MWh. | Suma de componentes con datos W5; impuestos IEE 5,1127 % + IVA 21 %. | cálculo en esta sesión |
| 46 | **Escenario sin nuclear (A)**: 129 + 12-22 = **141-151 €/MWh** (14,1-15,1 c€/kWh); con impuestos **17,9-19,2 c€/kWh**. Reparto: firmeza 38→50-60 (Δ CAPEX 45-89 G€ anualizado CRF 15 a), red 33→34-35 (+20 GW evacuación), energía ~38-40 (volumen CfD sube, nuclear cae). | Δ de W5 (Δ CAPEX × CRF / 496 TWh) + reparto en mis componentes. | cálculo en esta sesión |
| 47 | **Escenario calendario oficial (B oficial)**: 129 + 5-15 = **134-144 €/MWh**; nuclear parcial (Vdellós+Trillo hasta may-2035). | Δ de W5 (`datos-nuclear-para-w6.md` §1). | W5 |
| 48 | **SMR y grandes nuevas = 0 €/MWh en 2035** (no operativas; FOAK 2035-2045, 11-18 años construcción). Post-2035: LCOE 141-220 $/MWh vs renovable 37-70 $/MWh. | W5 `variantes-nucleares.md`. | W5 |

## 8. Limitaciones de fuente (honestidad)

1. **No hay ofertas individuales por agente**: OMIE publica agregados. El pay-as-bid solo se puede
   aproximar como se ha hecho (mismas ofertas), y el resultado demuestra que no es evaluable.
2. **No hay demanda horaria real de los 35 días** en el repo: se usa la previsión ESIOS como forma.
3. **Coste de capital por proyecto**: el *strike* CfD ya no es una estimación a priori: sale del LCOE
   con el CAPEX/OPEX y los CF medidos de W5 (43,5 €/MWh ponderado, rango 34-51). Queda la incertidumbre
   del WACC (5-7 %) y del CAPEX (rango 75-96 G€ eólica, 43-57 G€ FV).
4. **Precio del gas y del CO₂**: cotizaciones puntuales (30-nov y 4-dic-2026), no series diarias
   completas; la descomposición de la volatilidad es indicativa.
5. **Cargos del sistema**: se usa el promedio CNMC (1,98 c€/kWh); el desglose por periodos de la
   orden de cargos 2026 no se ha podido descargar (la página del MITECO devuelve 404). No afecta al
   orden de magnitud, sí al detalle de la factura.
6. **Escenario nuclear**: el Δ €/MWh por variante (A +12-22, B oficial +5-15) es el modelo de W5; yo
   lo reparto en mis componentes (§3.3bis) pero no lo he simulado hora a hora. La decisión de si se
   prorroga el nuclear más allá de TED/864/2026 es política (CSN + Gobierno), no técnica: el diseño de
   pagos debe cubrir ambos casos.
