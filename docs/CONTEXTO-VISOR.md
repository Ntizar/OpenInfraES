# Contrato del visor, el asistente y MCP

## Qué cuenta cada cifra

En el corte del 2 de enero de 2027, las 722 definiciones estáticas y las 137 altas dinámicas forman 859 vistas. Los 560 registros de procedencia pueden alimentar varias vistas o estudios. La suma de objetos entre vistas puede duplicar registros. Una vista remota puede mostrar una imagen sin exponer entidades individuales.

| Pregunta | Campo o herramienta |
|---|---|
| ¿Qué puedo activar? | `GET /api/mcp` → `vistas_visor` y `es.capa.lista` → `totalCapas` sin filtros |
| ¿Qué fuentes hay registradas? | `registros_catalogo` y `es.datos.catalogo`. El campo histórico `capas` de la API mantiene el recuento de procedencia. |
| ¿Qué puedo cruzar con un polígono? | `capas_poligono` y `consulta_poligono` en cada fila de `es.capa.lista` |
| ¿Qué tengo activo? | La selección local que el visor envía en el turno actual. No equivale a objetos visibles ni descargados. |
| ¿Cuánto tarda? | `/status` incluye métricas acumuladas del proceso. Los tokens corresponden a respuestas con uso informado. No son una factura. |

Las altas dinámicas se generan ejecutando los registros del visor con `node scripts/vistas_dinamicas.cjs`. Versiona la salida junto con el cambio. El servidor consume el JSON y no necesita Node. Las pruebas comparan conjuntos completos de identificadores y paginación. Los datos locales cargados por el usuario no se suben al consultar el inventario.

## Límites de la conversación

El chat general transmite el encuadre WGS84, zoom y selección. El servidor valida los identificadores. El encuadre no es la ubicación del usuario. La memoria conserva hasta seis mensajes acotados, con un presupuesto de 32 KiB por petición. Si la selección por sí sola resulta demasiado grande, se omite y el asistente pide contexto. El modelo recibe hasta 80 identificadores con una marca de muestra parcial. La pregunta directa sobre capas activas usa la selección recibida sin ese recorte.

El chat de zona distingue los cruces del servidor y los recuentos del navegador. Se transmiten hasta 128 capas activas con su total original. El servidor conserva los vértices y fija el perímetro, el periodo y la capa elegida. El modelo recibe hasta 25 fichas iniciales y puede hacer hasta tres consultas de 12 fichas con la implementación de `es.proyectos.buscar`. Si falla, queda el recuento determinista. Las fuentes omitidas no cuentan como cero.

Las 48 capas de referencia incluyen puntos y líneas. La rejilla de 0,1° reduce candidatos antes de la intersección exacta. La rejilla no determina la precisión de las geometrías. Los registros de accesos, estaciones, andenes y paradas son unidades distintas. No sumarlos para estimar viajeros. Los periodos de actuaciones no convierten una foto de equipamientos en una serie histórica.

## Comprobación y relevo

- Ejecutar `node scripts/vistas_dinamicas.cjs --check`, `python -m unittest discover -s scripts -p 'test_*.py'` y `python scripts/mcp_openinfra.py --test`. Instalar la versión de OR-Tools del Dockerfile para comprobar el reparto.
- Ejecutar `python scripts/prueba_contexto_visor.py` con Playwright y Chromium. La variable CHROMIUM permite indicar un binario local.
- Después de publicar, usar `python scripts/monitor_mcp.py` y contrastar el inventario del servidor con la selección del navegador. Probar también el proveedor del modelo con una consulta sobre una segunda página de resultados.
- En la revisión local sobre 18dc29e se comprobó el rectángulo de Madrid entre (-3.72, 40.40) y (-3.66, 40.46). Los 2.629 registros coincidieron en ambos motores. La primera consulta tardó 7,98 s y las siguientes 34 y 38 ms en este entorno. No es una garantía de latencia en producción.
- El diagnóstico de procedencia sigue degradado. Las fechas, licencias y referencias se deben verificar en origen. El cambio no altera las descargas, las huellas ni el estado de licencias.
- Para revertir, retirar conjuntamente el cambio de código, el manifiesto generado y las pruebas de esta revisión. No requiere migraciones.
