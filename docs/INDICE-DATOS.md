# Índice de datos de OpenInfraES

<!-- GENERADO por scripts/indice_datos.py — no editar a mano. -->

**137 capas con ficha de procedencia · 547.359 objetos · actualizado el 2026-11-30.**

Cada fila dice qué es la capa, cuántos objetos tiene, **quién publica el dato**, con qué licencia, de cuándo es el dato y de cuándo la descarga, y la URL exacta de la fuente. La columna «método» es cómo se obtiene: WFS, CSV, GTFS, API o fichero.

| Grupo | Capas | Objetos |
|---|---:|---:|
| [Transporte](#transporte) | 28 | 250.732 |
| [Intermedios y agregados](#intermedios-y-agregados) | 25 | 12.888 |
| [Agua](#agua) | 15 | 15.891 |
| [Generación](#generacion) | 9 | 9.952 |
| [Ciudad](#ciudad) | 8 | 56.752 |
| [Servicios](#servicios) | 7 | 51.618 |
| [Gas](#gas) | 6 | 165 |
| [Demografía](#demografia) | 6 | 45.739 |
| [DGT · Tráfico](#dgt--trafico) | 6 | 16.283 |
| [Tiempo real](#tiempo-real) | 5 | 12.814 |
| [Riesgo](#riesgo) | 5 | 10.281 |
| [Red eléctrica](#red-electrica) | 4 | 664 |
| [Medio ambiente](#medio-ambiente) | 4 | 16.130 |
| [Clima](#clima) | 2 | 104 |
| [Equipamientos](#equipamientos) | 2 | 3.540 |
| [Relieve](#relieve) | 2 | 19.739 |
| [Sanidad](#sanidad) | 2 | 3.951 |
| [Patrimonio](#patrimonio) | 1 | 20.116 |
| **Total** | **137** | **547.359** |

## Transporte

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `aeropuertos` | Aeródromos y helipuertos | 553 | OurAirports (dominio público) | Dominio público | 2026-11-23 | 2026-11-30 | [https://ourairports.com/data/](https://ourairports.com/data/) | CSV global de aeródromos, filtro iso_country=ES; los cerrados se descartan |
| `trafico-estaciones` | Aforos por estación · Tenerife 2025 · Cataluña 2022 | 1.074 | Cabildo de Tenerife · Servicio Técnico de Carreteras y Movilidad (2025) y Generalitat de Catalunya · Servei Català de Trànsit (2022) | CC BY 4.0 (Tenerife) · Reutilización con atribución (Cataluña) | 2022-12-31 | 2026-11-25T11:43:25Z | [https://datos.tenerife.es/ckan/dataset/1717bda1-6b7b-43e0-be4…](https://datos.tenerife.es/ckan/dataset/1717bda1-6b7b-43e0-be4e-e3ed060b8b97/resource/c3fe76ac-d91c-46cf-a765-46c3a741c6a9/download/intensidad-media-diaria-de-trafico-2025.csv · https://analisi.transparenciacatalunya.cat/resource/xsvx-ym46.geojson) | Tenerife: CSV de IMD 2025 cruzado por estacion_id con el GeoJSON de estaciones del mismo portal. Cataluña: Socrata xsvx-ym46 filtrado a 2022, punto desde latitud/longitud. |
| `peajes` | Autopistas de peaje (OSM) | — | Colaboradores de OpenStreetMap | ODbL 1.0 · comparte igual | 2026-11-29 | 2026-11-30 | [https://overpass-api.de/api/interpreter](https://overpass-api.de/api/interpreter) | Overpass way[toll=yes] motorway/trunk; longitud por Haversine; traza simplificada a 7 m |
| `aviacion-ligera` | Aviación ligera · aeródromos y helipuertos | 1.748 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capas 6 y 7 de 02_redes_transporte, multiPoint desdoblado en puntos |
| `peajes-cabinas` | Cabinas de peaje (OSM) | 238 | Colaboradores de OpenStreetMap | ODbL 1.0 · comparte igual | 2026-11-29 | 2026-11-30 | [https://overpass-api.de/api/interpreter](https://overpass-api.de/api/interpreter) | Overpass barrier=toll_booth; a menos de 150 m se considera la misma cabina |
| `caminos-santiago` | Caminos de Santiago | 756 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 18 de 02_redes_transporte, con agrupación y longitud |
| `carreteras` | Carreteras | 1.602 | Ministerio de Transportes (ArcGIS REST) | CC-BY-4.0 (scne.es) | — | 2026-11-30 | [https://mapas.fomento.gob.es/VisorHermes/](https://mapas.fomento.gob.es/VisorHermes/) | query ArcGIS REST, paginado de 500 en 500 |
| `nap-cercanias` | Cercanías Renfe (NAP) | 1.167 | NAP · MITMA | Reutilización con atribución (Ley 37/2007) | — | 2026-11-30 | [https://nap.transportes.gob.es/api](https://nap.transportes.gob.es/api) | GTFS-ZIP del NAP; cabecera `ApiKey` |
| `estaciones-autobus` | Estaciones de autobús | 213 | OpenStreetMap contributors | ODbL 1.0 | 2026-11-29T15:49:16Z | 2026-11-30 | [https://nap.transportes.gob.es/](https://nap.transportes.gob.es/) | Índices GTFS del NAP que ya viajan en tp/indices.tar.gz; el municipio se asigna por polígono del INE, no por radio |
| `estaciones-gas` | Estaciones de servicio con GNL | 11.485 | Ministerio de Transportes (ArcGIS REST) | CC-BY-4.0 (scne.es) | — | 2026-11-30 | [https://mapas.fomento.gob.es/VisorHermes/](https://mapas.fomento.gob.es/VisorHermes/) | Hermes/7__COMBUSTIBLES_ALTERNATIVOS/457 — query ArcGIS REST, paginado de 500 en 500 |
| `faros` | Faros y señales marítimas (IGN) | 278 | Instituto Geográfico Nacional (SCNE) | CC BY 4.0 · © Instituto Geográfico Nacional de España | 2026-11-25T10:06:26Z | 2026-11-25T10:06:26Z | [https://signa.ign.es/signa/](https://signa.ign.es/signa/) | query f=geojson sobre Signa/03_construcciones_otros/11, redondeo a 5 decimales |
| `trafico-ccaa` | IMD de tráfico por comunidades · red estatal y autonómica | 7.398 | MITMA · DGC / GVA · Institut Cartogràfic Valencià / Gobierno de Aragón | Reutilización con atribución (Ley 37/2007) · MITMA, GVA y DGA | 2021-12-31 | 2026-11-25T11:44:46Z | [https://services1.arcgis.com/nCKYwcSONQTkPA4K/arcgis/rest/ser…](https://services1.arcgis.com/nCKYwcSONQTkPA4K/arcgis/rest/services/Mapa_de_tráfico_de_la_DGC_2021/FeatureServer/0 · https://terramapas.icv.gva.es/0902_Aforos · https://idearagon.aragon.es/servicios/rest/services/CARRETERAS/AFOROS_ARAGON_GENERICO/MapServer) | Estatal: trafico_imd.geojson (MITMA 2021, simplificado) con la provincia traducida a comunidad. CV: WFS 2.0 ms:Aforos2025 en GML (posList lat/lon). AR: query f=json sobre AFOROS_ARAGON_GENERICO/1 (DGA 2022). Redondeo a 4 decimales y un vértice cada ~50 m. |
| `nap-lineas-cercanias` | Líneas de Cercanías | 135 | NAP · MITMA | Reutilización con atribución (Ley 37/2007) | 2026-11-18T22:54:50 | 2026-11-30 | [https://nap.transportes.gob.es/api](https://nap.transportes.gob.es/api) | GTFS-ZIP del NAP; cabecera `ApiKey` |
| `ferris-ign` | Líneas de ferri | 58 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 23 de 02_redes_transporte |
| `nap-lineas-metro` | Líneas de Metro Madrid | 30 | NAP · MITMA | Reutilización con atribución (Ley 37/2007) | 2026-11-18T22:54:27 | 2026-11-30 | [https://nap.transportes.gob.es/api](https://nap.transportes.gob.es/api) | GTFS-ZIP del NAP; cabecera `ApiKey` |
| `nap-metro` | Metro de Madrid (NAP) | 1.050 | NAP · MITMA | Reutilización con atribución (Ley 37/2007) | — | 2026-11-30 | [https://nap.transportes.gob.es/api](https://nap.transportes.gob.es/api) | GTFS-ZIP del NAP; cabecera `ApiKey` |
| `paradas-autobus` | Paradas de autobús | 207.881 | OpenStreetMap contributors | ODbL 1.0 | 2026-11-29T15:49:16Z | 2026-11-30 | [https://nap.transportes.gob.es/](https://nap.transportes.gob.es/) | Índices GTFS del NAP que ya viajan en tp/indices.tar.gz; el municipio se asigna por polígono del INE, no por radio |
| `puentes-rce` | Puentes y viaductos de la RCE | 10.946 | Colaboradores de OpenStreetMap | ODbL 1.0 (atribución y compartir igual) | — | — | [https://overpass-api.de/](https://overpass-api.de/) | Overpass `bridge` sobre vías A-/AP-/N-, calzadas fundidas por proximidad de 45 m |
| `puertos` | Puertos de interés general | 45 | Ministerio de Transportes (ArcGIS REST) | CC-BY-4.0 (scne.es) | — | 2026-11-30 | [https://mapas.fomento.gob.es/VisorHermes/](https://mapas.fomento.gob.es/VisorHermes/) | Hermes/0__PUERTOS/1 — query ArcGIS REST, paginado de 500 en 500 |
| `adif-tramos` | Red ferroviaria (Adif) | 1.178 | Adif · IDEADIF | CC BY 4.0 | 2026-11-19 | 2026-11-30 | [https://ideadif.adif.es](https://ideadif.adif.es) | Trazado oficial de tramos (1.178 tramos, 604.913 vertices). El WFS de IDEADIF responde 403 (Akamai); se parte del GeoJSON ya descargado y se simplifica con Douglas-Peucker a 40 m |
| `nap-ave` | Renfe AVE y largo recorrido (NAP) | 1.006 | NAP · MITMA | Reutilización con atribución (Ley 37/2007) | — | 2026-11-30 | [https://nap.transportes.gob.es/api](https://nap.transportes.gob.es/api) | GTFS-ZIP del NAP; cabecera `ApiKey` |
| `terminales-aero` | Terminales de pasajeros | 102 | Ministerio de Transportes (ArcGIS REST) | CC-BY-4.0 (scne.es) | — | 2026-11-30 | [https://mapas.fomento.gob.es/VisorHermes/](https://mapas.fomento.gob.es/VisorHermes/) | Hermes/0__AEROPUERTOS/1 — query ArcGIS REST, paginado de 500 en 500 |
| `intermodales` | Terminales intermodales de mercancías | 383 | Ministerio de Transportes (ArcGIS REST) | CC-BY-4.0 (scne.es) | — | 2026-11-30 | [https://mapas.fomento.gob.es/VisorHermes/](https://mapas.fomento.gob.es/VisorHermes/) | Hermes/0__TERMINALES_INTERMODALES/1 — query ArcGIS REST, paginado de 500 en 500 |
| `terminales-puerto` | Terminales portuarias | 440 | Ministerio de Transportes (ArcGIS REST) | CC-BY-4.0 (scne.es) | — | 2026-11-30 | [https://mapas.fomento.gob.es/VisorHermes/](https://mapas.fomento.gob.es/VisorHermes/) | Hermes/0__PUERTOS/3 — query ArcGIS REST, paginado de 500 en 500 |
| `cable-ign` | Transporte por cable | 310 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capas 1-3 de 02_redes_transporte (teleférico, telesilla, telesquí) |
| `tuneles-rce` | Túneles de la Red de Carreteras del Estado | 366 | Ministerio de Transportes y Movilidad Sostenible | Reutilización con atribución (Ley 37/2007) | — | — | [https://mapas.fomento.gob.es/arcgis2/rest/services/Hermes/1_I…](https://mapas.fomento.gob.es/arcgis2/rest/services/Hermes/1_INFRAESTRUCTURA_B%C3%81SICA_/MapServer/929) | ArcGIS REST, capa 929, un elemento por túnel con sus tubos anidados |
| `vias-verdes` | Vías verdes | 142 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 19 de 02_redes_transporte, con firme y longitud |
| `puertos-zonas` | Zonas de servicio portuarias (Puertos del Estado) | 148 | Puertos del Estado · modelo INSPIRE de redes de transporte (TN) | CC BY 4.0 | 2026-11-27T12:47:01Z | 2026-11-27T12:47:01Z | [https://geoserver.puertos.es/geoserver/puertos/wfs](https://geoserver.puertos.es/geoserver/puertos/wfs) | GeoJSON del WFS (outputFormat=application/json) en bruto 18 MB; redondeo a 5 decimales y Douglas-Peucker a ~11 m |

## Intermedios y agregados

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `agua-embalsada` | Agua embalsada | 402 | MITECO | CC-BY-4.0 | 2026-11-10 | 2026-11-30 | [https://www.miteco.gob.es](https://www.miteco.gob.es) | Boletín Hidrológico, parte semanal |
| `almacenamiento-petrolifero` | Almacenamiento de productos petrolíferos | 133 | CORES | CC-BY-4.0 | 2026-09-22 | 2026-11-30 | [https://www.cores.es](https://www.cores.es) | Almacenamiento de productos petrolíferos |
| `gas-almacenamiento` | Almacenamiento subterráneo de gas | 5 | Enagás | CC-BY-4.0 | 2026-08-09 | 2026-11-30 | [https://www.enagas.es](https://www.enagas.es) | Almacenamientos subterráneos |
| `canales` | Canales y acequias | 2.813 | colaboradores de OSM | ODbL 1.0 | 2026-11-30 | 2026-11-30 | [https://www.openstreetmap.org](https://www.openstreetmap.org) | Overpass API (man_made=*) · resto: canales de riego, acequias y aducciones |
| `clima` | clima | 52 | Open-Meteo (modelos ICON del DWD y GFS de la NOAA) | CC BY 4.0 | 2026-11-30T17:15 | 2026-11-30T16:17:47Z | [https://open-meteo.com/](https://open-meteo.com/) | una llamada por lotes a /v1/forecast (current) y rejilla IDW vectorial propia |
| `clima-provincias` | clima-provincias | 52 | Open-Meteo | CC BY 4.0 | 2026-11-30T17:15 | 2026-11-30T16:17:47Z | [https://open-meteo.com/](https://open-meteo.com/) | modelo ICON/GFS por provincia sobre el shape de nuts3_es.geojson (consulta en el centroide, pintado en el polígono), paso 15 min |
| `agua-conducciones` | Conducciones de agua | 2.829 | colaboradores de OSM | ODbL 1.0 | 2026-11-23 | 2026-11-23 | [https://www.openstreetmap.org](https://www.openstreetmap.org) | Overpass API (man_made=*) · 579 con nombre |
| `conducciones-combustible` | Conducciones de combustible (gas y productos petrolíferos) | 2 | Enagás | CC-BY-4.0 | 2026-08-13 | 2026-11-30 | [https://www.enagas.es](https://www.enagas.es) | Conducciones de gas |
| `irewater-edar` | EDAR · agua regenerable | 2.086 | I-ReWater HUB (Interreg) | CC BY 4.0 | 2026-11-19 | 2026-11-30 | [https://i-rewater-hub.com](https://i-rewater-hub.com) | vector tiles MVT z8, deduplicado por id |
| `gas-regasificacion` | Gas y regasificación | 7 | Enagás | CC-BY-4.0 | 2026-09-22 | 2026-11-30 | [https://www.enagas.es](https://www.enagas.es) | Plantas de regasificación declaradas |
| `generacion-electrica-provincia` | Generación eléctrica por provincia | 52 | REE | CC-BY-4.0 | 2026-08-13 | 2026-11-30 | [https://www.ree.es](https://www.ree.es) | Reparto provincial de generación |
| `electricidad-interconexiones` | Interconexiones eléctricas | 5 | REE | CC-BY-4.0 | 2026-08-06 | 2026-11-30 | [https://www.ree.es](https://www.ree.es) | Interconexiones del sistema eléctrico |
| `gas-interconexiones` | Interconexiones gasistas internacionales | 6 | Enagás | CC-BY-4.0 | 2026-09-22 | 2026-11-30 | [https://www.enagas.es](https://www.enagas.es) | Interconexiones internacionales |
| `parques-eolicos` | Parques eólicos | 1.382 | MITECO | CC-BY-4.0 | 2026-08-07 | 2026-11-30 | [https://www.miteco.gob.es](https://www.miteco.gob.es) | Registro de instalaciones de producción |
| `pistas-aeropuerto` | Pistas de aterrizaje | 56 | Ministerio de Transportes (ArcGIS REST) | CC-BY-4.0 (scne.es) | — | 2026-11-30 | [https://mapas.fomento.gob.es/VisorHermes/](https://mapas.fomento.gob.es/VisorHermes/) | Hermes/0__AEROPUERTOS/2 — query ArcGIS REST, paginado de 500 en 500 |
| `plantas-solares` | Plantas solares (fotovoltaica y termosolar) | 1.330 | MITECO | CC-BY-4.0 | 2026-08-21 | 2026-11-30 | [https://www.miteco.gob.es](https://www.miteco.gob.es) | Registro de instalaciones de producción |
| `irewater-nuts2` | Población por comunidad + agua aprovechable (NUTS2) | 16 | I-ReWater HUB (Interreg) + INE | CC BY 4.0 | 2026-11-19 | 2026-11-30 | [https://i-rewater-hub.com](https://i-rewater-hub.com) | vector tiles MVT z6 + padrón del INE (tabla 2852/2853) |
| `hidrogeno-produccion` | Producción de hidrógeno (PCI) | 7 | MITECO | CC-BY-4.0 | 2026-09-22 | 2026-11-30 | [https://www.miteco.gob.es](https://www.miteco.gob.es) | Proyectos de Interés Común (PCI) |
| `puertos-interes-general` | Puertos de interés general | 45 | Ministerio de Transportes (ArcGIS REST) | CC-BY-4.0 (scne.es) | — | 2026-11-30 | [https://mapas.fomento.gob.es/VisorHermes/](https://mapas.fomento.gob.es/VisorHermes/) | Hermes/0__PUERTOS/1 — query ArcGIS REST, paginado de 500 en 500 |
| `hidrogeno-red` | Red de hidrógeno (PCI) | 10 | MITECO | CC-BY-4.0 | 2026-08-06 | 2026-11-30 | [https://www.miteco.gob.es](https://www.miteco.gob.es) | Red de hidrógeno (PCI) |
| `residuos-radiactivos` | Residuos radiactivos y ciclo del combustible | 14 | ENRESA | CC-BY-4.0 | 2026-09-22 | 2026-11-30 | [https://www.enresa.es](https://www.enresa.es) | Instalaciones de gestión de residuos |
| `red-electrica` | Tendido de alta tensión (220 y 400 kV) | 659 | IGN | CC-BY-4.0 | 2026-08-07 | 2026-11-30 | [https://www.ign.es](https://www.ign.es) | BTN Continua: subestaciones (recintos) y tendido 220/400 kV |
| `terminales-aeropuerto` | Terminales de pasajeros | 102 | Ministerio de Transportes (ArcGIS REST) | CC-BY-4.0 (scne.es) | — | 2026-11-30 | [https://mapas.fomento.gob.es/VisorHermes/](https://mapas.fomento.gob.es/VisorHermes/) | Hermes/0__AEROPUERTOS/1 — query ArcGIS REST, paginado de 500 en 500 |
| `terminales-mercancias` | Terminales intermodales de mercancías | 383 | Ministerio de Transportes (ArcGIS REST) | CC-BY-4.0 (scne.es) | — | 2026-11-30 | [https://mapas.fomento.gob.es/VisorHermes/](https://mapas.fomento.gob.es/VisorHermes/) | Hermes/0__TERMINALES_INTERMODALES/1 — query ArcGIS REST, paginado de 500 en 500 |
| `terminales-portuarias` | Terminales portuarias | 440 | Ministerio de Transportes (ArcGIS REST) | CC-BY-4.0 (scne.es) | — | 2026-11-30 | [https://mapas.fomento.gob.es/VisorHermes/](https://mapas.fomento.gob.es/VisorHermes/) | Hermes/0__PUERTOS/3 — query ArcGIS REST, paginado de 500 en 500 |

## Agua

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `embalses` | Agua embalsada | 402 | MITECO | CC-BY-4.0 | 2026-11-10 | 2026-11-30 | [https://www.miteco.gob.es](https://www.miteco.gob.es) | Boletín Hidrológico, parte semanal |
| `demarcaciones` | Demarcaciones | 25 | MITECO · SIG | Reutilización con atribución (Ley 37/2007) | — | 2026-11-30 | [https://sig.miteco.gob.es/arcgis/rest/services/25830/aguaHidr…](https://sig.miteco.gob.es/arcgis/rest/services/25830/aguaHidroDemarcaciones) | query ArcGIS REST, maxAllowableOffset 0.0005 |
| `depositos-ign` | Depósitos de agua (IGN) | 423 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 27 de 05_servicios_industria, con estado y tipo del registro |
| `desaladoras` | Desaladoras | 28 | MITECO | CC-BY-4.0 | 2026-08-31 | 2026-11-30 | [https://www.miteco.gob.es](https://www.miteco.gob.es) | Instalaciones de desalación |
| `edar` | EDAR · depuradoras unificadas | 4.784 | IGN, I-ReWater HUB (Interreg) y OpenStreetMap | CC BY 4.0 + ODbL 1.0 (ver ficha por fuente) | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | IGN + I-ReWater + OSM cruzados por proximidad de 150 m; una planta, una fila, con capacidad, caudal e impacto dentro |
| `aforos` | Estaciones de aforo (SAIH-ROEA) | 2.191 | MITECO · OGC API Features (GeoServer) | Reutilización Ley 37/2007 con atribución | — | 2026-11-23 | [https://gis.miteco.gob.es/geoserver/ogc/features/v1/collectio…](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua%3AEstaciones_Aforos) | OGC API Features, coleccion agua:Estaciones_Aforos |
| `etap` | ETAP (potabilizadoras) | 1.552 | colaboradores de OSM | ODbL 1.0 | 2026-11-23 | 2026-11-23 | [https://www.openstreetmap.org](https://www.openstreetmap.org) | Overpass API (man_made=*) · 994 con nombre |
| `humedales` | Humedales · Inventario Español | 1.211 | Instituto Geográfico Nacional · IDeE | © IGN · IDeE · CC BY 4.0 | 2026-11-29T12:57:10Z | 2026-11-30 | [https://servicios.idee.es/wfs-inspire/hidrografia](https://servicios.idee.es/wfs-inspire/hidrografia) | WFS 2.0 `hy-p:Wetland` paginado en EPSG:4326, GML 3.2 parseado aquí (Polygon y MultiSurface); el área se mide por fórmula esférica |
| `masas-subterraneas` | Masas de agua subterránea (estado) | 804 | MITECO · OGC API Features (GeoServer) | Reutilización Ley 37/2007 con atribución | — | 2026-11-23 | [https://gis.miteco.gob.es/geoserver/ogc/features/v1/collectio…](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua%3Aestado_masas_aguasub_2027_global) | OGC API Features, coleccion agua:estado_masas_aguasub_2027_global, simplificado a ~220 m |
| `presas` | Presas (IGN) | 1.072 | IGN · SignA (SCNE), servicios GIS | CC BY 4.0 · © Instituto Geográfico Nacional de España | 2026-11-25T09:28:44Z | 2026-11-25 | [https://signa.ign.es/signa/](https://signa.ign.es/signa/) | query ArcGIS REST f=geojson sobre Hidrografia/0 (solo el muro) |
| `h2` | Producción de hidrógeno (PCI) | 7 | MITECO | CC-BY-4.0 | 2026-09-22 | 2026-11-30 | [https://www.miteco.gob.es](https://www.miteco.gob.es) | Proyectos de Interés Común (PCI) |
| `canales-miteco` | Red de canales principales | 792 | MITECO · OGC API Features (GeoServer) | Reutilización Ley 37/2007 con atribución | — | 2026-11-23 | [https://gis.miteco.gob.es/geoserver/ogc/features/v1/collectio…](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua%3Acanales) | OGC API Features, coleccion agua:canales, simplificado a ~22 m |
| `rios` | Ríos (caudal en vivo) | — | colaboradores de OSM | ODbL 1.0 | — | 2026-11-30 | [https://www.openstreetmap.org](https://www.openstreetmap.org) | Overpass API (man_made=*) · 0 tramos agrupados, mínimo  km; caudal por Open-Meteo Flood (GloFAS) |
| `rios-mtn` | Ríos del MTN (IGN) | 2.597 | IGN · SignA (SCNE), servicios GIS | CC BY 4.0 · © Instituto Geográfico Nacional de España | 2026-11-25T09:28:43Z | 2026-11-25 | [https://signa.ign.es/signa/](https://signa.ign.es/signa/) | query ArcGIS REST f=geojson sobre Hidrografia/3, tramos de más de 15 km |
| `trasvases` | Trasvases | 3 | colaboradores de OSM | ODbL 1.0 | 2026-11-30 | 2026-11-30 | [https://www.openstreetmap.org](https://www.openstreetmap.org) | Overpass API (man_made=*) · 12 tramos unidos en 5 trazos de 3 trasvases (scripts/unir_trasvases_v2.py, tolerancia 66 m) |

## Generación

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `navarra-eolicos` | Aerogeneradores de Navarra, uno a uno (IDENA) | 1.422 | Gobierno de Navarra · IDENA (Infraestructura de Datos Espaciales de Navarra) | CC BY 4.0 | 2026-11-27T13:11:05Z | 2026-11-27T13:11:05Z | [https://idena.navarra.es/ogc/wfs](https://idena.navarra.es/ogc/wfs) | WFS paginado con startIndex (el servicio corta en 1000 y no lo dice); coordenadas a 5 decimales |
| `hidro` | Centrales hidráulicas | — | colaboradores de OSM | ODbL 1.0 | — | 2026-11-30 | [https://www.openstreetmap.org](https://www.openstreetmap.org) | Overpass API (power=line, pipeline, plant) |
| `gasgen` | Ciclos combinados | — | colaboradores de OSM | ODbL 1.0 | — | 2026-11-30 | [https://www.openstreetmap.org](https://www.openstreetmap.org) | Overpass API (power=line, pipeline, plant) · subconjunto: technology_normalized in (ccgt, fuel_gas) |
| `nuclear` | Nuclear | 7 | CSN | CC-BY-4.0 | 2026-09-22 | 2026-11-30 | [https://www.csn.es](https://www.csn.es) | Centrales y reactores autorizados |
| `eolicos` | Parques eólicos | 1.382 | MITECO | CC-BY-4.0 | 2026-08-07 | 2026-11-30 | [https://www.miteco.gob.es](https://www.miteco.gob.es) | Registro de instalaciones de producción |
| `solares` | Plantas solares (fotovoltaica y termosolar) | 1.330 | MITECO | CC-BY-4.0 | 2026-08-21 | 2026-11-30 | [https://www.miteco.gob.es](https://www.miteco.gob.es) | Registro de instalaciones de producción |
| `residuos` | Residuos radiactivos y ciclo del combustible | 14 | ENRESA | CC-BY-4.0 | 2026-09-22 | 2026-11-30 | [https://www.enresa.es](https://www.enresa.es) | Instalaciones de gestión de residuos |
| `resto` | Resto del parque | — | colaboradores de OSM | ODbL 1.0 | — | 2026-11-30 | [https://www.openstreetmap.org](https://www.openstreetmap.org) | Overpass API (power=line, pipeline, plant) · subconjunto: resto de tecnologias |
| `plantas` | Todas las plantas (con potencia) | 5.797 | REE · Registro administrativo de instalaciones de producción | condiciones del editor | — | 2026-11-30 | [https://www.ree.es](https://www.ree.es) | registro RAIPEE cruzado con ELECTRA |

## Ciudad

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `ciudad-aparcamientos` | Aparcamientos (IGN) | 12.679 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 19 de 05_servicios_industria, una chincheta por recinto a 30 m |
| `ciudad-cementerios` | Cementerios (IGN) | 19.242 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 22 de 05_servicios_industria, dedupe a 30 m |
| `ciudad-comercio` | Centros comerciales (IGN) | 125 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 47 de 05_servicios_industria, contorno simplificado a ~13 m |
| `ciudad-deportivas` | Instalaciones deportivas (IGN) | 9.804 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 50 de 05_servicios_industria, contorno simplificado a ~13 m |
| `ciudad-ferias` | Recintos de ferias y congresos (IGN) | 210 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 46 de 05_servicios_industria, contorno simplificado a ~13 m |
| `madrid-semaforos` | Semáforos de Madrid | 2.301 | Ayuntamiento de Madrid · Servicio de Información Geográfica (sigma) | Reutilización Ley 37/2007 con atribución | 2026-11-27T13:11:31Z | 2026-11-27T13:11:31Z | [https://sigma.madrid.es/hosted/rest/services/MOVILIDAD/SEMAFO…](https://sigma.madrid.es/hosted/rest/services/MOVILIDAD/SEMAFOROS/MapServer/4/query) | query ArcGIS REST paginada con resultOffset (el servicio corta en 2000); coordenadas a 5 decimales |
| `ciudad-zonas-verdes` | Zonas verdes (IGN) | 11.476 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 48 de 05_servicios_industria, contorno simplificado a ~13 m |
| `ciudad-recreo` | Áreas recreativas y de descanso (IGN) | 915 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capas 20 y 21 de 05_servicios_industria, con el tipo como atributo |

## Servicios

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `ciudad-antenas` | Antenas de telecomunicaciones (IGN) | 16.361 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 25 de 05_servicios_industria; el IGN no publica nombre ni operador, varias filas por mástil fundidas a 25 m |
| `ciudad-logistica` | Centros logísticos (IGN) | 41 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 44 de 05_servicios_industria, contorno simplificado a ~13 m |
| `ciudad-singulares` | Centros penitenciarios y observatorios (IGN) | 134 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capas 23 y 24 de 05_servicios_industria |
| `ciudad-docencia` | Docencia · universidades y centros (IGN) | 33.232 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capas 5-8 de 05_servicios_industria, con el tipo como atributo y dedupe a 30 m |
| `ciudad-mineria` | Explotaciones mineras (IGN) | 1.490 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capas 30 y 31 de 05_servicios_industria, con tipo y sustancia |
| `ciudad-acuicultura` | Instalaciones de acuicultura (IGN) | 285 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 41 de 05_servicios_industria, contorno simplificado a ~13 m |
| `ciudad-ciencia` | Parques científicos y tecnológicos (IGN) | 75 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-25 | 2026-11-25 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 45 de 05_servicios_industria, contorno simplificado a ~13 m |

## Gas

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `petrolifero` | Almacenamiento de productos petrolíferos | 133 | CORES | CC-BY-4.0 | 2026-09-22 | 2026-11-30 | [https://www.cores.es](https://www.cores.es) | Almacenamiento de productos petrolíferos |
| `gasalm` | Almacenamiento subterráneo de gas | 5 | Enagás | CC-BY-4.0 | 2026-08-09 | 2026-11-30 | [https://www.enagas.es](https://www.enagas.es) | Almacenamientos subterráneos |
| `regas` | Gas y regasificación | 7 | Enagás | CC-BY-4.0 | 2026-09-22 | 2026-11-30 | [https://www.enagas.es](https://www.enagas.es) | Plantas de regasificación declaradas |
| `gasoductos` | Gasoductos | — | colaboradores de OSM | ODbL 1.0 | — | 2026-11-30 | [https://www.openstreetmap.org](https://www.openstreetmap.org) | Overpass API (power=line, pipeline, plant) |
| `h2red` | Red de hidrógeno (PCI) | 10 | MITECO | CC-BY-4.0 | 2026-08-06 | 2026-11-30 | [https://www.miteco.gob.es](https://www.miteco.gob.es) | Red de hidrógeno (PCI) |
| `refinerias` | Refinerías | 10 | CORES | CC-BY-4.0 | 2026-08-09 | 2026-11-30 | [https://www.cores.es](https://www.cores.es) | Refinerías del sistema petrolífero |

## Demografía

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `ine-densidad` | Densidad de población | 52 | INE (padrón y EPA) + Eurostat (geometrías NUTS 2021) | datos abiertos INE · Eurostat CC BY 4.0 | 2026-11-30 | 2026-11-30 | [https://www.ine.es/jaxiT3/Tabla.htm?t=14506](https://www.ine.es/jaxiT3/Tabla.htm?t=14506) | población / superficie del polígono |
| `municipios` | Municipios (polígono y población) | 8.128 | INE / Eurostat | © EuroGeographics (GISCO) · INE datos abiertos | 2025 | 2026-11-20 | [https://www.ine.es](https://www.ine.es) | polígonos LAU 1M de Eurostat GISCO cruzados POR CÓDIGO INE (LAU_ID) con las cifras oficiales del padrón (INE, tabla 29005 en CSV, columna Municipios = código + nombre) |
| `nucleos` | Núcleos de población (IGN) | 37.469 | Instituto Geográfico Nacional (SCNE) | CC BY 4.0 · © Instituto Geográfico Nacional de España | 2026-11-25T09:41:27Z | 2026-11-25T09:41:27Z | [https://signa.ign.es/signa/](https://signa.ign.es/signa/) | query f=geojson sobre Signa/01_unidades_administrativas/12, paginado de 1000 en 1000, redondeo a 5 decimales |
| `ine-ccaa` | Población por comunidad | 19 | INE (padrón y EPA) + Eurostat (geometrías NUTS 2021) | datos abiertos INE · Eurostat CC BY 4.0 | 2026-11-30 | 2026-11-30 | [https://www.ine.es/jaxiT3/Tabla.htm?t=2852](https://www.ine.es/jaxiT3/Tabla.htm?t=2852) | padrón del INE cruzado por cod_ine con polígonos NUTS de Eurostat |
| `ine-provincias` | Población por provincia | 52 | INE (padrón y EPA) + Eurostat (geometrías NUTS 2021) | datos abiertos INE · Eurostat CC BY 4.0 | 2026-11-30 | 2026-11-30 | [https://www.ine.es/jaxiT3/Tabla.htm?t=2852](https://www.ine.es/jaxiT3/Tabla.htm?t=2852) | padrón del INE cruzado por cod_ine con polígonos NUTS de Eurostat |
| `ine-paro` | Tasa de paro (EPA) | 19 | INE (padrón y EPA) + Eurostat (geometrías NUTS 2021) | datos abiertos INE · Eurostat CC BY 4.0 | 2026-11-30 | 2026-11-30 | [https://www.ine.es/jaxiT3/Tabla.htm?t=14506](https://www.ine.es/jaxiT3/Tabla.htm?t=14506) | padrón del INE cruzado por cod_ine con polígonos NUTS de Eurostat |

## DGT · Tráfico

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `sct-camaras` | Cámaras de tráfico (Cataluña · SCT) | 38 | DGT · NAP de Tráfico | reutilización con atribución | — | 2026-11-30 | [https://nap.dgt.es](https://nap.dgt.es) | DATEX II v3 (XML) del NAP de Tráfico · Càmeres de trànsit · Generalitat de Catalunya |
| `dgt-camaras` | Cámaras de tráfico (DGT) | 1.977 | DGT · NAP de Tráfico | reutilización con atribución | — | 2026-11-30 | [https://nap.dgt.es](https://nap.dgt.es) | DATEX II v3 (XML) del NAP de Tráfico · Cámaras DGT DATEX2 v3.7 |
| `euskadi-camaras` | Cámaras de tráfico (País Vasco) | 131 | DGT · NAP de Tráfico | reutilización con atribución | — | 2026-11-30 | [https://nap.dgt.es](https://nap.dgt.es) | DATEX II v3 (XML) del NAP de Tráfico · Cámaras de tráfico de Euskadi · Open Data Euskadi |
| `dgt-incidencias` | Incidencias en tiempo real | 1.270 | DGT · NAP de Tráfico | reutilización con atribución | — | 2026-11-30 | [https://nap.dgt.es](https://nap.dgt.es) | DATEX II v3 (XML) del NAP de Tráfico · Incidencias DGT DATEX2 v3.7 |
| `dgt-paneles` | Paneles de mensaje variable | 723 | DGT · NAP de Tráfico | reutilización con atribución | — | 2026-11-30 | [https://nap.dgt.es](https://nap.dgt.es) | DATEX II v3 (XML) del NAP de Tráfico · Paneles DGT DATEX2 v3.7 |
| `dgt-electrolineras` | Puntos de recarga eléctrica | 12.144 | DGT · NAP de Tráfico | reutilización con atribución | — | 2026-11-30 | [https://nap.dgt.es](https://nap.dgt.es) | DATEX II v3 (XML) del NAP de Tráfico · Puntos de recarga eléctrica para vehículos |

## Tiempo real

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `calidad-aire-vivo` | Calidad del aire · ICA última hora | 498 | MITECO · Índice Nacional de Calidad del Aire | Reutilización libre con atribución (© MITECO) | 2026-11-30T14:00:00 | 2026-11-30 | [https://ica.miteco.es/datos/ica-ultima-hora.csv](https://ica.miteco.es/datos/ica-ultima-hora.csv) | CSV nacional de la última hora; índice ≥10 se divide entre 10 y se marca parcial |
| `carburantes` | Carburantes | 11.453 | Secretaría de Estado de Energía | Reutilización con atribución (Ley 37/2007) | 29/11/2026 12:02:12 | 2026-11-30 | [https://sedeaplicaciones.minetur.gob.es/ServiciosRESTCarburan…](https://sedeaplicaciones.minetur.gob.es/ServiciosRESTCarburantes/) | GET al JSON de estaciones terrestres; coma decimal |
| `estaciones-cercanias` | Estaciones de Cercanías | 405 | Ministerio de Transportes (NAP) | Ley 37/2007 · reutilización | 2026-11-30 | 2026-11-30 | [https://nap.transportes.gob.es](https://nap.transportes.gob.es) | GTFS de Renfe Cercanías, tabla stops.txt |
| `incendios-activos` | Focos de calor activos (NASA FIRMS) | 21 | NASA LANCE / EOSDIS | Datos abiertos NASA (FIRMS/LANCE) · atribución «NASA FIRMS» | 2026-11-30T15:42:43Z | 2026-11-30 | [https://firms.modaps.eosdis.nasa.gov/data/active_fire/](https://firms.modaps.eosdis.nasa.gov/data/active_fire/) | CSV por región de 24 h (MODIS C6.1 y VIIRS NOAA-20), sin clave; píxeles agrupados a 3 km |
| `gtfsrt` | Vehículos en vivo (GTFS-RT) | 437 | GTFS-Realtime | condiciones del editor | 2026-11-30T15:42:45 | 2026-11-30T15:42:44 | [https://gtfsrt.renfe.com/vehicle_positions.pb](https://gtfsrt.renfe.com/vehicle_positions.pb) | protobuf GTFS-RT, refresco continuo |

## Riesgo

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `alertas-gdacs` | Alertas de desastre (120 días) | 1 | GDACS (JRC) | abierta con atribución | 2026-11-17T07:43 | 2026-11-30 | [https://www.gdacs.org/xml/rss.xml](https://www.gdacs.org/xml/rss.xml) | RSS público acumulativo, bbox de España, ventana de 120 días |
| `aemet-zonas` | Avisos AEMET (zonas) | 20 | AEMET · Meteoalerta | © AEMET, citar como autora | 20261130 | 2026-11-30T16:17:41 | [https://www.aemet.es/es/eltiempo/prediccion/avisos](https://www.aemet.es/es/eltiempo/prediccion/avisos) | tar.gz de GeoJSON de la pagina de avisos (sin clave) |
| `fallas-qafi` | Fallas activas del Cuaternario (QAFI v4) | 201 | IGME-CSIC · Quaternary Active Faults Database of Iberia (QAFI v4) | CC BY-SA 4.0 · compartir igual (atribuir a IGME-CSIC / QAFI) | 2026-11-25T21:52:28Z | 2026-11-25T21:52:28Z | [https://mapas.igme.es/gis/rest/services/BasesDatos/IGME_QAFI_…](https://mapas.igme.es/gis/rest/services/BasesDatos/IGME_QAFI_v4/MapServer/0/query?where=1%3D1&outFields=*&outSR=4326&f=geojson) | GeoJSON directo del MapServer (f=geojson). Sin WFS en el IGME: el WFSServer devuelve 400. Códigos numéricos traducidos con QAFI_v4_Guide.pdf |
| `incendios-effis` | Incendios forestales · superficie quemada (EFFIS) | 9.952 | European Commission JRC · WFS mapserver EFFIS (capa MODIS burned area) | Copernicus: reutilización libre con atribución (© Unión Europea, Copernicus EMS · EFFIS) | 2026-11-25T21:08:59Z | 2026-11-25T21:08:59Z | [https://maps.effis.emergency.copernicus.eu/effis?service=WFS&…](https://maps.effis.emergency.copernicus.eu/effis?service=WFS&version=1.1.0&request=GetFeature&typeName=ms:modis.ba.poly&bbox=-18.5,27.5,4.6,44.0) | WFS 1.1.0 GML paginado por startIndex (el servidor no admite GeoJSON) → anillo exterior, redondeo a 4 decimales, decimado a 250 vértices |
| `sismos` | Sismos | 107 | seismicportal.eu | abierta con atribución | 2026-11-23 | 2026-11-30 | [https://www.seismicportal.eu/fdsnws/event/1/query](https://www.seismicportal.eu/fdsnws/event/1/query) | FDSN query con bbox de Espana |

## Red eléctrica

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `interelec` | Interconexiones eléctricas | 5 | REE | CC-BY-4.0 | 2026-08-06 | 2026-11-30 | [https://www.ree.es](https://www.ree.es) | Interconexiones del sistema eléctrico |
| `l220` | Líneas 220 kV | — | colaboradores de OSM | ODbL 1.0 | — | 2026-11-30 | [https://www.openstreetmap.org](https://www.openstreetmap.org) | Overpass API (power=line, pipeline, plant) |
| `l400` | Líneas 400 kV | — | colaboradores de OSM | ODbL 1.0 | — | 2026-11-30 | [https://www.openstreetmap.org](https://www.openstreetmap.org) | Overpass API (power=line, pipeline, plant) |
| `subestaciones` | Tendido de alta tensión (220 y 400 kV) | 659 | IGN | CC-BY-4.0 | 2026-08-07 | 2026-11-30 | [https://www.ign.es](https://www.ign.es) | BTN Continua: subestaciones (recintos) y tendido 220/400 kV |

## Medio ambiente

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `dpmt` | Dominio público marítimo-terrestre | 12.684 | MITECO · OGC API Features (GeoServer) | Reutilización Ley 37/2007 con atribución | — | 2026-11-23 | [https://gis.miteco.gob.es/geoserver/ogc/features/v1/collectio…](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/costas%3Adominio_publico_maritimo_terrestre) | OGC API Features, coleccion costas:dominio_publico_maritimo_terrestre, simplificado a ~22 m |
| `espacios-protegidos` | Espacios naturales protegidos (IGN) | 873 | IGN · SignA (SCNE), servicios GIS | CC BY 4.0 · © Instituto Geográfico Nacional de España | 2026-11-25T09:28:12Z | 2026-11-25 | [https://signa.ign.es/signa/](https://signa.ign.es/signa/) | query ArcGIS REST f=geojson, parques nacionales/naturales/otros, simplificado a ~110 m |
| `calidad-aire-estaciones` | Estaciones de calidad del aire | 783 | MITECO · OGC API Features (GeoServer) | Reutilización Ley 37/2007 con atribución | — | 2026-11-23 | [https://gis.miteco.gob.es/geoserver/ogc/features/v1/collectio…](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/evaluacionambiental%3Aca_red_estaciones) | OGC API Features, coleccion evaluacionambiental:ca_red_estaciones |
| `red-natura` | Red Natura 2000 (LIC y ZEPA) | 1.790 | IGN · SignA (SCNE), servicios GIS | CC BY 4.0 · © Instituto Geográfico Nacional de España | 2026-11-25T09:28:37Z | 2026-11-25 | [https://signa.ign.es/signa/](https://signa.ign.es/signa/) | query ArcGIS REST f=geojson sobre Espacios_Protegidos/5 y /6 |

## Clima

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `clima-temperatura` | Temperatura ahora (provincia) | 52 | Open-Meteo (modelos ICON del DWD y GFS de la NOAA) | CC BY 4.0 | 2026-11-30T17:15 | 2026-11-30T16:17:47Z | [https://open-meteo.com/](https://open-meteo.com/) | modelo ICON/GFS por provincia sobre el shape de nuts3_es.geojson (consulta en el centroide, pintado en el poligono), paso 15 min |
| `clima-viento` | Viento ahora (campo interpolado) | 52 | Open-Meteo (modelos ICON del DWD y GFS de la NOAA) | CC BY 4.0 | 2026-11-30T17:15 | 2026-11-30T16:17:47Z | [https://open-meteo.com/](https://open-meteo.com/) | interpolacion IDW vectorial sobre rejilla propia, barbas de 2 vertices; rejilla aparte para Canarias |

## Equipamientos

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `alojamiento-ign` | Alojamiento (campings, albergues, autocaravanas) | 2.703 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capas 15, 16, 24, 25 y 17 de 03_construcciones_otros; una capa con el tipo como atributo |
| `ocio-ign` | Ocio y nieve (parques temáticos, circuitos, estaciones invernales) | 837 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capas 20, 18 y 14 de 03_construcciones_otros |

## Relieve

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `sierras-ign` | Alineaciones montañosas (IGN) | 4.946 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 4 de 07_orografia_paisaje |
| `cimas-ign` | Cimas y puntos acotados (IGN) | 14.793 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 1 de 07_orografia_paisaje con cota, clase y municipio |

## Sanidad

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `residencias-ign` | Residencias de mayores (IGN) | 420 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capa 3 de 05_servicios_industria |
| `sanidad-ign` | Sanidad · hospitales y centros sanitarios (IGN) | 3.531 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capas 1 y 2 de 05_servicios_industria, fundidas por sitio a 60 m; una chincheta por recinto |

## Patrimonio

| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |
|---|---|---:|---|---|---|---|---|---|
| `patrimonio-ign` | Patrimonio cultural (IGN) | 20.116 | Instituto Geográfico Nacional | CC BY 4.0 | 2026-11-24 | 2026-11-24 | [https://signa.ign.es/](https://signa.ign.es/) | Capas 1, 6-13 y 26 de 03_construcciones_otros, fundidas por sitio a 60 m |

## Capas sin ficha de procedencia

Están en el catálogo pero su origen no está declarado en `datos/fuentes.json`. Es deuda: una capa sin fuente no se puede auditar.

| Capa | Etiqueta | Grupo | Tipo |
|---|---|---|---|
| `ciclismo-madrid` | Carriles bici de Madrid | Transporte | linea |
| `nitratos` | Nitratos en aguas subterráneas (MITECO) | Agua | punto |
| `perfil-municipal` | Perfil socioeconómico municipal (MITECO 2023) | Demografía | punto |
| `tm-aereo` | Vuelos · arcos AECFA | Transporte | tm |
| `tm-bus` | Líneas de autobús · NAP | Transporte | tm |
| `tm-ferry` | Ferris · NAP | Transporte | tm |
| `tm-paradas` | Paradas de toda España · NAP | Transporte | tm |
| `tm-rail` | Tren, metro y tranvía · NAP | Transporte | tm |
| `trafico-imd` | Intensidad media diaria de tráfico (IMD) | Transporte | linea |
| `vertidos` | Puntos de vertido (MITECO 2019) | Agua | punto |

## Datos de transporte que no son capas

Los horarios no se sirven por fichero suelto sino a través de las herramientas del MCP (`es.transporte.cerca`), porque hay que calcular «la próxima salida» en el momento.

| Qué | Volumen | De dónde |
|---|---:|---|
| Redes GTFS del NAP | 168 en el release `gtfs-completo` | https://nap.transportes.gob.es/ |
| Índices de paradas y líneas | 165 redes | `tp/indices.tar.gz` del repo |
| `stop_times` por red | bajo demanda, tope 25 MB | release `red_<cid>.tar.gz` |
| Frecuencias de Metro de Madrid | 230 estaciones | CRTM · `scripts/horarios_frecuencia.py` |
| Paradas del NAP en el mapa | 207.943 en PMTiles | `transporte-mapa.js` |
