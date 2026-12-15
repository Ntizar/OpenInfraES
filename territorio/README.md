# OpenInfraES · relevo del piloto territorial

Rama inicial `codex/territorio-v1`. Revisa la PR y el estado de main antes de continuar. El piloto está integrado en el visor principal como bloque «Indicadores territoriales» (`territorio/visor.js`); la página autónoma sigue disponible en `/territorio/index.html` y `/territorio/` redirige a ella. No modifica el registro de capas, MCP ni refrescos.

## Reproducir desde la raíz con Python 3.10+

```sh
python territorio/verificar.py
python -m unittest discover -s territorio
node territorio/test_espana.cjs
node territorio/test_visor.cjs
node territorio/auditar_provincias.cjs
python territorio/provincias.py --check
python -m http.server 8080 --bind 127.0.0.1
# http://127.0.0.1:8080/territorio/
```

La página tiene un selector de las 52 provincias agrupadas por comunidad autónoma. Al elegir una provincia se cargan su mapa municipal y sus indicadores; Madrid conserva además los ámbitos de distritos (21) y barrios (131), las elecciones 28M y la seguridad vial de la DGT. Los indicadores se agrupan por temática en el selector: Demografía, Territorio, Economía y empleo, Vivienda y turismo, Transporte, Sanidad y servicios, Educación, Seguridad vial y Elecciones 28M.

Para la prueba visual automatizada instala Playwright y su Chromium y ejecuta `python territorio/prueba.py`. Pendiente de ejecución por falta de binario. Comprueba también a mano contraste, selección, filtros y descargas en móvil. El servidor de producción podría requerir declarar explícitamente la ruta. Verifica desde staging que sirve JSON y GeoJSON en lugar del HTML de inicio.

## Qué contienen los datos

- `provincias.json` y `provincias/*.json` recogen el catálogo provincial y un corte ligero por provincia (filas por código INE, campos ordenados). Los genera `python territorio/provincias.py` desde `datos/municipios`, `datos/perfil_municipal.geojson`, `datos/gis-provincia.geojson` y `13-corte.json` para Madrid. Son 52 provincias y 8.128 municipios. Cada fila reúne población 2025, perfil MITECO 2023, paro, ocupación, vivienda turística y, en Madrid, DGT, afiliación, vivienda, educación, DEA y NAP. `provincias.json` incluye la caja (bbox) de cada provincia sin islotes lejanos para encuadrar el mapa. Reproducible con `--check`.
- 28m.json recoge los recuentos difundidos por [RTVE con datos de Interior](https://resultados-elecciones.rtve.es/municipales/2023/comunidad-de-madrid/madrid/madrid/) para el Ayuntamiento de Madrid el 28/05/2023. Cada distrito guarda su URL. Captura puntual del escrutinio al 100 %. No se etiqueta como definitivo. Clave de distrito local de dos caracteres dentro de Madrid 28079. Censo calculado con emitidos y abstenciones. Válidos incluyen blancos. El redondeo puede diferir en una centésima. Comprobados los totales de las seis primeras candidaturas y los cuatro recuentos generales. No proyectar resultados sobre barrios.
- Siniestros de Policía Municipal en los dos GeoJSON existentes. La variación es porcentual. Los casos con bicicleta y peatón pueden solaparse. No miden riesgo por viaje. Revisar el año de referencia antes de cada refresco porque siniestros carece de sufijo. Ver docs/ATLAS-MADRID.md.
- `python territorio/oferta.py operador.zip 2026-12-15 > pasos.csv` procesa un GTFS estándar en la raíz del ZIP. Cuenta filas de paso con subida regular por día de servicio, incluso tras medianoche. Solo aparecen paradas con pasos. No mide viajeros, plazas ni servicio observado. Rechaza frecuencias pendientes de expandir. Validado con ejemplos sintéticos, falta un ZIP real. No unir stop_id de operadores distintos.

## Próximas entregas independientes y criterios de aceptación

1. **P0.** Ejecutar prueba de navegador, verificar la fecha de los GeoJSON y contrastar el corte electoral con [Interior](https://infoelectoral.interior.gob.es/es/elecciones-celebradas/area-de-descargas/) y Ayuntamiento. Documentar licencia, versión, URL, fecha y hash en el sistema de recibos del repo antes de publicar. Mantener las versiones provisional y definitiva separadas.
2. **Catálogo.** verificar.py devuelve diferencias exactas de ID. Base de partida 296 comunes, 9 exclusivos del visor, 36 exclusivos del catálogo. Revisar CAPAS, scripts/catalogo_ia.py y alias_de. Distinguir capas dinámicas tm-*, sustituciones, agregados y errores. Probar cada correspondencia con fuente y geometría. No borrar entradas ni añadir alias por parecido del título.
3. **Transporte.** Reutilizar tp/ y un GTFS NAP real con fecha dentro de vigencia. Comparar pasos de una línea manualmente en laborable, sábado y festivo. Expandir frequencies, excluir duplicados entre feeds, conservar procedencia. Vincular stops.txt por coordenada con polígonos y código INE. Informar cobertura, paradas sin asignar y fecha. Agregar por 10.000 habitantes con población fechada. Diferenciar cero y fuente ausente.
4. **Motor y MCP.** Usar clave ámbito, código como texto, versión geográfica, indicador, periodo y fuente. Una geometría por versión. Tablas particionadas para el histórico. Reutilizar es.gis.ficha y añadir consulta paginada de indicadores con unidad, numerador, denominador, cobertura y enlace. Probar ausencia, empates y agregación de tasas por suma de componentes.
5. **Elecciones nacionales.** Empezar por municipales 2023 y Congreso 23J. Conservar código de candidatura por convocatoria, mesas, secciones y cambios censales. Cuadrar con totales publicados y separar CERA cuando corresponda. Después europeas, autonómicas e histórico. Alcaldías y concejales desde Política Territorial con fecha de vigencia.
6. **Movilidad OD y Hacienda.** Conservar zonas agregadas del Ministerio. No repartir viajes arbitrariamente entre municipios. Separar previsiones y liquidaciones CONPREL por ejercicio. Después parque DGT, accesibilidad y contratación.

Una PR por bloque. Actualizar esta guía con commit, pruebas, cobertura y pendientes. Leer README y flujos CI vigentes. No reescribir datos vivos, sellar cambios ajenos, activar cron ni desplegar desde una prueba. En cada integración comprobar visor existente, catálogo, salud y MCP antes y después. Si falla una fuente conservar el último corte válido y mostrar su antigüedad.
