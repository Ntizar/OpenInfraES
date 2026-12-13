# Fichas territoriales y cobertura

En el visor, busca «Tasación libre» y abre un municipio madrileño. La ficha compara el trimestre elegido con la Comunidad y España. También aparece en instalaciones con código municipal INE. La escala de color corresponde al segundo trimestre de 2026 aunque cambies el trimestre de la ficha. Las capas «Farmacias por 10.000 hab. y colegios» permiten comparar provincias y comunidades. El color representa la tasa de farmacias.

## MCP

Envía a `/mcp` una petición JSON-RPC como esta.

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"es.gis.ficha","arguments":{"escala":"municipio","zona":"28079","periodo":"2026T2"}}}
```

La escala es obligatoria. Usa un nombre exacto o un código como texto con sus ceros iniciales. La respuesta incluye datos estructurados y fuentes. El periodo afecta solo a las tasaciones. El resto de campos conserva su fecha.

| Escala | Ejemplo | Cobertura |
|---|---|---|
| municipio | 28079 | 8.128 fichas españolas con perfil MITECO. En Madrid se añaden transacciones, siniestros, centros, afiliación y desfibriladores |
| provincia | 28 | 52 territorios, incluidas las dos ciudades autónomas |
| ccaa | 13 | 17 comunidades y dos ciudades autónomas |
| distrito | Tetuán | 21 distritos de Madrid capital, siniestros |
| barrio | Berruguete | 131 barrios de Madrid capital, siniestros geolocalizados |
| pais | España | Referencia estatal de tasación |

Las cifras de servicios suman el [perfil municipal del MITECO](https://gis.miteco.gob.es/geoserver/retodemografico/ows?service=WFS&version=2.0.0&request=GetCapabilities) de 2023 por código INE sobre los municipios presentes en el visor. La tasa divide el total de farmacias entre la población agregada y multiplica por 10.000. El origen tiene 8.131 registros. Los códigos 46066, 50156 y 46152 carecen de correspondencia en la cartografía usada y quedan fuera. En `gis-codigos.json` cada código municipal apunta a NUTS 2, NUTS 3, comunidad INE, provincia INE y población de 2014. Los ceros de población base se marcan sin dato para evitar bases inválidas.

## Vivienda

Datos abiertos de la Comunidad de Madrid, [municipios por antigüedad](https://datos.comunidad.madrid/dataset/valor_tasado_vivienda_municipio_antiguedad) y [Comunidad y España por tipo](https://datos.comunidad.madrid/dataset/valor_tasado_vivienda_tipo), CC BY 4.0. Extractos CSV desde 2023 en `scripts/fuentes_gis`. Se utilizan 14 trimestres hasta 2026T2. Se excluyen filas anuales y valores sin unidad. La capa `madrid-tasacion` conserva los 179 polígonos y distingue 28 municipios con valor del resto sin dato en el último trimestre.

- `eur_m2` mide el valor tasado de vivienda libre. `hasta_5` y `mas_5` separan antigüedades. `protegida` es otra serie, solo regional y estatal. Las variaciones están en porcentaje.
- Los valores de Comunidad y España proceden de su propia serie publicada. Para la provincia madrileña se indica la equivalencia territorial con la comunidad uniprovincial. No hay extrapolación a distritos o barrios.
- El IPV del INE expresa variación de precios. El número de compraventas, el importe declarado en una transacción, la tasación y el alquiler son conceptos diferentes.

## Control de cambios

`python scripts/auditar_riqueza.py` compara campos y claves del esquema local con la referencia revisada. El esquema puede estar muestreado. La tarea semanal regenera el esquema y ejecuta `--online`, que comprueba las columnas WFS de MITECO y contrasta las dos series de tasación con la fuente. Una diferencia o una fuente inaccesible deja la tarea en rojo. Las demás capas tienen comparación local, sin comprobación remota del productor. Tras revisar cambios intencionados, actualiza la referencia con `--guardar`.

Para reconstruir el corte ejecuta `python scripts/gis.py` y después el sellado, catálogo, esquema y validación del proyecto. Para ampliar el periodo hay que revisar los CSV, la fecha del corte, la etiqueta del mapa y las pruebas antes de publicar. La comprobación no publica automáticamente cifras nuevas.
