# Proyectos e inversiones

Desde Más → Proyectos se consulta una muestra parcial. La primera carga contiene 507 identificadores de PLACSP y 512 versiones entre el 30/12/2026 y el 01/01/2027. Las fichas verificadas del BOE son cuatro proyectos con cinco publicaciones de 2022–2026. El radar separa 40 candidatos de tres sumarios. No hay equivalencia automática entre un anuncio, un contrato y una obra.

## Almacenamiento y lectura

Git conserva el código, el diccionario NUTS y las muestras iniciales. La importación y el servicio escriben solo en $DATOS/proyectos/v1.sqlite3. El servidor de NaN usa el volumen local DATOS. Comprobar persistencia tras reiniciar antes de ampliar el histórico. Una instancia de escritura y disco local con bloqueo SQLite. Evitar montajes de red. Sin DATOS, MCP utiliza una copia temporal por proceso y el actualizador está desactivado.

La tabla versiones conserva cada publicación por fuente, identificador y hora UTC de actualización o fecha de publicación BOE. actuales apunta a la última versión de cada grupo y cuenta las anteriores. En el BOE verificado se agrupa por entidad y expediente cuando existen. Cada lectura ve una instantánea coherente gracias a la transacción y WAL. La búsqueda usa FTS5 de trigramas cuando está disponible. Con términos cortos, caracteres comodín o sin FTS5 se busca literalmente con instr y el coste puede crecer linealmente.

GET /api/proyectos?fuente=placsp&nuts=ES300&limite=12 devuelve fichas, sectores y recuentos por territorio antes del filtro geográfico. Para una ficha se usa historial con el valor grupo codificado e inicio para paginar de 25 en 25. MCP es.proyectos.buscar comparte consultar y admite fuente (placsp, boe o radar), buscar, sector, nuts, hito, inicio y limite (máximo 25). GitHub Pages utiliza la muestra estática si la API devuelve 404. La caída de la base se indica como error.

## Captura y recuperación

El proceso de NaN comprueba cada 15 minutos desde las 06:35 UTC si falta algún canal. El control de avance se confirma junto con las filas del canal. Las descargas se hacen fuera de la transacción. BOE revisa hasta siete días pendientes por ciclo, omitiendo domingos. PLACSP solapa dos días y sigue la paginación hasta ocho páginas por canal. Si se agota el límite, no avanza el control. Para recuperar un hueco, aumentar temporalmente PROYECTOS_PAGINAS y ejecutar el módulo diario. No se procesan retiradas ATOM. Desactivar la captura con PROYECTOS_ACTUALIZAR=0 y reiniciar para servir en modo consulta.

    export DATOS=/data
    python -m scripts.actualizar_proyectos
    python scripts/proyectos_placsp.py archivo.atom historico.zip
    python scripts/proyectos_boe.py 2025-06-18 2025-06-20 2026-02-26
    python -m unittest scripts.test_proyectos scripts.test_chat_router

Los ZIP se procesan por miembro ATOM, con una transacción por fichero y reimportación idempotente. El histórico no se reconstruye solo a partir de Git. Antes de migrar o desplegar, copiar con sqlite3.Connection.backup a almacenamiento independiente y verificar PRAGMA integrity_check en la copia. Para restaurar, detener el servidor, conservar la carpeta anterior completa con WAL y SHM fuera de la ruta activa y colocar la copia verificada como v1.sqlite3 en una carpeta nueva. Verificar recuentos y marcas de control antes de reactivar el proceso.

## Procedencia y límites

- [AEBOE](https://www.boe.es/datosabiertos/api/api.php). La fecha corresponde a la publicación. Revisar originales antes de promover candidatos a proyectos.json. Importes en euros según concepto. No sumar versiones ni inferir IVA o avance físico.
- [PLACSP](https://contrataciondelestado.es/). Canales 643 y 1044 utilizados también en Mayimai. Obras y CPV 45, 712 a 715. Presupuesto en euros sin IVA. No se infieren adjudicaciones.
- [Eurostat GISCO NUTS 2021](https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_20M_2021_4326_LEVL_3.geojson) © EuroGeographics. El mapa se carga al desplegar y utiliza RealizedLocation con NUTS 3. La ubicación exacta de la obra queda sin determinar. Revisar condiciones de uso antes de explotación comercial.

## Medición local del PR 85

Medianas de siete consultas en caliente sin red ni arranque. Comparación de consultar con el commit 3890a3f. Se añadieron en una base temporal 50.000 copias cíclicas de las filas PLACSP con identificadores sintéticos únicos. Sin datos simulados en el repositorio. Con 50.507 expedientes, la consulta general pasó de 1382 a 4,46 ms, ES300 de 978 a 1,79 ms y la búsqueda de autopista de 1900 a 10,48 ms. La API con agregaciones tardó respectivamente 20, 24 y 47 ms. La base con índices ocupó 123,4 MB. Medir carga real y crecimiento de disco antes de ampliar cobertura. No extrapolar a millones de registros.

## Histórico bajo demanda

El visor, /api/proyectos y es.proyectos.buscar aceptan periodo con valores de texto 12, 24 (predeterminado), 60 y todo. Se cuentan meses naturales desde hoy en UTC, con fecha de corte inclusiva. En PLACSP cuenta la actualización y en BOE la fecha publicada. Los filtros y recuentos se limitan al periodo y la búsqueda ignora textos de versiones anteriores al corte. Abrir la ficha recupera todas las versiones del expediente. Para localizar proyectos sin actividad reciente seleccionar Todo el histórico o pasar periodo=todo. La muestra estática conserva estos filtros en el navegador. El archivo completo sigue disponible en el volumen sin caducidad automática.

## Zonas y preguntas

En PLACSP se seleccionan varias zonas de ejecución desde el mapa o el desplegable. Para quitar una zona se pulsa su etiqueta. La API y MCP admiten nuts=ES300,ES130 (unión de códigos exactos sin duplicados), sector, hito y palabras en cualquier orden dentro de una misma versión. El mapa muestra el recuento antes de seleccionar zonas. La cobertura del BOE se consulta por texto. En NaN el formulario envía la pregunta y los filtros al chat al pulsar Preguntar. La traza indica qué consulta realizó el modelo. En Pages solo hay filtros sobre la muestra local.

## Mi zona

Mi zona usa el mapa del visor. Desde Proyectos se vuelve al visor para dibujar. El contorno queda en memoria y se puede recuperar el trazo original si se han corregido cruces. En Activas aparecen las capas seleccionadas. Al analizar se cuentan en el navegador las geometrías cargadas que cortan el polígono. Repite el análisis tras cargar más datos. No hay recuento para imágenes sin geometría local. Al preguntar se envían nombre, estado y recuento de las primeras 24 capas activas. Estos datos del visor no se suman a las 32 fuentes de referencia del servidor.

POST /api/proyectos/zona admite poligono como anillo simple WGS84 de 3 a 120 pares [longitud, latitud]. Se comprueban inclusiones, borde y cruces, también en líneas multipartes. Un tramo que atraviesa la zona se cuenta aunque sus extremos queden fuera. Se devuelve la geometría publicada completa. Los importes corresponden a actuaciones completas. La selección no mide beneficiarios ni impacto. La herramienta es.proyectos.buscar con poligono utiliza el mismo cálculo. Los filtros de contratación provincial son incompatibles con el polígono.

Se consultan las capas existentes de Hermes (seguridad vial, tramos de carretera, actuaciones ferroviarias, obras y puntos CEF), restauración fluvial del MITECO, Cercanías de Renfe y sanidad del IGN. Consultar procedencia y licencias en el catálogo por identificador. Los puntos CEF se contabilizan aparte. En seguridad vial se conserva la última versión de cada referencia y posición. El periodo por defecto de 24 meses usa fecha de referencia del registro o fin/inicio declarado en restauración fluvial. Mostrar todo el histórico para incluir fichas antiguas o sin fecha. Los equipamientos no están sujetos a ese corte.

La pregunta se resuelve en servidor con los mismos filtros y polígono recalculados en cada turno. Al modelo se envían los recuentos, hasta 25 fichas priorizadas por términos de la pregunta y contexto conversacional acotado, sin geometrías. Si no responde se muestran recuentos directos. El historial se reinicia al cambiar zona o filtros. Para probar sin red, ejecutar python -m unittest scripts.test_zona_dibujada scripts.test_proyectos scripts.test_chat_router.

En Ciudad Real y el resto de España, Datos muestra los recuentos por capa aunque el visor arranque vacío. A las ocho fuentes iniciales se suman 24 inventarios de transporte, agua, energía, medio ambiente y equipamientos. Los identificadores y ficheros están en CAPAS de scripts/zona_dibujada.py. Las fuentes omitidas se separan de los ceros. Cada página alterna capas para repartir los 25 marcadores. Seleccionar una categoría filtra mapa, fichas y conversación. Una instalación puede figurar en varias fuentes. Las cifras cuentan registros, no activos únicos.

En Capas se puede buscar en el catálogo del visor, activar o quitar una capa y repetir el análisis tras la carga. La presencia en el catálogo no implica cobertura del polígono. Los recuentos de capas añadidas dependen de la geometría descargada, los filtros y el zoom. Las capas automáticas se consultan en el servidor sin descargar sus GeoJSON nacionales al móvil.

La sugerencia «¿Qué capas tienen datos aquí?» devuelve directamente la cobertura calculada por el servidor, sin pedir al modelo que cuente categorías. Las demás preguntas reciben los totales de cobertura calculados.
