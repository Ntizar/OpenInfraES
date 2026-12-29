---
titulo: OpenInfraES — qué es y qué contiene
fecha: 2026-12-27
ambito: espana
estado: publicado
---

# OpenInfraES · Infraestructuras y territorio de España

Explora un municipio, compara redes de transporte y energía o consulta los datos desde un agente. El visor, el catálogo y el servidor MCP comparten identificadores para que puedas reproducir una consulta y comprobar su fuente.

[**Abrir el visor**](https://openinfraes-ntizar-ntizar.apps.nan.builders/) · [Movilidad de Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=9&lat=40.49&lng=-3.68&c=crtm-esm24) · [Catálogo](https://openinfraes-ntizar-ntizar.apps.nan.builders/catalogo.html) · [Estado](https://openinfraes-ntizar-ntizar.apps.nan.builders/estado.html) · [Presentación](PROYECTO.md) · [MCP](https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp)

## ¿Qué zonas de Madrid atraen más viajes de los que generan?

[![Saldo diario de viajes en las 84 zonas de transporte de Madrid según la ESM 2024 del CRTM](img/madrid-esm24.png)](https://openinfraes-ntizar-ntizar.apps.nan.builders/#z=9&lat=40.49&lng=-3.68&c=crtm-esm24)

En **Transporte → Encuestas de movilidad**, el azul indica que llegan más viajes de los que se generan, el naranja indica lo contrario y el amarillo agrupa los saldos cercanos a cero. Selecciona una zona para consultar los valores. Por ejemplo, **Tetuán** genera 339.493 viajes diarios y atrae 461.765. Su saldo es de **+122.272 viajes al día**.

La ESM 2024 del CRTM reúne 7.143 encuestas válidas. Puedes alternar entre viajes generados, atraídos, saldo, cociente G/A, entrevistas válidas, error muestral y realización del trabajo de campo. Son estimaciones para todos los modos. Para estimar la demanda de una línea hacen falta también los flujos entre orígenes y destinos.

[Powered by CRTM](https://www.crtm.es/) · [Resultados, tabla 29](https://crtm.es/media/b3djxhie/memoria-de-los-resultados-esm24.pdf#page=51) · [Datos y procedencia](../datos/crtm-esm24_recibo.json) · [GeoJSON](../datos/crtm-esm24.geojson)

## Mapas recuperados

| Mapa | Qué muestra |
|---|---|
| [Autobuses en proyecto](https://openinfraes-ntizar-ntizar.apps.nan.builders/#c=corredores-bus) | 537 itinerarios en proyecto y 5 en anteproyecto. Filtra por anexo y ruta para consultar 7.155 referencias a paradas aproximadas. Pueden repetirse entre rutas. [Método y límites](CORREDORES-BUS.md). |
| [Cubiertas solares de Madrid](https://openinfraes-ntizar-ntizar.apps.nan.builders/#c=solar-28079-2026) | En Territorio elige Madrid. Desde zoom 15 aparecen 22.331 polígonos municipales de 2026. La fuente identifica 290 fotovoltaicos y 6 térmicos. Los 22.035 restantes carecen de tipo confirmado. [Fuente y descarga](../territorio/CAPAS-LOCALES.md). |
| [Tráfico DGC](TRAFICO-DGC.md) | En Tráfico puedes elegir estaciones y tramos de 2015 a 2021 y consultar vehículos diarios por tipo en la zona visible. Aforos mantiene la serie histórica por estación. |

En móvil, abre **Capas → Activas** para quitar una capa, recuperar la leyenda o comparar dos capas. La cruz del panel vuelve al mapa y conserva la selección. Los botones Ampliar y Reducir cambian la altura del panel.

## Cómo leer el inventario

**491 capas en 26 grupos temáticos** · 1.229.075 objetos · 2.419 campos distintos · 45 organismos · sin clave de API

La cifra anterior cuenta las capas del inventario que genera la tabla por temas. La [auditoría del 27 de diciembre de 2026](AUDITORIA-VISOR.md) cuenta además las vistas disponibles en la interfaz. Encontró **666 entradas** entre 630 definiciones del visor, una capa municipal de cubiertas solares y 35 colecciones OGC.

| Entradas | Qué puedes consultar |
|---:|---|
| 409 | Colores según el valor o la categoría del registro. La ficha muestra el atributo individual. |
| 51 | Longitud, superficie o número de registros por celda calculados a partir de la geometría. |
| 205 | Servicios cartográficos, imágenes y redes de transporte. La consulta depende del proveedor. |
| 1 | Tabla paginada de subastas sin coordenadas. |

[Inventario por capa](auditoria-visor.csv) · [Guía del visor](VISOR-USO.md) · [Copia estática](https://ntizar.github.io/OpenInfraES/)

Consulta la fecha y la licencia de cada fuente antes de reutilizarla. La revisión detectó 137 registros sin geometría, un grupo vacío de redes DANA y cuatro capas del Catastro sin respuesta durante la prueba. Sigue pendiente confirmar las condiciones de uso comercial de las tablas de la ESM.

El servidor MCP ofrece 58 herramientas para consultar capas, filtrar objetos, agregar valores por territorio y comprobar la procedencia de los datos.

## Qué contiene

El visor carga los metadatos al inicio y descarga las geometrías al activar cada capa. El [README](../README.md) incluye el inventario por grupos. La web de NaN sirve también la API y el MCP. La copia de GitHub Pages ofrece la interfaz estática.

### Ejemplos por ámbito

### Red eléctrica
| Capa | Registros | Fuente | Licencia |
|---|---:|---|---|
| Líneas 400 kV | 1.752 | OSM | ODbL |
| Líneas 220 kV | 3.176 | OSM | ODbL |
| Subestaciones | 657 | IGN (BTN Continua) | CC BY 4.0 |
| Interconexiones | 5 | REE | condiciones propias |

### Generación
Hidráulicas (1.387), nucleares (7 reactores), ciclos combinados, resto del parque. Con potencia
instalada por planta.

### Gas
Gasoductos (678 tramos), regasificadoras (7), almacenamiento subterráneo (5), refinerías (10).

### Agua
Embalses (402, con capacidad y agua embalsada del parte semanal), desaladoras (28), **EDAR (4.784,
fusionadas de OSM, I-ReWater e IGN: una planta por sitio, con capacidad y caudal)**, ETAP (1.551),
**trasvases (11 trazos)**, canales y acequias (10.777), **ríos (260 con caudal en vivo)**.

### Transporte
Carreteras del Estado (1.602), puertos (45), terminales portuarias (440), terminales de aeropuerto
(102), terminales de mercancías (383), estaciones con GNL/GNC/H₂ (165). Del IGN: **vías verdes
(142)**, **caminos de Santiago (756)**, **transporte por cable (310)**, **ferris (58)** y
**aeródromos y helipuertos (1.748)**.

### Patrimonio y relieve
Patrimonio cultural (**20.116**, fusión a 60 m con prioridad BIC > castillo > parador > museo),
cimas y puntos acotados (**14.793**), alineaciones montañosas (**4.946**) y hospitales (**884**).

### Riesgo
| Capa | Qué da | Fuente |
|---|---|---|
| **Terremotos (7 días)** | 80 sismos con magnitud, profundidad y región; el tamaño del punto es la magnitud | EMSC-CSEM (sin clave) |

### Tiempo real
| Capa | Qué da | Fuente | Clave |
|---|---|---|---|
| Trenes | ~418 posiciones con hora y ruta | Renfe GTFS-RT | no |
| Estaciones Cercanías | 405 en 11 núcleos | data.renfe.com | no |
| **Carburantes** | **11.433 estaciones con precio del gasóleo A, GNC, GNL y H₂** | MITECO | no |
| ⚡ Generación del día | 14 tecnologías, 702.451 MWh | REE apidatos | no |
| ⚡ Previsión | demanda y eólica por cuartos de hora | ESIOS | sí |

## Cómo está hecho

```
datos/            un GeoJSON por capa, con su _recibo.json al lado
  simplificado/   geometrías reducidas (-84% de vértices)
  oficial/        capas vectorizadas de IGN, MITECO, CSN, CORES y Enagás
  hermes/         capas del visor del MITMA
  series/         series vivas (REE, OMIE, sismos…) en JSON
  <id>/           capas gordas partidas por provincia o comunidad
scripts/          un script por fuente, cada uno con su recibo
index.html        el visor: Leaflet + canvas, un solo fichero
docs/             este documento, DATOS.md, apis.md, nap.md
```

El directorio al detalle —qué es cada fichero, quién lo escribe y qué no se toca— está en
[`DATOS.md`](DATOS.md).

**Regla de oro: nada se escribe a mano.** Cada `datos/*.geojson` sale de un script que descarga,
normaliza y deja un `_recibo.json` con cuántos registros y de cuándo. El validador (`scripts/validar.py`)
falla si falta un recibo, si un conteo no cuadra o si una capa se queda sin fuente.

## Las tres decisiones que explican el resto

1. **Un dato, una capa.** Cuando dos fuentes solapan (presas de OSM contra embalses del MITECO,
   gasoductos contra conducciones), se elige la que responde al pinchar y se documenta por qué. No se
   pintan las dos.
2. **La fecha del dato no es la de descarga.** El panel ⓘ distingue tres fechas y tres eslabones:
   quién produce el dato, quién lo publica y cuándo lo bajamos. Un embalse es del parte del 10 de
   noviembre aunque lo descargues el 16.
3. **Lo que no está, se dice.** El Tajo-Segura de OSM solo llega a Alarcón; la ficha lo declara en vez
   de dibujar una línea que mient. Igual con el caudal de los ríos: es modelado, no aforo oficial.

## Rendimiento

| Medida | Valor |
|---|---|
| Vértices tras simplificar | 930.638 → 152.092 (**-84%**) |
| 4 zooms (8 capas) | 163-260 ms (antes 240-294) |
| Arrastre | al techo del refresco (75-144 fps según pantalla) |
| Arrastre **sin capas** | los mismos fps: el motor no es el cuello |

Palancas: simplificación Douglas-Peucker, agrupación por rejilla al alejar, LOD por zoom (las 3.176
líneas de 220 kV no se dibujan por debajo de z6,2), carga solo de lo que cae en la vista y descarga
bajo demanda.

**Agrupación medida en píxeles (2026-11-26).** La rejilla no se pide en grados sino en pantalla: una
burbuja ocupa hasta 36 px, así que la celda se calcula para que quepan ~100 burbujas legibles en
escritorio y ~60 en móvil, a cualquier zoom. Encima, dos capas distintas no apilan burbujas en el
mismo punto: la que llega después cede el sitio (`OCUPADO`) y vuelve a aparecer al acercarse.
Medido con 8 capas de puntos a zoom 8 (1280×800): **3.959 → 569 burbujas (-86 %)** y **7.484 → 77
parejas de burbujas solapadas (-99 %)**; a zoom 9, 2.814 → 774.

**Mientras carga, burbujas.** `scripts/resumen_puntos.py` deja cada capa de puntos agregada en 0,05°
(~5,5 km, 50-100 KB, ~2 % del original) en `datos/resumen/`. El visor la pide a la vez que el
GeoJSON y pinta las burbujas nacionales con la cifra real en medio segundo; cuando llega el fichero
completo, repinta con los puntos de verdad. Medido con 4 capas y 6 s de latencia simulada: 416
burbujas a los 0,5 s, datos completos a los 7 s.

## Límites conocidos

- **No hay generación por planta en la API pública de REE.** Solo agregado diario. Por unidad exige
  ENTSO-E (token gratuito).
- **No hay tensión de red por nudo** en ninguna API pública, ni con token.
- **El NAP de transporte no acepta su clave por header** (ver `docs/nap.md`).
- **AEMET requiere clave**; sin ella no hay alertas meteorológicas automatizables.
- **El Tajo-Segura está a medias** en OSM y no hay capa oficial abierta.

## Licencias

Conviven dos regímenes y **no se pueden mezclar sin cuidado**:

- **ODbL 1.0** (OpenStreetMap): casi toda la red eléctrica, gas, agua. Es **comparte igual**: un
  producto derivado hereda ODbL.
- **CC BY 4.0** (IGN, MITMA, MITECO, CSN, CORES): atribución, sin copyleft.
- **Condiciones propias** (REE REData, OMIE): pendiente de leer.

## De dónde sale cada dato

Cada entrada de `datos/fuentes.json` declara **productor → publica → descarga** y tres fechas
distintas. El detalle, fuente por fuente, está en [`FUENTES.md`](FUENTES.md). Resumen:

| Organismo | Qué aporta | Licencia |
|---|---|---|
| **IGN / SCNE** | cartografía base, BTN, subestaciones | CC BY 4.0 |
| **MITECO** | embalses, desaladoras, precios de carburantes | Ley 37/2007 |
| **MITMA** | carreteras, puertos, terminales, combustibles alternativos | CC BY 4.0 |
| **REE / ESIOS** | generación, demanda, balance, previsión | condiciones propias |
| **Renfe** | trenes en vivo, estaciones de Cercanías | abierto |
| **EMSC-CSEM** | terremotos | abierto con atribución |
| **OpenStreetMap** | red eléctrica, gas, EDAR, ETAP, ríos | **ODbL** |

## Cómo se arranca

```bash
cd OpenInfraES
python -m http.server 8731 --bind 127.0.0.1
# http://127.0.0.1:8731/index.html
```

Credenciales en `.env` (ignorado por git). Para actualizar los datos, un script por fuente y
`python scripts/validar.py` antes de dar nada por bueno.
