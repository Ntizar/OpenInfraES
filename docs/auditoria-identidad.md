# Auditoría de identidad de capas

Revisión de los datos del 30 de diciembre de 2026. [Ejecución del inventario](https://github.com/Ntizar/OpenInfraES/actions/runs/52840330687). Se evaluaron 1.154 rutas de datos y territorio, incluidas las partes comprimidas. Se compararon 1.153 colecciones por contenido. El fichero de clases agrológicas de Madrid quedó fuera de las equivalencias por no cumplir las condiciones de la comparación estricta.

La comparación binaria de Git encontró 13 grupos (31 archivos). La comparación de entidades encontró 17 grupos (40 archivos). Los recuentos se solapan y no se suman. Una fila de esta tabla puede alimentar varias vistas que calculan magnitudes distintas. No se suprimen ni se suman automáticamente.

## Mismo contenido geográfico y atributos

| Entidades por fichero | Respaldo | Archivos |
|---:|---|---|
| 102 | Huella registrada | `datos/cantabria-municipios.geojson`<br>`datos/municipios/39.geojson` |
| 3048 | Huella registrada | `datos/edar.geojson`<br>`datos/simplificado/edar.geojson` |
| 1556 | Huella registrada | `datos/etap.geojson`<br>`datos/simplificado/etap.geojson` |
| 323 | Excluido por tiempo real | `datos/gtfsrt_vehiculos.geojson`<br>`datos/trenes.geojson` |
| 286 | Huella registrada | `datos/hermes/dana-diferencia.geojson`<br>`datos/hermes/dana-variacion.geojson` |
| 49 | Huella registrada | `datos/hermes/hermes-aerodromo-afis.geojson`<br>`datos/hermes/hermes-aerodromo-app.geojson`<br>`datos/hermes/hermes-aerodromo-atc.geojson`<br>`datos/hermes/hermes-aerodromo-twr.geojson` |
| 3 | Huella registrada | `datos/hermes/hermes-calado.geojson`<br>`datos/hermes/hermes-navegabilidad.geojson`<br>`datos/hermes/hermes-ris.geojson` |
| 48 | Huella registrada | `datos/hermes/hermes-prevista-mercancias.geojson`<br>`datos/hermes/hermes-prevista-operaciones.geojson`<br>`datos/hermes/hermes-prevista-pasajeros.geojson` |
| 5203 | Huella registrada | `datos/miteco-agua-concmedia-no3-aguasup-2023.geojson`<br>`datos/miteco-agua-esttrofico-no3-aguasup-2023.geojson`<br>`datos/miteco-agua-redcontrol-no3-aguasup-2023.geojson` |
| 762 | Huella registrada | `datos/miteco-agua-estado-cuant-masas-aguasub-2021.geojson`<br>`datos/miteco-agua-estado-quim-masas-aguasub-2021.geojson` |
| 1194 | Huella registrada | `datos/miteco-agua-estado-eco-masas-aguaspf-2021-a.geojson`<br>`datos/miteco-agua-estado-quim-masas-aguaspf-2021-a.geojson` |
| 1331 | Huella registrada | `datos/miteco-agua-estado-masas-aguaspf-2027-a-global.geojson`<br>`datos/miteco-agua-estado-masas-aguaspf-2027-a-qui.geojson` |
| 804 | Huella registrada | `datos/miteco-agua-estado-masas-aguasub-2027-global.geojson`<br>`datos/miteco-agua-estado-masas-aguasub-2027-qui.geojson`<br>`datos/miteco-agua-estado-masas-aguasub-2027.geojson` |
| 402 | Huella registrada | `datos/oficial/agua-embalsada.geojson`<br>`datos/simplificado/agua-embalsada.geojson` |
| 133 | Huella registrada | `datos/oficial/almacenamiento-petrolifero.geojson`<br>`datos/simplificado/almacenamiento-petrolifero.geojson` |
| 14 | Huella registrada | `datos/oficial/residuos-radiactivos.geojson`<br>`datos/simplificado/residuos-radiactivos.geojson` |
| 473 | Huella registrada | `datos/trafico-estaciones/comunidad-de-madrid.geojson`<br>`datos/trafico-madrid-estaciones-anual/2024.geojson` |

## Geometría idéntica con atributos distintos

Estos 19 grupos requieren revisar el año, el indicador y la fuente. No se emplean como sustitutos por coincidencia espacial.

- `datos/agua-canal-municipios.geojson`, `datos/municipios/28.geojson`
- `datos/calidad-aire-estaciones.geojson`, `datos/miteco-ea-ca-red-estaciones.geojson`
- `datos/clima_provincias.geojson`, `datos/gis-provincia.geojson`, `datos/nuts3_es.geojson`
- `datos/demanda_calef_vivienda.geojson`, `datos/demanda_calefaccion.geojson`, `datos/equipamiento_vivienda_provincia.geojson`, `datos/superficie_media_vivienda.geojson`, `datos/vivienda_protegida.geojson`
- `datos/gis-ccaa.geojson`, `datos/nuts2_es.geojson`, `datos/ree-demanda-enlaces.geojson`
- `datos/hermes/estaciones-gas.geojson`, `datos/hermes/hermes-estaciones-alternativos.geojson`
- `datos/hermes/hermes-afir-h28-global-tramos.geojson`, `datos/hermes/hermes-afir-h31-global-tramos.geojson`
- `datos/hermes/hermes-trafico-mercancias-aereas.geojson`, `datos/hermes/hermes-trafico-pasajeros.geojson`
- `datos/ine-agua-02001.geojson`, `datos/ine-agua-02002.geojson`, `datos/ine-agua-02003.geojson`
- `datos/ine-agua-53446.geojson`, `datos/ine-agua-53447.geojson`, `datos/ine-agua-53448.geojson`, `datos/ine-agua-53450.geojson`, `datos/ine-agua-53451.geojson`, `datos/ine-agua-53452.geojson`, `datos/ine-agua-53453.geojson`, `datos/ine-agua-53454.geojson`, `datos/ine-agua-53456.geojson`, `datos/ine-agua-53457.geojson`
- `datos/madrid-afiliacion.geojson`, `datos/madrid-dea.geojson`, `datos/madrid-dgt.geojson`, `datos/madrid-educacion.geojson`, `datos/madrid-tasacion.geojson`, `datos/madrid-vivienda.geojson`
- `datos/miteco-agua-estado-masas-aguaspf-2027-a-global.geojson`, `datos/miteco-agua-estado-masas-aguaspf-2027-a-qui.geojson`, `datos/miteco-agua-masas-aguaspf-2027-a.geojson`
- `datos/miteco-agua-excepcion-masas-aguaspf-a-oma.geojson`, `datos/miteco-agua-masas-aguaspf-2015-a.geojson`
- `datos/miteco-agua-iasup-amonio-2024.geojson`, `datos/miteco-agua-iasup-fosfatos-2024.geojson`
- `datos/miteco-costas-pr-ive-canarias.geojson`, `datos/miteco-costas-pr-ivs-canarias.geojson`, `datos/miteco-costas-pr-re-canarias.geojson`, `datos/miteco-costas-pr-rs-canarias.geojson`, `datos/miteco-costas-pr-sde-crudo-canarias.geojson`, `datos/miteco-costas-pr-sds-crudo-canarias.geojson`, `datos/miteco-costas-pr-sev-crudo-canarias.geojson`, `datos/miteco-costas-pr-tramosfichas-canarias.geojson`, `datos/miteco-costas-pr-vol-crudo-canarias.geojson`
- `datos/miteco-costas-pr-ive-mediterraneo.geojson`, `datos/miteco-costas-pr-ivs-mediterraneo.geojson`, `datos/miteco-costas-pr-re-mediterraneo.geojson`, `datos/miteco-costas-pr-rs-mediterraneo.geojson`, `datos/miteco-costas-pr-sde-crudo-mediterraneo.geojson`, `datos/miteco-costas-pr-sde-fuelpesado-mediterraneo.geojson`, `datos/miteco-costas-pr-sde-gasoil-mediterraneo.geojson`, `datos/miteco-costas-pr-sds-crudo-mediterraneo.geojson`, `datos/miteco-costas-pr-sds-fuelpesado-mediterraneo.geojson`, `datos/miteco-costas-pr-sds-gasoil-mediterraneo.geojson`, `datos/miteco-costas-pr-sev-gasoil-mediterraneo.geojson`, `datos/miteco-costas-pr-tramosfichas-mediterraneo.geojson`, `datos/miteco-costas-pr-vol-gasoil-mediterraneo.geojson`
- `datos/miteco-costas-pr-ive-noratlantico.geojson`, `datos/miteco-costas-pr-ivs-noratlantico.geojson`, `datos/miteco-costas-pr-re-noratlantico.geojson`, `datos/miteco-costas-pr-rs-noratlantico.geojson`, `datos/miteco-costas-pr-tramosfichas-noratlantico.geojson`
- `datos/trafico-madrid-anual/2020.geojson`, `datos/trafico-madrid-anual/2021.geojson`
- `datos/trafico-madrid-estaciones-anual/2020.geojson`, `datos/trafico-madrid-estaciones-anual/2021.geojson`, `datos/trafico-madrid-estaciones-anual/2022.geojson`

## Límites

El inventario incluye archivos completos y particiones. La suma de sus filas no representa objetos únicos. Las colecciones con coordenadas vacías o geometrías nulas se contabilizan aparte en el informe automático y no pueden actuar como copia alternativa. Esta auditoría de archivos no garantiza la disponibilidad de servicios remotos. Las 38 rutas de respaldo representan candidatos, no 38 proveedores independientes.
