# -*- coding: utf-8 -*-
"""Cámaras de tráfico de Cataluña (SCT) y del País Vasco (Gobierno Vasco).

La DGT no publica cámaras de estas dos comunidades: su tráfico está transferido y cada una mantiene
su red. Son fuentes oficiales, abiertas y sin clave:

- **Cataluña** — `gencat.cat/transit/opendata/cameres.xml` (WFS 1.0, GML). 38 cámaras del Servei
  Català de Trànsit más las municipales (Barcelona, Terrassa) y las de Andorra, con el operador en
  `font`. Actualización horaria.
- **País Vasco** — `opendata.euskadi.eus/.../camaras-trafico.geojson`. 131 cámaras de trafikoa.eus
  en formato GeoJSON envuelto en JSON-P (hay que quitarle el `jsonCallback(...)`).

    python scripts/camaras_ccaa.py            # escribe los dos GeoJSON y sus recibos
    python scripts/camaras_ccaa.py --probar   # cuenta y no escribe

Aviso que va en el recibo: la imagen de cada cámara se actualiza en origen cada pocos minutos; el
listado de cámaras (posición y carretera) es lo que se guarda, no la foto.
"""
import argparse
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(RAIZ, "datos")
UA = {"User-Agent": "OpenInfraES/1.0 (https://openinfraes-ntizar-ntizar.apps.nan.builders)"}

CAT_URL = "https://www.gencat.cat/transit/opendata/cameres.xml"
EUS_URL = ("https://opendata.euskadi.eus/contenidos/ds_localizaciones/camaras_trafico/"
           "opendata/camaras-trafico.geojson")

AVISO = ("La posición y la carretera de cada cámara son estables; la imagen se refresca en origen. "
         "El listado no dice si hay atasco: solo enseña el punto donde mirar.")


def local(tag):
    return tag.split("}")[-1]


def baja(url, timeout=120):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def cataluna(crudo):
    """WFS de la Generalitat: cite:cameres con gml:Point y cinco campos."""
    raiz = ET.fromstring(crudo)
    feats = []
    for el in raiz.iter():
        if local(el.tag) != "cameres":
            continue
        props = {"carretera": "", "municipio": "", "km": "", "imagen": "", "operador": "",
                 "provincia": "Barcelona"}
        coords = None
        for hijo in el:
            nombre = local(hijo.tag)
            if nombre == "geom":
                for g in hijo.iter():
                    if local(g.tag) == "coordinates" and (g.text or "").strip():
                        coords = g.text.strip()
            elif nombre == "carretera":
                props["carretera"] = (hijo.text or "").strip()
            elif nombre == "municipi":
                props["municipio"] = (hijo.text or "").strip()
            elif nombre == "pk":
                props["km"] = (hijo.text or "").strip()
            elif nombre == "link":
                props["imagen"] = (hijo.text or "").strip()
            elif nombre == "font":
                props["operador"] = (hijo.text or "").strip()
        if not coords:
            continue
        try:
            lon, lat = [float(v) for v in coords.split(",")[:2]]
        except ValueError:
            continue
        props["tipo"] = "Camara"
        props["actualizado"] = ""
        feats.append({"type": "Feature",
                      "geometry": {"type": "Point", "coordinates": [lon, lat]},
                      "properties": props})
    return feats


def euskadi(crudo):
    """GeoJSON envuelto en JSON-P: `jsonCallback({...});`."""
    txt = crudo.decode("utf-8", "replace")
    m = re.search(r"jsonCallback\(\s*(\{.*\})\s*\)\s*;?\s*$", txt, re.S)
    datos = json.loads(m.group(1) if m else txt)
    feats = []
    for f in datos.get("features") or []:
        geom = f.get("geometry") or {}
        if geom.get("type") != "Point" or len(geom.get("coordinates") or []) < 2:
            continue
        pr = f.get("properties") or {}
        props = {"carretera": (pr.get("road") or "").strip(),
                 "municipio": (pr.get("title") or "").strip(),
                 "km": (pr.get("pk") or "").strip(),
                 "imagen": (pr.get("url cam") or "").strip(),
                 "operador": "Gobierno Vasco",
                 "provincia": "",
                 "tipo": "Camara",
                 "actualizado": ""}
        feats.append({"type": "Feature", "geometry": {"type": "Point",
                                                      "coordinates": geom["coordinates"][:2]},
                      "properties": props})
    return feats


def escribe(nombre, feats, meta):
    fc = {"type": "FeatureCollection", "features": feats}
    ruta = os.path.join(DEST, "%s.geojson" % nombre)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(fc, f, ensure_ascii=False)
    operadores = sorted({p["properties"]["operador"] for p in feats if p["properties"]["operador"]})
    vias = sorted({p["properties"]["carretera"] for p in feats if p["properties"]["carretera"]})
    recibo = {"capa": nombre, "titulo": meta["titulo"], "fuente": meta["fuente"],
              "editor": meta["editor"], "licencia": meta["licencia"], "url": meta["url"],
              "crs": "EPSG:4326", "features": len(feats), "descargado": meta["fecha"],
              "metodo": "WFS/GML parseado a GeoJSON" if "gencat" in meta["url"]
                        else "GeoJSON (JSON-P) normalizado",
              "operadores": operadores, "carreteras": len(vias), "aviso": AVISO,
              "texto": "%s cámaras de %s en %d carreteras." % (len(feats), meta["editor"], len(vias))}
    with open(os.path.join(DEST, "%s_recibo.json" % nombre), "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)
    return len(feats), operadores, len(vias)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probar", action="store_true", help="cuenta y no escribe")
    a = ap.parse_args()
    import datetime
    hoy = datetime.date.today().isoformat()

    print("Cataluña · SCT")
    cat = cataluna(baja(CAT_URL))
    vias = sorted({p["properties"]["carretera"] for p in cat if p["properties"]["carretera"]})
    sin_pos = sum(1 for p in cat if not p["geometry"]["coordinates"])
    print("  %d cámaras · %d carreteras · %d sin imagen"
          % (len(cat), len(vias), sum(1 for p in cat if not p["properties"]["imagen"])))
    if not a.probar:
        n, ops, nv = escribe("sct_camaras", cat, {
            "titulo": "Cámaras de tráfico de Cataluña (SCT)",
            "fuente": "Servei Català de Trànsit · Generalitat de Catalunya",
            "editor": "Generalitat de Catalunya", "url": CAT_URL,
            "licencia": "Reutilización con atribución (Llicència oberta d'ús)", "fecha": hoy})
        print("  escrito: %d · operadores: %s" % (n, ", ".join(ops)))

    print("País Vasco · Gobierno Vasco")
    eus = euskadi(baja(EUS_URL))
    print("  %d cámaras · %d carreteras"
          % (len(eus), len({p["properties"]["carretera"] for p in eus})))
    if not a.probar:
        n, ops, nv = escribe("euskadi_camaras", eus, {
            "titulo": "Cámaras de tráfico de Euskadi",
            "fuente": "Open Data Euskadi · Gobierno Vasco (trafikoa.eus)",
            "editor": "Gobierno Vasco", "url": EUS_URL,
            "licencia": "Reutilización con atribución", "fecha": hoy})
        print("  escrito: %d · %d carreteras" % (n, nv))


if __name__ == "__main__":
    main()
