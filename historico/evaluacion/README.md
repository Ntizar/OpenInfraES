# OpenInfraES · Evaluación ferroviaria peninsular

Estudio de cribado. Cada fila es una intervención independiente. No sumar escenarios ni inferir viajeros de Renfe. Ejecutar desde historico/evaluacion en un clon con los tres GeoJSON del atlas. Requiere Node, Python 3.11+, curl, g++ y espacio para el PBF. No se envían orígenes a un servidor de rutas.

```bash
python -m pip install -r requirements.txt
node puntos.cjs
python demanda.py 20250318
curl -fL https://download.geofabrik.de/europe/spain/spain-261227.osm.pbf -o es.osm.pbf
python red.py es.osm.pbf
g++ -std=c++17 -O3 red.cpp -o red
./red
python evaluar.py
python verificar.py
```

Para otros cortes, sustituir el PBF por un extracto nacional y verificar la correspondencia de zonas del día. Fuente viaria © OpenStreetMap contributors, ODbL 1.0, Geofabrik. MD5 del PBF del 27/12/2026 e54d6158ce4cfa0c3637f347f4c4301c. Origen-destino y zonificación del Ministerio de Transportes, movilidad-opendata.mitma.es. SHA256 de la matriz 4a31ffb61f3ca11b70a8a22d4f2a9a6010ce2c7e27361df5d03be1631fc6630e. Perfil municipal 2023 y NAP Renfe y Cercanías de OpenInfraES.

## Interpretación

- red.py filtra vías interurbanas y aplica velocidades por clase, máximos numéricos, accesos y sentidos. red.cpp usa Dijkstra dirigido desde cada punto hasta dos paradas y candidatos que mejoran la primera. Red principal conexa débil. Conectores lineales a 25 km/h. No modela giros, obras, tráfico, servicios pasantes ni viabilidad del trazado ferroviario. Una apertura asigna cero minutos al origen anfitrión.
- accesos.csv contiene estimaciones de todos los modos. Zona agrupada repartida por población. Se elige la zona con más secciones en caso de duplicidad. Q es la fracción supuesta de salidas interzonales que usaría el servicio, sin acreditar compatibilidad con el destino. Se excluye externo. punta corresponde a 08–09 h. Entrada configurable en params.json.
- La flota se optimiza por origen hacia su estación existente. Se minimiza coste anual equivalente, sin compartir vehículos entre municipios. Se prueban eléctricos y diésel con 12 salidas por sentido, el mismo tiempo en ambos sentidos, y reserva de plazas. Ciclo en horas enteras. Flota en orden nombre, plazas, compra, fijo anual, kWh/km y coste variable sin energía eléctrica. El último tipo es el bus de referencia con combustible incluido. Redondeo al hectómetro. Se asumen reposiciones cada 10 años y 30 años de análisis. El VAN_vs_bus suma coste y carbono evitados. No usar como presupuesto comercial ni plan de turnos.
- aperturas.csv y cierres.csv contienen los cambios de acceso. res es exposición, cruce el salto de umbral y diez el cambio de al menos diez minutos. Valores positivos de horas y tCO2 indican ahorro. CO2_neto_30 incluye la obra hipotética. No incluye fabricación de vehículos ni cambios de operación ferroviaria. VAN y TIR_pct son socioeconómicos parciales. Si no hay flujo anual positivo no se informa TIR. El equilibrio se expresa en porcentaje. Se enmascara la valoración sin afectados, con carencias de OD o con conexión del candidato superior a 3 km. Se excluyen del agregado orígenes con enlace superior a 3 km o paradas de acceso fuera de tolerancia. Los ceros no justifican cierres.
- Para reproducir con los intermedios del paquete basta ejecutar evaluar.py y verificar.py. routes.txt recoge para cada origen los índices de primera parada (0), segunda (1) y posibles aperturas (2), minutos y kilómetros. snap.txt recoge las distancias de enlace en km en el orden de ms.json, primero municipios y después estaciones. Datos de red derivados de OSM bajo ODbL, https://www.openstreetmap.org/copyright.

Ejecutar python sensibilidad.py después de evaluar.py para comparar captaciones de 0,25 %, 1 % y 3 %. Los sufijos pb expresan puntos básicos. El campo evaluado indica si existe base suficiente para el VAN parcial. Los cálculos de transporte no contemplan horarios ni la operación real de una concesión.
