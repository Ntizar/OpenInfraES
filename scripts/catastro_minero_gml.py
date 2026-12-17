#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Catastro minero (MITECO/IGME, MapServer) — GML -> GeoJSON.

El WFS ms:seccionA solo admite GML (application/json; subtype=geojson NO está en su
formatlist). El GML trae puntos en EPSG:4258 con <gml:pos>lat lon</gml:pos>: se invierte a
[lon, lat] y se guardan los campos id, idArea, x, y.
"""
import json, os, re, subprocess, sys, datetime
import xml.etree.ElementTree as ET

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
UA = "Mozilla/5.0 (X11; Linux x86_64) OpenInfraES/1.0"
HOY = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
SERV = "https://geoportal.minetur.gob.es/cgi-bin/mapservcm"
URL = (SERV + "?SERVICE=WFS&VERSION=1.1.0&REQUEST=GetFeature&TYPENAME=ms:seccionA")

GML = "/tmp/catastro_full.gml"

def descarga():
    r = subprocess.run(["curl", "-s", "-L", "--max-time", "240", "-A", UA, "-o", GML,
                        "-w", "%{http_code}", URL], capture_output=True, text=True, timeout=260)
    return (r.stdout or "").strip()[-3:]

def main():
    code = descarga()
    print("HTTP", code, os.path.getsize(GML) // 1024, "KB")
    ns = {"gml": "http://www.opengis.net/gml", "ms": "http://mapserver.gis.umn.edu/mapserver"}
    tree = ET.parse(GML)
    feats = []
    for fm in tree.getroot().iter("{http://www.opengis.net/gml}featureMember"):
        sa = fm.find("{http://mapserver.gis.umn.edu/mapserver}seccionA")
        if sa is None:
            continue
        def txt(tag):
            el = sa.find("{http://mapserver.gis.umn.edu/mapserver}" + tag)
            return el.text if el is not None else None
        pos = sa.find(".//{http://www.opengis.net/gml}pos")
        lon = lat = None
        if pos is not None and pos.text:
            a, b = pos.text.split()[:2]
            lat, lon = float(a), float(b)          # GML 4258: lat lon
        props = {"id": int(txt("id")) if txt("id") else None,
                 "idArea": int(txt("idArea")) if txt("idArea") else None,
                 "x": float(txt("x")) if txt("x") else None,
                 "y": float(txt("y")) if txt("y") else None}
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
                      "properties": props})
    fc = {"type": "FeatureCollection", "features": feats}
    geo = os.path.join(DATOS, "catastro-minero.geojson")
    json.dump(fc, open(geo, "w", encoding="utf-8"), ensure_ascii=False)
    rb = {"fecha": HOY, "capa": "catastro-minero", "fichero": "datos/catastro-minero.geojson",
          "titulo": "Catastro minero · derechos sección A", "fuente": "MITECO · IGME",
          "url": "https://geoportal.minetur.gob.es/", "licencia": "Reutilización Ley 37/2007 · MITECO",
          "features": len(feats), "metodo": "WFS ms:seccionA (GML 3.1.1) -> GeoJSON", "servicio": SERV,
          "typename": "ms:seccionA", "nota": "derechos mineros sección A (IGME)", "bytes": os.path.getsize(geo)}
    json.dump(rb, open(os.path.join(DATOS, "catastro-minero_recibo.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("catastro-minero:", len(feats), "features ->", os.path.getsize(geo) // 1024, "KB")

if __name__ == "__main__":
    main()