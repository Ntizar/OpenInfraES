# OpenInfraES — la infraestructura de España, en datos

[Estado del sistema](estado.html) · [Diagnóstico JSON](ESTADO.json) · [Operación](docs/HERMES.md) · [Relevo](docs/HANDOFF.md)

![OpenInfraES — el visor con embalses y depuradoras sobre el centro de España](docs/img/visor.png)

[Madrid en el mapa](https://openinfraes-ntizar-ntizar.apps.nan.builders/#madrid) · **[Comparador de Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/madrid.html)** · [Fuentes y método](docs/ATLAS-MADRID.md) · 179 municipios, 21 distritos y 131 barrios.
[Fichas GIS por municipio, provincia y comunidad](docs/GIS.md) · [Tasación de vivienda libre en Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=9&lat=40.53&lng=-3.81&c=madrid-tasacion) · MCP `es.gis.ficha`


[Índice de fuentes externas](https://openinfraes-ntizar-ntizar.apps.nan.builders/catalogo.html#fuentes) · [Guía de consulta y actualización](docs/INDICE.md)

Busca por palabras y formato en las fuentes de España y los catálogos de la Comunidad y el Ayuntamiento de Madrid. Usa el filtro España para localizar Catastro, INE, IGN, transporte, energía y fuentes internacionales con cobertura española. En el MCP utiliza `es.fuentes.buscar` para localizar una ficha y sus descargas, y `es.madrid.certificados` para consultar la distribución de calificaciones energéticas por municipio. Las referencias externas se contabilizan aparte de las capas del visor.

**Fichas territoriales de Madrid.** Busca un municipio y despliega su ficha. En Madrid capital puedes navegar por distritos y barrios dentro del panel. Los 179 municipios enlazan las descargas INSPIRE de edificios, parcelas y direcciones. Cada indicador enlaza a su fuente. El selector cambia el territorio de consulta y conserva la vista del mapa. En el MCP usa `es.madrid.ficha` con `{"escala":"barrio","codigo":"011"}` para consultar Palacio y su relación con Centro.

**Visor:** <https://openinfraes-ntizar-ntizar.apps.nan.builders> · **Copia estática:** <https://ntizar.github.io/OpenInfraES/>

**375 capas en 26 grupos temáticos** · 1.033.142 objetos · 1.856 campos distintos · 41 organismos · sin clave de API

OpenInfraES permite explorar infraestructuras de España, cruzar capas y consultar los datos desde un asistente. El visor muestra los objetos sobre el mapa. El servidor MCP permite contarlos, filtrarlos y recuperar su procedencia.

- [Abrir el visor](https://openinfraes-ntizar-ntizar.apps.nan.builders/) y [consultar el catálogo](https://openinfraes-ntizar-ntizar.apps.nan.builders/catalogo.html).
- [Conectar un asistente](https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp) o [probar una consulta](#consultar-el-mcp).
- [Comprobar el servicio](https://openinfraes-ntizar-ntizar.apps.nan.builders/api/salud) y [ver el historial del monitor](https://github.com/Ntizar/OpenInfraES/actions/workflows/monitor.yml).

**Antes de citar una cifra**, comprueba el ámbito, la fecha de medición, la cobertura y la licencia de la fuente. Una capa puede estar disponible aunque sus datos hayan caducado. Las entradas del catálogo incluyen productos que no se dibujan como capas independientes.

> Hecho con ❤️ por David Antizar · datos © los organismos citados y los colaboradores de OpenStreetMap (ODbL)

---

Las seis vistas eléctricas comparten la fuente de plantas de REE y ELECTRA. Filtran por tecnología y no se suman al inventario. Uso informativo con reutilización restringida.

[Bombeo hidráulico](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=7&lat=40.3&lng=-3.7&c=gen-bombeo) · [Solar termoeléctrica](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=7&lat=40.3&lng=-3.7&c=gen-termosolar) · [Cogeneración](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=7&lat=40.3&lng=-3.7&c=gen-cogeneracion) · [Ciclos combinados](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=7&lat=40.3&lng=-3.7&c=gen-ciclos) · [Fotovoltaica](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=7&lat=40.3&lng=-3.7&c=gen-fv) · [Eólica](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=7&lat=40.3&lng=-3.7&c=gen-eolica)

## Madrid desde el MCP

El [servidor MCP](https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp) y el mapa leen el mismo [atlas territorial](datos/atlas_madrid.json). Empieza por `es.madrid.ficha` para consultar una zona completa. Usa `es.madrid.indicadores` para descubrir variables y `es.madrid.comparar` para obtener los valores de una o varias zonas. Se pueden usar sin Qwen ni clave de modelo.

| Herramienta | Argumentos de ejemplo | Resultado |
|---|---|---|
| `es.madrid.ficha` | `{"escala":"municipio","codigo":"28079"}` | Madrid capital por defecto. Incluye indicadores, referencias, unidades, fuentes y enlaces al mapa |
| `es.madrid.ficha` | `{"escala":"barrio","codigo":"011"}` | Palacio. Conserva los ceros iniciales de los códigos |
| `es.madrid.indicadores` | `{"escala":"distrito","buscar":"peatón"}` | Claves y metadatos de esa escala |
| `es.madrid.comparar` | `{"escala":"municipio","indicadores":["agua_hab","luz_hab"],"zonas":["28079","28005"]}` | Madrid y Alcalá de Henares. Omite zonas para consultar todos los territorios. Hasta ocho indicadores |
| `es.madrid.trafico` | `{"limite":20}` | Celdas de 250 m con más expedientes compatibles de 2025 |
| `es.capa.lista` | `{"grupo":"Madrid"}` | Capas fijas y herramientas para explorar el atlas |

Prueba directa con JSON-RPC sobre HTTP

```bash
curl -sS https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"es.madrid.ficha","arguments":{"codigo":"28079"}}}'
```

En la respuesta estructurada, cada indicador de la ficha incluye `valor`, `unidad`, `url` de procedencia, `capa` y `mapa`. El identificador `atlas-<escala>-<clave>` sirve para abrir la vista temática. Para consultar esos valores desde el MCP usa la clave en `es.madrid.comparar`. Las herramientas genéricas de capas trabajan con los ficheros fijos.

## Madrid en el mapa

Abre [Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/#madrid) o selecciona Madrid en Indicadores territoriales. El mapa conserva su tema, las capas activas y los controles de comparación.

1. Elige la escala. El corte actual ofrece 131 indicadores para 179 municipios, 146 para 21 distritos y 122 para 131 barrios. Son 254 claves distintas, algunas compartidas entre escalas.
2. Busca dentro del selector y pulsa **Añadir al mapa**. Por ejemplo, abre [agua por habitante](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=8&lat=40.53&lng=-3.81&c=atlas-municipio-agua_hab) o [electricidad por habitante](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=8&lat=40.53&lng=-3.81&c=atlas-municipio-luz_hab). Cada escala reutiliza su geometría. El color representa hasta cinco grupos por cuantiles. El gris indica ausencia de dato.
3. Pulsa un territorio para leer su valor o abre la información de la capa para consultar la fuente. Añade otra variable, entra en **Activas** para comparar y usa **Enlace** para compartir la vista. El [comparador](https://openinfraes-ntizar-ntizar.apps.nan.builders/madrid.html) ofrece tabla y CSV.

**Cobertura y actualización.** Madrid capital está incluida en los municipios. Distritos y barrios son desgloses alternativos de la capital. Evita sumarlos entre sí o atribuirles consumos municipales. Cada indicador lleva su propio periodo. El agua del Canal y la electricidad incluyen todos los usos facturados. La electricidad cubre solo parte de la energía. Las claves `agua_hab`, `agua_total`, `agua_variacion` y sus equivalentes `luz_*` indican valor anual por habitante, total anual y cambio porcentual por habitante frente al año anterior. La tasación de vivienda libre distingue antigüedad y variaciones trimestral y anual. Un valor ausente se conserva como `null`.

El flujo de datos ejecuta `python scripts/consumos_locales.py` y después `python scripts/madrid_series.py` desde la raíz para incorporar consumos y la última tasación local al atlas. Las demás series mantienen su corte hasta regenerar el atlas con sus fuentes. Consulta [metodología y limitaciones](docs/ATLAS-MADRID.md). Verifica la integración con `python scripts/test_atlas_madrid.py`. La copia de GitHub Pages permite consultar el mapa y el CSV. El MCP se sirve en NaN.


Los grupos de tráfico, vivienda, economía, sanidad y equipamientos reúnen [ocho capas con sus fuentes y campos de consulta](docs/ATLAS-MADRID.md#capas-del-grupo-madrid-en-el-visor-general). Incluyen siniestros con víctimas por municipio, expedientes de la Policía Municipal por distrito, barrio y celda de 250 m, compraventas de vivienda, afiliación, desfibriladores y centros educativos. Para contar siniestros en el MCP, suma el campo indicado en la ficha. Contar los polígonos devuelve el número de territorios.

## En imágenes

**El visor.** España entera con la red de 400 y 220 kV y el parque de generación: 24.575 objetos
pintados en una sola vista, todos descargados de su fuente y todos contables con un script.

![El visor de OpenInfraES con la red eléctrica y la generación](docs/img/visor.jpg)

**El chat haciendo lo que dice que hace**: contar, avisar de lo que no hay, y volar al sitio.

![El chat del visor: dos preguntas, dos respuestas contadas y el mapa moviéndose](docs/img/chat.gif)

*«¿Cuántas paradas de autobús hay en Santander?»* → **606** en el término municipal y **207.881** en
toda España, con la capa encendida y el mapa en Santander. *«¿Cuánto ruido hay en Madrid?»* → **65 dB
de día y 55 de noche** a menos de 150 m, por encima de los umbrales de la OMS, **avisando** de que son
isófonas oficiales y no el nivel de cada fachada. Ninguna de las dos cifras está escrita a mano: las
dos salen de contar el fichero.


## Cómo funciona

Cuatro etapas, y una regla que las cruza todas: **lo que no se puede volver a medir, no se sirve**.

```mermaid
flowchart LR
    subgraph F["1 · Fuentes"]
        F1["WFS · WMS · REST<br/>MITECO, IGN, MITMA, Adif"]
        F2["CSV y JSON abiertos<br/>INE, DGT, AEMET, REE"]
        F3["GTFS y GTFS-RT<br/>NAP, Renfe"]
        F4["Overpass<br/>OpenStreetMap"]
    end
    subgraph C["2 · Conectores · scripts/"]
        C1["un script por fuente<br/>descarga · normaliza · mide"]
        C2["simplificar.py<br/>Douglas-Peucker"]
    end
    subgraph D["3 · El dato · datos/"]
        D1["capa.geojson"]
        D2["capa_recibo.json<br/>fuente · fecha · objetos"]
        D3["esquema.json<br/>qué es cada campo"]
        D4["vocabulario.json<br/>qué significa cada código"]
        D5["fuentes.json · catalogo.json · capas.json"]
    end
    subgraph P["4 · Producto"]
        P1["index.html<br/>visor Leaflet + IGN"]
        P2["chat_openinfra.py<br/>frase → verbo"]
        P3["servidor_nan.py<br/>/api/chat · /api/parada"]
        P4["MCP<br/>las capas como herramientas"]
    end
    F1 --> C1
    F2 --> C1
    F3 --> C1
    F4 --> C1
    C1 --> D1
    C1 --> D2
    C1 --> C2
    C2 --> D1
    D1 --> D3
    D1 --> D4
    D2 --> D5
    D1 --> P1
    D3 --> P2
    D4 --> P2
    D5 --> P1
    P2 --> P3
    D1 --> P4
    P1 --> Q["GitHub Pages + CI<br/>si validar.py no sale verde, no se publica"]
```

**Lo que se entiende al mirarlo:** ninguna fuente llega al visor directamente. Todas pasan por un
script que descarga, normaliza y **mide**; el resultado es un GeoJSON con un recibo al lado. El
esquema y el vocabulario son los que convierten ese GeoJSON en algo que se puede leer y contestar.
El producto (visor, chat, API, MCP) no inventa nada: lee esos ficheros.

## Las piezas del repositorio

| Ruta | Qué es |
|---|---|
| `index.html` | El visor entero: un solo fichero con Leaflet, el array `CAPAS` y los paneles. Sin build, sin bundler. |
| `catalogo.html` | **El catálogo navegable**: todas las capas, el significado de cada campo, su organismo y su licencia, con buscador y filtro de fuente oficial. Generado por `scripts/catalogo_html.py`; no carga ni un vértice. |
| `docs/INDICE-DATOS.md` | **El índice completo, capa por capa**: qué aporta cada una, objetos, editor, licencia, fecha del dato, fecha de descarga, URL y método. Generado por `scripts/indice_datos.py`. |
| `scripts/` | **Un conector por fuente**. Cada uno con `--probar` (cuenta sin escribir) y `--tope N`. |
| `scripts/ine_catalogo.py` | **El barrido del INE**: pregunta al servicio qué operaciones tiene, cuáles son sus tablas y qué serie es el total de cada una. Semanal, con caché fuera del repo. |
| `scripts/ine_limpia.py` | Clasifica ese barrido —total, desglose, índice, ponderación, duplicado, caducada— y decide qué se puede buscar. |
| `scripts/auditar_fichas.py` | Dice qué capa no puede enseñar nada al pinchar, con el listón puesto según el tipo: un punto se conforma con su nombre, un polígono tiene que traer número. |
| `datos/` | GeoJSON, recibos, índices, agregados y series. Es la base de datos. |
| `tp/` | Motor de transporte público: índice GTFS (paradas, líneas, horarios) y planificador. |
| `chat_openinfra.py` | Frase en castellano → `{verbo, texto, acciones}`. Reglas deterministas primero; modelo solo si no reconoce. |
| `servidor_nan.py` | El servidor de producción: estáticos + `/api/chat`, `/api/parada`, `/api/horarios`, `/api/salud`, `/api/transcribir`. |
| `ia.js` | Cliente del chat en el visor: dictado, ejecución de acciones, ficha. |
| `docs/` | La letra pequeña: `DATOS.md`, `FUENTES.md`, `PROYECTO.md`, `PENDIENTES.md`, `AUDITORIA.md`, `MCP-FEDERADO.md`. |
| `.github/workflows/` | `validar.yml` (la puerta del dato) y `refresco.yml` (lo que se actualiza solo). |

## Qué es cada dato

Una capa no es un `.geojson` suelto. Son **seis artefactos** que se generan en cadena, y cada uno
responde a una pregunta distinta.

```mermaid
flowchart TD
    A["fuente<br/>(WFS, CSV, GTFS…)"] -->|"script de la fuente"| B["capa.geojson<br/>la geometría y los atributos"]
    A -->|"el mismo script"| C["capa_recibo.json<br/>¿de dónde, de cuándo, cuántos?"]
    B -->|"esquema_campos.py"| D["esquema.json<br/>¿qué significa cada campo y en qué unidad?"]
    B -->|"vocabulario.py"| E["vocabulario.json<br/>¿qué quiere decir cada código?"]
    C -->|"catalogo.py"| F["catalogo.json<br/>el contrato: organismo, licencia, fecha"]
    D --> G["capas.json<br/>lo que lee el agente"]
    E --> G
    F --> G
    G -->|"validar.py"| H{"¿cuadra?"}
    H -->|"sí"| I["visor · chat · API · MCP"]
    H -->|"no"| J["rojo: no se publica"]
```

| Artefacto | Qué significa | Ejemplo |
|---|---|---|
| `datos/<capa>.geojson` | La capa: `FeatureCollection` con la geometría y los atributos tal como los publica la fuente (nombres normalizados, unidades medidas). | `datos/perfil_municipal.geojson` — 8.128 municipios |
| `datos/<capa>_recibo.json` | **El recibo**: endpoint, organismo, licencia, fecha de descarga, número de objetos y las trampas de la fuente. Es lo que permite volver a bajar el dato y comprobar que sigue igual. | «MITECO · CSV 156 MB, geometría al final» |
| `datos/esquema.json` | **Qué es cada campo**: etiqueta legible, unidad, cobertura, valores posibles, si sirve para cruzar. Sin esto, un `imd` es un número mudo. | `imd` → «Intensidad media diaria (veh/día)» |
| `datos/vocabulario.json` | **Qué significa cada código**, por (capa, campo) y nunca global: `yes` no es lo mismo en un puente que en una vía. Traduce, conserva siglas y declara lo que no se puede traducir. | `dismount` → «desmonte» |
| `datos/fuentes.json` | La ficha de cada fuente: título, editor, licencia, actualización, número de objetos y URL. | `paradas-autobus` → NAP/MITMA, 207.881 |
| `datos/catalogo.json` | El contrato normalizado que audita la CI: capa, organismo, oficial sí/no, licencia. | `paradas-autobus` → NAP, oficial |
| `datos/capas.json` | El inventario que lee el agente: etiqueta, grupo, tipo, campos, clave territorial, verbos. | una entrada por capa |
| `datos/simplificado/` | Copia con menos vértices de las capas gordas (Douglas-Peucker). Es lo que baja el navegador. | ríos: 11,3 → 1,1 MB |
| `datos/<capa>/` | Trozos por provincia o comunidad de las capas enormes: se carga solo el que se mira. | `paradas-autobus/` — 53 trozos |
| `datos/indice_municipios.json` | Índice precalculado capa → municipio. Recorrer todas las capas tardaba más de 500 s; el índice tarda 0,2 s. | 32 capas con municipio |
| `datos/agregado_*.csv` | Tablas agregadas para análisis rápido sin abrir el GeoJSON. | generación por comunidad |
| `datos/store/`, `datos/oficial/` | Intermedios del pipeline. **No se sirven**: no son capas. | — |

**Los tres estados de un dato**, que el visor distingue siempre:

1. **Medido** — hay fichero, hay recibo y hay número. Se puede contar.
2. **Servido por otro** — capas `wms`: se pintan pero no cuentan como capa con datos (son imagen, no
   objetos). Hoy 36, como el ruido del MITECO o el relieve del IGN.
3. **No lo tengo** — se dice. Nunca se pone un cero.

## Refrescos Hermes: integridad y concurrencia

Los capturadores de calidad del aire e incidencias y paneles DGT publican el dato y su recibo con SHA-256 calculado sobre los bytes exactos, bajo el mismo bloqueo que el comprobador de huellas. El redondeo semanal no modifica estas tres instantáneas selladas. Un fichero realmente adulterado sigue dando error.

En la VM, configura **todos** los crons (vivo, diario, semanal) para que pasen por el mismo bloqueo de checkout, por ejemplo:

```bash
bash /ruta/OpenInfraES/scripts/refresco_con_bloqueo.sh bash ~/.hermes/scripts/openinfra-semanal.sh
```

Usa la misma forma para los otros dos crons. El bloqueo cubre desde la descarga hasta el commit/push. En cada cron, sigue la [secuencia de prevalidación](docs/HERMES.md) antes de descargar y antes de sellar. La validación final es obligatoria. No vuelvas a modificar datos entre sellado y publicación. Si falla un productor, conserva la pareja anterior; no selles una descarga incompleta ni tapes una discrepancia de huella. Los recibos con estado heredado indican el último dato bueno, no un dato recién medido.

## Capas visibles y perfil municipal

El catálogo muestra todas las capas por defecto; «Solo aquí» limita voluntariamente la lista al ámbito del mapa sin ocultar las capas activas. Las líneas de 400 y 220 kV se pueden activar en cualquier escala del visor.

Demografía → Perfil municipal ofrece 17 vistas de indicadores del MITECO con datos de 2023: población, variación, densidad, edad, demografía, educación, renta, actividad, conectividad y acceso a servicios. Son vistas del mismo conjunto de 8.128 municipios, **no registros nuevos**; el punto es representativo del municipio y el gris significa dato ausente. El MCP permite consultar cada ID y agregar el campo temático (no sumar porcentajes ni distancias).

Las estaciones completas de AEMET y las zonas vulnerables a nitratos de junio de 2026 proceden del catálogo OGC del MITECO. Se descargaron 111 estaciones y 580 registros de zona respectivamente; no son observaciones meteorológicas en directo ni certificaciones de calidad de agua.

## Comparar dos capas

En **Explorar**, busca y activa una capa. Cambia la búsqueda para añadir otra de cualquier grupo. En **Activas**, elige dos y pulsa **Comparar**. Alterna A, B y Ambas sin mover el mapa. **Salir** recupera la selección previa. Las series de calidad del agua están dentro de Agua.

El engranaje permite fijar hasta cuatro indicadores y cambiar el presupuesto de capas del navegador. La cifra en MB estima el peso de los ficheros cargados. El consumo real de memoria depende también de las geometrías, el dibujo y las teselas.

En móvil, **Capas** abre las carpetas, **Buscar** localiza lugares, **Energía** permite explorar el mix y la previsión y **Más** reúne las opciones del mapa. En transporte NAP, toca una parada para consultar franjas semanales y salidas programadas cuando estén disponibles en el servidor.

**Riesgo de inundación** incluye áreas fluviales de 10, 50, 100 y 500 años y marinas de 100 y 500 años. T es un periodo de retorno. T=100 representa un 1 % de probabilidad anual de igualar o superar el evento de referencia. Las superficies se consultan en el WMS del MITECO. Las zonas sin color pueden carecer de estudio.

Consulta las [colecciones del MITECO y su estado de incorporación](docs/DATOS-CANDIDATOS.md).

## Los datos que hay

> **Índice completo, capa por capa: [`docs/INDICE-DATOS.md`](docs/INDICE-DATOS.md)** — qué es cada capa, cuántos
> objetos tiene, **quién publica el dato**, con qué licencia, de cuándo es el dato y de cuándo la
> descarga, la URL exacta de la fuente y el método (WFS, CSV, GTFS, API). Se genera con
> `python3 scripts/indice_datos.py`; no se escribe a mano.

<!-- INDICE:INICIO (lo reescribe scripts/indice_datos.py) -->
| Grupo | Capas | Objetos |
|---|---:|---:|
| **Agua** | 103 | 176.972 |
| **Costas** | 43 | 13.948 |
| **Transporte** | 41 | 276.149 |
| **Medio ambiente** | 31 | 31.124 |
| **Demografía** | 28 | 62.489 |
| **Generación** | 16 | 10.004 |
| **Vivienda** | 11 | 8.850 |
| **DGT · Tráfico** | 11 | 27.397 |
| **Servicios** | 11 | 179.871 |
| **Ciudad** | 9 | 56.808 |
| **Economía** | 9 | 26.208 |
| **Gas** | 8 | 851 |
| **Clima** | 7 | 4.867 |
| **Almacenamiento** | 6 | 4.721 |
| **Geología** | 6 | 29.803 |
| **Tiempo real** | 5 | 12.439 |
| **Riesgo** | 5 | 10.250 |
| **Red eléctrica** | 4 | 5.593 |
| **Sanidad** | 3 | 4.130 |
| **Equipamientos** | 3 | 3.719 |
| **Patrimonio** | 3 | 26.630 |
| **Riesgo de inundación** | 3 | 6.467 |
| **Agricultura** | 3 | 11.992 |
| **Referencias territoriales** | 2 | 103 |
| **Relieve** | 2 | 19.739 |
| **Mar** | 1 | 14.724 |
| **Suelos** | 1 | 7.294 |
| **Total** | **375** | **1.033.142** |
<!-- INDICE:FIN -->

Para consultar los 102 municipios de Cantabria, abre **Indicadores territoriales** y selecciona Cantabria. El límite autonómico está disponible en ese mismo selector.

**Transporte** — paradas de autobús del NAP, metro y cercanías, red de Adif y AVE, puertos y
terminales, aeropuertos y aeródromos, peajes y cabinas, túneles y puentes, IMD por tramo, vías
verdes, caminos de Santiago, ferris y transporte por cable.

**Agua** — masas superficiales y subterráneas, embalses, demarcaciones, captaciones, presas,
trasvases, canales, EDAR, ETAP, desaladoras, dominio público hidráulico y zonas protegidas.

**Calidad del agua** — nitratos, fósforo, plaguicidas, eutrofización, macroinvertebrados, aguas de
baño, zonas sensibles y vulnerables, cada serie con su año.

**Costas** — tramos y fichas del litoral, índices de vulnerabilidad, riesgo por crudo en Canarias,
zonas inundables marinas y áreas de importancia ambiental.

**Riesgo de inundación** — ARPSI, láminas de inundación y mapas de peligrosidad.

**Medio ambiente** — Red Natura 2000, espacios protegidos, emisiones, vertederos, incendios,
residuos, ruido y calidad del aire.

**Demografía** — municipios, población, densidad, renta, paro y perfil socioeconómico municipal.

**Economía** — tejido productivo, vivienda turística, paro registrado y denominaciones de origen.

**Generación y red eléctrica** — plantas por tecnología y potencia, aerogeneradores, líneas de 400
y 220 kV, subestaciones e interconexiones.

**Gas** — regasificación, almacenamiento, interconexiones y conducciones.

**Ciudad, servicios y equipamientos** — sanidad, docencia, cementerios, zonas verdes, deporte,
comercio, logística, antenas, minería, prisiones y acuicultura.

**DGT · Tráfico** — cámaras, paneles, incidencias y puntos de recarga de la red estatal.

**Tiempo real** — carburante por surtidor, trenes en vivo, ICA del aire, focos de calor y
estaciones de cercanías.

**Clima** — estaciones y zonas de AEMET, viento y agregados por provincia.

**Riesgo** — avisos de AEMET, terremotos, alertas GDACS, superficie quemada y fallas activas.

**Relieve, patrimonio, vivienda y sanidad** — sombreado y curvas de nivel, patrimonio del IGN,
vivienda (parque, protección y demanda de calefacción, ERESEE 2020) y equipamientos sanitarios.

**El INE, entero.** Además de las capas, hay un catálogo de series del INE levantado preguntando al
propio servicio: qué operaciones tiene (166), cuáles son sus tablas y, dentro de cada tabla, qué
serie es cuál. De ahí salen **1.201 series buscables** de 1.412 recogidas —totales, desgloses por sexo
y edad, e índices—, cada una con su último dato, su unidad y su periodo. Se entra por
`es.ine.buscar` («hipotecas», «salarios», «alquiler», «ocupación hotelera») y el histórico se baja
con `es.ine.serie`. Las ponderaciones, los duplicados entre tablas y las series que el INE dejó de
publicar se quedan fuera de la búsqueda: siguen en el fichero, pero no salen a la primera pantalla.

**Economía, política y sociedad.** Lo que no es infraestructura viene federado del MCP público de
[¿Cómo va España?](https://comovaespana.es/mcp/): 54 herramientas y 683 indicadores oficiales —paro,
PIB, IPC, vivienda y alquiler, renta, cuentas públicas, presupuestos, Gobierno, elecciones y
encuestas, leyes del BOE, contratos— con datos por municipio (8.100), provincia, comunidad y UE.
Sus esquemas pesan 121 KB (≈30.000 tokens), así que no se cargan enteros: se llega con dos puertas,
`es.espana.catalogo` (busca por tema; sin consulta, índice por grupos) y `es.espana.consultar`
(ejecuta la herramienta y devuelve su JSON con fuente, enlace y `como_citar`). Ver
[¿Cómo va España?, federado](docs/COMO-VA-ESPANA.md).

Cada fila del [índice de capas](docs/INDICE-DATOS.md) dice qué capa lo aporta, con qué organismo,
licencia, fecha y URL.

## Las reglas que hacen que el dato sirva

Estas no son estilo: cada una sale de un error que ya se cometió.

- **La unidad solo se escribe cuando la fuente la declara.** Suponerla es peor que dejarla vacía.
- **Un cero falso es peor que un «no lo tengo».** Si el MITECO no publica un dato para un municipio,
  se dice; no se rellena con 0.
- **Un municipio inventado es peor que ninguno.** El municipio se asigna por polígono del INE, nunca
  por proximidad.
- **Fuente oficial y más nueva primero.** Cuando dos capas enseñan lo mismo, se queda la oficial y
  la otra se retira del visor; y la ficha (`fuentes.json`) no puede contradecir al recibo, porque es
  lo que se lee para decidir qué es oficial.
- **Nada repetido, todo accesible.** `scripts/duplicados.py` y `scripts/auditar_capas.py` lo
  comprueban: todas las capas en el visor, 0 identificadores y 0 etiquetas repetidas.
- **No se reinterpretan siglas.** `Mg`, `Co` y `Gnl` de Puertos se conservan y se explican.
- **Los códigos se traducen por (capa, campo).** `yes` en un puente no significa lo mismo que `yes`
  en una vía ciclista.
- **El día de la semana no se supone.** El índice GTFS guarda tres perfiles (laborable, sábado,
  domingo) y un festivo nacional usa el de domingo, con el Viernes Santo calculado.
- **Lo que se publica se verifica en lo que se sirve**, no en el repositorio: el HTML y el JavaScript
  pueden no coincidir.

## Cómo se usa

**En el navegador.** Entra, elige capas en el panel, pincha un elemento: ficha con atributos, números,
procedencia y «qué hay a menos de 30 km». La base cartográfica es del IGN (WMTS), no de Leaflet por
defecto.

**Sin saber qué hay.** Antes de encender nada, el botón **▦ Catálogo** abre
[`catalogo.html`](catalogo.html): todas las capas, su organismo, su licencia, cuántos objetos
tienen y **qué significa cada uno de sus campos**, con buscador y filtro `solo fuente oficial`. Es
la respuesta a «¿esto lo tenéis?» en un segundo y sin descargar los GeoJSON.

**En el chat**, pregunta en castellano y especifica el territorio. Puedes consultar la respuesta y las herramientas utilizadas.

```bash
curl -sS https://openinfraes-ntizar-ntizar.apps.nan.builders/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"q":"¿Cuántos cementerios hay en la provincia de Burgos?"}'
```

## Consultar el MCP

[Directorio de fuentes](estado.html) · [Ejemplo de aforos](estado.html?capa=aforos). La API ofrece `GET /api/fuentes` y `GET /api/fuentes?capa=aforos`. En MCP usa `es.datos.fuente` con `{"capa":"aforos"}`. La comprobación de integridad compara el archivo base con su recibo. La disponibilidad del proveedor se indica por separado.

Para recorrer las capas, usa `es.capa.lista` con `{"campos":false,"limit":25,"offset":0}` y continúa con `siguiente` hasta recibir null. Para el histórico de fósforo, llama a `es.agua.lagos` con `{"familia":"fosforo-total","estacion":"045040100"}`. Las fichas de las capas anuales permiten consultar la misma serie.

La URL del conector es `https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp`. Con GET se abre la guía de conexión. Con POST se envían peticiones JSON-RPC 2.0. El registro incluye 51 herramientas sobre las mismas capas del visor y otros productos, incluidas las seis del INE y las dos que federan el MCP de ¿Cómo va España? Consulta `tools/list` para conocer el inventario exacto y los argumentos de cada herramienta.

```bash
curl -sS https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"es.capa.agregado","arguments":{"id":"ciudad-cementerios","zona":"provincia de Burgos"}}}'
```

| Pregunta | Herramienta y argumentos | Resultado de referencia del 13 de diciembre de 2026 |
|---|---|---:|
| Cementerios de la provincia | `es.capa.agregado` · `{"id":"ciudad-cementerios","zona":"Burgos"}` | 1.050 |
| Cementerios del municipio | `es.capa.agregado` · `{"id":"ciudad-cementerios","zona":"municipio de Burgos"}` | 8 |
| Núcleos de la provincia | `es.capa.agregado` · `{"id":"nucleos","zona":"provincia de Burgos"}` | 1.274 |
| Municipios de la provincia | `es.capa.consulta` · `{"id":"municipios","filtros":{"provincia":"09"}}` | 371 |

En nombres compartidos, `zona` prioriza la provincia. Para una comunidad puedes escribir `C.A. de Madrid`. El argumento `filtros` debe ser un objeto JSON. En `es.capa.esquema`, la muestra determina la cobertura de cada campo. Comprueba `inventario_completo` antes de descartar un campo.

En una respuesta, revisa `result.isError`, `result.structuredContent`, `result.meta.frescura` y `result.meta.aviso`. Si `parcial` es verdadero, el valor no representa un total. Una fuente caducada puede servir para un análisis histórico. Un feed vacío no permite inferir cuántos trenes circulan.

**Viajes.** En HTTP, si una ruta o búsqueda de precios tarda más de ocho segundos, el servidor devuelve `estado: pendiente`. Repite la misma consulta pasados cinco segundos para recoger el cálculo en ese proceso. Un reinicio puede interrumpirlo. Los precios de Renfe y Ryanair dependen de la disponibilidad de los proveedores y pueden proceder de una caché de hasta seis horas. Vueling no está integrada. Una búsqueda parcial no garantiza el precio mínimo.

[Estudios de cobertura](docs/ESTUDIOS-MCP.md) · [Viajes y límites](docs/viaje-barato.md) · [Arquitectura MCP](docs/MCP-FEDERADO.md) · [¿Cómo va España?](docs/COMO-VA-ESPANA.md)

## Cómo se añade o se cambia una capa

```mermaid
flowchart LR
    A["1 · script en scripts/<br/>--probar y --tope"] --> B["2 · datos/<capa>.geojson<br/>+ _recibo.json"]
    B --> C["3 · vocabulario.py<br/>y esquema_campos.py"]
    C --> D["4 · capa en index.html<br/>y datos/capas.json"]
    D --> E["5 · validar.py + cifras.py"]
    E -->|verde| F["commit · CI · despliegue"]
    E -->|rojo| A
```

## Comprobaciones automáticas

Desde la raíz del repositorio con Python 3.12 y los datos descargados, ejecuta las comprobaciones que necesites.

| Comando | Qué comprueba |
|---|---|
| `python -m unittest scripts.test_contratos` | Sin red. Protocolo, provincias, códigos INE, unidades, vigencia, licencias, proveedores, caché y horarios CRTM. |
| `python scripts/validar.py` | Integridad, procedencia y coherencia de los ficheros. |
| `python scripts/cifras.py --check` | Correspondencia entre las cifras generadas y la documentación. |
| `python scripts/mcp_openinfra.py --test` | Arranque por entrada estándar y una llamada por herramienta. Algunas consultan proveedores externos. |
| `python scripts/monitor_mcp.py --intentos 9` | Salud y respuestas reales de producción. Reintenta cada 30 segundos si falla. |

El conjunto sin red se ejecuta en las solicitudes de cambio a `main`, en la validación de la rama, antes del commit del refresco horario y al construir la imagen. Si falla durante la construcción, la imagen no se completa. Los recuentos de referencia se revisan contra la fuente cuando cambia un inventario. En carburantes, la prueba cuenta las estaciones de Toledo directamente en el GeoJSON.

El monitor está programado dos veces por hora. Una versión inesperada, una cifra incoherente o una caída persistente hacen fallar la ejecución. Una fuente vencida con advertencia visible se registra como aviso. Consulta el [historial de validaciones](https://github.com/Ntizar/OpenInfraES/actions/workflows/validar.yml) y el [monitor público](https://github.com/Ntizar/OpenInfraES/actions/workflows/monitor.yml).

## Estado

**Estas cifras no se escriben a mano**: `scripts/cifras.py` las cuenta de los ficheros en cada refresco.

| | |
|---|---|
| Capas en el visor | **411** (375 indexadas y 36 WMS) |
| Grupos temáticos | **26** |
| Objetos | **1.033.142** |
| Campos distintos documentados | **1.856** |
| Entradas en el catálogo | **390** |
| Organismos citados | **41** |
| Capas servidas por WMS (imagen) | 36 |
| Tamaño de `datos/` | 892 MB |

El refresco horario intenta actualizar las series de energía, tráfico, meteorología y horarios. Cada fuente tiene su propia frecuencia y puede fallar. La resolución de cinco minutos de una serie no implica que la copia publicada tenga cinco minutos de antigüedad. Para REE y ENTSO-E, el MCP advierte cuando la edad supera 90 minutos. El boletín de Meteoalarm y los polígonos de AEMET se comprueban por separado.

**Límites conocidos** (declarados en `docs/`, no escondidos):

- El contenedor de producción **no puede bajar los releases GTFS** completos: las horas de paso
  reales de una parada se sirven desde el índice local; si falta, la respuesta dice por qué
  (`salidas_motivo`) y se da el intervalo publicado.
- La **DGT no publica estado del tráfico** en abierto: se contesta con cámara + IMD, y se avisa.
- Las **isófonas de ruido** son curvas oficiales, no el nivel de cada fachada: el MITECO no publica
  por debajo de 55 dB y no hay datos de edificio para modelar como hace MAdB.
- La **IMD es de 2021**: es el último año con datos en el servicio de la DGC.
- Los **carriles bici de Madrid** son de OSM; el dato oficial del Ayuntamiento está pendiente.
- Sin fuente oficial con geometría: **trasvases, conducciones y puentes menores** se cubren con OSM
  y se declara.
- Las **EDAR** no las publica nadie completas: se fusionan IGN, I-ReWater y OSM, y cada ficha dice
  de qué fuente viene cada campo.

## Publicar y desplegar

El [refresco de GitHub Actions](https://github.com/Ntizar/OpenInfraES/actions/workflows/refresco.yml) publica 46 ficheros en [datos-vivos](https://github.com/Ntizar/OpenInfraES/tree/datos-vivos). NaN Cloud comprueba si hay una revisión nueva cada dos minutos y la activa sin reiniciar el servidor. Si una descarga falla, mantiene la última copia aceptada. Comprueba la revisión en `publicacion` dentro de [salud](https://openinfraes-ntizar-ntizar.apps.nan.builders/api/salud).

Los cambios de código y el publicador externo de la VM siguen escribiendo en `main`. Esos despliegues pueden devolver HTTP 503. La [copia estática](https://ntizar.github.io/OpenInfraES/) sirve los ficheros de la rama de código y puede ir por detrás del canal en vivo.

[Configuración del despliegue](docs/despliegue-nan-cloud.md) · [Flujo de refresco](.github/workflows/refresco.yml)

## Licencia y atribución

Los datos son de sus organismos: MITECO, MITMA, IGN, INE, Eurostat, REE, DGT, AEMET, CSN, CORES,
Enagás, ENRESA, Renfe, Adif, EMSC-CSEM, I-ReWater HUB, OurAirports, NASA FIRMS y GDACS — cada capa
lleva su licencia en la ficha. Los datos derivados de OpenStreetMap son **ODbL 1.0** y se atribuyen
en el visor. El código es de David Antizar.

### Inundaciones por punto o código postal

En **Punto**, toca el mapa y pulsa **Consultar inundaciones y CP**. También puedes buscar cinco cifras y elegir el punto de referencia de CartoCiudad. Comprueba la ubicación exacta en el mapa. El CP cercano procede de geocodificación inversa y puede corresponder al portal más próximo.

Cada botón alterna una capa del [SNCZI](https://sig.mapama.gob.es/snczi/). Los periodos de retorno fluviales son 10, 50, 100 y 500 años y los marinos 100 y 500. El porcentaje anual corresponde al evento de referencia. Se consulta un píxel WMS de aproximadamente un metro, con incertidumbre en los bordes. Sin coincidencia puede indicar falta de estudio. Una fuente fallida se marca como no disponible. Los escenarios no calculan superficie postal ni calado. No es un sistema de alerta.

API en el servidor NaN · `GET /api/inundacion?cp=01001` o `?lat=41.658&lon=-0.877`. MCP · `es.punto.inundacion` con los mismos parámetros. Consulta bajo demanda a MITECO e IGN, sin fecha de estudio uniforme. Se comparten las coordenadas con ambos servicios.

**Subida topográfica en cm**. Tras consultar el punto de destino pulsa «Elegir punto del río» y toca el cauce a menos de 1,5 km. La API y MCP aceptan además `rio_lat`, `rio_lon` y opcionalmente `cota` absoluta del agua en metros en la referencia vertical del MDT. Ejemplo en Zaragoza · `/api/inundacion?lat=41.65867&lon=-0.87838&rio_lat=41.658&rio_lon=-0.87838`.

Se consulta el [MDT del IGN](https://servicios.idee.es/wcs-inspire/mdt?service=WCS&request=GetCapabilities) a paso aproximado de 5 m. Se busca la menor cota máxima de un camino entre ambas celdas, por cuatro vecinos y con margen de 250 m. Se resta la cota aportada o la del MDT en el punto del cauce, que puede representar el fondo o una lámina histórica. El resultado mínimo es cero. Los centímetros son una unidad de presentación. Cambian con la malla, el punto y las barreras representadas. Se omiten dinámica, drenaje y posibles rodeos externos. No usar para emergencias ni como predicción del nivel de un aforo.

### Cartografía y vuelos históricos

En el selector de fondo están el MTN actual, las primeras ediciones MTN25 y MTN50 y los catastrones. El selector de vuelos permite comparar la ortofoto actual con 26 vuelos o campañas del IGN, desde el americano de 1956–1957 hasta PNOA 2024. El corte se mueve con el deslizador y se guarda en el enlace. La cobertura de cada campaña es parcial. Las zonas blancas no prueban ausencia de edificación. [Ejemplo en Zaragoza](https://ntizar.github.io/OpenInfraES/#z=15&lat=41.6582&lng=-0.8775&b=orto&vuelo=AMS_1956-1957&corte=54).

En Capas se pueden buscar las 24 nuevas imágenes WMS por nombre o año.

- Ocupación del suelo · cubierta y usos actuales, SIOSE 2005, 2009, 2011 y 2014, CORINE 1990, 2000, 2006, 2012 y 2018.
- Agricultura y medio ambiente · recintos y cultivo declarado SIGPAC desde zoom 16, formaciones, tipo de bosque y usos del Mapa Forestal.
- Agua y riesgo · red hidrográfica y zona de flujo preferente, distinta de los escenarios por periodo de retorno.
- Relieve, geología y cartografía · LiDAR, puntos acotados, MAGNA y GEODE 1:50.000, minutas históricas y nombres geográficos.

La ficha enlaza el servicio oficial y la leyenda cuando está publicada. El control Datos cambia la opacidad. Las consultas de atributos dependen de la respuesta y los permisos del servidor de origen. El MCP reconoce los mapas en es.puedo_responder y devuelve el enlace, sin inventar recuentos vectoriales. La fecha de las capas sin edición explícita depende del proveedor.

Inventario de referencia [RustGIS Capas de España](https://github.com/robermaps/rustgis-capas-espana/tree/9578e49). Servicios directos IGN/CNIG y PNOA © IGN CC BY 4.0, CORINE © UE Copernicus, MITECO, FEGA e IGME-CSIC bajo las condiciones de cada organismo. No se redistribuyen teselas.
