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
| DATA-001 | Refrescar `red-electrica` (131 días, TTL 30) | F1/F3 | P1 | pendiente | Lanzar el conector de red eléctrica; verificar recibo y TTL |
| DATA-002 | Refrescar `embalses` (36 días, TTL 7) | F1/F3 | P1 | pendiente | Refresco semanal manual; comprobar volumen actual |
| DATA-003 | `es.datos.salud`: separar dato viejo de TTL sin declarar | F3 | P2 | pendiente | `gtfsrt` (dato de 2 min) sale como caducada; marcar TTL 0/sin declarar |
| DATA-004 | Las 35 capas caducadas: clasificar por días reales | F1/F3 | P2 | pendiente | Cruce recibos ↔ TTL; lista priorizada en `docs/` |
| MCP-001 | Auditoría de las 6 herramientas clave (`es.gis.ficha`, `es.madrid.ficha/indicadores/comparar/trafico`, `es.capa.lista`) | F8 | P2 | pendiente | Pruebas de recuento, truncado y procedencia |
| MCP-002 | Exportación MCP (CSV/GeoJSON/enlaces) | F8 | P2 | pendiente | Hoy no existe; el plan §11 la pide |
| CHAT-001 | 100 consultas de referencia del chat | F7 | P2 | pendiente | `bateria_chat.py` existe; ampliar y medir acierto |
| VISOR-001 | Móvil en Safari de iPhone real | F2 | P2 | pendiente | 375/390/430 px; safe areas; teclado virtual |
| TERR-001 | Cantabria como segunda CCAA (plantilla conectores) | F6 | P2 | pendiente | Fuentes autonómicas; plantilla reutilizable |
| REND-001 | Medir rendimiento antes/cambiar (§12.3) | F4 | P2 | pendiente | Carga, TTI, bytes, memoria con 10 capas; guardar baseline |
| DOC-001 | README: imagen real del visor + Open Graph | F11 | P3 | pendiente | Captura actual; cifras ya las escribe `cifras.py` |
| DOC-002 | Página de estado y matriz de cobertura (§18) | F3 | P3 | pendiente | `/api/salud` existe; falta matriz por indicador |

## Capas caducadas (medido el 16-dic-2026)

35 capas caducadas según TTL. Las que muerden:

- **`red-electrica`: 131 días** (dato 2026-08-07, TTL 30) — la más vieja, viva
  en el visor y avisada en el chat.
- **`embalses`: 36 días** (dato 2026-11-10, TTL 7).
- `gtfsrt`: **falso positivo** — dato de minutos, TTL sin declarar.

El chat ya los muestra con aviso («CADUCADO · origen directo sin confirmar»),
lo que da trazabilidad; falta que `es.datos.salud` los ordene por días reales.

## Últimos commits estables

| SHA | Fecha | Qué | Puerta |
|---|---|---|---|
| `12e0098d` | 16-dic-2026 | fix mcp (nombre) + prueba de referencia | 11/11 + validar VERDE |
| `a64c5a8d` | 16-dic-2026 | 4 fichas de fuente + verificación INE/FNMT | validar VERDE, 0 sin ficha |
| `b2ee0490` | 16-dic-2026 | federación MCP «¿Cómo va España?» | MCP 43/43 |

**Reversión**: cada fix es un commit independiente; `git revert <sha>` y
rehacer la cadena `fuentes_visor → catalogo → cifras → snapshot → huellas
--sellar → validar`.