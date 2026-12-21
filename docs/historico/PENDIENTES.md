> **HISTÓRICO · 1-dic-2026.** La lista de «estado a 1-dic: 107 capas, 19 grupos, 139 entradas» es de
> ese día y no del proyecto actual (375 capas, 26 grupos, 398 fichas). Lo que sigue sirviendo es la
> lista de trabajo; los candidatos vigentes están en `docs/RENDIMIENTO-Y-DATOS.md` §«Candidatos».

# Capas pendientes de meter

Lista de trabajo, no de deseos. Cada fila dice **de dónde saldría el dato** y **cuánto cuesta**.
Lo verificado está probado con `curl` desde la VM; lo demás se marca como tal.

Estado a 2026-12-01: **107 capas con datos** + 3 en imagen, 19 grupos, 139 entradas de catálogo.

## Prioridad 0 — lo que se hizo en las noches de datos (1-dic y 16-dic)

### 0.4 ✅ HECHO (16-dic) — Contratos registrados por municipio (SEPE, año completo)
- **Qué es**: capa `contratos-registrados` (grupo Economía): 8.127 puntos con `contratos` (año),
  `contratos_meses` (0-12), `contratos_1000_hab` y `anyo_contratos`. Es el flujo de empleo que
  faltaba junto al stock de paro.
- **Fuente**: CSV anual «Contratos por municipios» del SEPE (9,6 MB, 8.135 municipios × 12 meses,
  latin-1, `;`, código INE de 5 dígitos). Se coge el último año completo (2025; 2026 iba por 11
  meses). Documentado en docs/sepe.md.
- **El «<5» manda**: 23 % de las filas mensuales del total son secreto estadístico → se suma lo
  conocido y `contratos_meses` dice si el año está completo; en el chat sale «al menos N». Si el
  total es 0 con meses sin dato, no se publica. Indefinidos y sector no se publican (solo 314 y
  379 municipios con los 12 meses completos).
- **Cuadre**: 15.592.710 contratos en 2025 (total nacional del SEPE); 3.595 municipios completos.
- **Validado**: fuentes_visor, catalogo (335 capas), esquema_campos, preguntas (40 en 10 grupos),
  validar VERDE.

### 0.3 ✅ HECHO (16-dic) — Deuda viva de los ayuntamientos por municipio (Hacienda, 31/12)
- **Qué es**: capa `deuda-municipal` (grupo Demografía · subgrupo Perfil municipal · Economía),
  8.128 puntos con `deuda_viva` (€), `deuda_hab` (€/hab), `pct_var_deuda` (% frente al ejercicio
  anterior) y `anyo_deuda`.
- **Fuente**: libros «deuda-viva-ayuntamientos-<año>12.xlsx» de la Secretaría General de
  Financiación Autonómica y Local (0,7 MB por ejercicio, miles de €, código provincia+municipio =
  código INE). Se leen el ejercicio y el anterior para la variación. Documentado en docs/hacienda.md.
- **Cómo se genera**: `scripts/deuda_municipal.py`, añadido al cron semanal tras dgt_municipal.py.
  Enriquece `municipios.geojson` con 3 campos (deuda_viva, deuda_hab, anyo_deuda).
- **Cuadre**: 16.215 M€ en los 8.132 ayuntamientos del libro (16.218 en el total oficial) ·
  2.887 con deuda > 0 · 5.241 a cero (dato, no hueco).
- **Chat**: indicadores de deuda (total, por habitante y variación) y enciende `deuda-municipal`.
  De paso, `_municipio_del_perfil()` prueba frases de hasta 5 palabras: «Villanueva de la Torre»
  se quedaba en «La Torre».
- **Validado**: fuentes_visor, catalogo (335 capas), preguntas (38 en 9 grupos), validar VERDE.

### 0.2 ✅ HECHO (16-dic) — Parque de vehículos y conductores por municipio (DGT, libro anual)
- **Qué es**: capa `dgt-parque-vehicular` con 8.126 puntos (uno por municipio) y 17 campos:
  `conductores`, `parque_total`, `turismos`, `motocicletas`, `furgonetas`, `camiones`,
  `ciclomotores`, `antiguedad_turismos`, `antiguedad_parque`, `pct_diesel`, `pct_gasolina`,
  `pct_electrificado`, `pct_eco_cero`, `anyo_parque` y tres tasas por 1.000 habitantes
  (`conductores_1000_hab`, `vehiculos_1000_hab`, `turismos_1000_hab`).
- **Fuente**: libro Excel «Datos municipales · información general» de la DGT (3 MB, 8.176 filas,
  una por municipio con **código INE de 5 dígitos**). Definiciones de columna en el PDF
  `ContenidoFichasGeneral2024.pdf` de la misma carpeta.
- **Cómo se genera**: `scripts/dgt_municipal.py` (descarga a `~/.cache/openinfraes-dgt`, lee por
  código, escribe capa + recibo + `datos/dgt/parque_municipal.json` y enriquece
  `municipios.geojson` con 8 campos). Añadido al cron semanal
  (`~/.hermes/scripts/openinfra-semanal.sh`) **después** de `ine_perfil_municipal.py` y
  `sepe_paro.py`: los tres comparten la clave `enriquecido` de `municipios_recibo.json` y este
  añade sus campos sin borrar los de los otros.
- **Cuadre**: 38,64 M vehículos · 25,79 M turismos · 28,47 M conductores en los 8.126 municipios
  con dato (de 8.128 en la capa municipal). Aviso declarado: la suma gasolina+diésel+electrificado
  se desvía > 2 % del parque total en 3.628 de 8.126 municipios, así que los porcentajes se
  calculan sobre `parque_total` y se dice.
- **Chat**: `_INDICADORES` + `CAMPOS_DGT` en `chat_openinfra.py` lo resuelven sin modelo y encienden
  `dgt-parque-vehicular`. De paso, `_municipio_del_perfil()` prefiere el municipio escrito con
  mayúscula en la pregunta: «¿qué antigüedad media tiene el parque de Toledo?» tomaba el municipio
  **Antigüedad** (Palencia) por el sustantivo.
- **Manual**: 6 preguntas nuevas en `scripts/preguntas.py` (35 en 8 grupos), todas verificadas.
- **Validado**: `ambitos`, `fuentes_visor`, `catalogo`, `catalogo_ia`, `vocabulario`,
  `esquema_campos`, `cifras`, `snapshot`, `huellas --sellar` y `validar.py` en VERDE (334 capas).

### 0.0 ✅ HECHO (1-dic) — El manual de preguntas, verificado contra el propio chat
- **Qué es**: `datos/preguntas.json`, 29 frases que el sistema resuelve **sin modelo** agrupadas
  por intención (moverse, encender capas, contar por zona, de qué vive y presión turística, cruzar
  capas, precios/tráfico/aire), más 3 marcadas como «necesitan el modelo».
- **Cómo se genera**: `scripts/preguntas.py` pasa cada frase por `chat_openinfra.intencion_local()`
  y comprueba el verbo y una palabra del texto. Si una deja de resolverse, **el script falla y no
  regenera el JSON**: un ejemplo que no funciona es peor que no tener ejemplo.
- **Dónde se ve**: botón «❓ Preguntar» dentro del menú del visor (no flotando) → panel con los
  chips; al pulsar uno, se rellena `#ia-q` del asistente y se envía.
- **Para agentes**: herramienta MCP `es.ayuda.preguntas` (28 con ella), que devuelve el manual para
  que un agente sepa qué pedir antes de inventar sintaxis.
- **Medido**: 29/29 verificadas; navegador headless con 30 chips en 7 grupos, 0 errores JS y el
  chip «llévame a Bilbao» llega al asistente.

### 0.1c ✅ HECHO (1-dic) — La vigencia del dato es una regla del sistema, no un caso a mano
- **Pedido**: «el dato siempre debe ser el más nuevo en caso de histórico».
- **Lo que había**: el mismo hecho medido dos veces y servido sin criterio — población del padrón
  2025 junto a población 2023 del MITECO; paro del SEPE (oct-2026) junto a paro por mil de 2023.
- **Mecanismo**: `scripts/vigencia.py` declara **la fecha de cada medición** (fecha del dato, no de
  descarga) y resuelve: en un concepto con varias fuentes **manda siempre la más reciente**. Si dos
  fuentes empatan en fecha, **falla**: un empate es una decisión de una persona, no el orden de un
  diccionario. Salida `datos/vigencia.json`, 7 conceptos.
- **Dónde se aplica**: `es.geo.municipio` sirve el vigente y lista el histórico aparte y fechado;
  `es.capa.agregado` **avisa** si le piden un campo desfasado y dice cuál es el bueno («paro_por_mil
  es de 2023: el vigente es el del SEPE, oct-2026»); el chat responde con el vigente y solo da el
  histórico si se pide por su año.
- **Gate**: `validar.py` recalcula la vigencia en cada pasada (no se fía del JSON) y el cron la
  ejecuta tras los datos. Medido: 7 conceptos, validar VERDE, `mcp --test` VERDE con dos controles
  nuevos (el campo viejo lleva aviso, el vigente no).

### 0.1b ✅ HECHO (1-dic) — Paro registrado del SEPE: la primera capa que NO viene del INE
- **Pedido**: «el MCP del INE ya nos da muchas cosas; hay que tener datos de otras cosas».
- **Fuente**: SEPE, `Paro_por_municipios_2026_csv.csv` (8,3 MB, sin clave), mensual, con el **código
  de municipio de 5 dígitos**, así que no hay cruce por nombre.
- **Capa** `paro-registrado`: 6.540 puntos, octubre 2026. `paro_total`, `paro_por_1000_hab`, paro de
  hombres y mujeres menores de 25 y paro por último empleo (agricultura, industria, construcción,
  servicios), más mes y año.
- **Regla nueva**: los «<5» del SEPE son secreto estadístico → **sin dato, nunca 0**.
- **Cuadre**: 2.419.035 parados sumando los municipios con dato (Madrid 138.652 · 39,5 ‰).
- **Conflicto resuelto**: el chat ya contestaba «el paro» con el campo de MITECO 2023
  (`paro_por_mil`, 61,96 en Madrid). Ahora manda el SEPE y el de 2023 solo sale si se pide por su
  año, con su fuente: dos cifras de «el paro de Madrid» en el mismo chat es un fallo garantizado.
- **Dónde está**: capa del visor (grupo Economía), 10 columnas del mart, semántica en
  `esquema_campos.py`, bloque `paro_registrado` en `es.geo.municipio`, 3 patrones en el chat,
  2 preguntas del manual y `sepe_paro.py` en el cron semanal.

### 0.1 ✅ HECHO (1-dic) — Tejido productivo y vivienda turística por municipio (INE)
- **Qué aporta**: las dos preguntas que un agente se hace al plantear un proyecto y que el visor no
  respondía — «¿de qué vive este municipio?» y «¿cuánta presión turística tiene?» — con dato oficial
  y código INE, sin estimaciones.
- **Fuentes verificadas con `curl` desde la VM (1-dic)**:
  - `https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/69995.csv` (256 MB): ocupados de 16+ por municipio
    (≥500 hab), sexo, edad y rama CNAE; año 2024. El municipio sale del **código** de la primera
    columna, no del nombre. La API JSON de la misma tabla contesta «No puede mostrarse por
    restricciones de volumen»: por eso va por CSV y en streaming.
  - API Tempus3 `39363` (viviendas turísticas y plazas, 2026) y `39366` (% sobre viviendas censadas).
- **Hecho**: `scripts/ine_perfil_municipal.py` → capas `tejido-productivo` (4.143 puntos) y
  `vivienda-turistica` (8.111), grupos nuevos «Economía» y «Vivienda», y **8 campos nuevos en
  `municipios.geojson`** (ocupados, 4 % por rama y 3 de vivienda turística) para cruzar por código.
- **Cuadre**: suma municipal de viviendas turísticas 340.857 de 341.001 nacionales (99,96 %) y
  plazas 1.713.976 de 1.714.702. Ocupados sumados: 20.068.801.
- **Regla que aplica**: sin dato no se escribe el campo (nunca un 0 que parezca medido); el punto va
  en el centro del bbox municipal y la ficha lo dice — es posición de dibujo, no una sede.
- **Aviso**: `municipios.py` regenera la capa base **sin** estos campos; hay que volver a lanzar
  `ine_perfil_municipal.py` después (ya está en el cron semanal, tras `indice_municipios.py`).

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

### 14. Normatia MCP v2 — candidato, no integrado (17-dic-2026)

- MCP de normativa y parcelario: `https://mcp.normatia.com/mcp/` (Streamable HTTP), **11 herramientas**:
  parcela (referencia catastral, afecciones, planeamiento), datos técnicos del municipio (zona
  climática, sismicidad, nieve, viento, lluvia, radón), normativa y el motor `ask`.
- **No es dato abierto**: exige clave `Authorization: Bearer sk-normatia-…` (comprobado: 401
  `missing_api_key` sin clave) y cobra créditos — 0,1 por dato, 1 por ficha de parcela con
  afecciones y planeamiento, 5 por consulta `ask`. Las claves de prueba (`sk-normatia-test-…`)
  no valen en el MCP (`test_key_not_supported`).
- Si se integra: dos puertas como «¿Cómo va España?» —`es.normatia.catalogo` y
  `es.normatia.consultar`— con la clave en `.env` (`NORMATIA_API_KEY`, permisos `mcp` y `data`)
  y tope de gasto; `ask` solo con permiso expreso.
- Decisión de David (17-dic-2026): **dejarlo apuntado; no integrarlo ahora**.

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

---

## PISERVI (Adif) — lo que queda abierto (21-dic-2026)

- **Licencia**: el aviso legal de adif.es no concede reutilización y PISERVI no publica una propia.
  La capa `piservi-instalaciones` (y su ficha ampliada `datos/piservi_fichas.json`) queda en
  «pendiente» (fuera del MCP público) hasta que Adif conteste. La tramificación (`adif-tramos`)
  sigue con CC BY 4.0 por la ficha de datos.gob.es.
- **Fichas técnicas: hechas** (`scripts/piservi_fichas.py`): las 1.976 fichas de
  `obtenerFichaEspacio` destiladas en `datos/piservi_fichas.json` (8,2 MB) y abiertas en el visor
  desde la ficha del punto: información general, datos de explotación, instalaciones de servicio
  (vías, naves, restricciones), servicios y condiciones de prestación. Se descarta la
  estadística horaria (`LISTA_ESTADISTICA_ESPACIO`) por tamaño.
- **Imágenes (esquema de vías 1.349 · foto aérea 1.405)**: no se copian al repo (no caben en
  Pages y la licencia está pendiente). `servidor_nan.py` las sirve al vuelo en
  `/api/piservi/esquema/{id}` con caché en `/data` (una cada 0,4 s a Adif). En la copia estática
  de GitHub Pages no hay proxy: la ficha avisa de que la imagen solo se ve en la app de NaN.
