# Índice de fuentes (catálogo CKAN y nacional)

> Esto es el índice de las **fuentes** que alimentan el catálogo, no el de la documentación.
> El mapa de lo escrito está en [`INDICE-DOCUMENTOS.md`](INDICE-DOCUMENTOS.md).

En [el catálogo](../catalogo.html#fuentes), elige Fuentes externas. Busca «certificados eficiencia» y abre el desglose por municipio. Para las capas ya integradas utiliza Capas del visor o `es.datos.catalogo`.

## Consulta MCP

| Herramienta | Argumentos | Respuesta |
|---|---|---|
| `es.fuentes.buscar` | `{"portal":"cam","filtro":"certificados eficiencia"}` | Fichas y metadatos |
| `es.fuentes.buscar` | `{"id":"cam:registro_certificados_eficiencia_energetica","formato":"CSV"}` | Enlaces de descarga |
| `es.fuentes.buscar` | `{"portal":"madrid","filtro":"bicimad","limit":5,"offset":0}` | Copia siguiente a offset hasta recibir null |
| `es.madrid.certificados` | `{"codigo":"28079"}` | Registros por letra de consumo y emisiones en Madrid capital |

Los portales [autonómico](https://datos.comunidad.madrid/) y [municipal](https://datos.madrid.es/) publican mediante CKAN. Cada ficha conserva el enlace de origen y su declaración de licencia. Comprueba los términos y la fecha del recurso concreto antes de reutilizarlo. Una ficha puede coincidir con una capa o incluir series de otras zonas. El portal de origen no garantiza cobertura territorial. Los formatos son los declarados. La búsqueda utiliza título, identificador, organismo y hasta ocho etiquetas breves. Los enlaces no se prueban uno a uno.

## Certificados energéticos

[Registro CEEE de la Comunidad de Madrid](https://datos.comunidad.madrid/dataset/registro_certificados_eficiencia_energetica) · CC BY 4.0. El agregado cuenta filas del CSV 2026 por cal_norenovglobal y cal_co2global. Las fechas individuales pueden corresponder a otros años. No deducir viviendas únicas, edificios ni porcentajes del parque inmobiliario. El total incluye filas sin municipio identificable. Se normalizan mayúsculas, signos, tildes y artículos pospuestos del atlas de 179 municipios. Se omiten los municipios sin coincidencias. Las letras ausentes o inválidas se separan en sin_dato. Solo se publica el agregado con la huella SHA-256 del CSV. No se publican direcciones.

## Operación

Ejecutar en un checkout de trabajo `python scripts/indice_fuentes.py` y después `python -m unittest scripts.test_indice_fuentes`. Revisar cambios de licencias, caídas de cobertura, filas sin asignar y fechas antes de publicar juntos los tres JSON de indice/. Reiniciar el MCP para vaciar la caché. No hay cron nuevo. El generador rechaza páginas repetidas, cambios de total y ausencia del recurso CEEE 2026 antes de escribir. Al cambiar de ejercicio revisar el esquema y añadir una serie independiente.

Para ampliar a otra administración CKAN, revisar primero licencia, paginación y estructura de recursos. Añadir su URL y código estable en PORTALES, el filtro en el generador del catálogo y el esquema y descripción MCP. Para otros formatos implementar un adaptador que produzca la misma ficha y probarlo contra la fuente. No atribuir datos nacionales a un municipio sin una clave o geometría comprobable.

## España y Catastro

El filtro España del catálogo y `es.fuentes.buscar` con `{"portal":"es"}` consultan la selección revisada en [nacionales.json](../indice/nacionales.json). Incluye directorios y servicios de ámbito nacional o internacional aplicables en España. La presencia en el índice no acredita cobertura de cada municipio, disponibilidad actual, permiso de redistribución ni integración como capa. Las fichas nacionales sin fecha de modificación llevan un valor nulo. La fecha del índice CKAN solo corresponde a los portales madrileños.

| Consulta | Resultado |
|---|---|
| `es.fuentes.buscar` con `{"portal":"es","formato":"ATOM"}` | Directorios catastrales |
| `es.fuentes.buscar` con `{"id":"es:catastro-edificios","filtro":"Madrid"}` | Servicio de la gerencia de Madrid |
| `es.madrid.ficha` con `{"codigo":"28079"}` | Tres enlaces ZIP en objeto.catastro junto al código catastral 28900 |

La selección nacional se edita por separado del refresco CKAN. En los recuentos generales se cuentan sus accesos principales. Las entradas territoriales de los ATOM aparecen al abrir cada directorio en el MCP y se paginan aparte. Para regenerarlas, ejecutar `python scripts/catastro_indice.py` y después `python -m unittest discover -s scripts -p 'test_indice_fuentes.py'`. Revisar cambios de dominio, cobertura y equivalencias antes de publicar. El generador comprueba tres directorios estatales y tres de Madrid, incluidos enlaces forales cuando los ofrece la fuente. Solo publica el índice de enlaces. Los ZIP no se descargan al navegar.

Los nombres de Madrid se cruzan con el atlas INE tras normalizar artículos, acentos y signos. El único topónimo truncado se resuelve explícitamente para Gargantilla del Lozoya y Pinilla de Buitrago. La generación se interrumpe si falta algún municipio, hay duplicados o no coinciden los códigos catastrales entre productos. El ayuntamiento y la gerencia catastral pueden usar identificadores distintos.

En la revisión de diciembre de 2026 se detectaron bloqueos al consultar el NAP y respuestas 503 en CNIG y SICA. El [aviso de AISStream](https://aisstream.io/) indica que ya no hay altas y anuncia el cierre del servicio para el 31 de diciembre de 2026. No se debe usar esta referencia como garantía de un flujo disponible.
