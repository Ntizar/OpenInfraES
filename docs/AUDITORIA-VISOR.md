# Lectura de las capas del visor · 27 de diciembre de 2026

[Inventario de las 666 entradas comprobadas](auditoria-visor.csv) · [Guía del visor](VISOR-USO.md)

En el arranque hay 630 definiciones del catálogo, una capa municipal de cubiertas solares y 35 colecciones OGC del IGN e IDEE. Los indicadores que el usuario genera después en Territorio se crean bajo demanda y quedan fuera de este recuento.

| Representación | Entradas | Qué expresa el color |
|---|---:|---|
| Atributo o clase temática | 409 | Valor, intervalo o categoría de la fuente, o diferencia explícita entre fechas |
| Medida calculada sobre la geometría | 51 | 30 recuentos en celdas de 0,1°, 12 superficies y 9 longitudes aproximadas |
| Servicios y vistas especializadas | 205 | 163 WMS o ArcGIS, 35 colecciones OGC por ventana, 5 redes NAP y 2 vistas de imagen |
| Tabla | 1 | Las 82.207 subastas judiciales carecen de geometría |

El número de colores del CSV se refiere a los valores observados en el lote. Una alerta uniforme o un único objeto puede tener un único color. En los intervalos, el extremo inferior se incluye. Los cuantiles dependen de los datos cargados. Los recuentos en cuadrícula incluyen solo los bloques descargados y las celdas en grados tienen distinta área física según la latitud. El límite de 12 categorías de los estilos automáticos agrupa las restantes en «Otras categorías». La ficha conserva el atributo individual. En algunas capas se mantienen los códigos del productor porque falta un diccionario fiable.

Los círculos agrupados indican el número de registros. El borde representa la clase dominante o la media en las escalas continuas. La lista se puede paginar. El resumen de carga es provisional. La ficha de un registro sin descripción muestra la posición consultada. En el mapa se excluyen 137 registros sin geometría de cuatro capas, conservados en el origen. Son 128 terminales portuarias, un puerto, siete escalas de peces y una clase agrológica de Madrid.

## Cómo usar la encuesta

Abre **Transporte → Encuestas de movilidad → Madrid · Movilidad y viajes · ESM 2024**. Toca una zona para leer los nueve campos numéricos. La leyenda permite alternar siete indicadores y compartir el seleccionado en el enlace del visor.

| Selector | Lectura |
|---|---|
| Saldo | Viajes atraídos menos generados. El intervalo central abarca desde −20.000 hasta menos de 20.000 viajes diarios. |
| Generados y atraídos | Estimaciones diarias de todos los modos en la zona. Un desplazamiento puede tener ambos extremos en la misma zona. |
| G/A | Cociente publicado. Por debajo de 1 predomina la atracción. |
| Encuestas | Entrevistas válidas tras la depuración. Las 84 filas suman 7.143. |
| Error | Margen muestral zonal según el CRTM al 95 % de confianza. No cuantifica el error de una relación origen-destino. |
| Campo | Porcentaje de realización sin sobremuestra de la tabla 5, anterior a la depuración. |

La zonificación separa los 21 distritos de la capital y otras 63 zonas. Las agrupaciones de varios municipios se conservan íntegras. Las tablas no permiten dibujar cada itinerario ni inferir la demanda de una línea de transporte público. Tetuán (7906) registra 339.493 viajes generados, 461.765 atraídos y un saldo de +122.272. No se asigna esta cifra a sus barrios.

Las filas de la tabla 29 suman 14.462.928 generados y 14.459.786 atraídos dentro de la Comunidad. Al añadir los 3.140 atraídos fuera siguen faltando tres respecto al total publicado de 14.462.929 y uno en los generados. Las filas realizadas sin sobremuestra suman 8.841 frente a las 8.836 del total de campo. Se mantienen los valores y porcentajes zonales de origen.

[Powered by CRTM](https://www.crtm.es/) · Datos explotados. [Trabajo de campo, tabla 5](https://crtm.es/media/3ezcs5gw/memoria-del-trabajo-de-campo-esm24.pdf) · [Resultados, tablas 1, 3 y 29](https://crtm.es/media/b3djxhie/memoria-de-los-resultados-esm24.pdf) · [Límites ZT84](https://datos.comunidad.madrid/dataset/zt84) · [Condiciones](https://www.crtm.es/licencia-de-uso/). La geometría ZT84 procede del portal abierto. El catálogo conserva el aviso de licencia pendiente para la reutilización conjunta de las tablas de las memorias. Verificarla antes de la explotación comercial. La capa contiene únicamente agregados.

## Verificación y límites

El barrido en Chromium comprobó los controles, el texto explicativo, la generación de la leyenda y, en las 460 capas vectoriales locales, los colores de los registros y la apertura de una ficha de muestra por capa. Lee todos los ficheros de los índices por partes. Es una prueba de datos y código de presentación. No prueba visualmente cada objeto a cada zoom ni asegura la disponibilidad de los servicios remotos.

La comprobación externa identificó las 35 colecciones en los catálogos de IGN e IDEE, 92 nombres en los servicios WMS y 67 identificadores ArcGIS. HERMES ofrece 66 leyendas que se cargan bajo demanda. Su grupo 9 de redes DANA está vacío y el visor lo indica. Las cuatro capas del Catastro comparten un servicio que no respondió a la consulta externa. Se probó localmente que la solicitud WMS 1.3.0 usa metros EPSG:3857 y las claves CRS, I y J. Los símbolos, escalas y atributos de los servicios de imágenes dependen del servidor. Las vistas NAP y XYZ conservan su propio motor. Las teselas y consultas en producción quedan sin verificar.

El validador local pasó con un aviso sobre códigos pendientes de traducción. El diagnóstico general conserva 55 incidencias previas de procedencia pendientes y 34 entradas que exceden su vigencia en la instantánea del catálogo. La corrección de AEMET normaliza las descargas existentes y no cambia su fecha.

## Repetir las comprobaciones

Sirve la raíz con `python -m http.server 8765 --bind 127.0.0.1`. Desde otra terminal, con Playwright y Chromium disponibles, ejecuta las pruebas. Las variables opcionales CHROMIUM y LEAFLET_LOCAL permiten indicar ejecutable y copia local de Leaflet.

```sh
python scripts/probar_fichas.py
python scripts/auditar_visor.py > /tmp/visor.jsonl
python -m unittest discover -s scripts -p 'test_*.py'
python scripts/validar.py
python scripts/mcp_openinfra.py --test
```

Para regenerar la encuesta, descarga los tres originales del [recibo](../datos/crtm-esm24_recibo.json) y ejecuta `python scripts/esm24.py campo.pdf resultados.pdf zt.geojson` con pdftotext instalado. Para refrescar los símbolos oficiales de HERMES ejecuta `python scripts/leyendas_hermes.py`. Las claves usadas para el color y los umbrales están en [cartografia.js](../cartografia.js).
