# Estudios de cobertura con OpenInfraES

Desde la raíz, ejecuta `python3 scripts/mcp_openinfra.py` como servidor stdio, con la ruta absoluta al script si el cliente arranca en otro directorio. En un cliente MCP pide «Compara el porcentaje de puntos sanitarios del IGN con una estación de autobuses a 500 m, 1 km y 5 km. Cita ambas fuentes y explica qué se cuenta».

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"es.estudio.cobertura","arguments":{"origen":"sanidad-ign","destino":"estaciones-autobus","radios_km":[0.5,1,5]}}}
```

Elige dos capas de puntos con fichero distinto mediante `es.capa.lista`. Para limitar el denominador añade `"filtros_origen":{"municipio":"Madrid"}` dentro de arguments. Se conservan destinos al otro lado del límite municipal. Comprueba los campos y posibles homónimos antes de filtrar.

Cada fila cuenta objetos de origen con uno o más destinos a distancia esférica inferior o igual al umbral. Los radios son acumulativos. Cada registro válido pesa uno, incluso si hay duplicados en origen. El resultado incluye hasta diez ejemplos sin destino en el radio máximo, en orden de fichero. El inventario puede tener lagunas o fechas distintas. Una estación no equivale a una parada ni garantiza servicio. Para reproducir el análisis conserva el commit, argumentos y meta.frescura de ambas capas.

Se admiten hasta ocho radios de 1 m a 100 km y 250.000 destinos. Si el cálculo supera el presupuesto de 25 segundos devuelve error. Para verificar el índice frente a búsqueda exhaustiva ejecuta `python3 scripts/test_estudio_cobertura.py`.
