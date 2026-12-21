# Relevo · PR 15 · base e67d948

Lectura inicial de las 12 ramas originales incluida main y 13 PR (12 cerrados y el #7 abierto). No se ha eliminado ninguna rama.

- Ya antecesoras de main · capas-visibles-20261214, codex/auditoria-provincial, codex/territorio-v1, codex/visor-unico, feat/viaje-barato, fix/controles-mapa y fix/visor-movil.
- estudios-cobertura-mcp coincide en scripts con 2a263fc. Las tres capas de feat/caminos-naturales-dop y la actualización mensual están en main. No recuperar el trabajo antiguo de Actions por separado.
- datos-vivos es un canal de publicación independiente. Restauración ensayada en checkout aislado, 301 recibos examinados. No se ha ejecutado un ciclo de descargas en la VM.
- mejora/fichas-y-capas (#7) se adapta sin importar revision/index.html. Se recuperan los scripts, la ficha y las series. SignA es experimental. No se han publicado equipamientos nuevos.

## Reproducción

Ejecutar scripts/series_lagos.py --check con Python 3.12. Las ocho capas MITECO de 2020, 2021, 2022 y 2024 generan índices en indicadores/. Se comprueban huella, recuento, organismo, licencia declarada y dominio. Pendiente cotejo externo de términos. Agrupar por estación, parámetro y unidad, mínimo dos años, sin duplicados anuales y desplazamiento aproximado máximo de 100 m respecto al último punto. Sin interpolación. No sumar estas series al inventario de observaciones originales.

Pruebas locales de esta rama · 59 unittest, validación de datos, compilación, autochequeo de 45 herramientas y Chromium 390/820/1440 con Leaflet 1.9.4 local verificado por SRI. La prueba abre la ficha por función con datos reales y atributos de prueba. No cubre gestos ni un dispositivo físico. Ejecutar scripts/auditar_procedencia.py --json /tmp/fichas.json para reproducir los dos avisos de geometría en 170 capas puntuales.

El estado versionado es una foto y el artefacto de CI corresponde al SHA del run. Los datos vivos pueden diferir. Ver BACKLOG.md. Comprobar el resultado actualizado en el PR antes de asumir un despliegue.

## Reversión

Conservar la versión previa en NaN. Si falla el despliegue, restaurar esa imagen o revertir el commit de integración en una rama de main con git revert (añadir -m 1 si es merge), pasar CI y fusionar. No reescribir main. Para datos, regenerar el paquete desde la última versión validada y publicar como nuevo commit del canal. Contrastar /api/salud, /api/mcp, /estado.html, visor y descargas.

## Particiones del visor

Patrimonio IGN declaraba 108 partes sobre 66 rutas. El fichero base coincide con su SHA previo. Se han reconstruido 42 partes con 2.003 elementos antes sobrescritos. Las 66 anteriores conservan sus bytes. El test compara todos los atributos y geometrías con multiplicidad contra el original (20.116 elementos). Solo se ha recalculado el recibo de esta familia. scripts/auditar_capas.py resuelve los índices y deja 23 GeoJSON candidatos para clasificar, entre ellos originales simplificados, inventarios oficiales y derivados. No eliminarlos automáticamente.

Chromium con ancho de 390 px y eventos táctiles, comparando el HTML de e67d948 con esta rama sobre el mismo servidor local, hizo dos peticiones a fuentes.json y dos a catalogo.json en el arranque anterior y una por fichero tras consolidar. La prueba adicional con pedirParte leyó 108 rutas y 20.116 registros con los recuentos del índice. Se verificó HTTP 206. No se midió tiempo de carga en red móvil.

## Incidencia del primer refresco tras el PR 15

El run 50264595299 se detuvo antes de publicar. scripts/agregados.py reemplazaba agregados.json, que también contiene las huellas de cinco CSV generados por agregar.py. El refresco de indicadores conserva ahora las huellas anteriores bajo bloqueo y con escritura atómica. No genera firmas nuevas. Reproducción en checkout aislado con la publicación 54aed9c de datos-vivos. Probar también el caso de CSV alterado. La verificación previa sigue siendo obligatoria.

## 18 de diciembre · directorio de procedencia

En estado.html?capa=aforos se puede consultar el detalle. El servidor y es.datos.fuente comparten scripts/estado_fuente.py. La vigencia usa el TTL del catálogo activo. La huella comprueba el archivo base para la revisión atendida, no la disponibilidad externa ni la exactitud del contenido. En Pages se muestra una copia sin verificación en directo. Probar scripts/probar_fichas.py tanto con servidor_nan.Handler como con HTTP estático.

scripts/consumos_locales.py actualiza por separado agua y luz y conserva la serie anterior si una fuente falla o pierde cobertura. estado_fuentes registra el intento y la última descarga conocida. La fuente de electricidad sigue pendiente de sustitución oficial. No combinar indicadores autonómicos CNAE con los municipales.

## Directorio NAP · rama feat/nap-directorio sobre fd614ea

Revisar docs/nap.md. Pruebas locales de API, MCP, Chromium móvil y GTFS-RT sintético con dos fuentes. Base de 169 redes y 128 nombres, con 163 redes que tienen los tres índices. Pendiente comprobar NAP_API_KEY en el despliegue, contrastar el catálogo y la cobertura real de RT con los operadores. Los índices horarios dependen aún del pipeline externo. No publicar secretos.

## Líneas NAP y paradas · feat/nap-rutas sobre 6402dc8

El índice 932 contiene 1.763 rutas ALSA. El pipeline de gtfs-espana registra shape_pts=0. El visor muestra la secuencia disponible y solo geolocaliza fichas con coordenadas. El directorio evita superponer paradas de ruta, todas y solo bus. Probar ?nap=ALSA y buscar 716 Valencia Onteniente. Para API y MCP usar vista=lineas, red=932, q=716 y después ruta con el identificador devuelto. Pendiente obtener trazados oficiales y credenciales NAP para ampliar la base parcial.

## NAP y chat de viajes · feat/nap-viajes sobre 62734cf

Acceso general desde Transporte y ?nap=. Sin accesos comerciales destacados. Pruebas a 375 y 1280 px con Metro de Madrid y consulta Sol → Atocha a mediodía. Se corrige el homónimo Sol en Granollers mediante las dos paradas en la misma secuencia. API y es.transporte.nap aceptan vista=directas con origen, destino y opcionalmente red, q, offset y limit (hasta 10 por página). Hay 163 redes cruzables por nombre y ocho índices de minutos por ruta en tp/indices.tar.gz. Las franjas por línea no acreditan sentido ni servicio en una fecha. Sin enlace empresa-red en la copia parcial. Comprobar la activación del catálogo autenticado en NaN.

## Índice de fuentes · base 8db9d2f

Rama feat/indice-fuentes-madrid. [Operación y límites](INDICE.md). Se mantiene independiente del PR abierto sobre generación eléctrica. Muestreo 19/12/2026 de los dos portales completos, 2.955 fichas y 16.151 recursos. De 148.881 filas CEEE, 13.778 sin asignar y 177 municipios con coincidencia. Pendiente revisar variantes municipales, ampliar años y contrastar el despliegue. Pruebas locales de 83 casos, 49 herramientas, buscador a 390 y 1280 px y fichas a 390, 820 y 1440 px. El diagnóstico general previo sigue degradado.

### PR 22 · objetos territoriales sobre 70b628f

La ficha usa ES:28:escala:codigo y mantiene los ceros iniciales. Para Madrid capital, distrito y barrio se puede navegar en ambos sentidos. El código municipal relaciona una instalación con su entorno, sin imputar indicadores del territorio a la instalación. El registro CEEE solo se enlaza al municipio. El cambio en el selector conserva el mapa y la exportación del elemento seleccionado.

El resumen de 331 territorios se regenera con madrid_series.py o python scripts/objetos_madrid.py. Publicar indice/territorios.json junto al atlas. test_atlas_madrid comprueba la concordancia y un límite de 50 KB. probar_fichas.py comprueba carga diferida y navegación en Chromium. La consulta en móvil se ha emulado, sin medir FPS en dispositivos físicos. No hay infraestructura 3D añadida.

### PR 22 · directorio nacional sobre 0ca4d00

El filtro es de es.fuentes.buscar incorpora 32 referencias y 48 accesos directos. Los tres directorios de Catastro añaden 167 entradas territoriales entre productos, con 537 enlaces ZIP en los 179 municipios madrileños. No se validó el contenido de cada archivo. Véase [operación del índice](INDICE.md) para regeneración y límites. 86 pruebas unitarias y pruebas Chromium a 390, 820 y 1440 px, incluido el acceso a los enlaces desde la ficha sin carga al inicio. Comprobar la actualización de NaN tras la fusión.

## Control del visor y generación eléctrica

Ejecutar python -m unittest discover -s scripts -p 'test_contrato_capas.py' y node scripts/test_visor_suelos.cjs. Las seis vistas gen-* reutilizan plantas.geojson. Mantener el filtro de igualdad simple reconocido por el MCP, la fuente base y la licencia restringida. No agregar los totales de estas vistas. Los WMS se consultan en el visor y quedan fuera del inventario de objetos.

### Inundaciones · 20 diciembre 2026

Rama feat/inundacion-cp desde f7a8a76. Consulta WMS independiente de capas activas. Ver README. Ejecutar python -m unittest scripts.test_inundacion y validar.yml. Pruebas puntuales del servicio en Zaragoza, Madrid y Valencia. Revisar tiempos y CORS al desplegar servidor antes de Pages. Pendientes validación nacional exhaustiva y delimitación postal. No confundir retorno, calado o cota de desbordamiento.
Actualización PR 27 · Registro en chat, WMS hasta zoom 19, umbral estático MDT con referencia elegida. Validar scripts.test_inundacion y scripts.test_chat_router. La captura de Zaragoza usa ortofoto y WMS T100 reales.

### Cartografía · continuación del PR 27

Base 6ae5b30. El comparador guarda vuelo y corte en el hash. Las capas WMS usan un panel Leaflet independiente de los filtros del fondo. scripts/mapas_espana.py resuelve nombres del visor para chat y MCP. Ejecutar python -m unittest scripts.test_mapas_espana scripts.test_inundacion scripts.test_chat_router. GetMap comprobado en muestras de Madrid y Zaragoza, SIGPAC usa /wms/ows 1.3.0. No se ha añadido Catastro INSPIRE por respuestas 503. Verificar de nuevo antes de incorporarlo. No contar campañas como cobertura nacional completa.

### Sismos 3D · base 60b1e02
Riesgo → Terremotos · 3D y evolución (sismos.html). EMSC-CSEM, bbox y condiciones de la capa sismos.
Se recuperó la última instantánea diaria de datos/sismos.geojson en main del 29/11 al 21/12/2026
y se aplicó scripts.sismos.archivar de antiguo a nuevo. 326 ID únicos del 22/11 al 20/12.
datos/hipocentros.json guarda por ID [UTC, lon, lat, z km EMSC, magnitud, región, tipo].
Publicar ese archivo junto al semanal en cada ejecución de scripts/sismos.py. No está en el
paquete horario de canal_datos. El visor combina ambos y prioriza el semanal.
Sin garantía de exhaustividad. No interpolar lagunas. Perfil proyectado O–E sin relieve.
Chromium 1440 y 390, 264 en zona inicial, 51 Canarias. Pendiente CI completa y comprobar producción.

Actualización PR #28 sobre 71ae73d. Sismos abre un diálogo desde acciones o Riesgo y conserva
Leaflet. Indicadores pasa a Capas → Territorio. Chromium local con Leaflet 1.9.4, sin teselas
externas, a 320, 390, 760 apaisado y 1366 px. Probados Madrid, Cantabria, filtro vacío,
alta y retirada de Población 2025, apertura y cierre de Sismos. Pendiente Safari físico y CI.

### Cartografía y fuentes · base f918954
En Fuentes se consulta indice/portales.json. Inventario de Listado Portales Open Data,
Ineco, Innovación 2027, páginas 5–33 según orden físico. 114 URL directas, con IDEAdif y
Network Rail completadas desde sus webs oficiales, y 15 búsquedas locales. El estado compara
host exacto sin www con datos/fuentes.json, después con indice/fuentes.json y datos/catalogo.json.
Es una foto fija, sin comprobación general de disponibilidad, licencia o API de terceros.
Priorizar IDEAdif, TENtec, Copernicus Land, EMODnet, OTLE y los portales autonómicos.

cartografia.js adapta 8 capas provinciales a datos/gis-provincia.geojson y clasifica 4 del IGME.
Los intervalos de color son decisiones de visualización. Para MIVAU se usan series comparables
con fecha explícita. Regenerar con python scripts/series_provinciales.py, revisando antes las
fechas de corte y etiquetas. Los agregados de Ceuta y Melilla no se reparten. Los cuatro totales
de CCAA uniprovinciales sin código provincial en VDP006 se asignan por nombre y equivalencia.
No utilizar los antiguos puntos de vivienda para comparar importes (error de decimales).
Pendiente reconciliar GeoJSON originales, fichas externas, API y MCP con estos cortes y verificar
unidades CNMC. En telecom solo se representa existencia de registro, no cobertura.
Probado node scripts/test_cartografia.cjs y Chromium local con las doce capas y leyendas,
sin teselas externas. Las pruebas del PR y publicación siguen a cargo del flujo del repositorio.

### Comparación QAFI · base 443f549
Riesgo permite activar simultáneamente sismos y fallas-qafi. En Sismos, trazas QAFI v4
en superficie y distancia epicentral al segmento más próximo por proyección local
equirectangular, aproximada, hasta 50 km. La comparación no implica causalidad.
Se distingue la precisión de los trazados, sin extrapolar planos en profundidad.
Chromium local, 201 trazas y 55 sismos semanales en mapa. En Granada y Alborán,
22/11 a 20/12 de 2026, 57 de 111 a 10 km y 35 a 5 km. Canarias sin comparación.
CI 50778605533 falló por TimeoutError de tarifas. Se devuelve aviso de proveedor sin
precios con el mismo contrato que una caída. Se mantiene la validación MCP.
