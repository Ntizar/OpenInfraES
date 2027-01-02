# Cribado local de parcelas para P+R en Madrid

Experimento independiente con Python de QGIS 3.40.6. Sin red, instalación del complemento ni registro en el visor o MCP. Usar únicamente ficheros locales de confianza.

Desde este directorio, con PyQGIS disponible en el intérprete:

```sh
/usr/bin/python3 test_pilot.py
/usr/bin/python3 pilot.py 'suelo.gpkg|layername=parcelas' 'transporte.gpkg|layername=accesos' resultado.gpkg --radio 500
```

500 m es un ejemplo configurable. Preparar polígonos de parcelas y puntos de accesos en EPSG:25830, ambos con campo id único y no vacío. Comprobar cobertura más allá del límite del estudio en todo el radio. Registrar fuentes, licencia, año, versión y cobertura junto al resultado. No hay datos reales incluidos.

La capa cribado conserva cada parcela. area_m2 mide superficie bruta. dist_m es la distancia plana mínima entre polígono y punto, cero en el interior. Se usa índice espacial y después distancia exacta. Si hay empate gana el menor id textual. estacion identifica el punto aportado. revisar significa distancia menor o igual a radio_m. fuera_radio conserva estación y distancia nulas. Una cobertura incompleta impide interpretar las ausencias.

La salida requiere un sistema de archivos con enlaces duros. No sobrescribe archivos. Pendientes para el estudio real quedan la red peatonal, población, pendientes, inundabilidad, planeamiento y acceso viario. No usar como dictamen de viabilidad. Antes de integrar, revisar la arquitectura vigente y ejecutar validar.yml.
