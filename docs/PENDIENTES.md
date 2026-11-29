# Capas pendientes de meter

Lista de trabajo, no de deseos. Cada fila dice **de dónde saldría el dato** y **cuánto cuesta**.
Lo verificado está probado con `curl` desde la VM; lo demás se marca como tal.

Estado a 2026-11-29: **105 capas con datos** + 3 en imagen, 17 grupos, 129 entradas de catálogo.
Hechos de esta lista: el 1 (relieve) y el 4 (focos activos), ver abajo por qué el 4 no salió como se pensaba.

---

## Prioridad 1 — lo que cierra huecos conceptuales

### 1. ✅ HECHO (29-nov) — Relieve legible (curvas de nivel y MDT)
- **Qué aporta**: hoy el grupo «Relieve» son cimas y alineaciones. Sin sombreado ni curvas no se
  entiende un embalse de bombeo (cota superior / inferior) ni por qué una línea cruza un collado.
- **Fuente verificada**: `https://servicios.idee.es/wms-inspire/mdt` — capas `curvasnivel`,
  `EL.ContourLine`, `EL.ElevationGridCoverage`, `puntosacotados` (GetCapabilities comprobado).
- **Formato**: WMS imagen (el visor ya sabe pintar `tipo:"wms"` con EPSG:4326).
- **Coste**: bajo. Una capa, sin descarga, sin licencia que evaluar (IGN, CC BY 4.0).
- **Ojo**: el WMS no soporta 3857; el visor ya pide 4326 para estos servicios.
- **Hecho**: capas `relieve` (`EL.ElevationGridCoverage`) y `curvas-nivel` (`EL.ContourLine`),
  con `version:"1.1.1"` y `SRS=EPSG:4326` (probado: 56 teselas con píxeles a zoom 13). Las capas
  de imagen no cuentan como capas con datos ni entran en catálogo, ámbito ni diccionario.

### 2. Hidráulica de bombeo, separada de la de gravedad
- **Qué aporta**: `hidro` ya filtra `["hydro","pumped_hydro"]` pero los pinta **igual**. El bombeo
  es otra cosa: mueve agua entre dos embalses y es lo que explica los saltos de cota.
- **Fuente**: la misma `datos/plantas.geojson` (ya descargada). Cero descarga nueva.
- **Coste**: muy bajo. Dividir la capa, color propio, y cruzar cada bombeo con sus dos embalses
  más cercanos para enseñar «superior / inferior» en la ficha.
- **Pendiente de decidir**: el cruce por proximidad es una **estimación**, no un dato del editor.
  Si se hace, la ficha debe decirlo.

### 3. Avisos meteorológicos en vigor (AEMET, CAP)
- **Qué aporta**: el visor tiene clima interpolado (IDW) pero no la alerta oficial: nivel, fenómeno,
  ámbito y vigencia. Es el dato que la gente mira de verdad.
- **Fuente**: AEMET publica CAP por fenómeno (`/documentos_d/eltiempo/prediccion/avisos/...`).
  Ya hay `scripts/aemet.py` en el repo: comprobar si sirve y ampliarlo, no reescribirlo.
- **Formato**: XML CAP → GeoJSON de zonas (AEMET ya tiene `aemet_zonas`).
- **Coste**: medio. Requiere parsear CAP y casar zona con polígono.

### 4. ✅ HECHO (29-nov) — Focos de calor activos (NASA FIRMS)
- **Qué aporta**: la capa actual es el **histórico** de superficie quemada. `ms:effis.nrt.ba.poly`
  da lo que está ardiendo ahora (verificado en el GetCapabilities).
- **Fuente**: mismo WFS de EFFIS, capa `ms:effis.nrt.ba.poly`.
- **Coste**: bajo (el parser GML ya existe en `scripts/incendios_effis.py`).
- **Ojo**: TTL corto (1 h), y es MODIS: manchas de 250 m, no el parte oficial.
- **Cómo se hizo, y por qué no con EFFIS**: `ms:effis.nrt.ba.poly` (y `nrt.ba.point`) devuelven
  **geometría sin un solo atributo** — ni país, ni fecha, ni hectáreas —, así que había que
  recortar por caja y adivinar el país. Se comprobó también que `CQL_FILTER=COUNTRY='ES' AND
  LASTUPDATE>=…` lo corta el WAF (403) y que el filtro de fecha por sí solo se ignora (devolvió
  incendios de 2016). Fuente final: los CSV públicos de **NASA FIRMS** (MODIS C6.1 + VIIRS
  NOAA-20, 24 h, sin clave), que sí traen lat/lon, hora, confianza y FRP. `scripts/incendios_activos.py`
  agrupa los píxeles a 3 km (`pixeles`, `frp_total_mw`), filtra confianza y descarta lo que cae
  fuera de las cajas de península, Baleares y Canarias. En el cron vivo, cada hora.

---

## Prioridad 2 — infraestructura que falta

### 5. Emisiones industriales (PRTR)
- Complejos con emisiones al aire, agua y suelo, declaradas por el propio industrial.
- `prtr-es.es`: descarga por complejo (Excel/CSV), no hay API. Coste **medio-alto** (scrapeo).
- Licencia: reutilización del MITECO, con atribución.

### 6. Puntos de recarga de vehículo eléctrico
- Registro del MITECO / plataforma de recarga. Cambia a menudo; TTL corto.
- Coste medio: hay que ver qué administración publica el listado completo.

### 7. ✅ HECHO como MAPA (29-nov) — Zonas inundables (SNCZI), no como objetos
- **No** por el SNCZI completo: sus shapefiles son de 834 MB por periodo de retorno.
- Vía viable: ARPSI (áreas de riesgo potencial significativo) por cuenca, mucho más ligero.
- Coste medio; hay que resolver una descarga por demarcación.
- **Cómo quedó**: el vectorial son 834 MB por periodo de retorno, así que se metieron tres capas
  WMS del SNCZI servidas por el IDeE (`NZ.Flood.FluvialT100`, `FluvialT500`, `MarinaT100`), con
  `es.puedo_responder` contestando `solo_mapa: true`. Es la diferencia entre «no lo tengo» y
  «lo tienes como mapa, no como tabla». Consultar por punto exigiría el vectorial o GetFeatureInfo.

### 8. Vertederos y suelos contaminados — BLOQUEADO por la fuente
- MITECO publica el inventario, pero **como listado de expedientes, sin coordenadas ni geometría**:
  no hay una capa vectorial oficial descargable que se pueda pintar. OSM tiene `landuse=landfill`,
  con calidad desigual y sin expediente. Antes de meterlo hay que decidir si vale un dato
  colaborativo para esto; hoy no se ha metido, y no por falta de tiempo.

### 9. ✅ HECHO (29-nov) — Autopistas de peaje y cabinas (OSM)
- MITMA publica el catálogo de concesiones (titular, tramo, año de reversión) pero **sin
  geometría**; emparejar 5.400 tramos por nombre de autopista es un cruce a mano que se puede
  hacer, pero no era el cuello de botella. Se hizo con OSM (`toll=yes` + `barrier=toll_booth`),
  que trae geometría y operador: 5.412 tramos, **3.271 km** de autopista de peaje, 763 cabinas
  agrupadas (688 sin nombre). `scripts/peajes_osm.py`, capas `peajes` y `peajes-cabinas`.
- **Pendiente fino**: el año de reversión de cada concesión solo está en el catálogo del MITMA.
  Es una tabla (una fila por concesión) y se puede colgar por `ref` de autopista.

### 10. Peligrosidad sísmica (no sismos)
- `sismos` es lo que ha temblado; falta el mapa de peligrosidad del IGME (aceleración esperada).
- Coste medio: raster o polígonos por comarca.

---

## Prioridad 3 — enriquecer lo que ya hay

### 11. ✅ HECHO (29-nov) — Calidad del aire: valores en vivo (ICA)
- Existe `calidad-aire-estaciones`; faltaba el dato de la última hora por estación.
- **Fuente real**: `https://ica.miteco.es/datos/ica-ultima-hora.csv`, público, sin clave, se
  reescribe cada hora. No hizo falta EEA ni registro.
- `scripts/calidad_aire_vivo.py`: 546 estaciones con índice (1-6) y contaminante causante.
  El CSV repite estación con índice vacío (se descarta), marca 0 = sin dato (se descarta) y
  **multiplica por 10 el índice cuando la estación midió menos contaminantes** (se divide y se
  marca `parcial`). Capa `calidad-aire-vivo`, color por categoría.

### 12. Aforos: caudal en vivo
- Existe `aforos`; el SAIH publica caudal por estación. Cruzar ambos da «este río lleva X».
- Coste medio-alto según cuenca (cada confederación publica distinto).

### 13. Embalses: cota y volumen
- Existe `embalses` con volumen. Añadir **cota** permitiría ordenar bombeo superior/inferior
  de verdad, no por proximidad.

---

## Descartado conscientemente

- **SNCZI completo como objetos**: 834 MB por periodo; solo tiene sentido como WMS.
- **Cartografía catastral completa**: enormes volúmenes y licencia con condiciones propias.
- **Runt del IGN por municipio entero**: ya hay `nucleos`; el callejero a nivel nacional no
  cabe en GitHub Pages ni se lee en un mapa.

---

## Regla para cualquier capa nueva

1. Fuente con URL y licencia **evaluada** antes de escribir el script (no después).
2. `origen` declarado en `ORIGEN` (`api`, `fichero`, `visor`, `pdf`, `osm`, `comunidad`,
   `elaborado`): si sale de un PDF o de otro mapa, se dice.
3. Fecha del dato, fecha de descarga y **TTL** en `catalogo.py`.
4. Cadena completa: `fuentes_visor.py` → `catalogo.py` → `cifras.py` → `snapshot.py` → `validar.py`.
5. Nunca cargar las 101 capas a la vez para probar: por grupos, en pestaña nueva.
