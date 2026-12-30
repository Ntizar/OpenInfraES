# Electricidad municipal por actividad

La capa electricidad-municipal-icaen usa el último año de la serie en kWh por municipio y sector. La ficha muestra seis campos. El color identifica la cobertura territorial. El CSV conserva el código INE como texto de cinco dígitos, el año y el código de actividad original. Las columnas confidencial e incluye_energia valen 1 cuando se aplica la observación. Un kWh vacío es confidencial. La falta de fila es ausencia de registro. No sumar sectores para reconstruir importes protegidos.

[ICAEN](https://analisi.transparenciacatalunya.cat/d/8idm-becu) · [Condiciones](https://administraciodigital.gencat.cat/ca/dades/dades-obertes/informacio-practica/llicencies/). Transformación de OpenInfraES con límites municipales del proyecto. El recibo registra el SHA-256 de origen, los años y el diccionario. Reproducir con python scripts/consumo_icaen.py y regenerar fuentes con python scripts/fuentes_visor.py en el checkout completo. Verificar el catálogo y el MCP antes de desplegar.

## Datadis

Ejecutar python scripts/datadis_agregado.py 13 2025-01 /ruta/privada/madrid.json con destino fuera del repositorio. Usa entrada oculta o DATADIS_USER y DATADIS_PASSWORD en el proceso. El token solo vive en memoria. Se consulta exclusivamente la API agregada de https://datadis.es/ por comunidad y mes. El 30/12/2026 la autenticación devolvió 200 y las consultas de datos válidas en formato devolvieron 500. Validar el esquema de respuesta con una descarga completa y revisar licencia antes de publicar. No hay serie nacional cargada.

El diccionario de Datadis separa residencial, industrial, servicios y sin especificar. No atribuir sin especificar a agricultura. Conservar municipio, fecha, tarifa, tensión, tipo de medida, distribuidor y discriminación horaria cuando estén disponibles. Mantener kWh, contratos y perfil horario separados. No sumar contratos entre días ni duplicar el total diario con sus horas. ICAEN y Datadis se superponen en Cataluña y sus clasificaciones difieren.

Pruebas con python -m unittest scripts.test_datadis_agregado. Quedan pendientes verificación de fuentes generadas, API, MCP, móvil y validar.yml. PR independiente del #65.

## Agua y electricidad · ampliación del 30 de diciembre

Se incorporan el histórico INE, la facturación de Canal de Isabel II, la red regional, las unidades de demanda agraria del Segura, SiAR y las zonas regables de interés nacional. Los CSV conservan las unidades y los marcadores de ausencia del productor. Los polígonos del INE usan el último año de cada serie. Ceuta y Melilla figuran juntas en las tablas autonómicas de agua. La tabla nacional por actividad no mide captaciones industriales propias. En Madrid, el cero facturado por Canal puede indicar ausencia de servicio. El desglose histórico de riego corresponde a diez comunidades en 2018.

Ejecutar desde raíz python scripts/agua_sectorial.py con GDAL y una caché vacía opcional. En un checkout completo regenerar fuentes_visor.py, catalogo.py, catalogo_ia.py, esquema_campos.py, ambitos.py y catalogo_html.py desde scripts. Validar con python -m unittest scripts.test_agua_sectorial y comprobar las huellas antes de publicar.

REE tiene una capa de enlaces por 19 territorios. Se comprobaron los doce meses de 2025 en cada uno. Los datos no se redistribuyen y el catálogo mantiene la restricción del productor. Para consulta privada, python scripts/demanda_ree_ccaa.py DIRECTORIO_EXTERNO. La demanda territorial no sustituye los consumos por sector. Datadis sigue sin una muestra agregada válida. El inventario y catálogo HTML del primer commit fallaron en CI por faltar la capa ICAEN. Se reconstruyeron ambos con el nuevo corte.
