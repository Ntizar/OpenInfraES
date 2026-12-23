# Aforos históricos de la DGC (1973–2024)

Serie histórica de intensidad media diaria (IMD) por estación de la **Dirección General de
Carreteras** (Ministerio de Transportes), con la **edición** que publica cada año, la **página**
del PDF oficial y la **URL** de la fuente. Lo que pinta el visor es lo que dice el boletín: no se
recalcula ningún total ni se rellena ningún hueco.

```
historico/
  fuentes.json              manifiesto de documentos (edición, publicación, URL, estado)
  equivalencias_manual.json equivalencias verificadas a mano (con evidencias)
  parsear.py                lee los informes «Evolución histórica de una estación»
  glifos.py                 recupera texto de PDFs con fuentes sin /ToUnicode (sin OCR)
  cartoteca.py              lee las fichas de la Cartoteca del IGN
  cartoteca.json            catálogo de los mapas nacionales de tráfico (1960, 1969, 1975, 1976)
  extraer.py                descarga + extrae por lotes; caché por sha256 en historico/crudo/
  normalizar.py             convierte historico/crudo/ en historico/datos/ (visor y MCP)
  generar.py                extraer + normalizar, en un comando
  consultas.py              API de consulta (la usan servidor.py, el MCP y los tests)
  informe.py                agregados del informe nacional (panel fijo, provincias, carreteras,
                            pesados, cobertura, calidad) -> datos/informe.json
  servidor.py               servidor MCP propio (opcional; el federado ya trae es.aforos.*)
  aforos.js                 módulo del visor: selector de año, comparador, gráfico, mapa, export
  test.cjs                  pruebas del módulo del visor con los datos reales
  datos/                    lo que sirve el visor (versionado, regenerable)
  crudo/                    caché de extracción (ignorado por git)
```

## Cobertura real

La serie tiene **89.252 filas** (estación × año), **3.539 estaciones** con algún dato y **52 años**
(1973–2024). El máximo anual son **3.369 estaciones en 2018**. La cobertura **no es constante** y se
declara tal cual: un año con pocas estaciones se marca `muestra_parcial` (menos de la mitad del
máximo) y el visor lo dice en lugar de presentarlo como red nacional.

| Año | Estaciones | Provincias | % del máximo | Muestra parcial |
|----:|-----------:|-----------:|-------------:|:---------------:|
| 1973 | 1 | 1 | 0,0 % | sí |
| 1977 | 12 | 9 | 0,4 % | sí |
| 1981 | 157 | 43 | 4,7 % | sí |
| 1989 | 1.539 | 43 | 45,7 % | sí |
| 1993 | 1.802 | 43 | 53,5 % | — |
| 2001 | 2.380 | 43 | 70,6 % | — |
| 2009 | 2.863 | 43 | 85,0 % | — |
| 2013 | 3.140 | 43 | 93,2 % | — |
| 2018 | 3.369 | 44 | 100 % | — |
| 2022 | 2.325 | 44 | 69,0 % | — |
| 2024 | 1.252 | 43 | 37,2 % | sí |

Por qué: los boletines anuales publican la serie completa de cada estación de su clase, así que
cada edición aporta los años que le toca cubrir. **1973–1977** solo existe en anejos de estudios
concretos (aquí, el anejo 06 del estudio 15-AL-3700 con la ficha de El Ejido). **1978–1988** sale de
los boletines que recogen esa ventana en las fichas de estación. **1989–2024** es la parte densa.
**2024** baja a 1.252 estaciones porque las ediciones de 2024 todavía no traen todas las estaciones
de las ediciones anteriores (el boletín de secundarias de 2024 se sirve vacío, ver más abajo).

`datos/cobertura.json` trae, además, `por_provincia` de cada año. La suma por provincia cuadra
siempre con el total del año (lo comprueban los tests).

## Fuentes

Todas oficiales, del Ministerio de Transportes (antes Fomento/MITMA). Las ediciones son PDF por
clase de estación en `https://cdn.transportes.gob.es/portal-web-transportes/carreteras/red_carreteras/trafico/datos_historicos_1960_aforo/`.

| Documento | Clase | Edición | Publicado | Filas | URL |
|---|---|---|---:|---:|---|
| `datos_historicos_primarias_2024.pdf` | primarias | 2024 | 02/09/2025 | 12.112 | [PDF](https://cdn.transportes.gob.es/portal-web-transportes/carreteras/red_carreteras/trafico/datos_historicos_1960_aforo/datos_historicos_primarias_2024.pdf) |
| `datos_historicos_permanentes_2024.pdf` | permanentes | 2024 | 02/09/2025 | 19.166 | [PDF](https://cdn.transportes.gob.es/portal-web-transportes/carreteras/red_carreteras/trafico/datos_historicos_1960_aforo/datos_historicos_permanentes_2024.pdf) |
| `datos_historicos_primarias_2022.pdf` | primarias | 2022 | 12/03/2024 | 831 | [PDF](https://cdn.transportes.gob.es/portal-web-transportes/carreteras/red_carreteras/trafico/datos_historicos_1960_aforo/datos_historicos_primarias_2022.pdf) |
| `datos_historicos_permanentes_2022.pdf` | permanentes | 2022 | 12/03/2024 | 251 | [PDF](https://cdn.transportes.gob.es/portal-web-transportes/carreteras/red_carreteras/trafico/datos_historicos_1960_aforo/datos_historicos_permanentes_2022.pdf) |
| `datos_historicos_secundarias_2022.pdf` | secundarias | 2022 | 12/03/2024 | 28.338 | [PDF](https://cdn.transportes.gob.es/portal-web-transportes/carreteras/red_carreteras/trafico/datos_historicos_1960_aforo/datos_historicos_secundarias_2022.pdf) |
| `hcoberturas18_201219.pdf` (p. 197) | coberturas | 2018 | 23/09/2019 | 28.509 | [PDF](https://cdn.fomento.gob.es/portal-web-drupal/hcoberturas18_201219.pdf#page=197) |
| `anejo_06._planeamiento_y_trafico.pdf` (p. 44) | anejo | 2018 | — | 45 | [PDF](https://cdn.mitma.gob.es/portal-web-drupal/participacion_publica/15-al-3700/anejo_06._planeamiento_y_trafico.pdf#page=44) |

* **Metadatos de estación** (situación, carretera, PK, clase): `mapatrafico.mitma.es/2022/Visor/datos/GIS/estaciones.js`,
  GeoJSON con `properties['estación']` y coordenadas.
* **Informe por estación** (ficha individual de la DGC): `mapatrafico.mitma.es/{2021|2022}/informes/estaciones/Hist%C3%B3ricos/{CÓDIGO}_Total.pdf`.
  Se enlaza al usuario, no se usa como fuente de la serie.
* **Secundarias 2024**: `datos_historicos_secundarias_2024.pdf` devuelve **HTTP 200 con 0 bytes**
  (comprobado el 2026-12-23). La fuente queda en `fuentes.json` con `estado: "vacio_en_origen"` y la
  edición vigente de secundarias es la de 2022. `extraer.py` se niega a guardar un PDF vacío.

### Cartoteca del IGN

Los **mapas nacionales de tráfico** de 1960, 1969, 1975 y 1976 existen como cartografía escaneada:
no traen tabla de IMD por estación, así que **no se usan para cifras** y se integran como **fuente
cartográfica**: `cartoteca.json` (y el bloque `cartoteca` de `datos/fuentes.json`) guarda el año del
mapa, el año de **publicación** (1960→1961, 1975→1977), escala, signatura y la ficha del IGN:

| Mapa | Año del mapa | Publicación | Escala | Signatura | Ficha |
|---|---:|---:|---|---|---|
| Mapa de la circulación | 1960 | 1961 | 1:1.000.000 | 44-B-28 | [003766](https://www.ign.es/web/catalogo-cartoteca/resources/html/003766.html) |
| Mapa de aforos | 1969 | 1969 | 1:1.000.000 | 44-B-7 | [003687](https://www.ign.es/web/catalogo-cartoteca/resources/html/003687.html) |
| Mapa de aforos | 1975 | 1977 | 1:1.000.000 | 44-B-18 | [003688](https://www.ign.es/web/catalogo-cartoteca/resources/html/003688.html) |
| Mapa de aforos | 1976 | 1977 | 1:1.000.000 | 44-B-32 | [003689](https://contenido.ign.es/web/catalogo-cartoteca/resources/html/003689.html) |

`python3 historico/cartoteca.py --refrescar fichas` vuelve a leer las cuatro fichas si el IGN cambia
el HTML (las fichas están copiadas en `historico/cartoteca/`).

## Esquema de los datos

`datos/estaciones.json` — catálogo: `id`, `nombre`, `prov`, `carretera`, `pk`, `tipo`, `configurac`,
`lat`, `lon`, `clases` (de qué boletines salió), `anio_min`, `anio_max`, `n_anios`, `notas`,
`codigos_historicos`.

`datos/series/<provincia>.json` — filas por estación. Cada fila:

```
[0] anio  [1] imd  [2] ligeros  [3] pesados  [4] pct_pesados  [5] dias_aforo
[6] pct_funcionamiento  [7] crec_total  [8] crec_ligeros  [9] crec_pesados
[10] edicion (año del boletín)  [11] fuente (índice de la leyenda de datos/fuentes.json)
[12] pagina  [13] avisos (opcional, separados por «;»)
```

`datos/anual/<año>.json` — las estaciones de un año para el mapa:
`[codigo, imd, ligeros, pesados, dias, funcionamiento, edicion, fuente]`.

`datos/cobertura.json` — por año: `estaciones`, `provincias`, `porcentaje_del_maximo`,
`muestra_parcial`, `fuentes`, `por_provincia`; más `max_estaciones_anio` y `estaciones_serie`.

`datos/fuentes.json` — `leyenda` (índice → id de documento), `fuentes` (documento → título,
organismo, URL, edición, publicado, clase, licencia) y `cartoteca`.

`datos/equivalencias.json` — `equivalencias` (`de`, `a`, `tipo`, `origen`, `verificado`, `evidencia`,
años) y `cambios_trazado`. Las generadas a partir de las notas del boletín salen con
`verificado: false`; las verificadas a mano están en `equivalencias_manual.json` con sus pruebas.

## Reglas de calidad

1. **El año del dato manda**; la edición se guarda aparte (`edicion`, `fuente`, `pagina`). Un dato de
   1973 publicado en el boletín de 2018 es `anio: 1973, edicion: 2018`.
2. **Por año y estación manda la edición más reciente**; si otra edición publica valores distintos
   se conserva **toda** la versión en `conflictos` y la fila canónica lleva el aviso
   `conflicto_entre_ediciones`. Hay **1.228** conflictos así.
3. **No se recalculan totales**: la IMD y el % de pesados se guardan como los publica el boletín.
   Si `imd` difiere de `ligeros + pesados` más de un 5 % se marca `total_no_suma` (1.012 filas) y se
   deja la cifra oficial.
4. **0 días de aforo = estimación de la DGC**, no medición directa (aviso `estimacion`, 19.901
   filas). En la exportación CSV sale en la columna `medicion`.
5. **Ceros anómalos** (IMD 0 con días de aforo, como E-100-0 en 1982): se conservan tal cual, se
   marcan `cero_anomalo` (408 filas) y quedan **fuera de las variaciones**.
6. **Equivalencias** (traslado o cambio de código) solo unen series en los años que una no cubre;
   los años de solape se conservan como los publica cada boletín y se comprueba que coinciden.
7. `dias_mayor_que_366` (288 filas) avisa de valores imposibles del propio boletín; `sin_dias`
   (70) marca filas donde el boletín no imprime días.

## Cifras de control

E-100-0 (El Ejido; después AL-100-0), regresión de los tests:

| Año | IMD | Ligeros | Pesados | % pesados |
|----:|---:|---:|---:|---:|
| 1973 | 6.005 | 4.933 | 892 | 14,85 |
| 1974 | 5.908 | 4.834 | 921 | 15,58 |
| 1975 | 6.503 | 5.295 | 1.013 | 15,57 |
| 1976 | 7.089 | 5.751 | 1.154 | 16,27 |
| 1977 | 7.710 | 6.347 | 1.171 | 15,18 |

* 1973→1977: **+1.705 veh/día (+28,4 %)**.
* 1978–1981 coinciden exactamente con AL-100-0 (8.443, 10.178, 10.603 y 10.107 veh/día) y la
  equivalencia está verificada por población, autovía y cambio de PK (404,63 → 824,37).
* 1982: IMD 0 → se conserva y queda fuera de las variaciones.
* **A-15-1 en 2022**: IMD 17.868 en las dos ediciones; días de aforo **0** (edición 2022) y **57**
  (edición 2024), % de funcionamiento 0 y 100. Se guardan las dos versiones y la canónica es la de
  2024 con `conflicto_entre_ediciones`.
* **C-52-3 (Puente Ulla, N-525 PK 321,75)**: empieza en **1974** (5.867 veh/día; la IMD publicada no
  es la suma de categorías: 4.742 + 973) y llega a 2024.

## Consultar

**MCP federado** (ya disponible en el servidor de OpenInfraES, sin montar nada):

| Herramienta | Para qué |
|---|---|
| `es.aforos.buscar` | estaciones por código, carretera, localidad o provincia; qué años tienen |
| `es.aforos.serie` | serie de una estación entre dos años, con edición, página y enlace |
| `es.aforos.comparar` | 1 a 6 estaciones: variación entre el primer y el último año válido |
| `es.aforos.cobertura` | cobertura real por año y provincia, con la marca de muestra parcial |

**Servidor propio** (opcional, `pip install mcp`): `python3 historico/servidor.py`.

**Visor**: botón **Aforos** (en escritorio, barra de acciones; en móvil, «••• Más») y dentro del
grupo **Transporte** de la mesa de capas. Abre un diálogo con selector de año y provincia, buscador,
comparador de dos estaciones y de periodo, indicador (IMD, ligeros, pesados, % pesados, días, %
funcionamiento), gráfico, mapa del año, tabla con enlace a la página del PDF y exportación CSV y
GeoJSON. Todo se lee de `historico/datos/` en el navegador: ningún cálculo en servidor.

## Automatización

```sh
python3 historico/extraer.py --resumen            # qué hay y qué falta (sin red)
python3 historico/extraer.py --descubrir          # busca ediciones nuevas en el CDN
python3 historico/extraer.py --lote 2             # extrae 2 documentos pendientes
python3 historico/extraer.py --refrescar <id> --forzar   # rehace un documento
python3 historico/normalizar.py                   # regenera historico/datos/
python3 historico/generar.py                      # las dos cosas seguidas
```

* **Incremental e idempotente**: cada documento se identifica por su `sha256`; `historico/crudo/<id>.json`
  es la caché y solo se reescribe si cambia el PDF. Se puede cortar y volver: sigue donde quedó.
* **Espacio**: `extraer.py` borra el PDF en cuanto lo extrae, exige 120 MB libres antes de descargar
  y no guarda nada que pase de ahí. Los anejos grandes (36 MB y 25 MB) se procesan por páginas.
* **Determinista**: sin OCR ni servicios. Cuando un PDF trae las fuentes sin `/ToUnicode`
  (anejos agregados), `glifos.py` reconstruye el texto por la huella de los contornos de las
  fuentes embebidas; si no puede, la fila se descarta y se cuenta, no se adivina.
* **Sin tokens**: ni el parseo ni la normalización llaman a un modelo.

## Informe nacional (y `es.aforos.informe`)

El visor abre el **informe** al activar cualquiera de las capas de aforos (`hermes-aforos`,
`hermes-imd-*`, `hermes-pct-pesados`), desde el botón «Informe» del diálogo de aforos o desde
«Ver informe nacional» en la ficha del grupo Transporte. Sale de `datos/informe.json` (56 KB),
que escribe `normalizar.py` con `historico/informe.py`:

| bloque | qué dice |
|---|---|
| `panel` | **panel fijo**: estaciones con dato válido en 1988 y en 2024 (431) — mediana de su IMD y de su % de pesados en cada año; un año se lee si ≥ 80 % del panel tiene dato. Es la única lectura temporal honesta: la red de estaciones cambia cada año. 1988: 5.791 → 2007: 9.398 (máximo) → 2020: 5.787 (mínimo, COVID) → 2024: 7.570 veh/día. |
| `resumen` | por año, mediana de IMD (con p25/p75) y mediana del % pesados de **la muestra de ese año** — con la advertencia de que la muestra cambia (2024 tiene 1.252 estaciones: ⚠ parcial). |
| `tramos` | variación entre dos años por **provincia** y por **carretera** (1988→2024, 2000→2024, 2010→2024): mediana de la variación de cada estación presente en los dos años, con p25/p75 y nº de estaciones; solo grupos con ≥ 3 estaciones. |
| `pesados` | mediana del % de pesados por provincia en el último año (Soria 29,7 % · Burgos 23,9 % · Ciudad Real 23,0 % en 2024). |
| `cobertura` | estaciones y provincias por año; años marcados muestra parcial. |
| `calidad` | conflictos entre ediciones (1.228), equivalencias (31) y avisos: estimaciones (19.901), `total_no_suma` (1.012), ceros anómalos (408), > 366 días (288), sin días (70). |

Reglas: las medianas se calculan **sin los ceros anómalos y sin IMD = 0**; no se recalcula ningún
total publicado; el fichero dice que **no son totales nacionales** (la muestra no es la red).

Igual por MCP: `es.aforos.informe` con `tema` = `resumen | panel | provincias | carreteras |
pesados | cobertura | calidad`, `desde`, `hasta`, `minimo`, `limite`. Calcula en el momento con
`historico/informe.py` (no lee el fichero precalculado), así que acepta cualquier intervalo.

```bash
python3 historico/informe.py --tema panel --json           # el mismo cálculo, en línea de comandos
python3 historico/informe.py --tema provincias --desde 1990 --hasta 2024 --limite 10 --json
```

## Pruebas

```sh
python3 -m unittest scripts.test_historico_aforos -v     # 21 pruebas de datos y reglas
node historico/test.cjs                                  # 10 pruebas del módulo del visor
python3 scripts/mcp_openinfra.py --test                  # autochequeo del MCP (incluye es.aforos.*)
```

Las de datos cubren la regresión de E-100-0, el solape con AL-100-0, el cero de 1982, las dos
ediciones de A-15-1, que no se recalculan totales, C-52-3 desde 1974, la trazabilidad de cada fila,
la cobertura por año y provincia y la cartoteca del IGN.

## Límites conocidos

* 1973–1977 solo está la ficha de El Ejido: son anejos de estudios, no hay boletín nacional de
  esos años en el CDN.
* No hay OCR instalado en la VM; los PDFs con texto vacío (pág. 44 del anejo, pág. 197 del estudio
  de coberturas) se resuelven con `glifos.py`. Si un PDF nuevo viniera solo como imagen, habría que
  instalar OCR y las filas saldrían marcadas como tal.
* La cartografía del IGN no se georreferencia ni se digitaliza: es fuente documental.
* La ruta HTML del portal `transportes.gob.es/.../datos-historicos-de-aforo` devuelve 404
  (comprobado el 2026-12-23); las ediciones se localizan por el CDN.
