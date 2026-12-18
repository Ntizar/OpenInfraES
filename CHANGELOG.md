# Cambios

## 18 de diciembre de 2026 · chat: router de herramientas por pregunta

- `scripts/chat_web.py`: el modelo ya no ve las 46 herramientas del MCP en cada salto. Ve el
  núcleo (9: leer y contar capas, ficha municipal, salud de los datos, mover el mapa) más las
  categorías que toque por vocabulario (transporte, viaje, energía, agua, clima, INE, Madrid,
  exportar, visor, catálogo). Si una herramienta falla, los saltos siguientes ven el catálogo
  completo: el router no puede dejar una pregunta sin dato.
- Medido en la muestra 0-29 de la batería, mismo gateway: catálogo completo 27/30 · 34.073 tok
  de mediana · 5,62 s → con router 28/30 · 15.148 tok (−56 %) · 4,76 s. Saludo sin herramientas:
  11.289 → 2.014 tok. `chat_web.py --probar` 3/3 VERDE.
- `chat_web.py`: `_es_saludo` ahora mira el contenido que queda tras el saludo — «hola,
  ¿cuántos habitantes tiene Soria?» es una pregunta, no un saludo.
- `scripts/test_chat_router.py`: cobertura (toda herramienta del MCP está en el núcleo o en una
  categoría), casos por dominio, subconjunto del catálogo y regresión de peso. 71 unittest VERDE.

## 18 de diciembre de 2026 · consolidación parcial

- Fichas ampliadas, enlaces y descarga con metadatos. Histórico MITECO bajo demanda y MCP paginado.
- Diagnóstico del checkout, pruebas de navegador y contrato HTTP, control antes del sellado y validación obligatoria del paquete vivo.
- Sin etiqueta 1.0. El historial anterior se conserva en Git.
