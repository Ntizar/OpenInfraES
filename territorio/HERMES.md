# Relevo regional · PR 10 · 15 de diciembre de 2026

Continúa desde la punta de codex/territorio-v1 si la PR sigue abierta. Si ya está fusionada, parte de main actualizado. Lee esta guía antes del README inicial de territorio. Revisa cambios concurrentes y conserva el historial. No uses push forzado. El piloto vive en /territorio/ y no está integrado en producción ni MCP.

## Registro de entregas

- 845cf8c y 86d6846. Manifiesto autonómico y cruce espacial con polígonos, huecos y multipolígonos.
- b06e400. Municipales 28M de los 179 municipios. Cada código INE incluye URL de origen. Filas de partidos en orden [siglas, concejales, votos]. Se conservaron las denominaciones locales. Se cruzaron por nombre exacto con la cartografía salvo Madrid (Municipio) → Madrid, INE 28079.
- 2654433, b44545e y 91aa6b9. Empaquetado reproducible, corte de indicadores y pruebas.
- 4ca9e68 y a41bcea. Vista municipal, 47 indicadores y descarga CSV. Preserva distritos y barrios.
- 21c2bde y 7eb2155. Perfil nacional de 13 indicadores por puntos bajo demanda. Hay 8.128 fichas del repositorio en 19 ámbitos. Los códigos 46066, 46152 y 50156 no tienen ficha. Ver docs/GIS.md.
- 6bad38a, 5944d7e y 0d4918a. Generador de manifiestos, controles nacionales y prueba de navegador.

## Pruebas desde la raíz

```sh
python territorio/verificar.py
python -m unittest discover -s territorio
node territorio/test_espana.cjs
python territorio/compactar.py 13 > /tmp/13-corte.json
cmp /tmp/13-corte.json territorio/13-corte.json
python territorio/plantilla.py 06 > /tmp/06.json
python -m http.server 8080 --bind 127.0.0.1
```

En otra terminal, con Playwright y Chromium disponibles, ejecuta python territorio/prueba.py. Esta validación sigue pendiente. Revisa contraste, búsqueda, mapa de puntos, cambios rápidos de ámbito y descargas en móvil. Comprueba también que el servidor real permite abrir la carpeta y sirve los JSON. No declarar producción validada con una prueba local.

## Calidad y procedencia

[Resumen de RTVE con datos de Interior](https://resultados-elecciones.rtve.es/municipales/2023/comunidad-de-madrid/madrid/). Escrutinio publicado, pendiente de cotejar con resultados definitivos de Interior y revisar términos antes de redistribución pública. Las 975 filas de candidaturas municipales suman 2.355 concejales. Los cuatro totales regionales cuadran. Se comprobaron también votos y ediles de PP, PSOE, VOX y CS contra la tabla regional. En 20 municipios la suma de candidaturas difiere de emitidos menos blancos y nulos. Se mantienen los recuentos originales, sin calcular cuotas ni margen. Verificar el régimen de votación con Interior antes de interpretar el motivo. El selector de cuotas solo incluye siglas exactas presentes en al menos cinco municipios. No deducir alcaldía ni pactos.

El manifiesto 13.json identifica los GeoJSON de entrada del repositorio. Consultar datos/catalogo.json y recibos por capa. Población MITECO 2023, DGT 2024 con cinco ausencias, afiliación de diciembre de 2025 y compraventas de 2025. Tasas por 10.000 sobre población de 2023. No interpretar como series contemporáneas. En los inventarios NAP se cuentan identificadores dentro de polígonos simplificados. Metro usa est_4_ y acc_4_ por separado. Quedan fuera est_4_290 y acc_4_290_699 de San Fernando. Revisar con geometría oficial de mayor precisión y vigencia del feed. No asignar al municipio más próximo por defecto. Los 93 puntos de Cercanías no prueban servicio activo. No usar la capa AVE como prueba de parada comercial.

## Siguiente PR sugerida · Cantabria, código 06

1. Ejecuta plantilla.py 06. El índice actual da 102 municipios. La plantilla usa el universo del índice GIS, que puede diferir del padrón vigente. Verifica año, altas y bajas antes de aceptar diferencias. Usa 06 como texto. Para cualquier otra comunidad cambia el código de dos dígitos.
2. Descarga límites municipales oficiales WGS84 y conserva recibo con editor, URL, fecha, licencia y SHA-256. Normaliza codigo y municipio. Sustituye PENDIENTE en la plantilla y guarda territorio/06.json. Si faltan perfiles, resuelve los códigos o añade registros explícitamente nulos con motivo. No elimines municipios para pasar las pruebas.
3. Añade adaptadores de tablas autonómicas por código y puntos NAP por identificador. No copies fuentes madrileñas ni sus prefijos sin verificarlos. Usa oferta.py para un GTFS vigente, comprueba calendarios, líneas duplicadas, viajes por fecha y frecuencias antes de sumar pasos. Contrasta al menos tres municipios de tamaños distintos. No confundir paradas, estaciones, accesos, expediciones y viajeros.
4. Genera el corte con compactar.py 06 en un temporal y revisa cambios y cobertura antes de guardar 06-corte.json. Obtén 06-28m.json desde el archivo oficial de Interior y guarda también un importador repetible. Separa versión provisional de definitiva. Prueba totales, códigos, nulos, fechas y sumas con referencias independientes.
5. Generaliza la carga detallada de index.html, actualmente fija en 13, a un registro de manifiestos. Carga al seleccionar, con caché por código y control de respuestas tardías. municipales() admite results nulo. Conserva la vista base si una fuente falla. Parametriza la nota DGT y los avisos de Metro de municipios.js antes de reutilizarlos. Añade tests de regresión para Madrid, Cantabria y una comunidad multiprovincial.
6. Registra fuentes y metadatos mediante generadores oficiales del repo. Añade consulta paginada a es.gis.ficha con versión y procedencia. Valida en staging, compara catálogo y MCP antes y después y revisa el estado de los refrescos. No sellar datos ajenos ni reescribir fuentes vivas.
7. Actualiza este registro en cada push con SHA anterior, cobertura, comandos, fallos y siguiente paso. Un bloque revisable por PR. Si una fuente falla conserva el último corte válido y publica su antigüedad.
