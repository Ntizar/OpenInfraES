# -*- coding: utf-8 -*-
"""Normaliza el catálogo de fuentes al contrato machine-readable de la auditoría (§08 de la
auditoría v2 de OpenInfraES).

Problemas que resuelve, todos señalados en la auditoría:

  P3  La licencia era un texto suelto («CC-BY-4.0», «ODbL 1.0»). Ahora es un objeto con
      `estado` (si / no / pendiente), que es lo que permite decidir si una capa puede entrar
      en un MCP público. REE, OMIE y Renfe GTFS-RT quedan en **pendiente**: su reutilización
      no está evaluada, y «consultar en vivo» no sustituye a esa evaluación.
  P5  `fuente` mezclaba organismo y producto, y había variantes del mismo organismo
      («I-ReWater HUB (Interreg)» / «… + INE»). Ahora hay `organismo` canónico y `producto`.
  P2  No se distinguía cuándo se midió el dato de cuándo se descargó. Ahora `fecha_dato` y
      `fecha_descarga` son campos separados, y `ttl_segundos` dice cuándo el dato ya no vale.

    python scripts/catalogo.py

Escribe `datos/catalogo.json` (el contrato) sin tocar `fuentes.json` (lo que lee el visor).
"""
import datetime
import json
import re
import os

if __package__:
    from .prioridad import enlace_productor, prioridad
else:
    from prioridad import enlace_productor, prioridad

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")

# --- organismos canónicos (P5): las variantes se pliegan en un solo nombre ---
ORGANISMO = {
    "MITECO": "MITECO", "IGN": "IGN", "REE": "REE", "CSN": "CSN", "ENRESA": "ENRESA",
    "CORES": "CORES", "Enagás": "Enagás", "NAP · MITMA": "MITMA", "MITMA": "MITMA",
    "CIAF · ERA (era-visor)": "MITMA",
    "DGT": "DGT", "AEMET": "AEMET", "EMSC-CSEM": "EMSC-CSEM",
    "OpenStreetMap (red)": "OpenStreetMap", "OpenStreetMap": "OpenStreetMap",
    "I-ReWater HUB (Interreg)": "I-ReWater HUB", "I-ReWater HUB (Interreg) + INE": "I-ReWater HUB",
    "INE · Eurostat GISCO": "INE / Eurostat", "INE · Cifras Oficiales del Padrón": "INE",
    "INE": "INE", "SEPE": "SEPE",
    "Visor Hermes — MITMA": "MITMA",    "Renfe": "Renfe", "OMIE": "OMIE", "Adif": "Adif", "Adif · IDEADIF": "Adif",     "IGME · QAFI": "IGME · QAFI", "IGME": "IGME", "EMODnet": "EMODnet",
    "Copernicus EMS · EFFIS": "Copernicus EMS", "Copernicus EMS": "Copernicus EMS",
    "Puertos del Estado": "Puertos del Estado",
    "Gobierno de Navarra · IDENA": "IDENA",
    # GSEU: proyecto europeo (EuroGeoSurveys) que compila datos de los servicios geológicos
    # nacionales; en España el IGME-CSIC. Agregador, no organismo productor del dato español.
    "GSEU · Geological Service for Europe": "GSEU",
    "Comunidad de Madrid": "Comunidad de Madrid",
    "Ayuntamiento de Madrid · Datos abiertos": "Ayuntamiento de Madrid",
    "Ayuntamiento de Madrid · sigma.madrid.es": "Ayuntamiento de Madrid",
    "EFFIS · Copernicus Emergency Management Service": "Copernicus EMS",
    "Ministerio de Transportes (ArcGIS REST)": "MITMA",
    # Open-Meteo no produce el dato: agrega los modelos ICON (DWD) y GFS (NOAA). Jerarquía 2.
    "Open-Meteo": "Open-Meteo",
    "ANU RE100": "ANU RE100",
    # Oleada 1 (16-dic-2026): ministerios españoles, reutilización Ley 37/2007
    "Ministerio de Vivienda y Agenda Urbana": "MIVAU",
    "Ministerio de Justicia": "Justicia",
    "CNMC": "CNMC",
    "Ministerio de Agricultura, Pesca y Alimentación": "MAPA",
    "MITECO": "MITECO",
    "Guardia Civil (Ministerio del Interior)": "Interior",
    # Oleada datos.gob.es (17-dic-2026): cuatro fuentes estatales y autonómicas
    "Ministerio de Política Territorial y Memoria Democrática": "MPTMD",
    "Gobierno Vasco · Open Data Euskadi": "Gobierno Vasco",
    "Gobierno de Canarias · Datos Abiertos": "Gobierno de Canarias",
    "Cabildo de Tenerife · datos.tenerife.es": "Cabildo de Tenerife",
    # Oleada 23-dic-2026: OpenSky (vuelos, CC BY-NC-SA) y las capas del NAP de Tráfico.
    "OpenSky Network": "OpenSky Network",
    "OpenSky Network · University of Padua": "OpenSky Network",
    "DGT · NAP de Tráfico": "DGT",
    "MITECO · PRTR": "MITECO",
    "CNMC · capacidad de acceso a la red de distribución": "CNMC",
}

# --- licencia en tres estados (P3) ---
#   si        reutilización permitida con atribución
#   pendiente condiciones no evaluadas: NO entra en un MCP público
#   no        prohibida
LICENCIA = {
    "CRTM": ("si", "LDA CRTM · Powered by CRTM · datos explotados", "https://www.crtm.es/licencia-de-uso/"),
    "MITECO": ("si", "Reutilización Ley 37/2007 con atribución",
               "https://www.miteco.gob.es/es/aviso-legal"),
    "IGN": ("si", "CC BY 4.0 · © scne.es", "https://www.ign.es/espmap/notas_leyenda.htm"),
    "CSN": ("si", "CC BY 4.0", "https://www.csn.es"),
    "ENRESA": ("si", "Reutilización Ley 37/2007", "https://www.enresa.es"),
    "CORES": ("si", "Reutilización Ley 37/2007", "https://www.cores.es"),
    "Enagás": ("si", "Reutilización Ley 37/2007", "https://www.enagas.es"),
    "MITMA": ("si", "Ley 37/2007 · NAP", "https://nap.transportes.gob.es"),
    "DGT": ("si", "Reutilización Ley 37/2007", "https://www.dgt.es"),
    "MINHAP": ("si", "Reutilización Ley 37/2007", "https://www.hacienda.gob.es/es-ES/Paginas/AvisoLegal.aspx"),
    "AEMET": ("si", "Reutilización Ley 37/2007", "https://www.aemet.es/es/aviso_legal"),
    "EMSC-CSEM": ("si", "CC BY 4.0", "https://www.emsc-csem.org"),
    # NASA: política de datos abiertos de EOSDIS. FIRMS publica los CSV por región sin clave y
    # pide atribución; no hay tasa ni registro para el uso que hacemos (24 h, ámbito nacional).
    "NASA FIRMS": ("si", "Datos abiertos NASA (FIRMS/LANCE) · atribución «NASA FIRMS»",
                   "https://www.earthdata.nasa.gov/about/esdis/eosdis/data-information-policy"),
    "OpenStreetMap": ("si", "ODbL 1.0 · comparte igual en bases derivadas",
                      "https://opendatacommons.org/licenses/odbl/1-0/"),
    # OpenSky publica los estados bajo CC BY-NC-SA 4.0: no comercial. Es la única capa del
    # visor que no es Ley 37/2007, y así se dice en LICENCIA_POR_CAPA.
    "OpenSky Network": ("si", "CC BY-NC-SA 4.0 · OpenSky Network (no comercial)",
                        "https://opensky-network.org/about/terms-of-service"),
    "I-ReWater HUB": ("si", "CC BY 4.0", "https://i-rewater-hub.com"),
    "OurAirports": ("si", "Dominio público", "https://ourairports.com/faq/"),
    "GDACS — Comisión Europea (JRC)": ("si", "Servicio público de la Comisión Europea · atribución",
                                       "https://www.gdacs.org/About/legal.aspx"),
    "INE": ("si", "Datos abiertos INE con cita", "https://www.ine.es/aviso_legal"),
    # SEPE: portal de datos abiertos propio y aviso legal con la reutilización de la Ley 37/2007.
    # Verificado el 2026-12-01 (200): https://sede.sepe.gob.es/portalSede/es/datos-abiertos/aviso-legal
    "SEPE": ("si", "Datos abiertos SEPE con cita (Ley 37/2007)",
             "https://sede.sepe.gob.es/portalSede/es/datos-abiertos/aviso-legal"),
    "INE / Eurostat": ("si", "INE con cita · Eurostat CC BY 4.0",
                       "https://ec.europa.eu/eurostat/web/main/legal-notice"),
    # Eurostat/GISCO (NUTS): reutilización con atribución (Decisión 2011/833/UE, © Unión Europea).
    "Eurostat GISCO": ("si", "Eurostat/GISCO (© Unión Europea) — reutilización con atribución",
                       "https://ec.europa.eu/eurostat/help/copyright"),
    # REE: el aviso legal §5 tolera publicar en web propia «con fines informativos y no
    # comerciales», pero prohíbe expresamente la reutilización. No es licencia abierta: es un
    # permiso restringido. Se declara «no» para que quede claro que no se puede reutilizar.
    "REE": ("no", "Aviso legal REE §5: uso informativo no comercial permitido; reproducción, "
                   "reutilización y difusión prohibidas sin autorización escrita",
            "https://www.ree.es/es/aviso-legal"),
    "OMIE": ("pendiente", "Sin cláusula de reutilización identificada para los datos publicados",
             "https://www.omie.es/es/aviso-legal"),
    "IGME": ("si", "Reutilización Ley 37/2007", "https://www.igme.es"),
    # QAFI v4 va con CC BY-SA 4.0, no con la reutilización genérica del IGME: compartir igual.
    "IGME · QAFI": ("si", "CC BY-SA 4.0 · compartir igual (atribuir a IGME-CSIC / QAFI)",
                    "https://info.igme.es/qafi/Disclaimer.aspx"),
    "Open-Meteo": ("si", "CC BY 4.0 · atribuir a Open-Meteo y al modelo (ICON/GFS)",
                   "https://open-meteo.com/en/license"),
    "EMODnet": ("si", "CC BY 4.0", "https://emodnet.ec.europa.eu/en/legal-notice"),
    "Puertos del Estado": ("si", "CC BY 4.0 · Puertos del Estado",
                           "https://www.idee.es/csw-codsi-idee/srv/api/records/spa_puertos_estado"),
    "IDENA": ("si", "CC BY 4.0 · Gobierno de Navarra", "https://idena.navarra.es/"),
    "Comunidad de Madrid": ("si", "CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/legalcode.es"),
    "Ayuntamiento de Madrid": ("si", "Reutilización Ley 37/2007 · Ayto. de Madrid",
                               "https://sigma.madrid.es/"),
    "Adif": ("si", "CC BY 4.0 según ficha de datos.gob.es",
             "https://datos.gob.es/es/catalogo/e0dat0002-wfs-de-la-red-de-transporte-ferroviario-de-adif"),
    # Verificado por la API CKAN de data.renfe.com: el conjunto 'ubicacion-vehiculos' declara
    # license_id CC-BY-4.0 y su recurso es exactamente gtfsrt.renfe.com/vehicle_positions.pb.
    # El aviso legal de renfe.com/viajeros NO rige este feed: va por el portal de datos.
    "Renfe": ("si", "CC BY 4.0 (feed vehicle_positions de data.renfe.com; citar «Origen: Renfe Operadora»)",
              "https://data.renfe.com/dataset/ubicacion-vehiculos"),
    # Copernicus: política de datos abiertos del programa (Reg. UE 2021/696), atribución obligatoria.
    "Copernicus EMS": ("si", "Copernicus: reutilización libre con atribución (© Unión Europea, "
                             "Copernicus EMS · EFFIS)",
                       "https://www.copernicus.eu/en/legal-notice"),
    # ANU RE100: el código PHES_Searching es GPL-3.0, pero el dataset del atlas no publica
    # licencia de reutilización. Se declara pendiente hasta que ANU responda; no entra en MCP público.
    "ANU RE100": ("pendiente", "Sin licencia de reutilización publicada para el dataset; "
                              "el código PHES_Searching es GPL-3.0. Confirmar con ANU.",
                  "https://re100.eng.anu.edu.au/pumped_hydro_atlas/"),
    # Oleada 1 (16-dic-2026): ministerios españoles — reutilización Ley 37/2007 con atribución
    "MIVAU": ("si", "Reutilización Ley 37/2007 · Ministerio de Vivienda y Agenda Urbana",
              "https://www.mivau.gob.es/es-ES/Transparencia/Paginas/Aviso-legal.aspx"),
    "Justicia": ("si", "Reutilización Ley 37/2007 · Ministerio de Justicia",
                 "https://www.mjusticia.gob.es/es/Portal/Paginas/Aviso-Legal.aspx"),
    "CNMC": ("si", "Reutilización Ley 37/2007 · CNMC", "https://www.cnmc.es/aviso-legal"),
    "MAPA": ("si", "Reutilización Ley 37/2007 · Ministerio de Agricultura, Pesca y Alimentación",
             "https://www.mapa.gob.es/es/aviso-legal/"),
    "Interior": ("si", "Reutilización Ley 37/2007 · Ministerio del Interior / Guardia Civil",
                 "https://www.guardiacivil.es/es/web/guardia-civil/aviso_legal/index.html"),
    # Oleada datos.gob.es (17-dic-2026)
    "MPTMD": ("si", "Reutilización Ley 37/2007 · Ministerio de Política Territorial y Memoria Democrática",
              "https://mptmd.gob.es/portal/footer/nota_legal"),
    # Open Data Euskadi: datos.gob.es declara CC BY 4.0; su información legal remite a la licencia
    # de la ficha (CC BY 4.0 o reutilización).
    "Gobierno Vasco": ("si", "CC BY 4.0 · Open Data Euskadi",
                       "https://creativecommons.org/licenses/by/4.0/deed.es"),
    # Aviso legal de datos.canarias.es: CC BY 4.0 salvo que la ficha diga otra cosa.
    "Gobierno de Canarias": ("si", "CC BY 4.0 · Gobierno de Canarias",
                             "https://datos.canarias.es/portal/aviso-legal-y-condiciones-de-uso/"),
    # Términos de uso de datos.tenerife.es: reutilización en CC0.
    "Cabildo de Tenerife": ("si", "CC0 1.0 · datos.tenerife.es",
                            "https://datos.tenerife.es/es/terminos-de-uso"),
    # GSEU: dataset de Zenodo con licencia CC BY 4.0 declarada en el propio registro
    # (https://zenodo.org/records/15234833); los datos de España son del IGME-CSIC.
    "GSEU": ("si", "CC BY 4.0 · GSEU (Geological Service for Europe); datos de España: IGME-CSIC",
             "https://creativecommons.org/licenses/by/4.0/"),
}

# --- frescura (P2): el TTL lo define la fuente, no la comodidad del servidor ---
TTL = {
    "corredores-bus": (31536000, "revisión anual del proyecto", "foto"),
    "puertos-zonas": (2592000, "mensual", "foto"),
    "navarra-eolicos": (604800, "semanal", "foto"),
    "mad-carga": (2592000, "mensual", "foto"),
    "mad-pmr": (2592000, "mensual", "foto"),
    "mad-acusticos": (2592000, "mensual", "foto"),
    "mad-demanda": (2592000, "mensual", "foto"),
    "mad-ornamentales": (31536000, "anual", "foto"),
    "mad-parques": (31536000, "anual", "foto"),
    "mad-bici": (31536000, "anual", "foto"),
    "mad-peatones": (31536000, "anual", "foto"),
    "mad-tanques": (31536000, "anual", "foto"),
    "ines-laminar": (31536000, "anual", "foto"),
    "ines-eolica": (31536000, "anual", "foto"),
    "ines-cauces": (31536000, "anual", "foto"),
    "ines-masa": (31536000, "anual", "foto"),
    "ines-carcavas": (31536000, "anual", "foto"),
    "vias-pecuarias-2024": (31536000, "anual", "foto"),
    "igme-lodos-2002": (31536000, "anual", "foto"),
    "iepnb-erosionpotencialniveles": (31536000, "anual", "foto"),
    "iepnb-factorlsniveles": (31536000, "anual", "foto"),
    "iepnb-factorrniveles": (31536000, "anual", "foto"),
    "iepnb-fragilidad": (31536000, "anual", "foto"),
    "iepnb-suelosesqueleticos": (31536000, "anual", "foto"),
    "iepnb-frec-incend-1996-2005": (31536000, "anual", "foto"),
    "iepnb-frec-incend-2006-2015": (31536000, "anual", "foto"),
    "iepnb-hum-turb-bcam2": (31536000, "anual", "foto"),
    "iepnb-zonas-ecosistemas-urbanos-b1": (31536000, "anual", "foto"),
    "iepnb-propiedad-montes-2025": (31536000, "anual", "foto"),
    "madrid-semaforos": (2592000, "mensual", "foto"),
    # El parte hidrológico es semanal, pero el agregador lo verifica cada 2-3 semanas
    # (v1.8.5 → v1.8.6 en 13 días). Con TTL semanal salía caducada llevando el dato más
    # fresco que existe en el manifest: el TTL lo marca la fuente, no el boletín.
    "embalses": (2592000, "quincenal (el agregador verifica el parte cada 2-3 semanas)", "foto"),
    "omie_precio": (3600, "cada subasta (≈13:00)", "vivo"),
    "ree_vivo": (300, "5 minutos", "vivo"),
    "clima-temperatura": (900, "15 minutos (modelo)", "vivo"),
    "clima-viento": (900, "15 minutos (modelo)", "vivo"),
    "entsoe_mix": (900, "15 minutos", "vivo"),
    "esios_prevision": (21600, "6 horas", "vivo"),
    "aemet_avisos": (3600, "cada hora", "vivo"),
    # Los avisos de AEMET son mapas que se repasan, no dato horario: el del 13-12 llevaba
    # tres días y salía caducada con un TTL de una hora.
    "aemet-zonas": (604800, "semanal (AEMET repasa los avisos)", "foto"),
    # acumulativa por VENTANA: el fichero trae los N últimos días, así que su TTL es la ventana.
    # Con 30 minutos salía «caducada» todos los días por llevar un sismo de anteayer, que es
    # justo lo que la capa quiere enseñar.
    "sismos": (604800, "acumulativa (ventana de 7 días)", "vivo"),
    "portus-estaciones": (10800, "cada hora · último valor medido", "vivo"),
    "portus-sst": (172800, "diaria (imagen satelital con 1 día de retardo)", "vivo"),
    "dgt-camaras": (600, "10 minutos", "foto"),
    "dgt-incidencias": (300, "5 minutos", "vivo"),
    # El dato es tan fresco como la última captura del cron vivo (:42 cada hora). Con TTL
    # de 2 minutos estaba caducada entre capturas, que es justo lo que quiere decir «vivo».
    "gtfsrt": (3600, "cada hora (cron vivo :42)", "vivo"),
    "carburantes": (86400, "consulta horaria (MITECO)", "foto"),
    # Estructuras de la RCE: el inventario del MITMA cambia con las obras, no cada día.
    "tuneles-rce": (2592000, "mensual", "foto"),
    "puentes-rce": (2592000, "mensual", "foto"),
    # Patrimonio y equipamientos del IGN: cambian con las declaraciones y las obras, no a diario.
    "patrimonio-ign": (2592000, "mensual", "foto"),
    "sanidad-ign": (2592000, "mensual", "foto"),
    "residencias-ign": (2592000, "mensual", "foto"),
    "depositos-ign": (2592000, "mensual", "foto"),
    # Ciudad y servicios: detalle urbano del mismo servicio SignA. Es foto mensual, no dato vivo.
    "ciudad-aparcamientos": (2592000, "mensual", "foto"),
    "ciudad-cementerios": (2592000, "mensual", "foto"),
    "ciudad-zonas-verdes": (2592000, "mensual", "foto"),
    "ciudad-deportivas": (2592000, "mensual", "foto"),
    "ciudad-comercio": (2592000, "mensual", "foto"),
    "ciudad-ferias": (2592000, "mensual", "foto"),
    "ciudad-recreo": (2592000, "mensual", "foto"),
    "ciudad-docencia": (2592000, "mensual", "foto"),
    "ciudad-antenas": (2592000, "mensual", "foto"),
    "ciudad-mineria": (2592000, "mensual", "foto"),
    "ciudad-singulares": (2592000, "mensual", "foto"),
    "ciudad-logistica": (2592000, "mensual", "foto"),
    "ciudad-ciencia": (2592000, "mensual", "foto"),
    "ciudad-acuicultura": (2592000, "mensual", "foto"),
    "alojamiento-ign": (31536000, "anual", "foto"),
    "ocio-ign": (31536000, "anual", "foto"),
    "cimas-ign": (31536000, "anual", "foto"),
    "sierras-ign": (31536000, "anual", "foto"),
    "vias-verdes": (31536000, "anual", "foto"),
    "caminos-santiago": (31536000, "anual", "foto"),
    "cable-ign": (31536000, "anual", "foto"),
    "ferris-ign": (31536000, "anual", "foto"),
    "aviacion-ligera": (31536000, "anual", "foto"),
    "plantas": (2592000, "mensual", "foto"),
    "ine-provincias": (31536000, "anual (padrón)", "foto"),
    "ine-ccaa": (31536000, "anual (padrón)", "foto"),
    "ine-densidad": (31536000, "anual (padrón)", "foto"),
    "ine-paro": (7776000, "trimestral (EPA)", "foto"),
    # Censo de Población: la ocupación por rama se publica una vez al año.
    "tejido-productivo": (31536000, "anual (Censo de Población)", "foto"),
    # Viviendas turísticas: el INE publica trimestralmente; se refresca con el cron mensual.
    "vivienda-turistica": (7776000, "trimestral (INE)", "foto"),
    # Paro registrado: el SEPE publica un fichero al mes. Un dato de hace dos meses ya no vale
    # para decidir, así que caduca a los 35 días y el cron mensual lo renueva.
    "paro-registrado": (3024000, "mensual (SEPE)", "foto"),
    "aeropuertos": (604800, "semanal", "foto"),
    # OTLE: anual (último año cerrado); el cron semanal prueba si ya está el año nuevo
    "otle-aeropuertos": (31536000, "anual (OTLE)", "foto"),
    "otle-puertos": (31536000, "anual (OTLE)", "foto"),
    "alertas-gdacs": (10368000, "acumulativa (ventana de 120 días)", "foto"),
    # era-visor: los informes se publican cuando la CIAF/ERA los emite; el repo se actualiza a golpe
    "accidentes-ferroviarios": (2592000, "mensual (repositorio era-visor)", "foto"),
    # OGC API Features del MITECO: inventarios que se actualizan con cada planificación
    "aforos": (7776000, "trimestral", "foto"),
    "canales-miteco": (7776000, "trimestral", "foto"),
    "calidad-aire-estaciones": (7776000, "trimestral", "foto"),
    "masas-subterraneas": (31536000, "por ciclo de planificación (6 años)", "foto"),
    "dpmt": (31536000, "por deslinde aprobado", "foto"),
    # Caminos Naturales y DOP/IGP: inventarios de planificación, se revisan por año.
    "caminos-naturales": (31536000, "anual (planificación)", "foto"),
    "caminos-naturales-poi": (31536000, "anual (planificación)", "foto"),
    "denominaciones-origen": (31536000, "anual (registro de la UE)", "foto"),
    # IGN · SignA: figuras de proteccion y red fluvial oficial. Cambian cuando se declara un
    # parque o se revisa el MTN, no cada dia; se refrescan con el cron semanal.
    "espacios-protegidos": (7776000, "trimestral", "foto"),
    "red-natura": (7776000, "trimestral", "foto"),
    # EFFIS revisa el histórico con retraso: lo que caduca no es la fecha del incendio (un incendio
    # de 2019 sigue siendo cierto), es el snapshot. A los 90 días sin volver a pedirlo, se declara.
    "incendios-effis": (7776000, "trimestral", "foto"),
    # FIRMS publica cada hora escasa; el CSV es de las últimas 24 h y se mueve rápido.
    "incendios-activos": (10800, "3 horas", "vivo"),
    # El ICA se reescribe cada hora en ica.miteco.es, pero el boletín llega con retraso y la
    # captura del cron vivo es horaria: una hora de TTL la dejaba caducada casi todo el día.
    # Seis horas cubren boletín más captura sin fingir frescura.
    "calidad-aire-vivo": (21600, "6 horas (boletín ICA + captura del cron)", "vivo"),
    # OSM de paradas: cambia poco y cuesta mucho bajarlo (una consulta por ciudad).
    "paradas-autobus": (7776000, "trimestral", "foto"),
    "estaciones-autobus": (7776000, "trimestral", "foto"),
    # El Inventario de Zonas Húmedas se revisa por lustros: caducidad larga y sin prisa.
    "humedales": (31536000, "anual", "foto"),
    # OSM cambia despacio en esto: una autopista no se libera todos los días.
    "peajes": (2592000, "mensual", "foto"),
    "peajes-cabinas": (2592000, "mensual", "foto"),
    # QAFI se revisa por versiones (v4), no por meses: una falla no cambia de tasa cada trimestre.
    "fallas-qafi": (31536000, "anual (por versión)", "foto"),
    "rios-mtn": (7776000, "trimestral", "foto"),
    "presas": (7776000, "trimestral", "foto"),
    # Estudio 02 de la ERESEE 2020 (PDF de dic-2018): documento cerrado, no se rehace.
    "demanda-calefaccion": (315360000, "estudio cerrado (ERESEE 2020, dic-2018)", "foto"),
    "demanda-calef-vivienda": (315360000, "estudio cerrado (ERESEE 2020, dic-2018)", "foto"),
    "superficie-media-vivienda": (315360000, "estudio cerrado (ERESEE 2020, dic-2018)", "foto"),
    "equipamiento-vivienda-provincia": (315360000, "censo cerrado (INE, Censo 2021)", "foto"),
    "equipamiento-vivienda-municipios": (315360000, "censo cerrado (INE, Censo 2021)", "foto"),
    # Oleada datos.gob.es (17-dic-2026): histórico o foto fechada.
    "fosas-guerra-civil": (315360000, "histórico (Mapa de Fosas, se actualiza con las exhumaciones)", "foto"),
    "bombardeos-euskadi": (315360000, "histórico cerrado (Guerra Civil)", "foto"),
    "cofradias-pescadores-canarias": (315360000, "edición de septiembre de 2022", "foto"),
    "comarcas-vina-tenerife": (315360000, "anual (zonas de cultivo del Cabildo)", "foto"),
    # --- Oleada 23-dic-2026: las 10 capas de fuentes originales (CNMC, NAP DGT, PRTR, AEMET,
    # OpenSky). Cada una con el ritmo REAL del organismo, no el del cron: la CNMC publica
    # capacidad al cierre de cada periodo; el NAP DGT lo repasa cuando cambia el inventario;
    # AEMET reescribe sus conjuntos varias veces al día; OpenSky es una fotografía cada 5 min.
    # Van aquí y no a TTL_PREFIJOS porque `dgt-` ya existe y pondría «trimestral (DGT,
    # electrolineras)» a las cinco capas del NAP, que no son eso.
    "cnmc-capacidad-distribucion": (15552000, "semestral (la CNMC publica capacidad por periodo)", "foto"),
    "cnmc-demanda-distribucion": (15552000, "semestral (la CNMC publica demanda por periodo)", "foto"),
    "dgt-zbe": (2592000, "mensual (la DGT repasa las zonas publicadas)", "foto"),
    "dgt-radares": (7776000, "trimestral (inventario del NAP de Tráfico)", "foto"),
    "dgt-tramos-invive": (7776000, "trimestral (inventario del NAP de Tráfico)", "foto"),
    "dgt-tramos-tefiva": (7776000, "trimestral (inventario del NAP de Tráfico)", "foto"),
    "dgt-tramos-riesgo-motos": (7776000, "trimestral (inventario del NAP de Tráfico)", "foto"),
    "prtr-emisiones-electricas": (31536000, "anual (el PRTR cierra cada campaña de emisión)", "foto"),
    # AEMET: las tres son el último estado de un conjunto que se reescribe a lo largo del día.
    "aemet-estaciones": (86400, "diaria (AEMET reescribe udat varias veces al día)", "vivo"),
    "crtm-esm24": (31536000, "edición 2024 · encuesta", "foto"),
    "aemet-playas": (86400, "diaria (AEMET reescribe las playas cada día)", "vivo"),
    "aemet-municipios": (86400, "diaria (AEMET reescribe la predicción cada día)", "vivo"),
    # OpenSky es la capa más viva del visor: una fotografía de los vuelos de ese instante.
    "opensky-vuelos": (3600, "cada hora (cron vivo :42)", "vivo"),
}

TTL_DEFECTO = (2592000, "mensual o inferior", "foto")

# --- DATA-004 (16-dic-2026): las 90 que vivían del defecto de 30 días, ahora con TTL
# puesto por grupo. Regla: el ritmo REAL del organismo, no el del cron. El defecto queda
# solo para lo que todavía nadie ha mirado, y ttl_declarado dice cuál es cuál.
TTL_PREFIJOS = {
    "crtm-": (2592000, "revisión mensual", "foto"),
    # Visor Hermes del MITMA: vistas sobre datos propios del Ministerio; se refrescan a golpe.
    "hermes-": (2592000, "mensual (visor Hermes MITMA)", "foto"),
    # DANA de octubre de 2024: foto del estado de la red, no cambia.
    "dana-": (31536000, "anual (foto DANA 2024)", "foto"),
    # ANU RE100: atlas académico de bombeo, se publica una vez.
    "phes": (31536000, "anual (atlas académico ANU RE100)", "foto"),
    # Divisiones administrativas de Madrid: los barrios no se mueven.
    "madrid-aparcamientos-": (2592000, "revisión mensual", "foto"),
    "madrid-": (31536000, "anual (divisiones administrativas de Madrid)", "foto"),
    # DGT: datos abiertos que crecen con electrolineras y paneles.
    "dgt-": (7776000, "trimestral (DGT)", "foto"),
    "euskadi-camaras": (7776000, "trimestral (DGT Euskadi)", "foto"),
    "sct-camaras": (7776000, "trimestral (DGT SCT)", "foto"),
    # I-ReWater: dataset de proyecto.
    "irewater-": (31536000, "anual (I-ReWater HUB)", "foto"),
    # Redes MITMA: cambian con las obras y las renovaciones de oferta.
    "nap-": (7776000, "trimestral (MITMA, red ferroviaria)", "foto"),
    "estaciones-": (7776000, "trimestral (MITMA)", "foto"),
    "terminales-": (7776000, "trimestral (MITMA, aeropuertos y puertos)", "foto"),
    "puertos-": (7776000, "trimestral (MITMA, puertos)", "foto"),
    "pistas-": (7776000, "trimestral (MITMA, aeropuertos)", "foto"),
    "intermodales": (7776000, "trimestral (MITMA)", "foto"),
    "carreteras": (7776000, "trimestral (MITMA, red carretera)", "foto"),
    "adif-": (7776000, "trimestral (Adif, red y obras)", "foto"),
    "piservi-": (7776000, "trimestral (Adif, instalaciones de servicio)", "foto"),
    # Perfiles municipales MITECO: corte 2023, se renuevan con el censo.
    "perfil-": (31536000, "anual (perfil municipal MITECO, corte 2023)", "foto"),
    "gis-": (31536000, "anual (MITECO, SIG por demarcación)", "foto"),
    "inundacion-": (31536000, "anual (MITECO, planes de inundación)", "foto"),
    "demarcaciones": (31536000, "anual (MITECO, demarcaciones hidrográficas)", "foto"),
    # Nitratos y vertidos: el OGC API de MITECO se actualiza con cada planificación.
    "nitratos": (7776000, "trimestral (MITECO, OGC API aguas)", "foto"),
    "vertidos": (7776000, "trimestral (MITECO, OGC API aguas)", "foto"),
    # Indicadores INE: el IPC es mensual, el resto trimestral.
    "ine-ipc": (2592000, "mensual (IPC)", "foto"),
    "ine-": (7776000, "trimestral (indicadores INE)", "foto"),
    "municipios": (31536000, "anual (padrón municipal)", "foto"),
    "deuda-": (31536000, "anual (MINHAP, deuda municipal)", "foto"),
    "trafico-estaciones": (31536000, "anual (Cabildo/CCAA, puntos de tráfico)", "foto"),
    # IGN: capas sobre BTN, que se descargan por tandas.
    "edar": (7776000, "trimestral (IGN, estaciones depuradoras)", "foto"),
    "faros": (7776000, "trimestral (IGN)", "foto"),
    "nucleos": (7776000, "trimestral (IGN, núcleos de población)", "foto"),
    # OSM: se refresca con cada consulta Overpass.
    "etap": (7776000, "trimestral (OSM, extracto de transporte)", "foto"),
    "gasgen": (7776000, "trimestral (OSM)", "foto"),
    "hidro": (7776000, "trimestral (OSM)", "foto"),
    "resto": (7776000, "trimestral (OSM)", "foto"),
    # SEPE: contratos registrados, estadística mensual.
    "contratos-": (2592000, "mensual (SEPE, contratos registrados)", "foto"),
    # Las últimas ocho de la lista del 16-dic: sin estos prefixos, el defecto las cazaba.
    "puertos": (7776000, "trimestral (MITMA, puertos)", "foto"),
    "agua-conducciones": (7776000, "trimestral (conductos de agua)", "foto"),
    "canales": (7776000, "trimestral (canales de navegación)", "foto"),
    "ciclismo-": (7776000, "trimestral (OSM, red ciclista)", "foto"),
    "clima-": (31536000, "anual (normales climáticas)", "foto"),
    "clima": (31536000, "anual (normales climáticas)", "foto"),
    "trafico-": (31536000, "anual (aforos de tráfico)", "foto"),
    # Geología y suelos 1:1.000.000 (IGME / IGN, dic-2026): mapas de referencia; se editan
    # por décadas, no por campaña. TTL anual para que no salgan como caducados.
    "geologia-": (31536000, "anual (IGME, mapa geológico 1:1.000.000)", "foto"),
    "permeabilidad-": (31536000, "anual (IGME, permeabilidad 1:1.000.000)", "foto"),
    "karst-": (31536000, "anual (IGME, karst 1:1.000.000)", "foto"),
    "arcillas-": (31536000, "anual (IGME, arcillas expansivas 1:1.000.000)", "foto"),
    "lugares-interes-": (31536000, "anual (IGME, IELIG)", "foto"),
    "movimientos-terreno": (31536000, "anual (IGME, BDMOVES)", "foto"),
    "suelos-": (31536000, "anual (IGN, mapa de suelos 1:1.000.000)", "foto"),
    # GSEU 2024: publicación cerrada (v1 de 17-abr-2025); no hay tanda anual. TTL de 10 años
    # para que no salga caducada: si algún día publican un v2, lo cazará la revisión.
    "mineria-crm": (315360000, "estudio cerrado (GSEU 2024, publicado 17-abr-2025)", "foto"),
}

# Capas que publican una VENTANA de los N últimos días, no una foto: la «fecha del dato» de esos
# ficheros es la del evento más viejo de la ventana, y tomarla como edad del fichero lo declara
# viejo el primer día. Para ellas la fecha del dato es la de descarga (la ventana entra hasta hoy).
VENTANA = {"sismos": 7}

# JERARQUIA de la fuente. David: «dar mas valor a los datos oficiales que a los no oficiales».
#   1  organismo que PRODUCE el dato (INE, MITECO, REE, Adif, DGT, AEMET, IGN, CSN...)
#   2  organismo oficial que AGREGA o publica el de otro (NAP, Eurostat, MITMA)
#   3  comunitario / no oficial (OpenStreetMap). Vale, pero no manda cuando hay oficial.
JERARQUIA = {
    "Ministerio de Transportes y Movilidad Sostenible": 1,
    "CRTM": 1,
    "INE": 1, "INE / Eurostat": 1, "MITECO": 1, "REE": 1, "Adif": 1, "DGT": 1,
    "AEMET": 1, "IGN": 1, "CSN": 1, "ENRESA": 1, "CORES": 1, "Enagás": 1,
    "I-ReWater HUB": 1, "OMIE": 1, "Renfe": 1, "EMSC-CSEM": 2,
    "Copernicus EMS": 1,
    "MITMA": 2, "EMODnet": 2, "IGME · QAFI": 1, "IGME": 1, "OpenStreetMap": 3, "Open-Meteo": 2,
    "Puertos del Estado": 1,
    "Comunidad de Madrid": 1, "IDENA": 1, "Ayuntamiento de Madrid": 1, "ANU RE100": 1,
    "MPTMD": 1, "Gobierno Vasco": 1, "Gobierno de Canarias": 1, "Cabildo de Tenerife": 1,
    "GSEU": 2,
}
ETIQUETA_JERARQUIA = {1: "organismo productor", 2: "organismo agregador", 3: "fuente comunitaria"}


# capa -> fichero en datos/ (para saber cuanto pesa lo que se descarga)
def rutas_del_visor():
    """id -> ruta del fichero, leida de index.html. El nombre no siempre coincide con el id
    (`embalses` vive en `embalses.geojson` pero `adif-tramos` en `adif_tramos.geojson`), asi que
    adivinar por el id falla; la ruta real esta declarada en la capa."""
    html = open(os.path.join(RAIZ, "index.html"), encoding="utf-8").read()
    ini = html.index("const CAPAS = [")
    fin = html.index("];", ini)
    bloque = html[ini:fin]
    salida = {}
    for m in re.finditer(r'id:"([a-z0-9\-_]+)"', bloque):
        resto = bloque[m.end():m.end() + 700]
        f = re.search(r'fichero:"([^"]+)"', resto)
        if f:
            salida[m.group(1)] = f.group(1)
    return salida


RUTAS = rutas_del_visor()


def fichero_de(cid):
    f = RUTAS.get(cid)
    if f:
        ruta = os.path.join(RAIZ, f.replace("/", os.sep))
        if os.path.exists(ruta):
            return ruta
    for ext in (".geojson", ".json"):
        for nombre in (cid.replace("-", "_"), cid):
            ruta = os.path.join(DATOS, nombre + ext)
            if os.path.exists(ruta):
                return ruta
    return None


def tamano(cid):
    ruta = fichero_de(cid)
    if not ruta:
        return None, None
    b = os.path.getsize(ruta)
    return b, round(b / 1024.0, 1)


def vigencia(dato, descarga, ttl, ahora=None):
    """Los capturadores en UTC también escriben horas sin sufijo."""
    utc = datetime.timezone.utc
    ahora = ahora or datetime.datetime.now(utc)
    for valor in (dato, descarga):
        if not valor:
            continue
        try:
            fecha = datetime.datetime.fromisoformat(str(valor))
        except ValueError:
            try:
                fecha = datetime.datetime.strptime(str(valor), "%d/%m/%Y %H:%M:%S")
            except ValueError:
                continue
        if not fecha.tzinfo:
            fecha = fecha.replace(tzinfo=utc)
        edad = ahora - fecha
        if ttl < 86400 and len(str(valor)) <= 10:
            if edad.days > 0 and (edad.days - 1) * 86400 >= ttl:
                return edad.days, True
            continue
        return edad.days, edad.total_seconds() > ttl
    return None, None


def hoy_iso():
    return datetime.date.today().isoformat()


def normaliza_organismo(bruto):
    if not bruto:
        return "sin declarar"
    if bruto in ORGANISMO:
        return ORGANISMO[bruto]
    # variantes con sufijo: «REE · Registro administrativo…», «INE (padrón)»
    for clave in ORGANISMO:
        if bruto.startswith(clave) or clave in bruto:
            return ORGANISMO[clave]
    if bruto.startswith("INE"):
        return "INE"
    if "REE" in bruto:
        return "REE"
    return bruto


JERARQUIA.update({"ICAEN": 1, "Confederación Hidrográfica del Segura": 1, "MAPA": 1})
LICENCIA_POR_CAPA = {
    "segura-uda": ("si", "CC BY 3.0 ES · CH Segura", "https://creativecommons.org/licenses/by/3.0/es/"),
    "electricidad-municipal-icaen": ("si", "Generalitat de Catalunya · atribución ICAEN", "https://administraciodigital.gencat.cat/ca/dades/dades-obertes/informacio-practica/llicencies/"),
    **{"madrid-aparcamientos-"+k: ("si", "CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/") for k in ("pr", "pub", "par")},
    "crtm-esm24": ("pendiente", "LDA CRTM para ZT84 · comprobar reutilización de las tablas ESM24",
                   "https://www.crtm.es/licencia-de-uso/"),
    # Portus (FAQ e informes INT_1..3 del Banco de Datos): «solo autoriza el uso de los datos para
    # el propósito específico de la descarga y, en ningún caso, se permite la transferencia de los
    # datos a terceros». Se publica con marca de restringida por decisión de David (21-12-2026),
    # igual que REE. La SST es imagen que sirve Portus: no se copia, pero es el mismo dato.
    "portus-estaciones": ("no", "Restringida · Puertos del Estado (uso personal, sin transferencia a terceros)",
                          "https://www.puertos.es/servicios/oceanografia/faqs"),
    "portus-sst": ("no", "Restringida · Puertos del Estado / INTA · STERNA (imagen servida por Portus)",
                   "https://www.puertos.es/servicios/oceanografia/faqs"),
    # La fuente es un compuesto de dos administraciones con licencias propias; resolverlo por
    # organismo no sirve porque el string cambia cada año (lleva el año del dato dentro).
    "trafico-estaciones": ("si", "Cabildo de Tenerife CC0/CC-BY · Generalitat de Catalunya "
                                 "(llicència oberta d'ús d'informació)",
                           "https://datos.tenerife.es/es/terminos-de-uso"),
    # Estudio 02 de la ERESEE 2020 (PDF de MITMA); la fuente se pliega en MITMA y su licencia de
    # cabecera habla del NAP, que no es este dato.
    "demanda-calefaccion": ("si", "Reutilización Ley 37/2007 · MITMA (ERESEE 2020)",
                            "https://www.mitma.gob.es/el-ministerio/planes-estrategicos/estrategia-a-largo-plazo-para-la-rehabilitacion-energetica-en-el-sector-de-la-edificacion-en-espana"),
    "demanda-calef-vivienda": ("si", "Reutilización Ley 37/2007 · MITMA (ERESEE 2020)",
                               "https://www.mitma.gob.es/el-ministerio/planes-estrategicos/estrategia-a-largo-plazo-para-la-rehabilitacion-energetica-en-el-sector-de-la-edificacion-en-espana"),
    "equipamiento-vivienda-provincia": ("si", "Reutilización Ley 37/2007 · INE (Censo 2021)",
                               "https://www.ine.es/ss/Satellite?c=Page&cid=1254735850528&p=1254735850528&pagename=ProductosYServicios%2FAYSLayout"),
    "equipamiento-vivienda-municipios": ("si", "Reutilización Ley 37/2007 · INE (Censo 2021)",
                               "https://www.ine.es/ss/Satellite?c=Page&cid=1254735850528&p=1254735850528&pagename=ProductosYServicios%2FAYSLayout"),
    "superficie-media-vivienda": ("si", "Reutilización Ley 37/2007 · MITMA (ERESEE 2020)",
                                  "https://www.mitma.gob.es/el-ministerio/planes-estrategicos/estrategia-a-largo-plazo-para-la-rehabilitacion-energetica-en-el-sector-de-la-edificacion-en-espana"),
    # Adif cuelga su licencia por organismo de la ficha de datos.gob.es del WFS de la red
    # (CC BY 4.0), pero el portal PISERVI tiene aviso legal propio y no declara reutilización:
    # se deja pendiente hasta que Adif conteste, aunque el dato sea de publicación obligatoria.
    "piservi-instalaciones": ("pendiente",
                              "Sin cláusula de reutilización publicada (aviso legal de adif.es); "
                              "datos publicados por obligación de la Directiva (UE) 2012/34 y "
                              "el Reglamento (UE) 2017/2177",
                              "https://www.adif.es/aviso-legal"),
    # --- Oleada 23-dic-2026: las 10 capas de fuentes originales.
    # Nueve de ellas caen en la licencia de su organismo (CNMC, DGT, MITECO, AEMET) y no
    # hace falta repetirlas. La excepción es OpenSky, que publica bajo CC BY-NC-SA 4.0 y es
    # la única capa del visor que no es Ley 37/2007: se declara aquí para que no se lea
    # «reutilización» donde dice «no comercial».
    "opensky-vuelos": ("si", "CC BY-NC-SA 4.0 · OpenSky Network (no comercial)",
                       "https://opensky-network.org/about/terms-of-service"),
    # Serie anual de la red autonómica de Madrid (GeoServer IDEM de la DGC, 2018-2024): el dato
    # se reutiliza con atribución (Ley 37/2007) y el estudio IMD es la referencia que da la DGC.
    "trafico-madrid-anual": ("si", "Reutilización con atribución (Ley 37/2007) · Comunidad de Madrid",
                             "https://www.comunidad.madrid/transporte/estudio-intensidad-media-diaria-vehiculos-imd"),
    "trafico-madrid-estaciones-anual": ("si", "Reutilización con atribución (Ley 37/2007) · Comunidad de Madrid",
                                        "https://www.comunidad.madrid/transporte/estudio-intensidad-media-diaria-vehiculos-imd"),
}


def main():
    ruta = os.path.join(DATOS, "fuentes.json")
    if not os.path.exists(ruta):
        raise SystemExit("falta datos/fuentes.json: ejecuta antes fuentes_visor.py")
    crudo = json.load(open(ruta, encoding="utf-8"))
    capas = crudo.get("capas", {})

    # El reloj de las capas del agregador oficial lo marca su manifest, y el recibo oficial
    # guarda los ids que bajó. Se lee una vez; los alias (subestaciones es red-electrica) se
    # resuelven por alias_de, porque RUTAS solo tiene claves de CAPAS y el catálogo itera
    # sobre los ids de fuentes.json.
    oficial = set()
    ra = os.path.join(DATOS, "oficial", "_recibo_oficial.json")
    if os.path.exists(ra):
        try:
            oficial = {c.get("id") for c in json.load(open(ra, encoding="utf-8")).get("capas", [])}
        except Exception:
            oficial = set()

    def es_oficial(cid, _vistos=None):
        vistos = _vistos or set()
        while cid and cid not in vistos:
            vistos.add(cid)
            if cid in oficial:
                return True
            cid = (capas.get(cid) or {}).get("alias_de")
        return False

    catalogo = {}
    avisos = {"pendiente": [], "sin_organismo": [], "caducado": [], "vetada": []}

    for cid, f in sorted(capas.items()):
        organismo = normaliza_organismo(f.get("fuente"))
        estado_lic, nombre_lic, url_lic = LICENCIA_POR_CAPA.get(cid) or LICENCIA.get(
            organismo, ("pendiente", "sin evaluar", ""))
        ttl, frecuencia, modo = TTL.get(cid, TTL_DEFECTO)
        if cid not in TTL:
            for pref, val in TTL_PREFIJOS.items():
                if cid.startswith(pref):
                    ttl, frecuencia, modo = val
                    break
        if cid.startswith("miteco-") and cid not in TTL:
            ttl, frecuencia, modo = 31536000, "anual", "foto"
        # Las capas del agregador oficial (las que declara su manifest) las verifica dos o
        # tres veces al año: el reloj es el release, no «mensual». Sin esta regla, todas las
        # capas de agosto-caídas en TTL_DEFECTO salían caducadas llevando el dato más fresco
        # que existe (red-electrica: 131 días con el v1.0.1 del manifest).
        elif cid not in TTL and (es_oficial(cid) or any((RUTAS.get(cid) or "").startswith(p)
                                     for p in ("datos/oficial/", "datos/simplificado/"))):
            ttl, frecuencia, modo = 15552000, "semestral (el agregador oficial verifica 2-3 veces al año)", "foto"

        # fecha del dato y fecha de descarga son cosas distintas (P2)
        fecha_dato = f.get("fecha_dato") or f.get("actualizado")
        fecha_desc = f.get("descargado")
        if cid in VENTANA:
            # la capa es una ventana de los N últimos días: su dato es de hoy, no del evento
            # más viejo que contenga
            fecha_dato = fecha_desc or fecha_dato

        # ¿está caducado? se declara, no se oculta
        # La caducidad se mide sobre la FECHA DEL DATO, no sobre cuando se descargo: un fichero
        # bajado hoy puede contener un dato de hace tres dias, y eso es lo que ve el lector.
        edad_dias, caducado = vigencia(fecha_dato, fecha_desc, ttl)

        nivel = JERARQUIA.get(organismo, 3)
        catalogo[cid] = {
            "id": cid,
            "titulo": f.get("titulo") or cid,
            "organismo": organismo,
            "oficial": nivel <= 2,
            "jerarquia": nivel,
            "jerarquia_txt": ETIQUETA_JERARQUIA[nivel],
            "producto": f.get("metodo") or "",
            # Otra vista del mismo dato: la ficha se comparte con la capa base y el auditor de
            # duplicados la cuenta aparte en vez de denunciarla. Si no viene, cadena vacía.
            "alias_de": f.get("alias_de") or "",
            # De dónde salió de verdad: API, PDF, otro mapa, fichero, OSM o elaborado aquí.
            "origen": f.get("origen") or "sin",
            "origen_txt": f.get("origen_txt") or "Sin declarar",
            "origen_detalle": f.get("origen_detalle") or "",
            "licencia": {
                "estado": estado_lic,
                "nombre": nombre_lic,
                "url_terminos": url_lic,
            },
            "endpoint": f.get("url") or "",
            "modo": modo,
            "frecuencia_fuente": frecuencia,
            "ttl_segundos": ttl,
            # ¿alguien puso el TTL o lo puso el defecto? Sin este campo, «caducado» y
            # «sin declarar» se leen igual y el chat no sabe cuál de los dos avisar.
            "ttl_declarado": cid in TTL or cid.startswith("miteco-")
                             or es_oficial(cid)
                             or any(cid.startswith(p) for p in TTL_PREFIJOS)
                             or any((RUTAS.get(cid) or "").startswith(p)
                                    for p in ("datos/oficial/", "datos/simplificado/")),
            "ultima_verificacion": hoy_iso(),
            "crs": "EPSG:4326",
            "features": f.get("features"),
            "bytes": tamano(cid)[0],
            "kb": tamano(cid)[1],
            "fecha_dato": fecha_dato,
            "fecha_descarga": fecha_desc,
            "edad_dias": edad_dias,
            "caducado": caducado,
        }

        if estado_lic == "pendiente":
            avisos["pendiente"].append(cid)
        if estado_lic == "no":
            avisos["vetada"].append(cid)
        if organismo == "sin declarar":
            avisos["sin_organismo"].append(cid)
        if caducado:
            avisos["caducado"].append(cid)

    orden = sorted(catalogo.values(), key=prioridad)
    salida = {
        "orden_prioridad": [v["id"] for v in orden],
        "con_enlace_productor": [v["id"] for v in orden if enlace_productor(v)],
        "generado": datetime.datetime.now().isoformat(timespec="seconds"),
        "esquema": 1,
        "nota": ("Contrato machine-readable del catálogo. La licencia va en tres estados y se "
                 "aplica en el MCP: «si» se sirve; «pendiente» se sirve con aviso; «no» (reutilización "
                 "prohibida por el organismo) no se sirve: es.capa.* responde con error y "
                 "es.capa.lista no la lista."),
        "total": len(catalogo),
        "resumen": {
            "licencia_si": sum(1 for c in catalogo.values() if c["licencia"]["estado"] == "si"),
            "licencia_pendiente": len(avisos["pendiente"]),
            "licencia_vetada": len(avisos["vetada"]),
            "caducados": len(avisos["caducado"]),
            "oficiales": sum(1 for c in catalogo.values() if c["oficial"]),
            "comunitarias": sum(1 for c in catalogo.values() if not c["oficial"]),
            "por_jerarquia": {k: sum(1 for c in catalogo.values() if c["jerarquia"] == k)
                              for k in (1, 2, 3)},
            "descargables_ligeros": sum(1 for c in catalogo.values()
                                        if c.get("kb") and c["kb"] <= 1024),
            "kb_total": round(sum(c.get("kb") or 0 for c in catalogo.values()), 1),
        },
        "avisos": avisos,
        "capas": catalogo,
    }
    json.dump(salida, open(os.path.join(DATOS, "catalogo.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    if __package__:
        from .estado_catalogo import guardar
    else:
        from estado_catalogo import guardar
    guardar(salida, DATOS)
    print("  catálogo: %d capas" % len(catalogo))
    print("   oficiales: %d · comunitarias: %d" % (
        salida["resumen"]["oficiales"], salida["resumen"]["comunitarias"]))
    print("   licencia abierta: %d · vetada: %d · pendiente: %d · caducadas: %d" % (
        salida["resumen"]["licencia_si"], salida["resumen"]["licencia_vetada"],
        len(avisos["pendiente"]), len(avisos["caducado"])))
    if avisos["vetada"]:
        print("   LICENCIA RESTRINGIDA (uso informativo; no redistribuir): %s"
              % ", ".join(avisos["vetada"]))
    if avisos["pendiente"]:
        print("   PENDIENTE DE LICENCIA: %s" % ", ".join(avisos["pendiente"]))
    if avisos["caducado"]:
        print("   CADUCADAS (superan su TTL): %s" % ", ".join(avisos["caducado"][:12]))
    if avisos["sin_organismo"]:
        print("   SIN ORGANISMO: %s" % ", ".join(avisos["sin_organismo"][:6]))


if __name__ == "__main__":
    main()