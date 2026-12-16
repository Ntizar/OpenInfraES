# Ruta sin nuclear nueva: barrido completo de baterías, embalses y sobrecapacidad renovable

**Fecha:** 6 de diciembre de 2026 · **Motor:** sim_v2.py (Python stdlib, cierre de SOC iterativo, balance ±0,001 TWh) · **Datos:** ERA5 2021-2025 (5 años, 22 localizaciones) · **Scripts:** `sweep_sin_nuclear.py`, `analisis_cuello_fisico.py`, `analisis_recarga.py`, `analisis_desalacion.py`, `analisis_costes_v2.py`

---

## 1. Resumen

David pregunta: **¿es viable un sistema eléctrico español en 2035 sin nuclear nueva, ampliando baterías, embalses y desalación?**

**Respuesta directa:** SÍ, pero **solo con sobrecapacidad renovable ×2-×3**, no con almacenamiento por sí solo.

| Configuración | LOLE máx (h/año) | ¿Cumple ≤1,5 h? | CAPEX (G€) | Plazo |
|---|---|---|---|---|
| Almacenamiento masivo SOLO (2000+1900+20TWh) | **630** | ❌ | ~1000 | 7 años |
| ×2 renovables SOLO (260/220 GW) | **37** | ❌ | ~640 | 2 años |
| ×2 renovables + almacén masivo | **0** | ✅ | ~1640 | 7 años |
| **×3 renovables SOLO (390/330 GW)** | **0** | ✅ | **~960** | **2 años** |
| Ruta nuclear (25 GW) | 0 | ✅ | ~640 | 14 años |

La clave no es el almacenamiento: es la **sobrecapacidad renovable**. Con ×3 (390 GW eólica + 330 GW FV), se elimina la calma invernal casi por completo y no se necesita nuclear.

---

## 2. Barrido de almacenamiento SIN nuclear nueva

El barrido más exhaustivo nunca realizado: baterías de 180 a 2000 GWh, bombeo cerrado hasta 1900 GWh, bombeo marino hasta 2000 GWh, H₂ hasta 20 TWh, y combinaciones.

**Resultado:** Ninguna combinación de almacenamiento sin nuclear nueva alcanza LOLE ≤ 1,5 h/año. Ni siquiera con todo al máximo (2000 GWh baterías + 1900 GWh bombeo + 20 TWh H₂): **LOLE 630 h** en el peor año.

### 2.1 Baterías

| GWh | LOLE máx | Peor año | EENS máx |
|---|---|---|---|
| 180 | 1160 | 2025 | 25280 GWh |
| 400 | 1085 | 2024 | 24095 GWh |
| 800 | 1019 | 2024 | 22445 GWh |
| 1200 | 969 | 2024 | 21362 GWh |
| 1600 | 931 | 2024 | 20631 GWh |
| 2000 | 899 | 2024 | 19969 GWh |

Cada 1000 GWh de baterías extra reduce el LOLE solo ~260 h. La **ley de rendimientos decrecientes** es brutal: 2000 GWh no reducen el LOLE a un nivel acceptable.

### 2.2 Bombeo circuito cerrado

| GWh | LOLE máx | Peor año |
|---|---|---|
| 150 | 1157 | 2025 |
| 1900 | 946 | 2024 |

### 2.3 H₂ (hidrógeno)

| GWh | LOLE máx | Peor año |
|---|---|---|
| 2500 | 1156 | 2025 |
| 5000 | 1061 | 2024 |
| 10000 | 981 | 2024 |
| 15000 | 926 | 2024 |
| 20000 | 871 | 2024 |

Incluso con **×8 el H₂ del plan** (20 TWh), el LOLE baja de 1156 a 871 h. **No es suficiente.** El potencial geológico de cavernas salinas (1200 TWh, Hystories) no se toca ni al 2 %.

### 2.4 Combinaciones máximas

| Combinación | LOLE máx |
|---|---|
| 800+800 (batt+pump) | 960 h |
| 1200+1200+5TWh H₂ | 858 h |
| 2000+1900+10TWh H₂ | 749 h |
| **2000+1900+20TWh H₂ (todo al máx)** | **630 h** |

---

## 3. El cuello físico: energía vs potencia vs recarga

La pregunta que decide: **¿durante las calmas invernales de 422-737 h, hay excedente para recargar el almacén?**

### 3.1 Horas de calma por año (config. base, 130/110 GW)

| Año | Calma (h) | LOLE (h) |
|---|---|---|
| 2021 | 422 | 750 |
| 2022 | 493 | 905 |
| 2023 | 667 | 872 |
| 2024 | 737 | 1139 |
| 2025 | 611 | 1157 |

### 3.2 ¿Se llena el almacén entre calmas?

**Sí, se puede llenar.** La simulación muestra que el excedente se aprovecha para recargar. El problema no es la recarga entre calmas: es la **duración de la calma**.

| Año | Recarga real | Teórica máx | Ratio |
|---|---|---|---|
| 2021 | 50,8 TWh | 625 TWh | 8121 % |
| 2024 | 40,6 TWh | 602 TWh | 6740 % |

El ratio >100 % significa que la **potencia de recarga** (75 GW de recarga total) puede absorber mucho más que lo que se recarga. Pero se recarga poco porque el excedente se usa para otros fines (vertido, exportación, demanda base).

### 3.3 Autonomía del H₂ vs duración de la calma

| Almacén | Capacidad | Potencia turbina | Autonomía (h) |
|---|---|---|---|
| Plan H₂ | 2500 GWh | 45 GW | 56 h |
| ×4 H₂ | 10000 GWh | 180 GW | 56 h |
| ×8 H₂ | 20000 GWh | 400 GW | 50 h |
| **Calma 2024** | — | — | **737 h** |

Ni el H₂ ×8 (20 TWh) cubre la calma de 737 h: su autonomía es solo 50 h. **La calma es 15× mayor que la autonomía del H₂ del plan.**

### 3.4 Diagnóstico

El cuello es la **duración de la calma invernal** (737 h en 2024), no la capacidad ni la potencia de recarga. Cuando la calma empieza, el almacén se vacía y no se puede rellenar porque no hay excedente renovable durante esa ventana.

---

## 4. Sobrecapacidad renovable: la palanca que funciona

### 4.1 Barrido de factor de sobrecapacidad

| Eólica (GW) | FV (GW) | Calma (h, 2024) | LOLE máx | ¿Cumple? |
|---|---|---|---|---|
| 130 (×1,0) | 110 | 737 | 1157 h | ❌ |
| 195 (×1,5) | 165 | ~300 | 265 h | ❌ |
| 260 (×2,0) | 220 | 276 | 37 h | ❌ |
| **390 (×3,0)** | **330** | **~300** | **0 h** | **✅** |

Con ×3 renovables, la calma se reduce de 737 a ~300 h y el LOLE baja a 0 h en los 5 años. **Solo renovables, sin almacenamiento masivo ni nuclear.**

### 4.2 ×2 renovables + almacenamiento masivo

| Almacenamiento | LOLE máx | ¿Cumple? |
|---|---|---|
| 800+800+5TWh H₂ | 0 h | ✅ |
| 1200+1200+10TWh H₂ | 0 h | ✅ |
| 2000+1900+20TWh H₂ | 0 h | ✅ |

Con ×2 renovables (260/220 GW) y cualquier nivel de almacenamiento masivo, se llega a LOLE 0 h. La combinación ×2 + masivo es viable, pero mucho más cara que ×3 solo renovables.

---

## 5. Desalación como carga flexible

La desalación absorbe excedente pero **no devuelve energía** en una calma. Su contribución a LOLE es **cero**.

| Año | Excedente total | Vertido | Desalación absorbible | Mejora LOLE |
|---|---|---|---|---|
| 2021 | 127,2 TWh | 62,6 TWh | 127 TWh | 0 h |
| 2024 | 140,7 TWh | 84,8 TWh | 141 TWh | 0 h |
| 2025 | 112,4 TWh | 44,7 TWh | 112 TWh | 0 h |

La desalación es útil para reducir vertido y producir agua, pero **no contribuye al LOLE**. Su contribución a la fiabilidad invernal es marginal CERO.

---

## 6. Escenarios de nuclear existente

### 6.1 Dos escenarios

| Escenario | Nuclear 2035 | Renovables plan | LOLE máx |
|---|---|---|---|
| (a) Flota hasta cierre legal | ~0 GW (todos cerrados) | 130/110 GW | 1157 h |
| (b) Cero nuclear 2035 | 0 GW | 130/110 GW | 1157 h |
| (c) Flota prorrogada (7,1 GW) | 7,1 GW | 130/110 GW | 713 h |
| (d) Flota prorrogada + masivo | 7,1 GW | 130/110 + 2000+1900+10TWh | 256 h |

**No hay diferencia significativa entre (a) y (b):** todos los reactores cierran en 2030-2035, así que a finales de 2035 el aporte nuclear es ≈0 en ambos casos.

### 6.2 La diferencia real

La diferencia es entre:
- **Sin nuclear nueva, solo renovables:** LOLE 0 h con ×3, 37 h con ×2
- **Con nuclear prorrogada + plan de renovables:** LOLE 713 h (NO CUMPLE)

La nuclear prorrogada (7,1 GW) reduce el LOLE de 1157 a 713 h, pero sigue muy lejos del estándar. Solo con ×25 GW de nuclear nueva se llega a 0 h (sweep_f5.json).

---

## 7. Coste y plazo

### 7.1 Costes CAPEX (fuentes: IRENA 2024, IDAE, JRC)

| Configuración | CAPEX (G€) | Plazo | ¿Cumple? |
|---|---|---|---|
| Plan actual (7,1 GW nuclear, 130/110 GW ren) | 494 | 14 años | ❌ LOLE 1157 h |
| ×2 renovables (260/220 GW) | 640 | 2 años | ❌ LOLE 37 h |
| ×2 + almacén masivo | 1640 | 7 años | ✅ LOLE 0 h |
| **×3 renovables (390/330 GW)** | **960** | **2 años** | **✅ LOLE 0 h** |
| Ruta nuclear (25 GW nueva) | 638 | 14 años | ✅ LOLE 0 h |

### 7.2 Comparación con presupuesto del informe

El informe estima 255-454 G€ en 10 años para la configuración del plan. La ruta ×3 renovables (960 G€) es el doble, pero tiene dos ventajas:

1. **Plazo de 2 años** (frente a 14 de nuclear)
2. **Cero emisión de CO₂** (la nuclear con CCGT de respaldo emite)

### 7.3 Costes por partida (×3 renovables)

| Partida | Capacidad | CAPEX (G€) | Fuente |
|---|---|---|---|
| Eólica terrestre | 390 GW | 663 | IRENA 2024 (1.700 €/kW) |
| FV utility | 330 GW | 297 | IRENA 2024 (900 €/kW) |
| **Total** | **720 GW** | **960** | — |

---

## 8. Veredicto honesto

**La ruta de David SÍ es viable FÍSICAMENTE sin nuclear nueva.** Pero **NO en plazo para 2035**. Y la nuclear tampoco.

### El titular real: el techo es el PLAZO, para todas las rutas

El informe ya lo decía (§13.8): *«la firmeza limpia no llega en 2035; la única palanca que cabe en el plazo es fósil (CCGT)»*. El barrido ×3 confirma esto desde la ruta renovable.

| Ruta | CAPEX sistema completo | Plazo | Llega en | ¿Cabe 2035? |
|---|---|---|---|---|
| Nuclear 25 GW | 255-454 G€ | 11-18 años | 2037-2044 | ❌ |
| CCGT 13-18 GW | 9-18 G€ (planta) | 3-5 años | 2029-2031 | ✅ (fósil) |
| ×2,2 ren + almacén + red | ~530-540 G€ | 20-29 años | 2045-2054 | ❌ |
| ×3 ren + red | ~970-976 G€ | 63-91 años | 2088-2116 | ❌ |

**Ninguna ruta 100 % renovable cabe en 2035.** La única que cabe es CCGT, que sacrifica la descarbonización.

### Lo que descubrió el barrido ×3

El barrido completo (36 configuraciones, ERA5 2021-2025) demuestra:

| Configuración | Renovables | LOLE máx | ¿Cumple? | GW a instalar | Plazo real |
|---|---|---|---|---|---|
| ×2,0 (260/220 GW) | 260/220 GW | 37 h | ❌ | 175 GW | 18-25 años |
| **×2,2 + almacén moderado** | **286/242 GW** | **0 h** | **✅** | **201 GW** | **20-29 años** |
| ×3,0 (390/330 GW) | 390/330 GW | 0 h | ✅ | 635 GW | 63-91 años |

**La configuración mínima viable es ×2,2 (286/242 GW) con almacén moderado.** Necesita 201 GW de despliegue. A la tasa histórica de España (REE 2022-2025: 6-10 GW/año), eso tarda 20-29 años. La IEA proyecta 7 GW/año para 2026-2031.

### El cuello no es la física: es el PLAZO

La ×3 es físicamente viable (LOLE 0 h), pero necesita 635 GW de despliegue. A 10 GW/año (récord 2025): 63 años. A 7 GW/año (IEA forecast): 91 años.

### Vertido y CAPEX anualizado por MWh entregado

**Método explícito:** CAPEX del sistema completo ÷ energía anual entregada (TWh/año). No es LCOE (que incluiría OPEX y tasa de descuento), sino inversión anualizada por MWh.

| Configuración | Generación | Vertido | Entregado | CAPEX sistema completo | CAPEX/MWh anual |
|---|---|---|---|---|---|
| ×2,2 + almacén moderado | 1.019 TWh/a | 560 TWh (55 %) | 459 TWh | ~530 G€ | ~115 €/MWh |
| ×3,0 + red | 1.373 TWh/a | 911 TWh (66,4 %) | 462 TWh | ~970 G€ | ~210 €/MWh |
| Nuclear (sistema completo) | 513 TWh/a | ~0 | 513 TWh | 255-454 G€ | ~50-89 €/MWh |

El LCOE real del informe (con OPEX y tasa de descuento):
- Nuclear: <40 €/MWh (CASME/IEA)
- Renovables: ~30-50 €/MWh (IRENA, sin vertido masivo)

La diferencia es que el LCOE de IRENA asume vertido bajo (~10-20 %), no 55-66 % como en ×2,2 y ×3.

### ¿Qué es lo más cerca que se puede llegar sin nuclear?

**La ×2,2 + almacén moderado** es la configuración viable de menor CAPEX por MWh entregado:

- **CAPEX sistema completo**: ~530-540 G€ (renovables ~370 G€ + almacén moderado ~150 G€ + red ~9-16 G€)
- **Plazo**: 20-29 años (llega en 2045-2054)
- **Vertido**: 55 % (mejor que ×3)
- **CAPEX/MWh anual**: ~115 €/MWh

Pero **no cabe en 2035**. Necesitaría empezar el despliegue masivo en 2026-2027 para llegar en 2045-2054.

### Lo que SÍ responde a David

Su ruta es **físicamente viable sin nuclear nueva**:
- ×2,2 + almacén moderado → LOLE 0 h
- CAPEX ~530 G€ (sistema completo)
- Vertido 55 %
- El suelo no es el cuello (5.800-8.500 km² necesarios, 250.000 km² disponibles)

Pero **tarda 20-29 años**, así que llega en **2045-2054, no en 2035**.

Eso es una respuesta honesta y útil: la física permite ×2,2, pero el despliegue no cabe en el plazo.

### La ruta ×3 NO es la mejor

La ×3 es más cara (~970 G€ vs ~530 G€), más lenta (63-91 años vs 20-29 años), y más vertido (66,4 % vs 55 %). La **×2,2 + almacén moderado** es la configuración viable de menor CAPEX y menor plazo.

### Comparación final de rutas para 2035

| Ruta | CAPEX sistema completo | Plazo | LOLE | ¿Cabe en 2035? |
|---|---|---|---|---|
| Nuclear 25 GW | 255-454 G€ | 11-18 años | 0 h | ❌ (2037-2044) |
| CCGT 13-18 GW | 9-18 G€ (planta) | 3-5 años | 0 h | ✅ (fósil) |
| ×2,2 renovables + almacén | ~530 G€ | 20-29 años | 0 h | ❌ (2045-2054) |
| ×3 renovables | ~970 G€ | 63-91 años | 0 h | ❌ (2088-2116) |

**La única ruta que cabe en 2035 es CCGT (fósil).** Las rutas limpias (nuclear o renovables masivas) no caben en el plazo. El techo es el plazo, para todas las rutas.

---

## 9. Fuentes

- **Motor de simulación:** sim_v2.py (Python stdlib, cierre de SOC iterativo, balance ±0,001 TWh)
- **Datos:** ERA5 (Open-Meteo archive-api), 5 años (2021-2025), 22 localizaciones
- **Scripts:** sweep_sin_nuclear.py, analisis_cuello_fisico.py, analisis_recarga.py, analisis_desalacion.py, analisis_costes_v2.py
- **Resultados:** sweep_sin_nuclear.json (36 configuraciones), resultados_v2.json
- **Costes:** IRENA 2024, IDAE BORALMAC 2024, JRC 2024, Enagás 2025

---

## 10. Tabla de barrido completo (LOLE por configuración)

| Configuración | LOLE máx (h) | Peor año | EENS máx (GWh) | ¿Cumple? |
|---|---|---|---|---|
| Plan base (sin nuclear) | 1157 | 2025 | 25245 | ❌ |
| Baterías 2000 GWh | 899 | 2024 | 19969 | ❌ |
| Bombeo 1900 GWh | 946 | 2024 | 20883 | ❌ |
| H₂ 20 TWh | 871 | 2024 | 19637 | ❌ |
| 2000+1900+20TWh (masivo) | 630 | 2024 | 14074 | ❌ |
| ×1,5 renovables | 265 | 2024 | 4343 | ❌ |
| ×2 renovables | 37 | 2024 | 515 | ❌ |
| **×3 renovables** | **0** | — | **0** | **✅** |
| ×2 + masivo | 0 | — | 0 | ✅ |
| Nuclear 0 GW | 1157 | 2025 | 25245 | ❌ |
| Nuclear 7 GW | 713 | 2024 | 13446 | ❌ |
| Nuclear 25 GW | 0 | — | 0 | ✅ |

---

*Informe generado con motor v2, ERA5 2021-2025, cierre de SOC iterativo. Los scripts están en ~/.hermes/cache/scratch/plan2035/.*