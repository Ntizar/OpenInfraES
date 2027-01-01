# Fondos y luz solar · 1 de enero de 2027

En escritorio, abre Luz solar debajo de los vuelos. En móvil entra en Más. Mueve la hora UTC para explorar el día actual y pulsa Volver a ahora para seguir el reloj. Cerrar el desplegable quita el sombreado y detiene el temporizador. El enlace del visor conserva el fondo y el vuelo. La simulación de luz es local y temporal.

## Límites

El ángulo es la elevación geométrica aproximada del Sol en el centro del mapa. Se calcula con la declinación y la ecuación del tiempo del [modelo armónico de NOAA](https://gml.noaa.gov/grad/solcalc/solareqns.PDF). El naranja señala una transición de ±3 grados alrededor del horizonte. El azul se intensifica hasta −9 grados. La etiqueta de crepúsculo civil cubre de 0 a −6 grados. No representa irradiancia, producción fotovoltaica, iluminación urbana ni observaciones meteorológicas.

## Revisión de fuentes

Se ha contrastado la [lista de España Viva](https://github.com/ManuFrauca/espana-viva/blob/main/FUENTES.md) con las definiciones del visor. Ya hay focos FIRMS, avisos vía Meteoalarm y usos CORINE. Comparar por producto, fecha, resolución y cobertura antes de añadir otro proveedor.

| Candidato pendiente | Utilidad | Comprobación previa |
|---|---|---|
| NASA GIBS VIIRS NOAA-20 | Nieve observada en corredores de montaña | Separar nubes, ausencia de datos y antigüedad de cada imagen. La predicción municipal es otro producto. |
| NASA Black Marble 2016 | Contexto de iluminación nocturna | Mostrar año y créditos. No inferir consumo eléctrico actual. |

## Meteosat en Clima

Tras #82, buscar «Meteosat» en el visor. El [WMS de EUMETView](https://view.eumetsat.int/geoserver/wms?service=WMS&request=GetCapabilities) suministra directamente las cinco imágenes de MTG. Atribución © EUMETSAT. El servicio declara acceso sin restricciones. No se archivan ni se redistribuyen teselas. Comprobar condiciones específicas antes de reutilizarlas fuera del visor.

La hora UTC identifica el corte por producto. El visor fija TIME al activar la capa, avisa de cortes de más de una hora al pintar la leyenda y permite actualizar apagando y encendiendo. Si falla la fecha ofrece reintentar. No es un sistema de avisos. Prueba móvil con precipitación y rayos en paralelo y comprobación del catálogo con scripts.test_capas_visibles.

## Mantenimiento

El HTML guarda el estado del enlace. visor-fondos.js controla IGN, vuelos y corte. visor-luz.js crea una capa Leaflet independiente de las capas de datos, con teselas calculadas en el navegador. El control de salud exige el módulo de fondos. El solar se carga al final y es opcional.

Ejecutar python scripts/probar_fondos.py con Chromium de Playwright y el servidor local de validar.yml en el puerto 8765. La prueba bloquea servicios externos. La disponibilidad de las imágenes IGN se comprueba por separado. Revertir el commit completo para restaurar el comportamiento anterior.

## Temperatura y otras variables · tras #83

En Clima, buscar GDPS. La temperatura a 2 m, humedad, punto de rocío, rachas y espesor de nieve proceden de [Environment and Climate Change Canada](https://eccc-msc.github.io/open-data/en/msc-data/nwp_gdps/readme_gdps-geomet/). Se pide al WMS la ficha de cada producto al activarlo y se fijan hora de validez y salida del modelo en imagen y consulta. La malla de unos 15 km no resuelve microclimas. Una respuesta vacía no equivale a cero. La capa provincial sigue disponible como resumen independiente.

En Punto, el botón de Open-Meteo envía latitud y longitud redondeadas a tres decimales solo al solicitarlo. Las condiciones son estimaciones, con su propia hora UTC. Los cambios de radio conservan la respuesta. [Datos CC BY 4.0 y condiciones de la API](https://open-meteo.com/en/terms). Revisar el plan de acceso antes de un uso comercial. Para observaciones consultar las estaciones AEMET.

Comprobación en Chromium móvil con temperatura y ficha por punto en Madrid. Sin descargas masivas ni nuevos procesos periódicos. Si falla el proveedor, reintentar desde la leyenda o el botón de consulta.

### Suelo, energía y atmósfera · tras #84

Las nueve variables adicionales reutilizan el WMS de GDPS y su malla de unos 15 km. Las leyendas oficiales conservan la escala del proveedor. Al pulsar, la temperatura del suelo pasa de K a °C restando 273,15. Agua y hielo se expresan como porcentaje del volumen, el viento en km/h y la presión en hPa. La precipitación corresponde a seis horas. La nubosidad y la temperatura radiativa de superficie son estimaciones del modelo.

Para la energía solar se divide entre 3.600.000 el acumulado en J/m² y se muestran inicio y fin UTC. Comparar solo periodos equivalentes. En Punto, Open-Meteo ofrece irradiancia instantánea, visibilidad y evapotranspiración de referencia para el intervalo de la respuesta en la misma consulta.

Verificación en móvil con suelo y energía solar para Madrid, atributo de hielo en Pirineos y scripts.test_capas_visibles. La ficha de un punto sin valor conserva el estado de dato ausente.
