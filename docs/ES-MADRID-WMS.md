# España y Madrid · servicios cartográficos

Las 55 capas se consumen por WMS 1.1.1 en EPSG:4326. Para reproducir las comprobaciones, abrir el visor, buscar el nombre y activar la capa. Para consultar atributos usar el clic o es.geo.federada con el identificador de esta tabla. La consulta identifica el píxel y no sustituye un certificado ni una descarga vectorial. Los índices ráster se interpretan con la leyenda original.

## Pruebas y alcance

- Se obtuvo una imagen con contenido por capa. No se verificaron todos los municipios ni todas las escalas. La disponibilidad y las condiciones de reutilización dependen del productor.
- En la Comunidad de Madrid, los refundidos de 2019 y 2025 permiten comparar ámbitos, clasificación y ordenanzas. Para redes públicas se incluye 2025. El área de ejemplo de EIEL está alrededor de 40.817, −3.607. La EIEL no cubre todos los municipios. La isla de calor es una imagen de 2020 de Madrid capital.
- En el conjunto nacional, LULUCF ofrece nueve cortes y ocho intervalos. Los cuatro mapas de sensibilidad de renovables son indicadores ambientales. No representan expedientes aprobados ni capacidad de conexión. El Catastro Minero ofrece imagen y enlace de consulta original. Su prueba puntual de atributos agotó el tiempo disponible.
- La capa de peligrosidad por subsidencias no mide velocidades EGMS. La de peligrosidad por contaminación del suelo no es un inventario de suelos declarados contaminados.
- Pendientes de integración específica quedan las alturas normalizadas de edificios y vegetación, EGMS, capacidad portante, clasificación parcelaria nacional, títulos de agua, servidumbres aéreas, arqueología, capacidad eléctrica, expedientes de evaluación, contratos geolocalizados, cobertura de fibra y móvil de detalle y ampliación del inventario de estructuras. La BDMOVES, los puentes de la RCE y la cobertura municipal de 100 Mbps ya estaban incluidos.

## Capas

Ámbito | Identificador | Nombre | Servicio original
---|---|---|---
Comunidad de Madrid | `cm-plan-sectores-2025` | Ámbitos y sectores · 2025 | [UsoDelSuelo:VPLA_V_AMBITO_REF_25](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-plan-sectores-2019` | Ámbitos y sectores · 2019 | [UsoDelSuelo:VPLA_V_AMBITO_REF_19](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-plan-clases-2025` | Clasificación del suelo · 2025 | [UsoDelSuelo:VPLA_V_CLASIFICACION_REF_25](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-plan-clases-2019` | Clasificación del suelo · 2019 | [UsoDelSuelo:VPLA_V_CLASIFICACION_REF_19](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-plan-ordenanzas-2025` | Ordenanzas · 2025 | [UsoDelSuelo:VPLA_V_ORDENANZA_REF_25](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-plan-ordenanzas-2019` | Ordenanzas · 2019 | [UsoDelSuelo:VPLA_V_ORDENANZA_REF_19](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-plan-redes-2025` | Sistemas y redes públicas · 2025 | [UsoDelSuelo:VPLA_V_RED_REF_25](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-urbano` | Usos urbanos y urbanizables ocupados · 2016 | [UsoDelSuelo:CM_ExistingLandUseDataObject](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-vacante` | Suelo vacante y ocupado · 2016 | [UsoDelSuelo:elucm_ExistingLandUseDataObject](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-agrologia` | Clases agrológicas | [UsoDelSuelo:IDEM_CLASES_AGROLOGICAS](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-paisaje-calidad` | Calidad visual del paisaje | [UsoDelSuelo:IDEM_MA_CALIDAD_PAISAJE](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-paisaje-fragilidad` | Fragilidad visual del paisaje | [UsoDelSuelo:IDEM_MA_FRAGILIDAD_PAISAJE](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-ladera` | Peligrosidad por movimientos de ladera | [ZonasRiesgo:peligrosid_5_1](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-hundimiento` | Peligrosidad por hundimientos | [ZonasRiesgo:peligrosid_5_3](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-subsidencia` | Peligrosidad por subsidencias | [ZonasRiesgo:peligrosid_5_4](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-expansivo` | Peligrosidad por terrenos expansivos | [ZonasRiesgo:peligrosid_5_5](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-contaminacion` | Peligrosidad por contaminación del suelo | [ZonasRiesgo:peligrosid_6_9](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-eiel-colector` | Colectores · EIEL 2023 | [ServiciosPublicos:IDEM_EIEL_TRAMO_COLECTOR_23](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-eiel-conduccion` | Conducciones · EIEL 2023 | [ServiciosPublicos:IDEM_EIEL_TRAMO_CONDUCCION_23](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-eiel-ramal` | Ramales de saneamiento · EIEL 2023 | [ServiciosPublicos:IDEM_EIEL_RAMAL_SANEAMIENTO_23](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-eiel-vertido` | Puntos de vertido · EIEL 2023 | [ServiciosPublicos:IDEM_EIEL_PUNTO_VERTIDO_23](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-eiel-distribucion` | Distribución de agua · EIEL 2023 | [ServiciosPublicos:IDEM_EIEL_RED_DISTRIBUCION_23](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-eiel-emisario` | Emisarios · EIEL 2023 | [ServiciosPublicos:IDEM_EIEL_TRAMO_EMISARIO_23](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-eiel-alumbrado` | Alumbrado público · EIEL 2023 | [ServiciosPublicos:IDEM_EIEL_ALUMBRADO_23](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-eiel-viaria` | Infraestructura viaria municipal · EIEL 2023 | [RedesTransporte:IDEM_EIEL_INFRAESTR_VIARIA_23](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Comunidad de Madrid | `cm-eiel-carretera` | Tramos de carretera · EIEL 2023 | [RedesTransporte:IDEM_EIEL_TRAMO_CARRETERA_23](https://idem.comunidad.madrid/geoidem/wms?service=WMS&request=GetCapabilities)
Madrid capital | `cm-isla-calor` | Isla de calor · Madrid capital 2020 | [EsAytMadridOt2020ICU](https://servpub.madrid.es/georaster/ISLA_DE_CALOR/EsAytMadridOt2020ICU/ows?service=WMS&request=GetCapabilities)
España | `es-derechos-mineros` | Derechos mineros · polígonos | [derechosMineros](https://geoportal.minetur.gob.es/cgi-bin/mapservcm?service=WMS&request=GetCapabilities)
España | `es-lulucf-2021` | Uso de la tierra · 2021 | [evaluacionambiental:ea_lulucf_2021](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-cambio-2021` | Cambios de uso · 2018–2021 | [evaluacionambiental:ea_lulucf_cambio_2018_21](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-2018` | Uso de la tierra · 2018 | [evaluacionambiental:ea_lulucf_2018](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-cambio-2018` | Cambios de uso · 2015–2018 | [evaluacionambiental:ea_lulucf_cambio_2015_18](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-2015` | Uso de la tierra · 2015 | [evaluacionambiental:ea_lulucf_2015](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-cambio-2015` | Cambios de uso · 2012–2015 | [evaluacionambiental:ea_lulucf_cambio_2012_15](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-2012` | Uso de la tierra · 2012 | [evaluacionambiental:ea_lulucf_2012](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-cambio-2012` | Cambios de uso · 2009–2012 | [evaluacionambiental:ea_lulucf_cambio_2009_12](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-2009` | Uso de la tierra · 2009 | [evaluacionambiental:ea_lulucf_2009](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-cambio-2009` | Cambios de uso · 2006–2009 | [evaluacionambiental:ea_lulucf_cambio_2006_09](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-2006` | Uso de la tierra · 2006 | [evaluacionambiental:ea_lulucf_2006](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-cambio-2006` | Cambios de uso · 2000–2006 | [evaluacionambiental:ea_lulucf_cambio_2000_06](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-2000` | Uso de la tierra · 2000 | [evaluacionambiental:ea_lulucf_2000](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-cambio-2000` | Cambios de uso · 1990–2000 | [evaluacionambiental:ea_lulucf_cambio_1990_00](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-1990` | Uso de la tierra · 1990 | [evaluacionambiental:ea_lulucf_1990](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-cambio-1990` | Cambios de uso · 1970–1990 | [evaluacionambiental:ea_lulucf_cambio_1970_90](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-lulucf-1970` | Uso de la tierra · 1970 | [evaluacionambiental:ea_lulucf_1970](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-piezometria` | Red piezométrica | [agua:RedPiezometrica](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-aglomeraciones-2023` | Aglomeraciones de aguas residuales · 2023 | [agua:aauu_q2023](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-sensibilidad-eolica` | Clases de sensibilidad · eólica | [evaluacionambiental:ea_clasificacion_energia_eolica](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-sensibilidad-fotovoltaica` | Clases de sensibilidad · fotovoltaica | [evaluacionambiental:ea_clasificacion_energia_fotovoltaica](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-sensibilidad-indice-eolica` | Índice de sensibilidad · eólica | [evaluacionambiental:ea_modelo_rest_eol](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-sensibilidad-indice-fv` | Índice de sensibilidad · fotovoltaica | [evaluacionambiental:ea_modelo_rest_ftv](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-industria-emisiones` | Emisiones de complejos industriales | [evaluacionambiental:ei_emisiones_contaminantes](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-industria-complejos` | Emplazamientos y complejos industriales | [evaluacionambiental:ei_emplazamientos_complejos](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-industria-instalaciones` | Instalaciones industriales | [evaluacionambiental:ei_instalaciones](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
España | `es-industria-residuos` | Transferencias de residuos | [evaluacionambiental:ei_transferencia_residuos](https://gis.miteco.gob.es/geoserver/wms?service=WMS&request=GetCapabilities)
