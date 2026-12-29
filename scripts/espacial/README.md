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

## Laboratorio de corredores y oferta real

Abrir `?estudio=movilidad&modo=od&laboratorio=1`. MCP y chat usan es.movilidad.laboratorio. Ejemplos de argumentos independientes

    {"linea":"SE833"}
    {"perfil":"laborable","hora":8,"sin_directo":true,"max_buses":8}
    {"origen":"7912","destino":"7913","perfil":"domingo","hora":12,"objetivo":"eficiencia"}

### Flota y contraste histórico

El generador historia.py cruza [dotación comercial EMT](https://datos.emtmadrid.es/dataset/03c64a21-3ee8-461a-9f9a-cb4c727a41be) y demanda por línea interna, fecha de servicio y franja natural 8. Solo pares completos con dotación positiva. Un autobús activo en algún momento de la franja cuenta como una unidad comercial. No mide expediciones, plazas, ocupación ni horas efectivas de operación. Procedencia y huellas en descargar.sh e historia.json. Semana del 18 al 24 de marzo de 2025 y dos martes de noviembre del primer año observado de BR1 y SE833 en pares [viajes, buses]. Los vectores marzo y noviembre contienen medias reales de viajes, buses y estimaciones de flota y mixto, en ese orden.

El contraste logarítmico usa la misma penalización y las mismas reservas que el espacial. Solo flota incluye log de autobuses reales. Mixto añade log(1+población), log(1+potencial), porcentaje interno y porcentaje con alternativa ferroviaria de la malla anterior. Se entrena en marzo y se evalúa en líneas excluidas de marzo y noviembre usando la flota del periodo correspondiente. La geometría sigue siendo posterior. La dotación responde a la demanda prevista, por lo que este ajuste no identifica elasticidades de frecuencia. No sustituye una reconstrucción GTFS de cada fecha.

Eventos exploratorios en BR1 y SE833. Día cero es la primera demanda H08 de 2023–25, no una certificación de inauguración. Ventana de 28 días desde ese día, cada laborable con datos se empareja con su homólogo 28 días antes, calendario de referencia de la línea 001 para el periodo previo. Entre las líneas con observaciones completas se eligen hasta cinco con mayor intersección superior al 5 % de las celdas del piloto a 400 m. Las de intersección nula son controles. Cambio ajustado = media posterior de vecinas − media previa de vecinas × cociente posterior/previo del control. Se comparan totales de línea, no solo el tramo común. No se verifican tendencias paralelas. Calendario, cambios simultáneos de flota y geometría posterior impiden una lectura causal.

### Escenarios y límites

- Hasta 210 pares no ordenados, ambos sentidos con datos completos, excluidos viajes internos. Para un origen fijo se comprueban los otros 20. El filtro sin directo requiere cero expediciones EMT en ambos sentidos según el calendario base posterior. Puede existir una buena alternativa ferroviaria. No mide demanda insatisfecha observada.
- Dos terminales teóricas por corredor. Distancia aproximada entre centros ponderados por residentes × 1,3. Bus a 20 km/h, 10 minutos de regulación por ciclo, 70 plazas, 5/10/15/20/30 min entre salidas o intervalo fijo vía MCP. Flota redondeada al alza. Se maximiza por separado cada corredor y se ordenan hasta diez. Eficiencia en viajes por hora por bus. Sin optimización conjunta de red, paradas o costes.
- Conductor según EDM o su ajuste por par. Transporte público distribuido según peso de origen entre no conductores. Pesos de EMT, Metro incluido ligero, Cercanías y resto de TP de raíz de expediciones, 3, 2 y 1 respectivamente. El ferrocarril requiere una línea común próxima a alguna celda en cada distrito. Fracción residual a pie exp(−km/1,6), bicicleta 0,12 exp(−km/8), resto otros. Supuestos sin aforo modal por par.
- Captación de conductor y TP con logit de 0,06 por minuto sobre diferencia de tiempos, cobertura común y tope proporcional de capacidad por sentido. Velocidades y penalizaciones de referencia en scripts/laboratorio.py. Un conductor equivale a un coche en el escenario. Proyección de rutas de od/rutas-od.json sin sumar vías. Los aforos municipales de 2025 por nombre de vía son referencias de intensidad diaria, sin asignación al tramo ni descuento de tráfico.
- Para A→B→C→A se calcula por día el mínimo de tres flujos a h, h+4 y h+7 y se promedian las cotas. Solo hasta h=16 con todos los datos. No permite conocer motivos, identidades o viajes encadenados efectivos. Cada alternativa comparte flujos con otras y no se suma.

Comprobar con python -m unittest scripts.test_laboratorio scripts.test_espacial scripts.test_chat_router scripts.test_linea_od scripts.test_od_dias. Pendientes una validación independiente de sustitución modal, trazados operativos y tiempos por itinerario.
