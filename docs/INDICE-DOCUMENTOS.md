# Mapa de la documentación

Para qué sirve cada documento y cuál es la verdad si dos parecen decir cosas distintas.
La verdad **medida** es siempre `es.datos.salud` y `scripts/cifras.py`; aquí se explica dónde
leer cada cosa.

## Empezar

| Documento | Para qué |
|---|---|
| [`../README.md`](../README.md) | Qué es, cómo se conecta un agente en 30 s, tabla «quiero… → herramienta», cómo se incorpora una capa |
| [Movilidad](MOVILIDAD.md) | Fuentes, fórmulas, costes y límites de los escenarios |
| [Consultas MCP](CONSULTAS.md) | Ejemplos HTTP y herramientas disponibles |
| [Operación del visor](OPERACION-VISOR.md) | Arquitectura, carga, pruebas, despliegue y diagnóstico |
| [`../llms.txt`](../llms.txt) | El recorrido corto para un modelo (también por MCP: `es.agente.guia(tema="empezar")`) |
| [`INCORPORAR-DATOS.md`](INCORPORAR-DATOS.md) | Procedimiento único para meter una capa sin cargar el visor (personas y agentes) |
| [`VISOR-USO.md`](VISOR-USO.md) | Uso del visor y de la operación diaria |
| [`../GUIA.md`](../GUIA.md) · [`../AGENTS.md`](../AGENTS.md) | Cómo se trabaja aquí en la VM (comandos, trampas, rutas) |

## Estado y decisiones

| Documento | Para qué |
|---|---|
| [`ROADMAP.md`](ROADMAP.md) | Estado al día, fases F0–F15 y huecos abiertos |
| [`../BACKLOG.md`](../BACKLOG.md) | Prioridades de 1.0 (lo que bloquea «cerrado») |
| [`../CHANGELOG.md`](../CHANGELOG.md) | Qué cambió y cuándo |
| [`DATOS.md`](DATOS.md) · [`CAPAS-QUE-HAY.md`](CAPAS-QUE-HAY.md) | Los artefactos de `datos/` y las capas por familias |
| [`COBERTURA.md`](COBERTURA.md) | Matriz de cobertura (generada por `scripts/coverage.py`) |
| [`../ARQUITECTURA.md`](../ARQUITECTURA.md) · [`PROYECTO.md`](PROYECTO.md) | Arquitectura y visión general |
| [`historico/`](historico/) | Auditorías, relevos y estudios fechados (no son estado de hoy) |

## Datos y su contrato

| Documento | Para qué |
|---|---|
| [`INDICE-DATOS.md`](INDICE-DATOS.md) | Índice capa por capa: objetos, organismo, licencia, fechas, URL y método (generado) |
| [`FUENTES.md`](FUENTES.md) | Fuentes oficiales y cómo se tratan |
| [`REVISION-FUENTES.md`](REVISION-FUENTES.md) | Inventario de revisión de fuentes (generado) |
| [`LICENCIAS.md`](LICENCIAS.md) | Estados de licencia y su aplicación en el MCP |
| [`RENDIMIENTO-Y-DATOS.md`](RENDIMIENTO-Y-DATOS.md) | Presupuesto de peso del visor y cómo ampliar sin romperlo |
| [`DATOS-CANDIDATOS.md`](DATOS-CANDIDATOS.md) · [`INDICE.md`](INDICE.md) | Candidatos y catálogo de portales CKAN/nacionales |
| [`FUSION.md`](FUSION.md) · [`GIS.md`](GIS.md) · [`normalizacion.md`](normalizacion.md) | Procedencia, cruces territoriales y normalización |

## Agentes y MCP

[`MCP-FEDERADO.md`](MCP-FEDERADO.md) · [`PATRON-MCP.md`](PATRON-MCP.md) · [`ESTUDIOS-MCP.md`](ESTUDIOS-MCP.md) ·
[`COMO-VA-ESPANA.md`](COMO-VA-ESPANA.md) · [`ATLAS-MADRID.md`](ATLAS-MADRID.md) · [`viaje-barato.md`](viaje-barato.md)

## Notas por fuente

[`aemet.md`](aemet.md) · [`apis.md`](apis.md) · [`ciclismo.md`](ciclismo.md) · [`cnig.md`](cnig.md) ·
[`cp.md`](cp.md) · [`dgt.md`](dgt.md) · [`emplazamiento.md`](emplazamiento.md) · [`gtfsrt.md`](gtfsrt.md) · [`portus.md`](portus.md) ·
[`hacienda.md`](hacienda.md) · [`ine.md`](ine.md) · [`irewater.md`](irewater.md) · [`nap.md`](nap.md) ·
[`precio.md`](precio.md) · [`produccion.md`](produccion.md) · [`sepe.md`](sepe.md) · [`wms.md`](wms.md) ·
[`ciclismo.md`](ciclismo.md)

## Operación y despliegue

[`despliegue-nan-cloud.md`](despliegue-nan-cloud.md) · [`HERMES.md`](HERMES.md) ·
[`DATOS-R2-CDN.md`](DATOS-R2-CDN.md) (propuesta de plano de datos en R2 + CDN)

_Regla:_ si un documento nuevo no aparece en esta tabla, no existe para quien llega. Añadirlo es
parte de crearlo.
