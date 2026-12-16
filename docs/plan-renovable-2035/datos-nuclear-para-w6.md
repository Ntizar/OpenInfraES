# Datos W5 → W6: variantes nucleares y delta de €/MWh (para el diseño de pagos)

**W5 (Leo) → W6 · 2026-12-06 · Complemento a `datos-w5-para-w6.md`.**
Analiza: `variantes-nucleares.md`. Aquí van **solo los números que W6 mete en el diseño de pagos**
(CfD, mercado de capacidad, retribución de firmeza, tarifa).

---

## 1) Delta de CAPEX y €/MWh por variante (vs puente nuclear B = referencia)

| Variante | CAPEX 2035 | Δ CAPEX vs B | Generación 2035 | **Δ €/MWh vs B** | Alcance |
|---|---|---|---|---|---|
| **A — Sin nuclear (estricto)** | ≈301-527 G€ | **+60-110 G€** | ≈496 TWh (solo renovables) | **+12-22 €/MWh** | NS 0,30 % (150 h); almacén ≈4.000 GWh |
| **B — Puente nuclear (plan principal)** | 241-417 G€ | **referencia** | 513 TWh (ren 461 + nuc 52) | **0** | NS 0,25 % (136 h); almacén ≈2.880 GWh |
| **B oficial — Mantener actuales (calendario)** | ≈271-487 G€ | **+30-70 G€** | ≈496-510 TWh (nuclear parcial) | **+5-15 €/MWh** | cese 2030-2035; nuclear solo Vdellós+Trillo hasta may-2035 |
| **C — SMR** | = B en 2035 | **0** | = B (513 TWh) | **0 en 2035** | no operativos en 2035; post-2035 incierto |
| **D — Grandes nuevas** | = B en 2035 | **0** | = B (513 TWh) | **0 en 2035** | no operativas en 2035; post-2040s |

**Cálculo del Δ €/MWh (A vs B):** Δ CAPEX (60-110 G€) × CRF(15 años, 5 %) = 0,0975 → +5,85-10,7 G€/año;
sobre ≈496 TWh (496e6 MWh) → **+11,8-21,6 €/MWh ≈ +12-22 €/MWh**. [MODELO; W6 refina con su diseño.]

---

## 2) Costes del nuclear puente (lo que W6 retribuye o sustituye)

| Concepto | Valor | Fuente |
|---|---|---|
| OPEX nuclear marginal (O&M + combustible) | **≈20 €/MWh** (O&M 15 + combustible 5) | CASME/IEA (LTO) |
| Coste nuclear completo (amortiz + impuestos + tasa) | **45-71 €/MWh** (Endesa 63; Lazard 71 $; Sanz 45) | Endesa 2023 / Lazard 2025 / IPCC |
| Tasa residuos (desmantelamiento + gastado) | **10,36 €/MWh** (cargo en tarifa eléctrica) | ENRESA (jun-2024) |
| OPEX nuclear puente × 52 TWh | **≈1,0-1,6 G€/año** (marginal) | MODELO |
| Extensión Almaraz I+II → 2030 | **≈150 M€** (50 M€/año) | Foro Nuclear / econoniadigital |
| Extensión flota entera → 2035 | hasta **1.445 M€** (Almaraz 605, Ascó 360, Vandellós 480) | Protocolo 2019 / El Mundo |
| Prórroga 10 años (→2040s), valor eléctricas | **3.414-4.378 M€** (+500-700 M€/año EBITDA) | Jefferies / Goldman Sachs |
| Sobrecoste sistémico prórroga 10 años | 3.831 M€ (2033) + hasta **26.129 M€** pérdidas renovables | Sanz/García (elsaltodiario) |

---

## 3) Almacenamiento que el puente ahorra (vs variante A) — lo que W6 debería costear si no hay puente

El puente nuclear (B, NS 0,25 %) usa **≈2.880 GWh**; sin nuclear (A, NS 0,30 %) hace falta **≈4.000 GWh**.
**Δ = +1.120 GWh** que A exige y B ahorra. Si el puente **no** se prorroga, el diseño de pagos debe
financiar este Δ:

| Pieza Δ (A vs B) | Cantidad | CAPEX Δ | Fuente unitario |
|---|---|---|---|
| Baterías | +15 GW / +120 GWh | **15,6-21,4 G€** | 130-178 €/kWh [BNEF/IRENA] |
| Electrolizador H₂ | +10 GW | **16 G€** | 1.600 €/kW [Enagás 2025] |
| Almacén H₂ | +1.000 GWh | **5-40 G€** | caverna 5-40 €/kWh [mayor incertidumbre] |
| Turbina H₂ | +10 GW | **8-12 G€** | ≈800-1.200 €/kW [MODELO] |
| Demanda gestionable | +5 GW | programa (OPEX ≈50-100 €/kW·año) | [MODELO] |
| **Δ CAPEX firmeza (sin renovables)** | | **≈45-89 G€** | |

Más el Δ renovables (+20 GW: eólica 9,6-12 G€ + FV 6,4-8,5 G€) → **Δ total A vs B ≈60-110 G€** (tabla §1).

---

## 4) Implicaciones para el diseño de pagos de W6

1. **El nuclear puente es firmeza despachable real** (base must-run, CF 83 %, 52 TWh). El diseño de
   pagos (CfD / mercado de capacidad) debe **retribuirlo como firmeza** o, si no se prorroga,
   **financiar su sustituto** (H₂ estacional + baterías + DR = +1.120 GWh, +45-89 G€ de firmeza).
2. **Si se elige A (sin nuclear):** el sistema cuesta **+12-22 €/MWh** más. W6 debe reflejar ese delta
   en la tarifa de ajuste / CfD / capacidad. No es gratis: es más almacenamiento y más red.
3. **Si se mantiene el calendario oficial (B oficial, cese 2030-2035):** el nuclear solo cubre una parte
   de 2035 (Vdellós+Trillo hasta may-2035); el resto del año el sistema depende de renovables+almacén
   → delta **+5-15 €/MWh** vs puente completo. W6 debe diseñar la firmeza para el hueco 2030-2035.
4. **SMR y grandes nuevas NO entran en el diseño de pagos 2035** (no operativas). Si W6 quiere
   contemplarlas post-2035, debe etiquetarlas como **incertidumbre** (18-31 k$/kW SMR; 6,9-14,7 k€/kW
   grandes; LCOE nuclear nueva 141-220 $/MWh vs renovable 37-70 $/MWh). **No son una vía barata.**
5. **Tasa residuos (10,36 €/MWh) y desmantelamiento (17.520 M€)** son costes del ciclo de vida nuclear
   que W6 debe tratar aparte (financiados con tarifa eléctrica, no con venta de energía). La extensión
   los **aplaza**, no los elimina.

---

## 5) Resumen en una línea para W6

> **Puente nuclear (B) = referencia (NS 0,25 %, 2.880 GWh, +0 €/MWh). Sin nuclear (A) = +60-110 G€
> CAPEX, +12-22 €/MWh, 4.000 GWh. Mantener calendario oficial = +5-15 €/MWh (nuclear parcial 2035).
> SMR y grandes nuevas = 0 €/MWh en 2035 (no operativas); post-2035 caras y no probadas.**
> **La variante más barata y fiable para 2035 es el puente nuclear prorrogado; la estricta sin nuclear
> cierra pero cobra su precio en €/MWh y en suelo/red.**

---

*W5 (Leo), 2026-12-06. Complementa `datos-w5-para-w6.md` y `variantes-nucleares.md`. Sin commitear.*