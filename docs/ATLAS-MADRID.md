# Atlas de Madrid

[Visor](https://ntizar.github.io/OpenInfraES/madrid.html) · [Indicadores y fuentes](../datos/atlas_madrid.json) · [Cuadrícula](../datos/atlas_trafico.json)

Corte del 13 de diciembre de 2026. Los indicadores cuentan cada combinación de métrica y periodo por separado. Los 179 municipios incluyen Madrid capital. Sus 21 distritos y 131 barrios son desgloses alternativos. Sumarlos a los municipios duplicaría la capital.

## Seguridad vial

La DGT aporta datos municipales de 2023 y 2024. Las filas sin observación se mantienen vacías. En 2024 hay 174 valores de accidentes con víctimas. [Definiciones DGT](https://www.dgt.es/export/sites/web-DGT/.galleries/downloads/dgt-en-cifras/informacion_municipal/Datos-municipales-siniestralidad/ContenidoFichasSiniestralidad.pdf). El código de cada indicador cambia entre años porque en 2024 se añaden columnas de VMP.

[Policía Municipal de Madrid](https://datos.madrid.es/dataset/300228-0-accidentes-trafico-detalle/downloads). Agrupación anual por num_expediente. Cada expediente cuenta una vez por categoría implicada, incluso con varios vehículos del mismo tipo. Las categorías pueden solaparse. Las personas se cuentan por filas. Lesividad 3 indica ingreso superior a 24 horas y 4 fallecimiento a 24 horas. Las lesiones no consignadas quedan sin clasificar. Los fallecimientos a 24 horas no son comparables directamente con los de la DGT a 30 días.

| Año | Expedientes | Con distrito válido | Con barrio compatible |
|---|---:|---:|---:|
| 2023 | 20.672 | 20.670 | 19.532 |
| 2024 | 20.698 | 20.698 | 19.643 |
| 2025 | 21.688 | 21.688 | 20.574 |

Se toma la primera fila del expediente para hora, código y coordenadas UTM 30N. El distrito es el declarado. El barrio se asigna por intersección espacial solo si coincide con ese distrito. La cuadrícula usa estos últimos casos, con columnas longitud, latitud del centro y expedientes de la celda de 250 × 250 m. Ninguna celda identifica un cruce exacto. No se ha normalizado por intensidad de tráfico.

## Territorio, series y equipamientos

Los límites de la capital y los paneles proceden del Ayuntamiento de Madrid. Los enlaces están en limites y paneles del JSON, por orden distrito y barrio. Para cada panel se conserva el año declarado en refAAAA. Los valores del panel son los de origen, incluidos los índices de percepción. Los indicadores del panel de espacios verdes, instalaciones y centros son valoraciones, independientes de los inventarios físicos. Las comparaciones longitudinales requieren revisar la referencia de cada fila. Para municipios se usan los polígonos y el padrón de OpenInfraES. El área de la capital por distritos procede de la cartografía municipal.

La Comunidad de Madrid aporta farmacias, centros, afiliaciones y transacciones. Las transacciones suman cuatro trimestres y los afiliados son los de diciembre. Los puntos se asignan por posición, los polígonos por un punto interior y los registros sin ubicación utilizable se excluyen. La cartografía municipal simplificada puede desplazar las asignaciones en bordes. Un cero en un inventario solo certifica ausencia de registros localizados. Las fuentes y sus enlaces figuran en meta. Los servicios ArcGIS se enlazan mediante el identificador de su ficha. Las series son una instantánea y no se refrescan automáticamente.

## Consultas MCP

1. Buscar claves con `es.madrid.indicadores` y `{"escala":"distrito","buscar":"peatón"}`.
2. Consultar `es.madrid.comparar` con `{"escala":"distrito","indicadores":["pol2025_4","pol2024_4"]}`. Admite hasta ocho claves. Dos claves generan una correlación de Pearson sin ponderar sobre pares completos. Los recuentos en bruto dependen del tamaño del territorio.
3. Obtener las veinte celdas con más expedientes compatibles con `es.madrid.trafico` y `{"limite":20}`.

Para reconstruir la instantánea desde la raíz de un clon completo, instalar shapely 2, pyproj y openpyxl y ejecutar `python scripts/descarga_atlas_madrid.py` en una copia de trabajo. Requiere curl. Los servicios de origen pueden cambiar. El proceso descarga los originales en un directorio temporal, sin publicar microdatos. Verificar los resultados con `python scripts/test_atlas_madrid.py` y revisar los cambios de cobertura y fechas antes de actualizar la publicación.

## Capas del grupo Madrid en el visor general

El [visor general](https://openinfraes-ntizar-ntizar.apps.nan.builders/) y el MCP leen las mismas ocho colecciones. Los colores representan recuentos en cada territorio. La extensión de un municipio y el volumen de tráfico influyen en esas cifras. Para comparar riesgo se necesitarían medidas de exposición.

| Id | Unidad espacial | Campo para sumar | Fuente |
|---|---|---|---|
| `madrid-dgt` | Municipio | `siniestros_con_victimas` | DGT, 2024 |
| `madrid-distritos` | Distrito | `siniestros` | Policía Municipal, 2025 |
| `madrid-barrios` | Barrio | `siniestros` | Policía Municipal, 2025 |
| `madrid-cuadricula` | Centro de celda de 250 m | `siniestros` | Policía Municipal, 2025 |
| `madrid-vivienda` | Municipio | `compraventas` | Comunidad de Madrid, 2025 |
| `madrid-afiliacion` | Municipio | `afiliados` | Comunidad de Madrid, diciembre de 2025 |
| `madrid-dea` | Municipio | `desfibriladores` | Comunidad de Madrid, registros extrahospitalarios |
| `madrid-educacion` | Municipio | `centros` | Comunidad de Madrid, centros en alta con coordenadas |

En `es.capa.agregado`, utiliza por ejemplo `{"id":"madrid-barrios","operacion":"suma","campo":"siniestros","filtros":{"distrito":"Tetuán"}}`. La operación `cuenta` devuelve el número de barrios seleccionados. Las capas de barrios y cuadrícula representan los mismos 20.574 expedientes. Cada punto representa el centro de una celda ocupada y su ficha da el total. La escala de distrito incluye 1.114 expedientes adicionales sin asignación fiable a barrio.

Los límites se han simplificado para el visor. La asignación espacial se hace antes de simplificar. El script `python scripts/capas_atlas.py` regenera los GeoJSON, sus recibos y el bloque de capas en el visor a partir del Atlas. Después se deben regenerar los ámbitos, el catálogo y el diccionario con el flujo habitual.

### Series y desgloses en las fichas

En el visor, pulsa **Madrid** para centrar el mapa y abrir el grupo. La búsqueda queda en «Madrid». Bórrala para volver al catálogo completo. Desde el grupo puedes comparar indicadores y exportar CSV.

- En `madrid-vivienda`, `nueva` y `usada` corresponden a 2025. Para 2020–2024 añade el año, por ejemplo `usada_2023`.
- En `madrid-barrios` y `madrid-distritos`, compara `siniestros_2023`, `siniestros_2024` y `siniestros` (2025). La cobertura geográfica varía cada año. Las filas de personas implicadas no son personas únicas.
- En `madrid-dgt`, los fallecidos y heridos graves o leves se desglosan en diez categorías. Por ejemplo, `bicicletas_heridos_graves` cuenta víctimas, no accidentes. Los municipios sin información conservan valores nulos.
