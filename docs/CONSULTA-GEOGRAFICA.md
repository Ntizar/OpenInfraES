# Consultar datos por zona sin almacenar el país entero

El chat y el servidor MCP comparten la herramienta `es.geo.federada`. Busca primero las capas en el catálogo del visor. Las capas vectoriales locales conservan sus consultas y agregaciones con `es.capa.*`. Para datos remotos, la herramienta solicita atributos o pequeñas mallas y devuelve resultados separados por fuente. En el visor solo se activan capas ya registradas.

## Ejemplos de argumentos MCP

| Objetivo | Argumentos |
|---|---|
| Encontrar los identificadores de SIGPAC | `{"buscar":"SIGPAC"}` |
| Ver las colecciones que anuncia el proveedor | `{"capas":["sigpac-recintos"],"descubrir":true}` |
| Examinar una ubicación en Orihuela | `{"capas":["sigpac-recintos","mdt","geode-50","mfe-usos"],"lat":38.08,"lon":-0.96,"dibujar":true}` |
| Leer otra página de recintos | `{"capas":["sigpac-recintos"],"lat":38.08,"lon":-0.96,"limite":2,"offset":2}` |
| Obtener el perfil de un segmento | `{"capas":["mdt"],"lat":38.08,"lon":-0.96,"fin":[38.084,-0.958]}` |

Los identificadores anunciados por un servicio externo requieren una correspondencia local para consultarse. El cliente no puede enviar una URL arbitraria. El descubrimiento usa los servicios configurados, sin depender de un rastreo nacional de IDEE.

## Cómo interpretar las respuestas

- SIGPAC e IGN usan OGC API Features. El Catastro usa WFS para parcelas del territorio de régimen común. La caja tiene un semilado de 5 a 500 m, por defecto 75. Cada página entrega hasta 20 filas. Usa `siguiente` como nuevo `offset` de esa capa. La descarga enlaza a la página del proveedor. En polígonos GeoJSON, `contiene_punto` considera los huecos. Las fronteras requieren revisión. No equipares proximidad a una intersección ni deduzcas la campaña de la fecha de consulta.
- Las consultas WMS identifican un píxel. HERMES usa Identify de ArcGIS con tolerancia. El resultado depende de la escala. Para los periodos de retorno del SNCZI también existe `es.punto.inundacion`.
- El MDT del IGN ofrece una cota en metros y una pendiente local en porcentaje estimada por diferencias centrales. Los perfiles de 10 a 1.500 m muestrean una recta en una malla angular de 0,00005 grados. Cada par representa distancia y cota en metros. Ni la pendiente ni la cota representan una parcela completa.
- Meteoalerta usa las zonas de AEMET del paquete local y comprueba la vigencia de los intervalos. Si la descarga tiene más de una hora, devuelve un aviso de datos desactualizados. No ofrece una predicción de ruta.
- Si una fuente falla, `parcial` indica que hay que revisar su error. Un fallo o una consulta sin coincidencias no permiten descartar riesgos. En la prueba externa, Catastro limitó el acceso y no se verificó su cobertura real. La batimetría MBAR del IHM requiere revisar las condiciones de uso y obtener acceso antes de integrarla.

## Recursos y protección de datos

La herramienta transmite al proveedor las coordenadas o el recuadro necesarios. El proceso conserva respuestas de hasta 3 MB en memoria durante 15 minutos, con un máximo de 64 entradas y 16 MB de contenido. Se admiten dos consultas simultáneas de hasta cuatro capas. El servicio rechaza redirecciones. No se crea un almacén persistente de las consultas. Cada organismo conserva su licencia y sus obligaciones de atribución.

Pruebas sin conexión desde la raíz con `python -m unittest scripts.test_geo_federada`.
