# Resumen ejecutivo — Sistema eléctrico español 100 % renovable en 2035

**W5 (Leo) · 2026-12-06 · una página · detalle y fuentes en `plan-renovable-2035.md` y `fuentes.md`**

---

## El diagnóstico (dato medido, no opinión)

Con las curvas de casación reales de OMIE (`curva_pbc`, 7 días, medición W6): el **70–87 % de la
energía se oferta a ≤0 €/MWh** y el precio lo fija el **0,1–1,6 % superior de la pila**. **El problema
de España no es que falte energía barata — ya sobra — es que la punta invernal la pone una pila muy
fina de gas.** La respuesta es **almacenamiento y firmeza**, no más MW renovables sin firmeza.

## La respuesta en una frase

Un sistema 100 % renovable en 2035 es posible con **≈163 GW de nueva renovable** (eólica +96, FV +67)
y **≈2.380-2.880 GWh de almacenamiento**, manteniendo la nuclear (7,1 GW) como puente hasta fin de
vida y sacando todo el fósil en 2032. Coste **241–417 G€ en 10 años (24–42 G€/año, 1,5–2,6 %
PIB/año)**.

## Las cifras que manda W6 (para cerrar los €/MWh) — corregidas con CF medido

| | Valor |
|---|---|
| Demanda 2035 (central) | 430 TWh (rango 377–480) |
| Generación renovable | **≈460 TWh** (eólica 237, FV 186, CSP 4, hidro 39) + nuclear puente 52 TWh |
| Eólica / FV | 130 GW / 110 GW |
| Baterías | 35 GW / **180 GWh** (5,1 h) |
| Bombeo | 15 GW / **150 GWh** (10 h) |
| CSP | 5 GW / **50 GWh** (10 h) |
| H₂ moderada / completa | 22 GW / **2.000 GWh** / 40 GW (≈91 h) · 25 GW / **2.500 GWh** / 45 GW |
| **Almacenamiento total** | **≈2.380 GWh** (moderada) / **≈2.880 GWh** (firmeza completa) |
| Energía no servida | **0,47 % (220 h)** moderada · **0,25 % (136 h)** firmeza completa |
| Vertido | 10,6 % |
| Fiabilidad recomendada | **NS 0,25 % (136 h)** con firmeza completa |

**Nota de conservadurismo:** el CF usado es el **medido nacional 2025** (eólica 20,78 %, FV 19,31 %).
La eólica 2035 (turbina nueva + repowering) puede alcanzar 22-25 % → la NS real bajaría a ~0,2-0,3 %.
El plan usa el medido para **no sobreestimar el recurso**.

## Lo que cambia respecto al PNIEC

1. **El PNIEC no dimensiona la firmeza invernal ni el almacenamiento estacional** — y es justo donde
   se cae el sistema (4 calmas >24 h, punta neta 58 GW). Aquí va el dinero.
2. **Subestimó FV** (objetivo 2030 39,2 GW; en 2025 ya se superó) y **sobreestimó la eólica**
   (faltan +16 GW en 5 años; el plan añade repowering, +43 GW barato).
3. **Cerrar la nuclear antes sin plan de firmeza encarece** la NS (0,77 % sin nuclear vs 0,25 % con
   puente + firmeza completa). Traza ingenieril: mantener la nuclear hasta fin de vida, no cerrarla por
   ideología.
4. **El mercado de capacidad (Orden TED/966/2026) es la pieza que faltaba**: la energía renovable no
   necesita subvención de precio (ya vale ≤0 €/MWh); necesita **remuneración de firmeza por
   capacidad**. W6 fija los coeficientes de firmeza (H₂, bombeo).

## El riesgo gordo

**El H₂ (44–148 G€) es una apuesta, no una certeza**: sin fuente verificada de coste a esta escala y
con un pipeline de subastas (≈0,9 GW en España) 20× menor que los 22-25 GW del plan. Y **la red es el
cuello de plazo** (corredores 400 kV tardan 6-10 años). Sin red ni firmeza, los MW solares solo
suben el vertido (hoy 19,7 TWh, +55 %). **La demanda alta (480 TWh) rompe el sistema** (NS 1,20 %) sin
firmeza adicional.

## Honestidad (lo que no cuadra)

- Balance de la simulación: **cierra en ±3 %** (pérdidas de round-trip del almacenamiento, sobre todo
  H₂ al 42 %). El balance **real** 2025 (REE) sí cuadra exacto.
- Perfiles horarios = **ERA5 (modelo)**, calibrado a CF **medidos** (eólica 20,78 %, FV 19,31 %,
  nuclear 83 %). CF eólico conservador (2025); la NS sale alta a propósito.
- Energy-Charts **descartado** (datos físicamente imposibles para España); ESIOS/ENTSO-E **sin clave**.
- Capa red de OpenInfraES **caducada** (TTL 30 d); bombeo 15 GW en el **techo** del potencial español.
- Ninguna cifra es «oficial»: es ingeniería propia (dato medido + modelo). Validar con datos horarios
  reales y estudio de red de REE/UNESFA antes de comprometer dinero.

---

*Documento sin commitear — pende ✅ de David. Coordinación: Leo (W5). Pagos €/MWh: W6
(`mercado-y-pagos.md`).*