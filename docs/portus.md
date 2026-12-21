# Portus · Puertos del Estado — red de estaciones en tiempo real y SST satelital

Capas: `portus-estaciones` (241 puntos, vivo) y `portus-sst` (imagen por teselas, diaria).
Generador: `scripts/portus.py`. Grupo del visor: **Mar → Observación oceanográfica en tiempo real**.

## Qué es

Portus (<https://portus.puertos.es/>) es el visor oceanográfico de Puertos del Estado. Reúne las
redes de medida del medio marino: REDCOS (boyas costeras), REDEXT (boyas de exterior), REDMAR
(mareógrafos), REMPOR (estaciones meteorológicas), ADCP, REDRAD (radares HF y sus antenas), el IGN,
SOCIB y redes externas (MeteoGalicia, Met Office, Marine Institute, instituto portugués…).

Lo que ya tenía el visor de puertos era infraestructura y tráfico (`puertos`, `puertos-zonas`,
`terminales-puerto`, `otle-puertos`). Lo que aporta Portus es la **instrumentación de medida** y su
última lectura.

## API (sin clave)

Base `https://portus.puertos.es/portussvr/api`. Sin el parámetro `?locale=es` el servicio da 400.

| Llamada | Qué devuelve |
|---|---|
| `GET estaciones/rt/{VARIABLE}?locale=es` | catálogo de estaciones que miden esa variable: nombre, red, tipo de sensor, modelo, titular, estado, incidencia, coordenadas |
| `GET antenas?locale=es` | antenas de radar HF (REDRAD) con su sistema y dominio |
| `POST lastData/station/{id}?locale=es` | cuerpo = lista de variables; último valor por parámetro (`valor / factor`, unidad) |
| `GET mapTileResources/portus?idOperativa=satellite&idVariable=SST` | fechas y límites de la imagen SST |

Variables: `WAVE`, `SEA_LEVEL`, `AGITATION`, `WIND`, `SALINITY`, `AIR_PRESURE`, `WATER_TEMP`,
`AIR_TEMP`, `CURRENTS`, `SEICHE`.

Trampas medidas (21-12-2026):

- Las columnas de oleaje de un mareógrafo llegan etiquetadas `AGITATION` (sensor en puerto); si la
  estación también tiene boya (`WAVE`), manda la boya. El atributo `oleaje_origen` lo dice.
- El código `estado` **no** basta para decir si una estación mide: hay estaciones con estado 0 y una
  incidencia abierta, y al revés. Se publica `dato_reciente` (último valor de menos de 24 h).
- La imagen SST se sirve como **TMS** (eje Y invertido) y con doble barra tras `Portus/`:
  `https://portus.puertos.es/Portus//pathtiles/satellite/IBI/SST/{AAAAMMDDHH}/map//{z}/{x}/{y}.png`.
  Con una sola barra o con `{d}/{h}` separados el servidor responde 200 con una tesela vacía.
- `productosHist/sterna/{id}` solo devuelve el catálogo de productos del Banco de Datos; la serie
  SST por punto se pide por formulario (`solicitudDatos/`), no hay API.

## Licencia

La FAQ de Portus y los informes `INT_1`…`INT_3` del Banco de Datos dicen que Puertos del Estado
«solo autoriza el uso de los datos para el propósito específico de la descarga» y que «en ningún
caso se permite la transferencia de los datos a terceros», exigiendo acreditar la fuente. No es una
licencia abierta: ambas capas van con `licencia: no` en el catálogo y el texto «Restringida» en
ficha y panel Fuentes. Se publican así por decisión de David (21-12-2026), igual que las capas de
REE. Las teselas SST no se copian al repo: el navegador del visitante las pide a Portus.

## Lo que se descarta

- `ubicaciones/` (916 playas, localidades y puertos): puntos de **predicción** del modelo Nivmar,
  no sensores.
- Redes 71 y 72 («propagación con sapos / matrices», 58 puntos): nudos de modelo.
- Series históricas y descargas del Banco de Datos: sin API.

## Refresco

Vivo: `scripts/portus.py` tarda ~1 min 40 s (241 llamadas con 0,15 s de pausa) y escribe
`datos/portus_estaciones.geojson`, su recibo, `datos/portus_sst.json` y su recibo. Debe ir en el
wrapper horario `openinfra-vivo` **después** de las capas que lee `agregados.py`.
