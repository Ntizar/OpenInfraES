# Tablas de movilidad de Madrid

Corte de 28 de diciembre de 2026. La fecha de referencia de cada indicador figura en la tabla. Los enlaces y las huellas SHA-256 de los ficheros de entrada están en cada JSON de historico/estudios. Los hitos y las fichas técnicas se contrastan manualmente con los enlaces de fichas.py.

## Actualización

Desde la raíz, en una copia de trabajo aislada con Python 3.12, shapely, pyproj y openpyxl, exportar INSUMOS con la ruta de un directorio temporal vacío fuera del repositorio. Copiar allí manifest.json y descargar los recursos de ese diccionario con el nombre de la clave. Los recursos dinámicos pueden cambiar. Comprobar cada huella y edición antes de comparar resultados. No publicar los ficheros de encuesta ni datos de vehículos individuales. Usar un directorio nuevo en cada ejecución para no reutilizar extracciones previas.

Ejecutar con Python los scripts de scripts/estudios en este orden.

1. encuestas.py cruza las hojas de viajes y etapas y calcula las matrices por hora.
2. horarios.py calcula tres cortes GTFS. Revisar las fechas de servicio si cambia el calendario.
3. ciudad.py, territorio.py y tiques.py agregan datos municipales y regionales.
4. fichas.py recoge hitos y capacidades seleccionados. Revisar las fuentes antes de cambiar fechas.
5. indice.py reconstruye la lista de tablas.

Ejecutar python -m unittest scripts.test_tablas_movilidad. Conservar la edición anterior si cambia un esquema o faltan recursos. Los datos de EMT no incluyen octubre de 2025 y terminan en agosto de 2026 para la dotación. Las franjas H y M proceden del formato de 2022. Los viajes y etapas son estimaciones de encuesta. Los registros con menos de diez observaciones se suprimen en las matrices y en las agregaciones de tiques. No estimar ocupación real a partir de tiques, ni demanda local a partir de oferta.

## Atribución

[Powered by CRTM](https://www.crtm.es/) · datos explotados bajo la [LDA CRTM](https://www.crtm.es/licencia-de-uso/). Ayuntamiento de Madrid, EMT Madrid y Comunidad de Madrid, datos abiertos con atribución. Las fichas manuales identifican sus fuentes originales.
