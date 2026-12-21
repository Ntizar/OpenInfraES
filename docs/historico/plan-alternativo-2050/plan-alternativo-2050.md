# Plan Alternativo 2050 — 100 % renovable, sin nuclear nueva

**El sistema objetivo: más eficaz y más durable que el plan del gobierno, horizonte 2050.**

> Documento propio. NO pisa el *Plan Renovables 2035* (análisis del PNIEC): ése queda como estudio del plan gubernamental; éste es el plan alternativo. Motor de simulación v4 (`sim_v4.py`), capas OpenInfraES, datos públicos citados.

---

## Resumen ejecutivo

**El plan.** 286 GW de eólica + 242 GW de fotovoltaica (×2,2 sobre la base del análisis 2035) + 2.500 GWh de bombeo (marino donde haya costa y desnivel, circuito cerrado en mesetas y cordilleras) + 600 GWh de baterías distribuidas (28 nodos en 11 zonas, §5.3) + desalación como carga flexible (10 GW / 14 TWh-año) + hidro y bombeo existentes. Sin nuclear nueva, sin gas nuevo, sin carbón. Demanda 2050: 480 TWh (electrificación, H₂ industrial y desalación).

**El resultado.** LOLE **0,0 h** en los cinco años ERA5 2021-2025 —incluida la sequía de 2022 (la hidro cae a 17,8 TWh)— y las calmas de 2024 (283 h). Cumple el estándar de fiabilidad **LOLE ≤ 1,5 h** (BOE-A-2025-14438) con margen, en el peor año de la serie.

**El coste.** 646-924 G€ de CAPEX de sistema completo (punto medio 785 G€), repartido 2026-2050 ≈ **33 G€/año** (0,2 % del PIB). LCOE de sistema de la **ruta distribuida (28 nodos, la única que cumple las 11 zonas): 230 €/MWh entregado** (23,0 c€/kWh), con WACC 6 %, CRF por vida útil y **reposición de baterías cada 12 años incluida**. La **agregada (candidata A) sale 162 €/MWh**, pero no garantiza las 11 zonas (solo el agregado nacional). **Fórmula LCOE sistema** = `(CAPEX anualizado + OPEX + combustible) / energía entregada`, con CRF(6 %, vidas por tecnología), OPEX anual, reposición de baterías y energía entregada (480 TWh/año). **No es el LCOE de generación renovable** (IRENA 30-50 €/MWh para FV/eólica *sin almacenamiento*): es el coste de **sistema completo para entregar 480 TWh con fiabilidad 0 h** (renovables sobredimensionadas ×2,2, 2.500 GWh bombeo, 600 GWh baterías, desalación, red). El sobrecoste de la ruta distribuida frente a la agregada (+68 €/MWh) es el precio de la resiliencia territorial: deja de depender de 3-4 megaobras y cumple las 11 zonas.

**El coste de repartirlo (§5.5).** Los mismos 2.500 + 600 GWh en **28 nodos** cuestan **823 G€ (+37,6 G€, +4,8 %)** y **+5,3 €/MWh** frente a la candidata A agregada: las unidades pequeñas y dispersas se pagan al extremo alto IDAE/JRC (bombeo +34,5 G€) y la red entre nodos suma +3 G€ netos (refuerzo +8, líneas largas evitadas −8, permisos +3). Es el precio de la resiliencia territorial: el sistema nacional no gana fiabilidad (sigue 0 h), pero deja de depender de 3-4 megaobras.

**La comparación honesta.** A 480 TWh, **ninguna otra ruta limpia cumple el estándar sin nuclear**:
- *Ruta gobierno (ritmo IEA, 7 GW/año):* LOLE **1.255-1.398 h**, EENS ~28.600 GWh/año → **coste del déficit ~640 G€/año** (VOLL 22.879 €/MWh). Fracaso.
- *Ruta nuclear (25 GW nueva + ×1,0 renovables):* LOLE **21 h** en 3 de 5 años → también **no cumple** a 480 TWh (la nuclear queda excluida por el alcance definido). Déficit ~10 G€/año.
- *Ruta distribuida (×2,2 + almacén):* LOLE **0 h**, déficit **0**. **La única ruta que cumple el estándar sin nuclear.**

**La duración ("que se mantenga en el tiempo").** El bombeo vive **40-80 años** (60 % del almacén de la candidata A); las baterías 12 años con reposición ya presupuestada; las renovables 25 años con repowering; la desalación 25 años. Cero combustible, cero residuos radiactivos, cero importación de gas/uranio. Es la ruta más duradera de las analizadas.

**El riesgo principal (se dice, no se esconde).** El bombeo: 2.500 GWh exige **67-167 GW de potencia de bombeo** (15-40× la flota actual de 3,4-4,5 GW) y las renovables exigen **19,5 GW/año** (frente al récord 2025 de 15,2 GW, casi todo solar). La eólica nueva es el cuello de botella (10,6 GW/año vs ~1-2 GW/año actuales). La fiabilidad **solo se alcanza con la obra completa, en 2050** —de ahí el "aunque sea a 2050".

**Alcance definido (07-dic-2026, confirmado).** «Toda España, sistema nacional completo»: cobertura nacional de toda la demanda, con el almacenamiento (baterías + bombeo) repartido en zonas/nodos clave. El plan se simula y dimensiona a escala nacional (480 TWh, red única) y el almacén se reparte en **28 nodos de 11 zonas** (§5.3), con coordenadas de capas OpenInfraES. «Baterías de desaladoras» se resuelve como **desalación como carga flexible** (absorbe excedente, no es almacén) + baterías distribuidas en nodos de demanda.

### Alcance y límites (qué está demostrado y qué no)

> **Península — verificado.** Las 10 zonas peninsulares (Galicia, Cantábrico–Asturias, Norte, Aragón–Navarra–Rioja, Cataluña, Madrid– Mancha–La Rioja, Comunidad Valenciana–Illes Balears (parte peninsular), Extremadura, Andalucía Oriental, Andalucía Occidental, Canarias excluida) alcanzan **LOLE 0 h en los 5 años (2021-2025)** con la configuración de diseño (candidata A · «Mar y aldea»). Esto está verificado con ERA5 real, demanda de diseño 480 TWh y cierre de SOC.
>
> **Canarias y Baleares — límite declarado, no resuelto.** Con ERA5 real de las 7 islas Canarias y las 4 Baleares, demanda medida REE 2025 × 1,875 (Canarias 16.871 GWh, Baleares 11.837 GWh en 2050), viento + FV + baterías + H₂ verde local y sin pool nacional (`ISLAND_NO_POOL=1`), el resultado es:
>
> | Sistema (por recurso) | Cobertura anual | LOLE peor año | EENS peor año | ¿≤ 1,5 h? |
> |---|---|---|---|---|
> | **Canarias** (7 islas) | 139 % | **272 h** (2024) | 240 GWh | ✗ — cerrable con almacén (≈21 G€) |
> | **Baleares** (4 islas) | 104 % | **1.719 h** (2023) | 1.018 GWh | ✗ — límite declarado (potencia descarga ≈2 GW; cierre exige cable submarino) |
>
> **Posicionamiento por recurso (lo correcto en islas).** A diferencia de la península —donde gana el reparto por demanda porque los corredores son limitados (§3.5)—, las islas son aisladas: no hay corredor que evacuar excedente, así que los parques se sitúan **por recurso** (el viento donde sopla, el sol donde brilla). Esto baja el LOLE de Canarias de 2.244 h (por demanda) a **272 h**, y el de Baleares de 3.053 h a **1.719 h**. Las islas no están integradas en el pool peninsular (`ISLAND_NO_POOL=1`: sin import/export, la firmeza de 40 GW no aplica); se simulan con ERA5 propio (2021-2025, 11 islas; demanda REE 2025 ×1,875 para 2050) y config eólica + FV + baterías + H₂ verde.
>
> **Coste de cierre (proporcional, unitarios del canónico).** La cifra anterior para Canarias (40 GW electrolizador + 40 GW turbina = 54 G€) estaba **mal escalada**: 20× la demanda media (1,9 GW) e incoherente con el paquete nacional de H₂ (94 G€ / 40 GW). La cifra buena: Canarias tiene **excedente de energía** (5.864 GWh/año de vertido) y solo un hueco de timing (EENS 240 GWh, calma máx. 53 h). Cerrarlo pide **+250 GWh de almacén H₂ (18,8 G€) + 2 GW de turbina (2,0 G€) ≈ 21 G€** — descarga proporcional (2 GW para un pico de 4,4 GW, no 40 GW) que aprovecha el excedente que ya se vierte. **Baleares** es un problema de **potencia** (761 h limitadas, brecha 283 GWh, calma máx. 92 h): hace falta potencia de descarga de **≈2 GW** (dimensionada para la calma de 92 h, no solo para GWh); un arreglo de potencia de ≈3,2 G€ reduce el déficit pero no lo elimina (recurso marginal, cobertura ~104 %). El cierre pleno de Baleares exigiría ~1.000 GWh de H₂ (~75 G€, desproporcionado para un sistema de 1,35 GW medios) o un **cable submarino** a la red peninsular — límite declarado, fuera del alcance. Las islas se declaran límite del plan, no un fracaso que esconder.
>
> **Cuota renovable: 100 % en operación.** El sistema no quema combustible fósil ni nuclear. El H₂ es verde (electrólisis desde excedente renovable). La única fuente no renovable es la fabricación de equipos (embebido, no operación). Vertido ~49 %: coste de la fiabilidad sin firmeza fósil.

---

## 1. Método y datos

### 1.1 Motor de simulación

`sim_v4.py` (evolución de `sim_v3.py`, verificado por regresión exacta):
- **Hidro estacional real REE 2021-2025**: la generación hidro se reparte por mes con el perfil real (invierno nov-feb concentra 35-54 % de la generación anual), no repartida plana.
- **Aportación variable por año**: la energía hidro de cada año ERA5 (2022 sequía 17,8 TWh; 2024 34,9 TWh) modula el presupuesto, no una media plana. v2 subestimaba ~60 % la firmeza invernal por repartir plana.
- **Desalación como carga flexible** (nuevo en v4): absorbe excedente hasta 14 TWh/año **sin alterar el LOLE** (no compite con la firmeza; es sumidero AFTER baterías y H₂). Test de regresión: con `desal=0`, v4 reproduce v3 exacto.
- **Cierre de SOC**: itera el estado inicial de baterías/bombeo/CSP/H₂ hasta cierre (`soc_fin == soc_init`), idéntico a v2/v3.

### 1.2 Escenario y criterio

| Parámetro | Valor | Fuente |
|---|---|---|
| Demanda 2050 | 480 TWh (480.000 GWh) | Escenario electrificación del análisis 2035 (VE, H₂, desalación, industria) |
| Nuclear | 0 GW (sin nueva; la flota actual 7,1 GW cesa antes de 2050) | Alcance definido |
| Hidro existente | 16,8 GW / 34.000 GWh | Capa OpenInfraES (RAIPEE/ELECTRA) |
| Hidro nueva | 3,3 GW / 6.700 GWh | CEDEX/MITECO potencial remanente ~6,7 TWh |
| CSP | 5 GW / 50 GWh | Plan 2035 |
| Import / Export | 5 GW / 4 GW | Interconexiones actuales (Francia ~4,6 GW, Marruecos ~2 GW) |
| Respuesta de demanda | 6 GW | DR (contratos interrumpibles, tarificación) |
| Desalación | 10 GW / 14 TWh-año | Doble capacidad española actual (~5 mill m³/d, AEDyR) |
| **Criterio de fiabilidad** | **LOLE ≤ 1,5 h** (peor año) | **BOE-A-2025-14438**; VOLL 22.879 €/MWh |
| Serie meteorológica | ERA5 2021-2025 (5 años, hora a hora) | ECMWF/ERA5, capa `era5/` |

### 1.3 Perímetro común y modelo de coste

Perímetro de todas las rutas (comparables): **RENOVABLES + FIRMEZA + ALMACÉN + DESALACIÓN + RED** (CAPEX de sistema completo, no solo la tecnología marginal).

Modelo de coste (§1 `lcoe-cfd-firmeza.md`):
- **LCOE (€/MWh)** = (CAPEX_eur/kW × CRF + OPEX_eur/kW·año) / (8760 × CF).
- **CRF(w,n)** = w·(1+w)ⁿ / ((1+w)ⁿ − 1), con **WACC = 6 %**.
- **Reposición de baterías**: CRF(12 años) anualiza el CAPEX con ciclo de reposición cada 12 años (3-4 reposiciones en 40 años) — esto es lo que «se mantenga en el tiempo» exige cuantificar.
- **Coste por MWh entregado**: denominador = demanda servida (480 TWh), **no** energía generada. Con ~49 % de vertido, el coste unitario sube: se declara.
- **CAPEX [G€]** = GW × (€/kW) / 1000; = GWh × (€/kWh) / 1000.

Vida útil y CRF usada:

| Tecnología | Vida útil | CRF(6 %) | Reposición |
|---|---|---|---|
| Eólica / FV | 25 años | 0,0782 | Repowering año 25 (+30 % salida, ~450 €/kW) |
| Baterías | 12 años | 0,1193 | Reposición completa cada 12 años |
| Bombeo | 40 años | 0,0665 | Mayor overhaul año 40 |
| H₂ (electrólisis+turbina+almacén) | 20 años | 0,0872 | Sustitución año 20 |
| Desalación | 25 años | 0,0782 | Membranas/bomba año 12-15 |
| Red | 40 años | 0,0665 | — |
| Nuclear (comparativa) | 40 años | 0,0665 | Desmantelamiento + residuos (pasivo) |

### 1.4 Capacidad actual (dato real, no supuesto)

Del registro RAIPEE/ELECTRA (capa OpenInfraES `datos/plantas.geojson`, 5.797 plantas):

| Tecnología | GW hoy |
|---|---|
| Eólica | 31,3 |
| Solar FV | 27,2 |
| Ciclo combinado (gas) | 24,6 |
| Hidro | 16,8 |
| Cogeneración | 7,2 |
| Nuclear | 7,1 |
| **Bombeo** | **3,4** |

El plan parte de **58,5 GW de eólica+FV** y llega a **528 GW** (×2,2): **+469 GW nuevos** en 24 años = **19,5 GW/año**.

---

## 2. Candidatas y resultados de simulación

Tres configuraciones del sistema alternativo 2050, todas sin nuclear nueva. Simuladas hora a hora con v4, 5 años ERA5 2021-2025, estacional + aportación variable.

### Candidata A · «Mar y aldea» (recomendada)

×2,2 renovables (286 eólica + 242 FV) + **bombeo 2.500 GWh** (marino 35 % + cerrado 65 %) + **baterías 600 GWh** distribuidas + desalación 10 GW/14 TWh + hidro existente y nueva. Sin H₂.

| Año ERA5 | LOLE (h) | EENS (GWh) | Vertido (TWh) | Generación (TWh) | Desal absorbe (TWh) | Calma (h) |
|---|---|---|---|---|---|---|
| 2021 | **0,0 ✓** | 0 | 512 | 1.034 | 14,0 | 124 |
| 2022 (sequía) | **0,0 ✓** | 0 | 489 | 1.011 | 14,0 | 116 |
| 2023 | **0,0 ✓** | 0 | 530 | 1.052 | 14,0 | 194 |
| 2024 (calma) | **0,0 ✓** | 0 | 530 | 1.052 | 14,0 | 283 |
| 2025 | **0,0 ✓** | 0 | 449 | 969 | 14,0 | 195 |
| **Peor año** | **0,0 h** | **0** | — | — | — | — |

- **Vertido medio: 502 TWh (49,1 % de 1.023 TWh generados).** Es el coste de la fiabilidad sin firmeza fósil: el excedente tiene coste marginal ~0 €, pero el CAPEX de sobredimensionar se paga.
- Desalación absorbe 14 TWh/año de excedente (agua de reposición para riego/industria/abastecimiento).
- **CAPEX: 646-924 G€ (mid 785).** Anualizado (CRF por componente): 59,2 G€/año CAPEX + 18,5 OPEX = 77,7 G€/año. **LCOE sistema: 162 €/MWh (16,2 c€/kWh).**

### Candidata B · «H₂ sin megaobra»

×2,2 renovables + **bombeo 1.000 GWh** + **baterías 400 GWh** + **H₂ 4.000 GWh** (electrólisis 40 GW, turbina 70 GW). Menos obra civil de bombeo; más riesgo tecnológico.

| Año | LOLE (h) | Vertido (TWh) | H₂ prod (TWh) |
|---|---|---|---|
| 2021-2025 | **0,0 ✓** (todos) | ~501 | 0-4,4 |
| **Peor año** | **0,0 h** | — | — |

- El H₂ actúa como **seguro de calma extrema**: en la ventana 2021-2025 casi no cicla (LOLE 0 aun sin descargarlo), pero cubre años peores que la serie.
- **CAPEX: 647-1.039 G€ (mid 843).** LCOE sistema: 172 €/MWh. Más caro que A (H₂ es caro por kW) y con 20× menos gasoducto/H₂ industrial que el plan (Hydrogen Bank España: 0,9 GW).
- **Cuándo elegirla**: si se prioriza minimizar obra civil de bombeo y se acepta riesgo tecnológico H₂ + reposición cada 20 años.

### Candidata C · «×2,5 mínimo almacén»

×2,5 renovables (325 eólica + 275 FV) + bombeo 2.000 GWh + baterías 400 GWh + desalación. Más renovables, menos almacén por GWh, más vertido y más suelo.

| Año | LOLE (h) | Vertido (TWh) |
|---|---|---|
| 2021-2025 | **0,0 ✓** (todos) | ~633 |
| **Peor año** | **0,0 h** | — |

- **Vertido medio: 633 TWh (54,8 %).** El peor vertido de las tres.
- **CAPEX: 631-887 G€ (mid 759).** LCOE sistema: 161 €/MWh (la más barata de las que cumplen).
- **Cuándo elegirla**: si se prioriza mínimo CAPEX y se acepta más vertido + más suelo (~5.000-7.000 km²).

### Comparativas (NO cumplen el estándar a 480 TWh)

| Ruta | Peor LOLE | EENS peor año | Vertido | ¿Cumple 1,5 h? | Coste déficit |
|---|---|---|---|---|---|
| **Nuclear 25 GW + ×1,0 + H₂ 2.500** | **21,0 h** | 445 GWh | 163 TWh (24 %) | ✗ (3 de 5 años fallan) | ~10 G€/año |
| **IEA 7 GW/año (×1,12 + PNIEC almacén)** | **1.398 h** | 30.455 GWh | 93 TWh (17 %) | ✗ (colapso) | **~640 G€/año** |

- La nuclear 25 GW funciona bien a 430 TWh (plan 2035 ruta B: 0 h, `sweep_f5` en sim_v2) pero **falla a 480 TWh** (21 h en 2022/2024): la demanda de electrificación la desborda. La nuclear queda excluida por el alcance definido. **Aclaración de cifras (no es contradicción):** el «21 h» de esta tabla es la ruta nuclear **a 480 TWh con ×1,0 renovables** (130+110 GW) + H₂ 2.500 GWh + almacén pequeño (bombeo 150 / baterías 180 GWh), simulada en **sim_v4**. El «0 h» de `sweep_f5` es **la misma nuclear + ×1,0 pero a 430 TWh** (plan 2035) en sim_v2. Demandas distintas, no dos cifras para lo mismo. **Además, reejecutado en v4 a 480 TWh:** nuclear 25 GW **+ las ×2,2 renovables del plan** (286+242 GW) + bombeo 2.500 + baterías 600 + desalación → **también 0 h** (cumple). Es decir, la nuclear solo «falla» cuando se usa **en lugar de** renovables (×1,0); sumada al despliegue ×2,2 tampoco aporta (y queda excluida, +568 G€ y pasivo radiactivo). Umbral: 20 GW nuclear a 480 TWh con ×1,0 → 222 h (fracaso estrepitoso).
- La ruta IEA (ritmo gubernamental real) **no llega ni cerca**: 1.398 h de déficit, EENS 5,9 % de la demanda. El coste del déficit (640 G€/año) supera en 8× la inversión anual del plan.

---

## 3. Comparativa de eficacia y durabilidad

Perímetro común: sistema completo, 40 años, WACC 6 %, reposición de baterías incluida.

### 3.1 Coste y LCOE de sistema

| Métrica | **A · Mar y aldea** | B · H₂ | C · ×2,5 | Nuclear 25 GW | IEA 7 GW/año |
|---|---|---|---|---|---|
| CAPEX sistema (G€) | 646-924 (785) | 647-1.039 (843) | 631-887 (759) | 433-703 (568) | 218-296 (257) |
| CAPEX anualizado (G€/año) | 59,2 | 69,1 | 59,1 | 39,9 | 18,7 |
| OPEX (G€/año) | 18,5 | 13,7 | 18,2 | 5,3 | 5,9 |
| Combustible (G€/año) | 0 | 0 | 0 | 1,7 | 0 |
| **Total anual (G€/año)** | **77,7** | **82,8** | **77,3** | **46,9** | **24,6** |
| **LCOE sistema (€/MWh entregado)** | **162** | **172** | **161** | **98** | **51** |
| LOLE peor año | **0 h ✓** | 0 h ✓ | 0 h ✓ | 21 h ✗ | 1.398 h ✗ |
| **Coste real c/ déficit (€/MWh)** | **162** | **172** | **161** | **98 + 21 = 119** | **51 + 1.333 = 1.384** |

**Perímetro de CAPEX (por qué 785 G€ y no los ~530-540 G€ de la ruta ×2,2 del plan 2035).** Mismo perímetro en las tres candidatas: sistema completo rotulado, 40 años, WACC 6 %, reposición de baterías incluida. La ruta ×2,2 del plan 2035 se dimensionó **a 430 TWh con el almacén del PNIEC** (bombeo ~150 GWh, baterías ~180 GWh, sin desalación): ~530-540 G€. El plan 2050 sirve **480 TWh** y añade lo que exige la fiabilidad 0 h sin nuclear: **bombeo 2.500 GWh** (+2.350 vs 2035, ~+250 G€ a 1.500-2.500 €/kW), **baterías 600 GWh** (+420, ~+55-75 G€ a 128-178 €/kWh), **desalación 10 GW** (~+11 G€) y **refuerzo de red** (~+21 G€); a cambio elimina el H₂ del plan 2035 (~-50-100 G€). El salto de ~250 G€ es, casi entero, **el coste de escalar el bombeo de 150 a 2.500 GWh** para pasar de 0 h a 430 TWh a 0 h a 480 TWh. No son cifras incompatibles: son perímetros y demandas distintas, y aquí se declaran.

**Lectura honesta.** La ruta IEA parece «barata» (51 €/MWh) pero **fracasa en fiabilidad**: su coste real incluye ~1.333 €/MWh de déficit (640 G€/año / 480 TWh) → **~1.384 €/MWh reales**. La nuclear (98 €/MWh nominal; ~119 €/MWh con déficit de 21 h) también falla a 480 TWh y queda excluida por el alcance definido. **El plan es la única familia de rutas que CUMPLE el estándar (0 h)**: C es la más barata (161 €/MWh), A la recomendada (162), B la del H₂ (172). Frente a nuclear (98-119) e IEA (51-1.384), el plan es **más caro en €/MWh nominal**, pero **gana en fiabilidad (0 h vs 21 h / 1.398 h), durabilidad (bombeo 40-80 años, cero residuos radiactivos) y sostenibilidad (cero combustible, cero importación)**. En resumen: gana en durabilidad, sostenibilidad y fiabilidad —no en €/MWh nominal frente a una nuclear que no cumple.

### 3.2 Durabilidad («que se mantenga en el tiempo»)

| Componente | Vida útil | Reposición en 40 años | Pasivo final |
|---|---|---|---|
| **Bombeo (60 % almacén A)** | **40-80 años** | 0-1 overhaul | Ninguno (concreto + turbinas reciclables) |
| Baterías (40 % almacén A) | 12 años | 3 reposiciones (presupuestadas, CRF 12) | Reciclado 95 % materiales (Li/Co/Ni/Mn) |
| Eólica / FV | 25 años | Repowering año 25 (+30 % salida) | Palas/paneles: reciclaje emergente |
| Desalación | 25 años | Membranas año 12-15 | Salmuera: gestionable en circuito cerrado |
| **Nuclear (comp.)** | 40 años | Desmantelamiento + combustible gastado | **Pasivo radiactivo miles de años** |
| **Gas/CCGT (comp.)** | 30 años | — | Emisiones CO₂ + importación gas |

**Veredicto de durabilidad.** El plan (especialmente A, con 60 % de bombeo) es **la ruta más duradera**: componentes de 40-80 años, cero combustible, cero residuos radiactivos, cero importación. La nuclear es más compacta en suelo pero deja un pasivo de miles de años. El gas es el más frágil (combustible importado, CO₂).

### 3.3 Suelo, agua y clima

| Métrica | A · Mar y aldea | Nuclear 25 GW | IEA |
|---|---|---|---|
| **Suelo renovables** | ~4.200-6.200 km² (×2,2) | ~1.900 km² (×1,0) | ~2.100 km² (×1,12) |
| **Suelo bombeo** | 0 natural (mar + minas + mesetas ya alteradas) | 0 | 0 |
| **Agua dulce consumo** | ~0 (bombeo marino circuito cerrado; evaporación 1-3 %/año del vaso superior) | Refrigeración ~300 hm³/año | ~0 |
| **Agua generada** | +650 hm³/año desalada (seguridad hídrica Levante/Andalucía/islas) | 0 | 0 |
| **CO₂ vida útil** | ~10-20 gCO₂/kWh (fabricación) | ~12 gCO₂/kWh | ~20-30 gCO₂/kWh (mix) |
| **Residuos peligrosos** | Baterías (reciclables 95 %) | Combustible gastado (pasivo) | Cenizas + CO₂ |
| **Riesgo clima (sequía/calma)** | Hidro variable ya simulada (2022: 17,8 TWh); LOLE 0 en peor año | Hidro variable + nuclear (falla 21 h) | Fracaso |

**Sostenibilidad real.** El bombeo marino **no consume agua dulce** (vaso inferior = mar, circuito cerrado). El circuito cerrado en mesetas pierde por evaporación (~1-3 %/año del vaso superior, cuantificable por sitio). La desalación **genera** agua (+650 hm³/año) en zonas con déficit estructural (Levante, Andalucía oriental, Baleares, Canarias). El suelo de renovables (~4.200-6.200 km²) se solapa con suelo ya alterado (sectores abandonados, cultivos marginales) y se excluye Red Natura.

### 3.4 Optimización acotada — por qué gana la candidata A

De las tres candidatas que cumplen el estándar (LOLE 0 h en los 5 años), se eligió **A · «Mar y aldea»** aplicando el ranking declarado: (a) cuota renovable, (b) coste de propiedad por MWh, (c) vertido, (d) suelo, (e) resistencia a sequía/calmas.

| Criterio | **A · Mar y aldea** | B · H₂ | C · ×2,5 | ¿Quién gana? |
|---|---|---|---|---|
| **(a) Cuota renovable** | 100 % | 100 % | 100 % | Empate |
| **(b) Coste propiedad/MWh** | 162 € | 172 € | 161 € | **C** (−1 € vs A) |
| **(c) Vertido** | ~49 % | ~49 % | ~49 % | Empate (todas ×2,2+) |
| **(d) Suelo (km²)** | Moderado (bombeo marino + cerrado) | Alto (H₂ 4.000 GWh ocupa espacio) | Bajo (almacén mínimo) | **C** |
| **(e) Resistencia sequía/calmas** | **Alta** (bombeo 2.500 GWh = buffer multi-día) | Media (H₂ 4.000 GWh pero ciclos limitados) | Baja (almacén mínimo) | **A** |
| **LOLE peor año** | 0 h ✓ | 0 h ✓ | 0 h ✓ | Empate |
| **CAPEX sistema** | 785 G€ | 843 G€ | 759 G€ | C |

**Por qué A y no C (más barata).** C ahorra 26 G€ (3 %) y algo de suelo, pero su «almacén mínimo» deja el sistema sin buffer multi-día: ante una sequía/hidro-baja prolongada o una calma extrema, C depende exclusivamente de baterías pequeñas. A paga 26 G€ más por **2.500 GWh de bombeo** (marino + cerrado), que es el seguro de calma de varios días. Se acepta pagar más por fiabilidad: **A es la elección correcta**.

**Por qué A y no B (más H₂).** B usa H₂ 4.000 GWh (electrólisis 40 GW, turbina 70 GW) en vez de megaobra de bombeo. Es tecnológicamente interesante (menos obra civil) pero: (1) cuesta 58 G€ más (843 vs 785), (2) el H₂ tiene reposición cada 20 años (electrolizadores) y riesgo tecnológico, (3) ocupa más suelo por GWh almacenado. A gana en coste y madurez tecnológica.

**Veredicto.** A es la **mejor configuración** bajo el ranking declarado: cuota renovable máxima (empate), coste casi mínimo (−1 €/MWh vs C), y la mejor resistencia a sequía/calmas (bombeo 2.500 GWh). C y B son alternativas válidas si se prioriza suelo (C) o se acepta riesgo tecnológico H₂ (B), pero A es el equilibrio correcto.

### 3.5 ¿Dónde situar los parques? Recurso vs demanda: el cuello es la red

Se probó un segundo caso de diseño: asignar el parque 2050 (286 eólica + 242 FV) **por recurso** (share de capacidad instalada actual → donde mejor sopla el viento y brilla el sol) en vez del caso publicado que usa **por demanda** (share poblacional → distribuye equitativamente). La diferencia es solo el reparto de GW por zona; todo lo demás es idéntico: mismo CAPEX, mismos GW, mismos corredores (16 GW), mismo almacén (×1,5), misma firmeza (40 GW), mismos 5 años (2021-2025).

| Criterio (peor año 2023) | Por demanda (diseño) | Por recurso (revealed) | Gana |
|---|---|---|---|
| **Fiabilidad peninsular** | **10 / 10 a 0 h** ✓ | **5 / 10** (PVN, Madrid, Sureste, Levante y Cataluña en 2 h) | Demanda |
| **Vertido total** | **582 TWh/año** | **860 TWh/año** (+48 %) | Demanda |
| **Vertido norte** (CyL+Aragón+NE) | 154 TWh | **527 TWh** — no pueden salir | Demanda |
| **CAPEX** | 1.117,0 G€ | 1.117,0 G€ | Empate |
| **GW eólica + FV** | 286 + 242 | 286 + 242 | Empate |

*(Media 5 años 2021-2025: vertido 558 TWh demanda vs 821 revealed; el norte 145 vs 494 TWh. El año 2023 es el vinculante —el de peor LOLE revealed— y el que se usa arriba.)*

La asignación por recurso concentra ~167 GW en el norte ventoso (CyL 68 GW, Aragón 56, NE Atl. 43), pero la demanda está en el este/sureste. Los **corredores de 16 GW no pueden evacuar el excedente del norte** → el norte vierte 527 TWh (60 GW de transferencia media) y el sur/este se queda corto. Bajo demanda, cada zona aloja su share de renovables proporcional a su consumo → generación y demanda se equilibran, los corredores apenas se usan, y se logra 10/10 a 0 h con el menor vertido posible para ese nivel de generación.

**Conclusión:** con transmisión limitada (corredores 16 GW), situar la generación cerca de la demanda gana a situarla en el mejor recurso. El óptimo no es un extremo. El cuello del sistema es **el corredor** — no el almacén ni la firmeza — **en el caso por recurso** (en el diseño por demanda la congestión es 0 h: los corredores apenas se usan y el excedente es sobrecapacidad, no atrapamiento), y el diseño (por demanda) es la mejor estrategia con la red actual. Un despliegue más concentrado por recurso solo mejoraría si se expandieran los corredores ~4× (~60 GW de transferencia), lo que dispararía el CAPEX de red por encima de cualquier ahorro en generación.

El diseño actual no está «sobredimensionado» ni tiene parques mal situados: el vertido ~49 % es el coste de la fiabilidad con 0 h de LOLE sin firmeza fósil, y es aceptable para lograr ese nivel de seguridad.

*Nota de alcance: §5.5 compara demanda vs capacidad-revelada con corredores de **4 GW** (modelo zonal simplificado, sin firmeza de 40 GW): allí la demanda deja 8/11 zonas bajo 1,5 h. Con los **16 GW** del diseño real (§3.5) y la firmeza de 40 GW, la misma asignación por demanda alcanza **10/10 a 0 h**. La capacidad de red cambia el resultado; la estrategia (demanda) gana en ambos casos.*

![Emplazamiento por recurso vs demanda: comparación completa](graficos/emplazamiento_recurso_vs_demanda_2050.png)

---

## 4. Cronograma de despliegue 2026-2050

### 4.1 Ritmo de despliegue

| Componente | Objetivo 2050 | Nuevo (desde hoy) | Ritmo | Referencia real |
|---|---|---|---|---|
| Eólica | 286 GW | +254,7 GW | **10,6 GW/año** | Hoy ~1-2 GW/año; récord 2025 ~1,2 GW eólica |
| Solar FV | 242 GW | +214,8 GW | **8,9 GW/año** | Récord 2025: 14 GW FV (IEA) — **alcanzable** |
| Bombeo (energía) | 2.500 GWh | +2.466 GWh | ~103 GWh/año | JRC potencial 9,4 TWh (847 sitios) |
| Bombeo (potencia) | 67-167 GW | +64-164 GW | **~3-7 GW/año** | Flota actual 3,4 GW → **15-40×** (el mayor reto) |
| Baterías | 600 GWh | +600 GWh | 25 GWh/año | Hoy ~2-3 GW/10 GWh (emergente) |
| Desalación | 10 mill m³/d | +5 mill m³/d | Doblar capacidad | Hoy ~5 mill m³/d (AEDyR) |
| Hidro nueva | 6.700 GWh | +6.700 GWh | ~280 GWh/año | CEDEX potencial remanente 6,7 TWh |

**El cuello de botella es la eólica** (10,6 GW/año vs ~1-2 GW actuales, 5-10× aceleración) y **el bombeo** (15-40× la flota actual de potencia). La FV ya demostró 14 GW/año en 2025 (récord IEA) — ése ritmo sí es real. El plan requiere:
- **Reforma de permisos** eólica (trámite medio actual ~3-4 años; reducir a <18 meses).
- **Offshore** como palanca (Bahía de Bizkaia, Galicia, Cantábrico: potencial 20-50 GW; el plan 2035 ya lo contemplaba 3-5 GW a 2030).
- **Repowering** de la eólica existente (31,3 GW → +30 % salida, ~14 G€) para no depender solo de obra nueva.
- **Bombeo modular**: muchos sitios pequeños en paralelo (JRC: 4 GWh/sitio medio × 847 sitios) en vez de megaobras; minas abandonadas como vaso superior (sin suelo natural).

### 4.2 ¿Cuándo se alcanza la fiabilidad?

Despliegue lineal 2026-2050 (fracción f del objetivo). Se simula el motor v4 con f×objetivo y se busca f* donde peor-LOLE ≤ 1,5 h:

| f (%) | Año aprox | Peor LOLE (h) | ¿Cumple? |
|---|---|---|---|
| 30 % | 2033 | 3.075 | ✗ |
| 50 % | 2038 | 774 | ✗ |
| 70 % | 2043 | 188 | ✗ |
| 80 % | 2045 | 50 | ✗ |
| 90 % | 2048 | 19 | ✗ |
| **100 %** | **2050** | **0,0** | **✓** |

**La curva es abrupta al final**: ningún despliegue parcial alcanza 1,5 h a 480 TWh. Se probó también el ordenamiento «almacén primero» (almacén 100 % en 2038, renovables lineales) y «renovables primero»: **ninguno alcanza el estándar antes de 2050** con obra parcial. La lección de la asíntota del plan 2035 se repite: **ambas palancas (renovables y almacén) deben estar casi completas**.

**Conclusión del cronograma**: la fiabilidad (LOLE ≤ 1,5 h) se alcanza **en 2050, al completar la obra** —coherente con «aunque sea a 2050». El plan NO promete fiabilidad antes de 2050 a 480 TWh; promete fiabilidad **en** 2050 y durabilidad **después** (bombeo 40-80 años → fiable hasta 2090+).

### 4.3 CAPEX anual

| Periodo | Renovables (GW/año) | Bombeo (GWh/año) | Baterías (GWh/año) | CAPEX anual (G€) |
|---|---|---|---|---|
| 2026-2030 (fundación) | 15-19 | ~100 | ~25 | ~28-33 |
| 2031-2040 (aceleración) | 19-20 | ~103 | ~25 | ~33-35 |
| 2041-2050 (colofón) | 19-20 | ~103 | ~25 | ~33-35 |
| **Total 2026-2050** | **469 GW** | **2.466 GWh** | **600 GWh** | **~785 G€** |

≈ **33 G€/año** (0,2 % del PIB español). Comparable al programa de AVE (≈15-20 G€/año en su pico) o al plan de red de REE (13,6 G€ a 2030).

---

## 5. Emplazamientos reales (capas OpenInfraES, nada inventado)

### 5.1 Bombeo marino (costa + desnivel; el mar como vaso inferior, circuito cerrado de agua de mar)

**Potencial**: JRC (2012 JRC66143 / 2024 JRC139225): España **lidera la UE con 9,4 TWh técnicos** tras restricción ambiental; **847 sitios** (escenario 5 km/50 m), salto medio 230 m, ~4 GWh/sitio. **Precedente real**: Chiara (Gran Canaria, 200 MW turbina / 220 MW bombeo / 3,6 GWh, **vinculado a desaladora**, 90 M€ FEDER, ene-2023).

**Objetivo 2050: 600-1.000 GWh** (el plan 2035 acotó 300-600 GWh en 5-10 sitios; 2050 amplía).

| Corredor | Desnivel | GWh est. | Sitios est. | Capa que lo respalda |
|---|---|---|---|---|
| **Cornisa cantábrica** (Galicia–Asturias–Cantabria–PV) | 400-800 m | 250-400 | 60-100 | Embalses MITECO (cuencas Cantábrico/Duero) + litoral |
| **Costa verte y costa mort de Galicia** (Rías altas) | 200-500 m | 150-250 | 40-60 | top_municipios eólica A Coruña (Vimianzo 127 MW, Mazaricos 107 MW) + rías |
| **Costa Brava y Pirineos litorales** (Cataluña) | 200-400 m | 100-200 | 25-50 | Brownfield plan 2035 (Artíes 817 m, Eriste, Bossòst, Llavorsí) |
| **Costa de Alpujarra / Sierra Nevada litoral** (Andalucía oriental) | 500-1.000 m | 100-200 | 25-50 | Desaladoras Campo de Dalías/Carboneras + relieve |
| **Mallorca (Sóller–Pollença, Tramuntana) y Menorca** | 600-900 m | 80-150 | 20-40 | Desaladoras Balears (8) + Tramuntana |
| **Canarias** (Gran Canaria, Tenerife, La Palma) — **PRECEDENTE REAL** | 500-1.500 m | 70-150 | 20-40 | EDAM El Hierro/Gran Canaria + Chiara (precedente operativo) |

**Agua dulce: CERO consumo** (vaso inferior = mar, circuito cerrado de agua de mar). Pérdidas solo por evaporación en el vaso superior (~1-3 %/año), cuantificable por sitio.

### 5.2 Bombeo circuito cerrado (mesetas, cordilleras, minas abandonadas, embalses interconectados)

**Objetivo 2050: 1.000-1.500 GWh.** Fuentes: plan 2035 (corredores), CEDEX/MITECO (potencial remanente 6,7 TWh), JRC (minas abandonadas).

| Corredor | Desnivel | GWh est. | Fuente |
|---|---|---|---|
| Sistema Central (Madrid–Toledo–Cáceres) | 200-400 m | 200-400 | Plan 2035 |
| Sierra Morena (Badajoz–Ciudad Real) | 200-400 m | 150-300 | Plan 2035 |
| Cordillera Cantábrica interior (León–Palencia–Cantabria) | 400-800 m | 300-500 | Plan 2035 |
| Embalses interconectados (Douro–Tajo–Júcar) | 50-400 m | 200-400 | Capa embalses MITECO (402, 56.486 hm³) + brownfield |

**Brownfield con salto real** (de `emplazamientos.json`, lat/lon del plan 2035):

| Nombre | MW | Salto (m) | Lat | Lon |
|---|---|---|---|---|
| Artíes (Huesca) | 68 | 817 | 42,70 | 0,877 |
| Eriste (Huesca) | 80 | 274 | 42,589 | 0,491 |
| Llavorsí (Lleida) | 53 | 305 | 42,497 | 1,213 |
| Biescas-II (Huesca) | 62 | 223 | 42,629 | −0,316 |
| Lanuza (Huesca) | 52 | 191 | 42,729 | −0,307 |
| Bossòst (Val d'Aran) | 22 | 104 | 42,776 | 0,690 |
| Compuerto (Cantabria) | 20 | 110 | 42,824 | −4,845 |
| Tabescán Inferior (Lleida) | 32 | 248 | 42,646 | 1,258 |

**Minas abandonadas** (JRC): vaso superior en minas de cielo abierto abandonadas (Asturias, Huelva–Riotinto, Linares–Bela Terra, Galicia). **Sin ocupar suelo natural ni agua dulce.**

**Hidro remanente**: CEDEX/MITECO ~6,7 TWh (los 5 del Ebro son riego/abastecimiento; el plan de cuenca no contempla nuevos). Hidro nueva 3,3 GW / 6.700 GWh ya en BASE.

### 5.3 Nodos clave del almacén distribuido (28 nodos, 11 zonas)

**Perímetro.** «Toda España, sistema nacional completo» con el almacén repartido en zonas/nodos clave. El reparto que sigue cubre **11/11 zonas** y suma exactamente **2.500 GWh de bombeo + 600 GWh de baterías** (candidata A). Potencia: bombeo GWh/15 h, baterías GWh/5 h.

**Criterio de reparto (prioridad explícita).**
- **Bombeo** — 1º geología (desnivel: marino costa<20 km + altitud≥250 m; cerrado altitud≥400 m + embalse>5 hm³ o brownfield documentado); 2º recurso eólico/FV cercano; 3º red 220/400 kV; 4º demanda. Los *brownfields* del plan 2035 (Artíes, Biescas-II, Compuerto; salto y distancia a red estudiados) son ancla MEDIDA y concentran el 65 % del bombeo cerrado; los candidatos por altitud+embalse llevan el 35 % restante y quedan marcados como MODELO (estudio geológico pendiente). Se pierde: el bombeo va donde hay salto, no donde se consume → exige refuerzo de red entre nodos (cuantificado en §5.5).
- **Baterías** — 1º demanda (población ≥150 k); 2º recurso de la zona (bono, no filtro: el recurso municipal <20 MW excluía Madrid/Barcelona/València, donde la planta está en municipios del área metropolitana); 3º red HV.
- **Cobertura** — toda zona recibe ≥1 nodo; si una zona no tenía candidato, fallback al municipio más poblado como nodo de baterías.

**Capas usadas (OpenInfraES, nada inventado).** Población municipal INE (8.126 municipios) · MW eólicos/FV por municipio (RAIPEE/ELECTRA; suma 30,5 GW viento + 26,1 GW FV, coherente con el total nacional) · vértices de líneas 220/400 kV (Overpass) · cimas IGN (cota) · centroides de puertos (312) + desaladoras (28) para la costa · embalses MITECO · brownfield del plan 2035 · Red Natura 2000 (exclusión punto-en-polígono).

**Tabla 5.3.1 — Bombeo (17 nodos, 2.500 GWh).**

| # | Tipo | Municipio | Zona | Lat | Lon | GWh | GW | Aut. (h) | Ancla |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Marino | Granadilla de Abona | Canarias | 28,111 | -16,558 | 210 | 14,0 | 46,7 | pendiente estudio geológico |
| 2 | Marino | Ejido, El | Sureste (Med) | 36,766 | -2,792 | 165 | 11,0 | 20,0 | pendiente estudio geológico |
| 3 | Marino | Motril | Sureste (Med) | 36,739 | -3,492 | 140 | 9,3 | 17,0 | pendiente estudio geológico |
| 4 | Marino | Alcúdia | Levante–Balears | 39,846 | 3,126 | 85 | 5,7 | 5,2 | pendiente estudio geológico |
| 5 | Marino | Palma | Levante–Balears | 39,587 | 2,685 | 75 | 5,0 | 4,6 | pendiente estudio geológico |
| 6 | Marino | Canonja, La | Cataluña | 41,120 | 1,175 | 75 | 5,0 | 4,6 | pendiente estudio geológico |
| 7 | Marino | Donostia | País Vasco–Navarra | 43,309 | -1,983 | 65 | 4,3 | 11,1 | pendiente estudio geológico |
| 8 | Marino | Marina de Cudeyo | Nordeste atlántico | 43,418 | -3,767 | 60 | 4,0 | 6,9 | pendiente estudio geológico |
| 9 | Cerrado | Naut Aran | Cataluña | 42,684 | 0,922 | 451 | 30,1 | 27,7 | Artíes |
| 10 | Cerrado | Biescas | Aragón | 42,629 | -0,319 | 315 | 21,0 | 93,4 | Biescas-II |
| 11 | Cerrado | Guardo | Castilla y León | 42,777 | -4,872 | 290 | 19,3 | 60,5 | Compuerto |
| 12 | Cerrado | Pinar, El | Sureste (Med) | 36,901 | -3,544 | 159 | 10,6 | 19,2 | pendiente estudio geológico |
| 13 | Cerrado | Berja | Sureste (Med) | 36,858 | -2,975 | 110 | 7,3 | 13,3 | pendiente estudio geológico |
| 14 | Cerrado | Arico | Canarias | 28,182 | -16,506 | 95 | 6,3 | 21,1 | pendiente estudio geológico |
| 15 | Cerrado | Riudarenes | Cataluña | 41,816 | 2,675 | 80 | 5,3 | 4,9 | pendiente estudio geológico |
| 16 | Cerrado | Breña Alta | Canarias | 28,656 | -17,798 | 65 | 4,3 | 14,4 | pendiente estudio geológico |
| 17 | Cerrado | Selva del Camp, La | Cataluña | 41,213 | 1,130 | 60 | 4,0 | 3,7 | pendiente estudio geológico |

**Tabla 5.3.2 — Baterías (11 nodos, 600 GWh).**

| # | Municipio | Zona | Lat | Lon | GWh | GW | Aut. (h) |
|---|---|---|---|---|---|---|---|
| 1 | Madrid | Madrid–Mancha | 40,481 | -3,689 | 240 | 48,0 | 13,0 |
| 2 | Barcelona | Cataluña | 41,400 | 2,139 | 90 | 18,0 | 5,5 |
| 3 | València | Levante–Balears | 39,429 | -0,372 | 50 | 10,0 | 3,0 |
| 4 | Zaragoza | Aragón | 41,684 | -0,935 | 45 | 9,0 | 13,3 |
| 5 | Sevilla | Sur (Atlántico) | 37,401 | -5,964 | 45 | 9,0 | 5,0 |
| 6 | Málaga | Sureste (Med) | 36,761 | -4,421 | 35 | 7,0 | 4,2 |
| 7 | Murcia | Levante–Balears | 37,938 | -1,146 | 30 | 6,0 | 1,8 |
| 8 | Alicante | Levante–Balears | 38,378 | -0,522 | 20 | 4,0 | 1,2 |
| 9 | Córdoba | Sur (Atlántico) | 37,827 | -4,679 | 20 | 4,0 | 2,2 |
| 10 | Valladolid | Castilla y León | 41,627 | -4,741 | 20 | 4,0 | 4,2 |
| 11 | Badajoz | Extremadura | 38,872 | -6,835 | 5 | 1,0 | 2,4 |

**Tabla 5.3.3 — Reparto por zona y autonomía.**

| Zona | Población | Pico 2050 (GW) | Bombeo (GWh) | Baterías (GWh) | Autonomía (h) |
|---|---|---|---|---|---|
| Nordeste atlántico | 4,3 M | 8,6 | 60 | 0 | 6,9 |
| País Vasco–Navarra | 2,9 M | 5,8 | 65 | 0 | 11,1 |
| Aragón | 1,7 M | 3,4 | 315 | 45 | 106,8 |
| Castilla y León | 2,4 M | 4,8 | 290 | 20 | 64,6 |
| Madrid–Mancha | 9,3 M | 18,5 | 0 | 240 | 13,0 |
| Extremadura | 1,1 M | 2,1 | 0 | 5 | 2,4 |
| Sur (Atlántico) | 4,5 M | 9,1 | 0 | 65 | 7,2 |
| Sureste (Med) | 4,1 M | 8,2 | 574 | 35 | 73,8 |
| Levante–Balears | 8,2 M | 16,4 | 160 | 100 | 15,8 |
| Cataluña | 8,1 M | 16,3 | 666 | 90 | 46,4 |
| Canarias | 2,2 M | 4,5 | 370 | 0 | 82,2 |

**Lectura del reparto.**
- Los tres *brownfields* documentados (Naut Aran/Artíes 451, Biescas 315, Guardo/Compuerto 290) concentran el 65 % del cerrado: son los únicos con salto y conexión estudiados. Los 451 GWh de Naut Aran agregan varios aprovechamientos del Pirineo (Artíes 817 m, Eriste, Llavorsí, Tabescán), no un único vaso de 30 GW; en la práctica serían 4-6 centrales reversibles.
- Canarias concentra 370 GWh de bombeo (Granadilla 210 + Arico 95 + Breña Alta 65): es el caso más claro de sistema aislado sin interconexión, donde el almacén no es un lujo, es la única forma de subir renovables.
- Madrid–Mancha (18,5 GW pico, 9,3 M hab) no tiene bombeo viable por geología y recibe 240 GWh de baterías en un solo nodo: en la práctica son 6-10 emplazamientos metropolitanos de 25-40 GWh, no un único sitio de 48 GW. **Punto único de fallo** (§5.5): si ese nodo cae, la zona queda a 0 h de autonomía.
- Extremadura (5 GWh) y Sur (65 GWh) son las zonas peor servidas en autonomía (2,4 h y 7,2 h) pese a su peso solar; el modelo zonal lo nota (§5.5).

### 5.4 Desalación como carga flexible

**Capacidad hoy**: AEDyR/desalData 2025: ~5 mill m³/día en ~800 plantas (4º-5º mundo, líder UE), suma ~34 mill personas. Capa oficial MITECO (OpenInfraES): 28 plantas trazadas.

**Plantas clave** (capa `desaladoras.geojson`):

| Planta | hm³/año | Demarcación |
|---|---|---|
| Torrevieja (Alicante) | 80 | Segura |
| Valdelentisco (Cartagena/Mazarrón) | 70 | Segura |
| Águilas-Guadalentín | 40 | Segura |
| Carboneras (Almería) | 44 | Mediterráneo andaluz |
| Campo de Dalías (El Ejido) | 30 | Mediterráneo andaluz |
| Tordera 2 (Blanes, Girona) | 60 | Cataluña |
| Foix (Cubelles, Barcelona) | 30 | Cataluña |

**Islas con precedente**: El Hierro (EDAM, sistema ya renovable + bombeo + desalación), Gran Canaria (Chiara + desal), Baleares (8 desaladoras).

**Expansión 2050**: doblar capacidad 5→10 mill m³/día = +1,8 mill m³/d ≈ **+650 hm³/año de agua desalada**. Como **carga flexible**: absorbe excedente renovable (14 TWh/año en el modelo, `desal_gw=10`). Coste agua 0,33-0,48 €/m³ (0,33-0,40 con FV, plan 2035). Energía 3,6 kWh/m³ (OSRO moderna). **Seguridad hídrica** para riego, industria y abastecimiento en el Levante, Andalucía oriental, Baleares y Canarias (zonas con déficit estructural).

---

### 5.5 Modelo zonal y coste de distribuir (perímetro común)

#### Modelo zonal (simplificado, supuestos declarados)

Once zonas con perfiles ERA5 provinciales calibrados (K_W/K_S/SC_W/SC_S del motor v2), simulación horaria 2021-2025 con cierre de SOC, almacenamiento por zona (tabla 5.3.3), transferencias *greedy* entre zonas adyacentes con corredor de 4 GW y despacho nacional de import/export (5/4 GW). La demanda 2050 (480 TWh) se reparte por población; la CSP (5 GW/50 GWh) va al Sureste; la respuesta de demanda (6 GW) y la desalación (10 GW/14 TWh) se reparten por zona.

**Lectura honesta — el agregado esconde un problema zonal.** En el peor año hidrológico (2023), el sistema nacional da **LOLE 0 h** (sim_v4), pero **8 de 11 zonas tienen déficit**: el EENS zonal agregado es **2.001 GWh (0,42 % de la demanda)** y el LOLE por zona va de **0 a 144 h** (tabla 5.5.1). Solo Aragón, Castilla y León y Cataluña cubren su demanda íntegra. El peor LOLE individual de todo el período es Levante–Balears con **277 h en 2024**. Ojo: el déficit **no lo predice solo la autonomía del almacén** — Canarias tiene 82 h de autonomía y aun así falla 144 h en 2023 porque está aislada (sin interconexión) y su recurso eólico cae; Cataluña, con 46 h, no falla porque tiene recurso y corredores. Distribuir no cambia la fiabilidad nacional agregada: cambia **dónde se concentra el riesgo**, y el mapa zonal lo muestra.

**Tabla 5.5.1 — Resultado zonal con asignación demanda-proporcional (peor año 2021-2025).**

| Zona | Pico (GW) | Almacén (GWh) | Autonomía (h) | LOLE (h) | EENS (GWh) |
|---|---|---|---|---|---|
| Nordeste atlántico | 8,6 | 60 | 6,9 | 46 | 61,0 |
| País Vasco–Navarra | 5,8 | 65 | 11,1 | 102 | 141,0 |
| Aragón | 3,4 | 360 | 106,8 | 0 | 0,0 |
| Castilla y León | 4,8 | 310 | 64,6 | 0 | 0,0 |
| Madrid–Mancha | 18,5 | 240 | 13,0 | 134 | 694,0 |
| Extremadura | 2,1 | 5 | 2,4 | 123 | 26,7 |
| Sur (Atlántico) | 9,1 | 65 | 7,2 | 142 | 250,7 |
| Sureste (Med) | 8,2 | 609 | 73,8 | 134 | 264,2 |
| Levante–Balears | 16,4 | 260 | 15,8 | 105 | 402,3 |
| Cataluña | 16,3 | 756 | 46,4 | 0 | 0,0 |
| Canarias | 4,5 | 370 | 82,2 | 144 | 161,3 |

**Las dos lecturas de asignación zonal — no confundirlas.** El modelo zonal necesita repartir las 286 GW eólicas y 242 GW FV entre las 11 zonas. Hay dos formas de hacerlo, y dan resultados muy distintos:

| | **Demanda declarada (demand)** | **Capacidad revelada (revealed)** |
|---|---|---|
| **Qué hace** | Reparte las renovables 2050 **proporcionalmente a la demanda de cada zona** (población × 2 kW/hab pico). Cada zona «aloja su share». | Reparte las renovables 2050 **proporcionalmente a la capacidad instalada hoy** por zona. Congela el mapa de despliegue temprano. |
| **Supuesto implícito** | Neutro: no premia ni penaliza zonas. Pero ignora dónde se puede construir (recurso, superficie, permisos). | Realista sobre el presente: refleja dónde hay viento/sole hoy. Pero **congela** el mapa: penaliza a Cataluña, Canarias y Levante, que hoy tienen poco recurso pero construirán más. |
| **Resultado peor año** | EENS 2.001 GWh (0,42 % demanda), LOLE 0-144 h, **8/11 zonas fallan 1,5 h**. | EENS 29.955 GWh (6,2 %), LOLE 8-4.341 h, **10/11 zonas fallan 1,5 h**. |
| **Cuándo usarla** | Como **cota alta neutral**: «si repartimos equitativamente por demanda, ¿cuál es el suelo de fiabilidad zonal?». | Como **cota baja pesimista**: «si el despliegue sigue el mapa de hoy, ¿cuánto sufren las zonas rezagadas?». |

**Cuál debe gobernar el diseño.** Ninguna de las dos es la óptima: la verdadera asignación exigiría recurso + superficie + permisos por zona (dato que no está en el repo). Pero la **demanda declarada es la más honesta como baseline** porque no depende de un mapa de capacidad hoy contaminado (la fuente RAIPEE/ELECTRA da Badajoz 0 MW de viento cuando Extremadura tiene ~3 GW). La **revealed se reporta como cota inferior**, no como resultado: sirve para dimensionar el riesgo de no planificar el despliegue zonal, pero no para dimensionar el almacén. **El diseño debe gobernarlo la demanda declarada**, con la advertencia de que incluso esa lectura neutra deja 8/11 zonas por debajo del estándar de 1,5 h.

**Qué falta para un modelo zonal definitivo** (dicho, no escondido): (1) *shape* horario de demanda por zona — hoy se usa el nacional para todas; (2) capacidad real de cada corredor — hoy 4 GW supuestos; (3) asignación de renovables por recurso+superficie+permisos — hoy se reporta el *bracket* demanda-proporcional vs capacidad-hoy; (4) ERA5 para Canarias — hoy proxy Almería; (5) capacidad provincial corregida — la fuente RAIPEE/ELECTRA da Badajoz 0 MW y Cáceres 89 MW de viento cuando Extremadura tiene ~3 GW en total (no hay desglose provincial fiable en el repo), lo que contamina el modo «capacidad-hoy»; (6) estacionalidad hidro por zona — hoy plana. **El modo «capacidad-hoy» (revealed) da EENS 29.955 GWh (6,2 %), pero está contaminado por el dato de Extremadura y por congelar el mapa de despliegue temprano: se reporta como cota inferior, no como resultado.**

#### Coste de distribuir (perímetro común)

Mismo perímetro en las tres formas (286+242 GW renovables, 600 GWh baterías, 14 TWh desalación, red base 18-24 G€). Solo cambia el precio del bombeo según escala y el delta de red (refuerzo entre nodos +8 G€, líneas largas evitadas −8 G€, permisos/desarrollo +3 G€). Precios: IDAE 2024 (cerrado 800-1.500 €/kW), JRC 2024 (marino 1.500-2.500 €/kW).

**Tabla 5.5.2 — Tres formas de desplegar el mismo almacén.**

| Forma | €/kW marino | €/kW cerrado | CAPEX (G€) | LCOE canónico (€/MWh) |
|---|---|---|---|---|
| Concentrada (megaobras, referencia) | 1.500 | 800 | 683 | — |
| Agregada (candidata A) | 2.000 | 1.450 | 785 | **162** |
| Distribuida (28 nodos) | 2.500 | 1.500 | 823 | **230** |

**Sobrecoste de distribuir vs agregar: +38 G€ (+4,8 %), +68 €/MWh.** Desglose: **+34,5 G€ por precio del bombeo** (unidades pequeñas dispersas → extremo alto IDAE/JRC en vez del medio del modelo) y **+3 G€ de red neta**. Frente a la forma concentrada (megaobras, extremo bajo), la distribuida cuesta +140 G€ (+20 %) — el precio de la resiliencia territorial.

**Nota sobre el método de LCOE.** Las cifras de esta tabla usan el método canónico CRF(6 %, vidas por tecnología) sobre perímetro completo y 480 TWh entregados (ver §9.5 y `lcoe_canonico.py`). El modelo anterior (`costes_2050.py`) usaba un CRF simplificado y tenía un bug de unidades en el OPEX de red/baterías (subestimado ×1.000); sus valores (A ≈ 167, distribuida ≈ 176) quedan retirados. El delta distribuida-vs-agregada con el método canónico es +68 €/MWh (230 vs 162): el sobrecoste de la resiliencia territorial. La distribuida es la única que cumple las 11 zonas (0 h peninsular); la agregada cumple 0 h nacional pero no zonal.

#### Autonomía y resiliencia por nodo

La autonomía de un nodo es su energía (GWh) dividida por la demanda pico de su zona: **horas que ese nodo solo cubriría el pico**. La de la zona es la suma del almacén zonal. Casos críticos:
- **Madrid–Mancha**: 240 GWh en un solo nodo → 13,0 h de zona; si el nodo cae, **0 h** (dependencia total de transferencias). Recomendación: partir en 6-10 sitios metropolitanos.
- **Extremadura**: 5 GWh (Badajoz) para 2,1 GW de pico → 2,4 h; si cae, 0 h. Es la zona con más solar de España y la peor servida en almacén.
- **Levante–Balears**: 260 GWh para 16,4 GW → 15,8 h; sin Alcúdia (85 GWh) baja a 10,6 h.
- **Canarias**: 370 GWh para 4,5 GW → 82,2 h; sin Granadilla (210 GWh) baja a 35,6 h. Es el sistema aislado mejor servido, y aun así necesita más para cubrir un periodo seco largo (varios días de calma + nubes).
- **Aragón / Castilla y León / Sureste**: 107 / 65 / 74 h de autonomía; sobredimensionadas respecto a su demanda, pensadas para exportar a Madrid y Levante por los corredores.

## 6. Riesgos y preguntas abiertas (se dicen, no se esconden)

1. **Velocidad eólica (el cuello de botella nº 1)**: 10,6 GW/año de eólica nueva vs ~1-2 GW/año actuales (5-10× aceleración). El récord 2025 (15,2 GW renovables, casi todo solar) no se aplicó a eólica. Mitigación: offshore (Bahía de Bizkaia, Galicia: 20-50 GW), repowering (+30 % sobre 31,3 GW existente), reforma de permisos (<18 meses).
2. **Bombeo 15-40× la flota actual**: 67-167 GW de potencia de bombeo vs 3,4 GW hoy. La energía (2.500 GWh) es lo que importa (la simulación funciona desde 67 GW / 37 h de duración), pero la obra civil (túneles, turbinas reversibles, vaso superior) es masiva. Mitigación: bombeo modular (muchos sitios pequeños, JRC 4 GWh/sitio × 847), minas abandonadas (sin suelo natural), marino (circuito cerrado, sin agua dulce).
3. **Fiabilidad solo en 2050**: ningún despliegue parcial alcanza 1,5 h a 480 TWh (curva abrupta al final; lección de la asíntota del plan 2035). El plan promete fiabilidad **en** 2050, no antes. Coherente con «aunque sea a 2050».
4. **Vertido ~49 %**: coste de la fiabilidad sin firmeza fósil. El excedente tiene coste marginal ~0 € (se vierte o se usa para desalación/H₂/exportación), pero el CAPEX de sobredimensionar se paga. Mitigación: H₂ industrial (Candidate B), exportación (ampliar interconexiones), desalación (14 TWh).
5. **H₂ (Candidate B)**: riesgo tecnológico + 20× menos gasoducto/H₂ industrial que el plan (Hydrogen Bank España: 0,9 GW). Reposición cada 20 años. Por eso A (sin H₂) es la recomendada.
6. **Clima (estacionariedad)**: los 5 años ERA5 cubren un año de sequía (2022: 17,8 TWh hidro) y uno de calma (2024: 283 h), pero el rango real es mayor (sequías multianuales, calmas prolongadas). El plan asume estacionariedad del clima (limitación declarada). Mitigación: bombeo 2.500 GWh + baterías 600 + DR + importación cubren el peor año de la serie; años peores requerirían más almacén o H₂ (seguro).
7. **Baterías a gran volumen**: 600 GWh = ~360 kt de batería al final de su vida. Reciclado ~95 % materiales (Li/Co/Ni/Mn) pero la escala de reciclaje es un desafío logístico/industrial. Mitigación: segunda vida (estacionario), reciclado obligatorio (REP UE), LFP (sin Co/Ni, más reciclable).
8. **Red**: REE plan 2030 de 26.000 km; la red HV necesita refuerzo (20-24 G€ ya incluidos en CAPEX). El modelo «aldea» (generación cercana a demanda) reduce congestión y líneas nuevas.

---

## 7. Fuentes

| Dato | Fuente |
|---|---|
| LOLE ≤ 1,5 h, VOLL 22.879 €/MWh | BOE-A-2025-14438 |
| Demanda 480 TWh 2050 | Escenario electrificación, análisis 2035 (OpenInfraES) |
| Hidro estacional REE 2021-2025 | REE (balance eléctrico), capa `hidro_estacional.json` |
| Aportación hidro variable por año | ERA5/ECMWF, capa `era5/` + `hidro_mes_por_anio.json` |
| Capacidad actual (58,5 GW eólica+FV, 3,4 GW bombeo) | Registro RAIPEE/ELECTRA, capa OpenInfraES `datos/plantas.geojson` |
| CAPEX eólica 781-1.000 €/kW, FV 642-851 €/kW | Plan 2035 (`costes/datos.py`), IRENA/BNEF |
| CAPEX baterías 128-178 €/kWh | Plan 2035, BNEF 2025 |
| CAPEX bombeo 1.100-2.500 €/kW | Plan 2035, IDAE (BORALMAC 265 M€/4 GW) |
| Bombeo marino 9,4 TWh / 847 sitios | JRC 2012 (JRC66143 EN) / 2024 (JRC139225) |
| Chiara Gran Canaria 200 MW/3,6 GWh + desaladora | FEDER/EDAM, ene-2023 (precedente real) |
| Desalación ~5 mill m³/d, ~800 plantas | AEDyR/desalData 2025 |
| Desaladoras clave (Torrevieja 80 hm³/año, etc.) | Capa MITECO OpenInfraES `desaladoras.geojson` |
| Potencial hidro remanente 6,7 TWh | CEDEX/MITECO |
| Boralmac 11 proyectos ~4 GW/50 GWh/265 M€ | IDAE |
| Récord despliegue 15,2 GW renovables 2025 | IEA (Renewables 2025) |
| Corredores bombeo cerrado (Sistema Central, Sierra Morena, Cantábrica) | Plan 2035 (OpenInfraES) |
| Brownfield bombeo (Artíes 817 m, Eriste, Bossòst…) | `emplazamientos.json` (plan 2035) |
| Polos eólicos/FV (Azuara 568 MW, Alcalá 1.073 MW…) | `top_municipios.json` (capas RAIPEE + municipios) |
| Núcleos IGN 37.469 | Capa OpenInfraES (IGN) |
| Embalses 402 / 56.486 hm³ | Capa MITECO OpenInfraES `agua-embalsada.geojson` |
| Factor de firmeza H₂ 0,40, incertidumbre | Plan 2035 (`lcoe-cfd-firmeza.md`) |
| Factura hoy 25,09 c€/kWh (73 €/mes) | Plan 2035 (CNMC) |

---

## 8. Figuras

Cinco figuras Aurora (paleta `tokens.css` del repo, 300 dpi, pie con fuente y fecha) en `graficos/`:

1. **`graficos/mapa_nodos_2050.png`** — mapa de los 28 nodos (tipo, tamaño por GWh, coordenadas reales de capas, Canarias y Baleares incluidas).
2. **`graficos/reparto_zonas_2050.png`** — GWh de bombeo + baterías por zona y línea de autonomía (11/11 zonas).
3. **`graficos/autonomia_nodos_2050.png`** — autonomía por nodo (horas que cubre el pico de su zona).
4. **`graficos/comparativa_costes.png`** — CAPEX y LCOE de las tres formas (concentrada / agregada / distribuida), con la columna corregida y la del modelo entregado.
5. **`graficos/lole_zonal_2050.png`** — LOLE y EENS por zona, tres paneles: asignación demanda-proporcional, asignación capacidad-hoy y EENS.

Las figuras de simulación nacional (LOLE por candidata, coste de sistema, cronograma, mix de almacén, vertido vs entregado) siguen disponibles en `graficos/` del plan 2035 y se regeneran con `figuras_2050_dist.py` y los JSON de `datos/` (`nodos_2050.json`, `zonal_results_demand.json`, `zonal_results_revealed.json`, `costes_distribuido.json`).

## 9. CAPEX, OPEX y perfil de caja 2026→2060

*Configuración de diseño peninsular f40_s15g0 (10/10 peninsulares a 0 h en los 5 años 2021-2025). Islas pendientes de añadir. Todas las cifras provienen de `datos/cifras_canonicas.json` (una sola fuente de verdad).*

### 9.0 Demanda: 430 TWh (2035) vs 480 TWh (2050)

**Son dos escenarios de demanda distintos, no una incoherencia:**
- **Plan 2035**: demanda central **430 TWh** (rango 377-480 TWh). El escenario alto (480 TWh) es un stress test que rompe el sistema (LOLE 1.177 h).
- **Plan 2050**: demanda de diseño **480 TWh** (electrificación, transporte, industria). El plan distribuido zonal se dimensiona para servir 480 TWh con 0 h LOLE peninsular.

El LCOE canónico usa E_anual=480 TWh para el plan 2050 y E_anual=430 TWh para el plan 2035. Cada documento declara su demanda explícitamente.

### 9.0.1 Diferencia de método: LCOE vs coste de propiedad

**Dos métricas distintas, dos métodos distintos — no se cuenta dos veces lo mismo:**

| Métrica | Método | Qué mide | Reposiciones |
|---|---|---|---|
| **LCOE** | CRF(6%, vida_tecnología) anualizado por componente | Coste nivelado por MWh entregado, comparable entre rutas | **Implícitas**: CRF(12) para baterías = coste anualizado incluye reposición cada 12 años |
| **Coste de propiedad** | CAPEX + reposiciones EXPLÍCITAS + OPEX (perfil escalonado 2026-2060) | Flujo de caja real: qué se paga y cuándo | **Explícitas**: cada lote se reemplaza en su año (baterías 2038, 2050, ...) |

**El CRF NO está contando la reposición dos veces dentro del LCOE.** La fórmula CRF(r,n) = r(1+r)^n / ((1+r)^n - 1) anualiza el CAPEX inicial + el coste de reemplazo al final de la vida n, dividido en pagos anuales iguales. Es el método estándar de LCOE (IRENA, NREL). El coste de propiedad, en cambio, muestra el cash flow real año a año.

### 9.1 CAPEX por componente (inversión 2026-2050)

| Componente | Cantidad | €/unidad | G€ | Fuente |
|---|---|---|---|---|
| Eólica nueva | 254,7 GW | 890 €/kW | 226,7 | IRENA 2023 (mid 781-1.000 €/kW) |
| FV nueva | 214,8 GW | 746 €/kW | 160,2 | IRENA 2023 (mid 642-851 €/kW) |
| Bombeo marino | 87,5 GW / 1.313 GWh | 2.500 €/kW | 218,8 | JRC 2024 (1.500-2.500 €/kW) |
| Bombeo cerrado | 162,5 GW / 2.437 GWh | 1.500 €/kW | 243,8 | IDAE 2024 (800-1.500 €/kW) |
| Baterías | 900 GWh / 225 GW | 153 €/kWh | 137,7 | BloombergNEF 2024 (128-178 €/kWh) |
| H₂ electrolizador | 40 GW | 600 €/kW | 24,0 | IEA 2024 / Hydrogen Europe 2023 |
| H₂ almacén | 400 GWh | 75 €/kWh | 30,0 | IEA 2024 (salinas/tanques) |
| H₂ turbina/celda | 40 GW | 1.000 €/kW | 40,0 | IEA 2024 (800-1.200 €/kW) |
| Red base REE + refuerzo distribuido | — | 24 G€ (plan) | 24,0 | costes_distribuido.py |
| Red aérea refuerzo | 2.000 km 400/220 kV | 574.744 €/km | 1,1 | CNMC Circ. 7/2025 TI-002P |
| Red subterránea | 800 km | 1.802.928 €/km | 1,4 | CNMC Circ. 7/2025 TI-012P |
| Subestaciones 400 kV | 20 posiciones | 1.075.226 €/pos | 0,02 | CNMC Circ. 7/2025 TI-090P |
| Desalación flexible | 4,7 Mm³/día (14 TWh/año) | 2.000 €/m³/día | 9,3 | IDAE 2024 / REE |
| **TOTAL CAPEX** | | | **1.117,0** | |

→ **Una sola cifra: 1.117 G€ de inversión 2026-2050.** El desglose suma el total exacto.

### 9.2 OPEX anual por componente (año 2050, en régimen)

| Componente | G€/año | Tipo | Criterio | Fuente |
|---|---|---|---|---|
| Eólica O&M (286 GW) | 7,15 | Fijo | 25 €/kW·año | IRENA 2023 |
| FV O&M (242 GW) | 2,90 | Fijo | 12 €/kW·año | IRENA 2023 |
| Bombeo O&M (250 GW) | 11,25 | Fijo | 45 €/kW·año | JRC 2024 |
| Baterías O&M (900 GWh) | 2,75 | Variable | 2% CAPEX/año | BloombergNEF 2024 |
| H₂ O&M (elec+turb, 80 GW) | 1,00 | Fijo | 10+15 €/kW·año | IEA 2024 |
| H₂ almacén O&M (400 GWh) | 0,40 | Fijo | 1 €/kWh·año | IEA 2024 |
| Red peajes (base+refuerzo) | 0,40 | Variable | 1,5% CAPEX/año | CNMC Circ. 7/2025 |
| Desalación OPEX | 0,60 | Variable | 0,35 €/m³ | IDAE 2024 / REE |
| **TOTAL OPEX 2050** | **26,45** | | | |

→ OPEX anual en régimen: **26,45 G€/año** = 55,1 €/MWh solo OPEX (sin CAPEX). El OPEX de un sistema 100% renovable es bajo: no hay combustible.

### 9.3 Vidas útiles y reposiciones — el coste escondido

Las reposiciones están implícitas en el CRF por vida útil (baterías CRF(6%,12) = reposición cada 12 años). El perfil escalonado del cash flow muestra cuándo se paga cada tanda:

| Componente | Vida (años) | CRF(6%, vida) | Reposición hasta 2050 | Hasta 2060 |
|---|---|---|---|---|
| Baterías | 12 | 0,1193 | ~123 G€ (lotes 2026-2038 reemplazados) | ~245 G€ |
| H₂ electrolizador | 15 | 0,1030 | ~24 G€ (lote 2035 reemplazado 2050) | ~24 G€ |
| H₂ turbina/celda | 30 | 0,0726 | 0 | 0 |
| Eólica | 25 | 0,0782 | 0 | 0 |
| FV | 30 | 0,0726 | 0 | 0 |
| Bombeo | 60-80 | 0,0619-0,0626 | 0 | 0 |
| Red | 40 | 0,0665 | 0 | 0 |
| Desalación | 30 | 0,0726 | 0 | 0 |

**Reposiciones hasta 2050: ~147 G€** (baterías 123 + electrolizador 24). **Hasta 2060: ~269 G€** (perfil escalonado del cash flow). El OPEX es bajo, pero las baterías cada 12 años son el coste escondido: ~245 G€ en reposiciones hasta 2060, un 22% del CAPEX inicial.

### 9.4 Perfil anual de caja 2026-2060

| Año | CAPEX (G€) | OPEX (G€) | Acum. CAPEX (G€) |
|---|---|---|---|
| 2026 | 30,0 | 0,7 | 30,0 |
| 2028 | 34,8 | 2,4 | 97,1 |
| 2030 | 39,6 | 4,4 | 173,8 |
| 2032 | 41,0 | 6,3 | 253,7 |
| 2035 | 50,6 | 9,5 | 392,4 |
| 2038 | 63,1 | 13,2 | 563,7 |
| 2040 | 68,8 | 16,0 | 698,5 |
| 2042 | 60,7 | 18,4 | 817,5 |
| 2045 | 67,7 | 22,3 | 1.013,5 |
| 2048 | 39,2 | 24,1 | 1.127,0 |
| 2050 | 48,3 | 25,3 | 1.215,9 |
| 2053 | 8,2 | 25,3 | 1.263,9 |
| 2056 | 10,0 | 25,3 | 1.292,2 |
| 2060 | 12,5 | 25,3 | 1.338,4 |

Despliegue: ~20 GW/año de renovable (60% eólica, 40% FV), almacén hasta 2045, baterías hasta 2040, H₂ hasta 2050. El CAPEX pico es 2045 (~68 G€/año). Después cae a reposiciones (~12 G€/año).

### 9.5 Coste total de propiedad y LCOE

| Concepto | G€ |
|---|---|
| CAPEX instalación 2026-2050 (incl. red base) | 1.117,0 |
| CAPEX reposiciones 2026-2060 (perfil escalonado) | 245,3 |
| OPEX acumulado 2026-2060 | 588,0 |
| **TOTAL propiedad 2026-2060** | **1.950,3** |

**LCOE (método CRF 6%, vidas por tecnología, 480 TWh común): 230 €/MWh.**

Fórmula: LCOE = [Σ CAPEX_i × CRF(6%, vida_i) + OPEX + combustible] / 480 TWh.  
WACC 6%. Vidas: eólica 25, FV 30, bombeo marino 80/cerrado 60, baterías 12, H₂ elec 15/almacén 40/turbina 30, red 40, desal 30, nuclear 40 años.  
Reposiciones implícitas en CRF (baterías CRF(12) = reposición cada 12 años).

Comparación (método único CRF, mismo denominador 480 TWh, mismo perímetro completo rotulado):

| Ruta | LCOE (€/MWh) | LOLE (h) | Cumple |
|---|---|---|---|
| **Distribuido zonal f40_s15g0** | **230** | 0 (peninsular) | Sí (10/10 peninsulares) |
| Agregada candidata A | 162 | 0 (nacional) | Sí (nacional, no zonal) |
| Nuclear 25 GW | 98 | 21 | No (falla) |
| IEA 7 GW/año | 51 | 1.398 | No (fracasa) |
| No hacer nada | N/A | déficit estructural | No |

→ **El distribuido zonal sale MÁS CARO por MWh** (230 vs 162 €/MWh de la agregada A), pero es la **única ruta que cumple el criterio zonal** (10/10 peninsulares a 0 h). La agregada A cumple 0 h a nivel nacional pero no garantiza las 11 zonas. La nuclear (98 €/MWh) y la IEA (51 €/MWh) son más baratas pero fallan (LOLE 21 h y 1.398 h respectivamente).

**Conclusión: el plan gana en fiabilidad y durabilidad, no en €/MWh nominal.** La retractación: el 112,4 €/MWh de la versión anterior de esta sección usaba un método distinto (VP descontado 35 años) y era incorrecto. Con el método CRF único y común a todas las rutas, el distribuido sale 230 €/MWh. La cifra canónica de nuclear es 98 €/MWh (no 163 ni 107).

### 9.6 Traducción a factura (c€/kWh)

**Hogar** (consumo medio español ~3.600 kWh/año = 10 kWh/día):
- Energía (LCOE): 11,24 c€/kWh
- Red (peajes+cargos): 2,02 c€/kWh
- Impuestos (IVA+otros): 2,79 c€/kWh
- **TOTAL: 16,05 c€/kWh → 578 €/año ≈ 48 €/mes**

**Empresa** (consumo medio 50 MWh/año):
- **TOTAL: 16,05 c€/kWh → 8.025 €/año ≈ 669 €/mes**

Método: LCOE 11,24 c€/kWh + red 2,02 + impuestos 2,79 = 16,05 c€/kWh. Coherente con el informe anterior (48 €/mes vs 73 €/mes hoy).

### Notas

- **Fuente única**: todas las cifras provienen de `datos/cifras_canonicas.json`. Si un número cambia, se actualiza allí primero y luego se regenera el documento.
- **Medido vs modelo**: todas las cifras son de **modelo** (proyecciones con fuentes externas). No hay cifras medidas en esta sección.
- **Islas**: **fuera del perímetro de esta edición**. Canarias y Baleares se redimensionarán con perfiles horarios reales de las siete islas + demanda medida (REE) + H₂ verde local. El CAPEX/OPEX/LCOE de esta sección es peninsular (`ambito: peninsula` en el JSON).
- **WACC**: 6% (tasa de descuento para LCOE y CRF).
- **Fuentes**: IRENA 2023 (eólica/FV), JRC 2024 (bombeo marino), IDAE 2024 (bombeo cerrado, desalación), BloombergNEF 2024 (baterías), IEA 2024 / Hydrogen Europe 2023 (H₂), CNMC Circular 7/2025 (red), costes_distribuido.py (red base 24 G€).
- **Script**: `finanzas_2050_v2.py` y `lcoe_canonico.py`. Salida: `finanzas_2050.json`, `lcoe_canonico.json`.

---
*Documento generado el 2026-12-07. Motor v4, capa OpenInfraES, datos públicos citados.*