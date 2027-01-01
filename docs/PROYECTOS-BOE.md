# Proyectos e inversiones

Piloto histórico accesible desde Más → Proyectos. Fuente AEBOE, [API de sumarios](https://www.boe.es/datosabiertos/api/api.php) y enlaces a los originales. Selección de cinco publicaciones de 2022–2026. Importes en euros según concepto. No sumar versiones, inferir IVA ausente, avance físico ni geometrías.

Para reproducir el radar desde la raíz con Python 3.12:

    python scripts/proyectos_boe.py 2025-06-18 2025-06-20 2026-02-26

Clasificación tentativa por primera regla coincidente. Revisar falsos positivos y omisiones. Se conserva el histórico por identificador BOE y se escribe solo tras completar todas las fechas. Para validar un anuncio, comprobar el original, añadirlo a proyectos.json con entidad y clave oficiales si constan, y ejecutar el script sin argumentos para retirar los validados del radar. Una clave se agrupa solo dentro de la misma entidad. La fecha es la de publicación.

Relevo tras #84. Sin cron ni cambios en Mayimai, API o MCP. Antes de ampliar cobertura, revisar condiciones de reutilización, integrar PLACSP y resolver lotes, tramos y geometrías documentadas. Ejecutar validar.yml antes de fusionar.
