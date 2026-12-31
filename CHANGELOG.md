# Cambios

## 31 de diciembre de 2026 · Catálogo y documentación

- La portada separa los temas y las vistas del visor de los registros del catálogo. Las guías de movilidad, consultas y operación conservan los ejemplos y cálculos.
- El catálogo para agentes y `es.capa.lista` distinguen WMS de ArcGIS REST y publican el servicio y la subcapa. El renderizador del visor mantiene su configuración.
- Las pruebas comparan los identificadores, temas, subtemas, rutas y protocolos de la versión generada con los del visor.


## 29 de diciembre de 2026 · Nueve capas territoriales del Atlas Nacional de España en el visor

- **`scripts/ane_capas.py`** → nueve GeoJSON + recibo en `datos/ane-*.geojson`: los FeatureServer
  públicos de la organización de ArcGIS Online del ANE
  (`services4.arcgis.com/bFQCiZqoe0LrqfWM`, 123 servicios, CC BY 4.0). Se leen con `f=geojson`,
  `outSR=4326`, paginado por `objectIds` de 200 en 200 y simplificación `maxAllowableOffset` en
  el servidor. Cada capa comprueba al bajar que el servicio declara el mismo número de objetos
  que ids (8.217, 8.205, 8.135, 4.506, 86, 52, 11, 17 y 875) y no escribe si no cuadra.
- **Demografía** (`subgrupo: Atlas Nacional · Municipios`): densidad de población municipal 2020
  (rampa logarítmica, `densidad_2020`), grado de juventud 2018 (`porc_jovenes`, 0–27,7 %),
  crecimiento de población 1996–2022 (`variacion_hab` y `variacion_pct` calculada) y las 4.506
  **poblaciones deshabitadas** de 2016 (puntos).
- **Ciudad**: las 86 **áreas urbanas** de 2018 con población y superficie (Madrid, 6,27 M en
  4.992 km²). **Medio ambiente**: **paisajes de España** (52 unidades, península, Baleares y
  Norte de África), **paisajes de Canarias** (11) y **formaciones vegetales actuales** (17).
  **Sanidad**: **zona de influencia de 30 km de hospitales** (875 buffers con camas y municipio).
- **Fuera a propósito**: los aforos `DGC_TRAFICO` del ANE (3.623 estaciones) duplican
  `hermes-imd-estacion-*` de 2024, que es más nuevo y trae año; y las capas del ANE de ámbito
  mundial. Los 2.512 mapas temáticos (`ane.html`) siguen siendo láminas JPG/PDF, no capas GIS.
- `catalogo_html.py` recibe el enlace a `ane.html` para que el enlace sobreviva a la
  regeneración del catálogo; `cifras.py` deja el inventario en **492 capas · 1.232.698 objetos**.

## 29 de diciembre de 2026 · Catálogo de los mapas temáticos del ANE (2.512 fichas)

- **`ane.html`**: catálogo navegable de los mapas temáticos del Atlas Nacional de España, a
  partir de la ficha del CNIG (`centrodedescargas.cnig.es/.../mapas-tematicos-ane`). Buscador
  por título/tema/subtema, filtros de tema, subtema y año, y «solo con datos»; cada ficha
  enlaza al JPG, a la descarga completa (ZIP), a la versión interactiva y al geoportal del ANE.
- **`scripts/ane_mapas.py`** → **`datos/ane_mapas.json`** (1,88 MB) + recibo: **2.512 mapas**
  (24 temas, 1900–2026; 2.115 con datos brutos, 2.219 con JPG y 874 con versión interactiva).
  Sale de la API Semantic MediaWiki del geoportal (`atlasnacional.ign.es/api.php`,
  `action=ask` sobre `Category:Mapas`, 2.645 archivos; se descartan 133 sin propiedades, casi
  todos fotogramas de la COVID-19).
- **La descarga no se automatiza**: la serie RTANE del CNIG lista 5.556 ficheros (cada mapa
  suele salir dos veces: paquete SHAPEFILE/PDF/JPG y PDF solo mapa) y su botón pasa por
  reCAPTCHA. Los enlaces del catálogo abren la ficha del CNIG en el navegador.
- Enlaces añadidos desde el visor (`index.html`) y el catálogo (`catalogo.html`).

## 24 de diciembre de 2026 · La IMD de la red del Estado pasa de 2021 a 2024 (HERMES)

- **`trafico-imd`**: de **4.921 a 10.376 tramos** (24.855 km) con la IMD de **2024**, la última
  que publica Transportes. Fuente: HERMES, capa 198 «IMD total (por tramo)»
  (`mapas.fomento.gob.es/arcgis/rest/services/Hermes/HERMES_CARRETERAS`, `Dato_desde`
  2024-01-01, `Dato_hasta` 2024-12-31, alta en el servicio el 2026-04-06). El FeatureServer del
  «Mapa de tráfico de la DGC» (`Mapa_de_tráfico_de_la_DGC_2021`) se quedó en 2021 y es de donde
  salían los 4.921 tramos anteriores.
- **Cifras**: IMD mediana 7.555 veh/día, p90 40.893, máxima 185.343 (M-40, pk 22,24-22,74). Tipo
  de vía (capa 94) y provincia (capa 91) se cruzan por carretera + PK medio: 51 tramos sin tipo y
  38 sin provincia (34 con `Titular` nulo). Se descartan 8 filas idénticas de la AC-11.
  `imd_pesado` = IMD × `Pesados`/100 (porcentaje publicado) e `imd_ligero` el resto.
- **`trafico-ccaa`**: de **7.869 a 13.324 tramos**; la base estatal va a 2024 y Madrid queda en
  877 tramos (406 estatales + 471 autonómicos, 3.193 km). `PROVINCIA_A_CCAA` entiende ya las
  formas de HERMES (Alicante, Castellón, Valencia, Álava) además de las cooficiales.
- **Hueco conocido**: la capa 198 de HERMES no trae Ceuta ni Melilla (0 filas con `ML-%` ni con
  `N-352/354/362`), y Baleares y Canarias no tienen red del Estado (transferida): al filtrar esas
  comunidades solo queda la red autonómica que publique cada una.

## 24 de diciembre de 2026 · Aforos por estación (puntos) y serie 2018-2024 de Madrid

- **Estaciones como punto (`trafico-estaciones`)**: la capa pasa de 1.074 a **1.547 estaciones**.
  Madrid aporta **473 puntos** de 2024 desde `IDEM_V_DGC_ESTACIONES_24` del GeoServer IDEM de la
  DGC (mismo WFS que los tramos), con `tipo_estacion` y `km` (punto kilométrico) nuevos. Se
  normaliza `ID_ESTACION` a texto (entero en 2018-2023, texto en 2024) y se quitan dos filas
  idénticas. La partición gana `comunidad-de-madrid.geojson`.
- **Serie anual de Madrid (`trafico-madrid-anual` y `trafico-madrid-estaciones-anual`)**: todo el
  histórico público del visor, **2018-2024**, partido **por año** (no por CCAA). Tramos: 3.166
  objetos (427 en 2018 → 471 en 2024, 2.484 km, 6 con `imd: null` en 2024). Estaciones: 3.187
  objetos (436 → 473). La IMD media por estación cuenta la recuperación: 11.989 (2018), 9.728 el
  año de la pandemia, 12.810 en 2024.
- **Visor**: cuando hay dos capas filtrables encendidas manda la **última** que se enciende
  (`FILTRO.seq`), y cada capa arranca en su valor por defecto, para que el selector de `ccaa` no
  pise el de `anio`. Las dos capas anuales traen filtro por año con el año más reciente puesto.
- **Nota de fuente**: el WFS entrega 475 estaciones en 2024; quedan 473 tras quitar las dos
  filas repetidas y se conservan las 7 sin IMD como `null`.

## 24 de diciembre de 2026 · IMD de la red autonómica de Madrid (DGC 2024)

- **Tráfico (`trafico-ccaa`)**: la Comunidad de Madrid entra con **471 tramos** de su red propia
  (2.484 km, 197 carreteras, año 2024) y se suma a los 208 estatales de 2021 que ya había; la capa
  pasa de 7.398 a **7.869 tramos**. Fuente: WFS del GeoServer público del visor de carreteras de la
  DGC (`idem.comunidad.madrid/geoserver3`, capa `IDEM_V_DGC_TRAMOS_24`, GeoJSON, sin clave), que es
  de donde bebe el estudio «Tráfico-IMD». Contrastado con el estudio: la IMD media ponderada por km
  da 8.952 y los pesados 738 (el estudio publica 8.956 y 739); M-45 125.759 en el pk 8,3-9,05 y
  M-607 100.804 en el 13,66-17.
- **Por qué no el portal ni el PDF**: el conjunto 1906160 de `datos.comunidad.madrid` solo trae la
  media de la red y los vehículos-km por año (no hay aforo por estación, aunque el CSV y el JSON
  existan); el PDF anual (26 MB) es imagen sin capa de texto y el ZIP por carretera pesa 1,4 GB de
  perfiles horarios. Se cae 1 fila repetida (M-862) y 4 tramos sin geometría; 6 tramos con IMD
  nulo se quedan con `imd: null`, no a cero.

## 21 de diciembre de 2026 · OpenInfraES se presenta como agrupador de datos para agentes

- **README**: reescrito con el título que explica lo que es —«OpenInfraES — el agrupador de datos de
  España para agentes»— y un orden que empieza por qué es, cómo se conecta un agente en 30 segundos,
  tabla «quiero… → herramienta», qué se puede construir, qué hay dentro, el contrato del dato y
  cómo se incorpora una capa. El detalle de uso, el changelog y el procedimiento salen a
  `docs/VISOR-USO.md` y `docs/CAPAS-QUE-HAY.md` (conservado, no borrado). La instrucción falsa de
  crons (`scripts/refresco_con_bloqueo.sh`) queda corregida.
- **Cara al agente**: `llms.txt` y `robots.txt` en la raíz (servidos por producción); el
  `instructions` de `initialize` del MCP explica el arranque (es.puedo_responder; las 5 es.capa.*;
  leer `isError`, `parcial`, `meta.frescura`; citar con fecha); herramienta nueva
  **`es.agente.guia`** (temas `empezar`, `incorporar`, `optimizar`, `datos`, `citar`) → 52 herramientas.
- **Cómo incorporar datos**: `docs/INCORPORAR-DATOS.md` (procedimiento único, personas y agentes, con
  checklist y tabla de errores ya pagados); `scripts/nueva_capa.py` mide un GeoJSON, detecta
  duplicados (id, fichero, ≥75 % de campos) y propone el encaje (trocear, simplificar, zoomMin,
  radio, popupTitulo) con `--fragmento` para `CAPAS` y `--json` para agentes.
- **Una sola verdad**: `docs/ROADMAP.md` con aviso de fecha y estado al 21-dic; `AUDITORIA.md` y
  `PENDIENTES.md` marcados como históricos; `GUIA.md` (13 capas troceadas, no 7).
- **Crons**: semanal en verde — ficha `cantabria` con `actualizado` y `.get()` en la impresión,
  `requests` y `openpyxl` en `~/.openinfraes-venv`, informe de Santander aceptado por «paradas»,
  DGT 503 pasada a `heredado` (rc=0).

## 19 de diciembre de 2026 · consulta por punto: un clic y qué hay alrededor

- **Visor (`index.html`)**: botón nuevo **⌖ Punto** en la barra de acciones (en móvil, dentro de
  «Más»). Se pulsa, se toca el mapa y el panel derecho abre el **dossier del emplazamiento**: los
  objetos que rodean el punto agrupados por tema y capa, ordenados por distancia, con chips de
  radio (250 m · 1 km · 5 km · 25 km), marcador en el mapa y recuento honesto («N objetos en M
  capas de las K cargadas»). Cada fila abre la ficha de ese objeto. Distancias en línea recta
  (haversine; líneas al segmento más cercano; polígonos 0 si el punto cae dentro y si no al vértice
  más cercano). Se consulta sobre las capas ya cargadas en memoria —rechazo rápido por `__bbox`,
  tope de 700 ms de barrido— y el dossier se repinta solo cuando termina de cargar una capa.
- **Enlace con sitio**: `estadoUrl()` añade `&p=lat,lon,radio` con el dossier abierto y
  `aplicarUrl()` lo vuelve a abrir al entrar: «mándame una ubicación» también funciona aquí.
- **MCP (`es.punto.resumen`)**: el mismo criterio en el servidor sobre **55 capas de emplazamiento**
  (riesgos y geología, agua, energía, transporte, protección, patrimonio, servicios): un punto y un
  radio → recuento por capa, los más cercanos y su distancia; `capas` para consultar otras,
  presupuesto de 12 s con marca `parcial`. Categoría nueva «punto» en el router del chat
  (`scripts/chat_web.py`).
- **Filtro de igualdad del visor en el MCP**: `_capas_visor()` lee `filtro: f => f.properties.X === v`
  y lo aplica en `es.punto.resumen` y `es.capa.cerca`: `l400`/`l220`, que comparten
  `lineas_hv.geojson`, ya no mezclan tensiones.
- `validar.py` VERDE, 86 unittest OK, `mcp_openinfra.py --test` VERDE (50 herramientas). Visor
  probado en chrome-headless-shell a 1280 y 390 px: botón, clic en mapa, chips, ficha desde el
  dossier y enlace `&p=`; 0 errores de página y sin desborde horizontal.

## 19 de diciembre de 2026 · geología y suelos a 1:1.000.000 (IGME + IGN)

- `scripts/geologia_suelos.py`: siete capas nuevas, todas descargadas por ArcGIS REST `/query`
  (sin clave, CORS abierto) y paginadas por `objectIds` (no por `resultOffset`: el offset da 400
  o desordena entre páginas en estos servicios). La simplificación se hace en el servidor con
  `maxAllowableOffset` y `geometryPrecision=4`; el recibo guarda la tolerancia usada.
  - **Geología** (grupo nuevo): `geologia-1m` (19.137 polígonos, litología genérica y específica
    y edad), `permeabilidad-1m` (2.310), `karst-1m` (1.236), `arcillas-expansivas-1m` (852; el
    código 0-4 del servicio se traduce a texto con la leyenda del IGME, de «sin arcillas» a «alto
    a muy alto»), `lugares-interes-geologico` (IELIG, 1.735 puntos) y `movimientos-terreno`
    (BDMOVES, 4.533 eventos).
  - **Suelos** (grupo nuevo): `suelos-espana` (7.294 polígonos, Soil Taxonomy: orden, suborden y
    gran grupo) del Mapa de Suelos de España 1:1.000.000 del IGN.
- TTM anual por prefijo en `catalogo.py` (`geologia-`, `suelos-`, …): son mapas de referencia y no
  deben salir caducados; `cadenas.py`, `esquema_campos.py` (SEMANTICA + ALIAS_CAPA para el chat) e
  `index.html` (bloques CAPAS + etiquetas) al día. `validar.py` VERDE, 79 unittest OK,
  `mcp_openinfra.py --test` VERDE.
- Lo que NO entra y por qué: el detalle 1:50.000 (MAGNA 50 / GEODE 50) va hoja a hoja y GEODE no
  admite `/query`; el WMS de erosión del INES (wms.mapama.gob.es/sig/Biodiversidad/INES...) da
  400/561 NullReference desde aquí.

## 18 de diciembre de 2026 · chat: router de herramientas por pregunta

- `scripts/chat_web.py`: el modelo ya no ve las 46 herramientas del MCP en cada salto. Ve el
  núcleo (9: leer y contar capas, ficha municipal, salud de los datos, mover el mapa) más las
  categorías que toque por vocabulario (transporte, viaje, energía, agua, clima, INE, Madrid,
  exportar, visor, catálogo). Si una herramienta falla, los saltos siguientes ven el catálogo
  completo: el router no puede dejar una pregunta sin dato.
- Medido en la muestra 0-29 de la batería, mismo gateway: catálogo completo 27/30 · 34.073 tok
  de mediana · 5,62 s → con router 28/30 · 15.148 tok (−56 %) · 4,76 s. Saludo sin herramientas:
  11.289 → 2.014 tok. `chat_web.py --probar` 3/3 VERDE.
- `chat_web.py`: `_es_saludo` ahora mira el contenido que queda tras el saludo — «hola,
  ¿cuántos habitantes tiene Soria?» es una pregunta, no un saludo.
- `scripts/test_chat_router.py`: cobertura (toda herramienta del MCP está en el núcleo o en una
  categoría), casos por dominio, subconjunto del catálogo y regresión de peso. 71 unittest VERDE.
- Batería de 100 contra producción tras el despliegue: **96/100**, mediana 6,04 s (antes 6,75),
  p95 14,3 s (antes 16,9), prompt de mediana 17.837 tok (antes 36.442, −51 %), 2,20 M tok en
  total (antes 4,10 M, −46 %). Fallos nuevos: 26 (Barcelona, variabilidad del modelo), 38
  (cercanías de Alcalá, bucle de capa.consulta), 42 (red eléctrica, ambigua: contestó la capa en
  vivo). Resueltos: 19, 20 y 95. La pasada destapó dos huecos de vocabulario (`eléctrica`,
  `estación`), y que `\b` no cortaba dentro de «actualizó»: corregidos y con caso en el test.

## 18 de diciembre de 2026 · consolidación parcial

- Fichas ampliadas, enlaces y descarga con metadatos. Histórico MITECO bajo demanda y MCP paginado.
- Diagnóstico del checkout, pruebas de navegador y contrato HTTP, control antes del sellado y validación obligatoria del paquete vivo.
- Sin etiqueta 1.0. El historial anterior se conserva en Git.
