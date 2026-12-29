# Madrid · comparación OD del 18 al 24 de marzo de 2025

Abrir `?estudio=movilidad&modo=od` o consultar `es.movilidad.od` con origen 7919, destino 7905 (ambos cadenas) y hora 8. El ámbito se limita a viajes con ambos extremos en los 21 distritos. Se incluyen viajes internos en la diagonal. No sumar esta matriz para estimar todas las salidas metropolitanas.

## Reproducción desde la raíz con Python 3.12 y gzip

- Ejecutar `python scripts/od_dias.py /tmp/od 2025-03-18 7`. Cada JSON conserva URL de Transportes, SHA256 y 441 series de 24 horas. Posición 21 × (distrito de origen − 1) + distrito de destino − 1. Correspondencia 28079DD a 79DD del CRTM por código distrital. Datos explotados del Ministerio de Transportes, viajes expandidos agregados y redondeados por hora. La ausencia de valor positivo queda nula y los totales incompletos no se publican. La media mar–jue no es una referencia anual ni controla calendario escolar o festivos. Cambiar fechas requiere actualizar también los selectores y la consulta MCP.
- Descargar [GTFS de EMT en CRTM](https://www.arcgis.com/sharing/rest/content/items/868df0e58fca47e79b942902dffd7da0/data) y ejecutar `python scripts/od_oferta.py /tmp/bus.zip`. Powered by CRTM · datos explotados. [Condiciones](https://www.crtm.es/licencia-de-uso/). El enlace cambia. Verificar SHA y vigencia antes de reemplazar. Calendario ordinario desde 05/12/2026 hasta 31/12/2027. LA+LJ lunes a jueves, LA+VV viernes, SA sábado, FE domingo. Sin excepciones. Cada expedición cuenta una vez por par con subida anterior a bajada, hora de primera subida posible módulo 24 en día de servicio. No sumar pares para obtener expediciones únicas. Cero indica ausencia de servicio directo en este GTFS. Límites CRTM simplificados, posibles errores en bordes.
- Aforos permanentes del Ayuntamiento de Madrid, CC BY 4.0, del paquete aforos-urbanos.json. Selección de estaciones por punto en polígono del origen. Medias por sentido de días válidos de 2025, no IMD oficial ni conteo de la fecha OD. No hay asignación de ruta, cuota modal, ocupación o calibración.
- Ejecutar `python -m unittest scripts.test_od_dias` y `node --check historico/movilidad.js`. Los ficheros originales permanecen fuera del repositorio. Revisión siguiente pendiente de calendarios, histórico GTFS coetáneo, aforos por fecha, municipios externos y otras redes.

## Indicadores entre distritos

El mapa de destinos conserva la diagonal. Las otras vistas excluyen internos. Se muestran los 10 primeros enlaces esquemáticos y hasta 25 filas. El CSV incluye la clasificación completa. El saldo es la diferencia entre entradas y salidas. Se indica cuántos de los 420 pares tienen todas las horas necesarias, sin imputar ausencias. Si faltan pares, los agregados son parciales. La escala de color se recalcula por vista y hora.

Consultar es.movilidad.od con vista atraccion, generacion, saldo, flujos o sin_directo, perfil laborable (martes a jueves) o día en minúsculas sin tilde, hora opcional de 0 a 23 y offset de página en filas. Sin vista, usar origen y destino. Ejemplo para el chat «Qué distritos de Madrid atraen más viajes a las 8». La ausencia de EMT directa se refiere únicamente a su calendario base posterior. Revisar otras redes y transbordos. El acceso a presión viaria abre el escenario independiente del sureste, no una asignación de los pares.

Relevo tras PR 58. Verificar despliegue con tools/list, tools/call, /api/chat y modo=od. Pruebas locales con python -m unittest scripts.test_od_dias scripts.test_chat_router. Pendientes las series coetáneas, aforos fechados y calibración multimodal.
