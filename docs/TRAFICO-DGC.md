# Mapa de tráfico de la DGC

En el visor principal, abre Tráfico. Selecciona año, estaciones o tramos e IMD (vehículos/día). El gris indica ausencia o valor inválido. Pulsa una geometría para ver los atributos originales, incluidos los vehículos-km de los tramos y los días aforados de las estaciones cuando estén disponibles. GeoJSON incluye los objetos completos que intersectan la ventana, sin recortar ni sumar los tramos.

Fuente © Dirección General de Carreteras, Ministerio de Transportes. [Visor oficial](https://mapadetrafico.transportes.gob.es/). Cada consulta conserva la URL de la capa. Consulta en origen, sin redistribución de paquetes ni licencia propia sobre los datos. Mantener la atribución y consultar las condiciones de reutilización del proveedor.

## Acceso reproducible

Con Node 22 o superior, desde la raíz, para Madrid o para la edición nacional completa

```sh
node trafico-dgc.js 2021 estaciones -3.78,40.36,-3.62,40.49 > madrid.geojson
node trafico-dgc.js 2019 tramos > tramos-2019.geojson
node --test pruebas/test-dgc.cjs
```

La caja usa oeste, sur, este y norte en WGS84. El visor limita cada consulta a 750 tramos o 4500 estaciones y solicita acercar el mapa si excede el límite. La línea de comandos permite una edición completa y necesita memoria para esa colección. Comprobar el código de salida antes de sustituir un archivo válido.

## Relevo desde 90f1363

Se consultaron estaciones y tramos de los siete años en la caja anterior. En 2015 se obtuvieron 20 estaciones y 31 tramos. De 2016 a 2021 se obtuvieron 17 estaciones por año y 29 tramos salvo en 2020, con 30. El servicio MapServer de Fomento se utiliza para 2015–2018 y FeatureServer para 2019–2021. Los nombres de campos cambian según la edición.

Pendientes de contraste con el visor ministerial bloqueado desde el entorno de trabajo las ediciones posteriores y posibles series adicionales. No se modifican los paquetes IMD existentes ni su API/MCP. Falta prueba visual integrada móvil y escritorio.
