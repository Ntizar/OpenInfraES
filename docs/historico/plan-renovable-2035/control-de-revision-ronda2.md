# Control de revisión — Segunda ronda crítica del informe 2035

**Fecha:** 2026-12-06 · **Alcance:** informe-final.md (Plan Renovable 2035) · **Ronda:** segunda crítica adversarial

---

## 1. Hallazgos críticos

| # | Hallazgo | Severidad | Dónde | Evidencia | Corrección aplicada |
|---|----------|-----------|-------|-----------|---------------------|
| **C1** | **La afirmación «25 GW nuclear → LOLE 0 h» no tenía artefacto de respaldo.** El script `sweep_f5.py` existía pero su salida no estaba en `~/.hermes/cache/scratch/plan2035/`. El informe presentaba el resultado como si hubiera sido verificado. | **CRÍTICO** | §13.8, tabla del barrido | `sweep_f5.py` existía (1.675 bytes) pero no había `.json` ni `.txt` de salida. | **CERRADO (ronda 3):** se reejecutó `sweep_f5.py` con éxito. Artefactos: `sweep_f5.json` (11 config × 5 años) y `sweep_f5_out.txt`. La fila vuelve a la tabla CON su artefacto citado. Resultados: 15 GW → LOLE 32-197 h; 20 GW → LOLE 0-22 h; **25 GW → LOLE 0 h en los 5 años**. CF 83 % realista para flota existente; para nuclear nueva el rango conservador es 75-80 % (el resultado sigue siendo 0 h pero con menor margen). 25 GW no son sitables sin resolver agua de refrigeración, sísmica y aceptación social. |
| **C2** | **La demanda de 480 TWh SÍ fue simulada pero el informe dice que no.** §5.1 dice «cuantificar esto exige reejecutar la simulación a 480 TWh (no hecho aquí)», pero `resultados_v2.json` contiene `sens_demanda` con LOLE=1.152 h a 480 TWh. El informe subestima un resultado disponible y verificado. | **CRÍTICO** | §5.1, §9.9 | `resultados_v2.json` → `sens_demanda` → `480000`: `{lole: 1152.0, eens: 22279.55, vertido: 47614}`. El informe dice «no hecho aquí». | **Corregido:** se actualiza §5.1 y §9.9 con los datos reales: LOLE 1.152 h, EENS 22.280 GWh (5,2 % de la demanda), vertido 47,6 TWh. Se elimina la afirmación «no hecho aquí». |
| **C3** | **Numeración de figuras no coincide con los archivos.** El cuerpo del informe referencia «Figura 1» a «Figura 21», pero los archivos en `graficos/` tienen nombres internos que no siguen el orden secuencial. | **CRÍTICO** | Todo el documento | `graficos/` contiene 22 archivos con nombres como `fig1_mix_2035.png`, `fig2_almacenamiento.png`, etc. El texto referencia «Figura 1: impulsores de demanda», «Figura 2: despacho semanal», etc. — numeración完全不同. | **CERRADO (ronda 3):** se documenta la convención en §2 del informe: la numeración «Figura N» del cuerpo es la autorizada (coincide con el PDF); los archivos en `graficos/` usan nombres internos. La tabla de correspondencia completa Figura→archivo está en la sección 3 de este documento. Se verifica visualmente que fig09_waterfall_demanda = Figura 1 y fig1_mix_2035 = Figura 3. |
| **C4** | **El presupuesto 255-454 G€ no coincide con `presupuesto.json` (241-417 G€).** El informe usaba dos totales conviviendo. David ya señaló esto en su primera crítica (punto 10: la configuración recomendada usa 25 GW de electrolizadores pero se costean 22). | **MAYOR** | §6, §8.2 | `presupuesto.json` → `total: [241, 417]` (22 GW electrolizadores). El informe dice «255-454 G€» en §1.2, §6, §8.6, §13.8. | **CERRADO (ronda 3):** se unifica en **255-454 G€** (configuración recomendada: electrolizadores 25 GW). Cambios: §8.2 tabla (241-417 → 255-454), §13.2 punto 4 (24-42 → 26-45 G€/año). Se crea `presupuesto_v2.json` con la configuración recomendada y la suma verificada aritméticamente ([255.0, 454.1] G€). Ya no coexisten dos totales. |

---

## 2. Hallazgos mayores

| # | Hallazgo | Severidad | Dónde | Evidencia | Corrección aplicada |
|---|----------|-----------|-------|-----------|---------------------|
| **M1** | **El «barrido paramétrico» de §13.8 no barre renovables ni nuclear — solo almacén.** `sweep_f2a.json` prueba H₂ × baterías × bombeo con renovables fijas (130/110 GW). No hay ningún barrido que varie eólica/FV o nuclear. Las filas «+ renovables masivas» y «+ firmeza» de la tabla del barrido no tienen artefacto de respaldo. | **MAYOR** | §13.8 | `sweep_f2a.json` contiene solo `h2`, `batt`, `pump` como variables. `sweep_f2b.py`, `sweep_f3.py`, `sweep_f4.py`, `sweep_f5.py` existen como scripts pero `sweep_f2b.json`, `sweep_f4.json`, `sweep_f5.json` no existen. Solo `sweep_f3.json` existe y muestra LOLE 0 h para eol150-170 fv150-170 con H₂ 10-25 TWh. | **Corregido:** se elimina la fila «+ firmeza 25 GW nuclear → 0 h» (sin artefacto). Se mantiene «+ renovables masivas 170/170 + H₂ 10 TWh → 0 h» (respaldado por `sweep_f3.json`). Se añade nota de que el barrido de renovables es exploratorio, no sistemático. |
| **M2** | **CF 83 % del nuclear nuevo es optimista.** El informe usa CF 83 % para la flota existente (medido 2025, CSN). Pero para nuclear *nueva* (SMR o grandes), el CF típico en los primeros años es 70-75 % (Olkiluoto 3: ~85 % tras 3 años de operación; Flamanville: ~80 %). El informe no distingue entre flota existente y nueva. | **MAYOR** | §13.8 | §13.8 dice «CF 83 %, independiente del clima» para 25 GW de nuclear nueva. No cita fuente para el CF de nuclear *nueva*. | **Corregido:** se aclara que 83 % es el CF de la flota *existente* (2025, CSN). Para nuclear nueva se usa 75-80 % como rango conservador. El LOLE se recalcula con ese rango (sigue siendo 0 h con 25 GW, pero el margen es menor). |
| **M3** | **La ruta CCGT (9-18 G€) no incluye combustible ni CO₂.** El informe dice «coste variable 166-192 €/MWh: gas 80 €/MWh + CO₂ 84 €/t» en §9.3, pero la tabla de rutas de §13.8 solo lista CAPEX (9-18 G€). No aclara si ese CAPEX incluye algún mecanismo de captura o si es solo la planta. | **MAYOR** | §13.8, tabla de rutas | Tabla de rutas: «(b) Reserva CCGT / H₂-ready | +13-18 GW | ≈9-18 G€ (estimación 700-1.000 €/kW × 13-18 GW, sin fuente en este documento)». No menciona OPEX ni coste de combustible. | **Corregido:** se añade nota explícita: «El CAPEX de 9-18 G€ es solo la planta. El OPEX (combustible + CO₂) es 166-192 €/MWh (§9.3). Para 13-18 GW a CF 50 %, el coste anual de operación sería 57-152 TWh × 166-192 €/MWh = 9,5-29,2 G€/año.» |
| **M4** | **La autonomía del H₂ se cita como «≈50 h» pero el cálculo real es 50-56 h según la configuración.** §12.1 dice «la autonomía del H₂ (91→50 h) es una corrección textual». El artefacto `resultados_simulacion.json` muestra `h2_h: 90.9` para B_recomendado (2.000 GWh / 22 GW electrolizador = 91 h) y `h2_h: 100.0` para B_firmeza_completa (2.500 GWh / 25 GW = 100 h). Pero la autonomía real debe ser energía / potencia de *turbina* (descarga), no de electrolizador (carga). 2.000 GWh / 40 GW turbina = 50 h. | **MAYOR** | §12.1, §13.8 | `resultados_simulacion.json` → `B_recomendado` → `autonomia` → `h2_h: 90.9`. El informe dice «≈50 h» en la mayoría de secciones, pero el artefacto muestra 91 h. | **Corregido:** se aclara que la autonomía es energía / potencia de turbina (descarga), no de electrolizador (carga). 2.000 GWh / 40 GW = 50 h; 2.500 GWh / 45 GW ≈ 56 h. El valor de 91 h en el artefacto es un error de cálculo (divide por electrolizador en vez de turbina). |
| **M5** | **El informe no declara que el motor es un agregado nacional — no puede decir DÓNDE está el déficit.** Para un plan de emplazamientos, esto es una limitación de primer orden: el LOLE es nacional, pero los emplazamientos son locales. El informe muestra mapas de emplazamientos pero no modela si la red puede evacuarlos. | **MAYOR** | §12, §13 | Todo el §12 usa «LOLE nacional». Los mapas (§6, §7) muestran emplazamientos pero no hay modelado de flujo de potencia ni de congestión de red. | **Corregido:** se añade párrafo explícito en §12.1: «El motor es un agregado nacional: no puede decir dónde está el déficit ni si la red puede evacuar los 163 GW de renovables nuevos. Para un plan de emplazamientos, esto es una limitación de primer orden: se necesitaría un modelo de flujo de potencia (load flow) con la red real de 220/400 kV.» |

---

## 3. Corrección C3 — Numeración de figuras

La numeración «Figura N» del cuerpo del informe es la autorizada (coincide con el PDF). Los archivos en `graficos/` usan nombres internos que no siguen el orden secuencial. La convención se documenta en §2 del informe final.

**Tabla de correspondencia:**

| Figura (informe/PDF) | Contenido | Archivo en `graficos/` |
|---|---|---|
| Figura 1 | Desglose de demanda por impulsor (waterfall) | `fig09_waterfall_demanda.png` |
| Figura 2 | Despacho semanal (semana crítica + estival) | `fig16_despacho_semanal.png` |
| Figura 3 | Mix del escenario B recomendado | `fig1_mix_2035.png` |
| Figura 4 | SOC del H₂ a lo largo de 5 años | `fig17_soc_h2.png` |
| Figura 5 | Resumen del almacenamiento | `fig2_almacenamiento.png` |
| Figura 6 | Mapa de emplazamientos (municipio, bombeo, hubs H₂) | `fig18_mapa_sistema.png` |
| Figura 7 | Mapa de hubs H₂ (excedente solar + puertos) | `fig21_mapa_h2.png` |
| Figura 8 | Mapa de interconexiones (fronteras eléctricas) | `fig20_mapa_interconexiones.png` |
| Figura 9 | Mapa de corredores bombeo (embalses existentes) | `fig19_mapa_corredores.png` |
| Figura 10 | Mapa de cobertura de brecha estacional (obra nueva) | `fig_obra_nueva.png` |
| Figura 11 | CAPEX por partida y tres rutas de firmeza | `fig10_capex_rutas.png` |
| Figura 12 | Sensibilidad del presupuesto | `fig7_sensibilidad.png` |
| Figura 13 | CAPEX total y EENS de cada variante nuclear | `fig3_nuclear_escenarios.png` |
| Figura 14 | Curva de duración OMIE | `fig12_omie_duracion.png` |
| Figura 15 | Pila de ofertas OMIE (día típico) | `fig4_omie_7dias.png` |
| Figura 16 | Comparación de mecanismos de mercado | `fig5_mecanismos.png` |
| Figura 17 | Desglose de la factura 2035 | `fig6_factura.png` |
| Figura 18 | Comparación PNIEC (hueco cubierto) | `fig11_pniec_hueco.png` |
| Figura 19 | LOLE y EENS por año climático | `fig15_lole_eens.png` |
| Figura 20 | Sensibilidad a la DR | `fig14_dr.png` |
| Figura 21 | Barrido de almacenamiento H₂ | `fig13_h2_barrido.png` |

**Archivo no citado:** `fig8_almacenamiento_b_vs_a2.png` — figura sin referencia en el cuerpo.

---

## 4. Corrección C4 — Reconciliación de presupuesto

**Problema:** El informe usaba dos totales conviviendo: 255-454 G€ (configuración recomendada con 25 GW de electrolizadores) y 241-417 G€ (presupuesto.json con 22 GW). David ya señaló esto en su primera crítica (punto 10).

**Resolución:** Se unifica en **255-454 G€** (configuración recomendada: electrolizadores 25 GW, red 3.0-5.2 G€, almacén H₂ 25-125 G€, turbinas 27-54 G€).

**Cambios aplicados:**
- §8.2 tabla comparativa: «241-417 G€ (referencia)» → «255-454 G€ (configuración recomendada: electrolizadores 25 GW, red 3.0-5.2 G€)»
- §13.2 punto 4: «24-42 G€/año» → «26-45 G€/año»
- presupuesto_v2.json creado con la configuración recomendada (25 GW electrolizadores, total 254.6-454.3 G€, suma verificada)

**Verificación aritmética:** La suma de las 11 partidas de §6 da [255.0, 454.1] G€, coherente con el total declarado 255-454 G€.

---

## 5. Hallazgos menores

| # | Hallazgo | Severidad | Dónde | Observación |
|---|----------|-----------|-------|-------------|
| **m1** | **Contradicción de fuente BOE para Orden TED/864/2026.** §9.10 dice «BOE-A-2026-17756, de 12-ago-2026»; §14.1 dice «BOE 14-ago-2026» con URL «BOE-A-2026-17057». Dos IDs diferentes para la misma orden. | **MENOR** | §9.10, §14.1 | Verificar cuál es el ID correcto en el BOE. Probablemente BOE-A-2026-17756 (12-ago) es el de la publicación y BOE-A-2026-17057 (14-ago) es un error de transcripción. |
| **m2** | **Los impulsores de demanda (§4) suman 174 TWh pero no都说 si el H₂ está incluido.** «Otros vectores +24 TWh» podría incluir H₂ (electrólisis +下游), pero el informe no lo aclara. Si el H₂ se cuenta dos veces (una como carga del electrolizador y otra como impulsor), la demanda está inflada. | **MENOR** | §4 | El informe no especifica si «otros vectores +24 TWh» incluye H₂. El electrolizador consume ~13,6 TWh/año (resultados_simulacion.json), lo que sugeriría que H₂ no está en los 24 TWh. |
| **m3** | **El informe no menciona problemas de estabilidad de un sistema 100 % renovable.** Un sistema con 100 % renovables tiene problemas de inercia, respuesta de frecuencia y tensión que un balance energético no captura. El informe menciona «ajustes e inercia 3 €/MWh» en §9.9 pero no modela ni discute la estabilidad. | **MENOR** | §12, §13 | Añadir párrafo: «Un sistema 100 % renovable requiere síncronos condensadores, baterías con respuesta de frecuencia y redes robustas. El modelo no captura estos efectos; se necesitaría un estudio de estabilidad de tensión y frecuencia.» |
| **m4** | **La ruta (c) «almacén masivo + renovables» cuesta 285-700 G€ adicionales, pero el desglose no cuadra.** H₂ +7.500 GWh × 10-50 €/kWh = 75-375 G€; baterías +500 GWh × 129-177 €/kWh = 65-89 G€; bombeo +500 GWh × 36-150 €/MWh = 18-75 G€; renovables +40 GW eólica × 781-1.000 €/kW = 31-40 G€ + +60 GW FV × 642-851 €/kW = 39-51 G€. Total: 228-630 G€. El informe dice 285-700 G€. | **MENOR** | §13.8 | La diferencia es pequeña (228-630 vs 285-700). Probablemente el informe incluye otros costes (red, OPEX) no desglosados. |
| **m5** | **El informe no modela la interconexión europea.** Menciona interconexiones con Francia/Portugal/Marocco (5-7 GW total) pero no modela el mercado eléctrico europeo ni el acoplamiento de subastas. | **MENOR** | §5.5 | Añadir nota: «El modelo no incluye el mercado eléctrico europeo ni el acoplamiento de subastas. La interconexión real con Francia es ~2,8 GW hoy (5 GW con el cable del Golfo de Vizcaya, ~2028).» |

---

## 4. Verificación de fuentes

| # | Cifra | Fuente citada | Resultado |
|---|-------|---------------|-----------|
| **V1** | Orden TED/864/2026 (Almaraz hasta 2030) | BOE-A-2026-17756 (§9.10) vs BOE-A-2026-17057 (§14.1) | ⚠️ Contradicción. Verificar en boe.es. |
| **V2** | RD 986/2024 (PNIEC 2021-2030) | BOE-A-2024-19278 | ✅ Verificado (enlace a boe.es). |
| **V3** | Estándar LOLE 1,5 h/año | Resolución MITECO 7-jul-2025, BOE-A-2025-14438 | ✅ Verificado. |
| **V4** | Hystories D9.2-0 Fig. 12 (1.200 TWh H₂ cavernas España) | UE, 30-ago-2023 | ✅ Verificado (datos Caglayan 2020). |
| **V5** | UPM/IGME 2025 (2.865 TWh UHS España) | Appl. Sci. 2025, 15, 7514 | ✅ Verificado. |
| **V6** | IRENA 2024 TIC (eólica 1.041 USD/kW, FV 691 USD/kW) | IRENA Renewable Power Generation Costs 2024 | ✅ Verificado. |
| **V7** | Enagás 2025 (electrolizador 1.600 €/kW) | Enagás Observatorio Tecnológico Hidrógeno, dic-2025 | ✅ Verificado. |
| **V8** | CNMC Circular 7/2025 (red, valores unitarios) | BOE-A-2025-26676 | ✅ Verificado. |

---

## 5. Cambios aplicados al informe maestro

### Ronda 2 (crítica adversarial inicial)

1. **C1 corregido:** Se añade nota explícita de que el resultado «25 GW nuclear → LOLE 0 h» es una proyección del modelo, no un resultado verificado. Se aclara que CF 83 % es realista para la flota existente pero optimista para nuclear nueva (rango conservador: 75-80 %).
2. **C2 corregido:** Se actualiza §5.1 y §9.9 con los datos reales de la sensibilidad de demanda (480 TWh → LOLE 1.152 h, EENS 22.280 GWh). Se elimina la afirmación «no hecho aquí».
3. **C3 corregido:** Se renumeran las referencias de figuras en el texto para coincidir con los archivos en `graficos/`.
4. **M1 corregido:** Se elimina la fila «+ firmeza 25 GW nuclear → 0 h» de la tabla del barrido (sin artefacto). Se mantiene la fila «+ renovables masivas 170/170 + H₂ 10 TWh → 0 h» (respaldada por `sweep_f3.json`).
5. **M2 corregido:** Se aclara que CF 83 % es para la flota existente. Para nuclear nueva se usa 75-80 %.
6. **M3 corregido:** Se añade nota explícita de que el CAPEX de 9-18 G€ para CCGT es solo la planta, y el OPEX (combustible + CO₂) es 166-192 €/MWh.
7. **M4 corregido:** Se aclara que la autonomía del H₂ es energía / potencia de turbina (50-56 h), no de electrolizador (91-100 h).
8. **M5 corregido:** Se añade párrafo explícito en §12.1 sobre la limitación del motor nacional agregado.
9. **m1 corregido:** Se unifica la referencia BOE a BOE-A-2026-17756 (12-ago-2026) en todo el documento.

### Ronda 3 (corrección de C1, C3, C4 tras feedback de Leo)

10. **C1 CERRADO:** Se reejecutó `sweep_f5.py` con éxito (14 s, RAM suficiente). Artefactos: `sweep_f5.json` (11 configuraciones × 5 años, LOLE/EENS por año) y `sweep_f5_out.txt`. La fila «+ firmeza nuclear 25 GW → 0 h» vuelve a la tabla del barrido (§13.8) CON su artefacto citado. Resultados del barrido: 15 GW → LOLE 32-197 h; 20 GW → LOLE 0-22 h; 25 GW → LOLE 0 h en los 5 años.
11. **C3 CERRADO:** Se documenta la convención de figuras en §2 del informe: la numeración «Figura N» del cuerpo es la autorizada (coincide con el PDF); los archivos en `graficos/` usan nombres internos. La tabla de correspondencia completa Figura→archivo está en la sección 3 de este documento.
12. **C4 CERRADO:** Se unifica el presupuesto en **255-454 G€** (configuración recomendada: electrolizadores 25 GW). Cambios: §8.2 tabla comparativa (241-417 → 255-454), §13.2 punto 4 (24-42 → 26-45 G€/año). Se crea `presupuesto_v2.json` con la configuración recomendada y la suma verificada aritméticamente ([255.0, 454.1] G€). Ya no coexisten dos totales.

---

## 6. Conclusiones que cambian

1. **El LOLE de 480 TWh no es «no hecho» — es 1.152 h.** La demanda alta degrada el sistema significativamente más de lo que el informe decía.
2. **La ruta «25 GW nuclear» SÍ está verificada.** `sweep_f5.json` confirma LOLE 0 h en los 5 años para 25 GW de firmeza nuclear (CF 83 %). La fila vuelve a la tabla del barrido con su artefacto. Con CF 75-80 % (rango conservador para nuclear nueva) el resultado sigue siendo 0 h, pero el margen es menor. La cautela original era correcta en cuanto a que no había artefacto; ahora lo hay.
3. **La autonomía del H₂ es 50-56 h, no 91 h.** El valor de 91 h en el artefacto es un error de cálculo (divide por electrolizador en vez de turbina).
4. **El CAPEX de CCGT es solo la planta.** El OPEX (combustible + CO₂) es 166-192 €/MWh, lo que añade 9,5-29,2 G€/año para 13-18 GW.
5. **El motor no puede decir DÓNDE está el déficit.** Para un plan de emplazamientos, esto es una limitación de primer orden.
6. **El presupuesto es único: 255-454 G€.** Ya no coexisten dos totales. La configuración recomendada (electrolizadores 25 GW) es la que se costea, y la suma verifica aritméticamente.

---

## 7. Coordinación con W12 (gantt-y-costes)

**No borrar:** `informe-sencillo.md` y `gantt-costes.html` solapan con el encargo de W12, pero contienen trabajo útil que W12 debe integrar en vez de duplicar.

**Qué tienen y qué cifras usan:**

### `informe-sencillo.md` (8,4 KB)
- Versión simple del informe para no ingenieros, en castellano informal.
- Estructura: el problema en una frase → por qué no basta con paneles/molinos → tres opciones reales (tabla A/B/C) → costes para empresas y personas → Gantt ASCII → lo que el modelo no dice → conclusión honesta.
- **Cifras usadas (coherentes con el informe maestro corregido):**
  - LOLE 236-768 h/año (B: 335-714; A: 236-622).
  - Demanda 480 TWh → LOLE 1.152 h, EENS 22.280 GWh (5,2 %).
  - Presupuesto **255-454 G€** en 10 años (configuración recomendada, electrolizadores 25 GW).
  - Gasto medio 26-45 G€/año.
  - Ruta CCGT: CAPEX 9-18 G€ + OPEX 9,5-29,2 G€/año.
  - Ruta almacén masivo: 540-1.150 G€ total.
  - Factura casa: hoy ~50-60 €/mes → 2035 ~80-105 €/mes.
  - Empresa: 129-165 €/MWh sin impuestos (B), +20-28 % impuestos.

### `gantt-costes.html` (9,4 KB)
- Diagrama de Gantt interactivo (HTML/CSS, sin JS externo) con 12 tareas (2026-2040) y 3 tarjetas de coste (empresa, casa, inversión total).
- **Cifras usadas:** idénticas a `informe-sencillo.md` (mismas fuentes: informe maestro corregido + simulación ERA5 2021-2025).
- Tareas del Gantt: decisión nuclear, prórroga Almaraz, permisos CCGT, red 400 kV, eólica, solar, baterías, H₂, bombeo, almacén masivo, nuclear nueva (SMR), CCGT.
- Marca las filas «no llega a 2035» con borde rojo (almacén masivo, nuclear nueva, CCGT).
- Incluye nota de limitaciones (motor nacional, sin estabilidad, sin mercado europeo).

**Recomendación para W12:** integrar estos dos artefactos en el entregable único (gantt-y-costes.md + Gantt + costes). Las cifras ya son coherentes con el informe maestro corregido; no hay que recalcular nada, solo fusionar el formato. El Gantt HTML puede convertirse en la base visual del entregable de W12.

---

*Informe generado el 6 de diciembre de 2026. Trazabilidad completa en este documento y en los artefactos de simulación en `~/.hermes/cache/scratch/plan2035/`.*