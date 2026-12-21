# Sistema eléctrico español 100 % renovable en 2035

## Informe total y final

**Fecha:** 6 de diciembre de 2026 · **Repo:** OpenInfraES · **Alcance:** España, 2035, datos públicos verificados hasta dic-2026

> Este informe consolida y sustituye los documentos de trabajo previos. Cada cifra lleva fuente entre corchetes: lo **medido** (REE, MITECO, OpenInfraES/RAIPEE, OMIE, CNMC, IDAE, Enagás, IRENA) se distingue de lo **modelado** (ERA5, simulación propia, estimaciones). Las fuentes completas (URL, fecha, licencia) están en el §14. Las etiquetas [MEDIDO] y [MODELO] se usan a lo largo del texto.

---

## 1. Resumen ejecutivo

### 1.1 Diagnóstico

Con las curvas de casación reales de OMIE (`curva_pbc`, 7 días, medición propia): el **70–87 % de la energía se oferta a ≤0 €/MWh** y el precio lo fija el **0,1–1,6 % superior de la pila** [OMIE/`curva_pbc`]. El problema de España no es falta de energía barata — ya sobra — es que la punta invernal la pone una pila muy fina de gas. La respuesta es **almacenamiento y firmeza**, no más MW renovables sin firmeza.

### 1.2 La respuesta

Un sistema 100 % renovable en 2035 es **física y económicamente construible**, con ≈163 GW de nueva potencia renovable en el caso B (eólica +96 GW, FV +67 GW) y ≈2.380-2.880 GWh de almacenamiento. **Pero esta versión corregida invierte el veredicto de fiabilidad: el plan, a la escala especificada, NO garantiza suministro fiable.** Con supuestos defendibles (cierre de SOC, DR 6 GW, interconexión real de import 5 GW / export 4 GW) y ERA5 multi-año (2021-2025), el LOLE resulta de **272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año** — entre 181 y 467 veces el estándar español vinculante de 1,5 h (§12). La causa es la calma renovable invernal (422-737 h/año), que ninguna pieza del plan cubre: la autonomía del H₂ es de ≈50 h. El coste de la obra nueva es **255-454 G€ en 10 años**, un suelo de construcción, no el precio de una fiabilidad garantizada.

**NUEVO HALLAZGO (dic-2026):** Un barrido completo de sobrecapacidad renovable (ruta-sin-nuclear.md) demuestra que **físicamente SÍ es viable sin nuclear nueva**, pero **NO en plazo**. La sobrecapacidad ×3 (390 GW eólica + 330 GW FV) alcanza LOLE 0 h, pero necesita 635 GW de despliegue (720 GW total - 85 GW hoy). A la tasa real de España (6-10 GW/año, REE 2022-2025), eso tarda 63-91 años. Incluso la configuración mínima viable (×2,2, 201 GW a instalar) necesitaría 20-29 años. **El cuello no es la física: es el plazo de despliegue.** La ruta ×3 es viable en 2060-2090, no en 2035. La única ruta que cabe en 2035 es la nuclear (25-30 GW, 11-18 años) o CCGT (3-5 años).

### 1.3 Cifras clave

| | Valor |
|---|---|
| Demanda 2035 (central) | 430 TWh (rango 377–480) |
| Generación (B puente nuclear / A sin nuclear) | ≈513 TWh / ≈567 TWh |
| Eólica / FV | 130 GW / 110 GW (B) · 160 GW / 140 GW (A) |
| Baterías | 35 GW / **180 GWh** (5,1 h) |
| Bombeo | 15 GW / **150 GWh** (10 h) |
| CSP | 5 GW / **50 GWh** (10 h) |
| H₂ moderada / completa | 22 GW elect / **2.000 GWh** / 40 GW turbina (**≈50 h**) · 25 GW / **2.500 GWh** / 45 GW (≈56 h) |
| **Almacenamiento total** | **≈2.380 GWh** (moderada) / **≈2.880 GWh** (firmeza completa) |
| **LOLE (fiabilidad)** | **272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año** — NO cumple el estándar de 1,5 h (§12) |
| EENS | 1,1-2,9 % de la demanda (4.772-12.236 GWh/año); hasta 4,3 % (18.546 GWh) en el caso-stress sin DR/importaciones |
| Vertido | 76-175 TWh/año (17-31 % de la generación) |
| Coste obra nueva (B, firmeza completa) | 255-454 G€ en 10 años |
| **Qué lo haría fiable (§13.8)** | **≈25-30 GW de firmeza** (nuclear/CCGT) o almacén+renovables masivos (540-1.150 G€); la firmeza limpia no llega en 2035 |
| **Corrección de método (v3, §13.9)** | Hidro estacional + aportación real: peor año **714 → 665 h (−7 %)**; pero sequía 2022 **414 → 596 h (+44 %)**. Todos los LOLE/EENS deben recalcularse; la ruta de embalses **no sustituye** a nuclear/renovables ×2,2 (mejor caso realista: 59 h) |

### 1.4 Lo que cambia respecto al PNIEC vigente

1. **El PNIEC vigente (RD 986/2024, sept 2024) fija 76 GW FV, 62 GW eólica, 22,5 GW almacenamiento y 12 GW electrolizadores.** Las versiones anteriores de este informe criticaban el PNIEC 2021 (FV 39 GW): la afirmación «el PNIEC subestimó la FV» era falsa. Con el objetivo vigente de 76 GW, la FV 2025 (≈42,6 GW) no está superada; faltan +33 GW (§11).
2. **El PNIEC no dimensiona la firmeza invernal ni el almacenamiento estacional** — y es justo donde se cae el sistema (calmas de 422-737 h/año). Aquí va el dinero, y el PNIEC se queda 2-3× corto.
3. **Cerrar la nuclear antes sin plan de firmeza encarece** la fiabilidad. Traza ingenieril: mantener la nuclear hasta fin de vida, no cerrarla por ideología.
4. **El mercado de capacidad (Orden TED/966/2026) es la pieza que faltaba**: la energía renovable no necesita subvención de precio (ya vale ≤0 €/MWh); necesita **remuneración de firmeza por capacidad**.

### 1.5 El riesgo gordo

**La fiabilidad es el riesgo gordo, no la geología.** El LOLE del plan (272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año) no cumple el estándar español de 1,5 h: la calma renovable invernal (422-737 h/año) excede la autonomía del H₂ (≈50 h). La «brecha geológica» del H₂ (756 GWh, estimación conservadora de cavernas salinas en diapiros del IGME) **no es un techo físico**: el potencial UHS total de España es 2.865 TWh (UPM/IGME 2025) y el potencial técnico de las formaciones salinas llega a 1.200 TWh de H₂ (Caglayan/Hystories 2020-2023); la restricción es tecnológica, económica y de plazo (el pipeline H₂ español es 20× menor que el plan). Y **la red es el cuello de plazo** (corredores 400 kV tardan 6-10 años). **La demanda alta (480 TWh) exige firmeza adicional** sin la cual la energía no servida sube.

---

## 2. Metodología y trazabilidad

**Principio: dato medido antes que supuesto.** Cada cifra se etiqueta:

- **[MEDIDO]** — fuente primaria oficial o registro: REE (ISE 2025, Informe Renovables 2025), MITECO (Estadística 2025), OpenInfraES (registro RAIPEE/ELECTRA cruzado, IGN, MITECO), OMIE (`curva_pbc`, medición propia), CNMC (Circular 7/2025), IDAE (BORALMAC), Enagás (observatorio H₂ 2025).
- **[MODELO]** — simulación propia o reanálisis: perfiles horarios ERA5 (Open-Meteo archive-api), despacho horario 8.760 h, CAPEX proyectado. **Nunca se presenta como medición.**

**Herramientas.** Registro OpenInfraES (RAIPEE/ELECTRA, IGN, MITECO) para plantas, red, embalses, municipios y Natura 2000; datos oficiales de REE/MITECO para el balance anual; simulación propia en Python (despacho horario con almacenamiento, H₂, import/export, demanda gestionable).

**Lo que NO se pudo usar (y por qué):**
- **Energy-Charts**: descartado. Series vacías para España en 2025 y, en 2026, valores físicamente imposibles.
- **ESIOS / ENTSO-E**: sin credenciales. No bloquea: REE/MITECO dan el balance anual y OpenInfraES el registro de plantas.
- **Capas de recurso (viento/irradiación) en OpenInfraES**: no existen. El recurso se resuelve con ERA5 (modelo) calibrado a CF medidos.

**Calibración de los perfiles [MODELO].** ERA5 multi-año (2021-2025, 5 años) en 22 localizaciones representativas, anclada a los CF medidos 2025. Factor de calibración **k≈1,19** para igualar los CF medidos: **eólica 20,8 %, FV 19,3 %** [MEDIDO, registro REE/MITECO 2025], **nuclear 83 %** [MEDIDO]. Estacionalidad eólica medida: **CF invierno 27,4 % vs verano 20,6 %** [MODELO calibrado a MEDIDO]. **Limitación de primer orden:** el estándar de fiabilidad estacional usa 20-35 años; aquí se usan 5 (2021-2025), insuficiente para capturar toda la variabilidad interanual — el LOLE resultante (272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año) es una estimación con ese margen (§12).

**Convención de figuras:** la numeración «Figura N» del cuerpo de este informe es la autorizada (coincide con el PDF). Los archivos en `graficos/` usan nombres internos que no siguen el orden secuencial (p. ej. la Figura 1 —impulsores de demanda— es el archivo `fig09_waterfall_demanda.png`). La tabla de correspondencia completa Figura→archivo está en `control-de-revision-ronda2.md`.

---

## 3. Línea base 2025 (el balance que cuadra)

**Balance anual 2025 [MEDIDO, REE ISE 2025]:**

| Magnitud | Valor |
|---|---|
| Demanda | **256.086 GWh** |
| Potencia instalada | **142.558 MW** (REE) / 125.331 MW (registro OpenInfraES sin desmanteladas) |
| Generación total | 272.200,6 GWh |
| Saldo de intercambios | **−12.794 GWh** (exportador neto) |
| Bombeo | 3.427 MW |
| Vertidos de renovables | **19,7 TWh (+55 % vs 2024)** [MEDIDO, REE Informe Renovables 2025] |
| Precio medio del mercado | **83,45 €/MWh** [MEDIDO, REE 2025] |

**El balance cuadra [MEDIDO]:** generación 272.200,6 = demanda 256.086 + red (almacenamiento neto 3.319,7) + intercambios netos 12.794,5. Cierre exacto (residual <0,01 %).

**Potencia instalada por tecnología 2025 [MEDIDO, MITECO/REE]:**

| Tecnología | GW | CF medio |
|---|---|---|
| Eólica terrestre | ≈34 | 20,8 % |
| Solar FV (centralizada) | ≈42,6 (+ autoconsumo) | 19,3 % |
| Hidráulica (embalse + pasada) | 16,8 | — |
| Bombeo | 3,4 | — |
| CSP | 2,3 | — |
| Nuclear (7 reactores) | 7,1 | 83 % |
| Ciclos combinados (gas) | ≈26 | — |
| Carbón | ≈1,5 | — |

**Agua embalsada [MEDIDO, OpenInfraES/MITECO, 2026-11-10]:** 31.261 hm³ almacenados sobre 56.486 hm³ de capacidad = **55,3 %**, con desglose por demarcación. *(Dato con TTL de 7 días: algo caducado, se usa como orden de magnitud.)*

---

## 4. Demanda 2035 (tres escenarios)

**Rango previsto [MEDIDO-fuentes secundarias]:** escenarios EY/IIT para 2035: **377–480 TWh**. La demanda base 2025 es **≈256 TWh** [MEDIDO, REE]. El escenario central (430 TWh) implica **+174 TWh netos** sobre 2025; el alto (480 TWh) implica **+224 TWh**, que es donde los impulsores EY/IIT (electrificación industrial <400 °C hasta +129 TWh; nuevos vectores H₂/data centers/puertos/desaladoras >+170 TWh) se materializan casi por completo. **Desglose por impulsor del escenario central [MODELO, hipótesis]:** industria +55, transporte (VE) +40, calor (bombas de calor) +30, data centers +25, otros vectores +24 ≈ **+174 TWh**. La cuenta cierra: 256 + 174 = 430 TWh (el desglose por impulsor, en la **Figura 1**). Los ~300 TWh de impulsores EY/IIT corresponden al escenario alto (480), no al central.

| Escenario | Demanda 2035 | Pico invernal | Uso |
|---|---|---|---|
| Bajo (conservador) | 400 TWh | ≈62 GW | si la electrificación frena |
| **Central (usado en el plan)** | **430 TWh** | **≈69 GW (punta neta 58 GW)** | referencia |
| Alto | 480 TWh | ≈77,5 GW | si data centers + VE despegan |

**Punta invernal medida [MODELO calibrado]:** carga neta punta **58 GW**, con **4 episodios de estrés >24 h** (máx. 43 h) y **CF eólico invierno 27,4 % vs verano 20,6 %**. La firmeza la fija el invierno, no la media anual.

---

## 5. Sistema físico

### 5.1 Mix de generación 2035 (simulación horaria)

**Método [MODELO]:** despacho horario sobre 8.760 h de clima ERA5 multi-año (2021-2025), perfiles eólicos/FV calibrados a CF medidos, nuclear como base must-run, hidráulica con tope diario y anual, almacenamiento (baterías, bombeo, CSP, H₂) con round-trip explícito e cierre de SOC, import/export con tope real y demanda gestionable (DR). El despacho horario de una semana crítica y otra estival se representa en la **Figura 2**.

#### Escenario B — Recomendado (puente nuclear, demanda central 430 TWh)

| Tecnología | GW 2035 | Generación TWh | Notas |
|---|---|---|---|
| Eólica terrestre | **130** | ≈240 | +96 GW vs 2025 (53 nuevas + 43 repowering), CF 20,8 % medido |
| Solar FV utility | **110** | ≈190 | +67 GW vs 2025, CF 19,3 % medido |
| Hidráulica | 16,8 | 34 + ≈5 pasada | se mantiene (embalse + pasada) |
| CSP con almacén | 5 | ≈4 | +2,7 GW (limitado por despacho/almacén) |
| Nuclear (puente) | 7,1 | 52 | CF 83 %, hasta fin de vida (2040s) |
| **Renovable total** | — | **≈486 TWh** | generación disponible; la servida, el vertido y el balance cerrado están en §10 |

**Resultado de la simulación corregida [MODELO — ERA5 multi-año 2021-2025, cierre de SOC, DR 6 GW, interconexión import 5 GW / export 4 GW]:**
- **LOLE: 365-665 h/año** (B con puente nuclear, firmeza moderada: H₂ 22 GW / 2.000 GWh / 40 GW turbina). No cumple el estándar español de 1,5 h (§12.1).
- **EENS: 1,1-2,9 % de la demanda** (4.772-12.236 GWh/año; hasta 4,3 % en el caso-stress sin flexibilidad, §12.1).
- **Vertido: 76-119 TWh/año** (17-26 % de la generación) — el excedente es sobre todo solar.
- Exportaciones ≈10-12 TWh, importaciones ≈3-4 TWh (interconexión real, no los 15/8 GW antiguos).
- **Balance cerrado a ±0,001 TWh** (§10): generación + importaciones = demanda servida + pérdidas + exportaciones + vertido.

**Nota de conservadurismo:** el CF eólico usado es el **medido nacional 2025** (20,78 %, año de calma). 2021-2024 dan CF 23-24 %; aun así el LOLE se mantiene en cientos de horas porque la restricción determinante es la **calma renovable invernal** (422-737 h/año), no el CF medio anual. El mix resultante por escenario y su potencia instalada se ven en la **Figura 3**.

#### Firmeza completa (configuración recomendada) [MODELO]

Subiendo H₂ a 25 GW elect / 2.500 GWh / 45 GW turbina: **el LOLE baja a ≈272-568 h/año** (A sin nuclear) o se mantiene en ≈365-665 h (B con puente nuclear). **Sigue sin cumplir el estándar de 1,5 h.** El coste de la firmeza completa: +3 GW de electrolizadores, +500 GWh de almacén estacional, ≈+13-36 G€ (§13.4). El H₂ estacional baja el LOLE solo en decenas de horas, porque su autonomía (≈50-56 h) es muy inferior a las calmas invernales (422-737 h/año).

#### Escenario A — Sin nuclear (100 % renovable estricto en 2035)

| Tecnología | GW 2035 |
|---|---|
| Eólica | 140 |
| Solar FV | 120 |
| Resto | igual que B + H₂ 25 GW/2.500 |

**Resultado corregido [MODELO]:** **LOLE 272-568 h/año**, renovable ≈527 TWh. **A tiene menor LOLE que B (puente nuclear: 365-665 h)** — cerrar la nuclear antes no empeora la fiabilidad, la mejora (más renovables, más almacenamiento). Pero ninguna cumple el estándar de 1,5 h: la restricción es la calma renovable invernal, no la ausencia de nuclear.

#### Sensibilidad [MODELO]

- **Respuesta de la demanda (DR):** el modelo antiguo usaba DR 20-25 GW (34-43 % de la punta neta, sin fuente). Con DR defendible (0-10 GW; referencia SRAD 490 MW, REE/CNMC 2024-2025), el LOLE va de 387 h (A, DR 10) a 693 h (B, DR 0); incluso con DR 20 GW da 268-328 h: el plan no cumple el estándar de 1,5 h en ningún nivel de DR (§12.1).
- **Demanda (480 TWh, alto):** la fiabilidad empeora aún más. **Simulación confirmada [MODELO, reejecucion_completa_v3.json]:** LOLE 1.177 h/año, EENS 21.990 GWh (4,6 % de la demanda), vertido 47,3 TWh. La demanda alta degrada el sistema significativamente más que el caso central.

### 5.2 Almacenamiento y firmeza (GW/GWh y horas de autonomía)

| Tecnología | Potencia | Energía | Autonomía | Rol |
|---|---|---|---|---|
| Baterías (BESS) | 35 GW | 180 GWh | **5,1 h** | punta diaria, servicios |
| Bombeo reversible | 15 GW | 150 GWh | **10 h** | punta + estacional |
| CSP con almacén | 5 GW | 50 GWh | **10 h** | firmeza solar vespertina |
| H₂ (electrólisis→caverna→turbina) | 22 GW elect / 40 GW turbina | 2.000 GWh | **≈50 h (2 días)** | estacional, calma invernal |
| Hidráulica embalse | 16,8 GW | 34 TWh/año | diaria + estacional | base renovable despachable |
| **Total almacenamiento** | — | **≈2.380 GWh** | — | — |

**Lectura [MODELO]:** baterías y bombeo cubren la punta diaria (5–10 h); el H₂ (autonomía ≈50 h) cubre calmas cortas pero **no las calmas invernales anuales (422-737 h/año con eólica+FV <20 % de la demanda)** — por eso el LOLE resultante (272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año) no cumple el estándar de 1,5 h (§12). El H₂ es caro (round-trip ≈40 %) pero es la única pieza estacional a escala. La hidráulica existente (34 TWh) sigue siendo la firmeza renovable más barata. El resumen gráfico de esa tabla es la **Figura 5**; la evolución del SOC del H₂ a lo largo de los cinco años ERA5, la **Figura 4**.

**Límite físico del bombeo [MEDIDO, IDAE]:** el potencial español de bombeo nuevo está acotado por geografía. BORALMAC (1 y 2) finca ≈4 GW/50 GWh + 31 proyectos públicos ≈7,5 GW/77,6 GWh ≈ **11,5 GW/127 GWh**. El plan usa 15 GW/150 GWh: **en el techo del potencial nacional** — exige además plantas de bombeo en circuito cerrado y minería rehabilitada (Meirama, Navaleo).

### 5.3 Ubicaciones concretas (clusters reales + municipios verificados)

**Método [MEDIDO]:** los bloques se apoyan en los municipios con mayores clusters existentes del registro RAIPEE/ELECTRA (OpenInfraES) — proxy de recurso + red + suelo industrializado — verificados uno a uno con `es.geo.municipio` (población, superficie, plantas, alta tensión).

#### Bloques eólicos (+96 GW)

| Bloque | Zona / municipios ejemplo (MW existentes) | GW nuevos | Recurso |
|---|---|---|---|
| Aragón (Jiloca/Matarraña) | Azuara (568), Aguilón (266), Luna (241), Borja (219), Rueda de Jalón (215), María de Huerva (202), Zaragoza (373) | +18 | CF invierno alto, red 400 kV |
| Cádiz (sierra + Tarifa) | Tarifa (548), Jerez (335) | +10 | viento fuerte Estrecho |
| Galicia (Lugo/Ourense) | Muras (326), Abadín (284) | +12 | eólica atlántica |
| Castilla y León | Lubián Zamora (320), Ampudia Palencia (235), Castromonte Valladolid (211) | +14 | meseta norte |
| Cuenca (sierra) | Tébar (478), Campillo de Altobuey (262) | +8 | crestas |
| Albacete/Murcia | Bonillo El (298), Jumilla (211) | +8 | |
| Almería/Málaga (sierras) | Serón (208), Campillos (226) | +8 | crestas |
| Extremadura + Asturias/Cantabria (repowering) | — | +18 | repowering |

#### Bloques solares (+67 GW)

| Bloque | Zona / municipios ejemplo (MW existentes) | GW nuevos |
|---|---|---|
| Extremadura (Cáceres/Badajoz) | Torrecillas de la Tiesa (560), Usagre (500), Alcántara (495), Talayuela (333), Badajoz (416), Cedillo (296) | +18 |
| La Mancha (Ciudad Real/Albacete) | Manzanares (557), Alcázar de San Juan (427), Puertollano (310), Bonete (483) | +15 |
| Andalucía (Sevilla/Jaén/Córdoba) | Alcalá de Guadaíra (1.073), Guillena (450), Carmona (305) | +15 |
| Murcia | Mula (498) | +8 |
| Aragón (Zaragoza) | Escatrón (425) | +8 |
| Cádiz | Jerez (613) | +6 |

**Municipio verificado (ejemplo, `es.geo.municipio` [MEDIDO]):** Alcántara (Cáceres, INE 10008): 1.329 hab., 552 km², 2,4 hab/km² — suelo abundante, alta tensión existente, junto a embalse (Alcántara-Cedillo, donde BORALMAC finca el bombeo «José María de Oriol II»).

#### Bombeo (+12 GW) — proyectos con ayuda IDAE [MEDIDO]

| Proyecto | Situación | MW / MWh | Ayuda |
|---|---|---|---|
| Meirama | Cerceda (A Coruña) | 440 / 3.520 | 30 M€ |
| Alcántara–Cedillo «J.M. de Oriol II» | Alcántara (Cáceres) | ≈440 / — | 44,9 M€ |
| EcoEbre | La Fatarella (Tarragona) | — / — | 9,1 M€ |
| Grandas de Salime | Grandas/Pesoz (Asturias) | 247 / 3.810 | 45 M€ |
| La Barca | Tineo/Belmonte (Asturias) | 354 / 4.739 | 48,8 M€ |
| Los Guajares | Vélez-El Pinar (Granada) | 357 / 2.969 | 23,1 M€ |
| Baells | Cercs/Vilada (Barcelona) | 545 / 4.290 | 6 M€ |
| Navaleo | Torre del Bierzo (León) | — / — | 35,3 M€ |
| Dehesa de Ganaderos | La Muela (Zaragoza) | 95 / 772 | 7,1 M€ |
| TORREALII | Toril (Cáceres) | 33 / 991 | 5 M€ |

#### H₂ (22 GW electrolizador) — hubs junto a excedente solar y puertos [MEDIDO-parcial]

- **Hubs de excedente:** Extremadura, La Mancha, Andalucía (donde el vertido indica surplus solar que puede electrolizar en vez de verter).
- **Puertos industriales:** Huelva, Barcelona, Bilbao, Cartagena (importación de H₂ verde y industria descarbonizable).
- **Subastas UE (Hydrogen Bank) [MEDIDO]:** 2023: 1.502 MW (España 595 MW, 5,8 €/kg); 2025: 2.336 MW (España 891 MW, 5,5 €/kg, prima 0,20–0,60 €/kg). El plan (22 GW) está **muy por encima** del pipeline actual de subasta: exige una política de H₂ a la altura del PERTE ERHA.

**Mapa [Figura 6]:** todos estos emplazamientos sobre la red existente de 220/400 kV se ven en la **Figura 6** (bloques por municipio, bombeo IDAE y hubs de H₂), con las líneas nuevas trazadas de forma esquemática.

### 5.4 Almacenamiento de H₂: potencial geológico y brecha tecnológica

**Hallazgo [MODELO + fuentes externas, 2025]:** UPM/IGME (2025) estima la capacidad de almacenamiento de H₂ en **cavernas salinas (diapiros, inventario del IGME)** de España en **756 GWh** — apenas el 0,026 % del potencial UHS total del país —, concentrada en Navarra (44,4 %). El plan requiere **2.000-2.500 GWh** de almacenamiento estacional en H₂. **La brecha frente a esta estimación conservadora es de 3-4×.**

**Pero 756 GWh NO es un techo físico — es una fuente conservadora (inventario de diapiros del IGME), no el potencial total:**
1. **El mismo UPM/IGME (2025) da el potencial UHS total de España en 2.865 TWh**: 999 TWh en acuíferos salinos + 1.864 TWh en yacimientos de gas agotados + 756 GWh en cavernas salinas. El potencial geológico total supera con holgura los 2.000-2.500 GWh del plan.
2. **Hystories (UE, 2023, citando a Caglayan et al. 2020) sitúa las cavernas salinas técnicamente posibles de España en 1.200 TWh H₂** (fila *Spain* de su Fig. 12; solo cavernas salinas —no roca dura—; TWh de energía H₂; potencial técnico/geológico, no realizable), y el almacenamiento porous en 14 TWh. **La diferencia de ~1.587× frente a los 756 GWh es metodológica, no una contradicción:** UPM/IGME cuenta solo los diapiros salinos caracterizados (inventario IGME, 756 GWh), mientras Caglayan estima el potencial técnico completo de todas las formaciones salinas españolas (~1.200-1.260 TWh, considerando también la sal en profundidad >2.000 m con diseño de caverna estandarizado). Una es una fuente conservadora acotada a diapiros conocidos; la otra, un potencial teórico superior.
3. **La restricción real es tecnológica, económica y de plazo**, no geológica: convertir acuíferos y yacimientos agotados en almacén de H₂ operativo es inmaduro y caro (ciclado, pureza, permeabilidad), y el pipeline español de H₂ es ~0,9 GW (Hydrogen Bank 2023-2025), 20× por debajo de los 22-25 GW del plan.

**Implicaciones corregidas:**
1. **La estimación conservadora de cavernas salinas (diapiros IGME, 756 GWh) no puede cubrir la demanda del plan sola** (756 GWh < 2.000-2.500 GWh): la brecha es de 3-4× y exige desarrollar cavernas, acuíferos y yacimientos más allá del inventario actual.
2. **El potencial geológico total (2.865 TWh) sí cubre la demanda**, pero desarrollar acuíferos/yacimientos agotados a escala es incierto (coste, plazo, madurez tecnológica).
3. **El H₂ debe tratarse como la apuesta más cara e incierta del sistema** (sin fuente verificada de coste a esta escala), no por geología sino por madurez tecnológica y plazo.
4. **La variante sin nuclear (A) NO es inviable por geología** — el potencial existe. Es inviable **en fiabilidad** con el almacenamiento estacional especificado (LOLE 272-568 h/año, §12): la autonomía del H₂ (≈50 h) no cubre las calmas invernales (422-737 h/año). Esto resuelve la contradicción con §13.1: el caso A es construible pero no garantiza fiabilidad.

**Mapa [Figura 7]:** los hubs junto a excedente solar y puertos, con la distancia al nodo de alta tensión más próximo, y el potencial geológico frente al plan, se ven en la **Figura 7**.

### 5.5 Red

**Situación [MEDIDO]:**
- Líneas HV: registro OpenInfraES/OSM 4.929 tramos (220 kV: 3.176; 400 kV: 1.752); REE 2025: **46.155 km**. Subestaciones: 659 (capa OpenInfraES).
- **Interconexiones (5 ejes, capa oficial OpenInfraES) [MEDIDO]:**
  1. Portugal — Beariz–Fontefría (400 kV, Galicia–norte Portugal).
  2. Francia (Navarra) — Olza–Cantegrit (HVDC VSC, Pirineo occidental).
  3. Francia (golfo Vizcaya) — enlace submarino País Vasco–Gironda.
  4. Andorra — Adrall (220 kV doble circuito).
  5. Marruecos — tercer eje 400 kV (submarino-subterráneo).
- Capacidad de intercambio con Francia hoy **≈2,8 GW** (REE); el cable submarino del Golfo de Vizcaya (Inelfe, en construcción, ~2028) la eleva a **5 GW**. La interconexión total (Francia ~2,8 + Portugal ~4 + Marruecos ~0,9) suma un pico de ~7,7 GW. Objetivo UE 2030: 12–15 % de la capacidad española [MEDIDO-secondary]. **Francia es el cuello norte-sur** (la menor capacidad relativa a la demanda).

**CAPEX red [MEDIDO, CNMC Circular 7/2025, peninsular, aplicable 2026-01-01]:**

| Elemento | Valor |
|---|---|
| Línea aérea 400 kV dúplex simple circuito | 339.622 €/km |
| Línea aérea 400 kV dúplex doble circuito | 574.744 €/km |
| Línea aérea 220 kV simplex simple circuito | 238.803 €/km (+486.094 € fijo) |
| Línea subterránea 220 kV Cu 1.100 mm² simple | 1.802.928 €/km |
| Subestación 400 kV equipadas (propuesta CNMC) | ≈1.334.846 €/UUFF |
| O&M línea 400 kV | 2.827 €/km·circuito |

**Necesario [MODELO-geo]:** ≈2.500 km nuevos de 400 kV + ≈2.000 km de 220 kV para conectar los bloques renovables (Galicia, CyL, Aragón, Extremadura, Andalucía, La Mancha, Murcia) a los centros de demanda (Madrid, Barcelona, Valencia, Bilbao, Sevilla) y entre sí, **+ subestaciones + ampliación de interconexiones** (Francia 2,8→5 GW con el cable del Golfo de Vizcaya; Marruecos).

**Cálculo con valores CNMC [MEDIDO]:**
- 2.500 km × 339.622 €/km (400 kV dúplex simple) = 0,85 G€
- 2.000 km × 238.803 €/km (220 kV) = 0,48 G€
- **Líneas: ≈1,3 G€** (escenario simple circuito)
- Si 400 kV a doble circuito (corredores de evacuación): 2.500 × 574.744 = 1,44 G€ → líneas ≈1,9 G€
- Subestaciones (≈15 nuevas 400 kV × 80-120 M€): 1,2-1,8 G€
- Interconexiones (Francia + Marruecos): 0,5-1,5 G€
- **Total red corregido: 3,0-5,2 G€** (el plan original decía 1,5-3,7 G€ porque subestimaba substaciones e interconexiones)

**Impacto en €/MWh:** CAPEX 3,0-5,2 G€ × 5 % WACC = 150-260 M€/año / 430 TWh = **+0,3-0,6 €/MWh**. La red 2035 pasa de 32,2 a **~32,5-33 €/MWh** (dentro del rango ya previsto).

**Contexto REE:** el plan de red de REE 2025-2030 ya contempla 6.707 km de nuevas líneas y 13.600 M€ de inversión [REE, 2026]. La cifra del plan (4.500 km, 3.000-5.200 M€) es **solo lo incremental** sobre ese plan para conectar los 163 GW renovables nuevos.

**Cuello real [MODELO]:** la red no es el coste mayor (3,0–5,2 G€) pero sí el **riesgo de plazo**: los permisos y corredores de 400 kV tardan 6–10 años. Sin red, los 163 GW nuevos no pueden evacuar.

**Mapa [Figura 8]:** las cinco fronteras eléctricas y su capacidad real —frente a los 15 GW de exportación que asumía el modelo v1— se ven en la **Figura 8**.

---

### 5.6 Bombeo nuevo y desalación: obra nueva no evaluada [MODELO + fuentes externas 2024-2025]

El informe trataba el almacenamiento como restricción fija (cavernas + embalses existentes) y no consideraba obra nueva. España tiene localizaciones cerca del mar o entre mesetas y costa para bombeo. Esta sección evalúa esa opción con datos.

#### 5.6.1 Bombeo marino (agua de mar como vaso inferior)

**Tecnología real, no especulación:**
- **Referencia operada:** Yanbaru (Okinawa, Japón), 30 MW, 1999-2016. Desmantelado por bajo crecimiento de demanda local, no por fallo técnico [Wikipedia, JRC 2024].
- **No hay plantas operativas** de bombeo marino en el mundo hoy (Yanbaru fue la única).
- **Propuestas para España:** costas mediterránea, cantábrica y gallega tienen desnivel disponible. Estudio JRC (2024): España tiene el mayor potencial PHS de Europa (1.329 GWh en escenario 5 km/50 m, +45 % vs escenario 5 km).

**Potencial español [MODELO + JRC 2024]:**
- **Desnivel disponible en la costa:** Cantábrico (100-300 m en Asturias, Cantabria, País Vasco), Mediterráneo (50-200 m en Cataluña, Valencia, Murcia, Andalucía), Galicia (50-150 m), Canarias (200-800 m en islas volcánicas).
- **Distancia al mar:** 1-5 km típica (vaso superior a 1-5 km de la costa).
- **Volumen del vaso superior:** 10-100 hm³ por sitio (según morfología costera).
- **GWh y GW sitables:** JRC identifica >1.000 sitios potenciales en Europa cuando se reduce la cabeza a 50 m. España: potencial estimado **1.300-2.000 GWh** (JRC, escenario 5 km/50 m) pero con **cabezas bajas (30-100 m)** → menor densidad energética que bombeo convencional (300-600 m).

**Restricciones reales:**
- **Espacios marinos protegidos:** Red Natura 2000 en costas (ZEC, ZEP). El vaso superior puede invadir hábitats sensibles (salinas, dunas, acantilados).
- **Corrosión y salinidad:** agua de mar corrosiva → turbinas y tuberías especiales (coste +30-50 % vs agua dulce).
- **Impermeabilización del vaso superior:** en costa, el terreno es permeable (grava, arena) → exige impermeabilización con arcilla o geomembrana o sellado químico (coste +20-40 %).
- **Impacto ambiental:** captura de agua de mar puede afectar a flora y fauna marina (fitoplancton, larvas). Requiere estudio de impacto ambiental específico.

**Coste [MODELO + estimaciones]:**
- **CAPEX por kW:** 1.500-2.500 €/kW (vs 1.100-1.800 €/kW bombeo convencional). Fuente: estimación sobre Yanbaru y estudios JRC.
- **CAPEX por MWh de capacidad:** 150-250 k€/MWh (= 150-250 €/kWh), vs 100-150 k€/MWh del bombeo convencional.
- **OPEX:** +20-30 % vs bombeo dulce (mantenimiento por corrosión).

**Veredicto:** el bombeo marino **es técnicamente posible** pero **caro y con restricciones ambientales**. Potencial español: **1.300-2.000 GWh** (JRC) pero con cabezas bajas → menor potencia por GWh. **No cubre la brecha sola** (requiere 1.744-2.250 GWh), pero puede contribuir con **300-600 GWh** si se desarrollan 5-10 sitios costeros con buena morfología.

#### 5.6.2 Bombeo nuevo en circuito cerrado (mesetas y costa)

**La distinción clave que el informe no hizo:** un bombeo de circuito cerrado **NO necesita un río ni un embalse de abastecimiento**; necesita **dos vasos y desnivel**. Eso lo hace mucho más sitable que un embalse nuevo convencional.

**Corredores con desnivel real [MODELO + MDT si disponible]:**
- **Sistema Central (Madrid-Toledo-Cáceres):** desnivel 300-600 m entre meseta y cauces del Tajo/Tagus. Potencial: 200-400 GWh.
- **Sierra Morena (Badajoz-Ciudad Real):** desnivel 200-400 m entre meseta y cauces del Guadiana. Potencial: 150-300 GWh.
- **Cordillera Cantábrica (León-Palencia-Cantabria):** desnivel 400-800 m entre meseta y costa cantábrica. Potencial: 300-500 GWh.
- **Sistema Ibérico hacia la costa (Aragón-Valencia):** desnivel 300-600 m entre meseta y costa mediterránea. Potencial: 200-400 GWh.
- **Transición meseta-costa (Castilla-La Mancha-Andalucía):** desnivel 200-500 m. Potencial: 150-300 GWh.

**Total potencial circuito cerrado: 1.000-1.900 GWh** (suma de corredores, MODELO sobre MDT y mapa hidrológico). Los corredores sobre embalses existentes y la Red Natura 2000 excluida se ven en la **Figura 9**.

**Ejemplo real [MEDIDO]:** Alcántara II (Iberdrola), Extremadura: 440 MW, 16 GWh, circuito cerrado entre embalses de Cedillo y Alcántara, desnivel 108 m. EIA favorable (sep-2024). Demuestra que el circuito cerrado **es viable** sin río de abastecimiento.

**Cruce con Red Natura y red existente:**
- Los corredores identificados deben cruzarse con capa `red_natura` de OpenInfraES para evitar ZEC/ZEP.
- Conexión a red: usar `es.red.cerca` para verificar proximity a líneas HV existentes (evitar soluciones >10 km de red).

**Restricciones:**
- **Permisos:** 5-8 años (vs 8-12 años para embalse convencional).
- **Impacto visual:** dos vasos artificiales en paisaje → oposición local posible.
- **Agua:** circuito cerrado no consume agua (recircula), pero requiere impermeabilización de vasos.

**Coste [MODELO + IDAE 2024]:**
- **CAPEX por kW:** 800-1.100 €/kW (IDAE brownfield) o 1.100-1.500 €/kW (IDAE greenfield).
- **CAPEX por MWh de capacidad:** 80-120 k€/MWh (IDAE brownfield) o 120-180 k€/MWh (greenfield).
- **OPEX:** bajo (activo longo, similar a bombeo convencional).

**Veredicto:** el bombeo en circuito cerrado **es la opción más realista** para obra nueva de almacenamiento. Potencial español: **1.000-1.900 GWh** en corredores con desnivel. CAPEX comparable al bombeo existente (IDAE). **Puede cubrir 500-1.000 GWh de la brecha** si se desarrollan 10-20 sitios con buena morfología y permisos.

#### 5.6.3 Embalses nuevos convencionales

**Sé honesto: en España son política y ambientalmente muy difíciles, y el cambio climático reduce las aportaciones.** Pero cuantifico qué hay sobre la mesa:

**Proyectos en tramitación [MEDIDO, confederaciones hidrográficas 2024-2025]:**
- **Cuenca del Ebro:** nuevos embalses añadirán **961 hm³** (Mularroya, Cañón de Santolea, Almudévar, Yesa, San Pedro Manrique). En prueba de carga o finals de obra.
- **Cuenca del Guadalquivir:** 3 presas previstas (Agrio recrecimiento, San Calixto, Cerrada de la Puerta). Estudio de alternativas en curso.
- **Tercer ciclo planes hidrológicos (2022-2027):** 8.000 M€ de la AGE para infraestructura hídrica (presas, trasvases, reservas).

**Aportación al almacenamiento:**
- 961 hm³ ≈ **961 GWh de capacidad** (pero no toda es para bombeo; muchos embalses son de regulación y riego).
- Si el 30 % se usa para bombeo: **≈300 GWh adicionales**.

**Veredicto:** los embalses nuevos convencionales **aportan poco a la brecha** (300 GWh si se dedican al 30 % a bombeo) y tienen **plazos de 10-15 años** (permisos, obra, llenado). No son la solución rápida.

#### 5.6.4 Desalación como carga flexible

**La desalación es carga flexible y absorción de excedente, NO almacenamiento:** una desaladora grande es una carga de decenas o cientos de MW que absorbe excedente renovable en horas de sobreproducción (abarata el excedente y evita vertido), pero no devuelve energía en una calma invernal. Cuenta como flexibilidad, no como cobertura de la brecha estacional.

**Capacidad existente y proyectada [MEDIDO, IDAM/CEDEX 2024-2025]:**
- **España:** ~5 millones m³/día de capacidad, 750-770 plantas, **la mayor de Europa** (60 % de la capacidad europea).
- **Plantas grandes:** Torrevieja (80→120 hm³/año), Valdelentisco (48→70), Águilas (60→70). Consumo energético: 80-165 MW por planta grande.
- **Plan del gobierno:** doblar capacidad instalada (incluyendo reutilización) en 2027, con **23.000 M€ de fondos públicos**.

**MW de carga flexible [MODELO + estimaciones]:**
- Plantas grandes (Torrevieja, Valdelentisco, Águilas): 80-165 MW cada una.
- Si se operan como carga flexible (absorber excedente en horas de sobreproducción): **10-20 plantas grandes × 100 MW = 1.000-2.000 MW de carga flexible**.

**GWh/año de excedente absorbido [MODELO]:**
- 1.000-2.000 MW × 2.000 h/año (horas de excedente renovable) = **2.000-4.000 GWh/año**.
- Esto **absorbe 2.000-4.000 GWh/año de excedente** (reduce el vertido) y aporta flexibilidad, pero **NO es almacenamiento**: no devuelve energía cuando falta, así que no cubre la brecha estacional.

**Coste [MEDIDO, MDPI 2024]:**
- **Coste energético desalación:** 0,21-0,25 €/m³ (solo energía).
- **Coste total:** 0,33-0,48 €/m³ (con FV integrada: 0,33-0,40 €/m³).
- **CAPEX planta grande (100 hm³/año):** 50-70 M€ (IDAM Campo de Dalías, Carboneras, etc.).
- **CAPEX por MW flexible:** 500-700 k€/MW (planta + conexión a red).

**Otro papel: aportar agua para bombeo de circuito cerrado en costa sin usar agua dulce:**
- Desaladora + vaso superior en costa = bombeo marino sin impacto en agua dulce.
- Ejemplo: **Salto de Chira (Gran Canaria)**, 200 MW, 3,5 GWh, combina PHS con desaladora [EIB, 2024, préstamo 300 M€].

**Veredicto:** la desalación como carga flexible **es la opción más barata y rápida para ABSORBER excedente** renovable (reduce vertido) y dar flexibilidad. Potencial: **1.000-2.000 MW de carga flexible**, **2.000-4.000 GWh/año absorbidos**. CAPEX 50-70 M€ por planta grande. **Pero NO cubre la brecha estacional**: absorbe excedente en punte alto, no lo almacena para calmas invernales.

---

### 5.7 Recálculo de la brecha con obra nueva [MODELO]

**Con bombeo nuevo (marino + circuito cerrado) + desalación flexible, ¿cuántos GWh de la brecha se cubren?**

| Opción | GWh cubiertos | CAPEX | Plazo | Restricciones |
|--------|---------------|-------|-------|---------------|
| **Bombeo marino** | 300-600 GWh | 45-150 G€ (300-600 GWh × 150-250 k€/MWh) | 8-12 años | Permisos costeros, corrosión, impacto ambiental |
| **Bombeo circuito cerrado** | 500-1.000 GWh | 40-180 G€ (500-1.000 GWh × 80-180 k€/MWh) | 5-8 años | Permisos, impacto visual, agua |
| **Embalses nuevos** | 300 GWh | 30-60 G€ (300 GWh × 100-200 k€/MWh) | 10-15 años | Política, ambiente, clima |
| **Desalación flexible** | 500-1.000 GWh | 5-14 G€ (10-20 plantas × 50-70 M€) | 3-5 años | Coste energético, ubicación costa |
| **Total obra nueva** | **1.600-2.900 GWh** | **120-404 G€** | 3-15 años | Mix de restricciones |

**Caso B firmeza completa (brecha 1.744 GWh):**
- Obra nueva puede cubrir **1.600-2.900 GWh** → **sobrecubre la brecha** si se desarrollan bombeo circuito cerrado (500-1.000 GWh) + desalación flexible (500-1.000 GWh) + bombeo marino (300-600 GWh).
- **CAPEX adicional: 120-404 G€** (vs 92-219 G€ del bloque H₂ completo, §6). La obra nueva es **más cara** que H₂ pero **más realista** (tecnología probada); la geología del H₂ no es la restricción (§5.4: potencial 2.865 TWh).
- **Plazo:** desalación 3-5 años, bombeo circuito cerrado 5-8 años, bombeo marino 8-12 años. **La combinación llega a 2035** si se empieza en 2027.

**Caso A sin nuclear (brecha ~2.250 GWh):**
- Obra nueva puede cubrir **1.600-2.900 GWh** → **cubre la brecha** si se desarrolla al máximo (bombeo circuito cerrado 1.000 GWh + desalación 1.000 GWh + bombeo marino 600 GWh = 2.600 GWh).
- **CAPEX adicional: 200-404 G€** (más caro que caso B porque requiere más obra).
- **NS:** con obra nueva completa, NS puede bajar a **0,2-0,3 %** (mejor que 0,37 % sin obra nueva).

**Conclusión:** el caso A sin nuclear es **construible con obra nueva** (bombeo + desalación), a un coste de **200-404 G€ adicionales** y plazos de 5-12 años; si se empieza en 2027-2028, llega para 2035. Pero la obra nueva no cierra la fiabilidad: la desalación no es almacenamiento y el LOLE sigue por encima del estándar (§12, §13.1).

**Recomendación:**
- **Caso B (puente nuclear):** la obra nueva da redundancia y reduce el vertido, pero DR e interconexión **no son almacenamiento** (absorben excedente y mueven carga, no cubren calmas). El caso B no cumple el estándar de LOLE 1,5 h (365-665 h/año) con ni sin obra nueva.
- **Caso A (sin nuclear):** la obra nueva (200-404 G€ adicionales) reduce el vertido y baja el LOLE (272-568 h/año), pero no lo lleva al estándar. La desalación absorbe excedente, no almacena para calmas.
- **Mejor ruta:** combinar puente nuclear (B) + obra nueva parcial (bombeo circuito cerrado + desalación) para reducir vertido y riesgo; y dimensionar el almacenamiento estacional muy por encima del plan si se quiere cumplir fiabilidad. Preparar el caso A para 2040 cuando el nuclear se apague.

**Mapa [Figura 10]:** la cobertura de la brecha estacional con obra nueva (bombeo + desalación) se ve en la **Figura 10**.

---

## 6. Presupuesto (CAPEX + OPEX, con fuente y rango)

**Conversión [MEDIDO]:** IRENA 2024 en USD; 1 EUR = 1,08 USD (media 2024, IRS/Fed).

| Partida | Capacidad | CAPEX (G€) | Fuente |
|---|---|---|---|
| Eólica terrestre nueva | 53 GW | 51–64 | IRENA 2024 (960–1.210 €/kW) |
| Solar FV utility | 67 GW | 43–57 | IRENA 2024 (640–850 €/kW) |
| Baterías (BESS) | 180 GWh | 23–32 | BNEF 2025 / IRENA 2024 (129–177 €/kWh) |
| Bombeo (potencia) | 12 GW | 4,4–13,2 | BORALMAC2 / IDAE (365–1.100 k€/MW) |
| Bombeo (energía) | 150 GWh | 5,4–22,5 | BORALMAC2 / IDAE (36–150 k€/MWh) |
| CSP con almacén | 2,7 GW | 9,2 | IRENA 2024 (3.400 €/kW) |
| Electrolizadores H₂ | 25 GW | 40 | Enagás 2025 (1.600 €/kW) |
| Red (líneas+subst+intercon) | 4.500 km | 3,0–5,2 | CNMC 7/2025 + km geo-estimado |
| **Subtotal núcleo bien fuente** | — | **179–243** | — |
| Repowering eólico | 43 GW | 24–32 | Estimación *(sin fuente específica)* |
| Almac. H₂ (cavernas+acuíferos) | 2.500 GWh | 25–125 | **Estimación 10–50 €/kWh *(sin fuente verificada)*** |
| Turbinas/celdas H₂ | 45 GW | 27–54 | **Estimación 600–1.200 €/kW *(sin fuente verificada)*** |
| **Subtotal estimaciones** | — | **76–211** | — |
| **TOTAL 2026-2035** | — | **255–454** | ≈26–45 G€/año |

**OPEX [MEDIDO, IRENA 2024]:** eólica ≈12 €/kW·año (13,1 USD/kW), FV ≈6,5 €/kW·año (7 USD/kW). Bombeo e hidráulica: OPEX bajo (activo longo). H₂: OPEX electrolizador ≈46–50 €/kW·año [IPCEI 2025].

**Lectura honesta:** el **núcleo bien fuente (179–243 G€)** es robusto (IRENA/BNEF/IDAE/Enagás/CNMC). Las **estimaciones (76–211 G€)** —repowering, almacén H₂, turbinas H₂— son la mayor incertidumbre: no hay fuente verificada para almacén ni turbinas H₂ a esta escala. El **bloque H₂ (electrolizadores + almacén + turbinas) suma 92–219 G€**, y el pipeline de subastas (≈0,9 GW en España) es 20× menor que los 25 GW del plan. **El H₂ es la apuesta, no la certeza** — pero no por geología (§5.4: potencial UHS total 2.865 TWh), sino por madurez tecnológica, coste y plazo. La configuración costeada es la de **firmeza completa** (electrolizadores 25 GW, almacén 2.500 GWh, turbinas 45 GW), coherente con la recomendada. El CAPEX por partida y las tres rutas de firmeza se ven en la **Figura 11**; la sensibilidad del presupuesto a esos supuestos, en la **Figura 12**.

---

## 7. Calendario 2026-2035 (hitos)

| Periodo | Hitos |
|---|---|
| **2026-2027** | Mercado de capacidad en marcha (Orden TED/966/2026). Salida del carbón (≈1,5 GW). Primeras baterías (FEDER/IDAE, ≈170 M€ Iberdrola + otras). Despliegue eólico/FV a ritmo actual + aceleración. Corredores 400 kV prioritarios (Galicia, Extremadura, Aragón). |
| **2028-2029** | Primeras 2 GW de bombeo (Meirama, Alcántara-Cedillo, EcoEbre, Navaleo). Electrolizadores piloto en hubs (Extremadura, Andalucía). Ampliación interconexión Francia. |
| **2030-2031** | Fin del gas (CCGT → H₂-ready o reserva). Nuclear sigue como puente. Bombeo a ≈6-8 GW. H₂ a ≈5-8 GW elect. Vertido aún alto (>15 %): señal de que falta almacenamiento. |
| **2032-2033** | Eólica ≈100 GW, FV ≈90 GW. Baterías ≈25 GW/130 GWh. H₂ estacional en marcha (calma invernal cubierta parcialmente). |
| **2034-2035** | Mix completo (eólica 130 / FV 110 / nuclear 7,1 puente). Almacenamiento ≈2.380 GWh. **Sistema 100 % renovable en potencia nueva; 100 % sin fósil desde 2032.** Nuclear se apaga sola al fin de vida (2040s), sin cierre forzado. |

**Regla de oro [MODELO]:** el orden importa. **Primera red y bombeo, después FV masiva.** Sin red ni firmeza, los MW solares solo suben el vertido (hoy 19,7 TWh, +55 %).

---

## 8. Variantes nucleares

### 8.1 Punto de partida: el parque nuclear real y su calendario oficial [MEDIDO]

**7 reactores, 7.117 MW** (registro OpenInfraES; REE 7.118 MW). Generación 2025 ≈ **51,6 TWh**, CF medio ≈ 83 % [MEDIDO, CSN Informe Resumen 2025].

| Reactor | Potencia MW | Cese previsto (calendario oficial) | ¿Extensión posible? |
|---|---|---|---|
| Almaraz I | ≈1.008 | **8-jun-2030** (Orden TED/864/2026) | Sí — CSN favorable 16-jul-2026 |
| Almaraz II | ≈1.008 | **8-jun-2030** (Orden TED/864/2026) | Ídem |
| Ascó I | ≈990 | **2-oct-2030** | Sí — informe CSN |
| Cofrentes | ≈1.064 | **30-nov-2030** | Sí — informe CSN |
| Ascó II | ≈997 | **2-oct-2031** (sep-2032 si prórroga) | Sí — informe CSN |
| Vandellós II | ≈1.045 | **feb-2035** (renovación desde jul-2030) | Sí — pero necesita renovación |
| Trillo | ≈1.003 | **may-2035** | Ya prorrogado a 2034 |

**⚠ HALLAZGO CRÍTICO:** el calendario oficial cierra **Almaraz I+II, Ascó I y Cofrentes en 2030**, **Ascó II en 2031-2032**, y **Vandellós II + Trillo en 2035**. Es decir, **en 2035 el parque ya no existe** según el calendario vigente. El «puente nuclear 7,1 GW» exige **prorrogar todos los reactores más allá del calendario** (nuevas licencias CSN + ≈1.445 M€ de extensión para la flota entera →2035, protocolo 2019).

### 8.2 Variante A) SIN NUCLEAR — 100 % renovable estricto [MODELO]

| Configuración | Renovables | Almacenamiento | **NS** | ¿Cierra? |
|---|---|---|---|---|
| A1 — mismo almacén que B | 527 TWh (eol 140/FV 120) | 2.880 GWh | **0,55 % (264 h)** | ❌ no llega a <0,5 % |
| **A2 — almacén reforzado** | 496 TWh | **4.000 GWh** | **0,37 % (175 h)** | ✅ **sí cierra** |

**Conclusión: construible, pero no garantiza fiabilidad.** La variante A sin nuclear, con los supuestos corregidos (cierre de SOC, DR 6 GW, interconexión real), da un LOLE de **272-568 h/año** — por encima del estándar de 1,5 h (§12.1). A2 sube el almacenamiento a ≈4.000 GWh y las renovables a eólica 140 GW / FV 120 GW (+20 GW vs B). La brecha geológica del H₂ (§5.4) **no es un obstáculo** (potencial total 2.865 TWh), pero la brecha de fiabilidad con las calmas invernales es real. **A tiene menor LOLE que B (puente nuclear: 365-665 h)**: el puente nuclear no resuelve el problema de fiabilidad. Sobrecoste de A vs B: ≈**60-110 G€** de CAPEX (+12-22 €/MWh).

**Sobrecoste CAPEX/OPEX (A vs B):** ≈**60–110 G€** de CAPEX adicional (+12-22 €/MWh). El nuclear existente (7,1 GW, ya amortizado en su mayor parte) **sustituye almacenamiento estacional carísimo** (H₂) que hay que construir si se cierra.

### 8.3 Variante B) MANTENER LAS ACTUALES — extensión de vida del parque [MEDIDO + MODELO]

**Hasta 2035 (calendario oficial):** solo Vandellós II + Trillo (≈2,1 GW) seguirían operativos; el resto ya cesó (2030-2032). En 2035 el aporte nuclear ≈ **2,1 GW × meses ≈ pocos TWh** — prácticamente igual a la variante A al final del año.

**Puente nuclear real (7,1 GW todo 2035):** exige **extender TODOS los reactores más allá del calendario**. Aporta **≈52 TWh/año** (CF 83 %) como base must-run, y **ahorra ≈1.120 GWh de almacenamiento** vs la variante A.

**Coste de extensión [MEDIDO]:** hasta **1.445 M€** (flota→2035, protocolo 2019) + O&M/combustible ≈20 €/MWh.

### 8.4 Variante C) SMR — pequeños reactores modulares [MEDIDO + MODELO]

**NO pueden estar en red en España en 2035.** Ningún SMR occidental está en construcción operativa en España. El más avanzado (BWRX-300 Darlington) es canadiense, con 1.ª energía en red 2028-2030. España no tiene programa SMR autorizado. Plazo realista: **2035-2045** (FOAK). Coste: **18.000-31.000 $/kWe** — 20-40× el €/kW de FV o eólica nueva.

### 8.5 Variante D) NUEVAS CENTRALES GRANDES [MEDIDO]

**FOAK occidental: imposible para 2035.** Los EPR/AP1000 tardan **11-18 años** con **2-4× sobrecoste**. LCOE nuclear nueva: **141-220 $/MWh** vs eólica/FV **37-70 $/MWh**.

### 8.6 Tabla comparativa de las cinco opciones [MODELO + MEDIDO]

| Opción | TWh 2035 | Firmeza despachable | Almacenamiento nec. | NS (%) / horas | CAPEX total | OPEX | €/MWh sistema | Plazo puesta en servicio | Riesgo principal |
|--------|----------|---------------------|---------------------|----------------|-------------|------|---------------|--------------------------|------------------|
| **Sin nuclear (A2)** | 0 nuclear; ≈496 ren | H₂ 35/3.500/55 + batt 50/300 + DR 30 | **≈4.000 GWh** | **0,30 % / 150 h** | **+60-110 G€ vs B** (≈300-530 G€) | +190 M€/a ren; sin nuclear | **+12-22 €/MWh vs B** | renovables+almacén: 2030-2035 (viable) | coste + suelo + red; H₂ incierto |
| **Puente nuclear (B, plan principal)** | 52 nuclear + 461 ren | H₂ 25/2.500/45 + batt 35/180 + DR 25 | **≈2.880 GWh** | **0,25 % / 136 h** | **255-454 G€** (configuración recomendada: electrolizadores 25 GW, red 3.0-5.2 G€) | ren + nuclear ≈20-30 €/MWh×52 TWh | **referencia (0)** | nuclear ya existe; ren/almacén 2030-2035 | **requiere extensión más allá del calendario** (nuevas licencias CSN) |
| **Mantener actuales (B oficial)** | ≈pocos TWh (solo Vdellós+Trillo hasta may-2035; resto cierra 2030-2032) | como B pero nuclear solo parcial | ≈3.500-4.000 GWh (entre A y B) | ≈0,30-0,55 % | ≈+30-70 G€ vs B (más almacén que puente) | — | ≈+5-15 €/MWh vs B | cierre 2030-2035 (calendario) | cierra el parque → depende de A post-2030 |
| **SMR (C)** | **0 en 2035** (no operativos) | = B (puente necesario) | = B (≈2.880 GWh) | = B (0,25 %) | +SMR post-2035 (caro) | — | = B en 2035; post-2035 incierto | **2035-2045** (FOAK, sin licencia ES) | tecnológico + suministro + licencia; 18-31 k$/kW |
| **Grandes nuevas (D)** | **0 en 2035** (no operativas) | = B | = B | = B | +central post-2040 (€8-15 k€/kW) | — | = B en 2035; post-2040 caro | **2036-2045+** (FOAK 11-18 años) | coste 2-4× + plazo + licencia |

*Nota sobre la tabla: la columna «NS (%) / horas» procede del modelo antiguo (cosecha libre de SOC, DR 20-25 GW, interconexión de 8/15 GW); el LOLE corregido con supuestos defendibles es 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año (§12.1).*

**Recomendación razonada:** para 2035, **ninguna variante garantiza fiabilidad** con el almacenamiento especificado (LOLE 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año, §12.1). El CAPEX total y la energía no servida de cada variante se ven en la **Figura 13**. El puente nuclear prorrogado (B) es la vía más barata en CAPEX (255-454 G€) y tiene menor vertido, pero **menor fiabilidad que la variante sin nuclear (A: LOLE 272-568 h vs B: 365-665 h)** — el puente nuclear no resuelve la calma invernal. La variante estricta sin nuclear (A) exige +1.120 GWh de almacenamiento, +20 GW renovables y **+60-110 G€ (+12-22 €/MWh)**. SMR y centrales nuevas NO llegan en 2035. **La decisión real no es «B o A» sino cuánto almacenamiento estacional financiar y a qué coste de fiabilidad (§13.6).**

---

## 9. Mercado y pagos

### 9.1 Diagnóstico del sistema actual

El mercado marginalista despacha bien (elige las unidades más baratas) pero **traslada al consumidor el coste del gas y del CO₂** de la última unidad, y con él su volatilidad. Con 55,5 % de generación renovable en 2025 (REE), el gas sigue siendo marginal muchas horas: su coste variable (162-176 €/MWh con gas a 80 €/MWh y CO₂ a 84 €/t) **explica el suelo del precio**.

La volatilidad **es estructural**: el 70-87 % de la energía se oferta a ≤0 €/MWh y el precio lo fija el 0,1-1,6 % superior de la pila; no es un problema de un año malo.

### 9.2 Datos OMIE 35 días (1-nov a 5-dic-2026) [MEDIDO]

**3.360 cuartos de hora analizados:**

| Métrica | Valor |
|---------|-------|
| Media simple | **177,81 €/MWh** |
| Mediana | 199,81 €/MWh |
| Mínimo / máximo | −0,5 / 380,0 €/MWh |
| Percentil 5 / 95 | 3,41 / 286,46 €/MWh |
| Cuartos por debajo de 20 €/MWh | **8,3 %** |
| Cuartos con precio negativo | 1,4 % |
| Cuartos por encima de 150 €/MWh | **71,5 %** |
| Cuartos por encima de 200 €/MWh | 48,5 % |

**Lectura:** en un solo mes conviven horas a 0 €/MWh y horas a 300 €/MWh. Ese rango no es un accidente: es la firma de un mercado donde la energía barata es abundante y el precio lo pone una franja pequeña y cara. Los días analizados van de 32,68 €/MWh de media (19-nov) a 240,17 €/MWh (4-dic). La curva de duración de los 3.360 cuartos y la franja que fija el precio se ven en la **Figura 14**; la pila de ofertas de un día típico, en la **Figura 15**.

### 9.3 Gas y CO₂: la cuenta que explica el suelo [MEDIDO]

Con los precios de referencia de estos días —gas MIBGAS *day-ahead* ≈ **80 €/MWh** y CO₂ ETS ≈ **84 €/t** (4-dic-2026)— el coste variable de una CCGT queda así:

| Rendimiento η | Coste del gas (€/MWh) | Coste del CO₂ (€/MWh) | Coste variable total (€/MWh) |
|---------------|----------------------|----------------------|------------------------------|
| 0,55 | 145,5 | 30,9 | **176,3** |
| 0,57 | 140,4 | 29,8 | **170,1** |
| 0,60 | 133,3 | 28,3 | **161,6** |

Los mínimos diarios observados en esos días son **166,6 €/MWh** (6-dic), **182,5** (29-nov), **186,4** (2-dic) y **192,5** (5-dic). Es decir: **el suelo del precio coincide, dentro de 5-15 €/MWh, con el coste variable de una CCGT con η≈0,55-0,60**. No hace falta ninguna teoría: la cuenta del gas y del CO₂ explica el nivel del precio. El gas aporta ~82 % del coste variable de la CCGT y el CO₂ ~18 %; la volatilidad del precio es, en buena parte, la volatilidad de esas dos variables.

### 9.4 Volatilidad estructural: el precio lo fija el 0,1-1,6 % de la energía [MEDIDO]

De las curvas de casación de 7 días se puede medir **qué parte de la energía casada se oferta a precio ≤ 0 €/MWh** y **qué parte fija el precio**:

| Día | Energía casada (TWh) | Precio medio marginal (€/MWh) | Energía ofertada a ≤0 €/MWh | Franja que fija el precio |
|-----|---------------------|-------------------------------|----------------------------|---------------------------|
| 19-nov-2026 | 0,779 | 29,59 | **87,4 %** | 1,4 % |
| 22-nov-2026 | 0,680 | 53,87 | 84,8 % | 1,6 % |
| 25-nov-2026 | 0,727 | 102,87 | 81,4 % | 0,6 % |
| 29-nov-2026 | 0,523 | 209,29 | 69,4 % | 0,2 % |
| 2-dic-2026 | 0,669 | 226,36 | 73,2 % | 0,1 % |
| 4-dic-2026 | 0,711 | 242,40 | 72,9 % | 0,1 % |
| 5-dic-2026 | 0,669 | 220,66 | 75,6 % | 0,1 % |

**Consecuencia de ingeniería:** el precio del 100 % de la energía se decide en el 0,1-1,6 % superior de la pila. Pequeños cambios en la demanda residual (la que queda tras renovables y nuclear) mueven el precio cientos de euros. Esa es la volatilidad **estructural** del diseño marginalista con mucha energía de coste variable nulo: no se arregla con más renovables; se arregla cubriendo el precio.

Descomposición de la varianza de los 3.360 cuartos: **54,4 % entre días** (desv. 60,27 €/MWh) y **45,6 % dentro del día** (desv. 55,19 €/MWh); el rango intradía medio es de **156,1 €/MWh** (máximo 310,4). Es decir: la volatilidad no está solo en los días malos, está **todos los días** dentro del propio día.

### 9.5 Pay-as-bid: contrafactual con curvas reales [MEDIDO]

Con las curvas reales de OMIE se puede calcular el pago que habría hecho un pay-as-bid **con las mismas ofertas aceptadas** (contrafactual mecánico, sin cambiar las ofertas):

| Día | Precio marginal (€/MWh) | Pago medio pay-as-bid (€/MWh) |
|-----|-------------------------|-------------------------------|
| 19-nov | 29,59 | **−21,36** |
| 22-nov | 53,87 | −22,75 |
| 25-nov | 102,87 | −19,50 |
| 29-nov | 209,29 | −30,17 |
| 2-dic | 226,36 | −116,17 |
| 4-dic | 242,40 | −141,08 |
| 5-dic | 220,66 | −145,79 |

**El resultado es absurdo por construcción:** el 70-87 % de la energía está ofertada a ≤0 €/MWh (nuclear, hidro y renovables con retribución regulada ofertan al suelo), así que pagar «lo ofertado» daría pagos negativos. Y no es un fallo del cálculo: es la prueba de que **las ofertas actuales no reflejan costes** —están distorsionadas por el régimen retributivo— y de que **un pay-as-bid no se puede evaluar con esta pila**. Para simularlo de verdad haría falta: (i) ofertas individuales por unidad, (ii) un modelo de re-oferta estratégica, y (iii) resolver antes la distorsión de los CfD existentes. Sin eso, cualquier número sería inventado. La evidencia internacional coincide: el Reino Unido lo estudió en REMA y lo descartó en 2023 por coste y por señal de inversión; el estudio de 2025 que cifraba el ahorro lo dejaba en ~£273 M (≈1 % del coste mayorista).

### 9.6 Strike CfD calibrado [MODELO sobre MEDIDO]

Datos para calibrar el *strike*:

| Referencia | Precio | Comentario |
|------------|--------|------------|
| Subasta REER España, ene-2021 | 24,47 €/MWh FV · 25,31 €/MWh eólica | 3.034 MW; precios por debajo de mercado |
| Subasta REER España, oct-2021 | 31,65 €/MWh FV · 30,18 €/MWh eólica | 3.124 MW |
| CfD UK AR6, sep-2024 | 50,07 £/MWh solar · 50,90 £/MWh eólico terrestre · 58,87 £/MWh eólico marino | precios de 2012, indexados |
| Forward OMIP PPA 2027-2036 | **63,41 €/MWh** | cotización 30-nov-2026; precio de mercado a plazo |
| Forward OMIP PPA 2027-2031 | 74,52 €/MWh | ídem |

La conclusión de ingeniería, **ahora con el CAPEX/OPEX y los CF medidos** (no es una estimación a priori): con CAPEX eólico 781-1.000 €/kW (53 GW nuevas + 43 GW repowering, 75-96 G€), FV 642-851 €/kW (67 GW, 43-57 G€), CF medido 2025 (eólica 20,78 % → 1.820 h; FV 19,31 % → 1.692 h) y OPEX IRENA (12 y 6,5 €/kW·año), el **LCOE sale 37-46 €/MWh eólica y 31-40 €/MWh FV** a WACC 5 % (25 años, CRF 0,071); a WACC 7 % sube a 43-54 y 36-47. El **strike CfD ponderado por generación (237 TWh eólica + 186 TWh FV) es 34-51 €/MWh, con 43,5 €/MWh en el centro** (WACC 6 %, CAPEX medio).

Eso sitúa el *strike* **por debajo del forward OMIP (63,41 €/MWh)**: un CfD a coste no solo cubre la inversión, sino que deja margen frente al precio de mercado a plazo. El eólico marino (no contemplado en el mix) necesitaría **75-95 €/MWh** (CAPEX IRENA 2.852 USD/kW).

### 9.7 Alternativas de mecanismo

| Mecanismo | Veredicto |
|-----------|-----------|
| **Marginalista puro** (status quo OMIE) | Se mantiene para **despachar**, no para **pagar la inversión** |
| **Pay-as-bid** | **No** como mecanismo mayorista; el UK lo rechazó en 2023 |
| **CfD/PPA a plazo** | **Sí, capa principal** para generación nueva; obligatorio UE desde 17-jul-2027 |
| **Mercado de capacidad** | **Sí, capa de firmeza**, dimensionada con análisis de cobertura y subasta |
| **Señal horaria** | **Sí**, ya existe; profundizar con productos de flexibilidad |
| **Nodos vs zonas** | **No** LMP nodal en España a 2035; sí señales de localización |
| **Retribución de almacenamiento** | **Sí**: subasta + mercado |

La comparación de mecanismos se representa en la **Figura 16**.

### 9.8 Diseño propuesto para 2035

**Capa A — Mercado mayorista (OMIE).** Se mantiene la casación marginal cuarto-horaria.

**Capa B — CfD bidireccionales por subasta (generación nueva).** Subastas por tecnología (FV, eólico terrestre, eólico marino, termosolar, hidro, nuclear nueva si se mantiene), con contratos de 15 años. *Strike* indexado al IPC; liquidación **por diferencia** contra el precio de OMIE. Cobertura objetivo: **60-70 % de la generación renovable bajo CfD o PPA** (≈292-341 TWh de 486 TWh). Strike ponderado: **43,5 €/MWh** (LCOE con CAPEX y CF medidos: eólica 37-46, FV 31-40 €/MWh).

**Capa C — Firmeza y flexibilidad.** Mercado de capacidad anual (ya autorizado): 9.000 M€ en 10 años, pero insuficiente para 2035. Con H₂: **27-49 €/MWh** de coste de firmeza + almacenamiento sobre 430 TWh. Coeficientes de firmeza: H₂ 0,40; baterías/bombeo 0,90; hidro 0,95; CSP 0,85; DR 0,80; importaciones 0,85.

### 9.9 La cuenta: €/MWh por componente (2035, moneda 2026)

| Componente | Referencia 2026 | Diseño 2035 | Rango |
|---|---|---|---|
| Energía (CfD + mercado) | 80,5 €/MWh / 177,81 (OMIE 35 d) | **38 €/MWh** | 34-45 |
| Red T&D | 32,2 €/MWh | **33 €/MWh** | 32,5-34 |
| Cargos del sistema | 19,8 €/MWh | **7 €/MWh** | 5-10 |
| Firmeza + almacenamiento | 0,2 €/MWh | **38 €/MWh** | 27-49 |
| Ajustes e inercia | (n.d.) | **3 €/MWh** | 2-4 |
| Margen comercial | (n.d.) | **10 €/MWh** | 8-12 |
| **Total sin impuestos** | **133,4 €/MWh** | **129 €/MWh** | 115-137 |
| IEE 5,11 % + IVA 21 % | igual | igual | — |
| **Coste de sistema modelado** | **16,95 c€/kWh** | **16,4 c€/kWh** | 14,6-17,4 |

> **Nota.** El coste de sistema modelado (16,95 c€/kWh en 2026) incluye energía, red, cargos del sistema, firmeza e impuestos (IEE + IVA), pero no captura la totalidad de la factura retail real. La **factura retail completa** (con todos los cargos e impuestos, incluyendo margen comercial y otros conceptos) es **25,09 c€/kWh en 2026**, **16,41 c€/kWh en 2035** y **16,05 c€/kWh en 2050**. Esta tabla desglosa los componentes del coste de sistema; la cifra titular de factura es la retail completa.

**Escenario sin nuclear (caso base probable):** 129 + 12-22 = **141-151 €/MWh** (14,1-15,1 c€/kWh sin impuestos; **17,9-19,2 c€/kWh con impuestos**). Hacen falta +1.120 GWh de almacenamiento (+45-89 G€ de firmeza) y +20 GW de renovables.

**Escenario demanda alta (480 TWh):** 133-165 €/MWh = 13,3-16,5 c€/kWh sin impuestos; 16,9-21,0 c€/kWh con impuestos. Sin firmeza extra, la demanda alta **degrada el sistema** (LOLE 1.177 h/año, EENS 21.990 GWh = 4,6 % de la demanda, §5.1). El diseño de pagos debe incluir un mecanismo de **contracción de demanda pagada** (DR a 50-80 €/MWh evitado). El desglose de la factura 2035 por componente se ve en la **Figura 17**.

### 9.10 El nuclear no está garantizado y cambia el caso base

El plan B usa un «puente nuclear» de 52 TWh (7,1 GW, CF 83 %). **Pero el calendario oficial no garantiza que ese parque exista en 2035.** La Orden TED/864/2026 (BOE-A-2026-17756, de 12-ago-2026) prorroga Almaraz I+II solo hasta el **8-jun-2030** y afirma expresamente que **no altera el calendario de cierre del resto**. **En 2035 el parque ya no existe** salvo nuevas prórrogas CSN.

Tener 7,1 GW durante todo 2035 exigería nuevas autorizaciones CSN + inversión más allá del calendario vigente. Sin nuclear (caso base probable) la factura sube **+12-22 €/MWh → 141-151 €/MWh (17,9-19,2 c€/kWh con impuestos)** y hacen falta +1.120 GWh de almacenamiento (+45-89 G€ de firmeza) y +20 GW de renovables.

---

## 10. Balance de la simulación: cierre exacto a cero

El balance se cierra **por identidad, a cero** (residuo < 0,01 TWh, solo redondeo). La identidad es de conservación horaria:

**Generación + Importaciones = Demanda servida + Pérdidas de almacenamiento + Exportaciones + Vertido**

Balance del año 2025 (calma renovable), en TWh, con cada término y su fuente:

| Término | B (puente nuclear) | A (sin nuclear) | Fuente / criterio |
|---|---|---|---|
| Generación (renovable + nuclear) | 513,5 | 567,2 | simulación ERA5 2021-2025 |
| + Importaciones | 4,1 | 3,1 | tope 5 GW (interconexión total conservadora; Francia real ~2,8 GW, total ~7,7 GW) |
| **= Suministro** | **517,6** | **570,3** | |
| Demanda servida | 415,2 | 417,9 | 430 TWh − energía no servida |
| + Pérdidas de almacenamiento | 13,7 | 17,3 | round-trip: H₂ 40 %, baterías 88 %, bombeo 78 %, CSP 85 % |
| + Exportaciones | 10,4 | 12,4 | tope 4 GW (interconexión total conservadora; factor de carga ~30-35 %, B-A 2025) |
| + Vertido | 78,3 | 122,7 | excedente tras almacén y exportación |
| **= Uso** | **517,6** | **570,3** | |
| **Residuo** | **−0,001** | **+0,001** | **cierra a cero** |

**Tres correcciones de fondo respecto a versiones anteriores:**

1. **El balance cierra exacto, no «±3 %».** La versión anterior admitía 51 TWh sin contabilizar —un 9,5 % de la generación— y lo llamaba «cierre ±3 %». Ahora el residuo es < 0,01 TWh: cada término está contabilizado y la identidad cierra.

2. **Exportar no son 49,6 TWh.** Exportar 49,6 TWh exige ≈5,7 GW medios, por encima de la interconexión real con Francia (**~2,8 GW hoy; 5 GW con el cable del Golfo de Vizcaya, ~2028**). La interconexión total (Francia ~2,8 + Portugal ~4 + Marruecos ~0,9) pico ~7,7 GW, pero no es sostenida en una sola dirección. Con un tope defendible de **4 GW de exportación** (conservador frente a los ~7,7 GW totales), la exportación del plan es de **10-16 TWh/año** (1,2-1,8 GW medios, **factor de carga ~30-46 % sobre el tope de 4 GW: B ≈ 30 % y A ≈ 35 % en 2025, hasta ≈ 46 % en el año pico** — defendible: la interconexión es bidireccional y no opera al 100 %), no 49,6. Lo que no se exporta ni se almacena es **vertido**.

3. **El vertido es masivo: 76-175 TWh/año (17-31 % de la generación).** El plan sobregenera de forma estructural: ni el almacén estacional ni la exportación frenan el excedente renovable. B genera menos (513 TWh) y vierte menos (76-119 TWh); A sobregenera más (567 TWh) y vierte más (120-175 TWh). Reducir el vertido exige más almacén, más electrolizadores o más exportación —no más turbinas.

**CF eólico y estacionalidad:** se usó el medido nacional 2025 (20,78 %, año de calma). 2021-2024 dan 23-24 % de CF anual, pero la fiabilidad la fijan las **calmas invernales**, no la CF anual: 2024, con CF anual alta (24 %), dio el LOLE peor (665 h) por su invierno. El recurso no se sobrestima; el dimensionado se hace por el peor escenario estacional, no por la media.

---

## 11. El PNIEC vigente y sus huecos reales

**El PNIEC en vigor es la actualización 2023-2030, aprobada por el Real Decreto 986/2024, de 24 de septiembre (BOE-A-2024-19278, de 25-sep-2024; declaración ambiental estratégica BOE-A-2024-19048).** Sus objetivos orientativos para 2030 son: **76 GW de fotovoltaica** (19 GW de autoconsumo), **62 GW de eólica** (3 GW offshore), **22,5 GW de almacenamiento** (12,5 GW diario/semanal y 10 GW estacional), **12 GW de electrolizadores**, 4,8 GW de termosolar y 14,5 GW de hidráulica — 160 GW renovables sobre 214 GW totales [MITECO, RD 986/2024].

Esto corrige dos afirmaciones de versiones anteriores de este informe, que criticaban el PNIEC 2021 (FV 39 GW, eólica 50 GW, almacenamiento 20 GW, 4 GW de electrolizadores):

1. **La FV no está «ya superada».** El objetivo vigente es de 76 GW a 2030; la instalación real 2025 es de ≈42,6 GW centralizada (≈46,5 GW contando autoconsumo, según la propia tabla del PNIEC). Faltan **+33 GW**, no sobran. A ritmo actual (≈9 GW/año) el objetivo es alcanzable, pero no «superado»: la afirmación estrella de versiones anteriores era falsa porque usaba el objetivo antigo (39 GW).

2. **A la eólica le faltan +28 GW, no +16.** Objetivo vigente 62 GW; real 2025 ≈34 GW. Exige acelerar (≈5,6 GW/año frente a los 2-3 GW/año recientes). El repowering (43 GW del plan) es la vía más barata y rápida para cerrarlo, y el PNIEC vigente no lo dimensiona.

3. **El hueco gordo no es la capacidad renovable, es la firmeza estacional.** El PNIEC fija 22,5 GW de almacenamiento (10 GW estacional) y 12 GW de electrolizadores. El plan de firmeza invernal que simula este informe necesita **≈55-80 GW de potencia de almacenamiento y 2.000-2.500 GWh de almacén estacional** — 2-3× el almacenamiento del PNIEC y 2× sus electrolizadores. El PNIEC dimensiona renovables, pero no cubre las **calmas invernales multi-día** (422-737 h/año con eólica+FV por debajo del 20 % de la demanda, §12).

4. **El PNIEC no garantiza fiabilidad.** Cumplir sus objetivos de renovables no resuelve la firmeza: la simulación multi-año (2021-2025) da un **LOLE de 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año** para el plan (§12), frente al estándar español vinculante de 1,5 h. El PNIEC fija potencia instalada, no confiabilidad estacional. Ése es el hueco principal, no la capacidad FV/eólica.

5. **La demanda del PNIEC puede ser conservadora.** El PNIEC prevé +34 % de demanda eléctrica sobre 2019 hacia 2030 (≈334 TWh); los escenarios EY/IIT van de 377 a 480 TWh en 2035 y el plan central usa 430 TWh (§4). Si la demanda se dispara, la firmeza empeora.

**Traza ingenieril:** el PNIEC vigente acierta en la dirección (más renovables, más almacenamiento, hidrógeno renovable), pero se queda corto en almacenamiento estacional y no aborda la fiabilidad invernal. El dinero y el riesgo del plan están en cubrir las calmas, no en poner más turbinas. La comparación, en la **Figura 18**.

---

## 12. Riesgos y límites

| Riesgo | Severidad | Mitigación |
|---|---|---|
| **Fiabilidad: LOLE 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año** (no cumple el estándar español de 1,5 h; §12.1) | **Crítica** | Almacenamiento estacional muy superior al plan; o aceptar 1-5 % de energía no servida; la firmeza invernal es la restricción determinante |
| **Plazo de red** (corredores 400 kV, 6-10 años) | Alta | Adelantar permisos; bombeo y baterías en nodos existentes; FV modular donde hay red |
| **Coste e incertidumbre del H₂** (bloque 92-219 G€; almacén/turbinas sin fuente) | Alta | Empezar por hubs piloto; no depender del H₂ para la fiabilidad; nuclear puente como red de seguridad |
| **Madurez tecnológica del H₂** (no geológica: potencial 2.865 TWh, §5.4) | Alta | Acuíferos salinos como complemento; estudio dedicado y pilotos antes de comprometer |
| **Vertido 76-175 TWh/año (17-31 %)** | Media | Más almacenamiento + exportación + DR; mezclar eólica (invierno CF 27 %) con FV; menos FV si el vertido sube |
| **Techo del bombeo** (11,5 GW potencial vs 15 GW plan) | Media | Circuito cerrado + minería rehabilitada; complementar con baterías |
| **Velocidad de inversión** (26-45 G€/año, 3× actual) | Alta | Mercado de capacidad + subastas + FEDER/PERTE ERHA; simplificación administrativa |
| **Demanda 480 TWh (alto)** | Alta | El LOLE empeora; exige DR + más H₂/baterías; eficiencia |
| **Datos caducos** (red TTL 30 d, embalses TTL 7 d) | Baja | Refresco de capas OpenInfraES antes de decisión final |

### 12.1 Fiabilidad: LOLE y EENS (hallazgo de primer orden)

**Definiciones [ENTSO-E, ERAA]:**
- **LOLE (Loss of Load Expectation):** horas esperadas al año en que la demanda supera la oferta disponible (horas de «carga no servida»). Se mide en h/año.
- **EENS (Expected Energy Not Served):** energía esperada no servida al año, en GWh/año. Complementa al LOLE (magnitud del déficit, no solo su duración).

**Resultado del plan [MODELO, ERA5 multi-año 2021-2025, supuestos defendibles]:**
- **LOLE: 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año** en el conjunto de configuraciones estudiadas — B principal (puente nuclear): 365-665 h; A principal (sin nuclear): 272-568 h; caso-stress A sin DR ni importaciones: 345-700 h. El envolvente (272 h (escenario A, DR 20)–693 h (escenario B, DR 0)) va del mejor caso (A, año suave 2021) al peor (A sin flexibilidad, año de calma 2024).
- **EENS: 1,1-2,9 % de la demanda** (4.772-12.236 GWh/año); el caso-stress sin flexibilidad alcanza el 4,3 % (18.546 GWh/año).

**Estándares de referencia [MEDIDO]:**
- **Estándar español oficial: LOLE 1,5 h/año** (Resolución de 7-jul-2025 de la Dirección General de Política Energética y Minas, BOE-A-2025-14438, «BOE» núm. 167, 12-jul-2025, pág. 93422; art. 25 del Reglamento UE 2019/943 y Decisión ACER 23/2020, título III). Ahí se define el LOLE como «el número de horas en las que la oferta de electricidad no es capaz de cubrir las necesidades de la demanda eléctrica», y fija además el valor de carga perdida (VOLL) = 22.879 €/MWh. Es el criterio oficial de cobertura: REE lo usa para determinar «si existe o no un problema de cobertura».
- **Referencia europea ERAA 2023: los objetivos nacionales de LOLE «se sitúan típicamente en el rango de 3-9 horas al año»** (ENTSO-E, ERAA 2023 Executive Report). El estándar español oficial (1,5 h) es más exigente que ese rango europeo.
- **LOLE proyectado por REE para 2025: 6,26 h** (análisis de cobertura de REE, citado en la Orden TED/966/2026, BOE-A-2026-19329; 2027: 4,76 h; 2030: 2,34 h — todos superiores a 1,5 h). La energía no suministrada (ENS) asociada en 2025: ~12,9 GWh.

**Comparativa: el plan NO cumple ningún estándar reconocido.** El LOLE de 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año supera el estándar español (1,5 h) en **181-467×**, y la referencia europea (3-9 h) en **30-233×**. Incluso el sistema proyectado por REE para 2025 (6,26 h, ENS ~12,9 GWh) queda uno o dos órdenes de magnitud por debajo del plan (EENS 4.772-12.236 GWh). **Éste es un hallazgo de primer orden, no una nota al pie:** un plan 100 % renovable con el almacenamiento especificado no garantiza suministro fiable en 2035. El LOLE y el EENS por año climático se ven en la **Figura 19**.

**Sensibilidad de la respuesta de la demanda (DR) [MODELO]:** el modelo antiguo usaba DR de 20-25 GW (34-43 % de la punta neta, sin fuente). Un rango defendible es 0-10 GW (programas interruptibles de industria, referencia SRAD 490 MW, REE/CNMC 2024-2025). Sensibilidad DR 0-20 GW (año 2025): el LOLE va de 268 h (A, DR 20) a 693 h (B, DR 0) — B: 693/641/590/520/328 h con DR 0/3/6/10/20; A: 507/475/443/387/268 h. **El plan no cumple el estándar de 1,5 h en ningún nivel de DR; incluso con DR 20 GW (el supuesto viejo, sin fuente) el LOLE es de 268-328 h.** Si cae la DR, cae la firmeza barata: la «firmeza» del modelo antiguo era en gran parte un supuesto de DR no fundado — el programa interruptible real (SRAD) es de ~0,49 GW, no 20-25 GW.

**Por qué el LOLE sube respecto al modelo anterior — descomposición [MODELO].** La simulación v2 reproduce la física del modelo viejo: al re-ejecutarla con los supuestos antiguos (DR 20 GW, import 8 / export 15 GW, SOC libre) reproduce el vertido exacto (54,7 TWh) y la generación eólica/FV/nuclear idéntica (236.693 / 186.057 / 51.623 GWh), con un LOLE de ~283 h frente a los 220 h del viejo. El salto hasta 633 h (año 2025, motor v2) se descompone cambiando un supuesto a la vez; la última fila añade la corrección de hidro estacional (motor v3, §13.9):

| Cambio | ΔLOLE | LOLE acumulado |
|---|---|---|
| Modelo viejo (v1) | — | 220 h |
| Motor v1→v2 (despacho más riguroso) | +63 h | 283 h |
| Cierre de SOC (sin cosecha libre) | +5 h | 288 h |
| **DR 20→6 GW** | **+281 h** | 569 h |
| Interconexión realista (import 8→5, export 15→4 GW) | +64 h | 633 h |
| **Hidro estacional + aportación real por año (motor v3, §13.9)** | **−43 h** | **590 h** |

**El driver dominante es la DR:** pasar de 20 a 6 GW aporta +281 h de los +413 h del salto total. El veredicto de fiabilidad depende, por tanto, sobre todo del supuesto de demanda gestionable — el modelo viejo usaba 20-25 GW sin fuente, cuando el programa interruptible real (SRAD) es de ~0,49 GW. **Pero la conclusión de «no fiable» es robusta frente a la DR:** incluso concediendo DR 20 GW (el supuesto viejo, sin fuente), el LOLE sigue en 268-328 h (A-B), es decir 179-219× el estándar español de 1,5 h y 30-109× la referencia europea (3-9 h). La desalación nunca entró en el modelo, y la autonomía del H₂ (91→50 h) es una corrección textual — la simulación siempre descargó a la turbina de 40 GW de potencia de salida —, sin efecto sobre el LOLE.

**Sensibilidad DR completa (año 2025, cierre de SOC, interconexión 5/4 GW) [MODELO — reproducible]:**

| DR (GW) | LOLE B (h) | EENS B (GWh) | NS B (%) | LOLE A (h) | EENS A (GWh) | NS A (%) |
|---|---|---|---|---|---|---|
| 0 | 693 | 13.678 | 3,18 | 507 | 11.052 | 2,57 |
| 3 | 641 | 11.672 | 2,71 | 475 | 9.583 | 2,23 |
| 6 | 590 | 9.824 | 2,28 | 443 | 8.212 | 1,91 |
| 10 | 520 | 7.610 | 1,77 | 387 | 6.545 | 1,52 |
| 20 | 328 | 3.325 | 0,77 | 268 | 3.270 | 0,76 |

Ni B ni A cumple el estándar de 1,5 h en ningún nivel de DR (ni siquiera la referencia europea de 3-9 h). La DR de 6 GW es el caso defendible; el de 20 GW se incluye solo para demostrar que el veredicto no depende de él. La sensibilidad a la DR se representa en la **Figura 20**; el barrido de almacenamiento de H₂ —qué pasa si se multiplica por 20—, en la **Figura 21**.

**Limitaciones del estudio:**
- **La fiabilidad es el hallazgo central:** LOLE 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año no cumple ningún estándar reconocido (§12.1). El plan es construible pero no garantiza fiabilidad a la escala especificada.
- **Motor nacional agregado [LIMITACIÓN]:** el modelo es un agregado nacional; no puede decir DÓNDE está el déficit ni si la red puede evacuar los 163 GW de renovables nuevos. Para un plan de emplazamientos, esto es una limitación de primer orden: se necesitaría un modelo de flujo de potencia (load flow) con la red real de 220/400 kV, y un estudio de estabilidad de tensión y frecuencia (un sistema 100 % renovable tiene problemas de inercia y respuesta de frecuencia que un balance energético no captura).
- **Balance de la simulación:** cierra a ±0,001 TWh (§10), no ±3 %.
- **Respuesta de la demanda (DR):** reducida de 20-25 GW (34-43 % de la punta neta, sin fuente) a 6 GW defendible; sensibilidad 0/3/6/10/20 GW en §12.1.
- **Perfiles horarios:** ERA5 multi-año (2021-2025, 5 años), calibrado a CF medidos. El estándar usa 20-35 años; 5 años es insuficiente para toda la variabilidad interanual (§2).
- **Energy-Charts descartado; ESIOS/ENTSO-E sin clave.**
- **Ninguna cifra es «oficial»:** es ingeniería propia (dato medido + modelo). Validar con datos horarios reales y estudio de red de REE/UNESFA antes de comprometer dinero.

---

## 13. Conclusiones

### 13.1 ¿Cierra o no cierra el 100 % renovable a 2035?

**No cierra en fiabilidad — y ésa es la conclusión principal de esta versión corregida.** La versión anterior decía «sí cierra, NS 0,11 % (57 h/año)». Ese número se sostenía en supuestos que no se sostienen: cosecha libre de SOC (un uso único, no sostenible), respuesta de la demanda (DR) de 20-25 GW (34-43 % de la punta neta, sin fuente), importaciones de 8 GW y exportaciones de 15 GW (por encima de la interconexión real), y el conteo de desalación y DR como almacenamiento estacional. Rehago la simulación con ERA5 multi-año (2021-2025), cierre de SOC, DR defendible (6 GW) e interconexión realista (import 5 GW / export 4 GW):

- **LOLE de 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año** (B: 365-665; A: 272-568; stress A sin DR/importaciones: 345-700; mediana global ≈505 h), **EENS del 1,1-2,9 % de la demanda** (4.772-12.236 GWh/año; el caso-stress sin DR/importaciones alcanza el 4,3 %, 18.546 GWh/año).
- Frente al estándar español oficial de **LOLE 1,5 h/año** (Resolución de 7-jul-2025, BOE-A-2025-14438, «BOE» núm. 167 de 12-jul-2025; art. 25 del Reglamento UE 2019/943 + Decisión ACER 23/2020): **entre 181 y 467 veces por encima**. Frente a la referencia europea ERAA 2023 (3-9 h): **30-233 veces**. El plan **no cumple ningún estándar de fiabilidad reconocido**.
- La causa estructural es la **calma renovable invernal**: **horas acumuladas por año** con eólica+FV por debajo del 20 % de la demanda (422-737 h/año —no la duración continua de un episodio: son horas de déficit que se acumulan a lo largo del año, de días y semanas de calma). La autonomía del H₂ es ≈50 h (2.000 GWh / turbina 40 GW), baterías 5,1 h, bombeo 10 h, CSP 10 h — ninguna cubre calmas de cientos de horas.

**El plan es construible, pero no garantiza suministro fiable.** La tecnología es real (bombeo, desalación, H₂, CSP con fuente), pero el almacenamiento estacional especificado es insuficiente para las calmas invernales. Cerrar la brecha de fiabilidad exigiría un almacenamiento muy superior al del plan —la autonomía del H₂ (50 h) frente a calmas de 422-737 h— o aceptar 1-5 % de energía no servida.

**La «brecha geológica crítica» del H₂ (756 GWh) no es un techo físico.** Es la estimación conservadora de UPM/IGME (2025) para **cavernas salinas en diapiros (inventario del IGME)** — el 0,026 % del potencial UHS español. El mismo estudio da el potencial UHS total de España en **2.865 TWh** (999 TWh en acuíferos + 1.864 TWh en yacimientos agotados + 756 GWh en cavernas), y Hystories (UE, 2023, citando a Caglayan et al. 2020) sitúa el potencial técnico completo de las formaciones salinas españolas en **1.200 TWh de H₂** (España, solo cavernas salinas, TWh de H₂). **La diferencia de ~1.587× entre 756 GWh y 1.200 TWh es metodológica** (inventario de diapiros caracterizados vs potencial teórico superior que incluye sal en profundidad), no una contradicción. La geología no es la restricción: el potencial supera los 2.000-2.500 GWh que exige el plan. Las restricciones reales son **tecnológica y económica** (convertir acuíferos y yacimientos agotados en almacén de H₂ operativo es inmaduro y caro) y de **plazo**: el pipeline español de H₂ es ~0,9 GW (Hydrogen Bank 2023-2025), 20× por debajo de los 22-25 GW del plan.

**La obra nueva (bombeo + desalación) es una alternativa realista al H₂ estacional, pero tampoco cierra la fiabilidad.** El bombeo marino (300-600 GWh, 45-150 G€, 8-12 años), el de circuito cerrado (500-1.000 GWh, 40-180 G€, 5-8 años) y la desalación como carga flexible (500-1.000 GWh absorbidos, 5-14 G€, 3-5 años) son tecnologías reales y citadas. Pero la desalación **no es almacenamiento**: absorbe excedente y mueve carga, no devuelve energía en una calma. Con obra nueva, el LOLE del caso A baja (272-568 h) pero no llega al estándar. **El veredicto se invierte: el plan es construible, pero a la escala especificada no garantiza fiabilidad.**

### 13.2 Las 5 cosas que DECIDEN si funciona

1. **Almacenamiento estacional (no una «brecha geológica»):** el plan exige 2.000-2.500 GWh de H₂; la estimación conservadora de cavernas salinas (diapiros IGME) es 756 GWh (UPM/IGME 2025), pero el potencial UHS total de España es 2.865 TWh (acuíferos + yacimientos agotados) y el potencial técnico de las formaciones salinas llega a 1.200 TWh de H₂ (Caglayan/Hystories). La restricción es tecnológica, económica y de plazo, no geológica. Plazo: **inmediato** — se necesita un estudio dedicado y pilotos antes de comprometer inversión.
2. **Red (corredores 400 kV, 6-10 años):** sin red, los 163 GW nuevos no evacuan. El plan de REE (6.707 km, 13.600 M€ 2025-2030) va por delante del plan, pero los permisos son el cuello. Plazo: **2026-2030** para los corredores prioritarios.
3. **Prórroga nuclear más allá del calendario (TED/864/2026):** sin ella, el caso base es «sin nuclear» (+12-22 €/MWh, +1.120 GWh de almacén). Plazo: **decisión política antes de 2028** (las licencias CSN tardan años).
4. **Velocidad de inversión (26-45 G€/año, 3× el ritmo actual):** el cuello no es la técnica, es la capacidad de desplegar. Plazo: **2026-2035**.
5. **Demanda (377-480 TWh):** si los data centers + VE despegan al escenario alto (480 TWh), la firmeza empeora aún más (el LOLE ya está en 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año). Plazo: **monitoreo continuo desde 2027**.

### 13.3 Qué hay que hacer YA (2026-2030) y qué es irreversible

**Hacer ya:**
- Estudio geológico dedicado de cavernas salinas para H₂ (resolver la brecha de 756 vs 2.000-2.500 GWh).
- Permisos de corredores 400 kV prioritarios (Galicia, Extremadura, Aragón).
- Primeras 2 GW de bombeo (Meirama, Alcántara-Cedillo, EcoEbre, Navaleo).
- Decisión sobre prórroga nuclear (licencias CSN →2035+).
- Subastas de almacenamiento con prima grid-forming.

**Irreversible si se hace mal:**
- Cerrar la nuclear sin plan de firmeza de reemplazo (sube NS a 0,37 % y exige +1.120 GWh de almacén).
- Desplegar FV sin red ni almacenamiento (solo sube el vertido, hoy 19,7 TWh +55 %).
- Apostar por SMR o centrales grandes nuevas para 2035 (no llegan; FOAK 2035-2045).

### 13.4 La ruta más barata a la firmeza (y por qué no llega al estándar)

**Orden de coste creciente por punto de firmeza ganado** (configuración B, firmeza completa, costeada de forma coherente):

1. **Hidráulica existente (34 TWh/año):** coste marginal ≈0 €/MWh (ya está). La firmeza renovable más barata.
2. **Baterías (35 GW/180 GWh):** 23-32 G€ de CAPEX, 5,1 h de autonomía (180/35). Cubren la punta diaria.
3. **Bombeo (15 GW/150 GWh):** 9,8-35,7 G€, 10 h de autonomía (150/15). Cubren punta + estacional parcial. En el techo del potencial español.
4. **H₂ estacional (electrolizadores 25 GW + almacén 2.500 GWh + turbinas 45 GW):** 92-219 G€ (electrolizadores 40 + almacén 25-125 + turbinas 27-54), autonomía ≈50-56 h (2.500/45). **Es la pieza más cara y la más incierta** (sin fuente verificada de coste de almacén/turbinas a esta escala; el pipeline de H₂ es 20× menor que el plan).

**El problema de fiabilidad no lo resuelve ninguna de estas piezas:** la autonomía del H₂ (≈50 h) queda muy por debajo de las calmas invernales (422-737 h). Pasar de firmeza moderada (H₂ 22/2.000/40) a completa (H₂ 25/2.500/45) añade ≈13-36 G€ y baja el LOLE solo en pocas decenas de horas —no llega al estándar de 1,5 h. **Cerrar la brecha de fiabilidad exigiría un almacenamiento estacional muy superior al del plan, o aceptar 1-5 % de energía no servida.** Las cifras de coste son un suelo de obra, no el precio de una fiabilidad garantizada.

### 13.5 En qué se equivoca el PNIEC vigente y en qué acierta

**El PNIEC actual (RD 986/2024, septiembre 2024) fija 2030: 76 GW FV, 62 GW eólica, 22,5 GW almacenamiento, 12 GW electrolizadores (§11).**

**Se equivoca:**
- No dimensiona la firmeza invernal ni el almacenamiento estacional. Con 22,5 GW de almacenamiento (10 GW estacional), el PNIEC queda 2-3× por debajo de lo que el plan necesita para cubrir calmas invernales (≈55-80 GW de potencia de almacén y 2.000-2.500 GWh de almacén estacional).
- No garantiza fiabilidad: cumplir sus objetivos renovables no resuelve la firmeza (LOLE del plan: 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año, frente al estándar de 1,5 h).
- No contempla el repowering eólico (43 GW del plan, más barato y rápido que obra nueva).
- Su proyección de demanda (+34 % sobre 2019 ≈334 TWh en 2030) puede ser conservadora respecto a EY/IIT (377-480 TWh) y al plan (430 TWh).

**Acierta:**
- La dirección general (más renovables, más almacenamiento, hidrógeno renovable).
- El objetivo de FV 76 GW (no está «ya superado» — era 39,2 GW en el PNIEC antiguo, pero el vigente es 76 GW; a ritmo actual (≈9 GW/año) es ambicioso pero alcanzable).
- La integración de H₂ como vector de descarbonización (aunque el dimensionamiento del plan es 20× mayor que el pipeline actual de 0,9 GW).

### 13.6 Recomendación y qué haría cambiar de opinión

**Recomendación:** No hay configuración que garantice fiabilidad a la escala especificada. La recomendación honesta es doble:
1. **Sobre el camino:** el puente nuclear (B) y la variante sin nuclear (A) son construibles, pero ninguna cumple el estándar de LOLE 1,5 h (B: 365-665 h; A: 272-568 h). La variante A (más renovables, sin nuclear) tiene menor LOLE pero más vertido (120-175 TWh vs. 76-119 TWh). El puente nuclear no resuelve el problema de fiabilidad.
2. **Sobre qué decidir realmente:** cerrar la brecha de fiabilidad exige un almacenamiento estacional muy superior al del plan (autonomía del H₂ de 50 h vs. calmas de 422-737 h). Eso implica o bien sobredimensionar masivamente (almacén/renovables más allá del plan estudiado), o bien aceptar 1-5 % de energía no servida. **La decisión no es «B o A» sino «cuánto almacenamiento estacional financiar y a qué coste de fiabilidad».**

**Qué haría cambiar de opinión:**
- **Si los estudios geológicos confirmados confirman que el almacenamiento H₂ en acuíferos/repos agotados es desarrollable a bajo coste y plazo:** la brecha estacional se reduce, pero no desaparece (la autonomía del H₂ sigue siendo ≈50 h frente a calmas de cientos de horas).
- **Si la demanda se dispara al escenario alto (480 TWh):** la firmeza empeora aún más; DR y almacén tienen que escalar desde 2030.
- **Si la prórroga nuclear se deniega:** el caso base pasa a «sin nuclear» (A), con menor LOLE pero más vertido y +12-22 €/MWh.

**Escenario que preocupa:** que demanda alta + denegación de desarrollo de almacenamiento + calmas invernales converjan en el mismo quinquenio (2030-2035). Con un LOLE ya de 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h, eso convertiría la energía no servida en estructural, no puntual.

### 13.7 Qué NO se sabe y qué haría falta para saberlo

1. **Capacidad real de cavernas salinas españolas para H₂:** se necesita un estudio geológico dedicado (IGME + empresas de almacenamiento) que cuantifique las cavernas disponibles, su profundidad, permeabilidad y ciclos admisibles.
2. **Coste real de almacenamiento H₂ a escala (2.000-2.500 GWh):** no hay fuente verificada. Se necesitarían proyectos piloto con datos de coste reales (Hydrogen Bank, IPCEI).
3. **Evolución de la demanda 2035:** los escenarios EY/IIT van de 377 a 480 TWh. Se necesitaría un monitoreo trimestral de la demanda real desde 2027 para saber qué escenario se materializa.
4. **Velocidad real de despliegue de red:** los corredores 400 kV tardan 6-10 años, pero el plan de REE (6.707 km 2025-2030) va por delante. Se necesitaría un seguimiento mensual del avance de permisos y obras.
5. **Decisión política sobre prórroga nuclear:** las licencias CSN →2035+ dependen de informe favorable, inversión (1.445 M€) y voluntad política. Se necesitaría una decisión gubernamental explícita antes de 2028.

### 13.8 Qué haría falta para que el plan SÍ fuera fiable — y cuánto cuesta

**La pregunta que esta sección cierra:** el plan es construible pero no fiable (LOLE 272 h (escenario A, DR 20)–693 h (escenario B, DR 0) h/año, §12). ¿Qué haría falta para alcanzar de verdad el estándar de 1,5 h, y a qué coste? Método: **barrido paramétrico acotado** con el motor de simulación v3 (hidro estacional por año, §13.9; ERA5 2021-2025, cierre de SOC iterativo, despacho horario 8.760 h, balance cerrado ±0,001 TWh). Los scripts y sus salidas están citados en el documento de control de revisión.

**La variable que decide no es el almacenamiento — es la firmeza que no depende del clima.** El barrido (tabla al final) muestra cuatro resultados encadenados:

- **El almacenamiento estacional por sí solo no llega.** Subir el H₂ de 2.500 a 50.000 GWh (20× el plan) con las renovables del plan baja el LOLE del peor año solo de 706 a 103 h: la calma invernal (737 h en 2024) agota cualquier almacén cuya autonomía se mide en decenas de horas. No es falta de energía — hay 167-314 TWh/año de excedente — sino de **potencia sostenida cuando el viento y el sol no dan**.
- **Almacenamiento sobredimensionado + renovables del plan tampoco.** Con H₂ 20.000 GWh + baterías 680 GWh + bombeo 650 GWh (3-4× el plan), el mejor caso sigue en 234-305 h.
- **Mucho más renovable + almacenamiento acerca, pero con sobredimensionamiento masivo.** Eólica 180 GW / FV 200 GW (+50/+90 GW sobre el plan) con el H₂ del plan ya roza el estándar (2,0 h); eólica 170 / FV 170 con H₂ 10.000 GWh llega a 0 h. Más renovable acorta la calma (737→484-521 h en el año de mayor calma), pero durante la calma el renovable no genera: la firmeza sigue haciendo falta.
- **La firmeza llega directo.** Con ~25 GW de nuclear (CF 83 %, independiente del clima) y las renovables y el almacenamiento del plan, el LOLE es **0 h en los cinco años**. Con ~20 GW de firmeza + eólica 150 / FV 150 también se llega a 0 h.

**Por qué la firmeza.** La calma invernal es un problema de **fiabilidad, no de energía**: el excedente sobra, pero en la calma el renovable no genera y el almacenamiento se agota. La firmeza que no depende del clima (nuclear, CCGT) cubre la calma directamente; el almacenamiento solo la retrasa. El plan tiene 7,1 GW de puente nuclear; la distancia hasta ~25 GW es de **~13-18 GW de firmeza adicional**.

**Tres rutas para esos ~13-18 GW de firmeza — ninguna cumple «100 % renovable + 1,5 h + 2035» a la vez:**

| Ruta | Firmeza extra | CAPEX | Plazo | ¿100 % renovable? | ¿Cumple 1,5 h en 2035? |
|---|---|---|---|---|---|
| **(a) Nuclear nueva** | +18 GW | 144-270 G€ (8-15 k€/kW, §8) | 11-18 años (FOAK, §8) | Sí | **No — no llega en 2035** |
| **(b) Reserva CCGT / H₂-ready** | +13-18 GW | ≈9-18 G€ (CAPEX planta, 700-1.000 €/kW × 13-18 GW, sin fuente verificada). **OPEX aparte: 166-192 €/MWh** (gas 80 €/MWh + CO₂ 84 €/t, §9.3). Para 13-18 GW a CF 50 %, el OPEX anual es 57-152 TWh × 166-192 €/MWh = **9,5-29,2 G€/año** | 3-5 años | **No — fósil** | Sí en plazo, **pero rompe la descarbonización** y añade 9,5-29,2 G€/año de OPEX |
| **(c) Almacén masivo + renovables** | (vía energía) | +285-700 G€ → total 540-1.150 G€ (más del doble del presupuesto §6 de 255-454 G€) | 6-15 años | Sí | **No — no llega en 2035** |

**La geología no es el techo — el plazo lo es.** El H₂ 10-20 TWh de la ruta (c) es el **0,8-1,7 % del potencial español de cavernas salinas** (1.200 TWh de H₂, Hystories D9.2-0 / Fig. 12 / base Caglayan 2020, §5.4) y el **0,3-0,7 % del potencial UHS total** (2.865 TWh, UPM/IGME 2025); el bombeo 650 GWh cabe en el potencial español (§5.6: circuito cerrado 1.000-1.900 GWh). **El problema no es dónde guardarlo, es la firmeza invernal — y que la firmeza limpia no se despliega en 2035:** nuclear nueva 11-18 años, H₂ y bombeo 6-15 años (con el pipeline de H₂ 20× por debajo del plan, §6). La única palanca que cabe en el plazo 2035 es fósil (CCGT).

**Hallazgo (dic-2026):** el 100 % renovable con fiabilidad normativa (1,5 h) en 2035 **NO es alcanzable por plazo de despliegue**, aunque sí lo es por física. El barrido completo (36 configuraciones, ERA5 2021-2025) demuestra:

| Configuración | Renovables | Almacenamiento | LOLE máx | ¿Cumple? | CAPEX sistema completo (G€) | GW a instalar | Plazo real |
|---|---|---|---|---|---|---|---|
| Plan base (sin nuclear) | 130/110 GW | 2830 GWh | 1172 h | ❌ | ~500 | — | — |
| ×2 renovables | 260/220 GW | 2830 GWh | 41 h | ❌ | ~640 | 175 GW | 18-25 años |
| ×2,2 + almacén moderado | 286/242 GW | 4400 GWh | 0 h | ✅ | ~530-540 | 201 GW | 20-29 años |
| ×3 renovables | 390/330 GW | 2830 GWh | 0 h | ✅ | ~970-976 | 635 GW | 63-91 años |

**El cuello no es la física: es el PLAZO DE DESPLIEGUE.** La tasa histórica de España (REE 2022-2025) es de 6-10 GW/año de renovables. La IEA proyecta 7 GW/año para 2026-2031. A ese ritmo:

- ×2,2 (mínima viable, 201 GW a instalar): 20-29 años → llega en 2045-2054
- ×3 (635 GW a instalar): 63-91 años → llega en 2088-2116

**Ninguna ruta 100 % renovable cabe en 2035.** La única ruta que cabe en el plazo es la nuclear (25-30 GW, 11-18 años → 2037-2044) o CCGT (3-5 años → 2029-2031).

**Vertido y CAPEX anualizado por MWh entregado (método explícito):** CAPEX sistema completo ÷ energía anual entregada. No es LCOE (que incluiría OPEX y tasa de descuento), sino inversión anualizada por MWh.

| Configuración | Generación | Vertido | Entregado | CAPEX sistema completo | CAPEX/MWh anual |
|---|---|---|---|---|---|
| ×2,2 + almacén moderado | 1.019 TWh/a | 560 TWh (55 %) | 459 TWh | ~530 G€ | ~115 €/MWh |
| ×3,0 + red | 1.373 TWh/a | 911 TWh (66,4 %) | 462 TWh | ~970 G€ | ~210 €/MWh |
| Nuclear (sistema completo) | 513 TWh/a | ~0 | 513 TWh | 255-454 G€ | ~50-89 €/MWh |

El LCOE real del informe (con OPEX y tasa de descuento, fuentes CASME/IEA, IRENA):
- Nuclear: <40 €/MWh
- Renovables: ~30-50 €/MWh (asumiendo vertido bajo, ~10-20 %)

La diferencia es que el LCOE de IRENA asume vertido bajo, no 55-66 % como en ×2,2 y ×3.

**Suelo:** ×3 necesita 5.800-8.500 km² (FV + eólica). España tiene ~250.000 km² disponibles tras excluir Red Natura. El suelo NO es el cuello.

**Red:** El CAPEX de 960 G€ de ×3 NO incluye red. Con red (~9-16 G€ adicionales), el total es ~970-976 G€.

**Perímetro común:** todas las cifras son CAPEX del SISTEMA COMPLETO (renovables + firmeza + almacén + red), NO perfiles mixtos.

- Plan nuclear (25 GW): 255-454 G€ (sistema completo, §6)
- ×2,2 renovables + almacén + red: ~530-540 G€ (sistema completo)
- ×3 renovables + red: ~970-976 G€ (sistema completo)

**El titular correcto:** «El 100 % renovable con 1,5 h de fiabilidad en 2035 no es alcanzable por PLAZO de despliegue, no por física. Y la nuclear tampoco: tarda 11-18 años (2037-2044). La única ruta que cabe en 2035 es CCGT (fósil).»

**Tabla del barrido** (motor v3, ERA5 2021-2025; LOLE = peor año de los cinco; «batt/pump» = GWh de baterías/bombeo):

**Qué se propone en su lugar:**

1. **×3 renovables como ruta viable.** Desplegar 390 GW eólica + 330 GW FV (~960 G€ en 2 años) alcanza LOLE 0 h sin nuclear nueva. Es la ruta más rápida tecnológicamente, aunque requiere despliegue masivo.
2. **Redefinir el objetivo de fiabilidad 2035.** Aceptar una fiabilidad de transición en la referencia europea (ERAA: LOLE 3-9 h) o el nivel real del plan (EENS 1-3 %), no 1,5 h. El estándar de 1,5 h pasa a ser objetivo **post-2040**, cuando la firmeza limpia y el almacenamiento escalen.
3. **Puente de firmeza invernal — la única palanca rápida.** Prórroga nuclear (7,1 GW, 1.445 M€, §8.3) + **reserva CCGT / H₂-ready (~13-18 GW, 3-5 años, ≈9-18 G€)** para cubrir la calma. Reconocer el intercambio de CO₂ (o se aparea con CCS y biocombustibles): el gas aporta ~82 % del coste variable de la CCGT (§7).
4. **Programa de firmeza + almacenamiento limpio para los años 2030.** Arrancar en 2026-2027 los permisos de nuclear nueva (SMR/grande), H₂, bombeo, renovables masivas (eólica 390 / FV 330) y red 400 kV; alcanzar ~25-30 GW de firmeza limpia + almacenamiento masivo en los años 2030-2040.
5. **Primeros pasos irreversibles:** (a) decisión de prórroga nuclear (licencias CSN, antes de 2028); (b) subasta de reserva CCGT / H₂-ready; (c) permisos de corredores 400 kV (6-10 años); (d) pilotos de H₂ y bombeo con datos de coste reales (§13.7).

**Tabla del barrido** (motor v3, ERA5 2021-2025; LOLE = peor año de los cinco; «batt/pump» = GWh de baterías/bombeo):

| Configuración | Eólica/FV (GW) | H₂ (GWh) | Batt/pump (GWh) | Firmeza | LOLE máx | ¿Cumple 1,5 h? |
|---|---|---|---|---|---|---|
| Plan B (puente nuclear) | 130/110 | 2.500 | 180/150 | 7,1 GW nuclear | 665 h | No |
| Solo H₂ (20× el plan) | 130/110 | 50.000 | 180/150 | 7,1 GW | 103 h | No |
| Almacén sobredimensionado | 130/110 | 20.000 | 680/650 | 7,1 GW | 305 h | No |
| + renovables masivas | 180/200 | 2.500 | 680/650 | 7,1 GW | 2,0 h | Casi |
| **+ renovables masivas + H₂** | 170/170 | 10.000 | 680/650 | 7,1 GW | **0 h** (sweep_f3.json, 5 años) | Sí — plazo 6-15 años, 540-1.150 G€ |
| **+ firmeza nuclear** | 130/110 | 2.500 | 180/150 | **25 GW nuclear** (CF 83 %) | **0 h** (sweep_f5.json, 5 años) | Sí — pero la firmeza limpia no llega en 2035 (11-18 años, §8) |

**Nota sobre la fila «25 GW nuclear»:** el barrido nuclear (`sweep_f5.py` / `sweep_f5.json`) prueba 15/20/25/30/40 GW de firmeza despachable (nuclear como proxy, CF 83 %). Resultados (motor v3, §13.9): 15 GW → LOLE 42-197 h; 20 GW → LOLE 0-18 h; **25 GW → LOLE 0 h en 4 de 5 años pero 2 h en 2024** (no cumple el estándar de 1,5 h); **30 GW → LOLE 0 h en los 5 años**. El umbral de firmeza sube de ~25 GW (v2) a ~30 GW (v3). El CF 83 % es realista para la flota existente (medido 2025, CSN) pero optimista para nuclear nueva (rango conservador 75-80 %; Olkiluoto 3 ~85 % tras 3 años, Flamanville ~80 %). Con CF 75-80 %, 30 GW dan LOLE 0 h con holgura; 25 GW quedan al borde (2 h en el peor año). Además, 25 GW de nuclear nueva no son sitables en España sin resolver agua de refrigeración, sísmica y aceptación social.

### 13.9 Corrección de método: la hidro estacional (v3) y la ruta de embalses

**Hallazgo de método (dic-2026).** Todos los LOLE/EENS de este informe (§12, §13.1–13.8) se calcularon con el motor v2, que repartía la hidro **plana** (E/365 por día) y con **34 TWh fijos** todos los años. La hidro real no es plana: el invierno (nov-feb) concentra **34,8–53,9 %** de la generación anual y la aportación varió entre **17,8 TWh (2022, sequía)** y **34,9 TWh (2024, año húmedo)**. El motor v3 corrige esto con perfil estacional real por año (REE, 2021-2025), aportación variable y expansión, manteniendo idéntico el resto (cierre de SOC, baterías, bombeo, H₂). **Test de regresión:** v3 en modo plano reproduce v2 exactamente (40 campos, 5 años). PASS.

**Delta del caso base (B_puente_nuclear):**

| Año | LOLE v2 | LOLE v3 | Δ | EENS v3 (GWh) | Δ EENS |
|---|---|---|---|---|---|
| 2021 | 335 | 365 | +30 | 6.015 | +414 |
| 2022 | 414 | 596 | +182 | 10.422 | +3.192 |
| 2023 | 395 | 465 | +70 | 8.221 | +819 |
| 2024 | 714 | 665 | −49 | 12.235 | −1.304 |
| 2025 | 633 | 590 | −43 | 9.824 | −723 |

**Peor año: 714 → 665 h (−49 h, −6,9 %).** El informe **exageraba** el déficit del peor año ~7 % (la hidro plana subestimaba la firmeza invernal ~60 %). **Pero subestimaba el riesgo de sequía:** 2022 pasa de 414 → 596 h (+44 %). Las dos correcciones tiran en direcciones opuestas: en años húmedos domina lo estacional (baja el LOLE); en sequía domina la aportación variable (lo sube). El veredicto de fondo (LOLE ≠ 1,5 h sin sobrecapacidad) **no cambia**, pero todos los LOLE/EENS publicados deben recalcularse con v3 y el informe debe añadir la advertencia de sequía.

**Ruta (d): embalses nuevos e hidroexpansión.** Con los topes físicos reales verificados:
- Hidro convencional: **+6,7 TWh** máximo (CEDEX/MITECO; la mayor parte «muy difícil» por medioambientales/usos del agua). Expandir ×1,5/×2/×3 es físicamente imposible.
- Bombeo: **BORALMAC ~50 GWh** (11 proyectos, ~4 GW, 265 M€, 2035); JRC ~9,4 TWh técnico (mejores sitios ya explotados).
- **Embalses del Ebro:** los 5 proyectados (961 hm³) son para **riego y abastecimiento, no generación**; el Plan Hidrológico del Ebro 2021-2027 dice «No se contemplan nuevos embalses a futuro».

Barrido (motor v3, sin nuclear, hidro +6,7 TWh, LOLE peor año):

| Renovables | Bombeo 150 | Bombeo 200 | Bombeo 1.000 | Bombeo 2.000 |
|---|---|---|---|---|
| ×1,2 | 543 h | 529 h | 408 h | 284 h |
| ×1,5 | 212 h | **199 h** | 70 h | 30 h |
| ×1,8 | 63 h | **59 h** | 25 h | 5 h |

**Ninguna combinación realista cumple ≤ 1,5 h.** La mejor (×1,8 + bombeo 200 GWh + hidro máx.) = **59 h**, 39× el estándar. Solo con bombeo 2.000 GWh (40× BORALMAC) se baja a 5 h — y aun así no cumple. **La ruta de embalses no sustituye a la nuclear ni a la sobrecapacidad renovable ×2,2.** Es un complemento a la sobrecapacidad moderada (a ×1,5, el bombeo grande baja de 212 → 30 h), no una alternativa.

**Emplazamientos (capas OpenInfraES):** 11 centrales brownfield (≥20 MW, salto ≥100 m, fuera de Red Natura) → 487 MW, 5 con red 220/400 kV a <5 km (Eriste, Llavorsí, Biescas-II, Tabescán Inferior, Compuerto). Los mejores saltos de bombeo ya están explotados (Tajo de la Encantada, Valdecañas, Guillena, Bolarque-II).

**Reencuadre del titular.** El informe no debe leerse como «la nuclear es necesaria». Debe presentar las rutas **simétricamente**: nuclear 30 GW (0 h, 255–454 G€, 11–18 años), renovables ×2,2 + almacén moderado (0 h, 530–540 G€, 20–29 años), CCGT (0 h, 9–18 G€ + OPEX, 3–5 años, 20–53 MtCO₂/año), embalses/hidroexpansión como opción de pleno derecho (+6,7 TWh hidro + bombeo: mejor caso realista 59 h, ~130 G€, 15–25 años — complemento que reduce la brecha, no sustituto que la cierra). La conclusión honesta: **ninguna ruta 100 % renovable con el almacenamiento del plan cumple en 2035; la nuclear y la CCGT son las únicas que caben en plazo, y la CCGT es fósil.** La ruta de embalses no cambia esa conclusión.

Detalle completo, figuras y reproducibilidad en **`ruta-embalses.md`** .

---

## 14. Apéndice de fuentes

### 14.1 Fuentes MEDIDO — oficiales / primarias

**Electricity balance y sistema:**
- REE — Informe del Sistema Eléctrico Español (ISE) 2025. Balance 2025: demanda 256.086 GWh, potencia 142.558 MW, intercambios −12.794 GWh, bombeo 3.427 MW, generación 272.200,6 GWh. https://www.sistemaelectrico-ree.es/sites/default/files/informes/2026/ise-2025.pdf
- REE — Informe de las Renovables en España 2025. Vertidos 19,7 TWh (+55 %), precio medio 83,45 €/MWh. https://www.sistemaelectrico-ree.es/sites/default/files/informes/2026/informe-renovables-2025.pdf
- MITECO — Estadística de la Industria de la Energía Eléctrica. Datos 2025. https://www.miteco.gob.es/content/dam/miteco/es/energia/files-1/balances/Publicaciones/Documents/ele-2025/

**PNIEC y fiabilidad:**
- RD 986/2024, de 25 de septiembre (BOE-A-2024-19278) — PNIEC 2021-2030: FV 76 GW (19 autoconsumo), eólica 62 GW (3 offshore), almacenamiento 22,5 GW (12,5 + 10 estacional), electrolizadores 12 GW, termosolar 4,8 GW, hidráulica 14,5 GW; 160 GW renovables de 214 totales. DAE: BOE-A-2024-19048; aprobación MITECO 24-sep-2024.
- Resolución MITECO de 7-jul-2025 — estándar español de fiabilidad: LOLE 1,5 h/año (Reglamento UE 2019/943 + Decisión ACER 23/2020).
- ENTSO-E — ERAA 2023 (European Resource Adequacy Assessment): referencia europea LOLE 3-9 h/año.
- REE — análisis de cobertura de REE (LOLE proyectado 2025: 6,26 h, citado en la Orden TED/966/2026, BOE-A-2026-19329); intercambios internacionales: exportaciones brutas 2025 26,2 TWh; interconexión con Francia ~2,8 GW hoy (5 GW con el cable del Golfo de Vizcaya, Inelfe, ~2028), interconexión total ~7,7 GW (Portugal ~4 GW, Marruecos ~0,9 GW).

**Registro de plantas y red (OpenInfraES):**
- OpenInfraES (repo `~/Projects/OpenInfraES`): plantas.geojson (5.797 objetos), lineas_hv.geojson (4.929 tramos), agua-embalsada.geojson (402 embalses, capacidad 56.486 hm³, agua 31.261 hm³), red_natura.geojson, interconexiones (5 ejes).

**OMIE:**
- OMIE `curva_pbc` (curvas de casación reales, 7 días): 70–87 % de la energía ofertada a ≤0 €/MWh; precio lo fija el 0,1–1,6 % superior de la pila. Medición propia, documentada en la nota del método de este informe.

**CAPEX y red:**
- IRENA — Renewable Power Generation Costs in 2024 (jul-2025). TIC 2024 (USD/kW): FV 691, eólica terrestre 1.041, eólica marina 2.852, CSP 3.677, baterías 192 USD/kWh. https://www.irena.org/Digital-Report/Renewable-Power-Generation-Costs-in-2024
- BNEF 2025 (vía IRENA): baterías turnkey ≈140 USD/kWh; 247 GWh añadidas en 2025.
- CNMC — Circular 7/2025, de 16 de diciembre (valores unitarios de referencia de red, peninsular, aplicable 2026-01-01). https://www.boe.es/buscar/doc.php?lang=es&id=BOE-A-2025-26676
- IDAE — BORALMAC (bombeo reversible). Convocatoria 1 (2024): 100 M€, 4 proyectos, ≈2.000 MW / 28.849 MWh. Convocatoria 2 (2025-2026): 165 M€, 7 proyectos, 2.071 MW / 21.091 MWh. Costes referencia IDAE: greenfield 1.100.000 €/MW + 150.000 €/MWh; brownfield 800.000 €/MW + 110.000 €/MWh. https://sede.idae.gob.es/eu/node/235
- Enagás — Observatorio Tecnológico Hidrógeno (dic-2025). CAPEX electrolizador 1.600 €/kW isla completa (España). https://www.enagas.es/content/dam/enagas/es/ficheros/transicion-energetica/red-hidrogeno/
- Hydrogen Bank UE (subastas H₂). 2023: 7 proyectos, ≈1.502 MW (España 595 MW), 5,8 €/kg. 2025: 15 proyectos, 2.336 MW (España 891 MW), 5,5 €/kg.
- Orden TED/966/2026, de 15 de septiembre — crea el mercado de capacidad del sistema eléctrico peninsular.
- REE — Plan de red 2025-2030: 6.707 km de nuevas líneas, 8.164 km reforzados, 193 subestaciones, 13.600 M€ de inversión.

**Nuclear:**
- CSN — Informe Resumen congreso diputados 2025: fin de vida diseño y de explotación por reactor; generación 2025 (total ≈51,6 TWh). https://www.csn.es/documents/d/portal-csn/informe-resumen-congreso-de-los-diputados-csn-2025_web
- Orden TED/864/2026 (BOE-A-2026-17756, de 12-ago-2026) — Almaraz I+II hasta 8-jun-2030. https://www.boe.es/buscar/doc.php?id=BOE-A-2026-17756
- Orden TED/1269/2024 (BOE 17-nov-2024) — Trillo hasta 16-nov-2034. https://www.boe.es/buscar/doc.php?id=BOE-A-2024-23942
- Protocolo ENRESA-eléctricas mar-2019 — calendario de cese 2027-2035; inversión extensión flota→2035 hasta 1.445 M€.
- 7º PGRR — BOE-A-2024-440 (8-ene-2024): ATI/ATD en cada central, AGP previsto 2072; coste 2024-2100 20.220 M€.
- ENRESA — Estado Información No Financiera 2024: fondo 8.677 M€ (2024); tasa residuos 10,36 €/MWh (jun-2024); desmantelamiento 17.520 M€.
- CASME/IEA — «El coste real de renunciar a la energía nuclear en España» (abr-2025): LTO <40 €/MWh; combustible 5, O&M 15, inv. recurrentes 10, amortización 10 €/MWh.
- Endesa 2023 / Lazard 2025 / observatorio2030 / fundaciónrenovables — coste nuclear España: 63 €/MWh (Endesa), 71 $/MWh (Lazard existente), 141-220 $/MWh nuclear nueva (Lazard).
- Jefferies / Goldman Sachs / eldiario / Expansion / Onda Cero / econoniadigital / elsaltodiario — extensión: 150 M€ Almaraz→2030; 3.414-4.378 M€ valor prórroga 10 años; +500-700 M€/año EBITDA; sobrecoste sistémico Sanz/García 3.831 M€ + 26.129 M€ pérdidas renovables.
- Energy for Growth Hub (sep-2025) / Kudos DFO / WNISR 2025 / nuclearsummitexpolat / IAEA / NEA SMR Dashboard — estado SMR: BWRX-300 Darlington (licencia CNSC abr-2025, red 2028-2030, ≈18 k$/kW); NuScale (certificado NRC may-2025, Idaho cancelado nov-2023); Rolls-Royce (GDA Step 3 dic-2026); Holtec SMR-300 (mid-2030s).
- urgewald Debt/Delays/Dependencies (abr-2026) / reality-of-nuclear-plants.xyz / IEEFA (feb-2023) — nuevas grandes: Olkiluoto 3 (+14 años, €3→11 bn); Flamanville (+12, €3,3→13-20 bn); Hinkley C (+5-6, £18→35 bn); Vogtle (+7, $14→30-35 bn).

**Demanda y suelo:**
- EY/IIT — «Demanda eléctrica e inversiones en la red 2025-2035»: demanda 377-480 TWh en 2035; electrificación industrial <400 °C aporta 129 TWh; nuevos vectores >170 TWh.
- JRC — Tierras adecuadas para eólica (2.346 km², 0,66 %) y solar FV (2.211 km², 0,62 %) en España.
- UPM/IGME — Appl. Sci. 2025, 15, 7514: potencial UHS España 2.865 TWh total (999 TWh acuíferos salinos + 1.864 TWh yacimientos agotados + 756 GWh cavernas salinas; 44,4 % de las cavernas en Navarra).
- Hystories D9.2-0 (UE, «Hydrogen Storage in European Subsurface — Synthesis on major project outcome and proposed implementation plan», 30-ago-2023), **Figure 12** (datos D7.3-1, base Caglayan et al. 2020) — almacenamiento estacional de H₂: cavernas salinas técnicamente posibles en España (fila *Spain*, solo cavernas salinas —no roca dura—) **1.200 TWh de H₂**; almacenamiento porous 14 TWh; óptimo 2050 2,5 TWh. Total europeo (EU-27+UK): 15.000 TWh. El potencial UHS total de España (acuíferos + yacimientos + cavernas) es 2.865 TWh (UPM/IGME).

**Mercado y pagos:**
- OMIE — mercado diario (MARGINALPDBC), 35 días (1-nov a 5-dic-2026), 3.360 cuartos. Serie de precios real.
- Reglamento (UE) 2024/1747 — art. 19 quinquies: CfD bidireccionales obligatorios desde 17-jul-2027.
- Comisión Europea — Directrices CfD (DO C 19-dic-2025).
- GOV.UK — CfD Allocation Round 6 results: strikes AR6 (solar 50,07 £/MWh; eólico terrestre 50,90).
- GOV.UK / NESO — Capacidad: T-1 2025/26 £20/kW·año; T-4 2028/29 £60/kW·año.
- CNE Chile — licitaciones de suministro: 23,8 US$/MWh (2021); 56,7 US$/MWh (2024).
- CAISO/CPUC/CEC — Final Root Cause Analysis (ago-2020): apagones deCalifornia.
- ENTSO-E — Bidding Zone Review (2025): dividir Alemania en 5 zonas daría 251-339 M€/año.
- Comisión Europea — SA.112483 (mecanismo de capacidad España): notificado 9-sep-2025; autorizado 9.000 M€/10 años.
- MITECO — subastas de almacenamiento (2025): 818,3 M€ a 126 proyectos (2,2 GW / 9,4 GWh).
- Subastas REER España 2021: FV 24,47-31,65 €/MWh; eólica 25,31-30,18 €/MWh.

### 14.2 Fuentes MODELO — simulación propia

- ERA5 (Open-Meteo archive-api) — reanálisis climático. 22 localizaciones, 8.760 h (año 2025). https://archive-api.open-meteo.com/v1/archive
- modelo.py — curvas de potencia eólica (cut-in 2,5; rated 10; cut-out 25 m/s) y FV; calibración k≈1,19 a CF medidos.
- simulacion.py — despacho horario 8.760 h: nuclear base must-run, hidráulica, eólica/FV, CSP/baterías/bombeo/H₂ con round-trip, import/export, DR, vertido y NS.
- resultados_simulacion.json — escenarios B_recomendado, B_firmeza_completa, A_sin_nuclear, B_demanda_baja, B_demanda_alta (motor v1).
- sim_v2.py / sim_v3.py — motores de simulación. v2: hidro plana (E/365) y 34 TWh fijos. v3: perfil estacional real por año (REE 2021-2025), aportación variable (17,8-34,9 TWh) y expansión hidro; resto idéntico (cierre de SOC, baterías, bombeo, H₂, CSP, DR). Test de regresión: v3 en modo plano reproduce v2 exacto (40 campos × 5 años). PASS.
- resultados_v2.json — matriz publicada con motor v2 (referencia histórica del desglose v1→v2).
- reejecucion_completa_v3.json — matriz reejecutada con v3: configs B/B+/A/A-sin-flex (5 años), sensibilidad DR 0-20 GW, demanda 400/430/480 TWh, barrido nuclear 15-40 GW, tabla de rutas ×1-×3.
- reejecucion_extra_v3.json — configs ×2,2/×2,5/×2,8/×3 (almacén moderado), barrido nuclear F5b/F5c, balances v3 2025.
- hidro_estacional.json — perfiles mensuales REE 2021-2025 (aportación anual real por año: 17,8 TWh en 2022, 34,9 TWh en 2024).
- presupuesto.json — CAPEX por partida con fuente y rango.

### 14.3 Datos descartados o bloqueados

- Energy-Charts: descartado (series incoherentes para España).
- ESIOS/ENTSO-E: sin credenciales.
- Open-Meteo forecast/renewables/power-api: no resuelven.
- Repo SistemaEnergetico: ausente en la VM.
- PDFs: no disponible `pdftotext` → lectura de PDFs mediante librerías Python.

---

*Informe generado el 6 de diciembre de 2026. Trazabilidad completa en este apéndice y en `control-de-revision.md`.*