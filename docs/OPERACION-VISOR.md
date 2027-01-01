# Arquitectura del visor y operación

[Volver a OpenInfraES](../README.md)

## Carga bajo demanda

Al abrir el [visor](https://openinfraes-ntizar-ntizar.apps.nan.builders/) sin capas seleccionadas se consultan el catálogo, las fuentes, los ámbitos, los indicadores y la salud del servicio. El fondo del mapa y sus librerías se cargan por separado. Un enlace con capas activas recupera también esa selección.

| Acción | Datos que se piden |
|---|---|
| Activar una capa | GeoJSON o teselas según el tipo, la escala y el turno de dibujo. Al apagarla se cancela la descarga vectorial y se liberan los datos salvo que sigan en uso en una ficha o comparación. |
| Mover el mapa | Para una capa partida, el índice da las cajas de cada territorio. Solo se piden las partes que intersectan la vista con un margen del 25 %, o la selección territorial explícita. |
| Buscar un código postal | La tabla postal se carga al introducir cinco cifras, abrir una ficha que la necesita o llamar a [`cpAsync`](../docs/cp.md). |
| Abrir una ficha | Se buscan las relaciones entre capas. Las series y los detalles territoriales se consultan al desplegar sus secciones. |
| Consultar el terreno | El servidor pide una pequeña malla de elevación al IGN. Para un perfil recto de 10 a 1.500 m, añade `fin: [latitud, longitud]`. |
| Volver a consultar un archivo | El servidor Python admite revalidación HTTP con ETag. Si el navegador conserva la respuesta y el archivo sigue igual, el servidor puede responder 304 sin volver a enviar el cuerpo. |

El indicador inferior muestra la capa, los bytes leídos o el avance por teselas. El porcentaje solo aparece cuando se conoce el tamaño del flujo. Una barra sin porcentaje indica una descarga cuyo tamaño final se desconoce. **Carga incompleta** indica que falló al menos una solicitud. Para reintentar, desactiva y activa la capa.

En Chromium local, el arranque sin capas pasó de 22 a 8 solicitudes `fetch` y de 4,92 a 1,21 MB de cuerpos decodificados (≈75 % menos). Medición en los primeros 3,5 s tras abrir la página, con caché fría y sin servicios externos. Excluye HTML, scripts, estilos, imágenes y teselas de fondo. El tamaño de `datos/` en disco se mide por separado en [el inventario](../README.md#cómo-leer-el-inventario).

El presupuesto inicial del visor es de 40 MiB en pantallas pequeñas o equipos de poca memoria y 160 MiB en los demás. Estima el tamaño de las capas a partir de sus archivos. La memoria real del navegador también incluye los objetos dibujados. El servidor mantiene las respuestas geográficas en memoria hasta 15 minutos, con topes de 64 entradas, 3 MB por respuesta y 16 MB en conjunto. Las consultas remotas transmiten la ubicación o el recuadro al proveedor.

## Cómo funciona

Los conectores preparan los datos de uso frecuente. El visor y el chat piden al proveedor el detalle geográfico que requiere cada consulta.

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
    F1 --> G["scripts/geo_federada.py<br/>punto, recuadro o perfil"]
    G --> P4
    F1 -->|teselas visibles| P1
    P4 --> P3
    P3 --> P1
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
    D5 --> Q["GitHub Actions · validación y publicación"]
```

El mapa usa scripts clásicos ordenados para mantener la compatibilidad con las extensiones del visor. Las fichas viven en `visor-fichas.js`, el dibujo en `visor-render.js`, las descargas en `visor-capas.js` y la búsqueda en `visor-busqueda.js`. Busca «INE 28079», «provincia de Madrid» o escribe cinco cifras para un código postal. El presupuesto mide datos geográficos estimados, no la memoria total del proceso.

La construcción de la imagen ejecuta `scripts/preparar_imagen.py`. Divide recarga y vertidos por la mediana espacial en bloques comprimidos de hasta 1.200 puntos, comprueba los recuentos y prepara los índices GTFS empaquetados. La copia estática mantiene los GeoJSON originales. Los horarios de redes adicionales siguen dependiendo del proveedor. Para comprobar paneles, reintentos, búsqueda y pintura, ejecuta `python scripts/prueba_paneles.py` con Chromium de Playwright instalado.

### Estructura del repositorio

| Ruta | Función |
|---|---|
| `index.html`, `cartografia.js`, `seguridad.js` | Arranque de Leaflet, proyecciones y protección de enlaces. |
| `visor-inventario.js`, `visor-memoria.js`, `visor-indicadores.js` | Definiciones, presupuesto de carga y paneles de indicadores. |
| `estaticos_visor.py` | Archivos, rangos HTTP, caché y huella de recursos en /health. |
| `carga-visor.js`, `transporte-mapa.js` | Progreso de descargas, teselas y transporte del NAP. |
| `territorio/`, `indice/`, `indicadores/` | Fichas por ámbito, índices auxiliares y series que se abren bajo demanda. |
| `scripts/geo_federada.py` | Descubrimiento y consultas OGC, ArcGIS y Meteoalerta. |
| `scripts/agregados.py` | Genera indicadores, cortes de leyenda y datos meteorológicos sin geometrías para la portada. |
| `canal_datos.py` | Valida y activa el paquete de datos vivos conservando la última revisión aceptada. |
| `scripts/chat_web.py` | Selecciona las herramientas del modelo y recoge fuentes y acciones para el mapa. |
| `catalogo.html` | El catálogo navegable: las capas, el significado de cada campo, organismo y licencia, con buscador. Generado por `scripts/catalogo_html.py`. |
| `ane.html` | Catálogo navegable de los mapas temáticos del Atlas Nacional de España (2.512 fichas: tema, subtema, año, JPG, ZIP, interactivo). Se alimenta de `datos/ane_mapas.json` (`scripts/ane_mapas.py`). |
| `scripts/mcp_openinfra.py` | El servidor MCP en stdlib: `--http 8077`, `--test`, `--list-tools`; el mismo que se sirve en producción. |
| `scripts/` | Conectores, generadores y pruebas. Las opciones de ejecución dependen del script. |
| `datos/` | GeoJSON, recibos, índices, agregados y series: la base de datos. |
| `tp/` | Motor de transporte público: índice GTFS y planificador. |
| `chat_openinfra.py` · `servidor_nan.py` · `ia.js` | Chat de reglas primero y modelo después; servidor de producción; cliente del visor. |
| `docs/` | La letra pequeña: `INDICE-DATOS.md`, `DATOS.md`, `FUENTES.md`, `MCP-FEDERADO.md`, `INCORPORAR-DATOS.md`. |
| `.github/workflows/` | `validar.yml` (la puerta del dato), `refresco.yml` (lo que se actualiza solo), `monitor.yml`. |

## Comprobaciones automáticas

| Comando | Qué comprueba |
|---|---|
| `python -m unittest scripts.test_contratos` | Sin red. Protocolo, provincias, códigos INE, unidades, vigencia, licencias, caché y horarios CRTM. |
| `python scripts/validar.py` | Integridad, procedencia y coherencia de los ficheros. |
| `python scripts/cifras.py --check` | Correspondencia entre las cifras generadas y la documentación. |
| `python scripts/mcp_openinfra.py --test` | Arranque por entrada estándar y una llamada por herramienta. |
| `python scripts/monitor_mcp.py --intentos 9` | Salud y respuestas reales de producción. |

El conjunto sin red corre en las solicitudes a `main`, antes del commit del refresco horario y al construir la imagen. El monitor está programado dos veces por hora: una cifra incoherente o una caída persistente hacen fallar la ejecución; una fuente vencida con aviso visible se registra como aviso.

## Publicar y desplegar

El [refresco de GitHub Actions](https://github.com/Ntizar/OpenInfraES/actions/workflows/refresco.yml) publica un paquete validado en [datos-vivos](https://github.com/Ntizar/OpenInfraES/tree/datos-vivos). NaN Cloud comprueba si hay revisión nueva cada dos minutos y la activa sin reiniciar el servidor; si una descarga falla, mantiene la última copia aceptada. Se comprueba en `publicacion` dentro de [salud](https://openinfraes-ntizar-ntizar.apps.nan.builders/api/salud). Los cambios de código y los crons de la VM (`~/.hermes/scripts/openinfra-{vivo,diario,semanal}.sh`, con el cerrojo de `scripts/refresco_con_bloqueo.sh`) siguen publicando en `main`; tras un push, el contenedor puede devolver HTTP 503 unos minutos mientras redespliega, y la [copia estática](https://ntizar.github.io/OpenInfraES/) puede ir por detrás.

El servidor expone [salud del catálogo](https://openinfraes-ntizar-ntizar.apps.nan.builders/health) y [estado de la revisión activa](https://openinfraes-ntizar-ntizar.apps.nan.builders/status). Pages usa el resumen estático. La fecha de generación y la publicación de datos vivos son independientes. El número de entradas caducadas corresponde al corte del catálogo. La disponibilidad de cada proveedor externo puede variar.

El refresco horario (GitHub Actions a los :07 UTC y la VM a los :42) intenta actualizar las series de energía, tráfico, meteorología y horarios; cada fuente tiene su frecuencia y puede fallar. Que una serie se publique cada cinco minutos no significa que la copia servida tenga cinco minutos. El MCP advierte (`meta.frescura`) cuando la edad supera el TTL de la fuente.

### Diagnóstico de una publicación

1. En [Actions](https://github.com/Ntizar/OpenInfraES/actions) abre la revisión afectada. Distingue **Validar datos** del **Refresco de datos vivos**. El primero comprueba el repositorio. El segundo crea y sube el paquete a `datos-vivos`.
2. Si falla la descarga del Metro de Madrid, se prueba el mismo elemento en otro dominio de ArcGIS. Se comprueban las tablas del ZIP y su integridad antes de sustituir la caché. Si ambos accesos fallan, revisa el aviso y la fecha anterior. Sin una copia recuperable el conector devuelve error.
3. Si falla la validación del visor, comprueba que `index.html` cargue `visor-fichas.js` y que el módulo defina el diccionario `VALORES`. Ejecuta `python -m unittest scripts.test_publicacion scripts.test_escenarios_movilidad` y después `python scripts/validar.py` en una copia completa.
4. Si se rechaza la subida porque avanzó la rama, vuelve a ejecutar el refresco con la última publicación como base. Evita forzar la rama o sellar huellas de archivos cuya procedencia no has verificado.
5. Contrasta la revisión publicada con `publicacion` en [salud del servicio](https://openinfraes-ntizar-ntizar.apps.nan.builders/api/salud) y revisa [vigencia por fuente](https://openinfraes-ntizar-ntizar.apps.nan.builders/status/fuentes). Una publicación correcta puede contener series antiguas.

[Despliegue en NaN Cloud](../docs/despliegue-nan-cloud.md) · [Operación de la VM](../docs/HERMES.md) · [Guía de trabajo](../GUIA.md)
