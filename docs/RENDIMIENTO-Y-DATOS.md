# OpenInfraES · rendimiento y ampliación del catálogo

## Qué cambia

La búsqueda de puntos consulta celdas de 0,25 grados. Para una vista que cubre gran parte del conjunto sigue usando el recorrido completo. Por encima de 10.000 puntos el índice se prepara por turnos de unos 4 ms, comprobados cada 512 objetos. Mientras se construye, los datos completos siguen disponibles. Las burbujas incluyen un margen de una celda para contar también los puntos al otro lado del borde.

En Node 24, con un millón de puntos sintéticos repartidos uniformemente, 20 consultas locales tardaron 80 ms con el índice listo y 1.201 ms con barrido. Se comprobó igualdad de resultados y orden en 23 vistas. Los tiempos dependen del equipo y excluyen la preparación, la descarga, el análisis de GeoJSON y el dibujo. El primer acceso todavía recorre el conjunto. Esta prueba no mide FPS ni garantiza un millón de marcadores simultáneos en un móvil.

Las 264 capas consultables se distribuyen en 23 grupos. Los alias declarados se cuentan una vez en el catálogo. Las vistas filtradas de plantas, líneas por tensión y superficies de bombeo conservan identidad propia. Las búsquedas aproximadas respetan el grupo elegido. Para estadísticas transversales queda por vincular cada vista con las claves del objeto original antes de sumar.

## Fuentes

El [inventario de revisión](REVISION-FUENTES.md) se regenera con `python scripts/informe_fuentes.py` después de fuentes_visor.py y catalogo.py. El orden común da preferencia al servicio del productor, luego a la oficialidad, la vigencia, la fecha conocida más reciente y la jerarquía. El identificador desempata. La búsqueda semántica puntúa primero la pertinencia. Un portal genérico o un dato elaborado no acreditan el producto original. Los servicios agrupados del IGN conservan los números de capa en el método.

Para nuevas cargas, conservar URL exacta y parámetros, fecha de observación, publicación, descarga, licencia, huella y clave estable. Comparar solo observaciones del mismo indicador, unidad, territorio y periodo. Mantener el histórico de revisiones. Algunas fuentes heredadas siguen rellenando actualizado con fechas de proceso. Hay que revisar sus recibos antes de garantizar la fecha de medición. La clasificación actual ordena resultados y muestra incertidumbre. No sustituye una auditoría de cada registro.

## Candidatos para nuevas capas

Propuestas pendientes de comprobar cobertura, licencia y acceso en el organismo indicado. La frecuencia es la de actualización propuesta para el visor.

| Prioridad | Dato | Productor a consultar | Integración y frecuencia |
|---|---|---|---|
| 1 | Consumo de electricidad por municipio y sector | Distribuidoras y administraciones autonómicas | Código INE, año y sector. Anual, solo agregados publicados |
| 1 | Cobertura de fibra y 5G | Secretaría de Estado de Telecomunicaciones | Municipio, tecnología y año. Anual, separar cobertura de antenas físicas |
| 1 | Accesibilidad de estaciones | Adif, Renfe y operadores metropolitanos | Identificador de estación, acceso y ascensores. Mensual |
| 1 | Disponibilidad de bicicletas públicas | Servicios municipales con GBFS | Estación, capacidad y hora. Cada cinco minutos, caducidad visible |
| 1 | Caudal observado | Confederaciones hidrográficas, SAIH | Estación y hora. Separar observaciones de estimaciones GloFAS |
| 1 | Recogida y tratamiento de residuos urbanos | Entidades locales y MITECO | Municipio, fracción y ejercicio. Anual |
| 2 | Antigüedad y uso del parque edificado | Dirección General del Catastro y catastros forales | Agregar edificios por sección. Anual, sin titulares |
| 2 | Esfuerzo de alquiler | Ministerio de Vivienda e INE | Mostrar renta y alquiler del mismo año y ámbito. Anual |
| 2 | Plazas y cartera de hospitales | Ministerio de Sanidad, Catálogo Nacional de Hospitales | Vincular con centros existentes por código. Anual |
| 2 | Enseñanzas ofertadas en centros docentes | Ministerio de Educación y comunidades autónomas | Código de centro y curso. Anual |
| 2 | Producción agrícola y regadío | Ministerio de Agricultura, ESYRCE | Provincia y cultivo. Anual, sin extrapolar a parcelas |
| 2 | Temperaturas extremas observadas | AEMET OpenData | Estación, día y calidad de la medición. Diaria |
| 3 | Evolución de la ocupación del suelo | IGN, SIOSE | Teselas por edición, comparar solo clases equivalentes |
| 3 | Ruido ambiental estratégico | Administraciones responsables de mapas estratégicos de ruido | Teselas por año y franja, indicar el método |
| 3 | Tráfico de mercancías portuarias | Puertos del Estado | Puerto, mes y tipo de mercancía. Mensual, reutilizar la geometría existente |

## Siguientes pruebas y mejoras

1. Medir en móvil y escritorio el tiempo hasta la primera capa, memoria máxima y percentil 95 de duración de fotogramas durante el mismo recorrido. Incluir Madrid, una zona rural y una costa con varias capas densas.
2. Particionar los GeoJSON más pesados en teselas vectoriales PMTiles por zoom. Conservar la ficha completa bajo demanda y contar en el servidor sobre la geometría original. Validar que cruzar un borde no duplica objetos.
3. Llevar la lectura y agrupación de datos a un Web Worker con buffers transferibles. Cancelar trabajos obsoletos al cambiar el filtro o la vista. Medir memoria antes de permitir más capas simultáneas.
4. Comparar el coste de Canvas y WebGL para puntos densos. Mantener fichas accesibles y controles de teclado. Medir también las colisiones entre capas para evitar que una oculte objetos de otra.
5. Con el proveedor configurado, ejecutar `python scripts/bateria_chat.py --modelo qwen4-35b-a3b`. Registrar aciertos, latencia, llamadas repetidas, uso de herramientas y concordancia de las citas. Una cuota ilimitada no elimina la ventana de contexto del modelo.
