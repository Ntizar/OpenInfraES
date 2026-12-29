# Sureste de Madrid · corte de diciembre de 2026

Cribado de diez secciones, no un estudio de capacidad calibrado. No autoriza decisiones constructivas. Indicadores derivados en historico/sureste.json con huellas. Datos de red © OpenStreetMap contributors ODbL 1.0, rutas y restricciones derivadas bajo ODbL. [Licencia](https://www.openstreetmap.org/copyright). Los ficheros originales tienen las licencias de sus respectivos titulares.

## Regeneración desde la raíz

Python 3.12 con osmium, scipy, numpy, pyshp, shapely, pyproj y openpyxl. En una copia de trabajo aislada, preparar los insumos citados en fuentes.txt y ejecutar por orden los scripts de esta carpeta net.py, aggregate.py, em.py, model.py y publicar.py. Solo se publica el agregado final. No sobreescribir la edición anterior sin contrastar cambios de fuentes, líneas, secciones y cobertura. Los enlaces dinámicos cambian. Conservar instantáneas de entrada para reproducir los hashes.

- MITMA datos explotados. Distritos 2807918 y 2807919, 18, 19 y 20 de marzo de 2025. Media de los tres días de telefonía, todos los modos. Se agrupa por hora y destino y se excluye el propio distrito de las salidas. Se asignan pares con media de al menos diez viajes a las 08 h en el ámbito metropolitano del grafo. El denominador es el total de viajes diarios con origen en el distrito, internos incluidos. Sin reescalar ausencias. Centroides geométricos o punto representativo si el centro cae fuera. No son domicilios.
- Supuestos del estudio residencial anterior. Viviendas 14000, 14276, 19000, 22000 y 51656. Padrón publicado del Ayuntamiento de Madrid CC BY 4.0, hogares de 2025, enero de 2026. Ocupación distrital 2,7 y 2,6 en Valdecarros. Solo se descuentan 24945 residentes de El Cañaveral. Los otros saldos pueden estar sobreestimados. 2,7 viajes por persona, cuota coche 46 %, ocupación 1,25. Se aplica a cada saldo la fracción de viajes a cada destino a las 08 h. No se restan traslados desde otros barrios ni se modelan otros usos.
- Red Geofabrik Madrid 26.12.2026. Grafo vial dirigido, vías principales y locales, sentidos únicos y restricciones simples de nodo. Costes fijos por categoría, cuatro segundos al cambiar de vía OSM. Tres conexiones cercanas distintas por ámbito, no accesos definitivos. Asignación por camino de coste mínimo, sin colas, nuevas vías ni realimentación. Salidas simuladas de autopista a ramal, sin conteos observados. No cubre todas las prohibiciones condicionales ni las restricciones mediante vías. Muestra cartográfica de destinos de más de 3,5 % de las salidas del primer acceso. No sumar pasos consecutivos.
- Las IMD son de la DGC estatal y de la Comunidad de Madrid. Cada estación se vincula a los dos segmentos de sentidos opuestos más próximos con la misma referencia vial. Verificar calzadas, colectoras y obras. Carriles OSM en cada sentido. La configuración de catálogo se muestra separada cuando difiere.
- Índice por sentido = (IMD 2024 × 0,07 / carriles totales + incremento horario del sentido / carriles del sentido) / 1800. Se publica el mayor de ambos. Incremento central medio de las tres conexiones. Envolvente al 100 % con 6–8,5 % de concentración horaria, 2000–1600 veh/h/carril, 34–58 % coche, 1,35–1,18 personas/coche y mínimo o máximo por origen y sentido. No son aforos de punta ni intervalos probabilísticos. El índice no mide demora.
- EMT Madrid, demanda por línea y franja, 13 líneas seleccionadas. La E5 corresponde al identificador 405 en GTFS. Renfe CC BY 4.0 subidos y bajados por estación y franja en 2018. Powered by CRTM · datos explotados provisionales de Metro de toda la red. Estas referencias no equivalen a validaciones por estación de Metro y no se usan como aforos viarios.

## Escenario personalizado

Abrir `?estudio=movilidad&modo=simular` o invocar `es.movilidad.simular`
con `{"berrocales":10000,"anio":2030,"coche":46,"tp":30}`.
Son hipótesis de viviendas adicionales ocupadas. Al especificar cualquier
desarrollo, los omitidos valen cero. El año solo afecta al crecimiento compuesto
de la IMD desde 2024. Fijar comparación conserva la primera corrida en el CSV.

Se multiplican viviendas, tamaño de hogar y viajes por persona. La fracción
externa de 08 a 09 h se toma del distrito de referencia. Se reescala por
desarrollo la asignación fija a secciones según coches diarios relativos al
escenario completo. Se conserva el reparto por sentido agregado. El fondo se
reparte uniformemente por carril. El índice es la relación demanda/capacidad
del sentido más exigido. No modela colas, cambios de ruta ni tráfico inducido.
El contraste 2024 aplica un año de crecimiento a 2023. El bus descuenta plazas
útiles libres y P+R descuenta plazas disponibles al inicio, sin rotación.
El acceso en coche al P+R no forma parte de la asignación.

Con `{"zona":"7906","viviendas":1000}` se calcula solo demanda. Fuera
de Vicálvaro y Villa de Vallecas se utilizan pares externos publicados EDM
2018 con cobertura parcial. Si faltan todos, la demanda horaria queda nula.
Pruebas con `python -m unittest scripts.test_escenarios_movilidad`.

## Contrastes de oferta y demanda

El escenario personalizado conserva el índice con carriles OSM para comparar
con ediciones previas. Si el catálogo difiere se ensayan ambos órdenes de sus
carriles por sentido. El color morado indica que el rango cruza el umbral 1.
Si falta el catálogo no se puede contrastar la geometría. El MAPE histórico
compara la IMD del año anterior con la observada en diez secciones, con el
mismo peso por sección. No mide la incertidumbre de la proyección.

En es.movilidad.simular, el ejemplo
`{"berrocales":10000,"dia_perfil":18,"traslados":20,"servicios":3}`
permite inspeccionar tres cálculos separados.

- El 20 % de traslados internos se descuenta solo en habitantes netos
  regionales. Se desconocen los recorridos sustituidos.
- Las tres expediciones de refuerzo por hora aportan 195 plazas con los
  valores iniciales. Se suman a las plazas libres antes de calcular el déficit.
- El perfil de 24 horas compara los viajes de telefonía del día elegido
  (18–24 de marzo de 2025) con la oferta directa base de EMT de diciembre
  de 2026 a diciembre de 2027, sin excepciones. En cada hora se consideran
  hasta veinte distritos de destino por origen. Los valores ausentes se
  excluyen del numerador y denominador. Una relación sin bus directo puede
  disponer de Metro, tren, otras líneas o transbordos. El día del perfil
  no modifica los coeficientes del escenario de viviendas.

Regenerar las afiliaciones con `python -m scripts.empleo_cam`. El fichero
historico/empleo-cam.json conserva enlaces y huellas de ambas descargas
del Instituto de Estadística de la Comunidad de Madrid (CC BY). Cada año
2021–2025 empareja el centro de trabajo a 31 de diciembre con la residencia
a 1 de enero siguiente. La suma de los seis regímenes está redondeada en
origen. No se asigna empleo municipal a distritos ni zonas agrupadas.
