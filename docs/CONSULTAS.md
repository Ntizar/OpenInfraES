# Consultas con el servidor MCP

[Volver a OpenInfraES](../README.md)

## Servicios de imagen

En `es.capa.lista`, consulta `protocolo` para distinguir WMS de ArcGIS REST. Por compatibilidad, el visor utiliza el mismo tipo interno de dibujo para ambos.

| Ejemplo de filtro | Protocolo | Dirección | Identificador |
|---|---|---|---|
| `ines-masa` | WMS | `url_wms` | `wms_capa` |
| `hermes-titularidad` | ArcGIS REST | `url_arcgis` | `arcgis_capa` |

Una subcapa de ArcGIS puede tener índice 0. Si falta el recuento de objetos, conserva el valor nulo.

## Conexión MCP

```bash
curl -sS https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"es.capa.agregado","arguments":{"id":"ciudad-cementerios","zona":"provincia de Burgos"}}}'
```

Con GET a la misma URL se abre la guía de conexión. El servidor es **JSON-RPC 2.0 stateless** (sin sesión, sin clave): se le habla con cualquier cliente MCP por HTTP, o a pelo con `curl`. Para la mayoría de los asistentes basta apuntar a la URL:

```json
{"mcpServers": {"openinfraes": {"url": "https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp"}}}
```

El [estado de las fuentes](https://openinfraes-ntizar-ntizar.apps.nan.builders/status/fuentes) recalcula la vigencia al consultar y separa fechas de referencia, descarga y restricciones. El contrato MCP v1 se ofrece en `/mcp/v1` y en `/mcp`. En tools/list se puede indicar limit (1–1000) y reenviar nextCursor como cursor con el mismo límite. Por defecto se conserva el listado completo. Se aceptan hasta 50 elementos por lote. Los tiempos y errores de MCP en /status se acumulan desde el arranque del proceso. No se incluyen argumentos de usuario en esos indicadores.

Para reproducir el ejemplo de viviendas cambia el cuerpo JSON del POST por el siguiente.

```json
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"es.movilidad.simular","arguments":{"berrocales":10000,"traslados":20,"servicios":3,"anio":2030,"dia_perfil":18}}}
```

Consulta `tools/list` para descubrir el contrato activo. En `es.capa.lista` usa `offset` y `limit` para recorrer el catálogo por páginas.

## Cómo lo usa un agente

1. **No adivinar la herramienta.** Si la pregunta no encaja en ninguna de la tabla, primero `es.puedo_responder`; dice si hay dato y con qué herramienta.
2. **Leer la procedencia antes de citar.** `es.datos.fuente` da organismo, licencia, fecha, método y SHA-256; `es.datos.salud` dice qué capas están caducadas o sin licencia cerrada.
3. **Mirar la respuesta, no solo el texto.** `result.isError`, `result.structuredContent`, `result.meta.frescura`, `result.meta.aviso` y `parcial`: si `parcial` es verdadero, la cifra no representa un total.
4. **Un cero no es un cero del mundo.** Un vacío suele ser cobertura de la fuente o competencia transferida (la DGT no cubre Cataluña ni Euskadi; el INE no publica todo por municipio). Se explica la ausencia, no se rellena.
5. **Citar con la fecha del dato**, no la de descarga. La vigencia la marca el TTL de la fuente.

| Quiero… | Herramienta |
|---|---|
| ver qué hay | `es.capa.lista`, `es.datos.catalogo`, `es.fuentes.buscar` |
| cruzar información en un punto o consultar un catálogo remoto | `es.geo.federada` |
| saber qué significa un campo | `es.capa.esquema` |
| contar, filtrar o listar objetos | `es.capa.consulta`, `es.capa.agregado` (con `zona` = provincia o comunidad) |
| saber qué hay a X km de un punto | `es.capa.cerca`, `es.visor.cerca`, `es.transporte.cerca` |
| la ficha de un municipio o territorio | `es.gis.ficha`, `es.geo.municipio`, `es.geo.renta` |
| Madrid (municipio, distrito, barrio) | `es.madrid.ficha`, `es.madrid.indicadores`, `es.madrid.comparar`, `es.madrid.trafico` |
| energía ahora (mix, precio, generación) | `es.energia.estado_ahora`, `es.energia.mix_tecnologia`, `es.energia.precio_cuarto_hora` |
| embalses y agua | `es.agua.embalses`, `es.agua.lagos`, `es.punto.inundacion` |
| transporte público, ruta o viaje | `es.transporte.ruta`, `es.transporte.nap`, `es.transporte.vivo`, `es.viaje.barato` |
| aforos históricos: IMD por estación, 1973–2024 | `es.aforos.buscar`, `es.aforos.serie`, `es.aforos.comparar`, `es.aforos.cobertura` |
| informe nacional de aforos: panel fijo, provincias, carreteras, pesados, cobertura y calidad | `es.aforos.informe` |
| indicadores del INE | `es.ine.resumen`, `es.ine.buscar`, `es.ine.serie`, `es.ine.territorio` |
| economía y política federadas | `es.espana.catalogo`, `es.espana.consultar` |
| mover el mapa, encender una capa o abrir una cámara | `es.visor.volar`, `es.visor.capa`, `es.visor.camara`, `es.visor.ruta` |
| exportar a CSV, GeoJSON o enlace | `es.exportar` |
| leer la guía, cómo citar o cómo incorporar un dato | `es.agente.guia` (temas: `empezar`, `incorporar`, `optimizar`, `datos`, `citar`) |

**Viajes.** Con `comparar: true`, `es.transporte.ruta` combina alternativas de transporte público, coche y, cuando hay datos del día y enlace por carretera, avión con alquiler estimado. Los tiempos incluyen las esperas desde el inicio solicitado. El chat intenta recuperar un cálculo pendiente hasta tres veces. En HTTP, si una ruta o búsqueda de precios tarda más de ocho segundos, el servidor devuelve `estado: pendiente`: se repite la misma consulta pasados cinco segundos. Los precios de Renfe y Ryanair dependen de su disponibilidad y pueden salir de una caché de hasta seis horas; Vueling no está integrada.

[Estudios de cobertura](../docs/ESTUDIOS-MCP.md) · [Viajes y límites](../docs/viaje-barato.md) · [Arquitectura MCP](../docs/MCP-FEDERADO.md) · [¿Cómo va España?, federado](../docs/COMO-VA-ESPANA.md)

## Consultas geográficas por zona

En el chat prueba «En 38.08, -0.96 consulta los recintos SIGPAC, la pendiente del terreno y la geología. Dibuja las capas disponibles». La misma operación está disponible por MCP.

```bash
curl -sS https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"es.geo.federada","arguments":{"capas":["sigpac-recintos","mdt","geode-50"],"lat":38.08,"lon":-0.96,"radio_m":75,"limite":5,"dibujar":true}}}'
```

| Fuente | Consulta disponible y alcance |
|---|---|
| IGN, CNIG e IDEE | Fondos PNOA y MTN, relieve, LiDAR de imagen, SIOSE, CORINE, núcleos, topónimos y MDT. El descubrimiento se limita a servicios configurados. |
| Catastro | Parcelas WFS en territorio de régimen común y mapas INSPIRE. El proveedor limitó la prueba externa del WFS. |
| SIGPAC | Recintos, cultivos declarados y elementos del paisaje por OGC API Features. Comprueba la campaña en origen. |
| MITECO | Agua, inundabilidad, vegetación y medio ambiente. Para periodos de retorno usa también `es.punto.inundacion`. |
| HERMES | Datos de transporte indexados e identificación de elementos por ArcGIS según escala y tolerancia. |
| IGME | MAGNA y GEODE a escala 1:50.000 por WMS, además de las capas geológicas del catálogo. |
| AEMET | Avisos activos en el punto con zonas de Meteoalerta. Una descarga de más de una hora se marca desactualizada. |
| Instituto Hidrográfico de la Marina | MBAR pendiente de acceso y revisión de las condiciones de reutilización. |

Usa `{"buscar":"SIGPAC"}` para localizar identificadores y `{"capas":["sigpac-recintos"],"descubrir":true}` para leer el catálogo del proveedor. Cada consulta admite cuatro capas y hasta 20 filas por página y fuente. Para continuar, pasa `siguiente` como `offset` de la capa correspondiente. Una coincidencia en el recuadro puede estar fuera del punto. Revisa `contiene_punto`, `parcial`, la fecha y el error de cada fuente antes de interpretar el resultado. [Ejemplos y límites](../docs/CONSULTA-GEOGRAFICA.md).

## Qué puedes construir con esto

- Un **informe de territorio** que cruce población, renta, paro y equipamientos de un municipio y cite cada cifra con su fuente y su año.
- Un **comparador electoral o social** entre provincias o comunidades con los datos federados del INE y de ¿Cómo va España?.
- Un **mapa** de evacuación o de riesgo: inundación por CP, fallas activas, sismos, incendios, embalses y carreteras.
- Una **app de movilidad**: paradas, horarios GTFS, rutas por carretera y viaje más barato con precios reales.
- Un **panel energético**: mix en vivo, precio por cuarto de hora, potencia instalada por provincia.
- Y lo que falte: **añadir una capa** nueva es un script y una ficha (`docs/INCORPORAR-DATOS.md`).

## Procedencia de las vistas sin ficha propia

El campo `procedencia` identifica el origen de una vista que depende de un servicio o de un producto local. Contiene la clase de acceso, la atribución publicada y la URL. En transporte también incluye los recursos usados por el visor. Por ejemplo, el ferrocarril emplea dos archivos de teselas según la escala y los arcos aéreos son geometrías generadas.

Una vista puede tener esta referencia y mantener `en_catalogo: false` en el índice. Antes de redistribuir datos, revisa la licencia del productor. La referencia por sí sola no acredita permiso de reutilización, vigencia o disponibilidad.
