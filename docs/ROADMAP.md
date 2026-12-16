# ROADMAP — OpenInfraES

Hoja de ruta persistente del megaproyecto (plan del 16-dic-2026). **No repite
procedimientos**: esos viven en `ARQUITECTURA.md`, `GIS.md`, `ATLAS-MADRID.md`,
`MCP-FEDERADO.md`, `PATRON-MCP.md`, `ESTUDIOS-MCP.md`, `RENDIMIENTO-Y-DATOS.md`
y en las skills `openinfraes-visor`, `openinfraes-refresco` y `openinfraes-chat`.
Aquí está el mapa de **qué** se hace, **en qué orden** y **cómo se retoma**.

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
| F4 | Rendimiento | Pendiente de medida (§12.3: medir antes de cambiar) |
| F5 | Madrid como referencia | HECHA en arquitectura (179 municipios, distritos, barrios); ampliación de indicadores pendiente |
| F6 | Expansión nacional | Pendiente — Cantabria como segunda CCAA (52 provincias ya auditadas) |
| F7 | Chat avanzado | EN CURSO — reglas + modelo + trazas; faltan 100 preguntas de referencia |
| F8 | MCP avanzado | EN CURSO — 43 herramientas; falta exportación y auditoría de las 6 clave |
| F9 | Expansión masiva de datos | Pendiente |
| F10 | Inteligencia territorial | Pendiente |
| F11 | Consolidación | Pendiente |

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
| DATA-004 | Las 35 capas caducadas: clasificar por días reales | F1/F3 | P2 | en curso | Las 31 de hoy clasificadas: 13 oficiales (fuente lenta, no fallo) + 5 TTL mal puesto + carburantes (señal real). Quedan **90 capas sin TTL declarado** (defecto 30 d) que merecen tabla propia |
| DATA-005 | `carburantes`: MITECO HTTP 503 desde el 02-12 | F1/F3 | P2 | pendiente | La única caducada verdadera. El recibo ya declara `heredado: HTTP 503` desde las 06:20 del 16-dic; el diario reintenta cada día. Cuando MITECO responda, la capa se refresca sola y el aviso se apaga |
| MCP-001 | Auditoría de las 6 herramientas clave (`es.gis.ficha`, `es.madrid.ficha/indicadores/comparar/trafico`, `es.capa.lista`) | F8 | P2 | pendiente | Pruebas de recuento, truncado y procedencia |
| MCP-002 | Exportación MCP (CSV/GeoJSON/enlaces) | F8 | P2 | pendiente | Hoy no existe; el plan §11 la pide |
| CHAT-001 | 100 consultas de referencia del chat | F7 | P2 | pendiente | `bateria_chat.py` existe; ampliar y medir acierto |
| VISOR-001 | Móvil en Safari de iPhone real | F2 | P2 | pendiente | 375/390/430 px; safe areas; teclado virtual |
| TERR-001 | Cantabria como segunda CCAA (plantilla conectores) | F6 | P2 | pendiente | Fuentes autonómicas; plantilla reutilizable |
| REND-001 | Medir rendimiento antes/cambiar (§12.3) | F4 | P2 | pendiente | Carga, TTI, bytes, memoria con 10 capas; guardar baseline |
| DOC-001 | README: imagen real del visor + Open Graph | F11 | P3 | pendiente | Captura actual; cifras ya las escribe `cifras.py` |
| DOC-002 | Página de estado y matriz de cobertura (§18) | F3 | P3 | pendiente | `/api/salud` existe; falta matriz por indicador |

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