# Cómo incorporar un dato a OpenInfraES

**Para personas y para agentes.** Este documento es el procedimiento único: qué hace falta, en qué
orden, con qué comandos y cuándo está terminado. Lo que aquí se cuenta no es teoría: cada regla es
un fallo que ya costó una tarde.

Si eres un agente y llegas sin contexto: sigue los pasos en orden, no te saltes las puertas y no
escribas en `datos/` ni en `index.html` antes del paso 1. El coste de hacerlo bien es media hora;
el de duplicar una capa o hacerla pesada, una semana.

---

## Clasificación temática y descubrimiento (contrato vigente)

La jerarquía de navegación es **tema → subtema → capa**. Su fuente editable son `grupo` y
`subgrupo` de `CAPAS` en `index.html`; `scripts/catalogo_ia.py` genera `datos/capas.json` y
el MCP lee la misma definición. No mantener otra tabla paralela de categorías. Toda capa,
incluidas las WMS, debe tener ambos niveles. `scripts/test_capas_visibles.py` verifica el contrato.

- El tema describe el fenómeno o infraestructura, no el territorio, productor o frecuencia.
  Cantabria y los distritos van en Territorio; cámaras DGT en Transporte; calidad del aire
  en Medio ambiente aunque se actualice en vivo. Un indicador económico municipal va en
  Economía, no en Demografía por compartir geometría municipal.
- Edafología (tipos de suelo), litología, hidrogeología, karst y expansividad son conceptos
  diferentes. Arcillas expansivas va en Geología → Geotecnia · Expansividad; tipos de suelo
  va en Suelos → Edafología. Su escala regional no acredita capacidad portante de una parcela.
- `busqueda` añade lenguaje de usuario a una capa sin cambiar su significado. «Suelos
  arcillosos» encuentra el mapa de expansividad, pero no afirma que todo suelo arcilloso sea
  expansivo. Se indexa en visor, catálogo de agentes y MCP.
- Territorio, fuente, fecha, geometría, formato, escala y licencia son atributos independientes.
  **Una licencia pendiente o restringida no borra la ficha.** `es.capa.lista` descubre todas;
  `acceso_datos` diferencia permitido, con aviso y restringido. Las descargas, el MCP de datos
  y la copia pública R2 aplican sus permisos por separado.
- Una reordenación conserva ids, archivos, enlaces, escala y estilo. Regenerar catálogo y
  esquema, comprobar igualdad de ids antes/después, y probar búsqueda real en el navegador.

Esta es la taxonomía operativa del proyecto, **no una certificación de conformidad INSPIRE ni
una ontología formal OWL/DCAT**. No atribuir esa conformidad sin un mapeo y validación específicos.
La organización completa no demuestra por sí sola que todos los registros estén depurados.

## 0. Antes de nada: ¿esto ya existe?

Tres preguntas, 2 minutos: **duplicar es la deuda más caras del visor**.

```bash
python3 scripts/nueva_capa.py datos/<fichero>.geojson
```

Te dice si el id, el fichero o los campos ya están en el visor, si solapa con otra capa, cuántos
objetos trae, qué geometrías, qué campos, si está dentro de España y **qué encaje necesita**
(trocear, simplificar, `zoomMin`, `radio`, `popupTitulo`). Añade `--id`, `--grupo`, `--etiqueta`,
`--fuente`, `--licencia` para que la propuesta sea completa; `--fragmento` imprime el objeto de
`CAPAS` listo para pegar; `--json` da la versión para un agente.

Antes de eso, mira el catálogo (por tema) y las fuentes que el proyecto ya conoce:

- `datos/catalogo.json` — las 398 entradas con organismo, licencia y enlace.
- busca en las fuentes registradas con `es.fuentes.buscar` (MCP) o mirando `datos/fuentes.json`.
- `curl -sS .../mcp -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"es.datos.catalogo","arguments":{"buscar":"..."}}}'` — lo mismo desde el MCP.

**Si la entidad ya existe en otra capa, no se crea otra capa: se funde.** Por proximidad (60 m para
patrimonio, 150 m para EDAR), acumulando campos, una chincheta por sitio físico. La fuente
intermedia se marca en `INTERMEDIOS` de `scripts/fuentes_visor.py` o el catálogo la cuenta dos veces.

---

## 1. De dónde sale el dato: elige la puerta

| La fuente es… | Puerta | Fichero que tocas |
|---|---|---|
| WFS / API OGC Features (MITECO, IDEE, IGN, NAP) | entrada en el diccionario `CAPAS` | `scripts/miteco_ogc.py` |
| CSV, Excel, JSON, XML propio (INE, DGT, AEMET, OTLE…) | script nuevo | `scripts/<fuente>.py` |
| GTFS / GTFS-RT | motor de transporte | `tp/`, `scripts/nap*.py`, `scripts/gtfsrt.py` |
| Sólo hay servicio de imagen (ortofoto, ruido, relieves) | **WMS: no es capa de objetos** | objeto `tipo:"wms"` en `CAPAS` |
| Teselas vectoriales (PMTiles) | **tm** | objeto `tipo:"tm"` en `CAPAS` |
| OSM (sin fuente oficial con geometría) | Overpass, declarándolo | p. ej. `scripts/unir_trasvases_v2.py` |

Una capa **no** se añade a mano al GeoJSON: se regenera con su script. Si un dato está mal, se
corrige en la fuente o en el script.

**Lo que toda fuente tiene que darte antes de empezar:** URL exacta de la descarga (con sus
parámetros), organismo editor, licencia con enlace, fecha del dato (observación/publicación) y fecha
de descarga. Si alguna de las cinco no existe, se declara `pendiente` o `null`; **no se inventa**.

---

## 2. El script: descarga, normaliza y **mide**

Convenciones (están en todos los scripts del repo):

- `RAIZ`, `DATOS` desde `os.path.dirname(__file__)`; rutas absolutas.
- `--probar` enseña lo que hay **sin escribir**; `--tope N` para pruebas.
- Node de escritura atómico: `.tmp` + `os.replace` (nunca dejes un GeoJSON a medias).
- Escribe **dos** cosas: `datos/<base>.geojson` y `datos/<base>_recibo.json`.
- Los errores de la **fuente** (503, timeout, sin datos) → `heredado`: se conserva el dato anterior y
  se anota `estado: heredado` en el recibo, **con rc=0** (ver `scripts/dgt_municipal.py`). Si el dato
  nunca existió, rc≠0 es correcto.
- Sin dependencias raras: `stdlib` primero; si hace falta `requests` u `openpyxl`, están en
  `~/.openinfraes-venv` — y se anota el paquete en la cabecera del script.
- Reutiliza la geometría que ya exista si sólo traes atributos (caso OTLE: cruza por código IATA
  sobre `datos/aeropuertos.geojson`).

El **recibo** (`<base>_recibo.json`) es el contrato. Campos mínimos, en español:

```json
{
  "editor": "Instituto Geográfico Nacional",
  "licencia": "CC BY 4.0",
  "url": "https://signa.ign.es/",
  "descargado": "2026-11-24",
  "titulo": "Cimas y puntos acotados (IGN)",
  "fuente": "IGN · SignA",
  "metodo": "Capa 1 de 07_orografia_paisaje con cota, clase y municipio",
  "features": 14793,
  "kb": 3552.3,
  "fichero": "cimas_ign.geojson"
}
```

Y si el dato lo pide: `actualizado` (fecha del dato), `cadenas` (productor → publica → descarga),
`huellas` (SHA-256 por trozo), `procedencia_por_campo` (campos fusionados de varias fuentes).

---

## 3. Geometría lista para pintar

Medido en este proyecto:

- **Coordenadas a 5 decimales** (`python3 scripts/redondear_coords.py`).
- **Líneas simplificadas a ~13 m**, Douglas-Peucker (`python3 scripts/simplificar.py`; las
  gigantes tienen `simplificar_grande.py` y `simplificar_stream.py`). Resultado real: 142 vías verdes
  de 27 MB a 2,8 MB; 756 caminos de Santiago de 10 MB a 2,1 MB.
- **Multipuntos desdoblados en puntos**; nada de `Point` tratado como `MultiPoint` (da ficheros de
  42 bytes).
- **Y si pasa de 3 MB o de 40.000 objetos: se trocea.** Añade la capa a `PARTIR` de
  `scripts/partir.py`:

  ```python
  ("<id>", "<fichero>.geojson", "provincia", "provincia"),
  ```

  y corre `python3 scripts/partir.py`. El fichero entero se queda donde estaba (la API y quien
  descargue no notan nada); el visor pasa a leer `datos/<id>/index.json` y baja **sólo los trozos que
  cortan la vista** (ver `cargarPartes` en `index.html`). Un fichero de 9 MB se nota: un tercio de
  segundo de parseo antes de pintar, y con varias capas encendidas son segundos.
  **Sin campo provincia/ccaa no hay troceado posible**: o se consigue el campo, o se simplifica, o
  la capa va por WMS/PMTiles.

---

## 4. Declarar la fuente y entrar en `CAPAS`

1. `scripts/fuentes_visor.py`: entrada de la capa (si el id del visor no sale del nombre del
   fichero, va en `ALIAS_FICHERO`) y, si es intermedia, en `INTERMEDIOS`.
2. `scripts/cadenas.py`: productor → publica → descarga.
3. `index.html`, array `CAPAS`: pega el fragmento que da `nueva_capa.py --fragmento` y ajusta:
   - `on:false` **siempre** — el visor abre vacío a propósito;
   - `grupo` de la lista de grupos existentes (no inventes uno nuevo si cabe en uno);
   - `zoomMin`: por debajo de su zoom recomendado la capa **se atenúa, no se retira**;
   - `zoomDetalle`: por debajo, los puntos se agrupan por celda con la cifra dentro;
   - `color`, `radio`, `popupTitulo`, `campos`, `etiquetas` (corrige el diccionario cuando la fuente
     usa la misma clave para otra cosa), `colorCampo`/`etiquetaCampo` si colorea por atributo,
     `escala` si es coroplética.
4. `scripts/catalogo.py`: **TTL** de la capa (`vivo`, `horario`, `diario`, `mensual`, `anual`) y
   licencia. Si la licencia es dudosa: `pendiente` y se declara.
5. **Nombre y unidad de cada campo nuevo.** `scripts/esquema_campos.py` mide tipo y cobertura, pero no
   adivina qué es `qentrada_he`. Todo campo sin etiqueta legible sale `sin_etiqueta` y el validador
   da ROJO. Regla: si el nombre lleva la unidad (`_mw`, `_km`, `_ha`, `_hm3`, `_gwh`), se escribe; si
   no, se declara `null` con la nota «unidad sin declarar en el origen» — **nunca se supone**. Y
   los códigos se traducen en `datos/vocabulario.json` **por (capa, campo)**: `yes` en un puente no
   es `yes` en una vía ciclista.
6. **Cron** con intérprete absoluto: `openinfra-vivo.sh` si cambia en minutos u horas,
   `openinfra-semanal.sh` (lunes 04:30) si es trimestral o anual.

---

## 5. La puerta: la cadena de generación y `validar.py`

```bash
PY=~/.openinfraes-venv/bin/python      # o python3
$PY scripts/agregados.py
$PY scripts/fuentes_visor.py
$PY scripts/catalogo.py
$PY scripts/esquema_campos.py
$PY scripts/vocabulario.py             # si has tocado códigos
$PY scripts/cifras.py
$PY scripts/snapshot.py
$PY scripts/validar.py                 # tiene que decir RESULTADO: VERDE
```

`validar.py` comprueba, entre otras cosas: que cada capa del visor tiene su GeoJSON y su procedencia
(recibo junto al fichero, recibo de carpeta o entrada en `fuentes.json`), que no arranca encendida,
que no hay ids repetidos, que hay diccionario para todos los campos y que las cifras del README
cuadran. **Rojo = no se publica.**

Si has regenerado una capa troceada: `python3 scripts/partir.py` antes de validar; si los trozos no
son los del fichero de hoy, `validar.py` sale ROJO.

Y se verifica **en lo que se sirve**, no en lo que está guardado:

```bash
git push origin HEAD:main && git ls-remote origin main | head -1
curl -sI "https://ntizar.github.io/OpenInfraES/datos/<fichero>.geojson?cb=$(date +%s)" | head -1
```

Pages tarda 3-5 minutos y la caché miente: sin `?cb=` no has comprobado nada.

---

## 6. Que el MCP la vea (automático, pero compruébalo)

Las capas de `CAPAS` con fichero entran solas en `es.capa.lista`, `es.capa.esquema`,
`es.capa.consulta`, `es.capa.agregado` y `es.capa.cerca` — no hay que registrar herramienta nueva.
Después de la cadena:

```bash
$PY scripts/mcp_openinfra.py --test            # arranca y llama a cada herramienta
$PY scripts/mcp_openinfra.py --list-tools | grep "<id>"   # (si el filtro existe; si no, es.capa.lista)
```

Si la capa merece herramienta propia (como `es.agua.lagos` o `es.ine.buscar`), se añade a
`HERRAMIENTAS` en `scripts/mcp_openinfra.py` con `description` que empiece por lo que hace en una
frase, `inputSchema` estricto (`additionalProperties: false`) y un `ejemplo` — el `--test` llama a
cada herramienta con su ejemplo. Y si es canónica frente a otra, dilo en la descripción: «usa X en
su lugar».

---

## 7. Presupuesto de rendimiento del visor

Una capa nueva **no puede hacer que el mapa pese más de lo que pesa**. Reglas medidas:

| Señal (la mide `nueva_capa.py`) | Qué hacer |
|---|---|
| > 3 MB o > 40.000 objetos | trocear en `PARTIR`; sin campo territorial, simplificar o WMS/PMTiles |
| > 1 MB | simplificar líneas a 13 m y redondear a 5 decimales |
| > 25.000 puntos | `zoomMin:8` (más abajo, agrupados; por debajo del zoom la capa se atenúa) |
| puntos densos | `zoomDetalle` 9–14; la burbuja lleva la cifra dentro; en móvil la celda crece ×1,8 |
| imagen (ortofoto, ruido, relieve) | WMS `tipo:"wms"`, no un GeoJSON |
| teselas | `tipo:"tm"` (PMTiles), ficha completa bajo demanda |
| más de 250.000 puntos | PMTiles por zoom o servidor; el visor no es para eso |

El visor ya está optimizado en: carga bajo demanda (abre vacío), índice por celdas de 0,25° de
grado con preparación incremental (>10.000 puntos → ~4 ms/turno, medido), agrupación por celda con
color dominante, dibujo sólo de lo que cae en la vista y `paradas-autobus` de 207.881 objetos en
13 trozos de ~750 KB. No lo empeores con una capa que lo intente a lo bruto.

Detalle completo: [`docs/RENDIMIENTO-Y-DATOS.md`](RENDIMIENTO-Y-DATOS.md) y las reglas de la
[`GUIA.md`](../GUIA.md).

---

## 8. Checklist de terminado

- [ ] `scripts/nueva_capa.py <fichero>` sin avisos de duplicado; encaje aplicado (troceo/simplificado/zoom).
- [ ] Script generador con `--probar`, escritura atómica y recibo completo (fuente, editor, URL, licencia, fecha de dato y de descarga, n, kb).
- [ ] Si toca fusionar con una capa existente, se fusionó; si es intermedia, está en `INTERMEDIOS`.
- [ ] Entrada en `fuentes_visor.py`, `cadenas.py`, `catalogo.py` (TTL) y objeto en `CAPAS` con `on:false`.
- [ ] Campos nuevos con etiqueta y unidad (`esquema_campos.py`); códigos en `vocabulario.json` por (capa, campo).
- [ ] Cadena completa ejecutada y `validar.py` → **VERDE** (sin avisos nuevos).
- [ ] `mcp_openinfra.py --test` en verde y `es.capa.lista` enseña la capa.
- [ ] Cron con intérprete absoluto si la fuente se refresca.
- [ ] Commit `feat(capa): <id> — …` y push; URL de Pages comprobada con `?cb=`.

---

## 9. Errores que ya costaron una tarde

| Síntoma | Causa | Arreglo |
|---|---|---|
| Fichero de 42 bytes | geometría `Point` tratada como `MultiPoint` | mirar `geometry.type` |
| HTTP 500 desde el segundo bloque | el REST del IGN no pagina con `resultOffset` | `returnIdsOnly` + `OBJECTID IN (...)` |
| GeoJSON de 27 MB | un vértice por metro | Douglas-Peucker |
| Capa «SIN DECLARAR» en Salud | id del array ≠ clave de `fuentes.json` | `ALIAS_FICHERO` |
| El catálogo cuenta el doble | fuente intermedia listada como capa | `INTERMEDIOS` |
| Push rechazado en el cron | cambios locales en el clon de producción | trabajar en otro clon |
| Cron rojo por un 503 de la fuente | el script trató el fallo de red como suyo | `estado: heredado` en el recibo y rc=0 |
| `KeyError` en el informe final | un campo del recibo no está en todas las fichas | `.get()` al imprimir; rellenar el recibo |
| `ModuleNotFoundError` en el cron | el wrapper usa el venv (`~/.openinfraes-venv`) y falta el paquete | `~/.openinfraes-venv/bin/pip install <paquete>` y anotarlo |
| Cifras del README desfasadas | prosa escrita a mano | la prosa la reescribe `scripts/cifras.py` |
| Test de chat rojo sin que nada se rompa | comparaba una frase literal | comparar por patrón («paradas», «606») |
