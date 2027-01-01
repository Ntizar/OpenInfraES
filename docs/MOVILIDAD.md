# Movilidad y evaluación de escenarios

[Volver a OpenInfraES](../README.md)

## Estudios de movilidad

[Estudiar una zona de Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/?estudio=movilidad) · En móvil abre **Más → Movilidad**. Selecciona una de las 84 zonas y cambia de indicador. El CSV incluye los destinos publicados, modos prioritarios con 10 o más casos por zona y modo, y población cuando hay correspondencia municipal o distrital.

[Capacidad del sureste de Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/?estudio=movilidad&modo=sureste) · Diez secciones con IMD 2018–2024 y escenarios de 08 a 09 h, rutas de muestra, demanda de transporte y CSV. `es.movilidad.sureste` ofrece capacidad, telefonia, giros, emt, renfe y metro. [Método y límites](../scripts/sureste/README.md).

La ficha y el CSV incluyen padrón anual por barrio (2018–2026), [hogares de 2025](https://datos.madrid.es/dataset/300438-0-hogares-tamano) por distrito y tamaño (1, 2, 3, 4 y 5 o más personas, Ayuntamiento de Madrid, CC BY 4.0). La opción de usar la media distrital permite comparar con el supuesto inicial de 2,6 personas por hogar. La media no atribuye a un barrio la composición del distrito.

La EDM 2018 aporta viajes en coche (modos 11–16) y como conductor (11–13). `es.movilidad.zona` devuelve `barrios`, `hogares_2025`, `coche_2018` y `destinos_conductor_2018`. Externos son viajes a otra zona regional identificada. Se omiten estimaciones con menos de diez observaciones, incluidos los pares OD. El desglose es parcial y no asigna vehículos a carreteras.

- **Madrid capital**. [Ayuntamiento de Madrid, CC BY 4.0](https://datos.madrid.es/dataset/300557-0-poblacion-distrito-barrio). Suma de 131 barrios en 21 distritos a 1 de enero de 2018 a 2026. Se usan los códigos distritales de cada año, sin corregir posibles cambios de límites.
- **Simular nuevas viviendas**. Viviendas ocupadas × personas por hogar × viajes por persona. Cuota de transporte público editable, inicializada con los viajes por origen de 2018. El desglose aplica el peso de cada modo sobre todo el transporte público, sin redistribuir casos omitidos. Es una hipótesis de generación bruta, sin descontar traslados de residentes, sin asignación a la red ni validaciones. MCP `es.movilidad.zona` admite `{"zona":"7906","viviendas":1000,"ocupacion":2.6,"tasa":2.7}`. Verificar con `python -m scripts.test_movilidad_zona`.

- **EDM 2018**. De 222.744 registros de viaje, 221.653 tienen origen en la zonificación regional. Se aplica el factor de expansión por viaje. Se incluyen 1.843 relaciones entre zonas distintas con al menos diez registros por par. Los destinos fuera de la región quedan fuera del listado.
- **ESM 2024**. El saldo es la diferencia entre viajes atraídos y generados. La generación por domicilio y el origen físico de la EDM son conceptos distintos. No calculamos una variación entre ellos.
- **Contexto 2018–2024**. Población del INE en 50 zonas municipales. Los aforos se consultan por separado.
- **[Tráfico por vía](https://openinfraes-ntizar-ntizar.apps.nan.builders/?estudio=movilidad&modo=vias)**. Filtra por red, año, vía y sección. DGC estatal por estación de catálogo con posición publicada y CAM por tramo o estación (2018–2024). Las estaciones estatales sin ubicación siguen disponibles en el MCP. La serie histórica más larga continúa en Aforos. Cada registro conserva su propio ámbito y no se suman secciones ni se promedian vías por territorio.
- **Calles de Madrid**. [Ayuntamiento de Madrid, CC BY 4.0](https://datos.madrid.es/dataset/300233-0-aforo-trafico-permanentes). 24 ficheros mensuales de 2024–2025 y localizaciones por sentido. Media de los totales diarios con 24 lecturas y actividad en ambas mitades del día. Se excluyen sentidos sin orientación publicada y días incompletos. No es IMD oficial. Perfil horario 1–24 según FDIA y FSEN. Regeneración con `python scripts/aforos_urbanos.py /tmp/cache-aforos` sobre caché vacía. Huellas en `historico/aforos-urbanos.json`.
- **MCP**. `es.aforos.via` acepta `{"via":"M-45","anio":2024,"pagina":1}` o una calle como San Cipriano. 15 filas por página. Sustituye la antigua salida viaria de `es.movilidad.zona`.

Las fuentes y sus huellas están en [el agregado](../historico/movilidad-madrid.json). Powered by CRTM · datos explotados. Para regenerarlo desde la raíz, ejecuta `python scripts/estudios_movilidad.py` con `openpyxl` y `shapely`. Cada una de las 1.259 zonas de origen debe quedar cubierta al menos al 95 % por la zona asignada. Para ampliar a otro territorio se necesita su geometría, una correspondencia comprobada y series con unidades y períodos documentados.

## ¿Qué zonas de Madrid atraen más viajes de los que generan?

[![Saldo diario de viajes en las 84 zonas de transporte de Madrid según la ESM 2024 del CRTM](../docs/img/madrid-esm24.png)](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=9&lat=40.49&lng=-3.68&c=crtm-esm24)

En **Transporte → Encuestas de movilidad**, el azul indica que llegan más viajes de los que se generan, el naranja indica lo contrario y el amarillo agrupa los saldos cercanos a cero. Selecciona una zona para consultar los valores. Por ejemplo, **Tetuán** genera 339.493 viajes diarios y atrae 461.765. Su saldo es de **+122.272 viajes al día**.

La ESM 2024 del CRTM reúne 7.143 encuestas válidas. Puedes alternar entre viajes generados, atraídos, saldo, cociente G/A, entrevistas válidas, error muestral y realización del trabajo de campo. Son estimaciones para todos los modos. Para estimar la demanda de una línea hacen falta también los flujos entre orígenes y destinos.

[Powered by CRTM](https://www.crtm.es/) · [Resultados, tabla 29](https://crtm.es/media/b3djxhie/memoria-de-los-resultados-esm24.pdf#page=51) · [Datos y procedencia](../datos/crtm-esm24_recibo.json) · [GeoJSON](../datos/crtm-esm24.geojson)

### Aforos históricos de la DGC

La serie de intensidad media diaria por estación (1973–2024) vive en `historico/`: 89.252 filas de
3.539 estaciones con la edición que publica cada año, la página del PDF oficial y su URL. En el
visor, botón **Aforos** o grupo **Transporte**: selector de año, comparador de estaciones y periodo,
gráfico, mapa del año, exportación CSV/GeoJSON y enlace a la fuente. La cobertura es desigual y se
declara año a año —1973 tiene 1 estación, 2018 tiene 3.369—; una muestra parcial nunca se presenta
como red nacional. [Cómo se construye, fuentes y reglas](../historico/README.md).

## Del dato al escenario

[Simular viviendas](https://openinfraes-ntizar-ntizar.apps.nan.builders/?estudio=movilidad&modo=simular) · [Código y parámetros](../scripts/escenarios_movilidad.py) · [Datos del sureste](../historico/sureste.json)

**¿Bastan tres expediciones más de autobús si se ocupan 10.000 viviendas en Los Berrocales?**

1. Fija una referencia sin nuevas viviendas. En MCP usa `{"cerros":0}`. Al indicar un desarrollo, los omitidos valen cero. Sin indicar ninguno se usan 10.000 viviendas en Los Berrocales.
2. Mantén el año y el tráfico de fondo. Introduce 10.000 viviendas en Los Berrocales, un 20 % de traslados internos y tres expediciones adicionales.
3. Compara los saldos y revisa los tramos sensibles al número de carriles. Exporta el CSV junto con los parámetros y la revisión de las fuentes.
4. Repite cambiando una sola hipótesis, por ejemplo las plazas libres disponibles.

Para reproducir el segundo paso desde la raíz del repositorio con Python 3.12 y los agregados históricos, ejecuta

```python
from scripts.escenarios_movilidad import simulate

p = dict(berrocales=10000, traslados=20, servicios=3, anio=2030, dia_perfil=18)
r = simulate(p)
print(r["parametros"])
print(r["totales"])
print(r["mape_persistencia_pct"])
```

### 1. De viviendas a viajes

Convierte los porcentajes a fracciones antes de multiplicar. `ceil` redondea hacia arriba a unidades completas. Conserva la precisión hasta presentar el resultado.

| Magnitud | Operación | Resultado |
|---|---|---:|
| Residentes locales H | viviendas ocupadas × personas por hogar | 10.000 × 2,7 = 27.000 |
| Aumento regional neto | H × (1 − fracción trasladada dentro de la región) | 21.600 personas |
| Viajes diarios D | H × viajes diarios por persona | 27.000 × 2,7 = 72.900 |
| Salidas externas E de 08 a 09 h | D × salidas externas de esa hora / viajes diarios de origen | 4.235,27 viajes/h |
| Vehículos | E × cuota de coche / personas por coche | 4.235,27 × 0,46 / 1,25 ≈ 1.558,58 veh/h |
| Viajes en transporte público P | E × 0,30 | 1.270,58 viajes/h |
| Otros modos | E × (1 − 0,46 − 0,30) | 1.016,47 viajes/h |

Los traslados reducen el crecimiento regional. El nuevo barrio sigue generando viajes y el cálculo no descuenta tráfico del barrio de procedencia. En `es.movilidad.simular`, `hogar` mide personas por vivienda y `ocupacion` personas por coche. En `es.movilidad.zona`, `ocupacion` mide personas por vivienda.

**Distribución por destino.** Para cada origen i y destino j, `viajes_ij = D_i × flujo_ij de 08 a 09 / total diario_i`. El denominador incluye viajes internos. Se suman los orígenes para cada destino. La diferencia positiva entre E y la suma publicada queda sin asignar. El Cañaveral, Los Cerros, Los Ahijones y Los Berrocales usan Vicálvaro (7919). Valdecarros usa Villa de Vallecas (7918). El perfil procede de la telefonía del MITMA del 18 al 20 de marzo de 2025.

Con `zona` y `viviendas` se puede estudiar otra zona ZT84 sin asignación viaria. Fuera de esos dos distritos se usan pares publicados de la EDM 2018. Sin pares horarios suficientes el dato queda desconocido.

### 2. De viajeros a plazas

| Indicador | Fórmula | Ejemplo de 08 a 09 h |
|---|---|---:|
| Demanda de bus B | P × fracción de TP en bus | 1.270,58 × 0,50 = 635,29 |
| Oferta aprovechable S | libres + servicios × plazas útiles | 0 + 3 × 65 = 195 |
| Saldo de plazas | S − B | −440,29 |
| Expediciones pendientes | ceil(max(0, B − S) / plazas útiles) | 7 |
| Aparcamiento disuasorio P+R | ceil(P × fracción que llega en coche / ocupación) | ceil(1.270,58 × 0,10 / 1,25) = 102 |
| Déficit de aparcamiento | max(0, plazas P+R necesarias − libres al inicio) | 102 plazas |

**Harían falta diez expediciones en total, siete más de las propuestas** si todas las plazas se pueden aprovechar en los mismos destinos y horarios. Para convertirlas en vehículos hacen falta tiempos de ciclo. El P+R es una necesidad de esa punta sin rotación. Sus usuarios ya forman parte del TP.

### 3. De vehículos a presión sobre la carretera

La intensidad media diaria (IMD) se expresa en vehículos/día. Para cada una de las diez secciones se aplican estos pasos.

1. Proyectar el fondo con `I = IMD_2024 × (1 + crecimiento/100)^(año − 2024)`. El año solo modifica el fondo. Con crecimiento cero, elegir 2030 conserva la IMD de 2024.
2. Reescalar las rutas precalculadas con `w_i = (D_i × cuota_coche / ocupación) / (habitantes_base_i × 2,7 × 0,46 / 1,25)`. El incremento horario es `X = Σ(porZona_i × w_i)`. No se vuelve a aplicar el porcentaje de punta a X.
3. Repartir X entre sentidos j según `s_j = hora_j / Σ hora` de la mezcla original. Con L carriles totales, L_j por sentido y capacidad C de 1.800 veh/h/carril, el fondo relativo es `F = I × 0,07 / (L × C)`. Sustituye 0,07 por la fracción de punta elegida.
4. Calcular `Δ = máximo_j(X × s_j / (L_j × C))` e `índice = F + Δ`. El exceso horario es `max(0, máximo_j(X × s_j − (1 − F) × L_j × C))`. Si F < 1 y Δ > 0, la cuota de coche límite en porcentaje es `min(100, max(0, (1 − F) × coche_pct / Δ))`. En otro caso se deja sin valor.
5. Contrastar los carriles de OpenStreetMap con el catálogo cuando difieren. Se ensayan los dos órdenes del catálogo al desconocer la correspondencia de sentidos. El morado indica `mínimo < 1 ≤ máximo`. Sin catálogo falta contraste independiente.

**Ejemplo de control.** En la M-40, PK 15, incluso sin viviendas nuevas, 169.060 × 0,07 / (7 × 1.800) ≈ 0,9392. Con seis carriles resulta 1,0958. Antes de atribuir la superación a la urbanización hay que verificar las calzadas y el aforo.

El [estudio de referencia](../scripts/sureste/README.md) asigna caminos de coste mínimo con tres accesos por ámbito y cuatro segundos por cambio de vía OSM. La estimación central promedia accesos. La envolvente combina extremos de acceso, punta del 6 al 8,5 %, capacidad de 1.600 a 2.000, coche del 34 al 58 % y ocupación de 1,18 a 1,35. Esta sensibilidad es distinta del contraste de carriles. El índice mide presión teórica. Quedan fuera colas, desvíos por congestión y obras futuras. Un vehículo puede pasar por varios tramos.

### 4. Qué error se puede medir

- **Crecimiento supuesto.** El error firmado de 2024 es `100 × (IMD_2023 × (1 + crecimiento/100) / IMD_2024 − 1)`. Positivo significa sobreestimación.
- **Persistencia.** Para cada año y sección con ambos valores distintos de cero, calcula `100 × abs(IMD_anterior / IMD_actual − 1)`. El MAPE es la media simple de esos errores absolutos. Para 2019–2024 se obtiene, por orden, 2,45 %, 37,20 %, 20,08 %, 5,30 %, 2,20 % y 2,85 %.
- **Predicción.** Esos errores evalúan repetir el año anterior. El error de captación de una línea futura sigue sin medirse. Para estimarlo, reserva periodos ajenos al ajuste y contrasta viajeros, aforos por sentido y ocupación por tramo con la misma franja y cobertura. Publica el tamaño de muestra y los casos excluidos.

## Origen, destino y oferta

**Encuestas.** En la EDM, los viajes estimados son la suma de factores de expansión de los registros seleccionados. La cuota de un modo es su suma dividida por la suma de todos los modos del mismo origen. En la ESM, `saldo = atraídos − generados` y `G/A = generados / atraídos` cuando el denominador es positivo. La encuesta aporta su propio error muestral.

**Matriz.** [es.movilidad.od](../scripts/od_analisis.py) trabaja con 21 × 21 pares dirigidos, 420 al excluir la diagonal. Para cada hora se promedian los días del perfil con cobertura completa. La telefonía describe todos los modos. «Sin EMT» suma viajes entre distritos sin expedición directa de referencia esa hora. El calendario base aplica LA + LJ de lunes a jueves, LA + VV el viernes, SA el sábado y FE el domingo, sin excepciones. El horario de diciembre de 2026 a diciembre de 2027 se cruza con viajes de marzo de 2025.

Desde Vicálvaro a las 08 h del martes 18 se observan 11.672 salidas externas y 3.955 sin EMT directa. El domingo 23 son 2.717 y 470. Revisa cuántos de los 20 destinos tienen datos. Puede haber transbordos, Metro o Cercanías. Cambiar `dia_perfil` modifica la descripción horaria, mientras la proyección residencial mantiene su perfil de tres días.

**Empleo.** El [agregado municipal](../historico/empleo-cam.json) compara afiliaciones por centro de trabajo a 31 de diciembre con residencia a 1 de enero siguiente. La primera magnitud suma seis regímenes redondeados. Su diferencia no permite identificar desplazamientos ni repartir empleo entre barrios.

### Línea con varias paradas

[es.movilidad.linea](../scripts/linea_od.py) acepta de dos a ocho distritos ordenados en un sentido. Prueba `{"paradas":["7919","7903","7901"],"hora":8,"frecuencia":10,"plazas":70}`. La frecuencia introducida es el intervalo I en minutos.

1. Para cada par i → j, toma Q viajes/h. La cuota conductora d se obtiene de conductores/total del par EDM, o del ajuste logístico si falta. La cuota de TP es `t = (1 − d) × TP_origen / (viajes_origen − conductores_origen)`. La fracción elegible es `s = d + t`.
2. Con n paradas, `f = (j − i)/(n − 1)` aproxima el recorrido. Los minutos actuales son `actual × f` y los nuevos `acceso + bordo × f + I/2`. La espera media presupone llegadas uniformes.
3. Calcula `peso = t × exp(β × (minutos_actuales − minutos_nuevos))` y `solicitudes = Q × cobertura/100 × s × peso/(s + peso)`. Se ensayan β/2, β y 1,5β, con β inicial de 0,04 por minuto.
4. Suma las solicitudes de cada par en cada tramo que recorre. La capacidad horaria es `60 × plazas / I`, aquí 420 plazas por sentido. Multiplica las solicitudes del par por `min(1, capacidad / máxima carga solicitada en su recorrido)` si la carga es positiva.
5. De los viajes servidos, `servidos × d/s` proceden de conductores y el resto de TP. En cada vía se suman los conductores captados por par multiplicados por el peso de ruta. Sumar vías duplicaría recorridos.

### Laboratorio de corredores

[es.movilidad.laboratorio](../scripts/laboratorio.py) compara ambos sentidos. Usa la misma base modal y evalúa intervalos de 5, 10, 15, 20 o 30 minutos, o el indicado por el usuario.

- **Distancia.** Con diferencias de coordenadas en grados, `km = max(0,5, 1,3 × √((84,8 × Δlon)² + (111,05 × Δlat)²))`. Es una aproximación entre centros.
- **Modos.** Divide el TP proporcionalmente a los pesos √expediciones EMT, 3 si hay Metro, 2 si hay Cercanías y 1 para otro TP. Del resto ajeno a conductor y TP, la fracción a pie es `exp(−km/1,6)`, la ciclista `0,12 × exp(−km/8)` y el saldo queda en otros.
- **Tiempos en minutos.** Para EMT usa `60 × km/16 + 10 + min(30, 30/max(1, expediciones))`. Para Metro, Cercanías, otro TP y conductor usa respectivamente `60 × km/v + fijo` con parejas (32, 15), (40, 21), (17, 23) y (25, 9). Con `calibrar` usa tiempos EDM y reparte s entre conductor y TP como `s × probabilidad condicional` y su complemento dentro de s. Las horas punta son 7, 8, 9, 17, 18 y 19.
- **Nueva línea.** `bordo = 60 × km/20`, `tiempo nuevo = bordo + 10 + I/2` y `flota = ceil((2 × bordo + 10)/I)`. Se descartan opciones que superan la flota admisible.
- **Captación por modo motorizado.** `viajes_m × cobertura/100 / (1 + exp(0,06 × (tiempo nuevo − tiempo_m)))`. Si se superan `70 × 60/I` plazas por hora y sentido, todas las captaciones de ese sentido se multiplican por capacidad/solicitudes. Se ordena por viajeros, conductores captados o viajeros por autobús.
- **Cadenas posibles.** Para A → B → C → A se promedia el mínimo diario de los tres flujos en h, h + 4 y h + 7. Es un límite compatible con los agregados. No identifica trayectorias individuales.

El [piloto espacial EMT](../historico/espacial.js) compara salidas y paradas con una estimación que incorpora población, telefonía redistribuida por edificios y acceso a pie. Usa celdas de 250 m, ambas direcciones y la franja 08–09 h del 18 al 20 de marzo de 2025. El selector de distancia cambia la cobertura mostrada. La demanda observada se publica por línea y hora.

## Flotas y costes

### Vehículo autónomo y cambio modal

[es.movilidad.eleccion](../scripts/eleccion.py) estudia 1.000 viajes con vehículo disponible. Convierte todas las cuotas a fracciones. La disponibilidad puede incluir coches ajenos.

1. `potencial = 1.000 × cuota_TP × fracción que evita el coche por aparcamiento`.
2. `A = potencial × fracción captada` y `B = 1.000 × cuota_conductor × fracción sustituida`.
3. `ocupados = (A + B)/ocupación`, `vacíos = ocupados × fracción en vacío` y `cambio de circulaciones = ocupados + vacíos − B`.
4. Con B positivo, la ocupación de equilibrio es `(A + B) × (1 + fracción en vacío)/B`. Por debajo de ese valor aumentan las circulaciones. El indicador cuenta viajes de vehículos, sin ponderarlos por distancia.

### Línea fija y flota mixta

En el [comparador](../historico/movilidad.js), K es la longitud de ida en km, v la velocidad en km/h, N los viajes diarios, p las plazas y J el intervalo máximo en minutos.

1. `ciclo = 120 × K/v + 6` minutos para ida, vuelta y regulación. La punta concentra la mitad de N en cuatro horas con un 75 % en el sentido dominante. El valle reparte la otra mitad en doce horas con un 50 % por sentido. En cada franja, `demanda = N × 0,5 × fracción dominante / horas`.
2. `flota = ceil(max(ciclo/J, demanda × ciclo/(60 × p × 0,85)))`. La compra es `ceil(1,15 × flota punta)`. El paso efectivo es ciclo/flota, la oferta es 60 × p/paso y la espera mostrada es (paso punta + paso valle)/4.
3. Suma por franja `120 × K × horas/paso` km y `horas × flota` horas de vehículo. Multiplica ambos totales por 330 días. La inversión inicial suma compra e infraestructura. La operación anual suma kilómetros × coste/km, horas × coste/h y gastos fijos.
4. Para un capital P y vida n años, `anualidad(P,n) = P × 0,04 / (1 − 1,04^(−n))`. El coste anual suma operación y anualidades de vehículos e infraestructura. Se usan 8 años para autónomos, 12 para bus y 30 para trenes, con 20 años de infraestructura vial y 50 ferroviaria. Divide por 330 × N para obtener €/viaje.

La [flota mixta](../scripts/flota_mixta.py) usa OR-Tools. Para cada peso horario w en porcentaje exige `ceil(N × w/100 × factor × ciclo/51)` plazas activas, con factor 0,75 si w ≥ 10 y 0,5 en otro caso. El 51 equivale a 60 × 0,85. La compra por tipo cubre al menos el 115 % del máximo activo. Se minimizan anualidades de compra y operación variable. Cada unidad activa en una franja horaria cuesta al año `330 × (120 × K/ciclo × coste_km + 42/supervisados)` euros. Los costes comunes se añaden al comparar resultados.

### Transporte rural y compra

El [modelo rural](../scripts/movilidad_rural.py) ofrece ejemplos de Sierra Norte y Valles Pasiegos. La demanda es hipotética.

1. Usa reservas introducidas o redondea población × tasa/1.000. Asigna el 60 % redondeado a la primera salida y el resto a la segunda.
2. Aproxima la distancia en km con `1,35 × 111,2 × √((Δlon × cos(latitud media))² + Δlat²)`. El tiempo es `ceil(60 × km/35)` más dos minutos al salir de cada parada intermedia. OR-Tools limita cada ruta a ocho plazas y 110 minutos. El objetivo suma metros y una penalización equivalente a 200.000 m por vehículo utilizado.
3. Los activos son el máximo de rutas simultáneas. Se añade un 15 % de reserva redondeado hacia arriba. Los kilómetros anuales son dos veces la suma de recorridos de ambas salidas por 300 días y los viajes anuales son 600 × reservas diarias.
4. La inversión es 40.000 € más 190.000 € por autónomo o 65.000 € por convencional. La operación anual suma 36.000 €, 4.500 € por unidad comprada, 0,43 o 0,32 €/km respectivamente y 2.400 horas por el coste horario. Este último es `42 × ceil(activos/5)` o `28 × activos`. Añade la anualidad a ocho años. La brecha a tarifa de 2 € es coste anual menos dos veces los viajes anuales.
5. Para comparar ofertas del mismo periodo, suma únicamente gasto evitable regular, escolar y a demanda. `techo = gasto evitable × (1 − ahorro objetivo/100) − transición`. `ahorro = gasto evitable − transición − oferta nueva`. Con base cero falta referencia para un porcentaje. Verifica equivalencia de cobertura, tiempos y requisitos del servicio antes de interpretar el ahorro.

### Otros estudios del visor

[Observatorio de eficiencia](../historico/evaluacion/observatorio.html) · [Atlas ferroviario](../historico/atlas-ferroviario.html) · [Abrir o cerrar una parada](../historico/acceso-ferroviario.html) · [Puerta a puerta](../historico/puerta-a-puerta.html)
