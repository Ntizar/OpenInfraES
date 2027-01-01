# Plan de deuda técnica · OpenInfraES

Revisión de 1 de enero de 2027 sobre 9e77ac3 y la rama de mantenimiento. El orden prioriza los fallos que pueden dejar sin servicio al visor, perder datos o propagar resultados erróneos. Cada fila indica qué evidencia permite cerrarla.

## Trabajo realizado

| Área | Cambio y evidencia |
|---|---|
| Visor | PR 75 y 77. Inventario, memoria, indicadores, fondos y dibujo en archivos separados. El identificador enlaza la definición con MCP. |
| Servidor | PR 78 y 79. Recursos HTTP, transporte MCP e índices GTFS separados. Las huellas de interfaz y servidor se comprueban en /health. |
| Chat | [servicio_chat.py](../servicio_chat.py) separa las reglas del servidor. La caché copia estructuras anidadas, no expone el temporizador interno y evita almacenar una respuesta si cambia la revisión durante la consulta. |
| Integridad | [verificar_inventario.py](../scripts/verificar_inventario.py) coteja las rutas del inventario y los índices de bloques con Git. El descubrimiento de unittest ejecuta el control en una copia de Git. |
| Accesibilidad | El panel móvil recibe el foco y lo devuelve al botón de apertura tras Escape. Se comprobó Capas, Más y Buscar con tacto emulado en tres anchos. |
| Memoria | 18 ciclos locales de encendido y apagado en Chromium. Karst, arcillas y suelos, tres ciclos por capa en 390 y 1280 px. La reserva interna y el índice de búsqueda volvieron a su valor inicial. Falta medir el heap en dispositivos reales. |

## Pendientes por orden de ejecución

| Prioridad | Trabajo | Prueba de cierre |
|---|---|---|
| P0 · operación | Revisar el programador de la VM, recuperar un paquete anterior en un entorno aislado y simular una descarga incompleta | Conservar registros del ciclo, revisión inicial, restaurada y final. Comprobar /health, /api/salud y una consulta real tras cada cambio. Requiere acceso a la VM y su almacenamiento. |
| P1 · fuentes | Contrastar los seis grupos de copias con las leyendas, los recibos y los servicios originales | Para cada vista, documentar atributo, unidad, corte, licencia y geometría. Si coinciden también los significados, conservar las URL como alternativas verificadas y probar los enlaces anteriores. |
| P1 · cobertura | Resolver los 22 identificadores exclusivos del catálogo y los registros sin geometría | Clasificar cada registro como tabla, origen de otra capa, archivo o incidencia. Exigir evidencia del proveedor para añadir coordenadas. |
| P1 · memoria | Ampliar la muestra a capas partidas, puntos densos y combinaciones con teselas | Registrar picos de heap, tiempos, errores y recuperación por dispositivo. Separar descargas de red y tiempo de dibujo. |
| P1 · accesibilidad | Extender los recorridos al resto de diálogos y a lectores de pantalla | Probar apertura, orden de foco, cierre y retorno en Safari iOS y Android, con texto ampliado y ambas orientaciones. |
| P2 · dependencias | Migrar el registro de capas y los paneles que usan variables globales a interfaces explícitas | Por módulo, crear dos instancias aisladas en pruebas y verificar paridad de eventos, conteos y estado URL. |
| P2 · mantenimiento | Revisar tareas programadas, scripts antiguos y herramientas especializadas que siguen dentro del servidor | Identificar consumidor y responsable antes de retirar una ruta. Probar los contratos del reemplazo y conservar la reversión. |

## Lectura del inventario

El corte revisado contiene 703 definiciones, 479 rutas directas y 646 partes territoriales. No se detectaron referencias ausentes en Git. La prueba comprueba existencia y recuentos declarados, sin validar cada geometría ni consultar proveedores remotos.

Siete rutas son compartidas por más de una vista. Otros seis grupos contienen archivos distintos con los mismos bytes en Git. Corresponden a previsiones aeroportuarias, servicios de aeródromos, navegación fluvial, DANA, nitratos y estado de masas de agua. La igualdad de bytes por sí sola no determina qué indicadores deberían combinarse.

De los 165 identificadores que solo figuran en el inventario del visor, 158 son WMS, cinco son del tipo interno tm, uno es un ráster local y otro es XYZ. El catálogo y el registro en tiempo de ejecución tienen alcances diferentes.

## Reproducción

Ejecutar en una copia limpia con los índices territoriales disponibles. El informe compara el contenido de trabajo con las rutas y los identificadores de objetos del índice Git. En una copia parcial hay que incluir los archivos index.json de cada carpeta.

```bash
python scripts/verificar_inventario.py
python -m unittest scripts.test_deuda scripts.test_servicios_visor scripts.test_estaticos_visor scripts.test_capas_visibles scripts.test_lectura_capas
python -m http.server 8765 --bind 127.0.0.1
```

En otra terminal, con Playwright y Chromium instalados, ejecutar las siguientes pruebas. Admiten la variable CHROMIUM con una ruta de ejecutable. Bloquean las peticiones externas.

```bash
python scripts/probar_accesibilidad.py
python scripts/probar_memoria.py
python scripts/probar_fondos.py
```

Los tiempos de memoria se expresan en milisegundos hasta disponer de los datos. Comparar solo ejecuciones en condiciones equivalentes. Para la publicación y reversión consultar [operación del visor](OPERACION-VISOR.md).
