# OpenInfraES · Infraestructuras y territorio de España

Explora un municipio, compara redes de transporte y energía o consulta los datos desde un agente. El visor, el catálogo y el servidor MCP comparten identificadores para que puedas reproducir una consulta y comprobar su fuente.

[**Abrir el visor**](https://openinfraes-ntizar-ntizar.apps.nan.builders/) · [Movilidad de Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=9&lat=40.49&lng=-3.68&c=crtm-esm24) · [Catálogo](https://openinfraes-ntizar-ntizar.apps.nan.builders/catalogo.html) · [Mapas del ANE](https://openinfraes-ntizar-ntizar.apps.nan.builders/ane.html) · [Estado](https://openinfraes-ntizar-ntizar.apps.nan.builders/estado.html) · [Presentación](docs/PROYECTO.md) · [MCP](https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp)

## Empieza en 30 segundos

1. Abre el visor y busca «INE 28079», una provincia o un código postal. El mapa abre sin capas para limitar la descarga.
2. Activa una capa y pulsa sobre un objeto. Revisa la unidad, la fecha de referencia y el enlace al organismo. En móvil usa **Capas → Activas** para comparar o retirar capas.
3. Para analizar un cambio, abre **Más → Movilidad**. Guarda una referencia y compara con el escenario propuesto.

| Objetivo | Guía |
|---|---|
| Saber qué datos hay | [Inventario](#cómo-leer-el-inventario) · [Índice temático](#qué-hay-dentro) |
| Estimar el efecto de nuevas viviendas | [Ejemplo reproducible de Los Berrocales](docs/MOVILIDAD.md#del-dato-al-escenario) |
| Evaluar una línea o un corredor | [Encuestas, telefonía y oferta](docs/MOVILIDAD.md#origen-destino-y-oferta) |
| Dimensionar vehículos y calcular €/viaje | [Flotas y costes](docs/MOVILIDAD.md#flotas-y-costes) |
| Consultar desde un agente | [Conexión MCP](#conexión-mcp) · [Herramientas](docs/CONSULTAS.md#cómo-lo-usa-un-agente) |
| Incorporar fuentes y diagnosticar errores | [Contrato del dato](#el-contrato-del-dato) · [Publicación](docs/OPERACION-VISOR.md#publicar-y-desplegar) |

## Mapas para empezar

| Mapa | Qué muestra |
|---|---|
| [Autobuses en proyecto](https://openinfraes-ntizar-ntizar.apps.nan.builders/#c=corredores-bus) | 537 itinerarios en proyecto y 5 en anteproyecto. Filtra por anexo y ruta para consultar 7.155 referencias a paradas aproximadas. Pueden repetirse entre rutas. [Método y límites](docs/CORREDORES-BUS.md). |
| [Cubiertas solares de Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/#c=solar-28079-2026) | En Territorio elige Madrid. Desde zoom 15 aparecen 22.331 polígonos municipales de 2026. La fuente identifica 290 fotovoltaicos y 6 térmicos. Los 22.035 restantes carecen de tipo confirmado. [Fuente y descarga](territorio/CAPAS-LOCALES.md). |
| [Tráfico DGC](docs/TRAFICO-DGC.md) | En Tráfico puedes elegir estaciones y tramos de 2015 a 2021 y consultar vehículos diarios por tipo en la zona visible. Aforos mantiene la serie histórica por estación. |

## Cómo leer el inventario

[Catálogo interactivo](https://openinfraes-ntizar-ntizar.apps.nan.builders/catalogo.html) · [Estado en producción](https://openinfraes-ntizar-ntizar.apps.nan.builders/status) · [Estado de esta revisión](datos/status.json)

| Qué se cuenta | Cantidad |
|---|---:|
| Definiciones del visor | **703** |
| Temas del visor | **30** |
| Imágenes remotas | **116 WMS y 67 ArcGIS** |
| Entradas en el catálogo | **560** |
| Organismos citados | **47** |
| Consultas geográficas configuradas | 239 |

Una vista puede filtrar un fichero compartido, mostrar una imagen externa o abrir una colección territorial. El catálogo también registra fuentes que alimentan estudios. Por eso las filas de la tabla no se suman. Para contar objetos sin repetir alias, consulta `objetos` en [el resumen](datos/status.json). La versión desplegada puede diferir de esta rama.

## Qué hay dentro

| Pregunta | Capas que conviene cruzar | Precaución |
|---|---|---|
| ¿Qué carreteras reciben más tráfico? | Tramos DGC, estaciones de aforo y origen y destino | Compara el mismo año y separa vehículos de viajeros. |
| ¿Qué capacidad de almacenamiento tiene Madrid cuando llueve? | Tanques de tormenta, cauce de vertido y zonas inundables | El volumen de diseño en m³ no indica capacidad libre durante un episodio. |
| ¿Dónde conviene revisar un trazado? | Erosión, movimientos en masa, vías pecuarias y red viaria | El INES cubre 2002–2019. Para decidir un trazado hacen falta estudios de campo. |
| ¿Qué calles concentran movilidad activa? | Aforos ciclistas de 2022 y peatonales de 2023 | Las medias se calculan sobre horas observadas. Los periodos son distintos. |
| ¿Qué cubiertas tienen paneles? | Inventario solar de Madrid y cartografía del edificio | La superficie observada no equivale a producción medida. |

[Índice de datos](docs/INDICE-DATOS.md) · [Guía del visor](docs/VISOR-USO.md) · [Métodos, fórmulas y límites de movilidad](docs/MOVILIDAD.md) · [Mapa de la documentación](docs/INDICE-DOCUMENTOS.md)

## Conexión MCP

Prueba la búsqueda de capas desde la raíz del repositorio con Python 3.12.

```bash
python scripts/mcp_openinfra.py --list-tools
python scripts/mcp_openinfra.py --http 8077
```

En un cliente MCP, usa `es.capa.lista` con `{"filtro":"tanques","campos":false}`. Usa el identificador de la ficha para la siguiente consulta. Las imágenes remotas se describen por protocolo y servicio. Evita interpretar una imagen como una tabla de objetos.

[Ejemplos de peticiones HTTP y herramientas](docs/CONSULTAS.md) · [Guía de conexión en producción](https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp)

## Estructura del repositorio

| Si quieres cambiar… | Empieza aquí |
|---|---|
| Temas, subtemas y estilos | `CAPAS` en [index.html](index.html), [visor-capas.js](visor-capas.js) y [visor-render.js](visor-render.js) |
| Búsqueda y fichas | [visor-busqueda.js](visor-busqueda.js) y [visor-fichas.js](visor-fichas.js) |
| Origen, fecha y licencia | Recibos en [datos/](datos/) y generadores en [scripts/](scripts/) |
| Transporte y estudios | [tp/](tp/), [transporte/](transporte/) e [historico/](historico/) |
| Consultas y publicación | [Servidor MCP](scripts/mcp_openinfra.py), [servidor web](servidor_nan.py) y [flujos de GitHub](.github/workflows/) |

[Arquitectura](ARQUITECTURA.md) · [Carga, pruebas y despliegue](docs/OPERACION-VISOR.md) · [Prioridades](BACKLOG.md) · [Cambios](CHANGELOG.md)

## El contrato del dato

1. Busca coincidencias de fuente, ámbito, fecha y geometría antes de añadir una capa. Conserva las alternativas documentadas y evita duplicar objetos.
2. Declara fuente, URL, licencia, fecha del dato y fecha de descarga. Distingue una medida de una estimación y un dato ausente de un cero.
3. Registra el identificador, tema y subtema en el visor. Deja la capa apagada al inicio. Para imágenes remotas indica el servicio y la subcapa.
4. Actualiza los generadores y regenera sus salidas desde un checkout completo. [Procedimiento de incorporación](docs/INCORPORAR-DATOS.md).

| Salida | Generador |
|---|---|
| [Fuentes](datos/fuentes.json) | `scripts/fuentes_visor.py` |
| [Catálogo](datos/catalogo.json) y [estado](datos/status.json) | `scripts/catalogo.py` |
| [Capas para agentes](datos/capas.json) | `scripts/catalogo_ia.py` |
| [Catálogo web](catalogo.html) | `scripts/catalogo_html.py` |
| Cifras de esta portada | `scripts/cifras.py` |

## Comprobaciones automáticas

```bash
python -m unittest scripts.test_capas_visibles
python scripts/cifras.py --check
python scripts/validar.py
```

Para ejecutar el conjunto completo consulta [validar.yml](.github/workflows/validar.yml). Tras publicar, comprueba la revisión servida y la procedencia de los datos en [producción](https://openinfraes-ntizar-ntizar.apps.nan.builders/status).

## Límites conocidos

- El contenedor de producción **no puede bajar los releases GTFS** completos: las horas de paso reales se sirven desde el índice local; si falta, la respuesta dice por qué (`salidas_motivo`) y da el intervalo publicado.
- La **DGT no publica estado del tráfico** ni cubre Cataluña y Euskadi (competencia transferida): se contesta con cámara + IMD y se avisa.
- Las **isófonas de ruido** son curvas oficiales, no el nivel de cada fachada.
- La vista de tramos DGC cubre 2015–2021. Los estudios del sureste incluyen series de IMD hasta 2024.
- Los **carriles bici de Madrid** son de OSM; el dato oficial está pendiente.
- Sin fuente oficial con geometría: **trasvases, conducciones y puentes menores** se cubren con OSM y se declara.
- Las **EDAR** no las publica nadie completas: se fusionan IGN, I-ReWater y OSM, y cada ficha dice de qué fuente viene cada campo.
- **Licencias**. Consulta los recuentos en [status.json](datos/status.json) y los términos de cada registro en el catálogo. Las entradas restringidas se identifican como informativas en Fuentes y el MCP. Para excluirlas de la lista utiliza `incluir_vetadas=false`.

## Licencia y atribución

Los datos son de sus organismos: MITECO, MITMA, IGN, INE, Eurostat, REE, DGT, AEMET, CSN, CORES, Enagás, ENRESA, Renfe, Adif, EMSC-CSEM, I-ReWater HUB, OurAirports, NASA FIRMS y GDACS — cada capa lleva su licencia en la ficha. Los datos derivados de OpenStreetMap son **ODbL 1.0** y se atribuyen en el visor. El código es de David Antizar.

Hecho con ❤️ por David Antizar · datos © los organismos citados y los colaboradores de OpenStreetMap (ODbL)

---

<details>
<summary>Documentos relacionados</summary>

- **[Guía del visor](docs/VISOR-USO.md)** — controles, comparador, inundaciones por CP, cartografía y vuelos históricos.
- **[Índice de datos](docs/INDICE-DATOS.md)** — capa por capa, con fuente, licencia, fecha y URL.
- **[Cómo incorporar un dato](docs/INCORPORAR-DATOS.md)** — para personas y para agentes.
- **[Atlas de Madrid](docs/ATLAS-MADRID.md)** · **[Fuentes](docs/FUENTES.md)** · **[MCP federado](docs/MCP-FEDERADO.md)** · **[Estudios de cobertura](docs/ESTUDIOS-MCP.md)** · **[Viajes](docs/viaje-barato.md)** · **[¿Cómo va España?](docs/COMO-VA-ESPANA.md)**

</details>
