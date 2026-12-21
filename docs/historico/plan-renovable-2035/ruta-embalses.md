# W15 — Ruta de embalses nuevos e hidroexpansión

**Fecha:** 2026-12-06 · **Ámbito:** Plan Renovable 2035 (OpenInfraES) · **Estado:** borrador para revisión (sin commitear).

**Pregunta:** ¿puede una ruta de hidroexpansión (embalses nuevos + bombeo reversible a gran escala) sustituir a la nuclear nueva y cumplir el estándar de fiabilidad LOLE ≤ 1,5 h/año?

**Respuesta corta:** **No, con el potencial físico realista.** Ninguna combinación de hidro convencional (hasta el máximo remanente, +6,7 TWh) + bombeo reversible (hasta el potencial técnico) + sobrecapacidad renovable moderada (×1,2–×1,8) baja de **59 h/año** sin nuclear. Solo la sobrecapacidad renovable masiva (×1,8–×2,2, la ruta ya estudiada) o la nuclear cierran el hueco. La ruta de embalses es un **complemento** a la sobrecapacidad, no un sustituto.

> **Hallazgo de método (afecta a todo el informe):** el motor v2 repartía la hidro **plana** (E/365 por día) con 34 TWh fijos. Corregido a perfil estacional real por año (REE) + aportación variable, el LOLE del caso base **baja en años húmedos (−49 h en el peor año) pero sube en sequía (+182 h en 2022)**. Todos los LOLE/EENS publicados deben recalcularse con el motor v3.

---

## 1. El hallazgo de método: la hidro estaba mal modelada

### 1.1 Qué hacía v2

`sim_v2.py` modelaba la hidro así:

- **Aportación fija:** 34.000 GWh anuales, todos los años (2021–2025). La hidro real varió entre **17.841 GWh (2022, sequía)** y **34.865 GWh (2024, año húmedo)**.
- **Reparto plano:** `ros_mw` al 15 % constante y la energía regulada repartida `hydro_energy_gwh/365×2` por día. Sin estacionalidad.
- **Realidad:** el invierno (nov–feb) concentra **34,8–53,9 %** de la generación hidráulica anual; el verano (jun–sep) ~23 %. La calma crítica dura 422–737 h y es **invernal**, justo cuando la hidro real aporta más.

El sesgo iba **en contra** de los embalses (y de la hidro en general): el modelo la infravaloraba ~60 % en invierno, cuando más falta hace.

### 1.2 Qué hace v3

`sim_v3.py` mantiene **idéntico** todo lo demás (perfiles ERA5 anclados, demanda, cierre de SOC, baterías, bombeo, CSP, H₂, DR) y solo cambia el dispatch de hidro:

1. **Perfil estacional real por año** (REE `apidatos`, mensual 2021–2025).
2. **Aportación variable por año** (generación medida, no 34 TWh fijos).
3. **Expansión de hidro convencional** (`hidro_nueva_gw/gwh`), con la misma hidrológica interanual.
4. **Despacho dentro del día/mes:** tope diario (2× la media del mes) y perfil mensual; el embalse mueve la energía, no es un perfil rígido.

### 1.3 Test de regresión (obligatorio) — PASS

`test_v3.py` ejecuta v3 en **modo plano** (estacional=False, aportación=False) y compara con v2:

| Año | Campos idénticos | LOLE v2 = v3 | Verdicto |
|---|---|---|---|
| 2021 | 40/40 | 335 h | OK |
| 2022 | 40/40 | 414 h | OK |
| 2023 | 40/40 | 395 h | OK |
| 2024 | 40/40 | 714 h | OK |
| 2025 | 40/40 | 633 h | OK |

**PASS ✓** — v3 plano reproduce v2 exactamente (40 campos, 5 años). El rewrite no rompió nada.

### 1.4 Delta del caso base (v2 → v3)

Caso base del plan (`B_puente_nuclear`: nuclear 7,1 GW, hidro 16,8 GW/34 TWh, bombeo 15 GW/150 GWh, baterías 35 GW/180 GWh, H₂ 22 GW/2.000 GWh):

| Año | LOLE v2 | LOLE v3 | Δ LOLE | EENS v2 (GWh) | EENS v3 (GWh) | Δ EENS |
|---|---|---|---|---|---|---|
| 2021 | 335 | 365 | **+30** | 5.602 | 6.015 | +414 |
| 2022 | 414 | 596 | **+182** | 7.230 | 10.422 | +3.192 |
| 2023 | 395 | 465 | **+70** | 7.402 | 8.221 | +819 |
| 2024 | 714 | 665 | **−49** | 13.539 | 12.235 | −1.304 |
| 2025 | 633 | 590 | **−43** | 10.547 | 9.824 | −723 |

**Peor año: 714 → 665 h (−49 h, −6,9 %).** El informe **exageraba** el déficit del peor año ~7 % (la hidro plana subestimaba la firmeza invernal). **Pero subestimaba el riesgo de sequía:** 2022 pasa de 414 → 596 h (**+44 %**), porque v2 asumía 34 TWh siempre y 2022 fue 17,8 TWh.

**Descomposición (peor año):**

| Variante | LOLE peor año |
|---|---|
| v2 plano, 34 TWh | 714 h |
| v3 solo estacional | 683 h (**−31 h**) |
| v3 solo aportación variable | 701 h (**−13 h**) |
| v3 estacional + variable | 665 h (−49 h) |

Para el titular (año húmedo 2024) **domina lo estacional**; para planificación por sequía domina lo variable. Tiran en direcciones opuestas según el año.

![Caso base: v2 vs v3](graficos/fig_w15_caso_base_delta.png)

---

## 2. Potencial real (con fuentes)

| Palanca | Potencial real | Fuente |
|---|---|---|
| **Hidro convencional nueva** | PNIEC **no prevé incremento**: 14,5 GW en 2030 < ~16 GW actuales. CEDEX/MITECO: **6,7 TWh** técnicamente desarrollables, «parte importante… muy difícil de aprovechar por razones medioambientales o de competencia de usos del agua». | PNIEC 2023-2030 (RD 986/2024); MITECO/CEDEX |
| **Embalses del Ebro** | Los 5 proyectados (**961 hm³**: recrecimientos de Yesa y Santolea; Almudévar, Mularroya, San Pedro Manrique) son para **regadío y abastecimiento, no generación**. El plan de cuenca dice: «**No se contemplan nuevos embalses a futuro**». | CHE, Plan Hidrológico del Ebro 2021-2027 |
| **Bombeo reversible (pipeline)** | **BORALMAC 1+2** (IDAE): 11 proyectos, **~4 GW**, **~50 GWh**, 265 M€ de ayudas, horizonte 2035. Coste de referencia: greenfield 1.100 €/kW; brownfield 800 €/kW. | IDAE 2024 |
| **Bombeo (potencial técnico)** | **~9,4 TWh** (JRC), pero «los emplazamientos más adecuados ya están explotados y los restantes pueden ser menos económicos». | JRC 2013/2024 |

**Consecuencia:** expandir la hidro ×1,5/×2/×3 (sobre 34 TWh) es **físicamente imposible** (solo quedan 6,7 TWh, ×1,2 como máximo). El barrido se limita a **+6,7 TWh** (máximo físico) y al bombeo hasta 2.000 GWh (sensibilidad; el pipeline real es ~50–200 GWh).

---

## 3. Barrido: ¿alguna combinación cumple LOLE ≤ 1,5 h?

Motor v3 (estacional + aportación variable). LOLE = peor año de los 5. Bombeo en GWh de almacenamiento. Hidro = +6.700 GWh (máximo físico).

### 3.1 Sin nuclear

| Renovables | Bombeo 150 (plan) | Bombeo 200 (+BORALMAC) | Bombeo 1.000 | Bombeo 2.000 |
|---|---|---|---|---|
| ×1,0 | 1.080 h | 1.056 h | 880 h | 780 h |
| ×1,2 | 543 h | 529 h | 408 h | 284 h |
| ×1,5 | 212 h | **199 h** | 70 h | 30 h |
| ×1,8 | 63 h | **59 h** | 25 h | **5 h** |

**Ninguna cumple ≤ 1,5 h.** La mejor realista (×1,8 renovables + bombeo 200 GWh + hidro máx.) = **59 h**. Solo con bombeo 2.000 GWh (40× BORALMAC, **irreal por coste y plazo, no por potencial** — JRC permite 9,4 TWh técnicos pero los mejores sitios ya están explotados, los 11 proyectos BORALMAC son ~50 GWh en 265 M€, y escalar a 2.000 GWh sería ~20 GW/10.600 M€ en un plazo de décadas) se baja a 5 h — y aun así **no cumple**.

### 3.2 Con nuclear existente (7,1 GW, flota en puente)

| Renovables | Bombeo 150 | Bombeo 200 | Bombeo 1.000 | Bombeo 2.000 |
|---|---|---|---|---|
| ×1,0 | 553 h | 540 h | 397 h | 301 h |
| ×1,2 | 223 h | 210 h | 139 h | 110 h |
| ×1,5 | 41 h | 37 h | 17 h | 3 h |
| ×1,8 | 16 h | 16 h | 3 h | **0 h ✓** |

Solo **×1,8 renovables + 2.000 GWh bombeo** cumple (0 h), y depende de un bombeo irreal (2.000 GWh: ~20 GW/10.600 M€, plazo décadas, mejores sitios ya explotados) y una sobrecapacidad masiva (×1,8).

![LOLE vs hidro y bombeo](graficos/fig_w15_lole_hidro_bombeo.png)

**Lectura:** la hidro y el bombeo **ayudan** (a ×1,5, el bombeo grande baja de 212 → 30 h), pero **no cierran el hueco**. El cuello de botella es la **duración de la calma** (422–737 h): el almacén tiene autonomía limitada (energía/potencia) y no cubre calmas largas. La solución real es **sobrecapacidad renovable** (reduce la calma) o **nuclear** (base firme).

---

## 4. Emplazamientos reales (capas OpenInfraES)

Análisis con `presas.geojson`, `miteco-agua-aprov-hidro-central.geojson`, `red_natura.geojson` (1.790 espacios) y `lineas_hv.geojson` (220/400 kV).

- **Bombeo existente:** 20 centrales «Reversible» en la capa (1.528 MW declarados; la capa está incompleta — la potencia instalada real de bombeo en España es muy superior). Los **mejores saltos ya están explotados**: Tajo de la Encantada (360 MW, 398 m), Valdecañas (225 MW), Guillena (210 MW, 244 m), Bolarque-II (208 MW, 267 m).
- **Candidatos brownfield** (centrales ≥20 MW, salto ≥100 m, **fuera de Red Natura**): **11 centrales, 487 MW**, de las cuales **5 con red 220/400 kV a <5 km** (Eriste, Llavorsí, Biescas-II, Tabescán Inferior, Compuerto). Conversión a reversible (RDL 8/2023) — recorrido real pero **pequeño** frente a la necesidad.
- **Emplazamientos nuevos:** limitados por Red Natura (1.790 espacios) y por los planes de cuenca (Ebro: sin nuevos embalses). Requieren EIA y, en muchos casos, art. 4.7 de la DMA.

![Comparación de rutas](graficos/fig_w15_rutas_perimetro_comun.png)

---

## 5. Coste y plazo (perímetro común)

| Ruta | LOLE peor año | Coste | Plazo | Nota |
|---|---|---|---|---|
| **Nuclear 25 GW** | 0 h | 255–454 G€ | 11–18 años | Base firme; residuos y licencia |
| **Renovables ×2,2 + almacén** | 0 h | 530–540 G€ | 20–29 años | Viable sin nuclear nueva |
| **Hidro máx. realista** (+6,7 TWh + 200 GWh bombeo + renovables ×1,5) | **199 h** | ~130 G€ (estimado) | 15–25 años | **Falla fiabilidad** |
| **CCGT puente** | 0 h | 9–18 G€ + OPEX (9,5–29,2 G€/año) | 3–5 años | 20–53 MtCO₂/año |

La ruta de hidro es **más barata** que nuclear o ×2,2, pero **no cumple** el estándar (199 h). Para acercarse habría que añadir sobrecapacidad ×1,8 y bombeo masivo, con lo que el coste se dispara y **aun así** no se baja de 5 h sin nuclear.

---

## 6. Veredicto

1. **La ruta de embalses nuevos e hidroexpansión NO sustituye a la nuclear.** Con el potencial físico real (6,7 TWh hidro + ~50–200 GWh bombeo BORALMAC) y renovables moderadas, el LOLE queda en **199–529 h**, órdenes de magnitud por encima de 1,5 h.
2. **Los embalses del Ebro no son una palanca de generación:** son para riego y abastecimiento, y el plan de cuenca excluye nuevos embalses.
3. **El bombeo reversible sí tiene recorrido**, pero limitado: BORALMAC (~50 GWh) y brownfield (~487 MW). El potencial técnico JRC (9,4 TWh) no es económico en su mayor parte.
4. **El reencuadre del informe:** dejar de leerlo como «la nuclear es necesaria» y presentar las rutas **simétricamente**. La nuclear (25 GW) y las renovables ×2,2 + almacén cumplen; la hidro sola no; la CCGT cumple con CO₂. Si la nuclear sigue siendo la más rápida/barata, decirlo con cifra y fuente — no como argumento de autoridad.
5. **Corrección de método:** todos los LOLE/EENS publicados deben recalcularse con v3 (hidro estacional + aportación variable). El peor año baja ~7 % en años húmedos, pero la **sequía sube +44 %**; el informe debe añadir la advertencia de sequía.

---

## 7. Fuentes

- **REE `apidatos`** — `generacion/estructura-generacion?time_trunc=month`, 2021–2025 (hidráulica mensual). Público, sin clave.
- **PNIEC 2023-2030** (RD 986/2024) — objetivos de hidráulica y almacenamiento.
- **MITECO/CEDEX** — potencial hidroeléctrico remanente (~6,7 TWh).
- **CHE — Plan Hidrológico del Ebro 2021-2027** — «No se contemplan nuevos embalses a futuro»; los 5 embalses en construcción son para regadío/abastecimiento.
- **IDAE — BORALMAC 1+2 (2024)** — 11 proyectos, ~4 GW, ~50 GWh, 265 M€; costes 1.100/800 €/kW.
- **JRC** — potencial PHS España ~9,4 TWh (técnico); mejores sitios explotados.
- **BOE-A-2025-14438** — estándar LOLE 1,5 h/año; VOLL 22.879 €/MWh.

---

## 8. Reproducibilidad

| Fichero | Contenido |
|---|---|
| `sim_v3.py` | Motor v3 (hidro estacional por año + aportación variable + expansión). |
| `test_v3.py` | Test de regresión (v3 plano = v2) + descomposición + delta caso base. |
| `sweep_v3.py` | Barrido hidro × bombeo × renovables × nuclear. |
| `figuras_w15.py` | Figuras Aurora v10.10.0 (300 dpi). |
| `hidro_estacional.json` / `hidro_mes_por_anio.json` | Perfil REE mensual y anual 2021–2025. |
| `test_v3_resultado.json` | Regresión PASS + variantes + delta. |
| `sweep_v3_resultado.json` | 64 combinaciones × 5 años. |
| `emplazamientos.json` | Reversibles + candidatos brownfield. |

**Comandos:**
```
python3 test_v3.py      # regresión + delta
python3 sweep_v3.py     # barrido
~/.hermes/cache/scratch/pdfenv/bin/python figuras_w15.py   # figuras
```

*Sin commitear (pendiente OK de David). Sin push.*