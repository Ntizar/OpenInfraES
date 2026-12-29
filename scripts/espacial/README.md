# Acceso a pie y demanda de EMT en Madrid

Continuación del simulador de línea. Abrir el visor con `?estudio=movilidad&modo=od&espacial=1`. Desde MCP, llamar a `es.movilidad.espacial` con `{"linea":"BR1"}`.

## Reproducir

Con Python 3.12 y numpy, scipy, shapely 2, pyproj y osmium, ejecutar desde la raíz en una copia de trabajo limpia y con directorio temporal nuevo.

    bash scripts/espacial/descargar.sh /tmp/madrid-espacial

Las URL de descarga son mutables. Comparar SHA-256 con historico/espacial/resumen.json antes de comparar resultados. Comprobar los servicios LA y LJ del calendario EMT si cambia el fichero. Los perfiles OD incluidos en historico/od llevan sus propias huellas. Ejecutar python -m unittest scripts.test_espacial antes de publicar.

## Insumos y unidades

- [Telefonía de Transportes](https://movilidad-opendata.mitma.es/) de 08 a 09, 18–20 de marzo de 2025, todos los modos entre los 21 distritos y dentro de ellos. Sin viajes al exterior. Cada una de las 441 sumas se conserva. No hay observaciones individuales en la malla.
- Población municipal 2025 de los 131 barrios en historico/movilidad-madrid.json. Malla ETRS89 UTM 30N de 250 m separada por barrio. Las fracciones coincidentes se suman en el mapa. Superficie por plantas aproximada, primer vértice de edificio y una planta cuando falta la altura en plantas. Uso desconocido asimilado a residencial. Atracción del destino ponderada por residentes (45 %) y superficie de actividad (55 %), con caída exponencial a escala de 4,5 km. Son hipótesis, no empleos medidos.
- Red y edificios © [OpenStreetMap y colaboradores](https://www.openstreetmap.org/copyright), extracto Madrid de Geofabrik 28/12/2026. Base derivada OSM bajo ODbL 1.0, transformación reproducible en red.py y accesos.py. Dijkstra sobre red peatonal aproximada con conexión recta al nodo más próximo (máximo 180 m en origen de celda y 100 m en parada). Posibles barreras omitidas. Residentes con acceso a alguna parada, sin sumar dos veces por sentido.
- [CRTM](https://data-crtm.opendata.arcgis.com/) GTFS EMT de referencia de diciembre de 2026, estaciones de Metro, Cercanías y Metro Ligero. Salidas desde cabecera a las 08, patrón más frecuente por sentido. Pares a ≤800 m de ambas paradas, en orden, separados más de 750 m en recta y al menos tres minutos a bordo. Potencial sumado por sentido, sin exclusividad entre líneas. Coste a 75 m/min a pie, media espera de medio intervalo y tiempo a bordo. Peso exponencial a 40 minutos dividido por 1 + 0,25 por bus alternativo cercano en ambos extremos (500 m) + 1 si comparten línea ferroviaria (800 m). Proximidad sin comprobar horarios ni sentidos alternativos.
- [EMT Madrid](https://datos.emtmadrid.es/) demanda por línea y franja H08, media de ambos sentidos sumados por día. Se excluyen servicios sin dos sentidos utilizables, sin potencial o sin observaciones completas. Noviembre usa seis días de 2025 listados en contraste. Las fechas de demanda y oferta difieren. Especialmente sensible en Las Tablas, con una salida por sentido en la hora del GTFS usado. No reconstruye la apertura.

## Validación y relevo

Regresión ridge sobre log(1+viajes), penalización 5. Base de dos variables (salidas y paradas), ampliada con población, potencial bruto y ponderado, proporción con alternativa ferroviaria, proporción interna y cobertura ferroviaria de celdas. Cinco particiones de líneas con semilla 42, normalización solo en entrenamiento. BR1, SE833, 159 y E5 quedan fuera de todo ajuste. Ya se conocían sus resultados históricos, por lo que se requiere una prueba prospectiva independiente. MAE en viajes/h y WAPE en porcentaje. Noviembre reutiliza las predicciones de marzo y mide transferencia.

Pendiente recuperar GTFS coetáneo, contrastar otros horarios y festivos, validar ocupación y sustitución del coche con aforos independientes por tramo. No usar para atribuir tráfico retirado. Mantener separado de es.movilidad.linea.
