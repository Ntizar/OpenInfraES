# Series oficiales del Observatorio

La vista series.html puede servirse como archivo estático. Para reconstruir el corte se necesitan municipios-gasto.json de gasto.py y observatorio.html. Usar Python 3.12 con las dependencias de requirements.txt, curl, unzip y mdbtools. Trabajar en una copia limpia de historico/evaluacion. No versionar las bases de datos de entrada.

    python obtener.py
    python flujos.py
    python oferta.py
    python integrar.py
    python comprobar_series.py
    python unir.py

El último paso produce el HTML portátil. Los scripts reutilizan descargas completas por nombre. Guardar una copia de los originales antes de actualizar y retirar la caché en la nueva copia. Los CSV auxiliares de Hacienda empiezan por el año. Los enlaces GTFS e INE son dinámicos. Para otra fecha hay que actualizar los cortes de calendario, etiquetas, periodos y pruebas. Si los feeds ya no cubren la fecha se detiene el proceso. No se actualiza automáticamente en producción.

- Hacienda 2022–24. Solo entidades AA000 con liquidación consolidada. Cada ejercicio usa su población. El 441 se toma una vez por capítulo y no se suman los subprogramas. Los huecos se conservan. Se distingue el cambio de cobertura del cambio nominal en municipios comunes con partida.
- INE, tablas 49359–61. Son estimaciones mensuales en miles, convertidas a unidades. Las series incompletas no se anualizan. Último corte enero–octubre 2026.
- Transportes. Se conserva la zona de origen oficial, evitando dar viajes de la zona a cada municipio. Los tres martes son muestras distintas y la composición administrativa puede variar. Se redondea por origen.
- Renfe Data, CC BY 4.0, subidas y bajadas de 2018. Los códigos de estación se preservan por núcleo. El GTFS de Renfe y el de interurbanos del CRTM se tratan por separado. Las franjas no son una medida de ocupación.
- PSCP de Cataluña. Búsqueda por texto desde 2022, límite 50.000 registros, sin campos personales de adjudicatarios. Se descartan importes sin valor positivo interpretable. Se elige el primer registro por órgano, expediente y lote ordenado por fecha descendente. No hay extrapolación nacional, ni anualización o reparto territorial automático. Revisar la ficha y las modificaciones antes de usar un precio. Los enlaces y consultas se encuentran en obtener.py e integrar.py.

## Comprobaciones antes de actualizar

Las vistas conservan instantáneas de estudio versionadas. El canal vivo verifica y sirve ambos cortes. Los mapas de cálculo consumen los tres GeoJSON del catálogo a través de red-ferroviaria.js. Las series y los escenarios se regeneran por separado y no deben modificar ESTADO.json, recibos ni los conectores del visor. Las referencias al visor usan el parámetro t de la interfaz principal.

1. Reproducir el cálculo en un directorio aislado. Ejecutar gasto.py y observatorio.py antes de las órdenes anteriores. Las entradas estructuradas de ambos generadores proceden de municipios-gasto.json. No extraer datos del HTML.
2. Revisar origen, licencia, unidades, nulos, fechas, identificadores y diferencias de población y gasto. Para un nuevo corte actualizar las referencias en paquetes.py, comprobar_series.py y cortes.json solo tras reconciliar las diferencias. El resumen SHA-256 corresponde al JSON UTF-8 compacto antes de comprimir. No actualizarlo automáticamente.
3. Ejecutar comprobar_series.py y unir.py. Desde la raíz ejecutar python -m unittest discover -s scripts -p 'test_estudios_movilidad.py' y node historico/atlas.test.cjs. Probar las páginas en ambos temas y verificar el CSV. Los HTML se reemplazan por fichero después de comprobar el corte. Publicar las vistas y sus plantillas juntas en un PR.
4. Si cambia un proveedor GTFS, conservar la publicación anterior hasta disponer de todas las entradas compatibles. Los ficheros intermedios se pueden descartar y regenerar en una copia limpia. El repositorio conserva el último corte revisado, no un archivo completo de las fuentes externas.

Relevo de auditoría · El recálculo municipal incluye Cercanías y coincide con el atlas. Referencia con los datos del 28/12/2026 para Buitrago del Lozoya a 50 km/h, factor 1,30 y umbral de 30 minutos, 39 municipios y 19.600 residentes. El dato cambia cuando se actualiza el inventario.

## Relevo del canal de publicación tras el PR #56

Al crear vivo.zip se verifican plantillas, huellas y cobertura de ambos cortes. El manifiesto incorpora los recibos. Al activar la publicación se comparan con la imagen instalada y se exponen los JSON verificados en /datos/observatorio/{observatorio,series,estado}.json. Si la imagen va desfasada, coincide=false identifica el corte local. El visor funciona también con el HTML sin conexión.

La comparación mensual se descarga de las tablas 49359, 49360 y 49361 cada 24 h tras un éxito. Conserva los 53 pares de series y convierte miles a viajeros. Si falta un dato, retrocede el periodo o falla la descarga, se mantiene el último resultado con su fecha en /datos/observatorio/ine.json. En el primer fallo sin histórico solo se ofrece el corte revisado. La fecha de comprobación no cambia el mes estadístico. Contrastar /api/salud → publicacion.observatorio con datos_salud y estado.json.

Pruebas con python -m unittest scripts.test_cortes_observatorio y dos anchos de 375 y 1366 px. Las liquidaciones, horarios, contratos, viajes OD y aforos históricos requieren revisión de comparabilidad antes de cambiar cortes. No se recalculan automáticamente los supuestos económicos.
