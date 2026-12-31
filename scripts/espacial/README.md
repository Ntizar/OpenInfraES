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

## Contraste de tiempos, horarios y tráfico

En el visor abrir `?estudio=movilidad&modo=od&contraste=1` o `&contraste=gtfs`. En MCP, es.movilidad.contraste sin argumentos devuelve las métricas y los conteos de prueba. Con fecha, linea, hora y sentido devuelve el horario y la primera expedición. En es.movilidad.laboratorio usar calibrar=true para activar el ajuste EDM. La opción de referencia conserva el escenario previo.

Descargar en un directorio temporal los cinco archivos indicados en fuentes-contraste.json conservando sus nombres locales. Desde ese directorio ejecutar con Python 3.12, numpy, scipy, shapely 2 y openpyxl los programas scripts/espacial/contraste.py y scripts/espacial/horario.py usando sus rutas absolutas. Se comprueban las huellas SHA-256. No publicar la encuesta individual. Los insumos territoriales del repositorio son datos/crtm-esm24.geojson, historico/espacial/historia.json, historico/movilidad-madrid.json y los archivos de historico/od.

### Tiempos y elección modal

Powered by CRTM · datos explotados. EDM 2018, viajes entre distritos de Madrid capital asignando cada zona ZT1259 por punto interior. Horas declaradas de inicio y fin, entre 1 y 180 minutos, distancia informada positiva inferior a 100 km y ponderación ELE_G_POND_ESC2 positiva. Agrupación por hogar con cinco bloques deterministas. Los bloques 1 y 2 ajustan dos regresiones ridge de duración por origen, destino, distancia entre centros de población y hora punta (7–9 y 17–19 inclusive). El bloque 0 se reserva para evaluación. Los bloques 3 y 4 ajustan una regresión logística de elección entre conductor (11–13) y TP (1–6) con la diferencia de tiempos estimados y las variables anteriores. Los tiempos de la alternativa no elegida son imputados. La geografía utiliza centros ponderados posteriores a la encuesta. La separación de hogares comprueba generalización dentro de 2018, no transferencia a 2025.

MAE de cuota en puntos porcentuales ponderado por viajes expandidos en pares con al menos diez registros de prueba de conductor o TP. La referencia es una cuota única del conjunto de ajuste. Los errores de minutos y WAPE de tiempo se ponderan también con el elevador. El ajuste conserva la suma conductor + TP del escenario inicial y modifica su reparto y los tiempos de referencia. Los tiempos de TP son comunes a sus submodos. La nueva línea sigue siendo hipotética. No se ha estimado la elasticidad causal ni se dispone de error de captación. El fin de semana extrapola la encuesta laborable.

### Tráfico por estación

Ayuntamiento de Madrid, aforos permanentes, marzo de 2025, HOR9 de la primera mitad del día, suma de los dos sentidos en cada estación. Se usan vías con coincidencia literal en rutas OSM, series completas y positivas. Se pondera cada flujo de telefonía por su cuota de conductor EDM y la fracción de rutas que usa la vía. Para cada estación se escala esa serie por el cociente de sumas observadas y simuladas del 18–20. Contraste temporal 21–24 con la telefonía de cada día y aforos reservados. La referencia repite la media del 18–20. WAPE = suma de diferencias absolutas dividida por suma observada, en porcentaje. Es una reconstrucción contemporánea con días reservados, no un pronóstico. Dos estaciones de la misma vía comparten señal. No hay identificación de ramal ni de efectos de una apertura. Faltan geometrías históricas completas y aforos con control antes/después para estimar tráfico retirado.

### Horario histórico

GTFS de CRTM, feed_version 20230331, copia de Mobility Database fijada por generación y huella. Solo 159 y E5. Se usan calendar, calendar_dates, trips, stop_times, stops y shapes. Las horas de salida se leen literalmente de stop_times, sin corregir la hora por el texto de un identificador. Algunas etiquetas de trip_id difieren dos horas del dato horario. No certificar la hora de paso sin cotejar con un horario oficial adicional. No se extrapola el archivo a aperturas posteriores. Sin observaciones AVL no se puede medir puntualidad.

Pruebas adicionales con python -m unittest scripts.test_contraste. Cada estudio distingue las cifras observadas de las modeladas. Una falta de validación no equivale a error cero.

### SE833 y aforos próximos a Las Tablas

Abrir `?estudio=movilidad&modo=od&contraste=se833` o consultar es.movilidad.contraste con solo evento igual a SE833. [Aviso de inicio de EMT](https://www.emtmadrid.es/getattachment/ffc586ea-8ee3-41f5-b9dd-485aa967cef1/20241016-SE-Plaza-Castilla-Las-Tablas.aspx). Para reproducir, descargar las dos fuentes municipales indicadas en historico/espacial/evento833.json en 16.zip y loc.csv y guardar las URL respectivamente en 16.url y loc.url. Comparar SHA-256 y ejecutar scripts/espacial/evento.py desde el directorio de insumos.

Para los días lunes a viernes de 2–15 y 16–29 de octubre de 2024 se promedian las cuatro intensidades urbanas con marca de las 08:00, 08:15, 08:30 y 08:45. Solo se usan series completas con error N y medias positivas. Distancia aproximada a paradas del GTFS de referencia posterior, sin garantizar que todo el trazado coincida con el de 2024. Para cada punto hasta 250 m se eligen diez controles de 1,5 a 5 km por distancia cuadrática entre logaritmos de intensidades diarias en la ventana previa. Se multiplica la media de partida por la mediana de cocientes posterior/previo de los controles. La diferencia respecto a esa referencia se expresa en veh/h y en porcentaje. En la prueba placebo se vuelven a elegir controles con solo los cinco primeros días y se compara con los cinco siguientes, ambos previos a la apertura.

Medianas entre puntos con posible dependencia espacial y reutilización de controles. El placebo describe fluctuación previa y no proporciona un intervalo de confianza. La fecha es real, el contraste es observacional. No valida captación ni asignación causal por tramo y no se suman los puntos.

## Disponibilidad de vehículo y elección modal

Abrir `?estudio=movilidad&modo=eleccion` o consultar es.movilidad.eleccion con zona total o 7901–7921. Powered by CRTM · [EDM 2018](https://datos.comunidad.madrid/dataset/resultados-edm2018). Para regenerar usar scripts/espacial/eleccion.py con el mismo entorno del contraste y los archivos edm.zip (libro Excel) y zt.json de fuentes-contraste.json en el directorio de trabajo. No publicar los microdatos.

Viajes laborables entre distritos distintos de Madrid capital por origen. VVEHICULO indica si se dispone de vehículo particular para ese viaje. Códigos 1 y 2, sin imputar ausencias. No mide propiedad ni evolución tras una compra. TP por modo prioritario 1–6, coche conductor 11–13, trabajo y gestión laboral por motivo prioritario 2–3. Se mantiene el resto de modos en el denominador. No se restringe la duración como en el ajuste de tiempos. Motivos declarados VNOPRIVADO entre usuarios de TP con vehículo y VNOPUBLICO entre conductores con vehículo. Se ponderan las respuestas válidas con ELE_G_POND_ESC2. No publicar categorías con menos de diez observaciones. Coexistencia de modos en el día por hogar e individuo dentro de la submuestra de viajes con disponibilidad, sin expandir personas. No interpreta falta de combinación en un solo día como fidelidad a largo plazo.

Para la cuota p de TP el margen orientativo en puntos es 196 por la raíz de la suma de (TP ponderado del hogar menos p por el peso del hogar) al cuadrado, corregida por H/(H−1), dividida por el peso total fuera de la raíz. H es el número de hogares. No hay ajuste por estratos, corrección por población finita ni inferencia causal. No es el error de adopción futura.

Por cada 1.000 viajes con vehículo disponible, el grupo sensible al aparcamiento se aproxima mediante la cuota TP multiplicada por la proporción que lo cita entre los que respondieron. Se aplica a este grupo la tasa de cambio elegida y a los conductores la tasa de sustitución. Los viajes autónomos ocupados son la suma de ambos flujos dividida por la ocupación. Se añaden los movimientos en vacío por cada cien ocupados y se descuentan los coches sustituidos. Sin kilómetros, viajes inducidos, congestión ni cambios en la oferta de TP. Los supuestos iniciales son ilustrativos. No hay error predictivo medido.
