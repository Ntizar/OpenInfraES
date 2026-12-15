# Auditoría provincial · 15 de diciembre de 2026

Base a425dfb de main tras la fusión de la PR 10. El visor actual usa provincias.json y provincias/NN.json. La guía HERMES.md anterior describe la primera versión. No reconstruir el selector antiguo ni duplicar los ficheros de Cantabria.

## Comprobaciones

Ejecutar desde la raíz con Node 18 o posterior.

```sh
node territorio/auditar_provincias.cjs
python -m py_compile servidor_nan.py
```

Resultado del corte revisado, 52 provincias, 8.128 municipios, 315.308 evaluaciones de indicadores. Madrid ofrece 74 y las otras 51 provincias ofrecen 38. Se cruzaron claves INE y tipos de geometría con las tablas, sumas provinciales de población y valores numéricos o nulos. Se probó el rechazo de claves duplicadas. Las coordenadas y la veracidad estadística de cada observación quedan fuera de esta comprobación.

Se probaron las dos redirecciones de Nan con un manejador simulado, incluida una URL con parámetros. La ruta canónica es /territorio/index.html. El bloque «Indicadores territoriales» del visor principal reúne el acceso desde el panel y la descarga CSV. El visor bloquea la exportación durante las cargas y usa la provincia ya cargada para el nombre de archivo. La caché conserva cuatro provincias.

## Revisión de Hermes · 15-dic-2026

- Verificado en producción y en local (1280 px y 390 px): 52 provincias; Madrid 179 municipios / 21 distritos / 131 barrios; Cantabria 102; Badajoz 165; capa al mapa, CSV, enlace permanente `#c=terr-...` y recuperación tras fallo de red. La página autónoma conserva 74/38/29/6 indicadores y no desborda a 390 px.
- El bloque territorial ya no pinta la lista `#zonas-atlas`; se añade la capa al mapa desde el indicador elegido. `#opacidad` («Datos») y `#pie` («IGN líneas») salen del panel izquierdo a un bloque flotante abajo a la derecha (`#controles-mapa`), oculto en móvil.
- Corregido en `index.html`: la regla móvil `#hud #capas input` encogía `#filtro-atlas` a 19 px; ahora solo afecta a `input[type=checkbox]`. La ficha de una capa territorial muestra la fuente real (`extra.note`) y el rótulo «Tramos (unidad)» en vez del genérico de agua.
- `prueba.py` no se pudo ejecutar en la VM por Playwright/libatomic; las pruebas equivalentes se hicieron con Chromium/CDP.

## Tareas abiertas para Hermes por prioridad

1. **Datos viarios.** En 8.082 fichas hay texto en aeropuerto_cercano. Ejemplos A-3 en Valdilecha y referencias A-66 o AP-7N. Se corrigieron etiquetas de las dos interfaces. El recibo perfil_municipal atribuye km_aeropuerto a tipo_atp_at. Verificar con el diccionario del productor la definición exacta, unidad y valores centinela. Corregir el generador, esquema, catálogo, documentación y MCP en una migración coordinada. Mantener compatibilidad con los identificadores antiguos y evitar que el agente describa estas cifras como acceso aeroportuario. No modificar recibos a mano.
2. **Prueba de despliegue.** Ejecutar python territorio/prueba.py con Playwright y Chromium. Validar en staging el acceso desde el menú móvil, CSV bajo red lenta, error simulado de carga de distritos, navegación Madrid → Cantabria → Badajoz y el regreso. Revisar si la nueva opción cabe en pantallas estrechas. Probar también el servidor Nan porque la prueba actual usa un servidor estático.
3. **Datos incompletos.** Comparar la cobertura con el padrón del mismo año. Resolver las tres ausencias históricas 46066, 46152 y 50156 sin inventar cifras. Fechar exactamente los indicadores SEPE. Documentar la antigüedad de cada fuente en el CSV.
4. **Escalado.** Los comicios municipales solo están integrados para Madrid. Incorporar Interior por convocatoria y municipio con tratamiento diferenciado de listas abiertas. Validar GTFS reales antes de calcular frecuencias. Exponer estas consultas en MCP tras añadir procedencia, cobertura y pruebas.
5. **Automatización.** Añadir el control provincial a CI tras verificarlo en un checkout completo. Conservar refrescos y sellado independientes. Los registros de ejecuciones de GitHub consultados para la base no permitieron confirmar el estado de CI.
