# OpenInfraES — la infraestructura de España, en datos

**[Atlas de Madrid](madrid.html)** · [Fuentes y método](docs/ATLAS-MADRID.md) · 179 municipios, 21 distritos y 131 barrios.

**Visor:** <https://openinfraes-ntizar-ntizar.apps.nan.builders> · **Copia estática:** <https://ntizar.github.io/OpenInfraES/>

**273 capas en 22 grupos temáticos** · 728.011 objetos · 1.435 campos distintos · 28 organismos · sin clave de API

No es un mapa con datos pegados detrás: es **un dato ordenado que además se puede mirar**. Cada capa
con ficha declara de qué organismo sale, de cuándo es, qué licencia tiene y qué significa cada uno de
sus campos. Las **10 entradas sin ficha completa** (5 capas de datos y 5 de teselas del NAP) aparecen
marcadas al final del índice; es deuda declarada, no un dato inventado. Cualquier cifra que se lea aquí
se puede volver a contar con un script, y cualquier número que se sirva en el visor viene de un
fichero que sigue en el repositorio.

Lo que se puede hacer con él:

- **Mirar** capas sobre cartografía del IGN, con ficha por elemento (atributos, procedencia y
  qué otros datos hay a menos de 30 km).
- **Preguntar en castellano** — «¿cuántas paradas de autobús hay en Santander?», «¿cuánto ruido hay
  en Madrid?», «llévame a Bilbao» — y que conteste contando el dato, no describiéndolo.
- **Consumirlo como API o como MCP**, para que otro programa (o un agente) use las mismas capas.
- **Regenerarlo**: ningún dato está escrito a mano. Cada fichero sale de un script y lleva su recibo.

> Hecho con ❤️ por David Antizar · datos © los organismos citados y los colaboradores de OpenStreetMap (ODbL)

---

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
   objetos). Hoy 7, como el ruido del MITECO o el relieve del IGN.
3. **No lo tengo** — se dice. Nunca se pone un cero.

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
| **Agua** | 89 | 118.994 |
| **Costas** | 40 | 13.541 |
| **Transporte** | 37 | 275.923 |
| **Medio ambiente** | 23 | 24.514 |
| **Generación** | 9 | 9.952 |
| **Demografía** | 8 | 54.290 |
| **Ciudad** | 8 | 56.752 |
| **Servicios** | 7 | 51.618 |
| **Almacenamiento** | 6 | 4.721 |
| **Gas** | 6 | 843 |
| **DGT · Tráfico** | 6 | 15.648 |
| **Economía** | 5 | 11.003 |
| **Tiempo real** | 5 | 12.457 |
| **Riesgo** | 5 | 10.253 |
| **Red eléctrica** | 4 | 5.593 |
| **Clima** | 4 | 3.318 |
| **Vivienda** | 2 | 8.130 |
| **Sanidad** | 2 | 3.951 |
| **Equipamientos** | 2 | 3.540 |
| **Relieve** | 2 | 19.739 |
| **Riesgo de inundación** | 2 | 3.115 |
| **Patrimonio** | 1 | 20.116 |
| **Total** | **273** | **728.011** |
<!-- INDICE:FIN -->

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
vivienda y equipamientos sanitarios.

**El INE, entero.** Además de las capas, hay un catálogo de series del INE levantado preguntando al
propio servicio: qué operaciones tiene (166), cuáles son sus tablas y, dentro de cada tabla, qué
serie es cuál. De ahí salen **1.201 series buscables** de 1.412 recogidas —totales, desgloses por sexo
y edad, e índices—, cada una con su último dato, su unidad y su periodo. Se entra por
`es.ine.buscar` («hipotecas», «salarios», «alquiler», «ocupación hotelera») y el histórico se baja
con `es.ine.serie`. Las ponderaciones, los duplicados entre tablas y las series que el INE dejó de
publicar se quedan fuera de la búsqueda: siguen en el fichero, pero no salen a la primera pantalla.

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

**En el chat** (botón 🗣 del visor, o `POST /api/chat`):

```bash
curl -s -X POST https://openinfraes-ntizar-ntizar.apps.nan.builders/api/chat \
  -H 'Content-Type: application/json' -d '{"q":"¿cuántas paradas de autobús hay en Santander?"}'
# -> "Santander (Cantabria): 606 paradas."
```

| Le preguntas | Contesta |
|---|---|
| ¿cuántas paradas de autobús hay en Santander? | **606** en el término municipal · **207.881** en toda España |
| ¿cuánto ruido hay en Madrid? | **65 dB** de día y **55** de noche a <150 m, y avisa de que son isófonas |
| ¿cuántas farmacias hay en Santander? | **92**, del perfil municipal del MITECO |
| ¿cuál es la renta media de Madrid? | **43.003 €** |
| ¿cuántos embalses hay en Galicia? | **34**, contando solo los que declaran comunidad |
| informe de Cantabria | población, paradas, embalses, humedales, nitratos, vertidos, ríos y carreteras |
| llévame a la calle Mayor 1 de Madrid | vuela, ficha la dirección y da el código postal |

Lo que entiende hoy: **contar** por municipio, comunidad, provincia o España; **sumar kilómetros**;
**informes** de un municipio o una región; **aire** (ICA y peor estación); **tráfico** (cámara, IMD,
y aviso de lo que la DGT no publica); **ruido** (isófonas y umbrales de la OMS); **transporte**
(ruta entre dos puntos, salidas de parada con el horario del día real); **perfil municipal**
(farmacias, renta, paro, densidad…); **llevarme a** una dirección (CartoCiudad).

La pieza que evita alucinaciones: **el modelo elige verbo y entidad; el código resuelve y calcula**.
Si no hay regla, se dice; no se improvisa una cifra.

**Como API.** `GET /api/salud` (estado), `POST /api/chat`, `GET /api/parada?lat=…&lon=…&r=400`,
`GET /api/horarios`, `POST /api/transcribir`.

[Estudios de cobertura entre capas](docs/ESTUDIOS-MCP.md)

**Como MCP.** El servidor MCP se sirve en producción: `POST https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp`
(JSON-RPC 2.0, Streamable HTTP, sin clave ni registro) y su página con las instrucciones para Claude,
ChatGPT, Gemini, Claude Code, Cursor y VS Code en `GET /mcp`. 39 herramientas sobre las mismas capas
que ve el visor, más seis del INE: resumen coyuntural, indicador, territorio, lista, `es.ine.buscar`
—que busca en las 166 operaciones del INE: **1.201 series buscables** de 1.412 recogidas— y
`es.ine.serie`, el histórico de una serie por su código.
La herramienta `es.viaje.barato` busca el viaje más barato en tren+vuelo con **precios reales** de
Renfe y Ryanair para una fecha (aeropuertos alternativos incluidos); vive en `viaje_barato.py`,
port a biblioteca estándar de `tripes` y `renfe-cli` (MIT). Detalle y límites: `docs/viaje-barato.md`.
Cada respuesta trae la fuente, la licencia, la fecha del dato y el enlace a su ficha
(`meta.como_citar`). Cómo se añadió y qué patrón sigue: `docs/MCP-FEDERADO.md`.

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

Las puertas que no se saltan:

- `scripts/validar.py` — procedencia, esquema, vocabulario, cifras de prosa, ámbito medido.
- `scripts/cifras.py` — reescribe toda cifra del README y de las fichas desde los ficheros.
- `scripts/probar_chat.py` — las preguntas reales del chat, antes de tocar nada.
- `.github/workflows/validar.yml` — lo mismo en la CI: si no sale verde, no se publica.

## Estado

**Estas cifras no se escriben a mano**: `scripts/cifras.py` las cuenta de los ficheros en cada refresco.

| | |
|---|---|
| Capas en el visor | **273** |
| Grupos temáticos | **22** |
| Objetos | **728.011** |
| Campos distintos documentados | **1.435** |
| Entradas en el catálogo | **299** |
| Organismos citados | **28** |
| Capas servidas por WMS (imagen) | 10 |
| Tamaño de `datos/` | 642 MB |

**Lo que se actualiza solo** (basta relanzar el script): demanda y mix de REE cada 5 minutos,
tráfico en vivo (incidencias y paneles de la DGT), posición de los trenes, precio del día siguiente
de OMIE, avisos de AEMET con polígono, ICA del aire, focos de calor, precios de carburante.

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

- **Repo:** `github.com/Ntizar/OpenInfraES`. `main` es producción.
- **CI:** `validar.yml` en cada push; `refresco.yml` para las series vivas.
- **App:** contenedor en NaN Cloud, servido por `servidor_nan.py`.
- **Pages:** copia estática de los datos en `ntizar.github.io/OpenInfraES` (para descargar un GeoJSON
  suelto sin levantar nada).
- **Caché:** si cambias un asset, cambia su token de versión. Publicar no es desplegar.

## Licencia y atribución

Los datos son de sus organismos: MITECO, MITMA, IGN, INE, Eurostat, REE, DGT, AEMET, CSN, CORES,
Enagás, ENRESA, Renfe, Adif, EMSC-CSEM, I-ReWater HUB, OurAirports, NASA FIRMS y GDACS — cada capa
lleva su licencia en la ficha. Los datos derivados de OpenStreetMap son **ODbL 1.0** y se atribuyen
en el visor. El código es de David Antizar.
