# Relevo regional · PR 10 · 15 de diciembre de 2026

Continúa desde la punta de codex/territorio-v1 si la PR sigue abierta. Si ya está fusionada, parte de main actualizado. Lee esta guía antes del README inicial de territorio. Revisa cambios concurrentes y conserva el historial. No uses push forzado. El piloto está integrado en el visor principal como bloque `Indicadores territoriales` (`territorio/visor.js`); la página autónoma sigue en `/territorio/index.html`, y `servidor_nan.py` redirige `/territorio` y `/territorio/` a ella. No está en MCP.

## Registro de entregas

- 845cf8c y 86d6846. Manifiesto autonómico y cruce espacial con polígonos, huecos y multipolígonos.
- b06e400. Municipales 28M de los 179 municipios. Cada código INE incluye URL de origen. Filas de partidos en orden [siglas, concejales, votos]. Se conservaron las denominaciones locales. Se cruzaron por nombre exacto con la cartografía salvo Madrid (Municipio) → Madrid, INE 28079.
- 2654433, b44545e y 91aa6b9. Empaquetado reproducible, corte de indicadores y pruebas.
- 4ca9e68 y a41bcea. Vista municipal, 47 indicadores y descarga CSV. Preserva distritos y barrios.
- 21c2bde y 7eb2155. Perfil nacional de 13 indicadores por puntos bajo demanda. Hay 8.128 fichas del repositorio en 19 ámbitos. Los códigos 46066, 46152 y 50156 no tienen ficha. Ver docs/GIS.md.
- 6bad38a, 5944d7e y 0d4918a. Generador de manifiestos, controles nacionales y prueba de navegador.
- df46857d. Selector de las 52 provincias con catálogo `provincias.json` y 52 cortes ligeros (8.128 municipios) generados por `provincias.py`. Indicadores agrupados por temática; Madrid conserva distritos, barrios, 28M y DGT. Carga bajo demanda con caché y control de respuestas tardías.
- 277faba9, 9c2522fa, a535cd2b, 59ea2dc3, f508be5c (PR #11). Revisión provincial: códigos de municipio únicos, coherencia de tablas, aeropuerto renombrado a vía más cercana, CSV y carga bloqueados durante la espera, restauración de nivel/provincia al fallar.
- 78b656a4, 40235f00, 4398e348 (PR #12). Visor único: retira los botones superiores Provincias y Madrid; `indicadores territoriales` vive en el panel de capas y registra sus indicadores en `CAPAS` mediante `registrarIndicador`. Enlace `#c=terr-...` restaura la capa; ficha, búsqueda, CSV, distritos y barrios comparten el visor principal. Se añaden `auditar_provincias.cjs`, `test_visor.cjs` y `AUDITORIA.md` con las tareas abiertas.

## Estado verificado · 15-dic-2026

En producción y en local: 52 provincias, 8.128 municipios, 179/21/131 zonas de Madrid, 38 indicadores provinciales y 205 en Madrid municipio (74 propios + 131 del Atlas). `auditar_provincias.cjs` comprueba 315.308 valores; `test_visor.cjs` recorre 54 ámbitos y 8.280 zonas. El bloque integrado no muestra la lista de municipios: se elige indicador, se añade al mapa o se descarga CSV. La opacidad («Datos») y la base («IGN líneas») viven en `#controles-mapa` abajo a la derecha y se ocultan en móvil. La página autónoma mantiene 74/38/29/6 indicadores según ámbito y no desborda a 390 px. `prueba.py` sigue siendo la prueba Playwright opcional (en la VM falta `libatomic`).

## Pruebas desde la raíz

```sh
python territorio/verificar.py
python -m unittest discover -s territorio
python territorio/provincias.py --check
node territorio/test_espana.cjs
node territorio/test_visor.cjs
node territorio/auditar_provincias.cjs
python territorio/compactar.py 13 > /tmp/13-corte.json
cmp /tmp/13-corte.json territorio/13-corte.json
python -m http.server 8080 --bind 127.0.0.1
```

En otra terminal, con Playwright y Chromium disponibles, ejecuta python territorio/prueba.py. Esta validación sigue pendiente. Revisa contraste, búsqueda, mapa de puntos, cambios rápidos de ámbito y descargas en móvil. Comprueba también que el servidor real permite abrir la carpeta y sirve los JSON. No declarar producción validada con una prueba local.

## Calidad y procedencia

[Resumen de RTVE con datos de Interior](https://resultados-elecciones.rtve.es/municipales/2023/comunidad-de-madrid/madrid/). Escrutinio publicado, pendiente de cotejar con resultados definitivos de Interior y revisar términos antes de redistribución pública. Las 975 filas de candidaturas municipales suman 2.355 concejales. Los cuatro totales regionales cuadran. Se comprobaron también votos y ediles de PP, PSOE, VOX y CS contra la tabla regional. En 20 municipios la suma de candidaturas difiere de emitidos menos blancos y nulos. Se mantienen los recuentos originales, sin calcular cuotas ni margen. Verificar el régimen de votación con Interior antes de interpretar el motivo. El selector de cuotas solo incluye siglas exactas presentes en al menos cinco municipios. No deducir alcaldía ni pactos.

El manifiesto 13.json identifica los GeoJSON de entrada del repositorio. Consultar datos/catalogo.json y recibos por capa. Población MITECO 2023, DGT 2024 con cinco ausencias, afiliación de diciembre de 2025 y compraventas de 2025. Tasas por 10.000 sobre población de 2023. No interpretar como series contemporáneas. En los inventarios NAP se cuentan identificadores dentro de polígonos simplificados. Metro usa est_4_ y acc_4_ por separado. Quedan fuera est_4_290 y acc_4_290_699 de San Fernando. Revisar con geometría oficial de mayor precisión y vigencia del feed. No asignar al municipio más próximo por defecto. Los 93 puntos de Cercanías no prueban servicio activo. No usar la capa AVE como prueba de parada comercial.

Los cortes provinciales de `territorio/provincias/` se generan con `provincias.py` desde `datos/municipios`, `datos/perfil_municipal.geojson`, `datos/gis-provincia.geojson` y, para Madrid, `13-corte.json`. No se editan a mano: tras cambiar una fuente, regenera y ejecuta `python territorio/provincias.py --check`. La caja (bbox) de cada provincia descarta islotes diminutos y lejanos (exclaves de Ceuta y Melilla, Alborán) para que el mapa encuadre el territorio principal. Los cortes tienen 38 indicadores por provincia (74 en Madrid) agrupados en temáticas; los mismos valores alimentan mapa, tabla, detalle y CSV. Los porcentajes calculados sobre población usan la población de 2023 como denominador y muestran «Sin dato» si falta. El selector provincial agrupa las 52 provincias por comunidad autónoma; la página carga cada provincia al seleccionarla, cachea el resultado y conserva la vista anterior si una fuente falla.

## Siguiente PR sugerida · más datos provinciales por temática

1. Incorpora al selector las capas provinciales que ya están en el repositorio: clima (`clima_provincias.geojson`), agregados NUTS2/NUTS3 y cualquier indicador provincial de `gis-provincia.geojson` que no esté ya en el perfil. Decide si se muestran como indicadores de provincia o como ficha aparte; no mezcles denominadores ni periodos y actualiza las pruebas de conteo.
2. Extiende DGT 2024 y los inventarios NAP (Metro/Cercanías) fuera de Madrid cuando exista fuente equivalente verificada. Al añadir campos, actualiza `scripts/esquema_campos.py`, `provincias.py` y `municipios.js` (`cols.has(...)`) y regenera los 52 cortes. Parametriza las notas por provincia si el texto deja de ser genérico.
3. Conserva el nivel (distritos/barrios) al cambiar de provincia solo si la nueva provincia lo ofrece; hoy vuelve a municipios. Si se añade otra ciudad con distritos, extiende `opcionesNivel()` y la carga perezosa de `cargarMadridCapital()` sin duplicar código.
4. Ejecuta la prueba de navegador con Playwright cuando el binario esté disponible y repite la revisión móvil (390 px). Comprueba también el caso de fallo de red: la vista anterior debe permanecer y el selector volver a la provincia vigente.
5. Mantén este registro con SHA, cobertura, comandos y fallos. Cantabria es 39; 06 es Badajoz. Si una fuente falla, conserva el último corte válido y publica su antigüedad.

## Indicadores municipales · 1 de enero de 2027

Tras #81, el visor y la tabla provincial leen bajo demanda [dos columnas](complemento.json) del [corte de España Viva](https://github.com/ManuFrauca/espana-viva/blob/08aa98402b014e730f9d816425bdbd524e1e4d71/FUENTES.md). Presupuesto inicial no consolidado de Hacienda CONPREL en euros de 2026 y altitud del núcleo capital en metros © IGN. Conservar atribución. El cociente usa el padrón INE 2025 y exige población positiva.

Se cruzan por código los 8.128 municipios del visor. Hay 7.241 presupuestos y 8.106 cotas. Los códigos 46066, 46152, 48916 y 50156 no tienen geometría propia aquí. No se reparten cifras entre términos vecinos. Comprobar límites y ejercicio antes de actualizar la revisión y el SHA de `python territorio/complemento.py`. Verificar con `node territorio/test_visor.cjs`. No se modifica la API ni MCP.
