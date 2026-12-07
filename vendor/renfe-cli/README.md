# vendor/renfe-cli

Datos de [`luisgonzaleznf/renfe-cli`](https://github.com/luisgonzaleznf/renfe-cli) — **MIT** (ver `LICENSE`).

- `stations.json` — listado de estaciones y agrupaciones geográficas de Renfe (código UIC, nombre,
  tipo de agrupación). Lo usa `viaje_barato.py` para resolver «Madrid» → grupo MADRI, «Santiago de
  Compostela» → 31400, etc.

El cliente de Renfe no se importa: su flujo anónimo (tienda legacy formulario→DWR→trenes con tarifas,
y API nueva token público→search-travel→journey-search) se reescribió a biblioteca estándar en
`viaje_barato.py`, incluido el lector de literales JavaScript que nunca evalúa nada.
Crédito: «luisgonzaleznf».