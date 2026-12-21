# Variantes nucleares — Plan Renovables 2035 (W5)

**W5 (Leo) · 2026-12-06 · Ampliación del informe: qué pasa si no hay nuclear, si se mantiene, si hay
SMR o si se construyen centrales nuevas. Cada cifra con fuente; estimaciones etiquetadas [MODELO].**

Documento complementario a `plan-renovable-2035.md`. Fuentes en `fuentes.md` §F (nuclear) y en línea.

---

## Punto de partida: el parque nuclear real y su calendario oficial [MEDIDO]

**7 reactores, 7.117 MW** (registro OpenInfraES; REE 7.118 MW). Generación 2025 ≈ **51,6 TWh**,
CF medio ≈ 83 % [MEDIDO, CSN Informe Resumen 2025].

| Reactor | Potencia MW | Fin vida diseño | Autorización vigente | **Cese previsto (calendario oficial)** | ¿Extensión posible? |
|---|---|---|---|---|---|
| Almaraz I | ≈1.008 | 1-may-2021 | 23-jul-2020 → **8-jun-2030** | **8-jun-2030** (Orden TED/864/2026) | Sí — CSN favorable 16-jul-2026; más allá exige nuevo informe |
| Almaraz II | ≈1.008 | 8-oct-2023 | 23-jul-2020 → **8-jun-2030** | **8-jun-2030** (Orden TED/864/2026) | Ídem |
| Ascó I | ≈990 | 29-ago-2023 | 27-sep-2021 | **2-oct-2030** | Sí — informe CSN |
| Cofrentes | ≈1.064 | 14-oct-2024 | 18-mar-2021 | **30-nov-2030** | Sí — informe CSN |
| Ascó II | ≈997 | 23-oct-2025 | 27-sep-2021 | **2-oct-2031** (sep-2032 si prórroga) | Sí — informe CSN |
| Vandellós II | ≈1.045 | 12-dic-2027 | 23-jul-2020 → 26-jul-2030 | **feb-2035** (renovación desde jul-2030) | Sí — pero necesita renovación |
| Trillo | ≈1.003 | 23-may-2028 | 17-nov-2024 → **16-nov-2034** (Orden TED/1269/2024) | **may-2035** | Ya prorrogado a 2034 |

**Fuentes:** CSN Informe Resumen congreso 2025; Foro Nuclear (datos 31-may-2025); Orden TED/864/2026
(BOE 14-ago-2026, Almaraz hasta 8-jun-2030); Orden TED/1269/2024 (Trillo hasta 16-nov-2034);
Protocolo ENRESA-eléctricas mar-2019 (calendario de cese 2027-2035).

**⚠ HALLAZGO CRÍTICO:** el calendario oficial cierra **Almaraz I+II, Ascó I y Cofrentes en 2030**,
**Ascó II en 2031-2032**, y **Vandellós II + Trillo en 2035**. Es decir, **en 2035 el parque ya no
existe** (cesan todos antes o a mediados de 2035). Para tener **7,1 GW nucleares durante todo 2035**
(el «puente» del plan principal) harían falta **extensiones más allá del calendario vigente** —
nuevas autorizaciones CSN + inversión. Esto matiza la variante B.

---

## A) SIN NUCLEAR — 100 % renovable estricto [MODELO, simulación hora a hora]

La variante que David pidió de entrada: quitar los 52 TWh de puente nuclear y sustituirlos solo con
renovable + almacenamiento.

### Balance rehecho (simulación 8.760 h, CF medido 2025, demanda 430 TWh)

| Configuración | Renovables | Almacenamiento | **NS** | Vertido | ¿Cierra? |
|---|---|---|---|---|---|
| A1 — mismo almacén que B (2.880 GWh) | 497 TWh (eol 140/FV 120) | batt 35/180, H₂ 25/2.500/45, DR 25 | **0,55 % (264 h)** | 8,9 % | ❌ no llega a <0,5 % |
| **A2 — almacén reforzado** | 496 TWh (eol 140/FV 120) | **batt 50/300, H₂ 35/3.500/55, DR 30** = **4.000 GWh** | **0,30 % (150 h)** | 8,6 % | ✅ **sí cierra** |
| A3 — renovables +150/130, almacén ++ | 531 TWh | batt 65/400, H₂ 50/5.000/70, DR 35 = 5.550 GWh | 0,09 % (59 h) | 10,8 % | ✅ sobra |
| A4 — extremo | 567 TWh | batt 80/500, H₂ 65/6.500/85, DR 40 = 7.150 GWh | 0,03 % (22 h) | 13,5 % | ✅ (vertido alto) |

**Conclusión: SÍ CIERRA, pero a un precio.** La variante A sin nuclear alcanza **NS 0,30 % (150 h/año)**
con **A2**: sube el almacenamiento a **≈4.000 GWh** (+1.120 GWh frente al puente nuclear B) y las
renovables a eólica 140 GW / FV 120 GW (+20 GW vs B). No es gratis ni trivial.

### Firmeza extra que hace falta (A2 vs B puente)

| Pieza | B puente (NS 0,25 %) | **A2 sin nuclear (NS 0,30 %)** | Δ |
|---|---|---|---|
| Baterías | 35 GW / 180 GWh (5,1 h) | **50 GW / 300 GWh (6 h)** | **+15 GW / +120 GWh** |
| Bombeo | 15 GW / 150 GWh (10 h) | 15 GW / 150 GWh (10 h) | = |
| CSP | 5 GW / 50 GWh (10 h) | 5 GW / 50 GWh (10 h) | = |
| H₂ elect / almacén / turbina | 25 / 2.500 / 45 GW (≈56-100 h) | **35 / 3.500 / 55 GW (≈64-100 h)** | **+10 GW / +1.000 GWh / +10 GW** |
| Demanda gestionable (DR) | 25 GW | **30 GW** | **+5 GW** |
| **Almacenamiento total** | **≈2.880 GWh** | **≈4.000 GWh** | **+1.120 GWh** |
| Eólica / FV | 130 / 110 GW | **140 / 120 GW** | **+10 / +10 GW** |

**Autonomía en A2:** baterías 6 h; H₂ ≈64 h (turbina) / 100 h (electrólisis); bombeo 10 h. Similar a B
pero con más energía absoluta (el H₂ estacional hace el trabajo pesado: 3.500 GWh).

### Suelo y red extra [MODELO, estimación]

- **Suelo:** +10 GW eólica ≈ +300-600 ha de huella directa (turbinas + pistas; uso compatible con
  agrícola [estimación, 0,3-0,6 ha/MW]); +10 GW FV ≈ +1.000-1.500 ha (10-15 km²) [estimación,
  1-1,5 ha/MW]. Total ≈ **+13-21 km²** de ocupación directa adicional vs B.
- **Red:** +20 GW renovables → nuevos puntos de conexión + refuerzo de evacuación. Escalando del plan
  base (2.500 km 400 kV para 163 GW): ≈ **+300 km de 400 kV** [MODELO, estimación proporcional].
  Cuello de botella: los corredores ya identificados (Galicia, Extremadura, Aragón, La Mancha).

### Sobrecoste CAPEX/OPEX y €/MWh (A vs B) [MODELO]

| Concepto | Δ CAPEX A vs B | Fuente unitario |
|---|---|---|
| +10 GW eólica nueva | 9,6-12 G€ | 964-1.200 €/kW [IRENA 2024] |
| +10 GW FV | 6,4-8,5 G€ | 640-850 €/kW [IRENA 2024] |
| +120 GWh baterías | 15,6-21,4 G€ | 130-178 €/kWh [BNEF/IRENA] |
| +10 GW electrolizador H₂ | 16 G€ | 1.600 €/kW [Enagás 2025] |
| +1.000 GWh almacén H₂ | 5-40 G€ | **mayor incertidumbre** (caverna 5-40 €/kWh) |
| +10 GW turbina H₂ | 8-12 G€ | ≈800-1.200 €/kW [MODELO] |
| +5 GW DR | programa (OPEX) | ≈50-100 €/kW·año [MODELO] |
| **Δ CAPEX total A vs B** | **≈60-110 G€** | (sin contar incertidumbre H₂) |

- **OPEX:** +20 GW renovables ≈ +190 M€/año (eólica 12 €/kW·año, FV 6,5 €/kW·año [IRENA]); A **evita**
  el OPEX nuclear (≈20-30 €/MWh × 52 TWh ≈ 1,0-1,6 G€/año) pero asume más almacén.
- **€/MWh:** el Δ CAPEX (60-110 G€) amortizado (15 años, 5 % → CRF 0,0975) sobre ≈500 TWh añade
  **≈12-22 €/MWh** al coste de sistema frente al puente nuclear B. [MODELO; W6 refina con diseño de pagos.]

**Veredicto A:** cierra (NS 0,30 %, 150 h) **pero** exige +1.120 GWh de almacenamiento, +20 GW
renovables, +5 GW DR, +13-21 km² de suelo, ≈+300 km de red y **+60-110 G€ de CAPEX (+12-22 €/MWh)**.
Es viable, pero más caro y más land-intensive que el puente nuclear. **Si se quisiera NS <0,1 %**
(A3-A4), el vertido sube a 10,8-13,5 % y el CAPEX se dispara — sin ventaja clara frente a B.

---

## B) MANTENER LAS ACTUALES — extensión de vida del parque [MEDIDO + MODELO]

### Qué aporta mantenerlas hasta 2035 y hasta 2040

- **Hasta 2035 (calendario oficial):** solo **Vandellós II + Trillo (≈2,1 GW)** seguirían operativos
  (hasta feb/may-2035); el resto ya cesó (2030-2032). En 2035 el aporte nuclear ≈ **2,1 GW × meses
  ≈ pocos TWh** — prácticamente igual a la variante A al final del año.
- **Puente nuclear real (7,1 GW todo 2035):** exige **extender TODOS los reactores más allá del
  calendario** (Almaraz/Ascó I/Cofrentes/Ascó II desde 2030-2032 → 2035+). Es lo que asume el plan
  principal (`plan-renovable-2035.md` escenario B). Aporta **≈52 TWh/año** (CF 83 %) como base
  must-run, y **ahorra ≈1.120 GWh de almacenamiento** vs la variante A (tabla de A).
- **Hasta 2040 (prórroga 10 años):** generación adicional ≈**500 TWh** (Jefferies: 54 TWh/año × 10).
  Pero los reactores llegarían a **≈48-60 años** de operación (Almaraz diseño 44 años; 2040 = 6 décadas),
  con nuevas inversiones, dudas de seguridad y recorte de inversión renovable (estudio Sanz/García:
  sobrecoste 3.831 M€ en 2033 y **pérdidas de inversión renovable hasta 26.129 M€**; Fabra/CEMFI:
  la extensión recorta renovables y **sube el precio mayorista**).

### Cuánto cuesta la extensión [MEDIDO]

| Extensión | Coste | Fuente |
|---|---|---|
| Almaraz I+II 2027→2030 | ≈**150 M€** (50 M€/año) | Foro Nuclear / econoniadigital |
| Flota entera →2035 (protocolo 2019) | hasta **1.445 M€** (Almaraz 605, Ascó 360, Vandellós 480) | El Mundo 23-mar-2019 |
| Prórroga 10 años (→2040s), valor para eléctricas | **3.414-4.378 M€** (Jefferies); +500-700 M€/año EBITDA Iberdrola+Endesa (Goldman Sachs) | Jefferies / Goldman Sachs / eldiario |
| Sobrecoste sistémico prórroga | 3.831 M€ (2033) + hasta 26.129 M€ pérdidas renovables | Sanz/García (elsaltodiario) |

**OPEX nuclear (mantener):** combustible ≈**5 €/MWh** + O&M ≈**15 €/MWh** = **≈20 €/MWh marginal**
[LTO, CASME/IEA]; coste completo (con amortización, impuestos, tasa residuos) **45-71 €/MWh**
(Endesa 63 €/MWh 2023; Lazard 71 $/MWh; Sanz/IPCC 45 €/MWh). Tasa residuos (desmantelamiento +
combustible gastado) **10,36 €/MWh** (ENRESA, jun-2024).

### Combustible y residuos [MEDIDO]

- **Combustible gastado:** piscinas → **Almacenes Temporales Individualizados (ATI)** en seco en cada
  central. **No hay almacén geológico profundo (AGP)** en España; el 7º PGRR (BOE-A-2024-440, 2023)
  abandona el ATC de Villar de Cañas y prevée **7 ATD** en los emplazamientos, a la espera de un AGP
  **previsto en 2072**. Almacenamiento temporal en seco «durante varias décadas» [MITECO/CSN].
- **Coste de gestión (7º PGRR):** total 1985-2100 **28.156 M€** (valor 2023); **2024-2100: 20.220 M€**.
  Desmantelamiento **17.520 M€**; residuos/combustible gastado **2.847 M€** [ENRESA, xataka].
- **Fondo ENRESA:** **8.677 M€** a cierre 2024 (tras +30 % de tasa desde jul-2024) [ENRESA].
- **Extensión ≠ gratuidad:** mantener las centrales **aplaza** el desmantelamiento y los residuos,
  pero no los elimina; mientras tanto se pagan O&M + combustible + tasa. El coste de residuos se
  financía con la «tarifa eléctrica» (cargo en la factura), no con la venta de energía.

### Almacenamiento que se ahorra respecto a A

El puente nuclear B (NS 0,25 %) usa **≈2.880 GWh**; la variante A (NS 0,30 %) necesita **≈4.000 GWh**.
**Mantener nuclear ahorra ≈1.120 GWh de almacenamiento** (+10 GW electrolizador, +10 GW turbina,
+120 GWh baterías, +5 GW DR) y +20 GW renovables. Es el argumento fuerte del puente: **el nuclear
existente sustituye almacenamiento carísimo (H₂ estacional) que hay que construir si se cierra.**

---

## C) SMR — pequeños reactores modulares [MEDIDO + MODELO]

### Proyectos y diseños reales, estado y plazo

| Diseño | MWe | Estado (2025-2026) | 1.ª red estimada | €/kW | Fuente |
|---|---|---|---|---|---|
| **BWRX-300** (GE Vernova Hitachi, BWR) | 300 | **Opg Darlington (Ontario): licencia de construcción CNSC abr-2025; en construcción (hold point mar-2026)** | **2028-2030** (canal 2030) | ≈18.000 $/kWe (1.ª unidad ≈5.500 M$; ≈21.000 M$ al completo) | WNISR 2025 / nuclearsummitexpolat / Kudos DFO |
| **NuScale Power Module** (PWR) | 77 (US460: 462) | **Único con certificación NRC** (US460 Standard Design Approval may-2025). **Primera planta (Idaho, UAMPS) cancelada nov-2023** (costes hasta 9.300 M$, suscripciones insuficientes). Sep-2025: acuerdo ENTRA1+TVA para 6 GWe | **early 2030s** (sin primera planta construida) | ≈20.000 $/kWe (VOYGR ≈14.300 M$/462 MW) | Energy for Growth Hub / Kudos DFO / nuclearsummitexpolat |
| **Rolls-Royce SMR** (PWR) | ≈470 | Tecnología preferida UK 2025. GDA: Step 2 jul-2024, **Step 3 (final) dic-2026**. Construcción plan 2027. UK Spending Review jun-2025: £2.500 M | **early 2030s** (Wylfa; 3 unidades en negociación nov-2025) | — (sin dato público sólido) | WNISR 2025 / nuclearsummitexpolat / IAEA |
| **Holtec SMR-300** (ex SMR-160, PWR) | 300-320 | Renombrado/crecido 2023. Partner Hyundai E&C (10 GW N. América 2030s). Palisades (MI) 1.ª despliegue: permiso constr. 2026, operación mid-2030s. UK GDA fase 1; construcción UK 2028; Ucrania piloto red mar-2029 | **mid-2030s** | — | Energy for Growth Hub / Kudos DFO / NEA |
| **China HTR-PM** (HTGR, no LWR) | 2×250 térmicos | **Operativo** (comercial dic-2023) — pero es un prototipo chino HTGR, no un SMR de agua ligada comparable | ya en red (China) | — | IAEA |

### Evaluación honesta: ¿pueden estar en red en España en 2035?

**NO. Con el dato que manda (licenciamiento + fabricación), los SMR no contribuyen al balance 2035:**

1. **Ningún SMR occidental está en construcción operativa en España.** El más avanzado (BWRX-300
   Darlington) es **canadiense**, con 1.ª energía en red 2028-2030 — y no es España.
2. **NuScale está certificado pero sin primera planta** («certification ≠ first grid connection»).
   Su proyecto insignia se canceló en 2023 por costes (9.300 M$) y falta de suscriptores.
3. **Rolls-Royce y Holtec** apuntan a **early/mid-2030s** en UK/EE.UU., con GDA/licencias aún abiertas
   (Rolls-Royce Step 3 dic-2026; Holtec Permiso 2026).
4. **España no tiene programa SMR autorizado** [MEDIDO, Fundación Bankinter / CSN]: solo actividad de
   I+D (Ciemat, ENSA, Enusa, IDOM, Empresarios Agrupados en la **Alianza Industrial Europea de SMR**,
   340 miembros, 12 españoles; grupo Ceiden SMR ≈30 miembros). El despliegue europeo se sitúa **≥2030**
   y las primeras plantas son 2028-2032 en UK/Canadá/EE.UU., **no en España**.
5. **Plazo realista para un SMR en red en España: 2035-2045** (licencia CSN + diseño + fabricación +
   construcción), **heredando el riesgo FOAK** (first-of-a-kind): sin cadena de suministro madura,
   sin licencia española, sin coste verificado.

**Coste:** los SMR occidentales salen a **18.000-31.000 $/kWe** (NuScale 20.000, Darlington 18.000,
VOYGR 31.000) — **20-40× el €/kW de una FV o eólica nueva** (640-1.200 €/kW). No son una vía barata
de firmeza; son una apuesta tecnológica cara y no probada a escala.

**Qué haría falta para un SMR en España:** (i) diseño con licencia CSN (no existe); (ii) cadena de
suministro (ENSAs/Enusa podrían fabricar componentes, pero no un reactor propio — «solo nos falta
diseñar y fabricar un reactor propio», Xavier Jardí, Ceiden); (iii) un promotor con compromiso de
compra (like TVA/ENTRA1 en EE.UU.); (iv) 8-12 años de plazo. **Sin nada de eso, un SMR español en
2035 es ficción.**

---

## D) NUEVAS CENTRALES GRANDES — plazos y coste reales [MEDIDO]

### Referencias de construcción (FOAK occidentales)

| Proyecto | Reactor | MWe | Decisión → fin | Retraso | Coste inicial → real | €/kW real |
|---|---|---|---|---|---|---|
| **Olkiluoto 3** (FI) | EPR | 1.600 | 2003 → may-2023 | **+14 años** | €3 bn → **€11 bn** (≈3,7×) | ≈6.900 €/kW |
| **Flamanville 3** (FR) | EPR | 1.650 | 2005 → dic-2024 (red) | **+12 años** | €3,3 bn → **€13,2 bn** (EDF; hasta €19-20 bn con otros costes) | ≈8.000-11.600 €/kW |
| **Hinkley Point C** (UK) | EPR ×2 | 3.260 | 2016 → 2031-2032 | **+5-6 años** | £18 bn → **£35 bn** (2015; EDF £25-26 bn 2022) | ≈10.200-12.800 €/kW |
| **Vogtle 3&4** (US) | AP1000 ×2 | 2.200 | 2008 → jul-2023/abr-2024 | **+7 años** | $14 bn → **>$30-35 bn** (Constellation 2024) | ≈12.600-14.700 €/kW |
| **Barakah 1-4** (EAU, serie) | APR-1400 ×4 | 5.600 | 2012 → 2021-2024 | ≈+4 años (serie) | ≈a presupuesto | ≈3.000-5.000 €/kW (serie Corea/China) |
| **Series Corea** (Shin Kori/Saeul) | APR-1400 | 1.400/un | ≈5-8 años/unidad | — | los más bajos del OCDE | ≈3.000-5.000 €/kW |

**Fuentes:** urgewald Debt/Delays/Dependencies (abr-2026); reality-of-nuclear-plants.xyz; IEEFA (feb-2023);
greenenergy.net; EANF; nuclearenergyisnotthesolution.com.

### Qué significa para un plan a 2035

- **FOAK occidental: imposible para 2035.** Los EPR/AP1000 tardan **11-18 años** con **2-4× sobrecoste**.
  Una central iniciada en 2025 estaría en red en **2036-2043** como muy pronto, con riesgo de coste
  brutal (€8.000-15.000/kW). **No hay forma de meter una central grande nueva en 2035.**
- **Serie (Corea/China): teórica, no realista para España.** Las series APR-1400 salen a 5-8 años y
  ≈3.000-5.000 €/kW, pero España **no tiene programa, ni solicitó licencias, ni cadena de suministro**.
  Empezar en 2027 → en red ≈2035 como muy pronto, con licenciamiento CSN (sin experiencia en
  EPR/APR nuevos) y procurement internacional. **Riesgo extremo; no es una opción para 2035.**
- **LCOE nuclear nueva:** **141-220 $/MWh** (media 173 $/MWh) [Lazard 2025] vs eólica/FV **37-70 $/MWh**
  [IRENA]. La nuclear nueva es **3-5× más cara** que la renovable por MWh.

### Comparación C (SMR) vs D (grandes nuevas)

| | SMR (C) | Grandes nuevas (D) |
|---|---|---|
| Plazo a red (España) | 2035-2045 (FOAK, sin licencia) | 2036-2045+ (FOAK 11-18 años) o serie ≈2035 (no realista) |
| Coste €/kW | 18.000-31.000 $/kWe | 6.900-14.700 €/kW (FOAK) / 3.000-5.000 (serie) |
| LCOE | sin dato sólido (caro) | 141-220 $/MWh |
| Riesgo | tecnológico + suministro + licencia | coste + plazo +licencia |
| ¿Aportan a 2035? | **NO** | **NO** |
| ¿Post-2035? | opción 2035-2045 si maduran (no probado) | opción 2040s si serie Corea/China (España sin programa) |

**Veredicto C+D:** ni SMR ni centrales grandes nuevas pueden aportar al balance **2035**. Son opciones
**post-2035** (2040s) para sustituir el nuclear que cese, pero ambas son **caras, lentas y no probadas
a escala occidental**. Para 2035, la firmeza viene del **almacenamiento (H₂, baterías, bombeo) + la
nuclear puente existente** — no de reactores nuevos.

---

## E) TABLA COMPARATIVA de las cinco opciones [MODELO + MEDIDO]

| Opción | TWh 2035 | Firmeza despachable | Almacenamiento nec. | NS (%) / horas | CAPEX total | OPEX | €/MWh sistema | Plazo puesta en servicio | Riesgo principal |
|---|---|---|---|---|---|---|---|---|---|
| **Sin nuclear (A2)** | 0 nuclear; ≈496 ren | H₂ 35/3.500/55 + batt 50/300 + DR 30 | **≈4.000 GWh** | **0,30 % / 150 h** | **+60-110 G€ vs B** (≈300-530 G€) | +190 M€/a ren; sin nuclear | **+12-22 €/MWh vs B** | renovables+almacén: 2030-2035 (viable) | coste + suelo + red; H₂ incierto |
| **Puente nuclear (B, plan principal)** | 52 nuclear + 461 ren | H₂ 25/2.500/45 + batt 35/180 + DR 25 | **≈2.880 GWh** | **0,25 % / 136 h** | **241-417 G€** (referencia) | ren + nuclear ≈20-30 €/MWh×52 TWh | **referencia (0)** | nuclear ya existe; ren/almacén 2030-2035 | **requiere extensión más allá del calendario** (nuevas licencias CSN) |
| **Mantener actuales (B oficial)** | ≈pocos TWh (solo Vdellós+Trillo hasta may-2035; resto cierra 2030-2032) | como B pero nuclear solo parcial | ≈3.500-4.000 GWh (entre A y B) | ≈0,30-0,55 % | ≈+30-70 G€ vs B (más almacén que puente) | — | ≈+5-15 €/MWh vs B | cierre 2030-2035 (calendario) | cierra el parque → depende de A post-2030 |
| **SMR (C)** | **0 en 2035** (no operativos) | = B (puente necesario) | = B (≈2.880 GWh) | = B (0,25 %) | +SMR post-2035 (caro) | — | = B en 2035; post-2035 incierto | **2035-2045** (FOAK, sin licencia ES) | tecnológico + suministro + licencia; 18-31 k$/kW |
| **Grandes nuevas (D)** | **0 en 2035** (no operativas) | = B | = B | = B | +central post-2040 (€8-15 k€/kW) | — | = B en 2035; post-2040 caro | **2036-2045+** (FOAK 11-18 años) | coste 2-4× + plazo + licencia |

### Recomendación razonada (no ideológica)

1. **Para 2035 (horizonte del plan): el puente nuclear (B) es la vía más barata y fiable.** NS 0,25 %
   con 2.880 GWh de almacenamiento. La variante A (sin nuclear) **cierra** (NS 0,30 %) pero exige
   **+1.120 GWh de almacén, +20 GW renovables, +5 GW DR y +60-110 G€ (+12-22 €/MWh)**. El nuclear
   existente (7,1 GW, ya amortizado en su mayor parte) **sustituye almacenamiento estacional carísimo**
   (H₂) que hay que construir si se cierra.
2. **La condición del puente es realista pero no gratis:** exige **extender los reactores más allá del
   calendario oficial** (Almaraz ya a 2030; Ascó I/Cofrentes/Ascó II/Vandellós II/Trillo → 2035+).
   Coste de extensión ≈1.445 M€ (flota→2035, protocolo 2019) + O&M/combustible ≈20 €/MWh. **No es
   una prórroga ideológica: es la opción que menos almacenamiento nuevo fabrica.**
3. **SMR y centrales grandes NO son una opción para 2035** (no operativas, caras, sin licencia española,
   FOAK). Son una apuesta **post-2035** (2040s) para sustituir el nuclear que cese — pero ni unas ni
   otras están probadas a escala occidental ni tienen coste verificado. **No vendas humo: el plazo manda.**
4. **Traza ingenieril:** **puente nuclear hasta 2035 (B)** + almacenamiento estacional (H₂) para la
   firmeza invernal + **decidir post-2035** con SMR/grandes nuevas **si maduran y licencian**, o
   transitar a A (más almacenamiento) si no. «100 % renovable» admite el puente nuclear (toda la
   potencia **nueva** es renovable; el nuclear es existente, prorrogado) — o el estricto A (sin nuclear)
   a +12-22 €/MWh. Ambas cierran; **B es más barata**.
5. **Lo que no se debe hacer:** cerrar la nuclear antes sin plan de firmeza de reemplazo (sube NS a
   0,55-0,77 % y exige +1.120 GWh de almacén), ni esperar SMR/centrales nuevas para 2035 (no llegan).

---

## F) CÓMO AFECTA A LA FACTURA → pliego para W6

El delta de €/MWh de cada variante para el diseño de pagos de W6 está en
**`datos-nuclear-para-w6.md`** (fichero propio). Resumen: **A (sin nuclear) +12-22 €/MWh vs puente B**;
**B oficial (mantener, cierre 2030-2035) +5-15 €/MWh**; **C/D sin delta en 2035** (no operativas).
W6 metas estos deltas en su diseño de pagos (CfD + mercado de capacidad + retribución de firmeza).

---

## Fuentes de esta sección

- **CSN** — Informe Resumen congreso diputados 2025 (fechas de fin de vida diseño y de explotación;
  generación 2025 por reactor). https://www.csn.es/documents/d/portal-csn/informe-resumen-congreso-de-los-diputados-csn-2025_web
- **Foro Nuclear** — datos a 31-may-2025 (autorizaciones de explotación, calendario 2019).
  https://www.foronuclear.org/wp-content/uploads/energia2025/cap.3/03.02.htm · Resumen ejecutivo 2024/2025.
- **Orden TED/864/2026** (BOE 14-ago-2026) — Almaraz I+II hasta 8-jun-2030. CSN favorable 16-jul-2026.
- **Orden TED/1269/2024** (BOE 17-nov-2024) — Trillo hasta 16-nov-2034.
- **Protocolo ENRESA-eléctricas mar-2019** — calendario de cese 2027-2035; inversión 1.445 M€.
- **7º PGRR** — BOE-A-2024-440 (8-ene-2024): ATI/ATD en cada central, AGP 2072; coste 2024-2100 20.220 M€.
- **ENRESA** — Estado Información No Financiera 2024; fondo 8.677 M€ (2024); tasa residuos 10,36 €/MWh.
- **MITECO/CSN** — Octavo Informe Nacional Convención Seguridad Combustible Gastado (ATI, piscinas→seco).
- **CASME/IEA** — «El coste real de renunciar a la energía nuclear en España» (abr-2025): LTO <40 €/MWh;
  combustible 5, O&M 15, inv. recurrentes 10, amortización 10 €/MWh.
- **Jefferies / Goldman Sachs / eldiario / Expansion / Onda Cero / econoniadigital** — extensión de vida:
  costes (150 M€ Almaraz, 1.445 M€ flota), valor (3.414-4.378 M€), EBITDA (+500-700 M€/año), sobrecoste
  sistémico (Sanz/García 3.831 M€ + 26.129 M€ pérdidas renovables; Fabra/CEMFI subida de precio).
- **Endesa 2023 / Lazard 2025 / observatorio2030 / fundaciónrenovables** — coste nuclear España:
  63 €/MWh (Endesa), 71 $/MWh (Lazard existente), 173 $/MWh (Lazard nueva), >65 €/MWh (sector).
- **Energy for Growth Hub (sep-2025) / Kudos DFO (Noruega) / WNISR 2025 / nuclearsummitexpolat / IAEA /
  NEA SMR Dashboard** — estado SMR: BWRX-300 Darlington (licencia abr-2025, red 2028-2030, ≈18 k$/kW);
  NuScale (certificado, Idaho cancelado 2023, ENTRA1+TVA 6 GWe sep-2025, ≈20 k$/kW); Rolls-Royce
  (GDA Step 3 dic-2026, early 2030s, £2.500 M UK); Holtec SMR-300 (mid-2030s, Palisades).
- **Fundación Bankinter / CSN Alfa 65 / ABC (24-feb-2025) / CELEX 52026DC0117** — SMR en España: sin
  programa autorizado; I+D (Ciemat, ENSA, Enusa, IDOM, Empresarios Agrupados); Alianza Industrial Europea
  SMR (340 miembros, 12 españoles, despliegue ≥2030); Ceiden grupo SMR.
- **urgewald Debt/Delays/Dependencies (abr-2026) / reality-of-nuclear-plants.xyz / IEEFA (feb-2023) /
  greenenergy.net / EANF** — nuevas grandes: Olkiluoto 3 (+14 años, €3→11 bn), Flamanville (+12, €3,3→13-20 bn),
  Hinkley C (+5-6, £18→35 bn), Vogtle (+7, $14→30-35 bn), Barakah/Corea serie (5-8 años, ≈3-5 k€/kW).
- **OpenInfraES** — `datos/plantas.geojson` (parque nuclear real: 7 reactores, 7.117 MW). MCP `es.plantas.buscar`.

*Generado por Leo (W5), 2026-12-06. Complementa `plan-renovable-2035.md`. Sin commitear — pende ✅.*