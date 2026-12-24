#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IMD de tráfico de las redes autonómicas -> datos/trafico_ccaa.geojson.

Cada comunidad publica a su manera: la Comunitat Valenciana por WFS (GML, 2009-2025), Aragón
por ArcGIS REST (DGA 2022 y MITMA 2021), Navarra por WFS IDENA, Bizkaia por ArcGIS de la DFB y
la Comunidad de Madrid por el WFS del GeoServer IDEM de la DGC. Este script los funde en una
sola capa con dos campos que mandan: `ccaa` (para filtrar en el visor) y `anio` (para no
disfrazar la fecha).

La base estatal es la IMD por tramo de HERMES (`trafico_imd.py`, año 2024 en el servicio desde
abril de 2026); las comunidades que publican por su cuenta van por delante o por detrás (Aragón
2022, Bizkaia 2025) y cada tramo lleva su `anio`.
"""
import datetime
import json
import math
import os
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(RAIZ, "datos")
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36")
NS = {"ms": "http://mapserver.gis.umn.edu/mapserver", "gml": "http://www.opengis.net/gml/3.2",
      "wfs": "http://www.opengis.net/wfs/2.0"}

ESCALONES = ((2000, "#22c55e"), (5000, "#84cc16"), (10000, "#eab308"),
             (25000, "#f97316"), (50000, "#ef4444"))


def color(imd):
    for tope, col in ESCALONES:
        if (imd or 0) < tope:
            return col
    return "#7f1d1d"


def entero(v):
    try:
        return int(float(str(v).replace("%", "").replace(",", ".")))
    except (TypeError, ValueError):
        return None


def largo_km(partes):
    """Longitud real del tramo a partir de sus vertices: `SHAPE_LENG` de la DGA viene a 0 y
    `LONGITUD` del MITMA ya esta en km, asi que se mide aqui y no se depende de ninguno."""
    total = 0.0
    for tramo in partes:
        for (x1, y1), (x2, y2) in zip(tramo, tramo[1:]):
            dx = (x2 - x1) * 111.32 * math.cos(math.radians((y1 + y2) / 2))
            dy = (y2 - y1) * 110.57
            total += math.hypot(dx, dy)
    return round(total, 2) or None


def limpia(coords, dec=4, paso=0.0005):
    """Redondea y adelgaza: un vertice cada ~50 m basta para leer una carretera a zoom de
    provincia, y el original traia uno cada 5 m (10 MB de GeoJSON por dos comunidades)."""
    out = []
    for c in coords:
        p = [round(c[0], dec), round(c[1], dec)]
        if not out:
            out.append(p)
            continue
        if abs(p[0] - out[-1][0]) < paso and abs(p[1] - out[-1][1]) < paso:
            continue
        out.append(p)
    if len(coords) > 1:
        fin = [round(coords[-1][0], dec), round(coords[-1][1], dec)]
        if len(out) > 1 and out[-1] != fin:
            out[-1] = fin
        if len(out) < 2:      # tramo mas corto que el paso: se queda con sus dos extremos
            ini = [round(coords[0][0], dec), round(coords[0][1], dec)]
            if ini != fin:
                out = [ini, fin]
    return out


# ---------------------------------------------------------------- provincia -> comunidad
# La capa nacional trae `provincia`; para filtrar por comunidad hace falta este mapa. Se
# escriben las dos formas oficiales donde las hay (Alicante/Alacant) porque el dato viene asi.
PROVINCIA_A_CCAA = {
    "Almería": "Andalucía", "Cádiz": "Andalucía", "Córdoba": "Andalucía", "Granada": "Andalucía",
    "Huelva": "Andalucía", "Jaén": "Andalucía", "Málaga": "Andalucía", "Sevilla": "Andalucía",
    "Huesca": "Aragón", "Teruel": "Aragón", "Zaragoza": "Aragón",
    "Asturias": "Principado de Asturias",
    "Illes Balears": "Illes Balears", "Baleares": "Illes Balears",
    "Las Palmas": "Canarias", "Santa Cruz de Tenerife": "Canarias",
    "Cantabria": "Cantabria",
    "Ávila": "Castilla y León", "Burgos": "Castilla y León", "León": "Castilla y León",
    "Palencia": "Castilla y León", "Salamanca": "Castilla y León", "Segovia": "Castilla y León",
    "Soria": "Castilla y León", "Valladolid": "Castilla y León", "Zamora": "Castilla y León",
    "Albacete": "Castilla-La Mancha", "Ciudad Real": "Castilla-La Mancha",
    "Cuenca": "Castilla-La Mancha", "Guadalajara": "Castilla-La Mancha", "Toledo": "Castilla-La Mancha",
    "Barcelona": "Cataluña", "Girona": "Cataluña", "Lleida": "Cataluña", "Tarragona": "Cataluña",
    "Alicante/Alacant": "Comunitat Valenciana", "Castellón/Castelló": "Comunitat Valenciana",
    "Valencia/València": "Comunitat Valenciana",
    "Alicante": "Comunitat Valenciana", "Castellón": "Comunitat Valenciana",
    "Valencia": "Comunitat Valenciana",  # HERMES nombra la provincia sin la forma cooficial
    "Badajoz": "Extremadura", "Cáceres": "Extremadura",
    "A Coruña": "Galicia", "Lugo": "Galicia", "Ourense": "Galicia", "Pontevedra": "Galicia",
    "La Rioja": "La Rioja", "Madrid": "Comunidad de Madrid", "Murcia": "Región de Murcia",
    "Navarra": "Navarra",
    "Araba/Álava": "País Vasco", "Gipuzkoa": "País Vasco", "Bizkaia": "País Vasco",
    "Álava": "País Vasco",
    "Ceuta": "Ceuta", "Melilla": "Melilla",
}


def ccaa_de(provincia):
    p = (provincia or "").strip()
    return PROVINCIA_A_CCAA.get(p, p or "Sin provincia")


# ---------------------------------------------------------------- red del Estado (MITMA 2021)
# Ya esta descargada por trafico_imd.py: aqui solo se etiqueta con su comunidad para que el
# selector del visor la pueda filtrar. Es lo que da cobertura en las 17 comunidades y las dos
# ciudades autonomas; en Pais Vasco, Navarra, Baleares y Canarias apenas hay red del Estado.
def nacional():
    """Tramos de la RCE: trafico_imd.geojson (HERMES, 2024) con la provincia -> comunidad."""
    with open(os.path.join(DEST, "trafico_imd.geojson"), encoding="utf-8") as fh:
        gj = json.load(fh)
    salida = []
    for f in gj.get("features") or []:
        a, g = f.get("properties") or {}, f.get("geometry")
        if not g:
            continue
        imd = entero(a.get("imd"))
        pesado = entero(a.get("imd_pesado"))
        salida.append({"type": "Feature", "geometry": g, "properties": {
            "ccaa": ccaa_de(a.get("provincia")), "anio": a.get("anio") or 2024,
            "red": "Estatal", "fuente": "MITMA",
            "carretera": a.get("carretera"), "tipo": a.get("tipo"),
            "titular": a.get("titular") or "Estatal",
            "pk_inicio": a.get("pk_inicio"), "pk_fin": a.get("pk_fin"),
            "km": a.get("km"), "imd": imd,
            "pesados_pct": round(100.0 * pesado / imd) if (pesado is not None and imd) else None,
            "color": a.get("color") or color(imd)}})
    print("  Estatal MITMA: %d" % len(salida))
    return salida


# ---------------------------------------------------------------- Comunitat Valenciana (WFS)
CV = "https://terramapas.icv.gva.es/0902_Aforos"
CV_ANIO = 2025


def valencia():
    """WFS 2.0 de MapServer: solo devuelve GML, y con el orden lat/lon (EPSG:4326 OGC)."""
    salida, ini, lote = [], 0, 1000
    while True:
        p = {"service": "WFS", "version": "2.0.0", "request": "GetFeature",
             "typeNames": "ms:Aforos%d" % CV_ANIO, "count": str(lote),
             "startIndex": str(ini), "srsName": "EPSG:4326"}
        url = CV + "?" + urllib.parse.urlencode(p)
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}),
                                     timeout=180).read()
        root = ET.fromstring(raw)
        n = 0
        for miembro in root.findall("wfs:member", NS):
            for feat in miembro:
                n += 1
                props = {c.tag.split("}")[1]: (c.text or "").strip() for c in feat
                         if not c.tag.endswith("boundedBy") and not c.tag.endswith("msGeometry")}
                geom = None
                for c in feat:
                    if not c.tag.endswith("msGeometry"):
                        continue
                    lineas = [e for e in c.iter() if e.tag.endswith("LineString")]
                    partes = []
                    for ln in lineas:
                        ps = [e for e in ln.iter() if e.tag.endswith("posList") or e.tag.endswith("pos")]
                        coords = []
                        for e in ps:
                            vals = (e.text or "").split()
                            if e.tag.endswith("posList"):
                                for i in range(0, len(vals) - 1, 2):
                                    coords.append([float(vals[i + 1]), float(vals[i])])
                            elif len(vals) >= 2:
                                coords.append([float(vals[1]), float(vals[0])])
                        coords = limpia(coords)
                        if len(coords) >= 2:
                            partes.append(coords)
                    if len(partes) == 1:
                        geom = {"type": "LineString", "coordinates": partes[0]}
                    elif partes:
                        geom = {"type": "MultiLineString", "coordinates": partes}
                if not geom:
                    continue
                imd = entero(props.get("imd"))
                salida.append({"type": "Feature", "geometry": geom, "properties": {
                    "ccaa": "Comunitat Valenciana", "anio": CV_ANIO,
                    "red": "Autonómica", "fuente": "GVA",
                    "carretera": props.get("carretera") or None,
                    "tipo": props.get("tipo_calzada") or None,
                    "titular": props.get("titular") or None,
                    "pk_inicio": props.get("pk_inicio"), "pk_fin": props.get("pk_fin"),
                    "km": round(float(props.get("longitudm_real") or 0) / 1000, 2) or None,
                    "imd": imd, "pesados_pct": entero(props.get("vehiculo_pesados_zp")),
                    "color": color(imd)}})
        print("  CV: %d acumulados" % len(salida))
        if n < lote:
            break
        ini += lote
    return salida


# ---------------------------------------------------------------- Aragón (ArcGIS REST)
AR = ("https://idearagon.aragon.es/servicios/rest/services/CARRETERAS/"
      "AFOROS_ARAGON_GENERICO/MapServer")
AR_CAPAS = ((1, "DGA", 2022),)   # el MITMA de Aragon ya llega por la capa nacional


def aragon():
    salida = []
    for capa, red, anio in AR_CAPAS:
        base = "%s/%d/query" % (AR, capa)
        ini = 0
        while True:
            # Esta capa NO soporta f=geojson (error 400): se pide Esri JSON en 4326 y se
            # convierte aqui. Es el mismo dato, con `paths` en vez de `coordinates`.
            p = {"where": "1=1", "outFields": "*", "returnGeometry": "true", "outSR": 4326,
                 "f": "json", "resultOffset": ini, "resultRecordCount": 1000}
            d = json.load(urllib.request.urlopen(
                urllib.request.Request(base + "?" + urllib.parse.urlencode(p),
                                       headers={"User-Agent": UA}), timeout=180))
            lote = d.get("features") or []
            for f in lote:
                a = f.get("attributes") or {}
                paths = (f.get("geometry") or {}).get("paths") or []
                crudo = [[[c[0], c[1]] for c in tramo] for tramo in paths]
                crudo = [x for x in crudo if len(x) >= 2]
                if not crudo:
                    continue
                # La longitud se mide sobre el trazado original, no sobre el adelgazado:
                # quitar vertices recorta metros y el km dejaria de cuadrar con el del aforo.
                km = largo_km(crudo)
                partes = [x for x in (limpia(t) for t in crudo) if len(x) >= 2]
                if not partes:
                    continue
                geom = ({"type": "LineString", "coordinates": partes[0]} if len(partes) == 1
                        else {"type": "MultiLineString", "coordinates": partes})
                imd = entero(a.get("IMD") if red == "DGA" else a.get("IMD_TOTAL"))
                pct = entero(a.get("PORCEN_PES"))
                if pct is None and imd and entero(a.get("IMD_PESADO")) is not None:
                    pct = round(100.0 * entero(a.get("IMD_PESADO")) / imd)
                salida.append({"type": "Feature", "geometry": geom, "properties": {
                    "ccaa": "Aragón", "anio": anio,
                    "red": "Autonómica" if red == "DGA" else "Estatal", "fuente": red,
                    "carretera": (a.get("CTRA") or a.get("CARRETERA") or "").strip() or None,
                    "tipo": (a.get("DESCRIPCIO") or a.get("TIPO") or None),
                    "titular": red,
                    "pk_inicio": a.get("PKI") if red == "DGA" else a.get("PK_INICIO"),
                    "pk_fin": a.get("PKF") if red == "DGA" else a.get("PK_FIN"),
                    "km": km,
                    "imd": imd,
                    "pesados_pct": pct,
                    "color": color(imd)}})
            print("  AR %s %d: %d" % (red, anio, len(salida)))
            if len(lote) < 1000:
                break
            ini += 1000
    return salida


def pide(url, intentos=3):
    for i in range(intentos):
        try:
            return urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120).read()
        except Exception:
            if i == intentos - 1:
                raise
            import time
            time.sleep(2 + 3 * i)


def _tramos(geometrias, props, km_fijo=None):
    """Convierte las geometrias de una consulta en features con el esquema comun del visor.

    `km_fijo` sirve cuando la fuente ya publica la longitud y es mas fiable que medirla.
    """
    salida = []
    for crudo in geometrias:
        crudo = [x for x in crudo if len(x) >= 2]
        if len(crudo) < 2:
            continue
        km = km_fijo if km_fijo else largo_km([crudo])
        partes = [x for x in (limpia(t) for t in [crudo]) if len(x) >= 2]
        if not partes:
            continue
        p = dict(props)
        p["km"] = round(km, 3) if km else None
        p["color"] = color(p.get("imd"))
        geom = ({"type": "LineString", "coordinates": partes[0]} if len(partes) == 1
                else {"type": "MultiLineString", "coordinates": partes})
        salida.append({"type": "Feature", "geometry": geom, "properties": p})
    return salida


# ---------------------------------------------------------------- Navarra (WFS IDENA)
NAVARRA = ("https://idena.navarra.es/ogc/wfs?service=WFS&version=2.0.0&request=GetFeature"
           "&typeNames=IDENA:INFRAE_Lin_AforoTrafico_DT&srsName=EPSG:4326&count=2000"
           "&outputFormat=application/json")


def navarra():
    d = json.loads(pide(NAVARRA))
    salida = []
    for f in d.get("features") or []:
        a, g = f.get("properties") or {}, f.get("geometry") or {}
        if not g.get("coordinates"):
            continue
        coords = g["coordinates"] if g.get("type", "").startswith("Multi") else [g["coordinates"]]
        imd, pesado = entero(a.get("IMDTOTAL")), entero(a.get("IMDPESADOS"))
        salida += _tramos(coords, {
            "ccaa": "Navarra", "provincia": "Navarra",
            "anio": entero(str(a.get("FECHADATE") or "")[:4]) or 2024,
            "red": "Autonómica", "fuente": "Gobierno de Navarra",
            "carretera": (a.get("CARRETERA") or "").strip() or None,
            "tipo": a.get("TIPO"), "titular": "Gobierno de Navarra",
            "estacion": a.get("ESTACION"),
            "pk_inicio": a.get("PKORIGEN"), "pk_fin": a.get("PKFINAL"),
            "imd": imd,
            "pesados_pct": round(100.0 * pesado / imd) if (pesado is not None and imd) else None})
    print("  Navarra: %d tramos" % len(salida))
    return salida


# ---------------------------------------------------------------- Bizkaia (ArcGIS DFB)
BIZKAIA = "https://geo.bizkaia.eus/arcgisserver/rest/services/Garraioa_Transporte/GHCN/MapServer"


def bizkaia():
    # La capa de tramos solo trae el codigo de estacion; el nombre de la via esta en la de
    # puntos, asi que se cruzan por CODIGO_ESTACION.
    carreteras = {}
    try:
        d = json.loads(pide(BIZKAIA + "/29/query?where=1%3D1&outFields=CODIGO_ESTACION,CODCARRE"
                            "&returnGeometry=false&f=json&resultRecordCount=2000"))
        for f in d.get("features") or []:
            a = f.get("attributes") or {}
            if a.get("CODIGO_ESTACION"):
                carreteras[str(a["CODIGO_ESTACION"]).strip()] = (a.get("CODCARRE") or "").strip()
    except Exception as e:
        print("  Bizkaia: sin nombres de via (%s)" % str(e)[:50])
    salida, offset = [], 0
    while True:
        u = (BIZKAIA + "/127/query?where=1%3D1&outFields=*&returnGeometry=true&outSR=4326"
             "&f=geojson&resultRecordCount=1000&resultOffset=" + str(offset))
        d = json.loads(pide(u))
        lote = d.get("features") or []
        for f in lote:
            a, g = f.get("properties") or {}, f.get("geometry") or {}
            if not g.get("coordinates"):
                continue
            coords = g["coordinates"] if g.get("type", "").startswith("Multi") else [g["coordinates"]]
            largo = a.get("Shape.STLength()") or 0
            cod = str(a.get("CODIGO_ESTACION") or "").strip()
            salida += _tramos(coords, {
                "ccaa": "País Vasco", "provincia": "Bizkaia",
                "anio": entero(a.get("ANIO")), "red": "Foral",
                "fuente": "Diputación Foral de Bizkaia",
                "carretera": carreteras.get(cod) or None,
                "tipo": None, "titular": "Diputación Foral de Bizkaia",
                "estacion": cod,
                "pk_inicio": None, "pk_fin": None,
                "imd": entero(a.get("IMD")),
                "pesados_pct": a.get("PESA_M_P")}, km_fijo=largo / 1000.0 if largo else None)
        if len(lote) < 1000:
            break
        offset += 1000
    print("  Bizkaia: %d tramos" % len(salida))
    return salida


# ------------------------------------------- Comunidad de Madrid (GeoServer IDEM · DGC)
# El portal de datos abiertos (datos.comunidad.madrid, conjunto 1906160) solo da la media de la
# red y los vehículos-km por año: no hay aforo por estación en CSV ni en JSON. El estudio anual
# «Tráfico-IMD» sale en PDF sin capa de texto (es imagen) y el ZIP por carretera pesa 1,4 GB de
# perfiles horarios. El dato por tramo con coordenadas está en el GeoServer del visor de
# carreteras de la DGC (IDEM), que es de donde bebe ese PDF: WFS, GeoJSON, año en el nombre de
# la capa (…_24 = 2024). Comprobado contra el estudio: la IMD media ponderada por km sale 8.952
# y la de pesados 738, y el estudio publica 8.956 y 739.
IDEM_WFS = ("https://idem.comunidad.madrid/geoserver3/wfs?service=WFS&version=1.1.0"
            "&request=GetFeature&typeName=%s&outputFormat=application/json&srsName=EPSG:4326")
MADRID_ANIO = 2024


def madrid(anio=MADRID_ANIO):
    """WFS del GeoServer IDEM (DGC): ya trae GeoJSON en 4326 y la longitud del tramo.

    `_tramos` parte los MultiLineString en un objeto por trozo; aquí se pide un tramo = un
    objeto (si no, un tramo partido en dos sale dos veces y suma dos veces sus km).
    La capa lleva el año en el nombre (…_24 = 2024) y hay una por año desde 2018: la serie
    anual entera se arma llamando a esta función año a año (ver `trafico_madrid_anual.py`).
    """
    capa = "IDEM_V_DGC_TRAMOS_%02d" % (anio % 100)
    d = json.loads(pide(IDEM_WFS % capa))
    salida, vistos = [], set()
    for f in d.get("features") or []:
        a, g = f.get("properties") or {}, f.get("geometry") or {}
        if not g.get("coordinates"):
            continue
        coords = g["coordinates"] if g.get("type", "").startswith("Multi") else [g["coordinates"]]
        partes = [x for x in (limpia(p) for p in coords if len(p) >= 2) if len(x) >= 2]
        if not partes:
            continue
        # La capa repite una fila (M-862: dos CDID distintos, misma estación y mismo PK).
        clave = (a.get("ID_CTRA"), a.get("PK_INICIO"), a.get("PK_FIN"), a.get("ID_ESTACION"))
        if clave in vistos:
            continue
        vistos.add(clave)
        imd, pesado = entero(a.get("IMDXX")), entero(a.get("IMDPESXX"))
        km = a.get("LONG_TRAMO")
        salida.append({"type": "Feature",
                       "geometry": ({"type": "LineString", "coordinates": partes[0]}
                                    if len(partes) == 1 else
                                    {"type": "MultiLineString", "coordinates": partes}),
                       "properties": {
                           "ccaa": "Comunidad de Madrid", "provincia": "Madrid",
                           "anio": anio, "red": "Autonómica",
                           "fuente": "Comunidad de Madrid · DGC",
                           "carretera": (a.get("ID_CTRA") or "").strip().replace("\n", "") or None,
                           "tipo": a.get("CLASE"), "titular": "Comunidad de Madrid",
                           "estacion": (str(a.get("ID_ESTACION"))
                                        if a.get("ID_ESTACION") is not None else None),
                           "pk_inicio": a.get("PK_INICIO"), "pk_fin": a.get("PK_FIN"),
                           "km": round(km, 3) if km else largo_km(coords),
                           "imd": imd,
                           "pesados_pct": (round(100.0 * pesado / imd)
                                           if (pesado is not None and imd) else None),
                           "color": color(imd)}})
    print("  Madrid %d: %d tramos" % (anio, len(salida)))
    return salida


def main():
    features = nacional() + valencia() + aragon() + navarra() + bizkaia() + madrid()
    if len(features) < 800:
        raise SystemExit("solo %d tramos: no se publica" % len(features))
    ahora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    estatal = max((f["properties"].get("anio") or 0) for f in features
                  if f["properties"].get("red") == "Estatal")
    with open(os.path.join(DEST, "trafico_ccaa.geojson"), "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "generado": ahora,
                   "fuente": "Red del Estado (MITMA · HERMES %d) y redes autonómicas (GVA 2025, "
                             "DGA 2022, Comunidad de Madrid 2024)" % estatal,
                   "features": features}, fh, ensure_ascii=False, separators=(",", ":"))
    por_ccaa = {}
    for f in features:
        x = f["properties"]
        e = por_ccaa.setdefault(x["ccaa"], {"features": 0, "anios": set(), "km": 0.0,
                                            "redes": set(), "fuentes": set()})
        e["features"] += 1
        if x.get("anio"):
            e["anios"].add(int(x["anio"]))
        e["km"] += x.get("km") or 0
        e["redes"].add(x.get("red"))
        e["fuentes"].add(x.get("fuente"))
    anios = {a for v in por_ccaa.values() for a in v["anios"]}
    # "propia" = la comunidad publica su propia red (autonomica, foral o insular); el resto solo
    # tiene lo que le pasa el Estado.
    propias = sorted(c for c, v in por_ccaa.items()
                     if v["redes"] & {"Autonómica", "Foral", "Insular"})
    con_dato = {c: v for c, v in por_ccaa.items() if v["features"]}
    rec = {"fichero": "datos/trafico_ccaa.geojson", "features": len(features),
           "fuente": "Red del Estado (MITMA · HERMES, 2024) + redes autonómicas de Comunitat Valenciana "
                     "(GVA · ICV, 2025), Aragón (DGA, 2022), Navarra (2025), Bizkaia (2025) y "
                     "Comunidad de Madrid (DGC · IDEM, 2024)",
           "editor": "MITMA · DGC / GVA · Institut Cartogràfic Valencià / Gobierno de Aragón / "
                     "Gobierno de Navarra / Diputación Foral de Bizkaia / Comunidad de Madrid · DGC",
           "url": "https://mapas.fomento.gob.es/arcgis/rest/services/Hermes/HERMES_CARRETERAS/"
                  "MapServer/198 · "
                  "https://terramapas.icv.gva.es/0902_Aforos · "
                  "https://idearagon.aragon.es/servicios/rest/services/CARRETERAS/"
                  "AFOROS_ARAGON_GENERICO/MapServer · "
                  "https://idena.navarra.es/ogc/wfs · "
                  "https://geo.bizkaia.eus/arcgisserver/rest/services/Garraioa_Transporte/GHCN/"
                  "MapServer · https://idem.comunidad.madrid/geoserver3/wfs",
           "licencia": "Reutilización con atribución (Ley 37/2007) · MITMA, GVA, DGA, Navarra, "
                       "Bizkaia y Comunidad de Madrid",
           "descargado": ahora,
           # La ficha del catalogo no debe vender frescura que no hay: manda el año más viejo
           # de la capa (Aragón 2022) aunque la base estatal esté a 2024. El año de cada tramo
           # va en el popup.
           "actualizado": "%d-12-31" % min(anios),
           "fecha_dato": "Estatal %d · %s" % (
               estatal, " · ".join("%s %d" % (c, max(por_ccaa[c]["anios"])) for c in propias)),
           "cobertura": "%d comunidades y ciudades autónomas con dato; red propia (no estatal) en %s"
                        % (len(con_dato), ", ".join(propias)),
           "metodo": "Estatal: trafico_imd.geojson (MITMA · HERMES IMD por tramo %d, "
                     "simplificado) con la provincia traducida a comunidad. CV:" % estatal +
                     " WFS 2.0 ms:Aforos2025 en GML (posList lat/lon). "
                     "AR: query f=json sobre AFOROS_ARAGON_GENERICO/1 (DGA 2022). NA: WFS IDENA "
                     "INFRAE_Lin_AforoTrafico_DT en GeoJSON. PV: ArcGIS GHCN/127 de la DFB. "
                     "MD: WFS 1.1.0 del GeoServer IDEM de la DGC, IDEM_V_DGC_TRAMOS_24 en "
                     "GeoJSON (2024; se quita una fila repetida y 4 tramos vienen sin "
                     "geometría). Redondeo a 4 decimales y un vértice cada ~50 m.",
           "detalle": {c: {"features": v["features"], "anios": sorted(v["anios"]),
                           "km": round(v["km"], 1), "redes": sorted(x for x in v["redes"] if x)}
                       for c, v in sorted(por_ccaa.items())},
           "nota": "El año va por tramo: la red del Estado es la IMD de HERMES de %d (publicada "
                   "en abril de 2026) y cada comunidad que publica por su cuenta se queda con "
                   "su año (el popup lo dice). País Vasco, Navarra, Baleares y Canarias apenas "
                   "tienen red del Estado (está transferida), así que ahí solo aparecen los "
                   "pocos tramos estatales que quedan." % estatal}
    with open(os.path.join(DEST, "trafico_ccaa_recibo.json"), "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print("trafico_ccaa: %d tramos · %s" % (len(features), rec["fecha_dato"]))


if __name__ == "__main__":
    main()
