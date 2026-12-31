# -*- coding: utf-8 -*-
"""Genera datos/fuentes.json: la procedencia de cada capa del visor.

Todo sale de los recibos reales (no se escribe a mano): capas oficiales, visor Hermes, OSM agua,
Overpass y el recibo de simplificacion. El visor pinta esta tabla en el panel 'Fuentes'.
"""
import datetime
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")


def etiquetas_del_visor():
    """id -> label de CAPAS en index.html. El título de la ficha sale del mismo sitio que la
    leyenda: si la capa no declara su título en el recibo, no se inventa otro."""
    html = open(os.path.join(RAIZ, "index.html"), encoding="utf-8").read()
    ini = html.index("const CAPAS = [")
    fin = html.index("];", ini)
    bloque = html[ini:fin]
    salida = {}
    for m in re.finditer(r'id:"([a-z0-9\-_]+)"', bloque):
        et = re.search(r'label:"([^"]+)"', bloque[m.end():m.end() + 400])
        if et:
            salida[m.group(1)] = et.group(1)
    return salida


ETIQUETAS = etiquetas_del_visor()
HOY = datetime.date.today().isoformat()

# cada capa, a su organismo oficial. Sin agregadores.
OFICIAL = {
    "parques-eolicos": ("MITECO", "https://www.miteco.gob.es", "Registro de instalaciones de producción"),
    "plantas-solares": ("MITECO", "https://www.miteco.gob.es", "Registro de instalaciones de producción"),
    "gas-regasificacion": ("Enagás", "https://www.enagas.es", "Plantas de regasificación declaradas"),
    "gas-almacenamiento": ("Enagás", "https://www.enagas.es", "Almacenamientos subterráneos"),
    "gas-interconexiones": ("Enagás", "https://www.enagas.es", "Interconexiones internacionales"),
    "refinerias": ("CORES", "https://www.cores.es", "Refinerías del sistema petrolífero"),
    "almacenamiento-petrolifero": ("CORES", "https://www.cores.es", "Almacenamiento de productos petrolíferos"),
    "nuclear": ("CSN", "https://www.csn.es", "Centrales y reactores autorizados"),
    "residuos-radiactivos": ("ENRESA", "https://www.enresa.es", "Instalaciones de gestión de residuos"),
    "electricidad-interconexiones": ("REE", "https://www.ree.es", "Interconexiones del sistema eléctrico"),
    "red-electrica": ("IGN", "https://www.ign.es", "BTN Continua: subestaciones (recintos) y tendido 220/400 kV"),
    "conducciones-combustible": ("Enagás", "https://www.enagas.es", "Conducciones de gas"),
    "generacion-electrica-provincia": ("REE", "https://www.ree.es", "Reparto provincial de generación"),
    "hidrogeno-produccion": ("MITECO", "https://www.miteco.gob.es", "Proyectos de Interés Común (PCI)"),
    "agua-embalsada": ("MITECO", "https://www.miteco.gob.es", "Boletín Hidrológico, parte semanal"),
    "desaladoras": ("MITECO", "https://www.miteco.gob.es", "Instalaciones de desalación"),
    "hidrogeno-red": ("MITECO", "https://www.miteco.gob.es", "Red de hidrógeno (PCI)"),
    "irewater-edar": ("I-ReWater HUB (Interreg)", "https://i-rewater-hub.com",
                      "vector tiles MVT del catálogo abierto, deduplicado"),
    "estaciones-cercanias": ("NAP · MITMA", "https://nap.transportes.gob.es",
                             "GTFS de Renfe Cercanías, paradas"),
    "plantas": ("REE · Registro administrativo de instalaciones de producción",
                "https://www.ree.es", "registro RAIPEE cruzado con ELECTRA"),
    "incendios-effis": ("Copernicus EMS · EFFIS", "https://effis.jrc.ec.europa.eu",
                        "perímetro quemado MODIS (WFS), histórico por incendio con fecha y hectáreas"),
    "fallas-qafi": ("IGME · QAFI", "https://info.igme.es/qafi/",
                    "QAFI v4 fallas del Cuaternario (ArcGIS REST /query, GeoJSON directo)"),
}

HERMES = {
    "nombre": "Visor Hermes — MITMA",
    "editor": "Ministerio de Transportes (ArcGIS REST)",
    "licencia": "CC-BY-4.0 (scne.es)",
    "url": "https://mapas.fomento.gob.es/VisorHermes/",
    "metodo": "query ArcGIS REST, paginado de 500 en 500",
}

OSM = {
    "nombre": "OpenStreetMap",
    "editor": "colaboradores de OSM",
    "licencia": "ODbL 1.0",
    "url": "https://www.openstreetmap.org",
    "metodo": "Overpass API (man_made=*)",
}
OSM_RED = {
    "nombre": "OpenStreetMap (red)",
    "editor": "colaboradores de OSM",
    "licencia": "ODbL 1.0",
    "url": "https://www.openstreetmap.org",
    "metodo": "Overpass API (power=line, pipeline, plant)",
}
def leer(rel, defecto=None):
    ruta = os.path.join(DATOS, rel)
    if not os.path.exists(ruta):
        return defecto
    try:
        return json.load(open(ruta, encoding="utf-8"))
    except Exception:
        return defecto


# el id del visor no siempre es el id del origen
ALIAS_HERMES = {
    "puertos": "puertos-interes-general",
    "terminales-puerto": "terminales-portuarias",
    "terminales-aero": "terminales-aeropuerto",
    "intermodales": "terminales-mercancias",
    "carreteras": "carreteras",
    "estaciones-gas": "estaciones-gas",
}

# capas del visor que son subconjuntos de un fichero de plantas
DERIVADAS = {
    "gasgen": ("Ciclos combinados", "plantas.geojson", "technology_normalized in (ccgt, fuel_gas)"),
    "resto": ("Resto del parque", "plantas.geojson", "resto de tecnologias"),
}

ALIAS = {
    "subestaciones": "red-electrica",
    "eolicos": "parques-eolicos",
    "solares": "plantas-solares",
    "residuos": "residuos-radiactivos",
    "petrolifero": "almacenamiento-petrolifero",
    "h2red": "hidrogeno-red",
    "interelec": "electricidad-interconexiones",
    "nuclear": "nuclear",
    "regas": "gas-regasificacion",
    "gasalm": "gas-almacenamiento",
    "refinerias": "refinerias",
    "embalses": "agua-embalsada",
    "desaladoras": "desaladoras",
    "h2": "hidrogeno-produccion",
}


def clasificar_origen(v):
    """De dónde salió el dato: no es lo mismo una API documentada que un CSV, un PDF o las capas
    de un visor ajeno. Se declara porque el lector tiene derecho a saber si el número lo publicó
    el organismo por API o lo sacamos de un mapa que alguien dibujó.

    Se clasifica por la URL y por el método del recibo, que son datos del propio fichero: no se
    adivina por el nombre de la capa. Lo que no encaja se queda en «sin» (sin declarar) antes que
    inventarlo.
    """
    url = (v.get("url") or "").lower()
    met = (v.get("metodo") or "").lower()

    if "overpass" in url or "openstreetmap" in url or "overpass" in met:
        return "osm", "OpenStreetMap (Overpass API)"
    if "visorhermes" in url or "visor hermes" in met:
        return "visor", "Mapa Visor Hermes (MITMA)"
    if "signa.ign.es" in url:
        return "visor", "Mapa SignA (IGN)"
    if "pdf" in met or url.endswith(".pdf"):
        return "pdf", "Documento PDF del organismo"
    if any(k in met for k in ("cruzad", "fundid", "agrupad", "idw", "reparto provincial")) \
            or "cruzados por" in met:
        return "elaborado", "Elaborado en OpenInfraES cruzando fuentes"
    if any(k in url for k in ("arcgis/rest", "/wfs", "ogc/features", "geoserver")) \
            or any(k in met for k in ("arcgis rest", "ogc api", "wfs", "fdsn", "datex", "rss",
                                      "open-meteo", "protobuf", "gtfs-rt", "get al json")):
        return "api", "Servicio web del organismo"
    if any(k in met for k in ("csv", "tar.gz", "gtfs-zip", "shapefile", "shp", "descarga directa",
                             "fichero")) or any(k in url for k in (".csv", ".zip", ".geojson")):
        return "fichero", "Fichero descargado del organismo"
    return "sin", "Sin declarar"


ORIGEN_TXT = {"api": "API", "visor": "Otro mapa", "pdf": "PDF", "fichero": "Fichero",
              "osm": "OSM", "comunidad": "Base comunitaria", "elaborado": "Elaborado",
              "sin": "Sin declarar"}

# Las que la regla no acierta, declaradas una a una. La prueba está en `cadenas.py` (de dónde
# llega cada una) o en el recibo de la capa; no se rellena por parecido con el nombre.
ORIGEN = {
    # Informes de investigación ferroviarios: JSON plano generado de los PDF oficiales (CIAF/ERA)
    "accidentes-ferroviarios": ("pdf", "Informes finales de investigación CIAF/ERA, estructurados y "
                                           "geolocalizados en el repositorio era-visor (JSON)"),
    # Capas del visor Hermes descargadas por scripts/hermes_visor.py: servicio web del organismo.
    **{_c["id"]: ("api", "Servicio web ArcGIS del visor Hermes (MITMA)")
       for _c in leer("hermes/_recibo_hermes_visor.json", {}).get("capas", [])},
    # Registros administrativos del organismo, descargados como catálogo/fichero
    "parques-eolicos": ("fichero", "Registro de instalaciones de producción (MITECO)"),
    "plantas-solares": ("fichero", "Registro de instalaciones de producción (MITECO)"),
    "eolicos": ("fichero", "Registro de instalaciones de producción (MITECO)"),
    "solares": ("fichero", "Registro de instalaciones de producción (MITECO)"),
    "hidrogeno-produccion": ("fichero", "Proyectos PCI del MITECO (fichero)"),
    "hidrogeno-red": ("fichero", "Proyectos PCI del MITECO (fichero)"),
    "h2red": ("fichero", "Proyectos PCI del MITECO (fichero)"),
    "h2": ("fichero", "Proyectos PCI del MITECO (fichero)"),
    "desaladoras": ("fichero", "Instalaciones declaradas por MITECO/Acuamed"),
    "agua-embalsada": ("fichero", "Boletín Hidrológico del MITECO (parte semanal)"),
    "embalses": ("fichero", "Boletín Hidrológico del MITECO (parte semanal)"),
    "electricidad-interconexiones": ("fichero", "Registro de REE (descarga)"),
    "interelec": ("fichero", "Registro de REE (descarga)"),
    "gas-regasificacion": ("fichero", "Instalaciones de Enagás (descarga)"),
    "gas-almacenamiento": ("fichero", "Instalaciones de Enagás (descarga)"),
    "gas-interconexiones": ("fichero", "Instalaciones de Enagás (descarga)"),
    "conducciones-combustible": ("fichero", "Instalaciones de Enagás (descarga)"),
    "regas": ("fichero", "Instalaciones de Enagás (descarga)"),
    "gasalm": ("fichero", "Instalaciones de Enagás (descarga)"),
    "refinerias": ("fichero", "Registro de CORES (descarga)"),
    "almacenamiento-petrolifero": ("fichero", "Registro de CORES (descarga)"),
    "petrolifero": ("fichero", "Registro de CORES (descarga)"),
    "nuclear": ("fichero", "Registro del CSN (descarga)"),
    "residuos-radiactivos": ("fichero", "Registro de ENRESA (descarga)"),
    "residuos": ("fichero", "Registro de ENRESA (descarga)"),
    # Base Topográfica Nacional del IGN, descarga directa (no es el visor SignA)
    "red-electrica": ("fichero", "BTN del IGN · descarga directa"),
    "subestaciones": ("fichero", "BTN del IGN · descarga directa"),
    # Portal de datos con API propia
    "irewater-edar": ("api", "I-ReWater Hub · API de datos"),
    "irewater-nuts2": ("api", "I-ReWater Hub · API de datos"),
    "adif-tramos": ("api", "Tramificación común de Adif · FeatureServer de ArcGIS Online del mapa PISERVI"),
    "piservi-instalaciones": ("api", "API del portal PISERVI de Adif (obtenerListaEspaciosMapa)"),
    "portus-estaciones": ("api", "API interna del visor Portus de Puertos del Estado (estaciones/rt + lastData/station)"),
    "portus-sst": ("api", "Imagen por teselas del visor Portus de Puertos del Estado (mapTileResources satellite/SST)"),
    "estaciones-cercanias": ("fichero", "GTFS-ZIP del NAP (fichero)"),
    # Agregados calculados por nosotros
    "ine-densidad": ("elaborado", "Elaborado desde tablas del INE"),
    "ine-pib": ("fichero", "Contabilidad Regional del INE cruzada con NUTS de Eurostat"),
    "ine-ipv": ("fichero", "IPV del INE cruzado con NUTS de Eurostat"),
    "ine-ipc": ("elaborado", "IPC del INE (índice → tasa anual) cruzado con NUTS de Eurostat"),
    "clima-temperatura": ("elaborado", "Interpolación IDW sobre Open-Meteo"),
    "clima-provincias": ("elaborado", "Interpolación IDW sobre Open-Meteo"),
    "trafico-estaciones": ("fichero", "Puntos de aforo: Cabildo de Tenerife (2025), SCT de "
                                     "Cataluña (2022) y GeoServer IDEM de la DGC en Madrid (2024)"),
    # No lo publica un organismo: es una base mantenida por una comunidad
    "aeropuertos": ("comunidad", "OurAirports · base comunitaria, no oficial"),
    "trasvases": ("osm", "Trazado propio sobre OpenStreetMap"),
    "fallas-qafi": ("api", "QAFI v4 · servicio REST del IGME"),
    # GSEU: el XLSX viaja como fichero del dataset de Zenodo (no hay API de consulta)
    "mineria-crm": ("fichero", "Dataset de Zenodo de GSEU (XLSX), DOI 10.5281/zenodo.15234833"),
    # OTLE: no hay API; el dato se saca del visor BDOTLE (ReportViewer) por su URL de export
    "otle-aeropuertos": ("visor", "Visor BDOTLE del OTLE (MITMA), informe 329"),
    "otle-puertos": ("visor", "Visor BDOTLE del OTLE (MITMA), informes 333 y 330"),
    # --- Oleada 23-dic-2026: las 10 capas de fuentes originales. Ninguna es un intermediario:
    # todas se leen del FeatureService, del NAP en DATEX 1.0, de los ZIP del PRTR, de los
    # conjuntos geojson de AEMET y de la API de OpenSky.
    "cnmc-capacidad-distribucion": ("api", "FeatureServer de capacidad de acceso a la red de distribución (CNMC)"),
    "electricidad-municipal-icaen": ("api", "CSV municipal ICAEN 8idm-becu"),
    "cnmc-demanda-distribucion": ("api", "FeatureServer de demanda en la red de distribución (CNMC)"),
    "dgt-zbe": ("fichero", "NAP de Tráfico · DATEX 1.0, ControledZonePublication (46 XML provinciales)"),
    "dgt-radares": ("fichero", "NAP de Tráfico · DATEX 1.0, PredefinedLocationsPublication/radares"),
    "dgt-tramos-invive": ("fichero", "NAP de Tráfico · DATEX 1.0, PredefinedLocationsPublication/tramos_invive"),
    "dgt-tramos-tefiva": ("fichero", "NAP de Tráfico · DATEX 1.0, PredefinedLocationsPublication/tefiva"),
    "dgt-tramos-riesgo-motos": ("fichero", "NAP de Tráfico · DATEX 1.0, PredefinedLocationsPublication/tramosriesgomotos"),
    "prtr-emisiones-electricas": ("fichero", "PRTR de MITECO (ZIP oficial de emisiones y complejos 2024)"),
    "aemet-estaciones": ("fichero", "Conjunto udat de AEMET (tar.gz de observación horaria y diaria)"),
    "crtm-esm24": ("pdf", "Tablas 3 y 29 de resultados, tabla 5 de campo y cartografía oficial ZT84"),
    "aemet-playas": ("fichero", "Descarga de playas de AEMET (tar.gz, 9 variables)"),
    "aemet-municipios": ("fichero", "Descarga de predicción municipal de AEMET (12 tar.gz anidados)"),
    "opensky-vuelos": ("api", "API states/all de OpenSky Network (bbox España)"),
}


def producto_ign(cid, ficha):
    """Resolver solo recibos de SignA con servicio identificable, sin adivinar la capa."""
    url = ficha.get("url") or ""
    if not url.startswith("https://signa.ign.es/"):
        return url
    base = "https://serviciosgis.ign.es/servicios/rest/services/Signa/"
    metodo = ficha.get("metodo") or ""
    if cid == "red-natura":
        return base + "Espacios_Protegidos/MapServer"
    simple = re.search(r"(?:Signa/|sobre )([a-zA-Z0-9_]+)/(\d+)(?=, | |$)", metodo)
    if simple:
        return base + simple[1] + "/MapServer/" + simple[2]
    capa = re.match(r"Capa (\d+) de (\w+)", metodo)
    if capa:
        return base + capa[2] + "/MapServer/" + capa[1]
    varias = re.match(r"Capas [\d ,y-]+ de (\w+)", metodo)
    if varias:
        return base + varias[1] + "/MapServer"
    return url


def main():
    fuentes = {}
    oficial = leer("oficial/_recibo_oficial.json", {})
    for c in oficial.get("capas", []):
        org, url, metodo = OFICIAL.get(c["id"], ("sin declarar", "", ""))
        fuentes[c["id"]] = {
            "capa": c["id"], "titulo": c.get("titulo"),
            "fuente": org, "editor": org,
            "licencia": c.get("licencia"),
            "actualizado": c.get("verificado_a"),
            "descargado": HOY,
            "features": c.get("features"),
            "url": url,
            "metodo": metodo,
        }

    hermes = leer("hermes/_recibo_hermes.json", {})
    for c in hermes.get("capas", []):
        fuentes[c["id"]] = {
            "capa": c["id"], "titulo": c.get("descripcion"),
            "fuente": HERMES["nombre"], "editor": HERMES["editor"],
            "licencia": hermes.get("licencia", HERMES["licencia"]),
            "actualizado": None, "descargado": HOY,
            "features": c.get("features"),
            "url": HERMES["url"],
            "metodo": "%s/%d — %s" % (c.get("servicio"), c.get("layer", 0), HERMES["metodo"]),
        }
    # Las capas del visor Hermes que entraron luego (scripts/hermes_visor.py): mismo organismo y
    # licencia; sólo las de vector llevan ficha (las de teselas son imagen sin objetos propios).
    hv = leer("hermes/_recibo_hermes_visor.json", {})
    for c in hv.get("capas", []):
        fuentes[c["id"]] = {
            "capa": c["id"], "titulo": c.get("descripcion"),
            "fuente": HERMES["nombre"], "editor": HERMES["editor"],
            "licencia": hv.get("licencia", HERMES["licencia"]),
            "actualizado": None, "descargado": hv.get("descargado", HOY),
            "features": c.get("features"),
            "url": c.get("url", HERMES["url"]),
            "metodo": "%s · %s" % (c.get("como", "query ArcGIS"), c.get("servicio", "")),
        }

    # I-ReWater: un recibo por capa descargada
    TITULOS_IRW = {"hib_edar": "EDAR · agua regenerable",
                   "hib_uda": "Unidades de Demanda Agrícola",
                   "hib_regadio": "Perímetros de regadío",
                   "hib_regadio_particion": "Particiones de regadío (25 h)",
                   "hib_demarcacion": "Demarcaciones hidrográficas (I-ReWater)",
                   "hib_nuts2": "Población por comunidad + agua aprovechable (NUTS2)",
                   "hib_nuts3": "Población por provincia + agua aprovechable (NUTS3)"}
    for fich in sorted(os.listdir(DATOS)):
        if not (fich.startswith("irewater_") and fich.endswith("_recibo.json")):
            continue
        r = leer(fich, {})
        if not r.get("capa") or not r.get("features"):
            continue
        cid = "irewater-" + r["capa"].replace("hib_", "").replace("_", "-")
        fuentes[cid] = {
            "capa": cid,
            "titulo": TITULOS_IRW.get(r["capa"], r["capa"]),
            "fuente": ("I-ReWater HUB (Interreg) + INE"
                       if r["capa"].startswith("hib_nuts")
                       else "I-ReWater HUB (Interreg)"),
            "editor": "I-ReWater HUB (Interreg) + INE" if r["capa"].startswith("hib_nuts") else "I-ReWater HUB (Interreg)",
            "licencia": "CC BY 4.0",
            "actualizado": r.get("descargado", "")[:10],
            "descargado": HOY,
            "features": r.get("features"),
            "url": "https://i-rewater-hub.com",
            "metodo": ("vector tiles MVT z%d + padrón del INE (tabla 2852/2853)"
                       % r.get("zoom", 8) if r["capa"].startswith("hib_nuts")
                       else "vector tiles MVT z%d, deduplicado por id" % r.get("zoom", 8)),
        }

    osm_agua = leer("osm_agua_recibo.json", {})
    for capa, r in osm_agua.items():
        fuentes[capa] = {
            "capa": capa, "titulo": {"edar": "EDAR (depuradoras)",
                                     "etap": "ETAP (potabilizadoras)",
                                     "agua-conducciones": "Conducciones de agua"}.get(capa, capa),
            "fuente": OSM["nombre"], "editor": OSM["editor"],
            "licencia": OSM["licencia"],
            "actualizado": (r.get("refrescado_en") or HOY)[:10],
            "descargado": (r.get("refrescado_en") or HOY)[:10],
            "features": r.get("features"),
            "url": OSM["url"],
            "metodo": "%s · %d con nombre" % (OSM["metodo"], r.get("con_nombre", 0)),
        }
        if r.get("estado"):
            fuentes[capa]["estado"] = r["estado"]


    # el recibo de Hermes puede no tener una capa descargada aparte: se completa contando el fichero
    carpeta = os.path.join(DATOS, "hermes")
    if os.path.isdir(carpeta):
        for fich in os.listdir(carpeta):
            if not fich.endswith(".geojson"):
                continue
            cid = fich[:-8]
            if cid in fuentes:
                continue
            try:
                n = len(json.load(open(os.path.join(carpeta, fich), encoding="utf-8"))["features"])
            except Exception:
                n = None
            fuentes[cid] = {"capa": cid, "titulo": cid.replace("-", " ").capitalize(),
                            "fuente": HERMES["nombre"], "editor": HERMES["editor"],
                            "licencia": HERMES["licencia"], "actualizado": None,
                            "descargado": HOY, "features": n, "url": HERMES["url"],
                            "metodo": HERMES["metodo"]}

    for capa, origen in ALIAS_HERMES.items():
        base = fuentes.get(origen)
        if base:
            f = dict(base); f["capa"] = capa
            f["alias_de"] = origen     # una capa puede ser otra vista del mismo dato
            fuentes[capa] = f

    # capa de plantas: un solo fichero con todas, potencia y tecnologia
    ruta_pl = os.path.join(DATOS, "plantas.geojson")
    if os.path.exists(ruta_pl):
        try:
            n_pl = len(json.load(open(ruta_pl, encoding="utf-8"))["features"])
        except Exception:
            n_pl = None
        org, url, metodo = OFICIAL.get("plantas",
            ("REE · Registro administrativo de instalaciones de producción",
             "https://www.ree.es", "registro RAIPEE cruzado con ELECTRA"))
        fuentes["plantas"] = {
            "capa": "plantas", "titulo": "Todas las plantas (con potencia)",
            "fuente": org, "editor": org, "licencia": "condiciones del editor",
            "actualizado": None, "descargado": HOY, "features": n_pl,
            "url": url, "metodo": metodo,
        }

        from vistas_plantas import completar_fuentes
        completar_fuentes(fuentes)

    # paradas de Cercanias del NAP
    ruta_ec = os.path.join(DATOS, "estaciones-cercanias.geojson")
    if os.path.exists(ruta_ec):
        try:
            n_ec = len(json.load(open(ruta_ec, encoding="utf-8"))["features"])
        except Exception:
            n_ec = None
        fuentes["estaciones-cercanias"] = {
            "capa": "estaciones-cercanias", "titulo": "Estaciones de Cercanías",
            "fuente": "NAP · MITMA", "editor": "Ministerio de Transportes (NAP)",
            "licencia": "Ley 37/2007 · reutilización", "actualizado": HOY, "descargado": HOY,
            "features": n_ec, "url": "https://nap.transportes.gob.es",
            "metodo": "GTFS de Renfe Cercanías, tabla stops.txt",
        }

    # capas demograficas: geometria de Eurostat GISCO + datos del INE
    DEMO = {
        "ine-provincias": ("Población por provincia", "poblacion"),
        "ine-ccaa": ("Población por comunidad", "poblacion"),
        "ine-densidad": ("Densidad de población", "densidad"),
        "ine-paro": ("Tasa de paro (EPA)", "paro_pct"),
        "ine-pib": ("PIB por habitante", "pib_pc"),
        "ine-ipv": ("Precio de la vivienda (variación anual)", "ipv_var"),
        "ine-ipc": ("IPC general (variación anual)", "ipc_var"),
    }
    for cid, (titulo, campo) in DEMO.items():
        base = "nuts3_es.geojson" if "provincia" in cid or "densidad" in cid else "nuts2_es.geojson"
        ruta = os.path.join(DATOS, base)
        n = None
        if os.path.exists(ruta):
            try:
                n = len(json.load(open(ruta, encoding="utf-8"))["features"])
            except Exception:
                pass
        fuentes[cid] = {
            "capa": cid, "titulo": titulo,
            "fuente": "INE · Eurostat GISCO",
            "editor": "INE (padrón y EPA) + Eurostat (geometrías NUTS 2021)",
            "licencia": "datos abiertos INE · Eurostat CC BY 4.0",
            "actualizado": HOY, "descargado": HOY, "features": n,
            "url": {"poblacion": "https://www.ine.es/jaxiT3/Tabla.htm?t=2852",
                    "paro_pct": "https://www.ine.es/jaxiT3/Tabla.htm?t=14506",
                    "pib_pc": "https://www.ine.es/jaxiT3/Tabla.htm?t=80109",
                    "ipv_var": "https://www.ine.es/jaxiT3/Tabla.htm?t=79540",
                    "ipc_var": "https://www.ine.es/jaxiT3/Tabla.htm?t=24078"}.get(campo),
            "metodo": {"poblacion": "padrón del INE cruzado por nombre con polígonos NUTS de Eurostat",
                       "densidad": "población / superficie del polígono",
                       "paro_pct": "EPA del INE (tabla 14506) cruzada por nombre con NUTS 2021",
                       "pib_pc": "Contabilidad Regional del INE (tabla 80109) entre el padrón, "
                                 "sobre polígonos NUTS 2021",
                       "ipv_var": "Índice de Precios de la Vivienda del INE (tabla 79540) "
                                  "sobre polígonos NUTS 2021",
                       "ipc_var": "IPC general del INE (tabla 24078), variación anual calculada "
                                  "contra el mismo mes del año anterior, sobre NUTS 2021"}.get(campo, "INE sobre NUTS 2021"),
        }

    # capas que salen de ficheros propios generados con Overpass/REE
    propios = {
        "l400": ("Líneas 400 kV", OSM_RED, None),
        "l220": ("Líneas 220 kV", OSM_RED, None),
        "gasoductos": ("Gasoductos", OSM_RED, None),
        "hidro": ("Centrales hidráulicas", OSM_RED, None),
    }
    for capa, (titulo, src, act) in propios.items():
        fuentes[capa] = {
            "capa": capa, "titulo": titulo, "fuente": src["nombre"], "editor": src["editor"],
            "licencia": src["licencia"], "actualizado": act, "descargado": HOY,
            "features": None, "url": src["url"], "metodo": src["metodo"],
        }
    for capa, origen in ALIAS.items():
        base = fuentes.get(origen)
        if base:
            f = dict(base)
            f["capa"] = capa
            f["alias_de"] = origen     # misma ficha, otro id de capa: el catálogo lo declara
            fuentes[capa] = f
        else:
            org, url, metodo = OFICIAL.get(origen, ("sin declarar", "", ""))
            fuentes[capa] = {"capa": capa, "titulo": capa, "fuente": org,
                             "editor": org, "licencia": "CC BY 4.0",
                             "actualizado": None, "descargado": HOY,
                             "features": None, "url": url, "metodo": metodo}

    for capa, (titulo, fich, filtro) in DERIVADAS.items():
        fuentes[capa] = {
            "capa": capa, "titulo": titulo, "fuente": OSM_RED["nombre"],
            "editor": OSM_RED["editor"], "licencia": OSM_RED["licencia"],
            "actualizado": None, "descargado": HOY, "features": None,
            "url": OSM_RED["url"], "metodo": "%s · subconjunto: %s" % (OSM_RED["metodo"], filtro),
        }

    # trasvases y canales comparten fichero pero no significado: misma fuente, distinto filtro.
    # Las cifras del trasvase salen de su RECIBO y del fichero que pinta la capa, no de la memoria:
    # aqui decia "118 tramos unidos en 26 trazos" cuando el recibo mide 106 tramos y 11 trazos.
    r_agua = osm_agua.get("agua-conducciones")
    import re as _re
    n_tras, n_can = None, None
    ruta_agua = os.path.join(DATOS, "agua-conducciones.geojson")
    if os.path.exists(ruta_agua):
        _f = json.load(open(ruta_agua, encoding="utf-8"))["features"]
        n_tras = sum(1 for x in _f if _re.search(r"trasvase|postrasvase",
                                                 (x.get("properties") or {}).get("name") or "", _re.I))
        n_can = len(_f) - n_tras

    rec_tras = leer("trasvases_recibo.json", {})
    lista_tras = rec_tras.get("trasvases") or []
    tramos_tras = sum(t.get("tramos") or 0 for t in lista_tras)
    trazos_tras = sum(t.get("trazos") or 0 for t in lista_tras)
    ruta_union = os.path.join(DATOS, "simplificado", "trasvases-union.geojson")
    feat_tras = trazos_tras
    if os.path.exists(ruta_union):
        feat_tras = len(json.load(open(ruta_union, encoding="utf-8"))["features"])
    metodo_tras = ("%d tramos unidos en %d trazos de %d trasvases "
                   "(scripts/unir_trasvases_v2.py, tolerancia %s m)"
                   % (tramos_tras, trazos_tras, len(lista_tras), rec_tras.get("tolerancia_m", "?")))

    if r_agua:
        for capa, titulo, filtro, nfeat in (
            ("trasvases", "Trasvases", metodo_tras, feat_tras),
            ("canales", "Canales y acequias", "resto: canales de riego, acequias y aducciones", n_can),
        ):
            fuentes[capa] = {
                "capa": capa, "titulo": titulo, "fuente": OSM["nombre"], "editor": OSM["editor"],
                "licencia": OSM["licencia"], "actualizado": HOY, "descargado": HOY,
                "features": nfeat, "url": OSM["url"],
                "metodo": "%s · %s" % (OSM["metodo"], filtro),
            }

    # ríos: geometria OSM, caudal por API en vivo
    rr = leer("rios_recibo.json", {})
    if rr:
        fuentes["rios"] = {
            "capa": "rios", "titulo": "Ríos (caudal en vivo)",
            "fuente": OSM["nombre"], "editor": OSM["editor"], "licencia": OSM["licencia"],
            "actualizado": None, "descargado": HOY, "features": rr.get("features"),
            "url": OSM["url"],
            "metodo": "%s · %d tramos agrupados, mínimo %s km; caudal por Open-Meteo Flood (GloFAS)"
                      % (OSM["metodo"], rr.get("tramos_osm", 0), rr.get("min_km", "")),
        }

    # carburantes y sismos: recibo propio de cada script
    import os as _os
    for capa, fich, fuente, editor, lic, url, met in (
        ("carburantes", "carburantes_recibo.json", "MITECO", "Secretaría de Estado de Energía",
         "Reutilización con atribución (Ley 37/2007)",
         "https://sedeaplicaciones.minetur.gob.es/ServiciosRESTCarburantes/",
         "GET al JSON de estaciones terrestres; coma decimal"),
        ("demarcaciones", "demarcaciones_recibo.json", "MITECO", "MITECO · SIG",
         "Reutilización con atribución (Ley 37/2007)",
         "https://sig.miteco.gob.es/arcgis/rest/services/25830/aguaHidroDemarcaciones",
         "query ArcGIS REST, maxAllowableOffset 0.0005"),
        ("sismos", "sismos_recibo.json", "EMSC-CSEM", "seismicportal.eu",
         "abierta con atribución", "https://www.seismicportal.eu/fdsnws/event/1/query",
         "FDSN query con bbox de Espana"),
    ):
        r = leer(fich, {})
        if r:
            fuentes[capa] = {"capa": capa, "titulo": capa.capitalize(), "fuente": fuente,
                             "editor": editor, "licencia": lic,
                             "actualizado": r.get("fecha_dato") or r.get("desde"),
                             "descargado": HOY, "features": r.get("features"),
                             "url": url, "metodo": met}


    if "carburantes" in fuentes:
        rec = leer("carburantes_recibo.json", {})
        if rec.get("url"):
            fuentes["carburantes"]["url"] = rec["url"]
        if rec.get("url", "").endswith(".xls"):
            fuentes["carburantes"]["metodo"] = "Excel de estaciones terrestres del Geoportal"
        if rec.get("estado") == "heredado":
            fuentes["carburantes"]["aviso"] = "Última descarga válida. " + rec.get("heredado_motivo", "")

    r = leer("corredores_bus_recibo.json", {})
    if r:
        fuentes["corredores-bus"] = dict(
            capa="corredores-bus", titulo="Concesiones de autobús · rutas en proyecto",
            fuente=r["fuente"], editor="Dirección General de Transporte por Carretera y Ferrocarril",
            licencia=r["licencia"], features=r["features"], metodo=r["metodo"],
            descargado=r["generado"], actualizado=None, aviso=r["aviso"],
            url="https://www.transportes.gob.es/transporte-terrestre")
    r = leer("paradas_autobus_recibo.json", {})
    if r:
        for cid, titulo in (("paradas-autobus", "Paradas de autobús"),
                            ("estaciones-autobus", "Estaciones de autobús")):
            fuentes[cid] = {"capa": cid, "titulo": titulo, "fuente": "OpenStreetMap · Overpass",
                            "editor": "OpenStreetMap contributors", "licencia": "ODbL 1.0",
                            "actualizado": r.get("descargado"), "descargado": HOY,
                            "features": r.get("paradas") if "paradas" in cid else r.get("estaciones"),
                            "url": r.get("url"), "metodo": r.get("metodo"), "aviso": r.get("aviso")}

    r = leer("humedales_recibo.json", {})
    if r:
        fuentes["humedales"] = {"capa": "humedales", "titulo": "Humedales · Inventario Español",
                                "fuente": "IGDE / IGN", "editor": "Instituto Geográfico Nacional · IDeE",
                                "licencia": "© IGN · IDeE · CC BY 4.0",
                                "actualizado": r.get("descargado"), "descargado": HOY,
                                "features": r.get("features"), "url": r.get("url"),
                                "metodo": r.get("metodo"), "aviso": r.get("aviso")}

    # fuentes del 29-nov: focos de calor (NASA FIRMS), aire de la última hora (MITECO ICA) y
    # autopistas de peaje (OSM). Los peajes son dos capas de un mismo recibo.
    for capa, fich, titulo, fuente, editor, lic, url, met in (
        ("incendios-activos", "incendios_activos_recibo.json", "Focos de calor activos (NASA FIRMS)",
         "NASA FIRMS", "NASA LANCE / EOSDIS", "Datos abiertos NASA (FIRMS/LANCE) · atribución «NASA FIRMS»",
         "https://firms.modaps.eosdis.nasa.gov/data/active_fire/",
         "CSV por región de 24 h (MODIS C6.1 y VIIRS NOAA-20), sin clave; píxeles agrupados a 3 km"),
        ("calidad-aire-vivo", "calidad_aire_vivo_recibo.json", "Calidad del aire · ICA última hora",
         "MITECO", "MITECO · Índice Nacional de Calidad del Aire", "Reutilización libre con atribución (© MITECO)",
         "https://ica.miteco.es/datos/ica-ultima-hora.csv",
         "CSV nacional de la última hora; índice ≥10 se divide entre 10 y se marca parcial"),
        ("peajes", "peajes_recibo.json", "Autopistas de peaje (OSM)",
         "OpenStreetMap (red)", "Colaboradores de OpenStreetMap", "ODbL 1.0 · comparte igual",
         "https://overpass-api.de/api/interpreter",
         "Overpass way[toll=yes] motorway/trunk; longitud por Haversine; traza simplificada a 7 m"),
        ("peajes-cabinas", "peajes_recibo.json", "Cabinas de peaje (OSM)",
         "OpenStreetMap (red)", "Colaboradores de OpenStreetMap", "ODbL 1.0 · comparte igual",
         "https://overpass-api.de/api/interpreter",
         "Overpass barrier=toll_booth; a menos de 150 m se considera la misma cabina"),
        ("portus-estaciones", "portus_estaciones_recibo.json", "Estaciones oceanográficas en tiempo real (Portus)",
         "Puertos del Estado", "Puertos del Estado · Portus (REDCOS, REDEXT, REDMAR, REMPOR, REDRAD y redes externas)",
         "Restringida · Puertos del Estado: uso personal con atribución, sin transferencia a terceros (FAQ de Portus)",
         "https://portus.puertos.es/",
         "Catálogo de estaciones por variable + último valor medido por estación (API de Portus, sin clave)"),
        ("portus-sst", "portus_sst_recibo.json", "Temperatura superficial del mar · satélite (STERNA)",
         "Puertos del Estado", "Puertos del Estado · INTA (producto STERNA de SST satelital)",
         "Restringida · Puertos del Estado / INTA: uso personal con atribución, sin transferencia a terceros (FAQ de Portus)",
         "https://portus.puertos.es/",
         "Imagen por teselas TMS que sirve Portus al encender la capa; el repo solo guarda la fecha vigente"),
    ):
        r = leer(fich, {})
        if r:
            fuentes[capa] = {"capa": capa, "titulo": titulo, "fuente": fuente, "editor": editor,
                             "licencia": lic, "actualizado": r.get("fecha_dato") or r.get("descargado"),
                             "descargado": HOY,
                             "features": r.get("cabinas") if capa == "peajes-cabinas" else r.get("features"),
                             "url": url, "metodo": met, "aviso": r.get("aviso")}
    # fuentes nuevas: aeródromos (OurAirports) y alertas de desastre (GDACS)
    for capa, fich, titulo, fuente, editor, lic, url, met in (
        ("aeropuertos", "aeropuertos_recibo.json", "Aeródromos y helipuertos",
         "OurAirports", "OurAirports (dominio público)", "Dominio público",
         "https://ourairports.com/data/",
         "CSV global de aeródromos, filtro iso_country=ES; los cerrados se descartan"),
        ("alertas-gdacs", "alertas-gdacs_recibo.json", "Alertas de desastre (120 días)",
         "GDACS — Comisión Europea (JRC)", "GDACS (JRC)", "abierta con atribución",
         "https://www.gdacs.org/xml/rss.xml",
         "RSS público acumulativo, bbox de España, ventana de 120 días"),
        ("accidentes-ferroviarios", "accidentes-ferroviarios_recibo.json",
         "Accidentes e incidentes ferroviarios con informe de investigación (2006-2025)",
         "CIAF · ERA (era-visor)", "CIAF (Ministerio de Transportes) · ERA · repositorio era-visor",
         "CC BY 4.0 · informes oficiales",
         "https://ntizar.github.io/era-visor/",
         "JSON plano del repositorio era-visor (data/db/index.json): un punto por informe, "
         "geolocalizado sobre la red ADIF"),
    ):
        r = leer(fich, {})
        if r:
            fuentes[capa] = {"capa": capa, "titulo": titulo, "fuente": fuente,
                             "editor": editor, "licencia": lic,
                             "actualizado": r.get("fecha_dato") or r.get("desde"),
                             "descargado": HOY, "features": r.get("features"),
                             "url": url, "metodo": met}

    # --- MITECO · OGC API Features: aforos, canales y calidad del aire ---
    # Una sola via para las tres colecciones; el recibo de cada una declara la coleccion exacta,
    # el numberMatched de la fuente y cuantos objetos se guardaron.
    for capa, fich, titulo, met in (
        ("aforos", "aforos_recibo.json", "Estaciones de aforo (SAIH-ROEA)",
         "OGC API Features, coleccion agua:Estaciones_Aforos"),
        ("canales-miteco", "canales-miteco_recibo.json", "Red de canales principales",
         "OGC API Features, coleccion agua:canales, simplificado a ~22 m"),
        ("calidad-aire-estaciones", "calidad-aire-estaciones_recibo.json",
         "Estaciones de calidad del aire",
         "OGC API Features, coleccion evaluacionambiental:ca_red_estaciones"),
        ("masas-subterraneas", "masas-subterraneas_recibo.json",
         "Masas de agua subterránea (estado)",
         "OGC API Features, coleccion agua:estado_masas_aguasub_2027_global, simplificado a ~220 m"),
        ("dpmt", "dpmt_recibo.json", "Dominio público marítimo-terrestre",
         "OGC API Features, coleccion costas:dominio_publico_maritimo_terrestre, simplificado a ~22 m"),
        ("caminos-naturales", "caminos-naturales_recibo.json", "Caminos Naturales (MITECO)",
         "OGC API Features, coleccion desarrollorural:ccnn_etapas, simplificado a ~22 m"),
        ("caminos-naturales-poi", "caminos-naturales-poi_recibo.json",
         "Caminos Naturales · puntos de interés (MITECO)",
         "OGC API Features, coleccion desarrollorural:ccnn_ptosinteres"),
        ("denominaciones-origen", "denominaciones-origen_recibo.json",
         "Denominaciones de origen e IGP (MITECO)",
         "OGC API Features, coleccion alimentacion:CDZ_CalidadDiferenciada, simplificado a ~220 m"),
    ):
        r = leer(fich, {})
        if r:
            fuentes[capa] = {
                "capa": capa, "titulo": titulo,
                "fuente": "MITECO", "editor": "MITECO · OGC API Features (GeoServer)",
                "licencia": "Reutilización Ley 37/2007 con atribución",
                "actualizado": None, "descargado": (r.get("descargado") or HOY)[:10],
                "features": r.get("features"),
                "url": r.get("url"), "metodo": met,
            }

    # --- IGN · SignA (SCNE): espacios protegidos, Red Natura, rios del MTN y presas ---
    # Leen su propio recibo: la fuente, la licencia y la fecha vienen del fichero, no se escriben
    # aqui (si manana cambia la capa, el recibo manda).
    for capa, fich, titulo, met in (
        ("espacios-protegidos", "espacios_protegidos_recibo.json",
         "Espacios naturales protegidos (IGN)",
         "query ArcGIS REST f=geojson, parques nacionales/naturales/otros, simplificado a ~110 m"),
        ("red-natura", "red_natura_recibo.json", "Red Natura 2000 (LIC y ZEPA)",
         "query ArcGIS REST f=geojson sobre Espacios_Protegidos/5 y /6"),
        ("rios-mtn", "rios_mtn_recibo.json", "Ríos del MTN (IGN)",
         "query ArcGIS REST f=geojson sobre Hidrografia/3, tramos de más de 15 km"),
        ("presas", "presas_recibo.json", "Presas (IGN)",
         "query ArcGIS REST f=geojson sobre Hidrografia/0 (solo el muro)"),
    ):
        r = leer(fich, {})
        if r:
            fuentes[capa] = {
                "capa": capa, "titulo": titulo,
                "fuente": r.get("fuente") or "IGN",
                "editor": "IGN · SignA (SCNE), servicios GIS",
                "licencia": r.get("licencia"),
                "actualizado": r.get("descargado"),
                "descargado": (r.get("descargado") or HOY)[:10],
                "features": r.get("features"),
                "url": r.get("url"), "metodo": met,
            }

    # --- NAP: paradas de GTFS (Metro, Cercanías, AVE) ---
    for capa, etq, titulo in (
        ("nap-metro", "metro-madrid", "Metro de Madrid (NAP)"),
        ("nap-cercanias", "cercanias-renfe", "Cercanías Renfe (NAP)"),
        ("nap-ave", "renfe-ave", "Renfe AVE y largo recorrido (NAP)"),
        ("nap-lineas-metro", "lineas_metro-madrid", "Líneas de Metro Madrid"),
        ("nap-lineas-cercanias", "lineas_cercanias-renfe", "Líneas de Cercanías"),
    ):
        r = leer("nap_%s_recibo.json" % etq, {})
        if r:
            fuentes[capa] = {
                "capa": capa, "titulo": titulo,
                "fuente": "NAP · MITMA", "editor": "NAP · MITMA",
                "licencia": "Reutilización con atribución (Ley 37/2007)",
                "actualizado": r.get("descargado") or None,
                "descargado": HOY,
                "features": r.get("paradas") or r.get("features"),
                "url": "https://nap.transportes.gob.es/api",
                "metodo": "GTFS-ZIP del NAP; cabecera `ApiKey`",
            }


    # --- Adif: red ferroviaria fisica y sus instalaciones de servicio (PISERVI) ---
    r = leer("adif_tramos_recibo.json", {})
    if r:
        fuentes["adif-tramos"] = {
            "capa": "adif-tramos", "titulo": "Red ferroviaria (Adif)",
            "fuente": r.get("fuente") or "Adif",
            "editor": r.get("editor") or "Adif · Tramificación Común",
            "licencia": r.get("licencia") or "CC BY 4.0",
            "actualizado": r.get("descargado"), "descargado": HOY,
            "features": r.get("features"),
            "url": r.get("url") or "https://piservi.adif.es/piservi/map",
            "metodo": ("Tramificación común en servicio del mapa de PISERVI: FeatureServer de "
                       "ArcGIS Online (Tramos_en_servicio_Adif_público), %s tramos y %s vértices "
                       "tras Douglas-Peucker a 40 m" % (r.get("features"), r.get("vertices"))),
        }
    r = leer("piservi_instalaciones_recibo.json", {})
    if r:
        fuentes["piservi-instalaciones"] = {
            "capa": "piservi-instalaciones",
            "titulo": "Instalaciones de servicio ferroviario (PISERVI, Adif)",
            "fuente": r.get("fuente") or "Adif",
            "editor": r.get("editor") or "Adif · Portal de Instalaciones de Servicio (PISERVI)",
            "licencia": r.get("licencia"),
            "actualizado": r.get("descargado"), "descargado": HOY,
            "features": r.get("features"),
            "url": r.get("url"),
            "metodo": r.get("metodo"),
        }
        rf = leer("piservi_fichas_recibo.json", {})
        if rf:
            fuentes["piservi-instalaciones"]["fichas"] = rf.get("fichas")
            fuentes["piservi-instalaciones"]["con_esquema_de_vias"] = rf.get("con_esquema_de_vias")
            fuentes["piservi-instalaciones"]["metodo"] = (
                (fuentes["piservi-instalaciones"].get("metodo") or "") +
                "; y la ficha técnica de cada instalación (obtenerFichaEspacio: información "
                "general, datos de explotación, vías, servicios y condiciones de prestación; "
                "%s fichas, %s con esquema de vías, que se sirve al vuelo por "
                "/api/piservi/esquema/{id} sin copiarlo)" %
                (rf.get("fichas"), rf.get("con_esquema_de_vias")))

    # --- DGT: NAP de Trafico (DATEX II) ---
    for capa, fich, titulo, ds in (
        ("dgt-camaras", "dgt_camaras_recibo.json", "Cámaras de tráfico (DGT)", "Cámaras DGT DATEX2 v3.7"),
        ("sct-camaras", "sct_camaras_recibo.json", "Cámaras de tráfico (Cataluña · SCT)",
         "Càmeres de trànsit · Generalitat de Catalunya"),
        ("euskadi-camaras", "euskadi_camaras_recibo.json", "Cámaras de tráfico (País Vasco)",
         "Cámaras de tráfico de Euskadi · Open Data Euskadi"),
        ("dgt-paneles", "dgt_paneles_recibo.json", "Paneles de mensaje variable", "Paneles DGT DATEX2 v3.7"),
        ("dgt-incidencias", "dgt_incidencias_recibo.json", "Incidencias en tiempo real", "Incidencias DGT DATEX2 v3.7"),
        ("dgt-electrolineras", "dgt_electrolineras_recibo.json", "Puntos de recarga eléctrica", "Puntos de recarga eléctrica para vehículos"),
    ):
        r = leer(fich, {})
        if r:
            fuentes[capa] = {
                "capa": capa, "titulo": titulo,
                "fuente": "DGT", "editor": "DGT · NAP de Tráfico",
                "licencia": "reutilización con atribución",
                "actualizado": r.get("actualizado") or None,
                "descargado": HOY,
                "features": r.get("features"),
                "url": "https://nap.dgt.es",
                "metodo": "DATEX II v3 (XML) del NAP de Tráfico · " + ds,
            }

    # --- DGT: parque de vehículos y conductores por municipio (libro municipal anual, no DATEX) ---
    r = leer("dgt_municipal_recibo.json", {})
    if r:
        fuentes["dgt-parque-vehicular"] = {
            "capa": "dgt-parque-vehicular",
            "titulo": r.get("titulo") or "Parque de vehículos por municipio (DGT)",
            "fuente": "DGT", "editor": r.get("editor") or "DGT · información municipal",
            "licencia": r.get("licencia") or "reutilización con atribución",
            "actualizado": r.get("actualizado") or None,
            "descargado": r.get("descargado") or HOY,
            "features": r.get("features"),
            "url": r.get("url") or "https://www.dgt.es",
            "metodo": r.get("metodo") or "libro Excel municipal de la DGT leído por código INE",
        }


    # --- Hacienda: deuda viva de los ayuntamientos a 31/12 (libro anual, no DATEX) ---
    r = leer("deuda_municipal_recibo.json", {})
    if r:
        fuentes["deuda-municipal"] = {
            "capa": "deuda-municipal",
            "titulo": r.get("titulo") or "Deuda viva de los ayuntamientos (Hacienda)",
            "fuente": "MINHAP", "editor": r.get("editor") or "Ministerio de Hacienda",
            "licencia": r.get("licencia") or "reutilización con atribución",
            "actualizado": r.get("actualizado") or None,
            "descargado": r.get("descargado") or HOY,
            "features": r.get("features"),
            "url": r.get("url") or "https://www.hacienda.gob.es",
            "metodo": r.get("metodo") or "libro Excel de deuda viva de los ayuntamientos por código INE",
        }

    # --- INE Censo 2021: equipamiento de las viviendas (refrigeración y calefacción), provincia y municipios ---
    for capa, base, titulo in (("equipamiento-vivienda-provincia", "equipamiento_vivienda_provincia",
                                "Equipamiento de las viviendas: refrigeración y calefacción (provincia)"),
                               ("equipamiento-vivienda-municipios", "equipamiento_vivienda_municipios",
                                "Equipamiento de las viviendas: refrigeración y calefacción (municipios)")):
        r = leer(base + "_recibo.json", {})
        if r:
            fuentes[capa] = {
                "capa": capa, "titulo": r.get("titulo") or titulo,
                "fuente": "INE", "editor": r.get("editor") or "Instituto Nacional de Estadística (Censo 2021)",
                "licencia": r.get("licencia") or "Reutilización Ley 37/2007 · INE (Censo 2021)",
                "actualizado": r.get("actualizado") or None, "descargado": r.get("descargado") or HOY,
                "features": r.get("features"), "url": r.get("url") or "https://www.ine.es",
                "metodo": r.get("metodo") or "INE Censo 2021 · API JSON (tablas 56787, 56782, 56804, 56799)",
            }

    # --- SEPE: contratos registrados por municipio (CSV anual) ---
    r = leer("contratos_municipal_recibo.json", {})
    if r:
        fuentes["contratos-registrados"] = {
            "capa": "contratos-registrados",
            "titulo": r.get("titulo") or "Contratos registrados por municipio (SEPE)",
            "fuente": "SEPE", "editor": r.get("editor") or "SEPE · datos abiertos",
            "licencia": r.get("licencia") or "Reutilización Ley 37/2007",
            "actualizado": r.get("actualizado") or None,
            "descargado": r.get("descargado") or HOY,
            "features": r.get("features"),
            "url": r.get("url") or "https://www.sepe.es",
            "metodo": r.get("metodo") or "CSV anual de contratos por municipio del SEPE",
        }

    # --- GTFS-Realtime: vehiculos en vivo ---
    r = leer("gtfsrt_recibo.json", {})
    if r and r.get("feeds"):
        renfe = r["feeds"].get("renfe", {})
        fuentes["gtfsrt"] = {
            "capa": "gtfsrt", "titulo": "Vehículos en vivo (GTFS-RT)",
            "fuente": "Operadores (Renfe)", "editor": "GTFS-Realtime",
            "licencia": "condiciones del editor",
            "actualizado": (renfe.get("timestamp_feed") or "")[:19] or None,
            "descargado": r.get("descargado"),
            "features": renfe.get("vehiculos"),
            "url": renfe.get("url") or "https://gtfsrt.renfe.com/",
            "metodo": "protobuf GTFS-RT, refresco continuo",
        }


    # --- AEMET: zonas de aviso con geometria ---
    r = leer("aemet_zonas_recibo.json", {})
    if r:
        fuentes["aemet-zonas"] = {
            "capa": "aemet-zonas", "titulo": "Avisos AEMET (zonas)",
            "fuente": "AEMET", "editor": "AEMET · Meteoalerta",
            "licencia": "© AEMET, citar como autora",
            "actualizado": (r.get("elaborado") or "")[:8] or None,
            "descargado": r.get("descargado"),
            "features": r.get("features"),
            "url": r.get("url") or "https://www.aemet.es/es/eltiempo/prediccion/avisos",
            "metodo": "tar.gz de GeoJSON de la pagina de avisos (sin clave)",
        }

    # municipios: geometría de Eurostat GISCO y población del padrón del INE
    rm = leer("municipios_recibo.json", {})
    if rm:
        fuentes["municipios"] = {
            "capa": "municipios", "titulo": "Municipios (polígono y población)",
            "fuente": "INE · Eurostat GISCO", "editor": "INE / Eurostat",
            "licencia": rm.get("licencia", "© EuroGeographics · INE datos abiertos"),
            "actualizado": str(rm.get("anio_padron") or ""),
            "descargado": (rm.get("descargado") or "")[:10],
            "features": rm.get("features"),
            "url": "https://www.ine.es",
            "metodo": ("polígonos LAU 1M de Eurostat GISCO cruzados POR CÓDIGO INE (LAU_ID) con las cifras "
                       "oficiales del padrón (INE, tabla 29005 en CSV, columna Municipios = código + nombre)"),
        }

    # --- Clima: Open-Meteo (ICON/GFS), sin clave y con licencia CC BY 4.0 ---
    r = leer("clima_recibo.json", {})
    if r:
        for capa, titulo, met in (
            ("clima-temperatura", "Temperatura ahora (provincia)",
             "modelo ICON/GFS por provincia sobre el shape de nuts3_es.geojson "
             "(consulta en el centroide, pintado en el poligono), paso 15 min"),
            ("clima-viento", "Viento ahora (campo interpolado)",
             "interpolacion IDW vectorial sobre rejilla propia, barbas de 2 vertices; "
             "rejilla aparte para Canarias"),
        ):
            fuentes[capa] = {
                "capa": capa, "titulo": titulo,
                "fuente": "Open-Meteo", "editor": r.get("editor") or "Open-Meteo",
                "licencia": r.get("licencia") or "CC BY 4.0",
                "actualizado": r.get("actualizado") or None,
                "descargado": r.get("descargado"),
                "features": r.get("features"),
                "url": r.get("url") or "https://open-meteo.com/",
                "metodo": met,
            }

    # Estructuras de la RCE: túneles del MITMA y puentes de OSM. Cada fichero trae su propio recibo
    # (`*_recibo.json`) para que la ficha no dependa de una lista escrita a mano.
    # `depuradoras_ign` es insumo de `edar_unificar.py`, no una capa: si se listara, el catálogo
    # contaría dos veces las mismas plantas.
    INTERMEDIOS = {"depuradoras_ign", "edar", "irewater_hib_edar",
                   # su ficha se declara aparte como `edar` (bloque de abajo): si se listara
                   # además como `edar-unificado`, el catálogo tendría dos fichas del mismo dato
                   "edar_unificado",
                   # fusionados en otra capa (2026-12-07): misma geometría, mismo dato, distinto atributo
                   "miteco-agua-canales",          # -> canales-miteco (mismos 792 canales)
                   "miteco-agua-estado-quim-masas-aguaspf-2021-a",  # -> ...estado-eco-... (eco+quim)
                   "miteco-agua-estado-quim-masas-aguasub-2021",    # -> ...estado-cuant-... (cuant+quim)
                   "miteco-agua-estado-masas-aguasub-2027-global",  # -> ...estado-masas-aguasub-2027
                   "miteco-agua-estado-masas-aguasub-2027-qui"}     # -> ...estado-masas-aguasub-2027
    # El nombre del fichero no siempre da el id de la capa (`vias_verdes_ign` -> `vias-verdes`).
    # Se declara aquí y no se adivina: si no, la capa sale como «SIN DECLARAR» en Salud.
    ALIAS_FICHERO = {"vias_verdes_ign": "vias-verdes",
             "caminos_santiago_ign": "caminos-santiago",
             "aviacion_ligera_ign": "aviacion-ligera",
             "phes_anu_espana": "phes",
             "phes_sup": "phes-sup",
             "phes_inf": "phes-inf",
             "phes_presa": "phes-presa",
             "phes_tunel": "phes-tunel",
             # el fichero no se llama como la capa: sin esto, el bucle genérico de recibos
             # creaba una fuente fantasma (dgt-municipal, contratos-municipal) al lado de la buena
             "dgt_municipal": "dgt-parque-vehicular",
             "contratos_municipal": "contratos-registrados",
             # nitratos: el fichero es nitratos_aguasubterraneas.geojson y la capa del visor es
             # `nitratos` (igual que dgt_municipal → dgt-parque-vehicular). Sin esto, el recibo
             # creaba una fuente fantasma con el nombre del fichero.
             "nitratos_aguasubterraneas": "nitratos"}
    for fich in sorted(os.listdir(DATOS)):
        if not fich.endswith("_recibo.json"):
            continue
        base = fich[: -len("_recibo.json")]
        if base in INTERMEDIOS:
            continue
        capa = ALIAS_FICHERO.get(base, base.replace("_", "-"))
        if capa in fuentes:
            continue
        r = leer(fich, {})
        # El conteo puede declararse como `features` (convención), `puntos` (capas de puntos) u
        # `objetos` (MITMA, OSM). Los tres cuentan; si el recibo no trae ninguno, la ficha no
        # tiene recuento y no entra (fuente sin recuento es mejor que recuento inventado).
        conteo = r.get("features")
        if conteo is None:
            conteo = r.get("puntos")
        if conteo is None:
            conteo = r.get("objetos")
        if not (r.get("fuente") and r.get("licencia") and conteo is not None):
            continue
        fuentes[capa] = {
            "capa": capa, "titulo": r.get("titulo") or ETIQUETAS.get(capa) or capa,
            "fuente": r.get("fuente"), "editor": r.get("editor") or r.get("fuente"),
            "licencia": r.get("licencia"),
            "actualizado": r.get("actualizado") or r.get("descargado"),
            "descargado": r.get("descargado"),
            "features": conteo,
            "fecha_dato": r.get("fecha_dato"),   # el año del aforo, no la fecha de descarga
            "url": r.get("url"), "metodo": r.get("metodo"),
        }

    # PHES: un recibo, dos lecturas de la misma capa. La limpia ya entra por el alias; la de
    # exclusión protegida declara su propio recuento en el mismo recibo (190 de 901).
    r = leer("phes_anu_espana_recibo.json", {})
    if r.get("features") is not None:
        for capa, titulo, feats in (
            ("phes", "PHES · sitios viables", r.get("features")),
            ("phes-protegidos", "PHES · excluidos por protección",
             r.get("lista_corta_en_protegido") or 0),
        ):
            fuentes[capa] = {
                "capa": capa, "titulo": titulo,
                "fuente": r.get("fuente"), "editor": r.get("editor") or r.get("fuente"),
                "licencia": r.get("licencia"),
                "actualizado": r.get("actualizado") or r.get("descargado"),
                "descargado": r.get("descargado"),
                "features": feats,
                "url": r.get("url"), "metodo": r.get("metodo"),
            }

    # EDAR: una sola capa con las tres fuentes fundidas; su ficha manda sobre la de OSM a secas.
    r = leer("edar_unificado_recibo.json", {})
    if r.get("features") is not None:
        fuentes["edar"] = {
            "capa": "edar", "titulo": r.get("titulo") or "EDAR · depuradoras unificadas",
            "fuente": r.get("fuente"), "editor": r.get("editor"),
            "licencia": r.get("licencia"), "actualizado": r.get("descargado"),
            "descargado": r.get("descargado"), "features": r.get("features"),
            "url": r.get("url"), "metodo": r.get("metodo"),
        }

    # Vistas temáticas del mismo perfil municipal, no nuevos municipios.
    r = leer("perfil_municipal_recibo.json", {})
    if r:
        base = {"fuente": "MITECO", "editor": r["fuente"], "licencia": r["licencia"],
                "actualizado": "2023", "descargado": r["descargado"],
                "features": r["objetos"], "url": r["endpoint"],
                "metodo": r["regla"], "nota": "Puntos representativos por municipio; no son ubicaciones de los servicios."}
        for cid, titulo in etiquetas_del_visor().items():
            if cid.startswith("perfil-"):
                fuentes[cid] = dict(base, capa=cid, titulo=titulo)
                if cid != "perfil-municipal":
                    fuentes[cid]["alias_de"] = "perfil-municipal"

    # Origen del dato para TODAS las capas, en el mismo sitio y con la misma regla: si un dato
    # sale de un PDF, de las capas de un visor ajeno o de un CSV descargado, se dice aquí.
    for k, v in fuentes.items():
        if k in ORIGEN:
            clave, texto = ORIGEN[k]
        else:
            clave, texto = clasificar_origen(v)
        v["origen"] = clave
        v["origen_txt"] = ORIGEN_TXT[clave]
        v["origen_detalle"] = texto

    sim = leer("simplificado/_recibo.json", {})
    simpl = {os.path.basename(c["id"]): c for c in sim.get("capas", [])}

    # Peso real de cada capa, en bytes de GeoJSON. El visor lo usa para su presupuesto de memoria
    # (`estimar` con `features` se queda corto en polígonos: 9.952 incendios son 26 MB, no 15).
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import cifras as _cifras
        capas_visor = _cifras.leer_array_capas(open(os.path.join(RAIZ, "index.html"),
                                                    encoding="utf-8").read())
    except Exception:
        capas_visor = []
    for c in capas_visor:
        v = fuentes.get(c.get("id"))
        if v is None:
            continue
        carpeta = c.get("carpeta")
        ruta_cap = os.path.join(RAIZ, carpeta) if carpeta else None
        if ruta_cap and os.path.isdir(ruta_cap):
            v["bytes"] = sum(os.path.getsize(os.path.join(ruta_cap, f))
                             for f in os.listdir(ruta_cap) if f.endswith(".geojson"))
        else:
            ruta_fich = os.path.join(RAIZ, c.get("fichero") or "")
            if os.path.exists(ruta_fich):
                v["bytes"] = os.path.getsize(ruta_fich)

    # --- Oleada 23-dic-2026: las 10 capas de fuentes originales. Se leen de su recibo, que
    # es el que declara fuente, licencia, url y metodo. Si el recibo no está (capa no
    # regenerada todavía), no se inventa nada y la capa simplemente no entra.
    for capa, fich, titulo in (
        ("cnmc-capacidad-distribucion", "cnmc-capacidad-distribucion_recibo.json",
         "Capacidad de acceso a la red de distribución (CNMC)"),
        ("electricidad-municipal-icaen", "electricidad-municipal-icaen_recibo.json", "Electricidad municipal por sector · Cataluña (ICAEN)"),
        ("cnmc-demanda-distribucion", "cnmc-demanda-distribucion_recibo.json",
         "Demanda en la red de distribución (CNMC)"),
        ("dgt-zbe", "dgt-zbe_recibo.json", "Zonas de bajas emisiones (DGT)"),
        ("dgt-radares", "dgt-radares_recibo.json", "Radares y tramos de velocidad media (DGT)"),
        ("dgt-tramos-invive", "dgt-tramos-invive_recibo.json", "Tramos INVIVE con riesgo (DGT)"),
        ("dgt-tramos-tefiva", "dgt-tramos-tefiva_recibo.json", "Tramos TEFIVA con riesgo de atasco (DGT)"),
        ("dgt-tramos-riesgo-motos", "dgt-tramos-riesgo-motos_recibo.json", "Tramos con riesgo de moto (DGT)"),
        ("prtr-emisiones-electricas", "prtr-emisiones-electricas_recibo.json",
         "Emisiones declaradas por centrales eléctricas (PRTR 2024)"),
        ("aemet-estaciones", "aemet-estaciones_recibo.json", "Estaciones de observación (AEMET)"),
        ("aemet-playas", "aemet-playas_recibo.json", "Playas con su estado del mar (AEMET)"),
        ("aemet-municipios", "aemet-municipios_recibo.json", "Municipios con predicción horaria (AEMET)"),
        ("opensky-vuelos", "opensky-vuelos_recibo.json", "Vuelos en el aire sobre España (OpenSky)"),
    ):
        r = leer(fich, {})
        if r:
            fuentes[capa] = {
                "capa": capa, "titulo": titulo,
                "fuente": r.get("fuente"), "editor": r.get("editor") or r.get("fuente"),
                "licencia": r.get("licencia"),
                "actualizado": (r.get("descargado") or "")[:10] or None,
                "descargado": (r.get("descargado") or "")[:10] or None,
                "features": r.get("features"),
                "url": r.get("url"), "metodo": r.get("metodo") or r.get("producto"),
            }

    encuesta = leer("crtm-esm24_recibo.json", {})
    if encuesta:
        clave, detalle = ORIGEN["crtm-esm24"]
        fuentes["crtm-esm24"] = dict(encuesta, origen=clave, origen_txt=ORIGEN_TXT[clave],
                                       origen_detalle=detalle)
    fuentes.update(leer("inundacion_wms.json", {}))
    fuentes.update(leer("agua-sectorial_recibo.json", {}))
    fuentes.update(leer("madrid-abiertos_recibo.json", {}))
    fuentes.update(leer("ines-redes_wms.json", {}))
    fuentes["ree-demanda-enlaces"] = dict(capa="ree-demanda-enlaces",titulo="Demanda mensual · consulta en REE (2025)",
        fuente="REE",editor="Red Eléctrica",url="https://www.ree.es/es/apidatos",features=19,
        licencia="Consulta en origen",actualizado="2025",descargado="2026-12-30",origen="api",origen_txt="API",
        metodo="Índice geográfico de enlaces directos. Sin valores de demanda alojados.")
    if "electricidad-municipal-icaen" in fuentes:
        fuentes["electricidad-municipal-icaen"].update(fecha_dato=str(leer("electricidad-municipal-icaen_recibo.json", {})["hasta"]), origen="api", origen_txt="API")
    ruta_auto = os.path.join(DATOS, "fichas_auto.json")
    if os.path.exists(ruta_auto):
        auto = json.load(open(ruta_auto, encoding="utf-8"))
        for k, v in auto.items():
            v.setdefault("descargado", v.get("fecha"))
            v.setdefault("actualizado", v.get("fecha"))
            v.setdefault("organismo", "MITECO")
            v.setdefault("origen_txt", "API OGC")
            fuentes.setdefault(k, v)

    for cid, ficha in fuentes.items():
        producto = producto_ign(cid, ficha)
        if producto and producto != ficha.get("url"):
            ficha["url"] = producto
            ficha["origen"] = "api"
            ficha["origen_txt"] = "API REST del IGN"
            ficha["origen_detalle"] = ficha["metodo"]
            ficha["actualizado"] = None

    base_sub = "miteco-agua-estado-masas-aguasub-2027-global"
    if base_sub in fuentes:
        fuentes["masas-agua-sub"] = dict(fuentes[base_sub], capa="masas-agua-sub",
                                         titulo="Estado masas de agua subterránea (2027)")
    recibo = os.path.join(DATOS, "cantabria_recibo.json")
    if os.path.exists(recibo):
        with open(recibo, encoding="utf-8") as archivo:
            r = json.load(archivo)
        fuentes["cantabria"] = dict(capa="cantabria", titulo="Cantabria (CCAA)",
            fuente="Eurostat GISCO", editor="Eurostat GISCO", url=r["url"], licencia=r["licencia"],
            descargado=r["fecha"][:10], actualizado=r["fecha"][:10], origen="api",
            origen_txt="API REST de Eurostat (GISCO)",
            metodo="Límite autonómico de Cantabria · NUTS")
    salida = {
        "generado": HOY,
        "nota": "Generado por scripts/fuentes_visor.py desde los recibos reales. "
                "No se edita a mano.",
        "capas": fuentes,
        "simplificacion": simpl,
        "total_capas": len(fuentes),
    }
    ruta = os.path.join(DATOS, "fuentes.json")
    json.dump(salida, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    for k, v in sorted(fuentes.items()):
        print("  %-22s %-34s %s  %s" % (k, v.get("fuente", "—")[:34], (v.get("licencia") or "—")[:12],
                                        v.get("actualizado") or "—"))
    print("\n%d capas -> datos/fuentes.json" % len(fuentes))


if __name__ == "__main__":
    main()
