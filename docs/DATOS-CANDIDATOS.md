# Datos candidatos de fuentes públicas

Consulta del 12 de diciembre de 2026 al [catálogo OGC del MITECO](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections?f=application%2Fjson). De 534 colecciones se seleccionaron ediciones sin ese identificador en las fichas del visor. En las doce siguientes se comprobó la respuesta GeoJSON de una muestra, su geometría y los campos disponibles. El recuento corresponde a `numberMatched` del servidor. No certifica que sean objetos únicos ni que la cobertura sea completa.

## Estado de incorporación

Se incorporaron 20.061 registros en nueve capas dentro de Agua → Calidad del agua. El censo de zonas de baño de 2025 y los ocho indicadores de 2024 conservan sus identificadores originales y su edición en el nombre. Se comprobó el número de registros frente al servicio OGC y el rango de coordenadas. Las zonas vulnerables de 2026, estaciones completas y parcelas agrícolas siguen en evaluación.

## Criterios de incorporación

1. **Agua → Calidad del agua**. Priorizar zonas vulnerables de junio de 2026 y censo de baño 2025. El censo identifica zonas, no garantiza la aptitud sanitaria del día. Mostrar el último periodo por defecto y permitir elegir otro año sin duplicar la serie.
2. **Agua → Calidad del agua**. Actualizar las ocho series de 2024. Unir por estación, indicador y periodo. Conservar separadas aguas superficiales y subterráneas. Comprobar unidades y límites de detección antes de comparar.
3. **Clima**. Contrastar los indicativos de estaciones con AEMET OpenData. El catálogo del MITECO sirve para descubrir la red. Recuperar las mediciones del productor.
4. **Agua → Depuración**. Enlazar parcelas de aplicación de lodos con las EDAR por código de aglomeración. Los puntos representan localizaciones, no límites parcelarios. Revisar licencia y precisión antes de mostrar.

| Servicio y muestra original | Objetos | Geometría | Campos de referencia |
|---|---:|---|---|
| [Identificación de la intrusión salina en aguas subterráneas (2024)](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua:iasub_intrusion_salina_2024/items?limit=1&f=application%2Fgeo%2Bjson) | 3,259 | Point | cod_punto, promediode, valoracion |
| [Contenido de nitratos de origen agrario en las aguas superficiales (2024)](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua:iasup_nitratos_2024/items?limit=1&f=application%2Fgeo%2Bjson) | 2,984 | Point | cod_estacion, promediode, valoracion |
| [Contenido de nitratos de origen agrario en las aguas subterráneas (2024)](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua:iasub_nitratos_2024/items?limit=1&f=application%2Fgeo%2Bjson) | 2,928 | Point | cod_punto, promediode, valoracion |
| [Detección de plaguicidas en las aguas superficiales (2024)](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua:iasup_plaguicidas_2024/items?limit=1&f=application%2Fgeo%2Bjson) | 2,689 | Point | cod_estacion, utmx, utmy |
| [Censo de zonas de aguas de baño 2025](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua:AguasBanio25/items?limit=1&f=application%2Fgeo%2Bjson) | 2,304 | Point | c_year, local_id, namespace |
| [Macroinvertebrados bentónicos en ríos (2024)](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua:iasup_macroinvertebrados_2024/items?limit=1&f=application%2Fgeo%2Bjson) | 1,911 | Point | cod_estacion, utmx, utmy |
| [Fitobentos en ríos (2024)](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua:iasup_fitobentos_2024/items?limit=1&f=application%2Fgeo%2Bjson) | 1,890 | Point | cod_estacion, utmx, utmy |
| [Detección de plaguicidas en las aguas subterráneas (2024)](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua:iasub_plaguicidas_2024/items?limit=1&f=application%2Fgeo%2Bjson) | 1,582 | Point | cod_punto, utmx, utmy |
| [Zonas vulnerables a la contaminación por nitratos  procedentes de fuentes agrarias (junio 2026)](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua:zonas_vulnerables_2026/items?limit=1&f=application%2Fgeo%2Bjson) | 580 | MultiPolygon | cod_zv, nombre_zv, ccaa |
| [Grado trófico de las aguas lénticas superficiales (2024)](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/agua:iasup_grado_trofico_2024/items?limit=1&f=application%2Fgeo%2Bjson) | 514 | Point | cod_estacion, promediode, valoracion |
| [Parcelas agrícolas de aplicación de lodos de EDAR, año 2025](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/evaluacionambiental:re_parcela_agricola_lodos_2025/items?limit=1&f=application%2Fgeo%2Bjson) | 58,079 | Point | anio, ccaa, nom_edar |
| [Estaciones Completas (AEMET)](https://gis.miteco.gob.es/geoserver/ogc/features/v1/collections/aemet:estaciones_comp/items?limit=1&f=application%2Fgeo%2Bjson) | 111 | Point | amt_ds_indicativo, amt_ds_nom_estacion, amt_ds_provincia |

## Antes de publicar

Comprobar el editor de cada serie, licencia y fecha de observación. Descargar todas las páginas, verificar el recuento, guardar parámetros y huella del fichero y contrastar con las ediciones existentes. La Red Piezométrica devolvió HTTP 500 y las estaciones termométricas agotaron el tiempo de espera. Se han dejado fuera de la selección hasta confirmar su disponibilidad.
