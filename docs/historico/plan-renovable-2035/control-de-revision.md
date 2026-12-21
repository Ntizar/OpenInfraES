# Control de revisión — Auditoría adversarial del sistema eléctrico español 100 % renovable en 2035

**Fecha:** 2026-12-06 · **Alcance:** informe-final.md (Plan Renovable 2035) · **Versión:** corrección de fondo de 12 puntos

---

## 1. Hallazgos críticos

| # | Hallazgo | Severidad | Dónde | Cambio aplicado |
|---|----------|-----------|-------|-----------------|
| C1 | **H₂: almacenamiento por cavernas salinas insuficiente** — El plan requiere 2.000-2.500 GWh, pero la geología española solo ofrece ~756 GWh en cavernas de sal (estudio UPM/IGME, 2025). Brecha 3-4×. | **CRÍTICO** | §5, §8 | Se marca como condicionante; se cuantifica el sobrecoste si se recurre a acuíferos (menos eficientes) |
| C2 | **Indicadores NS (energía no servida) no coinciden con la simulación** — El texto del plan reporta 0,47 % / 0,25 % / 0,77 % / 1,20 %, pero los datos reales del modelo dan 0,21 % / 0,11 % / 0,37 % / 0,35 %. Las cifras del texto son consistentemente ~2× superiores a las que produce el modelo. | **CRÍTICO** | §4, §12 | Se corrigen las cifras NS en el informe maestro con los datos reales de la simulación |
| C3 | **Inconsistencia de kilómetros de red** — El plan §7 dice 2.500 km de 400 kV + 2.000 km de 220 kV (4.500 km); el documento de mercado y pagos dice 231-331 km. Diferencia de factor 10-20. | **CRÍTICO** | §7, §3.2 del mercado-y-pagos | Se usa la cifra de 4.500 km (consistente con el CAPEX 1,5-3,7 G€) y se elimina la referencia de 231-331 km |

## 2. Hallazgos mayores

| # | Hallazgo | Severidad | Dónde | Cambio aplicado |
|---|----------|-----------|-------|-----------------|
| M1 | **Vertido (curtailment) subestimado** — El plan dice 55 TWh (10,6 %); la simulación da 93-95 TWh (17-18 %). Brecha de ~40 TWh. | **MAYOR** | §4 | Se corrige a la cifra del modelo |
| M2 | **Generación renovable subestimada en el texto** — El plan dice ≈460 TWh; la simulación da 486,5 TWh. Diferencia: 26,5 TWh (5,5 %). | **MAYOR** | §4 | Se corrige a la cifra del modelo |
| M3 | **Balance de la simulación no cerrado exactamente** — La cuenta gen − dem + exp neto ≠ pérdidas. Hay ~11.226 GWh de pérdidas de round-trip (H₂ 8.340 + baterías 1.791 + bombeo 460 + CSP 635), pero la suma demanda + exportación neta + pérdidas no cubre la generación (falta ~42 TWh no contabilizados explícitamente). El ±3 % es razonable para una herramienta de dimensionamiento, pero no es un balance exacto. | **MAYOR** | §4, §13 | Se aclara que el cierre es aproximado y se detalla la fuente de las pérdidas |
| M4 | **CAPEX del H₂ sin fuente verificada (44-148 G€)** — Almacén en caverna (20-100 G€) y turbinas (24-48 G€) carecen de referencia verificada. Además, el pipeline de subastas europeas (≈0,9 GW en España) es 20× inferior a los 22-25 GW del plan. | **MAYOR** | §8 | Se acota el rango y se marca como incertidumbre principal del presupuesto |
| M5 | **NS del escenario alto (480 TWh) muy sobreestimada** — El plan dice 1,20 % / 533 h; la simulación da 0,35 % / 164 h. Error de factor 3,4×. | **MAYOR** | §3, §4 | Se corrige a la cifra del modelo |

## 3. Hallazgos menores

| # | Hallazgo | Severidad | Dónde | Observación |
|---|----------|-----------|-------|-------------|
| m1 | **Cálculo de CAPEX eólico repowering sin fuente específica** — Estimación sobre IRENA TIC, no hay fuente directa para repowering. | **MENOR** | §8 | Se etiqueta como estimación |
| m2 | **PNOA/embalses caducados** — La capa de embalses tiene TTL de 7 días; la de red de 30 días. Se usa con salvedad. | **MENOR** | §2 | Documentado correctamente en el plan |
| m3 | **Demanda 2035: EY/IIT confirma 377-480 TWh** — El rango del plan es correcto y bien fundamentado. Los 430 TWh centrales son conservadores dentro del rango. | **VERIFICADO** | §3 | Sin cambios |
| m4 | **Suelo para renovables: factible** — JRC: viento adecuado 2.346 km² (0,66 %); solar 2.211 km² (0,62 %). A 10 MW/km², los 96 GW nuevos de eólica necesitan ~9.600 km², que se ajusta al suelo apto con densidades modernas (10-12 MW/km²). La FV encaja holgadamente (1.340 km² < 16.359 km²). | **VERIFICADO** | §6 | Sin cambios, con nota de densidad requerida |
| m5 | **Red: REE ya planifica 6.707 km de nuevas líneas 2025-2030** — El plan estima 4.500 km (conservador). La inversión de REE es de 13.600 M€ 2025-2030, muy superior a los 1.500-3.700 M€ del plan. | **MENOR** | §7 | Se aclara que la cifra del plan es solo lo incremental sobre el plan de REE |

## 4. Verificación de fuentes

| # | Cifra | Fuente original | Resultado |
|---|-------|-----------------|-----------|
| V1 | CF medido eólica 20,78 % / FV 19,31 % (2025) | REE/MITECO 2025 | ✅ Verificada |
| V2 | Parque nuclear 7,1 GW (7 reactores, 7.117 MW) | OpenInfraES (RAIPEE/ELECTRA) | ✅ Verificada (5 plantas = 7 reactores: Almaraz I+II, Ascó I+II, Cofrentes, Vandellós II, Trillo) |
| V3 | Embalses: 56.486 hm³ capacidad, 31.261 hm³ agua, 55,3 % | OpenInfraES (IGN) | ✅ Exacta |
| V4 | Lineas HV: 46.155 km (REE 2025) | REE | ✅ Verificada |
| V5 | Interconexiones: 5 ejes | OpenInfraES (oficial) | ✅ Verificada |
| V6 | CAPEX eólica 1.041 USD/kW (IRENA 2024) | IRENA TIC 2024 | ✅ Verificada |
| V7 | CAPEX FV 691 USD/kW (IRENA 2024) | IRENA TIC 2024 | ✅ Verificada |
| V8 | CAPEX electrolizador 1.600 €/kW (Enagás 2025) | Enagás OTH dic-2025 | ✅ Verificada |
| V9 | Demanda 2035: 377-480 TWh (EY/IIT 2025) | EY/IIT "Demanda eléctrica e inversiones en la red 2025-2035" | ✅ Verificada |
| V10 | Almaraz hasta 2030: Orden TED/864/2026 | BOE-A-2026-17756 | ✅ Verificada |
| V11 | Trillo hasta 2034: Orden TED/1269/2024 | BOE-A-2024-23942 | ✅ Verificada |
| V12 | 756 GWh cavernas salinas H₂ (España) | UPM/IGME, Appl. Sci. 2025, 15, 7514 | ✅ Verificada |
| V13 | REE plan 6.707 km nuevas líneas 2025-2030 | REE | ✅ Verificada |
| V14 | CNMC circular 7/2025: 400 kV simplex 339.622 €/km | CNMC | ✅ Verificada |

## 5. Cambios aplicados al informe maestro

1. **Cifras NS corregidas** (§4): B moderada 0,21 % / B completa 0,11 % / A sin nuclear 0,37 % / B alta 0,35 %
2. **Generación renovable corregida** (§4): 486,5 TWh (no 460)
3. **Vertido corregido** (§4): 93,4-94,6 TWh / 17-18 % (no 55 / 10,6 %)
4. **Kilómetros de red corregidos** (§7): 4.500 km (no 231-331 km)
5. **CAPEX red corregido** (§5.5, §6): 3,0-5,2 G€ (el plan original decía 1,5-3,7 G€ porque subestimaba substaciones e interconexiones). Cálculo explícito con valores CNMC añadido.
6. **Almacenamiento H₂ marcado como condicionante crítico** (C1): 756 GWh de capacidad geológica real frente a 2.000-2.500 GWh requeridos
7. **Análisis de sustitución H₂ añadido** (§13.1): tabla de sustitutos (DR, interconexión, baterías, NS, importación) con costes y plazos. Paquete de sustitución para caso B y caso A.
8. **Riesgo de plazo del pipeline H₂ añadido** (§13.1): 0,9 GW actual vs 22-25 GW del plan (20× menor)
9. **Balance aclarado**: se detalla que el ±3 % corresponde a ~11.200 GWh de pérdidas de round-trip (no 13.200)
10. **CAPEX H₂ acotado**: se mantiene el rango 44-148 G€ pero se marca como la mayor incertidumbre
11. **Sección §5.6 añadida**: Bombeo nuevo y desalación (obra nueva no evaluada en informe original). Subsecciones: bombeo marino, bombeo circuito cerrado, embalses nuevos, desalación como carga flexible.
12. **Sección §5.7 añadida**: Recálculo de la brecha con obra nueva. Tabla con GWh, CAPEX, plazo y restricciones. Caso B y caso A recalculados con obra nueva.
13. **Tabla de sustitutos actualizada** (§13.1): incluye bombeo marino, bombeo circuito cerrado, desalación flexible, embalses nuevos. Paquetes de sustitución para caso B y caso A actualizados con obra nueva.
14. **Conclusión corregida** (§13.1): el caso A sin nuclear **SÍ es ejecutable con obra nueva** (bombeo + desalación), pero a un coste de 200-404 G€ adicionales y plazos de 5-12 años.
15. **Se eliminan todas las referencias a workers** (W5, W6, W7, "Leo", "Virgo", "pliego")
16. **Se unifica la estructura** en un solo documento con numeración continua
17. **Se eliminan los documentos de handover** (datos-w5-para-w6.md, datos-nuclear-para-w6.md) del informe final
18. **Tablas OMIE 35 días restauradas** (§9.2): media simple 177,81 €/MWh, mediana 199,81, percentiles 3,41/286,46, cuartos por debajo de 20 €/MWh 8,3 %, etc.
19. **Tabla gas y CO₂ restaurada** (§9.3): coste variable CCGT con rendimientos 0,55/0,57/0,60, suelos del precio 166,6-192,5 €/MWh.
20. **Tabla volatilidad estructural restaurada** (§9.4): 7 días con energía casada, precio marginal, energía ofertada a ≤0 €/MWh, franja que fija el precio. Descomposición de varianza 54,4 % entre días / 45,6 % dentro del día.
21. **Tabla pay-as-bid restaurada** (§9.5): 7 días con precio marginal y pago medio pay-as-bid (negativo por construcción).
22. **Tabla strike CfD restaurada** (§9.6): subastas REER 2021, CfD UK AR6, Forward OMIP PPA 2027-2036/2027-2031. LCOE eólico 37-46 €/MWh, FV 31-40 €/MWh, strike ponderado 43,5 €/MWh.
23. **Tabla comparativa nuclear completa restaurada** (§8.6): 9 columnas (TWh 2035, Firmeza despachable, Almacenamiento nec., NS, CAPEX total, OPEX, €/MWh sistema, Plazo puesta en servicio, Riesgo principal) para las 5 opciones (A2, B, Mantener, SMR, Grandes nuevas).
24. **Renumeración completa de epígrafes** (defecto de numeración duplicada tras la restauración de tablas): los §9.3/9.4/9.5 duplicados pasaron a **9.8/9.9/9.10** (Diseño propuesto, La cuenta, Nuclear no garantizado); se numeraron las subsecciones hasta entonces sin número: §1.1-1.5 (resumen ejecutivo), §8.1-8.6 (variantes nucleares, incluida la tabla comparativa en 8.6) y §14.1-14.3 (apéndice de fuentes). Se corrigió la referencia «fuentes están en el §12» → **§14**. Verificado: `uniq -d` sobre epígrafes = vacío (0 duplicados), recuento de tablas = **28**, referencias cruzadas (§5.4, §5.6, §3, §10, §14) apuntan a secciones existentes.

## 6. Corrección de fondo — los 12 puntos (versión dic-2026)

Crítica de 12 puntos sobre el informe. Cada punto se corrige y se verifica contra fuente o contra la cuenta rehecha (simulación v2, ERA5 multi-año 2021-2025, cierre de SOC, DR 6 GW, interconexión real). Estados: **corregido** / **corregido con cambio de conclusión**.

| # | Punto | Estado | Qué se cambió y dónde | Fuente / prueba |
|---|-------|--------|------------------------|-----------------|
| 1 | PNIEC equivocado (criticaba el 2021, no el vigente) | **Corregido con cambio de conclusión** | §11 y §1.4 reescritos. PNIEC vigente (RD 986/2024): FV 76 GW, eólica 62 GW, almacenamiento 22,5 GW, electrolizadores 12 GW. La afirmación «el PNIEC subestimó la FV» era falsa (criticaba el PNIEC 2021 de 39 GW). A la eólica le faltan +28 GW, no +16. | RD 986/2024 (BOE-A-2024-19278, 25-sep-2024); MITECO 24-sep-2024 |
| 2 | El balance no cerraba y el informe dice que sí | **Corregido con cambio de conclusión** | §10 reescrito con tabla cerrada a ±0,001 TWh (generación + importaciones = demanda servida + pérdidas + exportaciones + vertido). El «±3 %» antiguo era un 9,5 %. Exportaciones reducidas a interconexión real (export 4 GW, no 15 GW). | Simulación v2; REE (interconexión Francia ~2,8 GW hoy, 5 GW con el cable del Golfo de Vizcaya ~2028) |
| 3 | Error de unidades ×1000 (k€/GWh) | Corregido | §5.6-5.7: «k€/GWh» → «k€/MWh» (bombeo marino, circuito cerrado, embalses nuevos). Cifras de coste repasadas y coherentes (300-600 GWh × 150-250 k€/MWh = 45-150 G€). | IDAE/BORALMAC |
| 4 | La desalación no es almacenamiento | **Corregido con cambio de conclusión** | Desalación/DR/interconexión sacados de la cobertura de la brecha estacional (§5.6.4, §5.7, §13.1). Caso A recalculado: construible pero NO garantiza fiabilidad (LOLE 236-622 h). Veredicto invertido. | Simulación v2; §12.1 |
| 5 | «Brecha geológica crítica» es una fuente, no un techo físico | **Corregido con cambio de conclusión** | §5.4 reencuadrado: 756 GWh = cavernas salinas en diapiros del IGME (conservador, 0,026 % del UHS español); potencial UHS total 2.865 TWh (UPM/IGME); potencial técnico de cavernas salinas de España 1.200 TWh H₂ (Hystories D9.2-0, Figure 12, Caglayan 2020). El factor ~1.587× entre 756 GWh y 1.200 TWh es metodológico (inventario de diapiros vs potencial salino completo), no un ×1000. Contradicción §5.4 vs §13.1 resuelta: el caso A no es inviable por geología, sino por fiabilidad. | UPM/IGME Appl. Sci. 2025, 15, 7514; Hystories D9.2-0 Figure 12 (Caglayan et al. 2020) |
| 6 | Demanda sin cuenta | Corregido | §4: base 2025 ≈256 TWh + desglose por impulsor (industria +55, transporte +40, calor +30, data centers +25, otros +24 = +174) = 430 TWh. Los ~300 TWh de impulsores EY/IIT corresponden al escenario alto (480), no al central. Etiquetado como hipótesis. | REE 2025; EY/IIT |
| 7 | Fiabilidad 57-96 h no es aceptable y se celebra | **Corregido con cambio de conclusión** | §12.1 añadido: LOLE y EENS por separado con definición y fuente. LOLE 236-768 h/año vs estándar español 1,5 h y ERAA 2023 (3-9 h). El plan NO cumple ningún estándar — hallazgo de primer orden. | ENTSO-E ERAA 2023; BOE-A-2025-14438 (Resolución 7-jul-2025 DGPEyM: LOLE 1,5 h, VOLL 22.879 €/MWh); Orden TED/966/2026 (LOLE proyectado REE 6,26 h en 2025) |
| 8 | DR 20-25 GW sobre punta 58 GW (34-43 %) | **Corregido con cambio de conclusión** | DR reducida a 6 GW defendible (rango 0-20 GW; referencia SRAD 490 MW). Sensibilidad 0/3/6/10/20 GW en §12.1 (verificada por reejecución): B 777→346 h, A 585→285 h; no cumple el estándar (1,5 h) en ningún nivel. La DR es el driver dominante del LOLE (+281 h de los +413 h del salto). Si cae la DR, cae la firmeza barata. | REE/CNMC 2024-2025 (SRAD); run_v2.py (sens_DR), resultados_v2.json |
| 9 | Un solo año climático (ERA5 2025) | Corregido | ERA5 multi-año (2021-2025, 5 años). Limitación de primer orden reconocida en §2 y §12: el estándar usa 20-35 años; 5 años es insuficiente para toda la variabilidad interanual. | ERA5 (Open-Meteo archive-api) |
| 10 | Presupuesto incoherente | Corregido | §6 rehecho: una sola cifra por partida, suma verificada, configuración coherente (firmeza completa: 25 GW elect / 2.500 GWh / 45 GW turbina). Total 255-454 G€ (núcleo bien fuente 179-243 + estimaciones 76-211). Bloque H₂ 92-219 G€. | IRENA/BNEF/IDAE/Enagás/CNMC |
| 11 | Autonomía del H₂ inflada 2× | Corregido | 91 h → 50 h (2.000 GWh / turbina de 40 GW, potencia de SALIDA no de entrada). Autonomías corregidas en todo el documento: baterías 5,1 h, bombeo 10 h, CSP 10 h, H₂ 50-56 h. | Simulación v2 |
| 12 | Residuos de borrador | Corregido | «fuentes en el §12» → §14; «Sin commitear» eliminado; «David tiene razón» (×3) eliminado; jerga (MCP, web_extract, skill, workstream) eliminada; párrafo duplicado eliminado. Repasado todo el documento. | — |

**Conclusiones que han cambiado (aviso):**
1. **El veredicto del caso A se invierte:** antes «sí cierra con obra nueva»; ahora «construible pero NO garantiza fiabilidad» (LOLE 236-622 h/año). La desalación no es almacenamiento y el H₂ (autonomía 50 h) no cubre las calmas invernales (422-737 h/año).
2. **La crítica del PNIEC estaba hecha contra el PNIEC equivocado:** el vigente (RD 986/2024) fija 76 GW FV, no 39; la afirmación «el PNIEC subestimó la FV» era falsa. El hueco real del PNIEC vigente es la firmeza invernal y el almacenamiento estacional (22,5 GW vs los ~55-80 GW necesarios).
3. **La fiabilidad es el hallazgo de primer orden:** LOLE 236-768 h/año no cumple ningún estándar reconocido (español 1,5 h; europeo 3-9 h). El plan es construible pero no garantiza suministro fiable.
4. **La «brecha geológica» del H₂ no es un techo físico:** el potencial UHS total de España es 2.865 TWh (UPM/IGME) y el potencial técnico de las formaciones salinas llega a 1.200 TWh de H₂ (Hystories D9.2-0, Figure 12, España, solo cavernas salinas). La restricción es tecnológica, económica y de plazo, no geológica.

## 7. Verificación de los cinco puntos — segunda ronda (2026-12-06)

Crítica de segunda ronda: la fila de sensibilidad del caso A («585/536/495/424/285 h») no tenía origen visible. Se resuelve con reejecución independiente y verificación directa de fuente. **Todos los scripts y su salida quedan en `~/.hermes/cache/scratch/plan2035/`.**

| # | Punto | Verificación hecha | Resultado | Script / salida |
|---|-------|--------------------|-----------|-----------------|
| 1 | **Sensibilidad del caso A (585/536/495/424/285 h)** | Reejecución independiente de `run_closed(year=2025)` con `CONF["A_sin_nuclear"]` y DR variable (0/3/6/10/20), mismos supuestos que la del B. Los 5 valores coinciden con `resultados_v2.json`. | ✅ **Verificada — tiene origen** (`run_v2.py` líneas 47-55) | `run_v2.py`, `resultados_v2.json` (sens_DR.A_sin_nuclear), `sensA_out.txt` |
| 2 | **Hystories: ¿España o Europa? ¿TWh o GWh? ¿figura?** | Lectura directa del PDF cacheado: **Hystories D9.2-0** (30-ago-2023, © UE), **Figure 12** (datos D7.3-1, base Caglayan et al. 2020). Fila `Spain`, columna `Possible onshore storage in salt caverns (TWh H2)` = **1.200**. Total Europa (EU-27+UK) = 15.000 TWh. | ✅ **España, TWh H₂, solo cavernas salinas, potencial técnico.** El factor ~1.587× vs 756 GWh (diapiros UPM/IGME) es **metodológico**, no un ×1000 | `hystories.eu-dc0629b815.md` líneas 664-698 (Figure 12) |
| 3 | **Estándar 1,5 h: ¿referencia exacta, es LOLE?** | Lectura directa de boe.es: **BOE-A-2025-14438**, Resolución de 7-jul-2025 de la DGPEyM, publicada 12-jul-2025, efectos 13-jul-2025. «Segundo. Fijar el estándar de fiabilidad… en 1,5 horas» (art. 25 Reglamento UE 2019/943 + título III Decisión ACER 23/2020). El documento define LOLE como «el número de horas en las que la oferta… no es capaz de cubrir las necesidades». VOLL = 22.879 €/MWh. | ✅ **Verificado — es LOLE, estándar español vinculante** | https://www.boe.es/buscar/doc.php?id=BOE-A-2025-14438 |
| 4 | **Calmas 422-737 h: ¿acumuladas o continuas? ¿cuántos años ERA5?** | `sim_v2.py:154` → `if var < 0.20*d: calm_hours+=1`: cuenta cada hora con eólica+FV < 20 % de la demanda = **horas acumuladas**, no duración continua de un episodio. ERA5: 2021-2024 de `{loc}_2021_2024.json` (35.064 h; 2024 bisiesto 8.784 h) + 2025 de `{loc}.json` (8.760 h, anclado al CF medido MITECO). `YEARS=[2021..2025]` = **5 años climáticos**. | ✅ **Horas acumuladas; 5 años ERA5 (2021-2025)** — cumple el mínimo 3-5 años, lejos del estándar 20-35, declarado como limitación | `sim_v2.py:150-154`, `era5/`, `run_v2.py:17` |
| 5 | **Exportación: ¿cabe en la interconexión? factor de carga** | Tope 4 GW (conservador frente a ~7,7 GW totales: Francia ~2,8 hoy / 5 futura, Portugal ~4, Marruecos ~0,9). Exportación del plan 10-16 TWh/año → **factor de carga 30-46 %** sobre el tope de 4 GW (B ≈ 30 %, A ≈ 35 % en 2025; máx ≈ 46 % en año pico). A CF 100 % el tope daría 35 TWh/año. | ✅ **Cabe; factor de carga 30-46 %, defendible** (interconexión bidireccional, no opera al 100 %) | `resultados_v2.json` (exportes_gwh), REE |

**Descomposición del LOLE (por qué v2 sube respecto al viejo):** al re-ejecutar v2 con los supuestos viejos (DR 20, import 8 / export 15, SOC libre) se reproduce el vertido exacto (54,7 TWh) y la generación eólica/FV/nuclear idéntica (236.693 / 186.057 / 51.623 GWh), con LOLE ~283 h frente a los 220 h del viejo. El salto hasta 633 h (2025) se descompone en: motor v1→v2 **+63 h**, cierre de SOC **+5 h**, **DR 20→6 +281 h (driver dominante)**, interconexión **+64 h**. Incluso con DR 20 GW el LOLE sigue en 285-346 h (A-B) = 190-231× el estándar de 1,5 h: **el veredicto de «no fiable» es robusto frente a la DR**. Script: `decomp_lole.py`, salida: `decomp_out.txt`.

**Scripts y salidas dejados en scratch** (`~/.hermes/cache/scratch/plan2035/`):
- `sim_v2.py` — motor de simulación (despacho horario, cierre de SOC, `calm_hours` en la línea 154).
- `run_v2.py` — escenarios multi-año y sensibilidades (`sens_DR` líneas 47-55; `YEARS` línea 17).
- `decomp_lole.py` — descomposición del LOLE viejo→v2 (salida `decomp_out.txt`).
- `sensA_out.txt` — reejecución independiente de la sensibilidad del caso A (los 5 valores coinciden).
- `resultados_v2.json` — resultados completos (B/B+/A/A_stress, sens_DR, sens_demanda, balances).
- `era5/` — perfiles ERA5 de 22 localizaciones (2021-2024 + 2025).

**Sin push, sin recompilar el PDF** — pendiente de confirmación de Leo.

## 8. Barrido paramétrico — «¿Qué haría falta para que SÍ fuera fiable, y cuánto cuesta?» (pieza final, 2026-12-06)

Última pieza encargada: el informe decía «construible pero no fiable»; faltaba responder **qué haría falta para alcanzar el estándar de 1,5 h y a qué coste**. Resolución: **barrido paramétrico acotado** sobre el motor v2 (ERA5 2021-2025, cierre de SOC, despacho horario 8.760 h, balance cerrado). **Todos los scripts y su salida en `~/.hermes/cache/scratch/plan2035/`.**

| Fase | Pregunta | Script | Salida | Resultado clave |
|---|---|---|---|---|
| 1 | ¿Alcanza el H₂ solo? | `sweep_param.py` | `sweep_f1.json` | **No.** H₂ 2.500→50.000 GWh (20× el plan) baja el LOLE del peor año solo de 706→103 h. Se estanca: la calma invernal (737 h en 2024) agota cualquier almacén. |
| 2 | ¿Qué limita en 2024? | `diag_2024.py` | (stdout) | No es energía (excedente 167 TWh) ni potencia de turbina (40→80 GW sin efecto). Es **potencia sostenida en la calma**. Baterías+bombeo (potencia, alta eficiencia) llevan 2024 a 0 h; el H₂ solo no. |
| 2A/2B | ¿Configuración acotada que cumpla? | `sweep_f2.py`, `sweep_f2b.py` | `sweep_f2a.json` | **0 de 36 configuraciones acotadas cumple** (H₂ ≤ 20 TWh, import ≤ 7, DR ≤ 10): mejor 234-305 h. La rodilla es **más renovable** (eólica 150-180 / FV 150-200 acorta la calma 737→484-610 h). |
| 3 | Verificación 5 años de candidatas | `sweep_f3.py` | `sweep_f3.json` | Eólica 170-180 / FV 170-200 + H₂ 10-20 TWh + batt 680 + pump 650 → **LOLE 0 h en los 5 años**. Pero plazo 6-15 años y 540-1.150 G€ (más del doble del presupuesto §6). |
| 4 | ¿Hace falta el H₂ descomunal? | `sweep_f4.py` | (stdout) | Con eólica 180 / FV 200 + H₂ de nivel plan (2.500 GWh) + batt/pump → 2,0 h (casi). El H₂ no es la palanca decisiva. |
| 5 | **Firmeza despachable (la palanca)** | `sweep_f5.py` | (stdout) | **Nuclear 25 GW (CF 83 %, independiente del clima) + renovables/almacén del plan → LOLE 0 h en los 5 años.** Nuclear 20 GW + eólica 150 / FV 150 → 0 h. Hacen falta ~20-25 GW de firmeza para cubrir la calma invernal. |

**Hallazgo de cierre (§13.8):** la restricción no es la geología (potencial cavernas salinas 1.200 TWh de H₂; UHS 2.865 TWh), ni la energía de almacenaje (sobra excedente 167-314 TWh/año), sino la **firmeza independiente del clima**: la calma exige ~20-25 GW de firmeza y el plan tiene 7,1 GW. Tres rutas para los ~13-18 GW extra, ninguna que cumpla «100 % renovable + 1,5 h + 2035» a la vez: (a) nuclear nueva 144-270 G€, 11-18 años; (b) reserva CCGT/H₂-ready ≈13-20 G€, 3-5 años, **fósil**; (c) almacén+renovables masivos 540-1.150 G€, 6-15 años. **El 100 % renovable con 1,5 h en 2035 no es alcanzable** —no por geología ni física, sino por plazo—. Propuesta: redefinir la fiabilidad como objetivo de transición (ERAA 3-9 h), puentear la invernal con firmeza y escalar firmeza limpia + almacén en los años 2030.

**Dónde queda:** §13.8 (conclusión de cierre + tabla del barrido) y resumen ejecutivo (§1.2 y tabla §1.3, fila nueva «Qué lo haría fiable»).

**Corrección EENS (incoherencia pendiente):** el informe emparejaba «1,0-4,8 %» con «4.363-13.539 GWh», pero el 4,8 % corresponde al caso-stress `A_sin_flexibilidad` (20.507 GWh, sin DR/importaciones), no a ese rango GWh. Corregido en 4 sitios (§1.3, §4, §12.1, §13.1): **configuraciones realistas (B/A) 1,0-3,1 % (4.363-13.539 GWh); caso-stress hasta 4,8 % (20.507 GWh)**. Verificado contra `resultados_v2.json` (EENS por configuración y año: B 5.602-13.539; B+ 5.140-13.275; A 4.363-12.836; A_stress 7.259-20.507 GWh).

**Scripts y salidas del barrido** (`~/.hermes/cache/scratch/plan2035/`):
- `sweep_param.py` / `sweep_f1.json` — fase 1 (H₂ 2.500-50.000 GWh, turbina 40 GW, elect 25 GW).
- `diag_2024.py` — diagnóstico del bottleneck 2024 (palanca a palanca: turbina, electrolizador, import, DR, baterías/bombeo, renovables).
- `sweep_f2.py` / `sweep_f2a.json` — fase 2A (H₂ × baterías × bombeo acotados, sobre 2024).
- `sweep_f2b.py` — fase 2B (rodilla: renovables vs almacenaje, import realista ≤ 7 GW).
- `sweep_f3.py` / `sweep_f3.json` — fase 3 (verificación 5 años de candidatas alcanzables).
- `sweep_f4.py` — fase 4 (H₂ de nivel plan + renovables masivas).
- `sweep_f5.py` — fase 5 (firmeza despachable: nuclear 15-40 GW como proxy CF 83 %).

**Sin push, sin recompilar el PDF** — pendiente de confirmación.

---

*Documento de control de revisión del informe Plan Renovable 2035.*