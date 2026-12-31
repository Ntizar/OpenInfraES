# OpenInfraES · Infraestructuras y territorio de España

Explora un municipio, compara redes de transporte y energía o consulta los datos desde un agente. El visor, el catálogo y el servidor MCP comparten identificadores para que puedas reproducir una consulta y comprobar su fuente.

[**Abrir el visor**](https://openinfraes-ntizar-ntizar.apps.nan.builders/) · [Movilidad de Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=9&lat=40.49&lng=-3.68&c=crtm-esm24) · [Catálogo](https://openinfraes-ntizar-ntizar.apps.nan.builders/catalogo.html) · [Mapas del ANE](https://openinfraes-ntizar-ntizar.apps.nan.builders/ane.html) · [Estado](https://openinfraes-ntizar-ntizar.apps.nan.builders/estado.html) · [Presentación](docs/PROYECTO.md) · [MCP](https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp)

## Empieza en 30 segundos

1. Abre el visor y busca «INE 28079», una provincia o un código postal. El mapa abre sin capas para limitar la descarga.
2. Activa una capa y pulsa sobre un objeto. Revisa la unidad, la fecha de referencia y el enlace al organismo. En móvil usa **Capas → Activas** para comparar o retirar capas.
3. Para analizar un cambio, abre **Más → Movilidad**. Guarda una referencia y compara con el escenario propuesto.

| Objetivo | Guía |
|---|---|
| Saber qué datos hay | [Inventario](#cómo-leer-el-inventario) · [Índice temático](#qué-hay-dentro) |
| Estimar el efecto de nuevas viviendas | [Ejemplo reproducible de Los Berrocales](#del-dato-al-escenario) |
| Evaluar una línea o un corredor | [Encuestas, telefonía y oferta](#origen-destino-y-oferta) |
| Dimensionar vehículos y calcular €/viaje | [Flotas y costes](#flotas-y-costes) |
| Consultar desde un agente | [Conexión MCP](#conexión-mcp) · [Herramientas](#cómo-lo-usa-un-agente) |
| Incorporar fuentes y diagnosticar errores | [Contrato del dato](#el-contrato-del-dato) · [Publicación](#publicar-y-desplegar) |

## Mapas para empezar

| Mapa | Qué muestra |
|---|---|
| [Autobuses en proyecto](https://openinfraes-ntizar-ntizar.apps.nan.builders/#c=corredores-bus) | 537 itinerarios en proyecto y 5 en anteproyecto. Filtra por anexo y ruta para consultar 7.155 referencias a paradas aproximadas. Pueden repetirse entre rutas. [Método y límites](docs/CORREDORES-BUS.md). |
| [Cubiertas solares de Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/#c=solar-28079-2026) | En Territorio elige Madrid. Desde zoom 15 aparecen 22.331 polígonos municipales de 2026. La fuente identifica 290 fotovoltaicos y 6 térmicos. Los 22.035 restantes carecen de tipo confirmado. [Fuente y descarga](territorio/CAPAS-LOCALES.md). |
| [Tráfico DGC](docs/TRAFICO-DGC.md) | En Tráfico puedes elegir estaciones y tramos de 2015 a 2021 y consultar vehículos diarios por tipo en la zona visible. Aforos mantiene la serie histórica por estación. |

## Cómo leer el inventario

[Inventario en producción](https://openinfraes-ntizar-ntizar.apps.nan.builders/status) · [Resumen de esta revisión](datos/status.json) · [Catálogo](datos/catalogo.json)

**Proyecto** cuenta por separado las entradas del visor en ejecución, las entradas del catálogo y los objetos declarados por fuente sin duplicar alias. Las entradas incluyen vistas externas y colecciones que no aportan geometrías al inventario. La barra del mapa cuenta solo las capas activas. La tabla temática suma los objetos de los ficheros de cada grupo y puede repetir datos compartidos entre grupos. La [auditoría histórica](docs/AUDITORIA-VISOR.md) corresponde al 27 de diciembre de 2026.

[Inventario por capa](docs/auditoria-visor.csv) · [Guía del visor](docs/VISOR-USO.md) · [Copia estática](https://ntizar.github.io/OpenInfraES/)

**Estas cifras no se escriben a mano**: `scripts/cifras.py` las cuenta de los ficheros en cada refresco.

| Indicador | Valor |
|---|---|
| Definiciones de capas del visor | **703** (520 no WMS y 183 WMS) |
| Vistas disponibles | Recuento dinámico en Proyecto, incluida la carga territorial |
| Consultas geográficas configuradas | 239 |
| Grupos temáticos | **26** |
| Objetos del catálogo sin alias | [Campo objetos de status.json](datos/status.json) |
| Campos distintos documentados | **2.484** |
| Entradas en el catálogo | **560** |
| Organismos citados | **47** |
| Capas servidas por WMS (imagen) | 183 |
| Tamaño de `datos/` | 1031 MB |

Las definiciones del visor incluyen alternativas y servicios WMS: no equivalen a conjuntos de datos únicos ni incluyen todas las colecciones que se cargan dinámicamente. Las consultas configuradas incluyen capas ya presentes en el visor. Se cuentan por identificador y pueden depender de la disponibilidad del proveedor.

## Estudios de movilidad

[Estudiar una zona de Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/?estudio=movilidad) · En móvil abre **Más → Movilidad**. Selecciona una de las 84 zonas y cambia de indicador. El CSV incluye los destinos publicados, modos prioritarios con 10 o más casos por zona y modo, y población cuando hay correspondencia municipal o distrital.

[Capacidad del sureste de Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/?estudio=movilidad&modo=sureste) · Diez secciones con IMD 2018–2024 y escenarios de 08 a 09 h, rutas de muestra, demanda de transporte y CSV. `es.movilidad.sureste` ofrece capacidad, telefonia, giros, emt, renfe y metro. [Método y límites](scripts/sureste/README.md).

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

Las fuentes y sus huellas están en [el agregado](historico/movilidad-madrid.json). Powered by CRTM · datos explotados. Para regenerarlo desde la raíz, ejecuta `python scripts/estudios_movilidad.py` con `openpyxl` y `shapely`. Cada una de las 1.259 zonas de origen debe quedar cubierta al menos al 95 % por la zona asignada. Para ampliar a otro territorio se necesita su geometría, una correspondencia comprobada y series con unidades y períodos documentados.

## ¿Qué zonas de Madrid atraen más viajes de los que generan?

[![Saldo diario de viajes en las 84 zonas de transporte de Madrid según la ESM 2024 del CRTM](docs/img/madrid-esm24.png)](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=9&lat=40.49&lng=-3.68&c=crtm-esm24)

En **Transporte → Encuestas de movilidad**, el azul indica que llegan más viajes de los que se generan, el naranja indica lo contrario y el amarillo agrupa los saldos cercanos a cero. Selecciona una zona para consultar los valores. Por ejemplo, **Tetuán** genera 339.493 viajes diarios y atrae 461.765. Su saldo es de **+122.272 viajes al día**.

La ESM 2024 del CRTM reúne 7.143 encuestas válidas. Puedes alternar entre viajes generados, atraídos, saldo, cociente G/A, entrevistas válidas, error muestral y realización del trabajo de campo. Son estimaciones para todos los modos. Para estimar la demanda de una línea hacen falta también los flujos entre orígenes y destinos.

[Powered by CRTM](https://www.crtm.es/) · [Resultados, tabla 29](https://crtm.es/media/b3djxhie/memoria-de-los-resultados-esm24.pdf#page=51) · [Datos y procedencia](datos/crtm-esm24_recibo.json) · [GeoJSON](datos/crtm-esm24.geojson)

### Aforos históricos de la DGC

La serie de intensidad media diaria por estación (1973–2024) vive en `historico/`: 89.252 filas de
3.539 estaciones con la edición que publica cada año, la página del PDF oficial y su URL. En el
visor, botón **Aforos** o grupo **Transporte**: selector de año, comparador de estaciones y periodo,
gráfico, mapa del año, exportación CSV/GeoJSON y enlace a la fuente. La cobertura es desigual y se
declara año a año —1973 tiene 1 estación, 2018 tiene 3.369—; una muestra parcial nunca se presenta
como red nacional. [Cómo se construye, fuentes y reglas](historico/README.md).

## Del dato al escenario

[Simular viviendas](https://openinfraes-ntizar-ntizar.apps.nan.builders/?estudio=movilidad&modo=simular) · [Código y parámetros](scripts/escenarios_movilidad.py) · [Datos del sureste](historico/sureste.json)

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

El [estudio de referencia](scripts/sureste/README.md) asigna caminos de coste mínimo con tres accesos por ámbito y cuatro segundos por cambio de vía OSM. La estimación central promedia accesos. La envolvente combina extremos de acceso, punta del 6 al 8,5 %, capacidad de 1.600 a 2.000, coche del 34 al 58 % y ocupación de 1,18 a 1,35. Esta sensibilidad es distinta del contraste de carriles. El índice mide presión teórica. Quedan fuera colas, desvíos por congestión y obras futuras. Un vehículo puede pasar por varios tramos.

### 4. Qué error se puede medir

- **Crecimiento supuesto.** El error firmado de 2024 es `100 × (IMD_2023 × (1 + crecimiento/100) / IMD_2024 − 1)`. Positivo significa sobreestimación.
- **Persistencia.** Para cada año y sección con ambos valores distintos de cero, calcula `100 × abs(IMD_anterior / IMD_actual − 1)`. El MAPE es la media simple de esos errores absolutos. Para 2019–2024 se obtiene, por orden, 2,45 %, 37,20 %, 20,08 %, 5,30 %, 2,20 % y 2,85 %.
- **Predicción.** Esos errores evalúan repetir el año anterior. El error de captación de una línea futura sigue sin medirse. Para estimarlo, reserva periodos ajenos al ajuste y contrasta viajeros, aforos por sentido y ocupación por tramo con la misma franja y cobertura. Publica el tamaño de muestra y los casos excluidos.

## Origen, destino y oferta

**Encuestas.** En la EDM, los viajes estimados son la suma de factores de expansión de los registros seleccionados. La cuota de un modo es su suma dividida por la suma de todos los modos del mismo origen. En la ESM, `saldo = atraídos − generados` y `G/A = generados / atraídos` cuando el denominador es positivo. La encuesta aporta su propio error muestral.

**Matriz.** [es.movilidad.od](scripts/od_analisis.py) trabaja con 21 × 21 pares dirigidos, 420 al excluir la diagonal. Para cada hora se promedian los días del perfil con cobertura completa. La telefonía describe todos los modos. «Sin EMT» suma viajes entre distritos sin expedición directa de referencia esa hora. El calendario base aplica LA + LJ de lunes a jueves, LA + VV el viernes, SA el sábado y FE el domingo, sin excepciones. El horario de diciembre de 2026 a diciembre de 2027 se cruza con viajes de marzo de 2025.

Desde Vicálvaro a las 08 h del martes 18 se observan 11.672 salidas externas y 3.955 sin EMT directa. El domingo 23 son 2.717 y 470. Revisa cuántos de los 20 destinos tienen datos. Puede haber transbordos, Metro o Cercanías. Cambiar `dia_perfil` modifica la descripción horaria, mientras la proyección residencial mantiene su perfil de tres días.

**Empleo.** El [agregado municipal](historico/empleo-cam.json) compara afiliaciones por centro de trabajo a 31 de diciembre con residencia a 1 de enero siguiente. La primera magnitud suma seis regímenes redondeados. Su diferencia no permite identificar desplazamientos ni repartir empleo entre barrios.

### Línea con varias paradas

[es.movilidad.linea](scripts/linea_od.py) acepta de dos a ocho distritos ordenados en un sentido. Prueba `{"paradas":["7919","7903","7901"],"hora":8,"frecuencia":10,"plazas":70}`. La frecuencia introducida es el intervalo I en minutos.

1. Para cada par i → j, toma Q viajes/h. La cuota conductora d se obtiene de conductores/total del par EDM, o del ajuste logístico si falta. La cuota de TP es `t = (1 − d) × TP_origen / (viajes_origen − conductores_origen)`. La fracción elegible es `s = d + t`.
2. Con n paradas, `f = (j − i)/(n − 1)` aproxima el recorrido. Los minutos actuales son `actual × f` y los nuevos `acceso + bordo × f + I/2`. La espera media presupone llegadas uniformes.
3. Calcula `peso = t × exp(β × (minutos_actuales − minutos_nuevos))` y `solicitudes = Q × cobertura/100 × s × peso/(s + peso)`. Se ensayan β/2, β y 1,5β, con β inicial de 0,04 por minuto.
4. Suma las solicitudes de cada par en cada tramo que recorre. La capacidad horaria es `60 × plazas / I`, aquí 420 plazas por sentido. Multiplica las solicitudes del par por `min(1, capacidad / máxima carga solicitada en su recorrido)` si la carga es positiva.
5. De los viajes servidos, `servidos × d/s` proceden de conductores y el resto de TP. En cada vía se suman los conductores captados por par multiplicados por el peso de ruta. Sumar vías duplicaría recorridos.

### Laboratorio de corredores

[es.movilidad.laboratorio](scripts/laboratorio.py) compara ambos sentidos. Usa la misma base modal y evalúa intervalos de 5, 10, 15, 20 o 30 minutos, o el indicado por el usuario.

- **Distancia.** Con diferencias de coordenadas en grados, `km = max(0,5, 1,3 × √((84,8 × Δlon)² + (111,05 × Δlat)²))`. Es una aproximación entre centros.
- **Modos.** Divide el TP proporcionalmente a los pesos √expediciones EMT, 3 si hay Metro, 2 si hay Cercanías y 1 para otro TP. Del resto ajeno a conductor y TP, la fracción a pie es `exp(−km/1,6)`, la ciclista `0,12 × exp(−km/8)` y el saldo queda en otros.
- **Tiempos en minutos.** Para EMT usa `60 × km/16 + 10 + min(30, 30/max(1, expediciones))`. Para Metro, Cercanías, otro TP y conductor usa respectivamente `60 × km/v + fijo` con parejas (32, 15), (40, 21), (17, 23) y (25, 9). Con `calibrar` usa tiempos EDM y reparte s entre conductor y TP como `s × probabilidad condicional` y su complemento dentro de s. Las horas punta son 7, 8, 9, 17, 18 y 19.
- **Nueva línea.** `bordo = 60 × km/20`, `tiempo nuevo = bordo + 10 + I/2` y `flota = ceil((2 × bordo + 10)/I)`. Se descartan opciones que superan la flota admisible.
- **Captación por modo motorizado.** `viajes_m × cobertura/100 / (1 + exp(0,06 × (tiempo nuevo − tiempo_m)))`. Si se superan `70 × 60/I` plazas por hora y sentido, todas las captaciones de ese sentido se multiplican por capacidad/solicitudes. Se ordena por viajeros, conductores captados o viajeros por autobús.
- **Cadenas posibles.** Para A → B → C → A se promedia el mínimo diario de los tres flujos en h, h + 4 y h + 7. Es un límite compatible con los agregados. No identifica trayectorias individuales.

El [piloto espacial EMT](historico/espacial.js) compara salidas y paradas con una estimación que incorpora población, telefonía redistribuida por edificios y acceso a pie. Usa celdas de 250 m, ambas direcciones y la franja 08–09 h del 18 al 20 de marzo de 2025. El selector de distancia cambia la cobertura mostrada. La demanda observada se publica por línea y hora.

## Flotas y costes

### Vehículo autónomo y cambio modal

[es.movilidad.eleccion](scripts/eleccion.py) estudia 1.000 viajes con vehículo disponible. Convierte todas las cuotas a fracciones. La disponibilidad puede incluir coches ajenos.

1. `potencial = 1.000 × cuota_TP × fracción que evita el coche por aparcamiento`.
2. `A = potencial × fracción captada` y `B = 1.000 × cuota_conductor × fracción sustituida`.
3. `ocupados = (A + B)/ocupación`, `vacíos = ocupados × fracción en vacío` y `cambio de circulaciones = ocupados + vacíos − B`.
4. Con B positivo, la ocupación de equilibrio es `(A + B) × (1 + fracción en vacío)/B`. Por debajo de ese valor aumentan las circulaciones. El indicador cuenta viajes de vehículos, sin ponderarlos por distancia.

### Línea fija y flota mixta

En el [comparador](historico/movilidad.js), K es la longitud de ida en km, v la velocidad en km/h, N los viajes diarios, p las plazas y J el intervalo máximo en minutos.

1. `ciclo = 120 × K/v + 6` minutos para ida, vuelta y regulación. La punta concentra la mitad de N en cuatro horas con un 75 % en el sentido dominante. El valle reparte la otra mitad en doce horas con un 50 % por sentido. En cada franja, `demanda = N × 0,5 × fracción dominante / horas`.
2. `flota = ceil(max(ciclo/J, demanda × ciclo/(60 × p × 0,85)))`. La compra es `ceil(1,15 × flota punta)`. El paso efectivo es ciclo/flota, la oferta es 60 × p/paso y la espera mostrada es (paso punta + paso valle)/4.
3. Suma por franja `120 × K × horas/paso` km y `horas × flota` horas de vehículo. Multiplica ambos totales por 330 días. La inversión inicial suma compra e infraestructura. La operación anual suma kilómetros × coste/km, horas × coste/h y gastos fijos.
4. Para un capital P y vida n años, `anualidad(P,n) = P × 0,04 / (1 − 1,04^(−n))`. El coste anual suma operación y anualidades de vehículos e infraestructura. Se usan 8 años para autónomos, 12 para bus y 30 para trenes, con 20 años de infraestructura vial y 50 ferroviaria. Divide por 330 × N para obtener €/viaje.

La [flota mixta](scripts/flota_mixta.py) usa OR-Tools. Para cada peso horario w en porcentaje exige `ceil(N × w/100 × factor × ciclo/51)` plazas activas, con factor 0,75 si w ≥ 10 y 0,5 en otro caso. El 51 equivale a 60 × 0,85. La compra por tipo cubre al menos el 115 % del máximo activo. Se minimizan anualidades de compra y operación variable. Cada unidad activa en una franja horaria cuesta al año `330 × (120 × K/ciclo × coste_km + 42/supervisados)` euros. Los costes comunes se añaden al comparar resultados.

### Transporte rural y compra

El [modelo rural](scripts/movilidad_rural.py) ofrece ejemplos de Sierra Norte y Valles Pasiegos. La demanda es hipotética.

1. Usa reservas introducidas o redondea población × tasa/1.000. Asigna el 60 % redondeado a la primera salida y el resto a la segunda.
2. Aproxima la distancia en km con `1,35 × 111,2 × √((Δlon × cos(latitud media))² + Δlat²)`. El tiempo es `ceil(60 × km/35)` más dos minutos al salir de cada parada intermedia. OR-Tools limita cada ruta a ocho plazas y 110 minutos. El objetivo suma metros y una penalización equivalente a 200.000 m por vehículo utilizado.
3. Los activos son el máximo de rutas simultáneas. Se añade un 15 % de reserva redondeado hacia arriba. Los kilómetros anuales son dos veces la suma de recorridos de ambas salidas por 300 días y los viajes anuales son 600 × reservas diarias.
4. La inversión es 40.000 € más 190.000 € por autónomo o 65.000 € por convencional. La operación anual suma 36.000 €, 4.500 € por unidad comprada, 0,43 o 0,32 €/km respectivamente y 2.400 horas por el coste horario. Este último es `42 × ceil(activos/5)` o `28 × activos`. Añade la anualidad a ocho años. La brecha a tarifa de 2 € es coste anual menos dos veces los viajes anuales.
5. Para comparar ofertas del mismo periodo, suma únicamente gasto evitable regular, escolar y a demanda. `techo = gasto evitable × (1 − ahorro objetivo/100) − transición`. `ahorro = gasto evitable − transición − oferta nueva`. Con base cero falta referencia para un porcentaje. Verifica equivalencia de cobertura, tiempos y requisitos del servicio antes de interpretar el ahorro.

### Otros estudios del visor

[Observatorio de eficiencia](historico/evaluacion/observatorio.html) · [Atlas ferroviario](historico/atlas-ferroviario.html) · [Abrir o cerrar una parada](historico/acceso-ferroviario.html) · [Puerta a puerta](historico/puerta-a-puerta.html)

## Qué hay dentro

> **Índice completo, capa por capa: [`docs/INDICE-DATOS.md`](docs/INDICE-DATOS.md)** — qué es cada capa, cuántos objetos tiene, **quién publica el dato**, con qué licencia, de cuándo es el dato y de cuándo la descarga, la URL exacta de la fuente y el método (WFS, CSV, GTFS, API). Se genera con `python3 scripts/indice_datos.py`; no se escribe a mano.

<!-- INDICE:INICIO (lo reescribe scripts/indice_datos.py) -->
| Grupo | Capas | Objetos |
|---|---:|---:|
| **Agua** | 103 | 193.186 |
| **Costas** | 43 | 13.948 |
| **Transporte** | 42 | 278.172 |
| **Medio ambiente** | 31 | 31.124 |
| **Demografía** | 28 | 62.489 |
| **Generación** | 16 | 10.004 |
| **Vivienda** | 11 | 8.850 |
| **DGT · Tráfico** | 11 | 27.397 |
| **Servicios** | 11 | 179.871 |
| **Ciudad** | 9 | 56.808 |
| **Economía** | 9 | 26.208 |
| **Gas** | 8 | 851 |
| **Clima** | 7 | 4.867 |
| **Almacenamiento** | 6 | 4.721 |
| **Geología** | 6 | 29.803 |
| **Tiempo real** | 5 | 12.790 |
| **Riesgo** | 5 | 10.227 |
| **Red eléctrica** | 4 | 5.593 |
| **Sanidad** | 3 | 4.130 |
| **Equipamientos** | 3 | 3.719 |
| **Patrimonio** | 3 | 26.630 |
| **Riesgo de inundación** | 3 | 6.467 |
| **Agricultura** | 3 | 11.992 |
| **Referencias territoriales** | 2 | 103 |
| **Relieve** | 2 | 19.739 |
| **Mar** | 1 | 14.724 |
| **Suelos** | 1 | 7.294 |
| **Total** | **376** | **1.051.707** |
<!-- INDICE:FIN -->

**Transporte** — paradas de autobús del NAP, metro y cercanías, red de Adif y AVE, puertos y terminales, aeropuertos y aeródromos, peajes y cabinas, túneles y puentes, IMD por tramo, vías verdes, caminos de Santiago, ferris y transporte por cable.

**Agua** — masas superficiales y subterráneas, embalses, demarcaciones, captaciones, presas, trasvases, canales, EDAR, ETAP, desaladoras, dominio público hidráulico, zonas protegidas y calidad del agua (nitratos, fósforo, plaguicidas, baño).

**Costas y riesgo de inundación** — litoral, vulnerabilidad, crudo en Canarias, ARPSI, láminas y peligrosidad; superficies por periodo de retorno (T=10, 50, 100 y 500 años) vía WMS.

**Medio ambiente, clima y riesgo** — Red Natura 2000, espacios protegidos, emisiones, vertederos, incendios, ruido, calidad del aire, AEMET (estaciones y zonas), avisos, terremotos, GDACS, fallas activas QAFI.

**Demografía y economía** — municipios, población, densidad, renta, paro, perfil municipal, tejido productivo, vivienda turística, denominaciones de origen.

**Energía** — plantas por tecnología y potencia, aerogeneradores, líneas de 400 y 220 kV, subestaciones, interconexiones, gas (regasificación, almacenamiento, conducciones). Las seis vistas eléctricas (bombeo, termosolar, cogeneración, ciclos combinados, fotovoltaica y eólica) filtran la misma fuente de plantas y no se suman al inventario.

**Ciudad, servicios y equipamientos** — sanidad, docencia, cementerios, zonas verdes, deporte, comercio, logística, antenas, minería, prisiones y acuicultura.

**DGT · Tráfico** — cámaras, paneles, incidencias y puntos de recarga de la red estatal (Cataluña y Euskadi tienen transferida la competencia: lo dice la respuesta).

**Vivienda, patrimonio y relieve** — parque y demanda de calefacción (ERESEE 2020), protección, patrimonio del IGN, sombreado, curvas de nivel, suelos.

**El INE, entero.** Además de las capas, hay un catálogo de series del INE levantado preguntando a su propio servicio: qué operaciones tiene (166), cuáles son sus tablas y qué serie es cada una. De ahí salen **1.201 series buscables** de 1.412 recogidas —totales, desgloses por sexo y edad, índices—, cada una con su último dato, unidad y periodo. Se entra por `es.ine.buscar` («hipotecas», «salarios», «alquiler», «ocupación hotelera») y el histórico se baja con `es.ine.serie`.

**Economía, política y sociedad.** Lo que no es infraestructura se federa del MCP público de [¿Cómo va España?](https://comovaespana.es/mcp/): 54 herramientas y 683 indicadores oficiales —paro, PIB, IPC, vivienda, renta, cuentas públicas, presupuestos, Gobierno, elecciones, encuestas, leyes del BOE, contratos— con datos por municipio (8.100), provincia, comunidad y UE. Sus esquemas pesan 121 KB, así que se llega con dos puertas: `es.espana.catalogo` (busca por tema) y `es.espana.consultar` (ejecuta y devuelve el JSON con fuente, enlace y `como_citar`).

**Madrid.** El [atlas territorial de Madrid](docs/ATLAS-MADRID.md) —179 municipios, 21 distritos, 131 barrios— se consulta con `es.madrid.ficha`, `es.madrid.indicadores` y `es.madrid.comparar`, y se ve en el [comparador](https://openinfraes-ntizar-ntizar.apps.nan.builders/madrid.html). Cada indicador enlaza a su fuente y los barrios conservan los ceros iniciales del código.

**Capas de imagen (WMS).** Hoy 183, como el ruido del MITECO o el relieve del IGN: se pintan pero no cuentan como capa con objetos. **Los tres estados de un dato**, que el visor distingue siempre: **medido** (hay fichero, recibo y número), **servido por otro** (WMS: imagen), **no lo tengo** (se dice; nunca se pone un cero).

## Carga bajo demanda

Al abrir el [visor](https://openinfraes-ntizar-ntizar.apps.nan.builders/) sin capas seleccionadas se consultan el catálogo, las fuentes, los ámbitos, los indicadores y la salud del servicio. El fondo del mapa y sus librerías se cargan por separado. Un enlace con capas activas recupera también esa selección.

| Acción | Datos que se piden |
|---|---|
| Activar una capa | GeoJSON o teselas según el tipo, la escala y el turno de dibujo. Al apagarla se cancela la descarga vectorial y se liberan los datos salvo que sigan en uso en una ficha o comparación. |
| Mover el mapa | Para una capa partida, el índice da las cajas de cada territorio. Solo se piden las partes que intersectan la vista con un margen del 25 %, o la selección territorial explícita. |
| Buscar un código postal | La tabla postal se carga al introducir cinco cifras, abrir una ficha que la necesita o llamar a [`cpAsync`](docs/cp.md). |
| Abrir una ficha | Se buscan las relaciones entre capas. Las series y los detalles territoriales se consultan al desplegar sus secciones. |
| Consultar el terreno | El servidor pide una pequeña malla de elevación al IGN. Para un perfil recto de 10 a 1.500 m, añade `fin: [latitud, longitud]`. |
| Volver a consultar un archivo | El servidor Python admite revalidación HTTP con ETag. Si el navegador conserva la respuesta y el archivo sigue igual, el servidor puede responder 304 sin volver a enviar el cuerpo. |

El indicador inferior muestra la capa, los bytes leídos o el avance por teselas. El porcentaje solo aparece cuando se conoce el tamaño del flujo. Una barra sin porcentaje indica una descarga cuyo tamaño final se desconoce. **Carga incompleta** indica que falló al menos una solicitud. Para reintentar, desactiva y activa la capa.

En Chromium local, el arranque sin capas pasó de 22 a 8 solicitudes `fetch` y de 4,92 a 1,21 MB de cuerpos decodificados (≈75 % menos). Medición en los primeros 3,5 s tras abrir la página, con caché fría y sin servicios externos. Excluye HTML, scripts, estilos, imágenes y teselas de fondo. El tamaño de `datos/` en disco se mide por separado en [Estado](#estado).

El presupuesto inicial del visor es de 40 MiB en pantallas pequeñas o equipos de poca memoria y 160 MiB en los demás. Estima el tamaño de las capas a partir de sus archivos. La memoria real del navegador también incluye los objetos dibujados. El servidor mantiene las respuestas geográficas en memoria hasta 15 minutos, con topes de 64 entradas, 3 MB por respuesta y 16 MB en conjunto. Las consultas remotas transmiten la ubicación o el recuadro al proveedor.

## Conexión MCP

```bash
curl -sS https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"es.capa.agregado","arguments":{"id":"ciudad-cementerios","zona":"provincia de Burgos"}}}'
```

Con GET a la misma URL se abre la guía de conexión. El servidor es **JSON-RPC 2.0 stateless** (sin sesión, sin clave): se le habla con cualquier cliente MCP por HTTP, o a pelo con `curl`. Para la mayoría de los asistentes basta apuntar a la URL:

```json
{"mcpServers": {"openinfraes": {"url": "https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp"}}}
```

El [estado de las fuentes](https://openinfraes-ntizar-ntizar.apps.nan.builders/status/fuentes) recalcula la vigencia al consultar y separa fechas de referencia, descarga y restricciones. El contrato MCP v1 se ofrece en `/mcp/v1` y en `/mcp`. En tools/list se puede indicar limit (1–1000) y reenviar nextCursor como cursor con el mismo límite. Por defecto se conserva el listado completo. Se aceptan hasta 50 elementos por lote. Los tiempos y errores de MCP en /status se acumulan desde el arranque del proceso. No se incluyen argumentos de usuario en esos indicadores.

Para reproducir el ejemplo de viviendas cambia el cuerpo JSON del POST por el siguiente.

```json
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"es.movilidad.simular","arguments":{"berrocales":10000,"traslados":20,"servicios":3,"anio":2030,"dia_perfil":18}}}
```

Consulta `tools/list` para descubrir el contrato activo. En `es.capa.lista` usa `offset` y `limit` para recorrer el catálogo por páginas.

## Cómo lo usa un agente

1. **No adivinar la herramienta.** Si la pregunta no encaja en ninguna de la tabla, primero `es.puedo_responder`; dice si hay dato y con qué herramienta.
2. **Leer la procedencia antes de citar.** `es.datos.fuente` da organismo, licencia, fecha, método y SHA-256; `es.datos.salud` dice qué capas están caducadas o sin licencia cerrada.
3. **Mirar la respuesta, no solo el texto.** `result.isError`, `result.structuredContent`, `result.meta.frescura`, `result.meta.aviso` y `parcial`: si `parcial` es verdadero, la cifra no representa un total.
4. **Un cero no es un cero del mundo.** Un vacío suele ser cobertura de la fuente o competencia transferida (la DGT no cubre Cataluña ni Euskadi; el INE no publica todo por municipio). Se explica la ausencia, no se rellena.
5. **Citar con la fecha del dato**, no la de descarga. La vigencia la marca el TTL de la fuente.

| Quiero… | Herramienta |
|---|---|
| ver qué hay | `es.capa.lista`, `es.datos.catalogo`, `es.fuentes.buscar` |
| cruzar información en un punto o consultar un catálogo remoto | `es.geo.federada` |
| saber qué significa un campo | `es.capa.esquema` |
| contar, filtrar o listar objetos | `es.capa.consulta`, `es.capa.agregado` (con `zona` = provincia o comunidad) |
| saber qué hay a X km de un punto | `es.capa.cerca`, `es.visor.cerca`, `es.transporte.cerca` |
| la ficha de un municipio o territorio | `es.gis.ficha`, `es.geo.municipio`, `es.geo.renta` |
| Madrid (municipio, distrito, barrio) | `es.madrid.ficha`, `es.madrid.indicadores`, `es.madrid.comparar`, `es.madrid.trafico` |
| energía ahora (mix, precio, generación) | `es.energia.estado_ahora`, `es.energia.mix_tecnologia`, `es.energia.precio_cuarto_hora` |
| embalses y agua | `es.agua.embalses`, `es.agua.lagos`, `es.punto.inundacion` |
| transporte público, ruta o viaje | `es.transporte.ruta`, `es.transporte.nap`, `es.transporte.vivo`, `es.viaje.barato` |
| aforos históricos: IMD por estación, 1973–2024 | `es.aforos.buscar`, `es.aforos.serie`, `es.aforos.comparar`, `es.aforos.cobertura` |
| informe nacional de aforos: panel fijo, provincias, carreteras, pesados, cobertura y calidad | `es.aforos.informe` |
| indicadores del INE | `es.ine.resumen`, `es.ine.buscar`, `es.ine.serie`, `es.ine.territorio` |
| economía y política federadas | `es.espana.catalogo`, `es.espana.consultar` |
| mover el mapa, encender una capa o abrir una cámara | `es.visor.volar`, `es.visor.capa`, `es.visor.camara`, `es.visor.ruta` |
| exportar a CSV, GeoJSON o enlace | `es.exportar` |
| leer la guía, cómo citar o cómo incorporar un dato | `es.agente.guia` (temas: `empezar`, `incorporar`, `optimizar`, `datos`, `citar`) |

**Viajes.** Con `comparar: true`, `es.transporte.ruta` combina alternativas de transporte público, coche y, cuando hay datos del día y enlace por carretera, avión con alquiler estimado. Los tiempos incluyen las esperas desde el inicio solicitado. El chat intenta recuperar un cálculo pendiente hasta tres veces. En HTTP, si una ruta o búsqueda de precios tarda más de ocho segundos, el servidor devuelve `estado: pendiente`: se repite la misma consulta pasados cinco segundos. Los precios de Renfe y Ryanair dependen de su disponibilidad y pueden salir de una caché de hasta seis horas; Vueling no está integrada.

[Estudios de cobertura](docs/ESTUDIOS-MCP.md) · [Viajes y límites](docs/viaje-barato.md) · [Arquitectura MCP](docs/MCP-FEDERADO.md) · [¿Cómo va España?, federado](docs/COMO-VA-ESPANA.md)

## Consultas geográficas por zona

En el chat prueba «En 38.08, -0.96 consulta los recintos SIGPAC, la pendiente del terreno y la geología. Dibuja las capas disponibles». La misma operación está disponible por MCP.

```bash
curl -sS https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"es.geo.federada","arguments":{"capas":["sigpac-recintos","mdt","geode-50"],"lat":38.08,"lon":-0.96,"radio_m":75,"limite":5,"dibujar":true}}}'
```

| Fuente | Consulta disponible y alcance |
|---|---|
| IGN, CNIG e IDEE | Fondos PNOA y MTN, relieve, LiDAR de imagen, SIOSE, CORINE, núcleos, topónimos y MDT. El descubrimiento se limita a servicios configurados. |
| Catastro | Parcelas WFS en territorio de régimen común y mapas INSPIRE. El proveedor limitó la prueba externa del WFS. |
| SIGPAC | Recintos, cultivos declarados y elementos del paisaje por OGC API Features. Comprueba la campaña en origen. |
| MITECO | Agua, inundabilidad, vegetación y medio ambiente. Para periodos de retorno usa también `es.punto.inundacion`. |
| HERMES | Datos de transporte indexados e identificación de elementos por ArcGIS según escala y tolerancia. |
| IGME | MAGNA y GEODE a escala 1:50.000 por WMS, además de las capas geológicas del catálogo. |
| AEMET | Avisos activos en el punto con zonas de Meteoalerta. Una descarga de más de una hora se marca desactualizada. |
| Instituto Hidrográfico de la Marina | MBAR pendiente de acceso y revisión de las condiciones de reutilización. |

Usa `{"buscar":"SIGPAC"}` para localizar identificadores y `{"capas":["sigpac-recintos"],"descubrir":true}` para leer el catálogo del proveedor. Cada consulta admite cuatro capas y hasta 20 filas por página y fuente. Para continuar, pasa `siguiente` como `offset` de la capa correspondiente. Una coincidencia en el recuadro puede estar fuera del punto. Revisa `contiene_punto`, `parcial`, la fecha y el error de cada fuente antes de interpretar el resultado. [Ejemplos y límites](docs/CONSULTA-GEOGRAFICA.md).

## Qué puedes construir con esto

- Un **informe de territorio** que cruce población, renta, paro y equipamientos de un municipio y cite cada cifra con su fuente y su año.
- Un **comparador electoral o social** entre provincias o comunidades con los datos federados del INE y de ¿Cómo va España?.
- Un **mapa** de evacuación o de riesgo: inundación por CP, fallas activas, sismos, incendios, embalses y carreteras.
- Una **app de movilidad**: paradas, horarios GTFS, rutas por carretera y viaje más barato con precios reales.
- Un **panel energético**: mix en vivo, precio por cuarto de hora, potencia instalada por provincia.
- Y lo que falte: **añadir una capa** nueva es un script y una ficha (`docs/INCORPORAR-DATOS.md`).

## Cómo funciona

Los conectores preparan los datos de uso frecuente. El visor y el chat piden al proveedor el detalle geográfico que requiere cada consulta.

```mermaid
flowchart LR
    subgraph F["1 · Fuentes"]
        F1["WFS · WMS · REST<br/>MITECO, IGN, MITMA, Adif"]
        F2["CSV y JSON abiertos<br/>INE, DGT, AEMET, REE"]
        F3["GTFS y GTFS-RT<br/>NAP, Renfe"]
        F4["Overpass<br/>OpenStreetMap"]
    end
    subgraph C["2 · Conectores · scripts/"]
        C1["un script por fuente<br/>descarga · normaliza · mide"]
        C2["simplificar.py<br/>Douglas-Peucker"]
    end
    subgraph D["3 · El dato · datos/"]
        D1["capa.geojson"]
        D2["capa_recibo.json<br/>fuente · fecha · objetos"]
        D3["esquema.json<br/>qué es cada campo"]
        D4["vocabulario.json<br/>qué significa cada código"]
        D5["fuentes.json · catalogo.json · capas.json"]
    end
    subgraph P["4 · Producto"]
        P1["index.html<br/>visor Leaflet + IGN"]
        P2["chat_openinfra.py<br/>frase → verbo"]
        P3["servidor_nan.py<br/>/api/chat · /api/parada"]
        P4["MCP<br/>las capas como herramientas"]
    end
    F1 --> G["scripts/geo_federada.py<br/>punto, recuadro o perfil"]
    G --> P4
    F1 -->|teselas visibles| P1
    P4 --> P3
    P3 --> P1
    F1 --> C1
    F2 --> C1
    F3 --> C1
    F4 --> C1
    C1 --> D1
    C1 --> D2
    C1 --> C2
    C2 --> D1
    D1 --> D3
    D1 --> D4
    D2 --> D5
    D1 --> P1
    D3 --> P2
    D4 --> P2
    D5 --> P1
    P2 --> P3
    D1 --> P4
    D5 --> Q["GitHub Actions · validación y publicación"]
```

El mapa usa scripts clásicos ordenados para mantener la compatibilidad con las extensiones del visor. Las fichas viven en `visor-fichas.js`, el dibujo en `visor-render.js`, las descargas en `visor-capas.js` y la búsqueda en `visor-busqueda.js`. Busca «INE 28079», «provincia de Madrid» o escribe cinco cifras para un código postal. El presupuesto mide datos geográficos estimados, no la memoria total del proceso.

La construcción de la imagen ejecuta `scripts/preparar_imagen.py`. Divide recarga y vertidos por la mediana espacial en bloques comprimidos de hasta 1.200 puntos, comprueba los recuentos y prepara los índices GTFS empaquetados. La copia estática mantiene los GeoJSON originales. Los horarios de redes adicionales siguen dependiendo del proveedor. Para comprobar paneles, reintentos, búsqueda y pintura, ejecuta `python scripts/prueba_paneles.py` con Chromium de Playwright instalado.

### Estructura del repositorio

| Ruta | Función |
|---|---|
| `index.html`, `cartografia.js`, `seguridad.js` | Visor Leaflet, catálogo de capas, paneles, proyecciones y protección de enlaces. |
| `carga-visor.js`, `transporte-mapa.js` | Progreso de descargas, teselas y transporte del NAP. |
| `territorio/`, `indice/`, `indicadores/` | Fichas por ámbito, índices auxiliares y series que se abren bajo demanda. |
| `scripts/geo_federada.py` | Descubrimiento y consultas OGC, ArcGIS y Meteoalerta. |
| `scripts/agregados.py` | Genera indicadores, cortes de leyenda y datos meteorológicos sin geometrías para la portada. |
| `canal_datos.py` | Valida y activa el paquete de datos vivos conservando la última revisión aceptada. |
| `scripts/chat_web.py` | Selecciona las herramientas del modelo y recoge fuentes y acciones para el mapa. |
| `catalogo.html` | El catálogo navegable: las capas, el significado de cada campo, organismo y licencia, con buscador. Generado por `scripts/catalogo_html.py`. |
| `ane.html` | Catálogo navegable de los mapas temáticos del Atlas Nacional de España (2.512 fichas: tema, subtema, año, JPG, ZIP, interactivo). Se alimenta de `datos/ane_mapas.json` (`scripts/ane_mapas.py`). |
| `scripts/mcp_openinfra.py` | El servidor MCP en stdlib: `--http 8077`, `--test`, `--list-tools`; el mismo que se sirve en producción. |
| `scripts/` | Un conector por fuente, con `--probar` (cuenta sin escribir) y `--tope N`. |
| `datos/` | GeoJSON, recibos, índices, agregados y series: la base de datos. |
| `tp/` | Motor de transporte público: índice GTFS y planificador. |
| `chat_openinfra.py` · `servidor_nan.py` · `ia.js` | Chat de reglas primero y modelo después; servidor de producción; cliente del visor. |
| `docs/` | La letra pequeña: `INDICE-DATOS.md`, `DATOS.md`, `FUENTES.md`, `MCP-FEDERADO.md`, `INCORPORAR-DATOS.md`. |
| `.github/workflows/` | `validar.yml` (la puerta del dato), `refresco.yml` (lo que se actualiza solo), `monitor.yml`. |

## El contrato del dato

Estas no son estilo: cada una sale de un error que ya se cometió.

- **La unidad solo se escribe cuando la fuente la declara.** Suponerla es peor que dejarla vacía.
- **Un cero falso es peor que un «no lo tengo».** Si el MITECO no publica un dato para un municipio, se dice; no se rellena con 0.
- **Un municipio inventado es peor que ninguno.** El municipio se asigna por polígono del INE, nunca por proximidad.
- **Fuente oficial y más nueva primero.** Cuando dos capas enseñan lo mismo, se queda la oficial y la otra se retira del visor.
- **Control de duplicados.** Ejecuta `scripts/duplicados.py` y `scripts/auditar_capas.py` para revisar identificadores y etiquetas.
- **No se reinterpretan siglas.** Los códigos se traducen por (capa, campo): `yes` en un puente no es `yes` en una vía ciclista.
- **El día de la semana no se supone.** El índice GTFS guarda tres perfiles (laborable, sábado, domingo); un festivo nacional usa el de domingo.
- **Lo que se publica se verifica en lo que se sirve**, no en el repositorio: el HTML y el JavaScript pueden no coincidir.

Cada capa no es un `.geojson` suelto: son seis artefactos que se generan en cadena —GeoJSON → recibo → esquema → vocabulario → catálogo → `validar.py`— y cada uno responde a una pregunta distinta (¿de dónde?, ¿de cuándo?, ¿cuántos?, ¿qué significa este campo?, ¿con qué licencia?).

## Cómo se incorpora un dato nuevo

Todo el procedimiento —para personas y para agentes, con las puertas y las trampas que ya se pagaron— está en **[`docs/INCORPORAR-DATOS.md`](docs/INCORPORAR-DATOS.md)**. En corto:

1. **Busca antes de añadir.** `scripts/nueva_capa.py datos/<capa>.geojson` mide el fichero y dice si ya existe algo igual o si solapa con otra capa, y qué encaje necesita en el visor (trocear, simplificar, `zoomMin`).
2. **Generador** en `scripts/<nombre>.py` que escriba `datos/<base>.geojson` **y** su `_recibo.json` (fuente, licencia, fecha, URL, n).
3. **Objeto en `CAPAS`** (`index.html`) con `on:false`, procedencia y `campos`; `esquema_campos.py` y `vocabulario.py` completan su significado.
4. **Cadena**: `agregados → fuentes_visor → catalogo → cifras → snapshot → validar`. **Verde o no se publica.**

**Regla de optimización del visor**: una capa nueva no puede hacer que el mapa pese más de lo que ya pesa. Lo que pasa de 3 MB o de 40.000 objetos se trocea por provincia (`scripts/partir.py` — `paradas-autobus`, 207.881 objetos, son 13 trozos de ~750 KB); lo que pasa de 1 MB se simplifica a ~13 m y 5 decimales; los puntos densos llevan `zoomMin`/`zoomDetalle`; y las capas de imagen van por WMS. Se mide antes con `scripts/nueva_capa.py`, que además dice si la capa ya existe. Los detalles, en la guía.

Al añadir una capa, sigue [la guía](GUIA.md), ejecuta `python scripts/catalogo.py` para generar el catálogo y su resumen, y comprueba `python -m unittest scripts.test_contratos.Contratos.test_estado_catalogo`. El módulo `paneles-visor.js` gestiona fuentes, inventario, energía y plazos de descarga. `carga-visor.js` muestra progreso y errores de teselas.

## Comprobaciones automáticas

| Comando | Qué comprueba |
|---|---|
| `python -m unittest scripts.test_contratos` | Sin red. Protocolo, provincias, códigos INE, unidades, vigencia, licencias, caché y horarios CRTM. |
| `python scripts/validar.py` | Integridad, procedencia y coherencia de los ficheros. |
| `python scripts/cifras.py --check` | Correspondencia entre las cifras generadas y la documentación. |
| `python scripts/mcp_openinfra.py --test` | Arranque por entrada estándar y una llamada por herramienta. |
| `python scripts/monitor_mcp.py --intentos 9` | Salud y respuestas reales de producción. |

El conjunto sin red corre en las solicitudes a `main`, antes del commit del refresco horario y al construir la imagen. El monitor está programado dos veces por hora: una cifra incoherente o una caída persistente hacen fallar la ejecución; una fuente vencida con aviso visible se registra como aviso.

## Publicar y desplegar

El [refresco de GitHub Actions](https://github.com/Ntizar/OpenInfraES/actions/workflows/refresco.yml) publica un paquete validado en [datos-vivos](https://github.com/Ntizar/OpenInfraES/tree/datos-vivos). NaN Cloud comprueba si hay revisión nueva cada dos minutos y la activa sin reiniciar el servidor; si una descarga falla, mantiene la última copia aceptada. Se comprueba en `publicacion` dentro de [salud](https://openinfraes-ntizar-ntizar.apps.nan.builders/api/salud). Los cambios de código y los crons de la VM (`~/.hermes/scripts/openinfra-{vivo,diario,semanal}.sh`, con el cerrojo de `scripts/refresco_con_bloqueo.sh`) siguen publicando en `main`; tras un push, el contenedor puede devolver HTTP 503 unos minutos mientras redespliega, y la [copia estática](https://ntizar.github.io/OpenInfraES/) puede ir por detrás.

El servidor expone [salud del catálogo](https://openinfraes-ntizar-ntizar.apps.nan.builders/health) y [estado de la revisión activa](https://openinfraes-ntizar-ntizar.apps.nan.builders/status). Pages usa el resumen estático. La fecha de generación y la publicación de datos vivos son independientes. El número de entradas caducadas corresponde al corte del catálogo. La disponibilidad de cada proveedor externo puede variar.

El refresco horario (GitHub Actions a los :07 UTC y la VM a los :42) intenta actualizar las series de energía, tráfico, meteorología y horarios; cada fuente tiene su frecuencia y puede fallar. Que una serie se publique cada cinco minutos no significa que la copia servida tenga cinco minutos. El MCP advierte (`meta.frescura`) cuando la edad supera el TTL de la fuente.

### Diagnóstico de una publicación

1. En [Actions](https://github.com/Ntizar/OpenInfraES/actions) abre la revisión afectada. Distingue **Validar datos** del **Refresco de datos vivos**. El primero comprueba el repositorio. El segundo crea y sube el paquete a `datos-vivos`.
2. Si falla la descarga del Metro de Madrid, se prueba el mismo elemento en otro dominio de ArcGIS. Se comprueban las tablas del ZIP y su integridad antes de sustituir la caché. Si ambos accesos fallan, revisa el aviso y la fecha anterior. Sin una copia recuperable el conector devuelve error.
3. Si falla la validación del visor, comprueba que `index.html` cargue `visor-fichas.js` y que el módulo defina el diccionario `VALORES`. Ejecuta `python -m unittest scripts.test_publicacion scripts.test_escenarios_movilidad` y después `python scripts/validar.py` en una copia completa.
4. Si se rechaza la subida porque avanzó la rama, vuelve a ejecutar el refresco con la última publicación como base. Evita forzar la rama o sellar huellas de archivos cuya procedencia no has verificado.
5. Contrasta la revisión publicada con `publicacion` en [salud del servicio](https://openinfraes-ntizar-ntizar.apps.nan.builders/api/salud) y revisa [vigencia por fuente](https://openinfraes-ntizar-ntizar.apps.nan.builders/status/fuentes). Una publicación correcta puede contener series antiguas.

[Despliegue en NaN Cloud](docs/despliegue-nan-cloud.md) · [Operación de la VM](docs/HERMES.md) · [Guía de trabajo](GUIA.md)

## Límites conocidos

- El contenedor de producción **no puede bajar los releases GTFS** completos: las horas de paso reales se sirven desde el índice local; si falta, la respuesta dice por qué (`salidas_motivo`) y da el intervalo publicado.
- La **DGT no publica estado del tráfico** ni cubre Cataluña y Euskadi (competencia transferida): se contesta con cámara + IMD y se avisa.
- Las **isófonas de ruido** son curvas oficiales, no el nivel de cada fachada.
- La vista de tramos DGC cubre 2015–2021. Los estudios del sureste incluyen series de IMD hasta 2024.
- Los **carriles bici de Madrid** son de OSM; el dato oficial está pendiente.
- Sin fuente oficial con geometría: **trasvases, conducciones y puentes menores** se cubren con OSM y se declara.
- Las **EDAR** no las publica nadie completas: se fusionan IGN, I-ReWater y OSM, y cada ficha dice de qué fuente viene cada campo.
- **Licencias**. Consulta los recuentos en [status.json](datos/status.json) y los términos de cada registro en el catálogo. Las entradas restringidas se identifican como informativas en Fuentes y el MCP. Para excluirlas de la lista utiliza `incluir_vetadas=false`.

## Licencia y atribución

Los datos son de sus organismos: MITECO, MITMA, IGN, INE, Eurostat, REE, DGT, AEMET, CSN, CORES, Enagás, ENRESA, Renfe, Adif, EMSC-CSEM, I-ReWater HUB, OurAirports, NASA FIRMS y GDACS — cada capa lleva su licencia en la ficha. Los datos derivados de OpenStreetMap son **ODbL 1.0** y se atribuyen en el visor. El código es de David Antizar.

Hecho con ❤️ por David Antizar · datos © los organismos citados y los colaboradores de OpenStreetMap (ODbL)

---

<details>
<summary>Documentos relacionados</summary>

- **[Guía del visor](docs/VISOR-USO.md)** — controles, comparador, inundaciones por CP, cartografía y vuelos históricos.
- **[Índice de datos](docs/INDICE-DATOS.md)** — capa por capa, con fuente, licencia, fecha y URL.
- **[Cómo incorporar un dato](docs/INCORPORAR-DATOS.md)** — para personas y para agentes.
- **[Atlas de Madrid](docs/ATLAS-MADRID.md)** · **[Fuentes](docs/FUENTES.md)** · **[MCP federado](docs/MCP-FEDERADO.md)** · **[Estudios de cobertura](docs/ESTUDIOS-MCP.md)** · **[Viajes](docs/viaje-barato.md)** · **[¿Cómo va España?](docs/COMO-VA-ESPANA.md)**

</details>
