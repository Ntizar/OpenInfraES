# MCP — comparativa y lo que hay que hacer

Auditoría de los dos referentes (comovaespana.es/mcp y spainos.com) y las acciones que abren
OpenInfraES como servidor MCP completo.

> **16-dic-2026**: el MCP de ¿Cómo va España? ya está federado en OpenInfraES con dos puertas,
> `es.espana.catalogo` y `es.espana.consultar` (54 herramientas, 683 indicadores). Ver
> [COMO-VA-ESPANA.md](COMO-VA-ESPANA.md). La auditoría de abajo es anterior a esa federación.

## ¿Cómo va España? — comovaespana.es/mcp

Servidor MCP público (Streamable HTTP, sin clave) con **32 herramientas** y **270+ indicadores**
(hoy 54 y 683).
Mide cada dato con su serie oficial (código de serie, organismo, fecha, estado provisional/avance/
definitivo, revisiones, publicación histórica `publicado_el`, rupturas de definición).

### Herramientas que miden

| Herramienta | Qué devuelve |
|---|---|
| `resumen_de_espana` | Datos consolidados (paro, PIB, inflación…) de un municipio, provincia o comunidad |
| `consultar_indicador(indicador, desde, hasta, max_puntos, publicado_el, imagen)` | Serie completa de un indicador + gráfico (MCP App `ui://`) |
| `consultar_territorio(lugar, tipo, indicador, desde, hasta)` | Datos de un municipio/provincia/CCAA para un indicador |
| `comparar_territorios(indicador, nivel, orden, limite)` | Clasificación por CC, provincias o municipios |
| `comparar_presidentes(indicador)` | Balance de mandato por presidente (con filtro por área/valoración) |
| `balance_presidente(presidente)` | Métricas de un gobierno: PIB, paro, inflación, deuda |
| `proximas_publicaciones(dias, indicador, fuente)` | Calendario de próximos datos oficiales |
| `ultimos_datos(dias, limite, territorio, tipo)` | Los datos publicados recientemente |
| `gobierno(ver, consulta, desde, limite)` | Composición y cronología |
| `congreso_de_los_diputados` | Escaños y grupos |
| `buscar_leyes(consulta, materia, tipo, año, gobierno, estado, limite)` | Leyes vigentes y derogadas |
| `presupuestos_del_estado(año, ver, partida, limite)` | Partidas del PGE |
| `titulares_de_prensa(consulta, tema, medio, limite)` | Noticias y su orientación |
| `datos_a_fondo(tema, consulta, limite)` | Apartados temáticos largos |
| `glosario(termino)` | Definiciones oficiales |
| `parametros_oficiales(parametro, grupo)` | IPREM, salario mínimo, IRAV, IRPH… |

### Proveniencia (lo que OpenInfraES no tiene hoy)

- `codigo_serie` + `enlace` al organismo para verificar la cifra (INE, Eurostat, Banco de España, BOE).
- `estado`: "provisional", "avance" o "definitivo".
- `publicado_el` (time travel): la serie tal como estaba un día dado.
- `historial_publicacion`: cada revisión que hizo la fuente, con fecha.
- `ruptura_definicion`: aviso cuando la serie cambia de base, metodología o definición.
- `como_citar`: línea lista para pegar en una respuesta académica o periodística.
- MCP App `ui://…grafica.html` que pinta la serie con selector de años.

## SpainOS — spainos.com

"El sistema operativo de datos de España" (Next.js, deploy propio). No tiene MCP pero sí
**30 endpoints JSON** (todos `/api/atlas/<capa>`), cada uno devolviendo un GeoJSON con `properties.ficha`,
`properties.lines` (texto legible), `properties.href` (enlace a la ficha) y `properties.foto` (imagen).

### Capas que tienen (38 ids en `/api/atlas/*`)

La fuente solo se anota cuando **la propia respuesta lo dice**; el resto queda sin comprobar.

| Capa | Fuente según la respuesta | En OpenInfraES |
|---|---|---|
| aviones (vuelo en directo) | no la declara (hex ICAO = ADS-B) | ✗ — OpenSky responde 200 desde la VM |
| barcos (vivo) | no la declara | ✗ |
| trenes (cercanías, vivo) | no la declara (uid Renfe + retraso) | ✅ parcial: GTFS-RT Renfe |
| trenes-ld | no la declara | ✅ parcial: `nap-ave` + GTFS-RT |
| webcams / webcams-imagen | **HispaCams** (campo `author`) | ✗ |
| satélites | **CelesTrak** (dice «elementos de CelesTrak») | ✗ |
| fauna (48 h) | **iNaturalist** (CC BY-NC, con foto y ©) | ✗ |
| gnss | respuesta vacía en la prueba | ✗ |
| pecios | no la declara | ✗ |
| radares | no la declara («Radar fijo», id numérico) | ✗ |
| incendios (24 h) | no la declara | ✅ `incendios-activos.py` (NASA FIRMS) + `incendios-effis` |
| terremotos | no la declara | ✅ `sismos.py` (7 días) + `alertas-gdacs` |
| aire | no la declara | ✅ `calidad-aire-vivo.py` + capas MITECO |
| incidencias · cámaras · recarga | no la declara | ✅ DGT (`dgt-incidencias`, `dgt-camaras`, `dgt-electrolineras`) |
| embalses (llenado) | no la declara | ✅ `embalses` (Boletín Hidrológico MITECO) |
| centrales-eolica/solar/hidraulica/termica/nucleares, red-electrica | no la declara | ✅ `plantas` (OSM+REE/ELECTRA) + `l400`/`l220` + ESIOS/ENTSO-E |
| aeropuertos · puertos · estaciones · gasolineras · militar · policia · sedes | no la declara | ✅ en parte (`aeropuertos`, `puertos`, `terminales-*`, IGN) |
| poblacion · renta · fecundidad · esperanza-vida · crecimiento-vegetativo | no la declara | ✅ en parte (`municipios` INE, `es.geo.renta`) |

**Lo que se puede copiar de aquí**: el patrón de respuesta (`title` + `lines` legibles + `href` a la
ficha + `foto`) y cuatro capas que no tenemos y cuya fuente sí declaran (webcams, satélites, fauna)
o que podemos sostener sin clave (aviones, vía OpenSky).

### Patrón de respuesta útil para OpenInfraES

Cada capa devuelve:
```json
{
  "properties": {
    "title": "Título legible",
    "lines": ["Línea 1", "Línea 2"],
    "href": "/transporte/trenes",
    "foto": "icono"
  }
}
```
El bloque `lines` es lo que un asistente lee para contestar en natural. Ya lo tenemos en la
ficha del visor pero no en las respuestas del MCP. Se puede añadir a la próxima.

## Lo que ya copiamos (esta edición)

- [x] **Servidor MCP público en `/mcp`** (POST JSON-RPC 2.0, Streamable HTTP, sin clave ni registro)
  sobre el mismo servidor que sirve el visor y el chat.
- [x] **Página `GET /mcp/`** con instrucciones para Claude, ChatGPT, Gemini, Claude Code,
  Cursor y VS Code.
- [x] **CORS y `OPTIONS`** abiertos.
- [x] **Lote (`batch`)**: el cliente puede pasar un array de peticiones y se resuelve uno a uno.
- [x] **Notificaciones**: se aceptan y se devuelven 202 sin cuerpo.
- [x] **Rate limit**: 120 peticiones/min/dirección (429 con `Retry-After: 60`).
- [x] **Procedencia sistemática**: cada respuesta lleva `meta.fuentes[]` con organismo, url,
  licencia, fecha del dato, edad y caducado; `meta.enlace` a la ficha del visor;
  `meta.como_citar` — línea lista para pegar.
- [x] **`titulo`** en el bloque de fuentes (el nombre humano del dato).
- [x] **README actualizado** con la URL del endpoint y la descripción del servicio.
- [x] **Autochequeo `--test` verde**: 28 herramientas, framing correcto, contenido verificado.

## Lo que falta (siguiente iteración)

| Prioridad | Qué | De dónde | Dificultad |
|---|---|---|---|
| P1 | **Aviones en vuelo** (OpenSky ADS-B) | spainos: `aviones` → OpenSky API | Baja — la API responde desde la VM (con UA) |
| P1 | **Radares fijos** | spainos: `radares` | Media — hay que localizar primero la fuente oficial y su licencia |
| P2 | **Satélites** (posición orbital) | spainos: `satelites` → CelesTrak TLE | Baja — datos estáticos, actualizable con cron |
| P2 | **Bicis públicas** (GBFS) | spainos: `bicis` → GBFS de cada ciudad | Media — múltiples fuentes, normalización necesaria |
| P3 | **Estadísticas (INE)**: paro, IPC, PIB, salario, deuda, población | comovaespana: `consultar_indicador` → INE Tempus3 API | Media/Alta — requiere mapeo de series, verificación de cada código |
| P3 | **MCP Apps**: gráficos por indicador (MITECO, INE, REE) | comovaespana: `ui://…grafica.html` | Media — librería de plantillas, no hay por ahora |
| P4 | **Webcams** | spainos: `webcams` → HispaCams | Media — scraping, cambio de fuente frecuente |
| P4 | **Fauna (iNaturalist)** | spainos: `fauna` → iNaturalist API v2 | Media — clave gratuita, filtrado por 48 h |
| P4 | **PCP** (Publicación de la Comunidad de Procedencia): página para prensa y centros educativos | comovaespana: sección propia | Baja/Media — HTML estático con datos y gráficas |

## Notas de la auditoría

### OpenSky funciona con User-Agent
El script `scripts/vuelos_aena.py` dice que «OpenSky devuelve 403» y se tiraba del worker `aena-mcp`
como alternativa. Medición del 4 de diciembre de 2026 desde la VM: `curl -A "OpenInfraES/1.0"` a
`opensky-network.org/api/states/all` con el recuadro de España devuelve **200** con ~330 aeronaves
en 0,23 s (dos peticiones seguidas, igual). La causa del 403 anterior no se ha confirmado: puede ser
el User-Agent o el límite anónimo de OpenSky (100 créditos/día). Antes de montar la capa hay que
medir el límite real y decidir si se pide cuenta (gratis) o se cachea poco.

### Catálogo vs visor: 275 capas vs 260
`datos/catalogo.json` tiene **275 capas** (lo que ve el MCP); el visor (`index.html`, `CAPAS`)
tiene **260**. Faltan 15 en el panel. No se ha comprobado por qué: puede ser zoom, grupo oculto o
capas que solo existen en el catálogo. Hay que mirarlo antes de decir que es un fallo.

### Radares: hay que comprobar la fuente
La respuesta de `spainos.com/api/atlas/radares` trae títulos tipo «A-30 · km 49,2» con provincia y
«Radar fijo», y un `id` numérico: parece un listado de DGT. **No se ha verificado de dónde lo
sacan.** Antes de copiarlo hay que localizar el fichero oficial (DGT open data o OSM) y comprobar
qué licencia tiene.