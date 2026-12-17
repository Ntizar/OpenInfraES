#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Oleada 2 (bis): capas WFS que quedaron pendientes tras el SIGKILL (137).

El proceso anterior murió al hacer json.load de ruido-aglomeraciones-lden (346 MB, 13950 features).
Ahora se pide PAGINADO (COUNT/STARTINDEX), se simplifica cada página y se escribe en streaming a
un JSONL; al final se ensambla el FeatureCollection. Memoria acotada (~1 página).

Capas: ruido-aglomeraciones-lden, ruido-aeropuertos-lden, evalacion-co-zonas, sondeos-catalogo,
censo-vertidos, demarcaciones-marinas, poem-ambito.
(Se descartan dpmt-terrenos y servidumbre-proteccion-costas: YA existen como miteco-costas-*.)
"""
from __future__ import annotations
import json, os, subprocess, sys, datetime, tempfile, time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
UA = "Mozilla/5.0 (X11; Linux x86_64) OpenInfraES/1.0"
HOY = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
SOLO = next((a for a in sys.argv[1:] if not a.startswith("--")), None)

CAPAS = [
    # ruido-aglomeraciones-lden NO va: ya existe como WMS (id ruido-lden, mismo typename
    # evaluacionambiental:mer_aglomeracion_lden) y su WFS son 346 MB (13950 polígonos).
    # idem ruido-ln. Solo se baja por WFS lo que no está ya como capa.
    ("ruido-aeropuertos-lden", "https://gis.miteco.gob.es/geoserver/evaluacionambiental/wfs",
     "evaluacionambiental:mer_aeropuerto_lden", "Zonas de ruido Lden · aeropuertos",
     "MITECO", "https://www.certac.miteco.gob.es", 200),
    ("evalacion-co-zonas", "https://gis.miteco.gob.es/geoserver/evaluacionambiental/wfs",
     "evaluacionambiental:vgs_ca_vevaluacion_zonas_situacion_CO", "Evaluación de calidad del aire · CO (zonas)",
     "MITECO", "https://www.calidad-aire.miteco.gob.es", 20),
    ("sondeos-catalogo", "https://gis.miteco.gob.es/geoserver/agua/wfs",
     "agua:sondeos", "Catálogo de sondeos (aguas subterráneas)",
     "MITECO · CHs", "https://gis.miteco.gob.es/geoserver/web/", 1000),
    ("censo-vertidos", "https://gis.miteco.gob.es/geoserver/agua/wfs",
     "agua:CNV", "Censo Nacional de Vertidos",
     "MITECO · CHs", "https://gis.miteco.gob.es/geoserver/web/", 2000),
    ("demarcaciones-marinas", "https://gis.miteco.gob.es/geoserver/costas/wfs",
     "costas:demarcaciones_marinas", "Demarcaciones marinas",
     "MITECO · Costas", "https://www.miteco.gob.es/es/costas/", 200),
    ("poem-ambito", "https://gis.miteco.gob.es/geoserver/costas/wfs",
     "costas:poem_ambito", "Ámbito espacial del POEM",
     "MITECO · Costas", "https://www.miteco.gob.es/es/costas/", 200),
]


def simplifica_geom(g, dec=5):
    """Redondea coordenadas a dec decimales (5 ~ 1 m; 4 ~ 11 m)."""
    if not g or not g.get("coordinates"):
        return g
    t = g.get("type")
    c = g["coordinates"]
    if t == "Point":
        return {"type": t, "coordinates": [round(c[0], dec), round(c[1], dec)]}
    def rd(x):
        if isinstance(x[0], (int, float)):
            return [round(x[0], dec), round(x[1], dec)]
        return [rd(y) for y in x]
    return {"type": t, "coordinates": rd(c)}


def pagina(serv, tn, count, start, tope=120):
    url = (f"{serv}?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAME={tn}"
           f"&OUTPUTFORMAT=application/json&SORTBY=objectid&COUNT={count}&STARTINDEX={start}")
    tmp = tempfile.mktemp(suffix=".json", dir="/tmp")
    r = subprocess.run(["curl", "-s", "-L", "--max-time", str(tope), "-A", UA, "-o", tmp,
                        "-w", "%{http_code}", url], capture_output=True, text=True, timeout=tope + 20)
    code = (r.stdout or "").strip()[-3:]
    if code not in ("200", "206") or not os.path.exists(tmp) or os.path.getsize(tmp) < 60:
        os.path.exists(tmp) and os.unlink(tmp)
        return None, code
    try:
        with open(tmp, "r", encoding="utf-8") as fh:
            d = json.load(fh)
    except Exception as e:
        os.unlink(tmp)
        return None, f"json-err {e}"
    os.unlink(tmp)
    return d, code


def procesar(base, serv, tn, titulo, fuente, url_doc, count):
    print(f"\n### {base} ({tn}) count={count}")
    jsonl = os.path.join("/tmp", f"{base}.jsonl")
    out = open(jsonl, "w", encoding="utf-8")
    total = 0
    start = 0
    matched = None
    t0 = time.time()
    while True:
        d, code = pagina(serv, tn, count, start)
        if d is None:
            print(f"  !! página start={start}: {code}")
            break
        if matched is None:
            matched = d.get("numberMatched") or d.get("totalFeatures")
        feats = d.get("features") or []
        if not feats:
            break
        for f in feats:
            if f.get("geometry"):
                f["geometry"] = simplifica_geom(f["geometry"], 5)
            out.write(json.dumps(f, ensure_ascii=False) + "\n")
        total += len(feats)
        start += len(feats)
        if total % (count * 5) == 0 or len(feats) < count:
            print(f"  {total}/{matched} ({time.time()-t0:.0f}s)")
        if len(feats) < count:
            break
    out.close()
    if total == 0:
        os.unlink(jsonl)
        print("  !! sin features")
        return
    # ensamblar FeatureCollection
    geo = os.path.join(DATOS, base + ".geojson")
    with open(geo, "w", encoding="utf-8") as g:
        g.write('{"type":"FeatureCollection","features":[')
        first = True
        with open(jsonl, "r", encoding="utf-8") as fh:
            for line in fh:
                if not first:
                    g.write(",")
                g.write(line.rstrip("\n"))
                first = False
        g.write("]}")
    os.unlink(jsonl)
    mb = os.path.getsize(geo) / 1024 / 1024
    rb = {"fecha": HOY, "capa": base, "fichero": f"datos/{base}.geojson",
          "titulo": titulo, "fuente": fuente, "url": url_doc,
          "licencia": "Reutilización Ley 37/2007 · " + fuente.split("·")[0].strip(),
          "features": total, "metodo": f"WFS GetFeature {tn} paginado (COUNT={count}) + coords 5 dec",
          "servicio": serv, "typename": tn, "nota": f"{total} features",
          "bytes": os.path.getsize(geo)}
    json.dump(rb, open(os.path.join(DATOS, base + "_recibo.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"  {base}: {total} features -> {mb:.1f} MB")


for base, serv, tn, titulo, fuente, url_doc, count in CAPAS:
    if SOLO and base != SOLO:
        continue
    procesar(base, serv, tn, titulo, fuente, url_doc, count)

print("\noleada 2 bis terminada")