# Guía del visor y de la operación

Sacado del README el 21-dic-2026 para que el README diga solo qué es el proyecto y por dónde se empieza.
Aquí está el detalle de uso: cómo se mira Madrid, qué hay en imágenes, cómo se comparan dos capas,
cómo se refresca y qué hace falta para ver una capa.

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
