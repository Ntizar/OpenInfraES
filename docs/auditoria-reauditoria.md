# Reauditoría W20 — Corpus Plan Renovable 2035 / Alternativo 2050 (PDFs servidos)

**Fecha:** 2026-12-08 10:26 UTC · **W20 (Leo)** · **Fuentes: PDFs servidos (túnel 8090) + repo**

## VEREDICTO: COHERENTE

| Resultado | Número |
|---|---|
| ❌ FALLAS | **0** |
| ⚠️ Advertencias | 0 |
| ✅ Comprobaciones OK | 47 |

> Reauditoría sobre los **PDF compilados y servidos** (no markdown). Solo lectura: no se compila ni se edita.
> Script: `w20_reaudita.py` (reejecutable). Objetivo: COHERENTE con 0 fallos.

---

## Las 8 comprobaciones de Leo

- ✅ **1. SHA256 repo ↔ servido (8 ficheros)**: 8 OK, 0 fallos, 0 warns
- ✅ **2a. LCOE 162/230 presentes**: 2 OK, 0 fallos, 0 warns
- ✅ **2b. LCOE retirados ausentes**: 4 OK, 0 fallos, 0 warns
- ✅ **3a. Factura retail 25,09→16,41→16,05**: 3 OK, 0 fallos, 0 warns
- ✅ **3b. 16,95 etiquetado coste de sistema**: 1 OK, 0 fallos, 0 warns
- ✅ **4a. LOLE 272–693 envolvente**: 2 OK, 0 fallos, 0 warns
- ✅ **4b. Sin 700 suelto**: 0 OK, 0 fallos, 0 warns
- ✅ **4c. Etiquetas de escenario**: 1 OK, 0 fallos, 0 warns
- ✅ **5. Cero cadenas internas**: 9 OK, 0 fallos, 0 warns
- ✅ **5b. Sin secciones en inglés**: 1 OK, 0 fallos, 0 warns
- ✅ **6a. Índice impreso == outline**: 4 OK, 0 fallos, 0 warns
- ✅ **6b. Figuras presentes**: 4 OK, 0 fallos, 0 warns
- ✅ **6c. Tablas sin desbordar**: 0 OK, 0 fallos, 0 warns
- ✅ **7a. §3.5 presente**: 1 OK, 0 fallos, 0 warns
- ✅ **7b. Cuello = caso por recurso**: 1 OK, 0 fallos, 0 warns
- ✅ **7c. Congestión diseño 0 h**: 1 OK, 0 fallos, 0 warns
- ✅ **8a. Canarias 272 h**: 1 OK, 0 fallos, 0 warns
- ✅ **8b. Baleares 1.719 h**: 1 OK, 0 fallos, 0 warns
- ✅ **8c. Parques por recurso**: 1 OK, 0 fallos, 0 warns
- ✅ **8d. 'Alcance y límites' presente**: 1 OK, 0 fallos, 0 warns
- ✅ **8e. Cobertura anual ↔ EENS**: 1 OK, 0 fallos, 0 warns

---

## Hallazgos detallados

✅ **Sin fallos.** El corpus servido es COHERENTE.


---

## Verificación visual (inspección manual W20, render 200 dpi)

- **Índice impreso** (p.3 plan-renovable-2035): limpio, legible, sin desbordamiento.
- **Gantt** (p.4 gantt-y-costes): las 4 figuras (despliegue I/II, cierre 2033-2035, post-2035) legibles — tareas, años, valores de barras y CAPEX. Sin desbordamiento ni truncado.
- **Figuras p.10 plan-renovable-2035**: limpias a 200 dpi. Los «defectos» de baja resolución (anotación recortada arriba, ejes X tapados abajo) fueron **falsas alarmas** del modelo de visión — verificado con recorte a alta resolución: anotación «máx. 48.9 GW» completa y ejes X (0-250 / 0-140) enteros con margen claro al pie de figura.
- **Figura 6 p.31 plan-alternativo-2050** (LOLE/EENS por zona, 3 paneles): legible, sin desbordamiento.
- **Etiquetas `[MEDIDO]`/`[MODELO]`**: son **etiquetas de procedencia intencionadas** (dato medido vs modelado), **NO** placeholders sin rellenar. Convención del documento: «Todas las cifras con fuente o etiqueta [MEDIDO] / [MODELO]». Buena gobernanza de dato.
- **Única nota menor** (estética, no defecto): el texto de fuente/notas al pie va en letra muy pequeña — legible con zoom.

## Decisión pendiente para Leo (NO es fallo de coherencia)

- **LOLE stress-case «345-700 h»** (caso-stress A sin DR ni importaciones) en informe-final: está **etiquetado** (no es «700» suelto), pero **excede la envolvente canónica 272-693**. La envolvente declarada —«272 h (escenario A, DR 20)–693 h (escenario B, DR 0)»— es correcta y tiene etiqueta de escenario en cada extremo. El stress-case es un escenario adicional etiquetado. **Confirmar**: ¿la envolvente debe ampliarse a 272-700 (incluyendo el stress-case) o el stress-case queda como escenario aparte (estado actual)?

---

*W20 — Leo. Reauditoría sobre PDFs servidos (túnel 8090) + verificación visual manual. Solo lectura. Sin push, sin commit.*