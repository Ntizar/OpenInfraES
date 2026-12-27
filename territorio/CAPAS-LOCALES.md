# Capas de ámbito local

El visor organiza la oferta por código de provincia y, cuando procede, por INE municipal. En Territorio, elegir Madrid (28) presenta dos apartados, Madrid municipio (28079) y Comunidad de Madrid. Cambiar la provincia cambia los controles disponibles. Las capas activas se conservan y se pueden quitar en Activas. Los identificadores y enlaces anteriores siguen funcionando.

Para añadir otra zona, registrar sus identificadores en zonas de capas-locales.js. El grupo temático original se conserva en temaLocal. Revisar la cobertura del productor, pues un polígono en el límite puede tocar la provincia vecina. Las capas nacionales donde también hay objetos madrileños permanecen en Explorar.

## Paneles solares en cubiertas

© Ayuntamiento de Madrid, [Geoportal municipal](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_PANELES_SOLARES_2026), 30/03/2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Registro solar-28079-2026. La carpeta 28079-solar-2026 incluye la URL del ZIP, huellas SHA-256, recuentos y envolventes WGS84 en index.json.

Se conservan los atributos SHP, se reproyectan los polígonos de EPSG:25830 a WGS84 con GDAL y se agrupan en 16 archivos GeoJSON comprimidos, sin cortar objetos. El zoom mínimo es 15. El CSV recoge lo que se ha cargado y el ZIP enlazado contiene el municipio completo. El campo AREA recoge la superficie publicada en m². Los 22.331 polígonos no equivalen a instalaciones ni edificios únicos. No se asigna potencia ni tecnología a los elementos sin distinguir.

## Reproducción y relevo

Descargar el ZIP de index.json en un directorio temporal. Ejecutar desde la raíz con GDAL, Python 3 y Node 22.

```sh
python territorio/paneles.py /tmp/Paneles_Solares_2026.zip
node territorio/test_locales.cjs
```

Verificar en Territorio el cambio 28 → 39 → 28, información, ficha de objeto, leyenda y desactivación. Contrastar el total con [la capa 1 del servicio](https://sigma.madrid.es/hosted/rest/services/SATELITE/PANELES_SOLARES_2026/MapServer/1). La incorporación corresponde al visor y los archivos territoriales. No se cambia el catálogo generado de la API ni el servidor MCP.
