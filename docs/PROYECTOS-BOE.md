# Proyectos e inversiones

Piloto histórico accesible desde Más → Proyectos. Fuente AEBOE, [API de sumarios](https://www.boe.es/datosabiertos/api/api.php) y enlaces a los originales. Selección de cinco publicaciones de 2022–2026. Importes en euros según concepto. No sumar versiones, inferir IVA ausente, avance físico ni geometrías.

Para reproducir el radar desde la raíz con Python 3.12:

    python scripts/proyectos_boe.py 2025-06-18 2025-06-20 2026-02-26

Clasificación tentativa por primera regla coincidente. Revisar falsos positivos y omisiones. Se conserva el histórico por identificador BOE y se escribe solo tras completar todas las fechas. Para validar un anuncio, comprobar el original, añadirlo a proyectos.json con entidad y clave oficiales si constan, y ejecutar el script sin argumentos para retirar los validados del radar. Una clave se agrupa solo dentro de la misma entidad. La fecha es la de publicación.

## Contratación y mapa

Relevo de #85 sobre #84. Canales oficiales 643 y 1044 de PLACSP, los mismos de Mayimai. Selección de obras y CPV 45, 712 a 715. Muestra inicial de 512 versiones de 507 identificadores entre 30/12/2026 y 01/01/2027. Una actualización ATOM no equivale a una obra. No fusionar entre canales, lotes o fuentes sin verificar la correspondencia. Presupuesto en euros sin IVA, nunca adjudicación inferida. Los estados son históricos y no se procesan retiradas ATOM.

    python scripts/proyectos_placsp.py --paginas 3
    python scripts/proyectos_placsp.py archivo.atom historico.zip

El histórico admite ZIP con ficheros ATOM sin extraer al disco. Conserva cada par de identificador y hora UTC. La actualización diaria de main a las 06:35 UTC intenta cubrir los dos últimos días hasta ocho páginas por canal y BOE de ayer excepto domingo. Un fallo detiene la publicación. Requiere Actions con permisos de escritura y rama compatible. Vigilar huecos, volumen de JSON y tiempos. Antes de cargar años completos, particionar el histórico y paginar desde servidor.

El mapa carga [Eurostat GISCO NUTS 2021](https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_20M_2021_4326_LEVL_3.geojson) © EuroGeographics solo en la vista PLACSP. El diccionario español usa NUTS_ID y NUTS_NAME. Solo se pinta RealizedLocation con código NUTS 3. Sin acceso a GISCO quedan los filtros. Revisar condiciones de uso antes de explotación comercial.

MCP es.proyectos.buscar acepta fuente (placsp, boe o radar), buscar, sector, nuts, hito, inicio y limite (máximo 25). Misma selección JSON que el visor. Validar en CI antes de integrar.
