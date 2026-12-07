# Viaje más barato (tren + vuelo con precios reales)

OpenInfraES ya planificaba viajes con **horarios** (RAPTOR sobre el GTFS del NAP + vuelos de Aena),
pero no sabía **cuánto cuestan**. Esta pieza añade el precio: «cómo ir más barato de Alicante a
Tenerife el 21 de diciembre» devuelve las opciones ordenadas por precio total, con las horas de cada
tramo y los enlaces de compra.

## Qué se portó y de dónde

Dos proyectos MIT, reescritos a **biblioteca estándar** (el contenedor de producción no tiene
dependencias). No se importan como paquete: su código es la especificación.

| Origen | Licencia | Qué se aprovechó |
|---|---|---|
| [`ahorrandocon20/tripes`](https://github.com/ahorrandocon20/tripes) | MIT | Patrones tren→vuelo, vuelo→tren y tren→vuelo→tren; colchón de 150 min; traslados estación⇄aeropuerto (`airports_es.csv`); poda por precio; caché de 6 h; enlaces de compra; aviso de *self-transfer*. |
| [`luisgonzaleznf/renfe-cli`](https://github.com/luisgonzaleznf/renfe-cli) | MIT | Flujo anónimo de la tienda legacy de Renfe (formulario → DWR → lista de trenes con tarifas) y de la API nueva (token público → `search-travel` → `journey-search`); listado de estaciones (`stations.json`); lector de literales JavaScript que **nunca evalúa** nada. |

Los datos de terceros se vendorizan con su LICENSE en `vendor/tripes/` y `vendor/renfe-cli/`.

**Mejora sobre tripes:** las horas de Ryanair (`farfnd`) son **locales de cada aeropuerto**. tripes
las trata todas como peninsulares y en Canarias se equivoca una hora. Aquí cada aeropuerto lleva su
zona (`Atlantic/Canary` o `Europe/Madrid`) y la cuenta se hace en hora peninsular.

## Qué NO entra (y se declara)

**Alsa y Vueling** quedan fuera: sus endpoints exigen huella TLS de navegador (`curl-cffi`),
incompatible con el servidor stdlib. El terrestre es **Renfe** y el aéreo **Ryanair**. Cuando Ryanair
no vuela una ruta (p. ej. Alicante→Tenerife, que cubre Vueling), el sistema lo **dice** y sugiere
Vueling; nunca inventa un precio.

`farfnd` es un endpoint público **no oficial** de Ryanair: puede cambiar o caer sin aviso. Si un
proveedor falla, la búsqueda sigue con el otro y el fallo se declara en los avisos.

## Cómo funciona

- `viaje_barato.py` — motor (stdlib pura: `urllib`, `http.cookiejar`, `zoneinfo`). Resuelve cada
  ciudad a sus aeropuertos y su estación, pide a Ryanair la tarifa mínima por destino (una petición
  por aeropuerto de salida, en paralelo), pide a Renfe los trenes con tarifa, combina los patrones con
  el colchón de 150 min + traslado, poda por precio (no pide el tren de una ciudad cuyo suelo ya no
  entra en el top) y cachea 6 h. Renfe: tienda legacy antes del 2027-01-25, API nueva desde esa fecha.
- `chat_openinfra.py` — `accion_viaje_barato()` + parser de fechas (`_fecha_viaje`: ISO, día/mes,
  «21 de diciembre», «mañana», «el viernes»). La intención «más barato / cuánto cuesta ir» se
  despacha **antes** que la ruta a secas.
- `servidor_nan.py` — la respuesta determinista gana al modelo (aunque no haya opciones que dibujar).
- `scripts/mcp_openinfra.py` — herramienta `es.viaje.barato` (origen, destino, fecha opcional).
- `ia.js` — cada opción muestra su **precio**, la nota cita la fuente real (Ryanair/Renfe) y los
  **enlaces de compra** se refrescan con la opción activa. El trazado es orientativo (recta el tren,
  arco el vuelo): el dato bueno son las horas, los precios y los enlaces.

## Uso

```bash
python3 viaje_barato.py Alicante Tenerife 2026-12-21
python3 viaje_barato.py Madrid Palma --json
python3 viaje_barato.py Madrid Santiago            # fecha por defecto: mañana
```

En el visor: «cómo ir más barato de Madrid a Palma el viernes». Por MCP: `es.viaje.barato`.

## Pruebas

```bash
python3 scripts/probar_viaje_barato.py            # offline: parser, estaciones, combinación, caché, presentación
python3 scripts/probar_viaje_barato.py --live     # + Ryanair y Renfe reales
python3 scripts/mcp_openinfra.py --test           # autochequeo MCP (incluye es.viaje.barato)
```

La búsqueda tarda 10-25 s en frío y <1 s con la caché de 6 h. Los precios son tarifa básica de adulto
sin descuentos, del momento de la búsqueda. Los billetes de patrones combinados son **separados**
(self-transfer): si el tren se retrasa y se pierde el vuelo, la aerolínea no responde.