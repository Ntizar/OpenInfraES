# Comparación de capas y control de fuentes

Una URL identifica un acceso. Para saber si dos descargas contienen los mismos objetos se compara el contenido de cada edición.

## Auditar el repositorio

Desde la raíz con Node 20 o posterior:

```sh
node scripts/comparar-capas.cjs datos territorio > informe.json
node --test scripts/test-identidad.cjs
node scripts/comprobar-siu.cjs
```

El primer comando recorre GeoJSON y GeoJSON comprimido con gzip. También admite rutas individuales de descargas de distintos proveedores. Lee un fichero cada vez. Revisa siempre los omitidos, incluidos ficheros de más de 64 MiB, colecciones vacías y respuestas marcadas como parciales. Una tesela o un fragmento solo se compara como archivo individual. No se descargan servicios externos.

## Interpretar los grupos

Los ficheros que no superan la comprobación estricta se identifican solo por bytes y se excluyen del respaldo. Se registran las geometrías nulas y vacías para el diagnóstico y se excluyen esos grupos del respaldo. Se ordenan las claves de cada objeto y las representaciones de las entidades completas. Se calcula SHA-256 incluyendo CRS, coordenadas, identificadores, propiedades y multiplicidad. El enlace, la fecha y otros metadatos de la colección quedan fuera de la huella y se deben contrastar por separado. Sin CRS declarado se asume CRS84. No se reproyectan geometrías ni se redondean coordenadas.

- **contenidoIdentico** agrupa archivos que contienen los mismos objetos. Antes de consolidar, comprobar ámbito, edición, unidades, licencias y completitud.
- **mismaGeometriaOtrosAtributos** señala registros distintos sobre las mismas geometrías. Mantener como series o fuentes distintas hasta revisión.
- Un cambio de precisión, orden de vértices o identificador puede impedir una coincidencia. El resultado no certifica que las capas restantes sean diferentes.

## Tráfico

El selector DGC gestiona estaciones y tramos de 2015 a 2021. Para 2019 conserva dos enlaces por modalidad. Solo se consulta el segundo cuando falla el primero y hay una huella de la misma consulta principal en memoria. La clave distingue origen principal, año, modalidad, ventana y límite. Las pruebas caducan a los 30 minutos, con un máximo de 64 consultas por sesión. La alternativa debe coincidir con la huella completa. Los cambios de esquema o de ID la bloquean. Una cancelación o un exceso de objetos no dispara el respaldo.

La exportación indica la URL utilizada. Sin huella previa, en una zona nueva o sin Web Crypto, se mantiene accesible el enlace alternativo sin sustituir el resultado. 

## Recuperación en el mapa

| Origen | Qué se conserva | Condiciones |
|---|---|---|
| SIU | Enlaces de planeamiento, áreas urbanas y recintos | La huella debe coincidir con una respuesta completa de la misma vista. Los servicios alternativos pertenecen al mismo portal. |
| GeoJSON, partes territoriales y consultas vectoriales | Últimas respuestas en la memoria de la pestaña | Misma URL y parámetros, hasta cinco minutos, 128 entradas y 6 MiB de texto estimado en total. |
| Archivos GeoJSON del visor | Grupos revisados en datos/respaldos-locales.json | Si falla la descarga y no hay copia reciente, se comprueba la versión del visor y la huella de cada candidato. El aviso indica la ruta y la fecha del inventario. |
| Capas de teselas WMS y XYZ del panel | Hasta 24 imágenes de 65.536 píxeles o menos | La misma URL durante dos minutos. Un fallo sin imagen previa no se oculta. |

La copia de sesión no sustituye al proveedor fuera de la zona consultada. El manifiesto de archivos protege frente a la caída de un fichero, pero no frente a la caída del alojamiento completo. Los indicadores distintos que comparten objetos conservan su propio nombre y simbología. Las posiciones de trenes en tiempo real se excluyen del manifiesto.

## Revisar después de un refresco

El flujo de GitHub «Identidad de capas» se ejecuta en las solicitudes de cambio que afectan a sus rutas y admite ejecución manual. El informe identidad.json contiene huellas, registros sin geometría, archivos omitidos y grupos de coincidencia. El flujo no modifica el catálogo.

Antes de incorporar una pareja al manifiesto, contrastar edición, fechas, ámbito y condiciones de uso. Revisar cualquier aviso de huella desactualizada y retirar el grupo si deja de representar la misma edición. Al renovar el manifiesto actualizar su fecha, revisión y versión de datos. Una ruta alternativa con otra huella nunca se utiliza como sustituta de la registrada.

[Grupos encontrados en el inventario](auditoria-identidad.md)
