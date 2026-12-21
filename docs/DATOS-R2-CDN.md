# Plano de datos en R2 + CDN (propuesta, 21-dic-2026)

Este documento responde a una decisión de arquitectura: cómo dejar de pelear con el repo y con
la imagen para que el dato —1 GB hoy y creciendo— se sirva bien a agentes, a humanos y a la
próxima capa que se añada.

## 1. Diagnóstico medido

| Dato | Medida | Problema que causa |
|---|---|---|
| `datos/` | **982 MB** (732 ficheros) | va dentro de la imagen Docker (`COPY . /app`) |
| `.git` | **511 MB** | cada `git clone` (VM, Actions, contenedor) |
| Imagen NaN Cloud | ~610 MB de repo por build | cada push a `main` tarda 1–3 min y devuelve **503** mientras redespliega |
| Disco de la VM | 92 % (18 de 20 GB) | `datos/` + `.git` se comen el disco; la poda está a un paso |
| `vivo.zip` (canal vivo) | **2,4 MB** · 46 rutas | el canal vivo ya es pequeño: no es el problema |
| Ficheros más gordos | `gtfs/` 93 MB · `paradas_autobus.geojson` 45 MB · `paradas-autobus/` 41 MB · `subastas_judiciales` 27 MB · `censo-vertidos` 26 MB · `incendios_effis` 24+24 MB · `recarga_vehiculos` 21 MB · `simplificado/` 20 MB | sirven desde git/GitHub: no hay versión por URL ni cabeceras de caché decentes |
| GitHub Pages | límite blando **1 GB** de sitio y **100 GB/mes** de tráfico; 10 builds/h | ya hemos pasado el 1 GB: es una espada de Damocles |
| Contenedor | 250 GB RAM, 283 GB de disco libre, **volumen `/data` de 5 GiB ya activo** | RAM y disco no son el cuello: el cuello es el repo y el deploy |

Conclusión: **el problema no es la falta de volumen, es que el dato vive dentro del código.**
Un GeoJSON de 45 MB no es una línea de código: no debe compilarse en una imagen ni viajar en
cada `git clone`.

## 2. Decisión propuesta: tres planos, cada uno con su trabajo

```
  código (GitHub, main)               dato (R2 + CDN)                    caché (contenedor/VM)
  ─────────────────────────           ──────────────────────────         ─────────────────────
  scripts/, catálogo, docs,            release/<fecha>.<n>/…            /data  (5 GiB, ya hay)
  index.html, tests, CI                manifest.json (sha256)            └─ vivo.zip, índices
  ~30 MB, sin datos pesados            latest/manifest.json
        │                                     │                                 │
        └── deploy rápido (sin dato) ─────────┴── sirve a agentes y al visor ───┘
```

- **GitHub**: solo código, catálogo, recibos y fichas pequeñas. `datos/` pesado se va.
- **Cloudflare R2**: los ficheros de dato y el `manifest.json`. *Egress gratuito*, CDN de
  Cloudflare delante y **URLs inmutables por release**: `https://datos.openinfraes.es/release/
  <fecha>.<n>/datos/embalses.geojson`. `Cache-Control: public, max-age=31536000, immutable`.
  `latest/manifest.json` con `max-age=60`. El manifest lleva, por fichero: ruta, `bytes`,
  `sha256`, `tipo`, `fecha_dato`, `licencia`. Lo que el servidor valida hoy en `vivo.zip`
  (lista cerrada, sha, tamaño) pasa a validarlo el manifest.
- **Contenedor NaN Cloud**: deja de llevar 982 MB en la imagen. Lee el manifest de `latest` y
  sirve desde R2 (proxy o redirección) o desde `/data`, que cifra la copia aceptada. Deploy en
  segundos. Healthcheck sigue igual, y `publicacion` en `/api/salud` pasa a decir la release.
- **VM**: deja de escribir en `main` (deja de haber dos orquestadores peleándose por `main` y
  desaparecen los resets que se comen los ficheros modificados). Publica a R2 con un token de
  escritura limitado al bucket.

### Por qué R2 y no S3/GCS/Azure
- **Egress 0 €**: el consumo de un catálogo para agentes es «muchas lecturas pequeñas», el peor
  caso para los que cobran egreso.
- **Capa gratuita**: 10 GB de almacenamiento, 1 M escrituras y 10 M lecturas al mes. Hoy: 1 GB
  de dato y 46 ficheros/hora → sobra de largo.
- **CDN de Cloudflare incluida** y dominio propio (`datos.openinfraes.es`) sin PDF que leer.
- Alternativa si no se quiere CF: **GitHub Releases + jsDelivr** (0 €, pero con límite y sin
  URLs de release propio). R2 es el que da la versión y la caché que se pueden prometer.

### Coste estimado
- 1 GB de dato + 2–3 releases retenidas (≈ 3 GB) + `vivo` (2,4 MB/h revisión, con retención
  30 días): **0 €/mes** en la capa gratuita. Solo si se guardan 12+ releases completas de 1 GB
  se pasa a 0,015 $/GB·mes (≈ 0,18 $/mes). Lo caro, el tráfico, es gratis.

## 3. El volumen persistente (ya activado)

`/data` (5 GiB) existe y ya guarda `publicaciones/vivo.zip`, índices de horarios y cachés. No
hace falta más para lo de hoy: **no lo pediría más grande**. Sí lo pediría (10–20 GiB) si se
decide guardar en el contenedor las **series históricas** (precio, demanda, aforos) que hoy se
pierden o se quedan en el repo. Con R2, la copia canónica queda en el bucket y `/data` es solo
caché desechable: **si se borra, se reconstruye desde el manifest**.

Regla que hay que escribir y respetar: *nada que sirva a la API vive solo en `/data`; todo lo
que llega ahí se puede volver a bajar por su URL y se comprueba con su sha256.*

## 4. Migración por fases (cada una se puede parar sin romper nada)

| Fase | Qué se hace | Criterio de terminado |
|---|---|---|
| **A — preparar** | Bucket `openinfraes`, token R2 de objeto (solo bucket), dominio `datos.openinfraes.es`, secretos `R2_*` en GitHub | `curl -I` de un `prueba.txt` con `cache-control: immutable` |
| **B — espejo** | Workflow `publicar-r2.yml`: escribe `release/<fecha>.N/` + `manifest.json` con sha256; `datos/` queda como espejo en GitHub una temporada | el manifest lista los 732 ficheros y `validar.py` compara sha contra R2: 0 diferencias |
| **C — leer de R2** | El servidor de NaN Cloud y el MCP leen el manifest de `latest` y sirven desde R2; `/data` cachea. `test_canal` pasa a simular cambio de release en R2 | `/api/salud` enseña `release` de R2 y los 52 tools siguen verdes |
| **D — retirar peso** | `datos/` sale de `main` (queda en la rama `datos`/fetched o se borra lo regenerable); la VM deja de escribir en `main`; `.git` baja de 511 MB a menos de 30 MB | contenedor < 60 MB de imagen; deploy < 30 s; VM con disco < 60 % |

## 5. Lo que falta para que esto sea «el estándar del sector»

La infraestructura ya destaca (52 herramientas MCP sin clave, dato con fecha, licencia y sha).
Un producto de datos que otros citan y verifican sin preguntar añade esto, por orden de valor:

1. **`sitemap.xml`** y `llms.txt` (esto último ya está) — descubrimiento por buscadores y por
   modelos. Hoy `robots.txt` no tiene sitemap porque no existe.
2. **URLs versionadas y citables** (con R2): `release/fecha/…` + `manifest.json` con sha256.
   Es lo que hace que una cita sea reproducible dentro de un año.
3. **Metadatos estándar**: JSON-LD `schema.org/Dataset` y `DCAT-AP.es` por capa; `STAC` para las
   capas geo; `CITATION.cff`. Es lo que lee un catálogo europeo o un buscador científico.
4. **DOA/DOI**: snapshot trimestral del release en Zenodo (DataCite) → DOI citable.
5. **Estabilidad declarada**: política de cambios (`deprecación` con fecha), semver de la API
   MCP y de los nombres de campo; la versión dentro de cada manifest y cabecera.
6. **Monitor público**: `estado.html` ya existe; añadirle las cifras del manifest (última
   release, sha, fuentes caducadas) leídas de `/api/salud`.
7. **Contrato de API HTTP**: `OpenAPI` de `/api/*` junto al MCP.

## 6. Lo que hace falta de David (dos cosas)

1. **Crear el bucket y el token R2** (dashboard de Cloudflare → R2 → *API tokens*: permisos
   «Object Read & Write» limitados al bucket `openinfraes`). Pegar en GitHub → Secrets:
   `R2_ACCOUNT_ID`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`.
   Ojo: el token `cfut_` de la VM no vale para R2 (y los de TTL caducan a los 7 días: en blanco).
2. **El dominio** `datos.openinfraes.es` (subdominio en la zona de Cloudflare, CNAME al bucket).
   Si no se quiere subdominio, R2 da un dominio `*.r2.dev` que sirve para empezar.

Con eso, la fase B la hago yo entera en el mismo día: workflow, manifest, verificación de los
732 sha y un `README` de la release. Las fases C y D las encaro con ✅ detrás de cada una.
