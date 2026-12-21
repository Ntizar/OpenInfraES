# Concesiones de autobús

La capa `corredores-bus` del visor contiene 542 itinerarios de los 32 anexos III aportados del Ministerio de Transportes. No se aportaron C14 ni C20. Cada objeto identifica el archivo, la página física del PDF (la portada es la primera), el título de la cartela y la fase. Una ruta dibujada no acredita servicio vigente, operador ni adjudicación.

Para regenerar la capa con Python, PyMuPDF, shapely y pyproj, ejecutar desde la raíz `python scripts/mapas_corredores.py directorio_de_anexos` con los originales completos. Las huellas de los PDF figuran en el recibo. Se extrae el trazo azul oscuro «Itinerario Ruta» dentro del marco georreferenciado. Se excluyen la leyenda y el resto de itinerarios del corredor. Las coordenadas se obtienen del marco en UTM 30N y se simplifican con tolerancia de 12 m antes de convertirlas a WGS84. La escala y el redondeo del PDF limitan la precisión. No utilizar para navegación.

## Referencias contrastadas

- C01 incluye Bilbao–Castro Urdiales. El [anteproyecto publicado en 2025](https://www.boe.es/buscar/doc.php?id=BOE-B-2025-19523) lo identifica como corredor 8. La [formalización de 2012](https://www.boe.es/buscar/doc.php?id=BOE-B-2012-28165) corresponde al expediente AC-CON-83/2011 (VAC-220), con International Regular Bus Castro, S.L. Es un antecedente.
- C02 incluye Madrid–Valencia. El [anteproyecto de 2025](https://www.boe.es/buscar/doc.php?id=BOE-B-2025-13226) lo identificaba como corredor 12.

Los códigos de archivo no son números de contrato. Quedan por contrastar las adjudicaciones de los proyectos y las condiciones específicas de reutilización. No se incluyen los PDF en el repositorio.

## Relevo de datos vivos

La captura horaria de carburantes intenta el JSON del MITECO y el Excel del Geoportal. Se conserva la última fotografía si faltan provincias, se pierde más del 20 % del recuento nacional de estaciones o de alguno de los dos combustibles principales, o la fecha retrocede. La fecha mostrada procede de la fuente. En la comprobación inicial el JSON devolvió HTTP 503 y el Excel solo incluía cabeceras.

Desplegar el lector compatible de canal_datos antes de consumir el nuevo paquete con provincias. Verificar tras la recuperación del origen que el recibo, las fichas provinciales y el indicador muestran la misma fecha.
