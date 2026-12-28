# Series oficiales del Observatorio

La vista series.html puede servirse como archivo estático. Para reconstruir el corte se necesitan OpenInfraES-Gasto.html de gasto.py y observatorio.html. Usar Python 3.12 con las dependencias de requirements.txt, curl, unzip y mdbtools. Trabajar en una copia limpia de historico/evaluacion. No versionar las bases de datos de entrada.

    python obtener.py
    python flujos.py
    python oferta.py
    python integrar.py
    python comprobar_series.py
    python unir.py

El último paso produce el HTML portátil. Los scripts reutilizan descargas completas por nombre. Guardar una copia de los originales antes de actualizar y retirar la caché en la nueva copia. Los CSV auxiliares de Hacienda empiezan por el año. Los enlaces GTFS e INE son dinámicos. Para otra fecha hay que actualizar los cortes de calendario, etiquetas, periodos y pruebas. Si los feeds ya no cubren la fecha se detiene el proceso. No se actualiza automáticamente en producción.

- Hacienda 2022–24. Solo entidades AA000 con liquidación consolidada. Cada ejercicio usa su población. El 441 se toma una vez por capítulo y no se suman los subprogramas. Los huecos se conservan. Se distingue el cambio de cobertura del cambio nominal en municipios comunes con partida.
- INE, tablas 49359–61. Son estimaciones mensuales en miles, convertidas a unidades. Las series incompletas no se anualizan. Último corte enero–octubre 2026.
- Transportes. Se conserva la zona de origen oficial, evitando dar viajes de la zona a cada municipio. Los tres martes son muestras distintas y la composición administrativa puede variar. Se redondea por origen.
- Renfe Data, CC BY 4.0, subidas y bajadas de 2018. Los códigos de estación se preservan por núcleo. El GTFS de Renfe y el de interurbanos del CRTM se tratan por separado. Las franjas no son una medida de ocupación.
- PSCP de Cataluña. Búsqueda por texto desde 2022, límite 50.000 registros, sin campos personales de adjudicatarios. Se descartan importes sin valor positivo interpretable. Se elige el primer registro por órgano, expediente y lote ordenado por fecha descendente. No hay extrapolación nacional, ni anualización o reparto territorial automático. Revisar la ficha y las modificaciones antes de usar un precio. Los enlaces y consultas se encuentran en obtener.py e integrar.py.
