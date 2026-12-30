# Comparación de capas y control de fuentes

Una URL identifica un acceso. Para saber si dos descargas contienen los mismos objetos se compara el contenido de cada edición.

## Auditar el repositorio

Desde la raíz con Node 20 o posterior:

```sh
node scripts/comparar-capas.cjs datos > informe.json
node --test scripts/test-identidad.cjs
node scripts/comprobar-siu.cjs
```

El primer comando recorre GeoJSON y GeoJSON comprimido con gzip. También admite rutas individuales de descargas de distintos proveedores. Lee un fichero cada vez. Revisa siempre los omitidos, incluidos ficheros de más de 64 MiB, colecciones vacías y respuestas marcadas como parciales. Una tesela o un fragmento solo se compara como archivo individual. No se descargan servicios externos.

## Interpretar los grupos

Se ordenan las claves de cada objeto y las representaciones de las entidades completas. Se calcula SHA-256 incluyendo CRS, coordenadas, identificadores, propiedades y multiplicidad. El enlace, la fecha y otros metadatos de la colección quedan fuera de la huella y se deben contrastar por separado. Sin CRS declarado se asume CRS84. No se reproyectan geometrías ni se redondean coordenadas.

- **contenidoIdentico** agrupa archivos que contienen los mismos objetos. Antes de consolidar, comprobar ámbito, edición, unidades, licencias y completitud.
- **mismaGeometriaOtrosAtributos** señala registros distintos sobre las mismas geometrías. Mantener como series o fuentes distintas hasta revisión.
- Un cambio de precisión, orden de vértices o identificador puede impedir una coincidencia. El resultado no certifica que las capas restantes sean diferentes.

## Tráfico

El selector DGC gestiona estaciones y tramos de 2015 a 2021. Para 2019 conserva dos enlaces por modalidad. Solo se consulta el segundo cuando falla el primero y hay una huella de la misma consulta principal en memoria. La clave distingue origen principal, año, modalidad, ventana y límite. Las pruebas caducan a los 30 minutos, con un máximo de 64 consultas por sesión. La alternativa debe coincidir con la huella completa. Los cambios de esquema o de ID la bloquean. Una cancelación o un exceso de objetos no dispara el respaldo.

La exportación indica la URL utilizada. Sin huella previa, en una zona nueva o sin Web Crypto, se mantiene accesible el enlace alternativo sin sustituir el resultado. No hay conmutación automática en el resto del catálogo.
