# vendor/tripes

Datos de [`ahorrandocon20/tripes`](https://github.com/ahorrandocon20/tripes) — **MIT** (ver `LICENSE`).

- `airports_es.csv` — aeropuertos de España con ciudad, coordenadas, estación de tren más cercana,
  minutos y coste orientativo del traslado estación⇄aeropuerto. Lo usa `viaje_barato.py` para resolver
  ciudades y combinar tren+vuelo.

El código de tripes no se importa: se reescribió a biblioteca estándar en `viaje_barato.py`
(patrones de combinación, colchón, poda por precio, caché). Crédito: «chollotrip contributors».