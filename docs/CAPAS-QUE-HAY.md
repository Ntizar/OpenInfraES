# Las capas que hay, contadas por familias

Listado narrativo heredado del README (21-dic-2026). El índice generado y siempre al día es
[`INDICE-DATOS.md`](INDICE-DATOS.md): aquí se cuenta qué hay y qué no; allí, capa por capa, con cifras.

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
