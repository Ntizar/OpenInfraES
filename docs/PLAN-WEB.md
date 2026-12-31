# OpenInfraES · Plan de mejora de la web

30 de diciembre de 2026 · Propuesta de ejecución en seis semanas. Los plazos y umbrales son objetivos de trabajo. Revisarlos tras medir la primera semana.

## Qué debe poder hacer alguien que entra por primera vez

Un técnico elige Vicálvaro, encuentra los viajes de salida de las 8 h, compara un laborable con el domingo, ensaya una línea y comparte un enlace que conserva el escenario. Una segunda persona abre el enlace desde el teléfono, distingue datos y supuestos y reproduce el resultado. Esta será la prueba de aceptación principal.

En la revisión de producción de hoy, las dos publicaciones devolvieron 675 entradas del visor, 30 grupos, 134 subgrupos y 165 capas WMS. El HTML inicial ronda los 640 kB antes de comprimir. En el catálogo, paradas de autobús figura con 45.405 kB. El tamaño del fichero completo no equivale al tráfico de abrir el visor. Hay que medir la transferencia real antes de optimizarla. El catálogo de procedencia cuenta fuentes y alias con otra regla. Comparar identificadores equivalentes entre entornos.

## Orden de ejecución

| Cuándo | Problema y cambio propuesto | Prueba para darlo por resuelto |
|---|---|---|
| Semana 1 · P0 | Detectar versiones desfasadas. Exponer revisión de código, fecha del paquete y último dato de cada fuente. Comprobar tras cada publicación el visor, Pages, NaN, API y MCP. | Alertar si divergen las capas comunes después de diez minutos. Verificar una geometría, una ficha y una serie. Simular una fuente caída y mantener el último paquete íntegro con aviso. |
| Semana 1 · P0 | Medir apertura, cambio de territorio, primera capa y primer estudio. Registrar duración, bytes y fallos sin guardar ubicaciones personales. | Publicar mediana y p95 de 20 ejecuciones por tarea en móvil y escritorio, caché fría y caliente. Guardar versión del navegador y perfil de red. |
| Semana 2 · P0 | Simplificar el acceso con tres acciones principales, Explorar, Estudiar y Comparar. Buscar por lugar, objeto o pregunta. Conservar enlaces y favoritos anteriores. | Desde la portada, abrir el comparador en dos pulsaciones. En prueba con cinco usuarios, cuatro completan el recorrido de Vicálvaro en menos de 90 segundos sin ayuda. |
| Semana 2 · P0 | Convertir los paneles móviles en una bandeja con posiciones compacta, media y completa. Mantener el mapa visible y el botón de cerrar en el mismo sitio. | Sin solapamientos ni desplazamiento horizontal de página a 360, 390 y 430 px. Controles de 44 px, foco visible, cierre por teclado y retorno al punto anterior. |
| Semana 3 · P1 | Cargar módulos al abrir un estudio. Dividir geometrías grandes por territorio y nivel de zoom. Cancelar consultas obsoletas y limitar memoria caché. | Ninguna descarga de geometrías de estudios antes de abrirlos. Objetivo de primera interacción en menos de 3 s en 4G simulado. Tras 20 cambios de capa no quedan mapas o escuchas duplicados. |
| Semana 3 · P1 | Unificar leyendas y fichas con unidad, fecha, fuente, licencia, cobertura y tratamiento de nulos. Identificar con texto y símbolo observado, estimado y supuesto. | Revisar cinco capas de puntos, cinco de líneas, cinco de polígonos y cinco WMS. Cero, sin dato y confidencial se distinguen en visor, informe y exportación. |
| Semana 4 · P1 | Comparar escenarios guardados A/B, añadir un mapa de diferencias, guardar el ámbito y restaurar el encuadre. Permitir importar el JSON con versión del modelo y huellas de entrada. | Un enlace y un JSON restauran filtros, supuestos, trazado, fecha y resultados. Si cambió una fuente se indica antes de recalcular. |
| Semana 5 · P1 | Mejorar la movilidad con accesos peatonales reales, horarios, transbordos, frecuencia y empleo por zona. Diferenciar viajeros, etapas, conductores y vehículos. | Comparar tiempos de 30 relaciones con itinerarios de referencia en punta y valle. Publicar muestra, sesgo, MAE y percentil 90 por modo y zona, incluyendo relaciones sin cobertura. |
| Semana 6 · P1 | Validar una intervención histórica. Separar años y corredores de ajuste y prueba. Contrastar el modelo con mantener el último dato conocido. | Informar del error fuera de muestra en viajes y aforos. Publicar MAE, RMSE y sesgo. Usar GEH solo sobre flujos horarios comparables. Si el modelo no mejora la referencia, conservar etiqueta exploratoria y explicar las causas. |

## Estudios de transporte

El [comparador](../historico/comparador.html) comparte fuentes y rutas con el visor. En la web publicada se abre en Movilidad → Comparar escenarios. Cada extensión debe resolver una pregunta verificable.

| Estudio | Disponible en esta entrega | Siguiente mejora y límite actual |
|---|---|---|
| Viajes | Dos perfiles, hora, origen y polígono de destinos | Ampliar semanas y estacionalidad. Un centro distrital dentro del polígono representa todo el destino. |
| Nueva línea | Orden de 2 a 8 distritos, carga por tramo, capacidad, coste de operación, energía y CO₂ | Sustituir saltos iguales por tiempos de red y paradas reales. Validar captación, transbordos y retornos. El ejemplo L11 es hipotético. |
| Sureste | Diez secciones y cinco niveles de ocupación de los desarrollos | Asociar licencias, entregas y ocupación real a los horizontes. 2030 y 2040 son escenarios configurables. |
| Anillos | Contraste de persistencia entre dos años por corredor | Completar M-50 y M-30. No extrapolar las dos estaciones históricas de la M-50 al anillo completo. |
| Vehículo autónomo | Sensibilidad a viajes adicionales, ocupación y kilómetros vacíos | Asignar reposicionamientos por franjas y comprobar conservación de la flota. |
| Accesibilidad | Población alcanzable por aproximación entre centros | Calcular isócronas de red y empleos. Evitar confundir población residente y puestos de trabajo. |

Después del primer ciclo, extender el mismo patrón a agua y electricidad. Empezar por un municipio con mediciones comprobables y validar cada sector antes de repartir consumos espacialmente. Para priorizar datos nuevos, registrar cuántos estudios desbloquea cada fuente y qué incertidumbre reduce.

## Publicación y control de cambios

Mantener la rama principal utilizable. Un PR por objetivo con ejemplo, prueba reproducible, comparación móvil y mecanismo de reversión. Ejecutar validar.yml antes de fusionar. Después contrastar un caso de referencia en los dos sitios y por MCP. En esta entrega se puede repetir la comparación numérica con python -m unittest scripts.test_comparador_web desde la raíz con Node y Python. La igualdad entre dos implementaciones comprueba consistencia técnica. El error predictivo exige observaciones independientes.
