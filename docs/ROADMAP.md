# ROADMAP — OpenInfraES

Hoja de ruta persistente del megaproyecto (plan del 16-dic-2026). **No repite
procedimientos**: esos viven en `ARQUITECTURA.md`, `GIS.md`, `ATLAS-MADRID.md`,
`MCP-FEDERADO.md`, `PATRON-MCP.md`, `ESTUDIOS-MCP.md`, `RENDIMIENTO-Y-DATOS.md`
y en las skills `openinfraes-visor`, `openinfraes-refresco` y `openinfraes-chat`.
Aquí está el mapa de **qué** se hace, **en qué orden** y **cómo se retoma**.

> **Aviso de fecha.** Este fichero es una foto del **16-dic-2026**: sus cifras (318 capas, 23 grupos,
> 44 herramientas, 339 fichas) son las de ese día y **no** el estado de hoy. Para cifras al día:
> `python3 scripts/cifras.py --check` (o el README, que las regenera solo). La auditoría del
> 21-dic-2026 y el plan siguiente están en la sección «Estado al 21-dic-2026», arriba.

## Estado al 21-dic-2026 (auditoría)

**Medido** (`validar.py` VERDE, `mcp_openinfra.py --test` VERDE, `cifras.py --check` coherente,
`/api/salud` ok, Actions de `main` en verde): **375 capas con objetos (+36 WMS) · 26 grupos ·
1.049.733 objetos · 1.859 campos · 398 fichas · 42 organismos · 52 herramientas MCP**.

| Hallazgo | Estado al 21-dic | Dónde se cierra |
|---|---|---|
| Cron semanal rojo: `fuentes_visor` (`KeyError 'actualizado'` en la ficha cantabria), `otle` y `deuda_municipal` (faltaban `requests` y `openpyxl` en el venv), `probar_chat` (comparaba una frase literal), `dgt_municipal` (DGT 503 contaba como fallo) | **HECHO** — 9d477149 | F12 |
| README: no decía qué es el proyecto, mezclaba changelog y procedimiento, instrucción de crons falsa | **HECHO** — README reescrito «agrupador de datos de España para agentes» + `docs/VISOR-USO.md` + `docs/CAPAS-QUE-HAY.md` | F12 |
| Agentes sin puerta de entrada: sin `llms.txt`, sin `robots.txt`, `instructions` de MCP pobre, herramientas solapadas sin canónica, sin guía de cómo incorporar datos | **HECHO** — `llms.txt`, `robots.txt`, `instructions` nuevo, herramienta `es.agente.guia`, `docs/INCORPORAR-DATOS.md`, `scripts/nueva_capa.py` | F12 |
| `docs/AUDITORIA.md` (19-nov) y `docs/PENDIENTES.md` (1-dic) se leían como si fueran estado de hoy | **HECHO 21-dic** — archivados en `docs/historico/` con índice; los estudios del plan energético también | con aviso | F13 |
| 16 documentos del plan energético viven dentro de `docs/` (no son de este proyecto) | ABIERTO — devolver a su repo | F13 |
| Vocabulario: 34,6 % de valores con etiqueta; 309 campos con códigos sin traducir | **HECHO 21-dic** — 91,8 % (148 campos con diccionario o declarados; quedan 222 campos de códigos sin tabla publicada). Ver `datos/vocabulario_recibo.json` | F14 |
| Licencias: 7 pendientes (ANU y Adif) y 10 capas REE con `no`; falta política para MCP público | **HECHO 21-dic** — política aplicada en el MCP (`no` se bloquea y no se lista; `pendiente` con aviso), `docs/LICENCIAS.md`, `cantabria` pasa a `si` (Eurostat GISCO) | F14 |
| `datos/` 980 MB + `.git` 496 MB; disco VM al 91 %; refresco horario commitea datos a `main` | ABIERTO — dato vivo fuera de `main` | F15 |
| `probar_chat.py` (55 s) comparte cron semanal con la cadena de datos | ABIERTO — cron propio o solo en CI | F15 |

## Cómo retomar una sesión (continuidad)

1. Leer este fichero y `git log --oneline -5` (el último commit estable, tabla
   final).
2. Puertas de referencia, las dos rápidas:
   - `python3 scripts/test_indicador_referencia.py --chat` → 11/11 VERDE
     (necesita `servidor_nan.py` con `PORT` y `DATOS` en local).
   - `python3 scripts/validar.py` → VERDE.
3. Abrir el registro de tareas (final del fichero), coger la siguiente P1 pendiente
   y actualizar `estado` + `ultimo_commit` al cerrar.
4. Regla de la casa: en el repo **no se borra, se crea o se modifica**; los
   commits llevan mensaje convencional y firma `agente: <perfil> (<modelo>) -
   sesion <id>`; el push se verifica con `git ls-remote origin main`.

## Fases (plan §24)

| Fase | Nombre | Estado |
|---|---|---|
| F0 | Auditoría y estabilidad | **HECHA 16-dic-2026** (evidencia abajo) |
| F1 | Coherencia de datos | **EN CURSO** — visor/MCP/chat cuadran; faltan caducadas y metadatos |
| F2 | Experiencia de usuario | Pendiente — comparador y atlas ya integrados; móvil pendiente de iPhone real |
| F3 | Actualizaciones y calidad | EN CURSO — crons verificados; falta separar caducidad de TTL |
| F4 | Rendimiento | **HECHA 16-dic-2026** — baseline medido: frío load 1354 ms / 0,89 MB / 57 peticiones; ola de 10 capas +1,5 MB (REND-001) |
| F5 | Madrid como referencia | HECHA en arquitectura (179 municipios, distritos, barrios); ampliación de indicadores pendiente |
| F6 | Expansión nacional | **HECHA 16-dic-2026** — Cantabria: 102 municipios INE 2025 + polígono CCAA (TERR-001). ICANE (datos.icane.es) es estadística, no SIG; el 39 es código de provincia, la CCAA es 06 (el 05 es Canarias) |
| F7 | Chat avanzado | EN CURSO — 100 preguntas de referencia creadas; 87/100 en la primera pasada; MAX_SALTOS 5→7 (re-ejecución) |
| F8 | MCP avanzado | **HECHA 16-dic-2026** — 44 herramientas; auditoría 6/6 (MCP-001) y es.exportar (MCP-002) |
| F9 | Expansión masiva de datos | Pendiente |
| F10 | Inteligencia territorial | Pendiente |
| F11 | Consolidación | Pendiente |
| F12 | Relato y cara al agente | **HECHA 21-dic-2026** — README reescrito, `llms.txt`, `robots.txt`, `instructions` MCP, `es.agente.guia`, `docs/INCORPORAR-DATOS.md`, `scripts/nueva_capa.py`, F0 de crons en verde |
| F13 | Una sola verdad documental | EN CURSO — ROADMAP con aviso de fecha y estado 21-dic; falta `docs/historico/` y sacar los 16 docs del plan energético |
| F14 | Calidad y confianza del dato | Pendiente — vocabulario (≥80 %), política de licencias (pendiente/no fuera sin aviso), frescura |
| F15 | Sostenibilidad | Pendiente — dato vivo fuera de `main`, cron del chat aparte, cuota si se publica el chat |

## F0 — lo hecho el 16-dic-2026 (evidencia)

**Inventario real** (medido, no declarado):

- Visor: **318 capas, 23 grupos** (`const CAPAS` de `index.html`).
- `capas.json`: 308 · `catalogo.json`: 339 (tras el fix de fichas) ·
  `es.capa.lista`: 308.
- El delta 318↔308 son **10 capas WMS** (ruido, inundación, relieve, curvas de
  nivel): sin objetos, fuera de `capas.json` **por diseño**. Coherente.
- Territorio: **54 ámbitos / 8.280 zonas** (`test_visor.cjs`) y **52 provincias /
  8.128 municipios / 315.308 valores** (`auditar_provincias.cjs`).
- Validador: **VERDE** — huellas 882/98 %, 303 ámbitos medidos, 0 sin medición.
- MCP: **43/43** herramientas responden.
- Crons: vivo (horario) y diario OK; semanal rojo desde el 14-dic 04:46.

**Diagnóstico del semanal rojo**: el fallo (certificado SSL del INE, cadena
FNMT) quedó reparado por `3a12c4b0` a las **09:23 del 14-dic**, después del
fallo de las 04:46. Reejecutado de punta a punta el 16-dic: **158 s, rc=0**,
256 MB de CSV en streaming, los GeoJSON salen byte a byte idénticos (script
determinista). El semanal del 21-dic sale verde.

**Fix 1 — 4 capas sin ficha de fuente** (`a64c5a8d`): nitratos, vertidos,
trafico-imd y ciclismo-madrid declaraban el conteo como `puntos`/`objetos` y el
buzón genérico de recibos exigía `features`. Gate ampliado a los tres campos +
`ALIAS_FICHERO` para nitratos. fuentes.json 335 → 339; validar pasó a
«0 sin ficha de fuente».

**Fix 2 — `es.geo.municipio` por nombre** (`12e0098d`): `nombre_norm` guarda
«alcala henares» (sin acento ni partícula) y la consulta se normalizaba solo un
lado. «Alcalá de Henares» no casaba, el chat se quemó 53.801 tokens de prompt
recomendando mirar el INE, y con `cod_ine` la ficha salía al instante.
`_norm_nombre` normaliza los dos lados (acentos, partículas de/del, espacios).
Con tilde, sin tilde y en mayúsculas resuelven; «Alcalá» a secas pide
concreción (19 candidatos).

**Prueba de referencia** (`scripts/test_indicador_referencia.py`): población de
Alcalá (28005) vs Madrid (28079) por dato, MCP (código y 3 nombres),
comparador, catálogo, chat y fuente — **11/11 VERDE en 11 s**.

**Verificado en producción** (no solo en commit):

- Buscador: «Alcalá» → Alcalá de Henares · Madrid · **203.208 hab.** (+3 más).
- Click → mapa centrado + popup «28005 · 203.208 habitantes · 2025 · INE».
- Atlas: coroplético `atlas-municipio-poblacion` renderiza.
- Chat (widget `ia.js`, servidor ok): «Madrid 3.506.730 frente a 203.208…
  más de 17 veces» + densidades + fuentes fechadas. **23.596 tokens de prompt**
  (antes 53.801 sin cifra).
- CSV del atlas: **180 líneas** (179 municipios + cabecera), `28005;Alcalá de
  Henares;203208;199184;-0.79;2308.66;…;88.02`.
- Manual «Cómo preguntar»: HTTP 200 (un 503 transitorio visto una vez).
- Móvil 375×812: nav inferior, HUD, sin solapes ni scroll horizontal.

## Registro de tareas

Estados: pendiente · en investigación · en implementación · en pruebas ·
completado · bloqueado · descartado.

| id | título | fase | prio | estado | siguiente acción |
|---|---|---|---|---|---|
| DATA-001 | Refrescar `red-electrica` (131 días, TTL 30) | F1/F3 | P1 | **hecho 16-dic** | El manifest (release 2026.11.184) sigue en v1.0.1 del 07-08: **la fuente no ha avanzado**. TTL → 180 d (el agregador verifica 2-3 veces al año) y la descarga entra en el semanal |
| DATA-002 | Refrescar `embalses` (36 días, TTL 7) | F1/F3 | P1 | **hecho 16-dic** | v1.8.5 → **v1.8.6** (dato 23-11): 402 puntos, 397 encajados en municipio (98,8 %). TTL → 30 d (el agregador verifica el parte cada 2-3 semanas) |
| DATA-003 | `es.datos.salud`: separar dato viejo de TTL sin declarar | F3 | P2 | **hecho 16-dic** | TTL = el ritmo de la fuente, no del cron: aemet-zonas 1 h→7 d, gtfsrt 120 s→1 h, carburantes 1 d→7 d, calidad-aire-vivo 1 h→6 h, oficial→180 d. Campo `ttl_declarado` en el catálogo. **31 → 1 caducada** |
| DATA-004 | Las 35 capas caducadas: clasificar por días reales | F1/F3 | P2 | **hecho 16-dic** | `TTL_PREFIJOS`: 39 reglas por ritmo real (ANU anual, Madrid administrativo anual, DGT/MITMA/Adif trimestral, perfiles MITECO 2023 anual, INE IPC mensual + resto trimestral, IGN/OSM trimestral, SEPE mensual, clima y aforos anual). **90 → 0 sin TTL declarado**; caducadas 1 (carburantes). Commit `48199dec` |
| DATA-005 | `carburantes`: MITECO HTTP 503 desde el 02-12 | F1/F3 | P2 | pendiente (MITECO) | La única caducada verdadera. 503 re-confirmado a mano el 16-dic (326 B de «Service Unavailable»): es su servicio, no el script. El diario reintenta cada día; cuando MITECO responda, la capa se refresca sola y el aviso se apaga |
| MCP-001 | Auditoría de las 6 herramientas clave (`es.gis.ficha`, `es.madrid.ficha/indicadores/comparar/trafico`, `es.capa.lista`) | F8 | P2 | **hecho 16-dic** | 6/6 pasan con el caso 28005 vs 28079: comparar devuelve Madrid 3.506.730/5.796,3 frente a Alcalá 203.208/2.308,7 — idéntico a chat y CSV; tráfico declara su truncado (20 celdas de 21.688). Hallazgo: `grupo:"energia"` daba 0 y moría → `_GRUPOS_SINONIMOS` (paraguas) + campo `sugerencia`. Commit `cbf7b243` |
| MCP-002 | Exportación MCP (CSV/GeoJSON/enlaces) | F8 | P2 | **hecho 16-dic** | `es.exportar`: csv (`;` como el atlas, recorte declarado), geojson y enlace (blob + visor). Alias del catálogo en las dos direcciones. 44 herramientas. Commit `4d11a460` |
| CHAT-001 | 100 consultas de referencia del chat | F7 | P2 | **hecho 16-dic** | Batería 53 → 100 (21+47+32). Pasada 1: 87/100, mediana 5,6 s — 8 fallos agotaban MAX_SALTOS=5 → sube a 7. Pasada 2: **96/100, mediana 5,3 s**. Los 4 restantes: Santander (7 herramientas, disciplina del modelo), «¿y Madrid?» (contestó el paro, ambigüedad de contexto), Zamora (patrón: el municipio son 149,25 km², no la provincia 10.5xx — corregido) y la comparación Alcalá/Madrid. Aceptado ≥95: superado |
| CHAT-002 | Router de herramientas por pregunta | F7 | P1 | **hecho 18-dic** | Medido en producción el 18-dic: 96/100, mediana 6,75 s, 36.442 tok de mediana (p95 16,95 s, max 32,45 s); 98 % de las preguntas van al modelo. Muestra 0-29 con el mismo gateway: catálogo completo 27/30 · 34.073 tok · 5,62 s → con router **28/30 · 15.148 tok · 4,76 s**. Saludo sin herramientas: 11.289 → 2.014 tok. Fallback al catálogo completo si una herramienta falla. `scripts/test_chat_router.py` vigila que toda herramienta del MCP esté en el núcleo o en una categoría. 71 unittest + `--probar` 3/3 VERDE. Batería de 100 en producción tras el deploy: **96/100**, mediana 6,04 s (antes 6,75), p95 14,3 (16,9), 17.837 tok de mediana (36.442, −51 %), 2,20 M tok totales (4,10 M, −46 %). Fallos nuevos 26/38/42 (variabilidad, bucle de capa.consulta, ambigüedad de «red eléctrica»); resueltos 19, 20, 95 |
| VISOR-001 | Móvil en Safari de iPhone real | F2 | P2 | pendiente | 375/390/430 px; safe areas; teclado virtual. Needs un iPhone físico — en harness 375×812 ya pasa |
| VISOR-002 | Las capas del catálogo que no se veían | F2/F11 | P2 | **hecho 16-dic** | Auditoría de visibilidad: el visor no escondía nada (320/320 en panel, 24/24 grupos, 0 ficheros rotos, 0 zoom profundo, 602 huérfanos = trozos legítimos). Catálogo 339 = 320 visor + 15 alias + 15 solo-catálogo; **9 al visor** (conducciones 2848, canales 792, masas-sub 2027, irewater-nuts2, pistas MITMA, clima-provincias, generación-provincia, gas-interconexiones, conducciones-combustible): **320 → 329**. Commit `a2f992af` |
| TERR-001 | Cantabria como segunda CCAA (plantilla conectores) | F6 | P2 | **hecho 16-dic** | `scripts/cantabria.py`: 102 municipios (INE 2025, 593.964 hab.) + polígono CCAA (Eurostat NUTS, 588.419 hab. 2023). Grupo «Cantabria» en CAPAS: 318 → 320. Ojo documentado: el código de CCAA en gis-ccaa es 06 (el 05 es Canarias), el 39 es de provincia. Commit `92cd258d` |
| REND-001 | Medir rendimiento antes/cambiar (§12.3) | F4 | P2 | **hecho 16-dic** | Baseline en frío: DCL 301 ms, load 1354 ms, 57 peticiones, 0,89 MB, 2447 nodos. Ola de 10 capas: +132 peticiones, +1,5 MB (trafico_imd 291 KB, eólicos 247 KB). En caliente: load 2421 ms, 0,76 MB. Hallazgos: catalogo/fuentes se piden 2× (114 KB); 13 peticiones por capa |
| DOC-001 | README: imagen real del visor + Open Graph | F11 | P3 | **hecho 16-dic** | `docs/img/visor.png` (captura con embalses y EDAR, HUD 887.061 objetos); og:title/description/image/type/url + twitter:card en index.html. Commit `6dcc850a` |
| DOC-002 | Página de estado y matriz de cobertura (§18) | F3 | P3 | **hecho 16-dic** | `scripts/coverage.py` → `docs/COBERTURA.md`: 339 entradas, caducadas, por grupo/organismo/TTL + matriz completa. El estado vivo sigue en `/api/salud` |

## Capas caducadas (medido el 16-dic-2026, tarde)

De **31 a 1**. Las 31 se descompusieron así:

- **13 capas del agregador oficial** (red-electrica, gas, nuclear, h2, residuos,
  solares, eólicas…): verificados por el manifest entre agosto y noviembre; su
  reloj es el release (2-3 verificaciones al año), no «mensual». TTL → 180 d.
- **5 TTL medidos sobre la comodidad**: `aemet-zonas` (mapa con TTL horario),
  `gtfsrt` (120 s entre capturas horarias), `calidad-aire-vivo` (1 h con boletín
  retrasado), `embalses` (semanal con fuente quincenal), `carburantes` (diario
  con fuente semanal). Cada uno con su comentario en la tabla TTL de `catalogo.py`.
- **1 señal real**: `carburantes` — MITECO HTTP 503 desde el 02-12 (el recibo
  declara `heredado: HTTP 503` desde las 06:20 del 16-dic). DATA-005.

Regla escrita: **el TTL lo marca la fuente, no el cron ni el servidor** (el
precedente era `sismos`, acumulativa por ventana). Campo nuevo `ttl_declarado`
en el catálogo: 90 capas viven del defecto de 30 días y ahora se dice.

Además: `capas_oficiales.py` **entra en el semanal** (antes no estaba en ningún
cron y las capas oficiales envejecían para siempre), y el `.env` con
`CAPAS_VECTORIZADAS_URL` se había perdido del disco — recuperada del mensaje de
commit `6a85b8b9` (atlas.eltercioviejo.com).

## Últimos commits estables

| SHA | Fecha | Qué | Puerta |
|---|---|---|---|
| `8acd1be3` | 16-dic-2026 | caducidad: TTL por fuente + embalses 1.8.6 + oficial en semanal | validar VERDE, 31→1 |
| `ad1c3378` | 16-dic-2026 | docs/ROADMAP.md | contenido cruzado con el inventario |
| `12e0098d` | 16-dic-2026 | fix mcp (nombre) + prueba de referencia | 11/11 + validar VERDE |
| `a64c5a8d` | 16-dic-2026 | 4 fichas de fuente + verificación INE/FNMT | validar VERDE, 0 sin ficha |
| `b2ee0490` | 16-dic-2026 | federación MCP «¿Cómo va España?» | MCP 43/43 |

**Reversión**: cada fix es un commit independiente; `git revert <sha>` y
rehacer la cadena `fuentes_visor → catalogo → cifras → snapshot → huellas
--sellar → validar`.