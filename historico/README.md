# Evolución del tráfico por estación

En Aforos se puede buscar VA-17-0 para ver datos desde 1978. Desactivar «Con serie local» permite buscar en todo el inventario y consultar el PDF ministerial si existe. El mapa sitúa el punto en 2022. No se han reconstruido traslados históricos.

Fuente © Ministerio de Transportes, [Mapa de tráfico 2022](https://mapatrafico.mitma.es/2022/), inventario Visor/datos/GIS/estaciones.js e informes Históricos, calzada total. Ver [criterios §5.2](https://mapatrafico.mitma.es/2022/informes/anejos/Criterios.pdf). Mantener atribución y consultar condiciones de reutilización del organismo.

La muestra inicial incluye hasta cuatro estaciones permanentes terminadas en -0 por provincia con ese tipo de código, ordenadas por número ascendente. No es representativa de la red. De 3659 registros hay 170 con serie en 44 provincias, 4445 filas anuales y 4312 IMD positivas. Los 58 años-estación duplicados se marcan sin elegir entre registros. El comparador bloquea intervalos con huecos, duplicados, NC entre extremos, cambios de referencia o total nulo/cero. Ausencia de marca no garantiza continuidad. Los días publicados pueden exceder el año natural y el total histórico puede diferir de la suma por clases. No se corrigen ni se imputan los originales.

## Reproducción

Python 3.10+, Poppler y opcionalmente pyarrow para Parquet. Desde la raíz, con una caché dedicada de textos extraídos que se puede borrar al terminar

```sh
python historico/generar.py --cache /tmp/dgc-textos --descargar --parquet /tmp/dgc.parquet
node historico/test.cjs
python historico/servidor.py
```

La primera orden recorre todo el inventario en serie, registra fallos y reutiliza textos. Omitir --parquet y su ruta para generar solo JSON. Revisar recuentos antes de publicar. Se rechazan pérdidas de años ya guardados. No se suben PDF ni cachés.

El servidor MCP independiente requiere el paquete Python mcp y se conecta por stdio. buscar_aforos pagina el catálogo, serie_aforo lee el paquete e informe_dgc recupera el informe individual si falta localmente. Las dos primeras herramientas son locales. Los fallos de descarga o análisis se devuelven como error. Sin cambios en el servidor desplegado.

Pendientes de relevo la ampliación completa, verificar informes anteriores a 1978, validar Parquet y revisar el diálogo en móvil y escritorio. Esta rama parte de main y no necesita la PR 29.
