# Electricidad municipal por actividad

La capa electricidad-municipal-icaen usa el último año de la serie en kWh por municipio y sector. La ficha muestra seis campos. El color identifica la cobertura territorial. El CSV conserva el código INE como texto de cinco dígitos, el año y el código de actividad original. Las columnas confidencial e incluye_energia valen 1 cuando se aplica la observación. Un kWh vacío es confidencial. La falta de fila es ausencia de registro. No sumar sectores para reconstruir importes protegidos.

[ICAEN](https://analisi.transparenciacatalunya.cat/d/8idm-becu) · [Condiciones](https://administraciodigital.gencat.cat/ca/dades/dades-obertes/informacio-practica/llicencies/). Transformación de OpenInfraES con límites municipales del proyecto. El recibo registra el SHA-256 de origen, los años y el diccionario. Reproducir con python scripts/consumo_icaen.py y regenerar fuentes con python scripts/fuentes_visor.py en el checkout completo. Verificar el catálogo y el MCP antes de desplegar.

## Datadis

Ejecutar python scripts/datadis_agregado.py 13 2025-01 /ruta/privada/madrid.json con destino fuera del repositorio. Usa entrada oculta o DATADIS_USER y DATADIS_PASSWORD en el proceso. El token solo vive en memoria. Se consulta exclusivamente la API agregada de https://datadis.es/ por comunidad y mes. El 30/12/2026 la autenticación devolvió 200 y las consultas de datos válidas en formato devolvieron 500. Validar el esquema de respuesta con una descarga completa y revisar licencia antes de publicar. No hay serie nacional cargada.

El diccionario de Datadis separa residencial, industrial, servicios y sin especificar. No atribuir sin especificar a agricultura. Conservar municipio, fecha, tarifa, tensión, tipo de medida, distribuidor y discriminación horaria cuando estén disponibles. Mantener kWh, contratos y perfil horario separados. No sumar contratos entre días ni duplicar el total diario con sus horas. ICAEN y Datadis se superponen en Cataluña y sus clasificaciones difieren.

Pruebas con python -m unittest scripts.test_datadis_agregado. Quedan pendientes verificación de fuentes generadas, API, MCP, móvil y validar.yml. PR independiente del #65.
