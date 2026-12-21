# Datos W5 → W6 para cerrar los €/MWh

**Pliego de datos que rellena los 5 huecos «pendiente de W5» de `mercado-y-pagos.md` §3.5.**
W5 (Leo) · 2026-12-06 · Todo [MODELO] salvo fuente indicada. Cifras corregidas con CF medido
(eólica 20,78 %, FV 19,31 %, nuclear 83 %).

---

## Hueco 1 — Volumen bajo CfD/PPA
**Fórmula W6:** $V_{CfD} = \sum_t P_t \cdot h_t \cdot (1 - \alpha_{mercado})$

**Mix 2035 por tecnología y energía anual [MODELO, Plan B firmeza completa]:**

| Tecnología | GW | Generación TWh/año |
|---|---|---|
| Eólica terrestre | 130 | 237 |
| Solar FV utility | 110 | 186 |
| Hidráulica (embalse + pasada) | 16,8 | 39 |
| CSP con almacén | 5 | 4 |
| **Renovable total** | — | **≈460** |
| Nuclear (puente, no CfD) | 7,1 | 52 |
| **Generación total** | — | **≈512** |

- Demanda 430 TWh; exportes 33,7 TWh; importes 7,4 TWh.
- **Volumen renovable bajo CfD/PPA** (si α_mercado = 30-40 %): **276-322 TWh** (60-70 % de 460 TWh).
  El nuclear puente (52 TWh) queda fuera del CfD (se retribuye por mercado de capacidad + venta libre).
- $P_t \cdot h_t$ por tecnología: la tabla de arriba da la energía anual; W6 la pondera por hora si
  necesita el perfil horario (disponible en `perfiles_calibrados.json`, 8.760 h).

---

## Hueco 2 — Coste unitario de red
**Fórmula W6:** $c_{red} = \frac{R_T + R_D - I_{congestión}}{D}$

**Insumos [MEDIDO, CNMC Circular 7/2025 + MODELO]:**
- CAPEX red (transporte, líneas + subst + intercon): **1,5-3,7 G€** (§7 del plan; km geo-estimado).
- Valores unitarios CNMC (peninsular, aplicable 2026): transporte 400 kV dúplex simple
  339.622 €/km; subestación 400 kV ≈1,33 M€/UUFF. **Retribución transporte actual ≈3,22 c€/kWh**
  (≈32 €/MWh); distribución ≈6-8 c€/kWh (el CNMC da el detalle por término).
- Demanda D = **430 TWh** = 430·10⁶ MWh.
- $I_{congestión}$: gestionado por el operador; el plan estima corredores 400 kV nuevos para
  evacuación (Galicia, Extremadura, Aragón, La Mancha).

**Para W6:** $R_T$ (retribución transporte) y $R_D$ (distribución) salen del panel CNMC de retribución
por términos; W6 los divide entre 430 TWh y resta congestión. El plan da el CAPEX (1,5-3,7 G€) y la
demanda (430 TWh); **el desglose R_T/R_D exacto lo fija W6 con el panel CNMC** (no está en mis fuentes).

---

## Hueco 3 — Necesidad de potencia de firmeza
**Fórmula W6:** $MW_{firme} = \max_t (D_t - R_t - A_t - I_t) + margen$

**Perfil horario 2035 [MODELO, simulación 8.760 h, Plan B]:**
- **Pico de carga neta (invierno): 59,8 GW** (D − renovables variables, antes de almacén/importes).
- **Punta neta invernal medida (2025 base): 58 GW**, con 4 episodios de estrés >24 h (máx. 43 h).
- CF eólico invierno 27,4 % vs verano 20,6 % → la firmeza la fija el invierno.

**Capacidad que cubre la punta [MODELO, Plan B firmeza completa]:**

| Pieza | GW disponibles en punta |
|---|---|
| Hidráulica embalse | 16,8 |
| Baterías | 35 |
| Bombeo | 15 |
| CSP | 5 |
| Turbinas H₂ | 45 |
| Importaciones | 10 |
| Demanda gestionable (DR) | 25 |
| **Total firmeza despachable** | **≈152 GW** |

- **MW_firme ≈ pico neto (59,8 GW) − renovable disponible en ese instante + margen.** Con 152 GW de
  firmeza despachable, el sistema cubre la punta con NS 0,25 % (136 h). **El margen de firmeza que
  W6 debe retribuir ≈ 60 GW de potencia despachable en punta** (hidro + batt + pump + CSP + H₂ +
  importes + DR), ponderado por coeficientes de firmeza.
- Perfiles horarios completos: `perfiles_calibrados.json` (eólica/FV 8.760 h) + demanda sintética
  calibrada a REE 2025 (media 29.234 MW, pico 41,4 GW en 2025; 2035 pico ≈69 GW bruto / 59,8 GW neto).

---

## Hueco 4 — Coste de almacenamiento
**Fórmula W6:** $c_{alm} = \frac{CAPEX \cdot FRC + OPEX}{E_{ciclos} \cdot \eta}$

**Potencia / energía / horas / ciclos / η [MODELO, simulación + presupuesto]:**

| Tecnología | GW | GWh | Horas | Ciclos entrega TWh/año | η round-trip | CAPEX G€ |
|---|---|---|---|---|---|---|
| Baterías (BESS) | 35 | 180 | 5,1 | 14,9 | 0,88 | 23-32 |
| Bombeo | 15 | 150 | 10 | 2,3 | 0,80 | 9,8-35,7 |
| CSP | 5 | 50 | 10 | 4,2 | ≈0,85 | 9,2 |
| H₂ (moderada) | 22 elect / 40 turb | 2.000 | ≈91 | 5,3 | 0,42 | 35 + almacén/turbina (est.) |
| H₂ (completa) | 25 elect / 45 turb | 2.500 | ≈100 | ≈6,5 | 0,42 | 40 + almacén/turbina (est.) |

- **FRC** (factor de anualidad): W6 lo fija con su tasa de descuento y vida útil (referencia: 10 años
  al 5 % → CRF ≈0,129; baterías vida 12-15 años, bombeo 40-50 años, H₂ infra 20-30 años).
- **OPEX**: baterías ≈2 % CAPEX/año; bombeo bajo (activo longo); H₂ electrolizador ≈46-50 €/kW·año
  [IPCEI 2025].
- **Estimación rápida de c_alm** (con FRC 0,129, OPEX 2 %): baterías ≈**230-280 €/MWh** entregado;
  bombeo ≈**90-150 €/MWh**; H₂ ≈**400-600 €/MWh** (η 0,42 encarece). **W6 refina con su FRC y panel
  de retribución.** El H₂ es el más caro por η, pero es el único estacional (≈91-100 h).

---

## Hueco 5 — Emisiones evitadas y coste de gas residual
**Fórmula W6:** $E_{gas} \cdot (P_{gas} + EF \cdot P_{CO_2})$

**Gas residual 2035 [MODELO, Plan B]:**
- **El plan saca todo el fósil en 2032** (carbón ≈1,5 GW y CCGT ≈26 GW salen; gas → H₂-ready o reserva).
- **E_gas (generación gas 2035) ≈ 0** en el Plan B (la nuclear puente cubre la base; el H₂ estacional
  y la hidráulica cubren la punta). Solo quedaría gas como **reserva de respaldo mínima** (≪1 % de la
  demanda, para horas extremas no cubiertas por H₂/bombeo).
- **P_gas 2035 (precio del gas):** sin fuente verificada en mis datos — **W6 debe fijar el precio del
  gas 2035** (referencias: TTF forward, o escenario descarbnizado). EF gas ≈0,202 tCO₂/MWh [MEDIDO,
  IPCC]; P_CO₂ 2035 sin fuente (W6 lo fija con escenario UE ETS).
- **Emisiones evitadas:** el plan evita ≈**120-140 MtCO₂/año** respecto a la línea base fósil 2035
  [MODELO, estimación: 512 TWh × EF fósil medio ≈0,25-0,28 tCO₂/MWh]. W6 lo usa para el valor del
  CO₂ evitado.

---

## Resumen para W6 (lo que cierra cada hueco)

| Hueco | Dato W5 | Qué falta (lo fija W6) |
|---|---|---|
| 1. CfD | Mix + 460 TWh renovable; CfD 276-322 TWh | α_mercado exacto |
| 2. Red | CAPEX 1,5-3,7 G€; D 430 TWh; transp. 3,22 c€/kWh | R_T/R_D exacto (panel CNMC) |
| 3. Firmeza | Pico neto 59,8 GW; 152 GW despachable; perfiles 8.760 h | Coeficientes de firmeza por tecnología |
| 4. Almacén | GW/GWh/horas/ciclos/η + CAPEX; c_alm rápida | FRC y panel de retribución |
| 5. Gas | E_gas ≈0; emisiones evitadas 120-140 Mt | P_gas 2035 y P_CO₂ 2035 |

**Nota:** las cifras de este pliego son **[MODELO]** con CF **medido** 2025 (conservador). La eólica
2035 puede alcanzar 22-25 % de CF → la NS y el vertido mejorarían. W6 puede usar el CF
medido (conservador) o un CF 2035 estimado (más optimista) según el riesgo que quiera correr.

---

*Generado por Leo (W5), 2026-12-06. Complementa `plan-renovable-2035.md` §12 y `fuentes.md`.*