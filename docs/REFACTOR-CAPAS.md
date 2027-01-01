> Nota posterior al PR #77. El inventario se trasladó a [visor-inventario.js](../visor-inventario.js). Este documento conserva las decisiones del PR #75.

# Lectura y repintado de capas · PR 75

Sobre dda4e3c, el inventario literal sigue en index.html para conservar compatibilidad con los publicadores. scripts/lectura_capas.py es el punto común de cifras, validación de duplicados, generación de etiquetas, inserción automática y esquema de campos. Lee las propiedades directas de cada definición, mantiene los límites de los objetos y no ejecuta el JavaScript. No es un analizador general de JavaScript. Usar cadenas JSON para identificadores y títulos. Evitar expresiones regulares literales y plantillas anidadas en las definiciones.

La comparación local de los dos lectores produjo las mismas 703 filas de cifras y los mismos 703 bloques de esquema. El extractor de fuentes anterior confundía ocho campos con capas. Los 703 títulos de capa coinciden. El registro del navegador añade vistas dinámicas, por eso su longitud no mide lo mismo.

visor-render.js contiene el control de rueda y una cola por mapa. La cola conserva el orden por tamaño, sustituye tareas pendientes al cambiar la vista y cede el turno al cabo de 8 ms entre capas. No puede interrumpir una capa costosa a mitad del dibujo. Se retiró el índice de colisiones que se llenaba sin consultarse. No se ocultan burbujas superpuestas.

## Comprobaciones desde la raíz

- python -m unittest scripts.test_lectura_capas
- python scripts/insertar_capas.py --probar
- node scripts/test_cola_render.cjs
- node scripts/test-identidad.cjs
- node scripts/test_cartografia.cjs
- python scripts/probar_fondos.py con el servidor local de validar.yml

La comparación manual adicional usó Chromium a 390 y 1280 px, la capa karst-1m y un cambio de zoom de 8 a 8,5 con desplazamiento. No mide la memoria ni el rendimiento de todas las capas.

Para revertir esta fase, revertir los dos commits de lectura y renderizado posteriores a dda4e3c, conservando el módulo de fondos. Antes de mover el literal fuera del HTML, revisar también los consumidores externos y los generadores que leen directamente index.html.
