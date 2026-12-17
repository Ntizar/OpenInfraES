#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Oleada 2: WFS -> GeoJSON. 17 capas de MITECO GeoServer, Puertos, IGN, Minetur.

Cada capa: GetFeature (outputFormat=json) -> FeatureCollection -> simplificación
si pesa -> datos/<base>.geojson + datos/<base>_recibo.json.

Uso: python3 scripts/oleada2_wfs.py [--probar] [solo_una_base]
"""
from __future__ import annotations
import json, os, re, subprocess, sys, datetime, tempfile, time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
UA = "Mozilla/5.0 (X11; Linux x86_64) OpenInfraES/1.0"
HOY = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
PROBAR = "--probar" in sys.argv
SOLO = next((a for a in sys.argv[1:] if not a.startswith("--")), None)

# (base, servicio, typename, version, titulo, fuente, url_doc, grupo)
CAPAS = [
    ("zonas-portuarias", "https://geoserver.puertos.es/geoserver/puertos/wfs",
     "Puertos:TN.WaterTransportNetwork.PortArea", "2.0.0",
     "Zonas portuarias", "Puertos del Estado",
     "https://www.puertos.es/es-es/Paginas/geoportal.aspx", "Mar"),
    ("caladas-portuarias", "https://geoserver.puertos.es/geoserver/puertos/wfs",
     "Puertos:TN.WaterTransportNetwork.FairwayArea", "2.0.0",
     "Caladas y fairways", "Puertos del Estado",
     "https://www.puertos.es/es-es/Paginas/geoportal.aspx", "Mar"),
    ("divisiones-administrativas", "https://www.ign.es/wfs-inspire/unidades-administrativas",
     "au:AdministrativeUnit", "2.0.0",
     "Divisiones administrativas (IGN)", "IGN · IDEe",
     "https://www.ign.es/web/ign/portal", "Territorio"),
    ("catastro-minero", "https://geoportal.minetur.gob.es/cgi-bin/mapservcm",
     "ms:seccionA", "1.1.0",
     "Catastro minero · derechos sección A", "MITECO · IGME",
     "https://geoportal.minetur.gob.es", "Territorio"),
    ("instalaciones-emision", "https://gis.miteco.gob.es/geoserver/cambioclimatico/wfs",
     "cambioclimatico:mc_inst_com_der_emision", "2.0.0",
     "Instalaciones con comercio de derechos de emisión", "MITECO",
     "https://gis.miteco.gob.es/geoserver/web/", "Clima"),
    ("estaciones-calidad-aire", "https://gis.miteco.gob.es/geoserver/evaluacionambiental/wfs",
     "evaluacionambiental:ca_red_estaciones", "2.0.0",
     "Estaciones de calidad del aire", "MITECO",
     "https://www.calidad-aire.miteco.gob.es", "Medio ambiente"),
    ("aeropuertos-evaluacion", "https://gis.miteco.gob.es/geoserver/evaluacionambiental/wfs",
     "evaluacionambiental:ume_aeropuerto", "2.0.0",
     "Aeropuertos (unidad de evaluación de ruido)", "MITECO",
     "https://www.certac.miteco.gob.es", "Medio ambiente"),
    ("aglomeraciones-ruido", "https://gis.miteco.gob.es/geoserver/evaluacionambiental/wfs",
     "evaluacionambiental:ume_aglomeracion", "2.0.0",
     "Aglomeraciones (ruido ambiental)", "MITECO",
     "https://www.certac.miteco.gob.es", "Medio ambiente"),
    ("ruido-aglomeraciones-lden", "https://gis.miteco.gob.es/geoserver/evaluacionambiental/wfs",
     "evaluacionambiental:mer_aglomeracion_lden", "2.0.0",
     "Zonas de ruido Lden · aglomeraciones", "MITECO",
     "https://www.certac.miteco.gob.es", "Medio ambiente"),
    ("ruido-aeropuertos-lden", "https://gis.miteco.gob.es/geoserver/evaluacionambiental/wfs",
     "evaluacionambiental:mer_aeropuerto_lden", "2.0.0",
     "Zonas de ruido Lden · aeropuertos", "MITECO",
     "https://www.certac.miteco.gob.es", "Medio ambiente"),
    ("evalacion-co-zonas", "https://gis.miteco.gob.es/geoserver/evaluacionambiental/wfs",
     "evaluacionambiental:vgs_ca_vevaluacion_zonas_situacion_CO", "2.0.0",
     "Evaluación de calidad del aire · CO (zonas)", "MITECO",
     "https://www.calidad-aire.miteco.gob.es", "Medio ambiente"),
    ("sondeos-catalogo", "https://gis.miteco.gob.es/geoserver/agua/wfs",
     "agua:sondeos", "2.0.0",
     "Catálogo de sondeos (aguas subterráneas)", "MITECO · CHs",
     "https://gis.miteco.gob.es/geoserver/web/", "Agua"),
    ("censo-vertidos", "https://gis.miteco.gob.es/geoserver/agua/wfs",
     "agua:CNV", "2.0.0",
     "Censo Nacional de Vertidos", "MITECO · CHs",
     "https://gis.miteco.gob.es/geoserver/web/", "Agua"),
    ("dpmt-terrenos", "https://gis.miteco.gob.es/geoserver/costas/wfs",
     "costas:dpmt_terrenos_incluidos", "2.0.0",
     "Terrenos incluidos en el DPMT", "MITECO · Costas",
     "https://www.miteco.gob.es/es/costas/", "Costas"),
    ("demarcaciones-marinas", "https://gis.miteco.gob.es/geoserver/costas/wfs",
     "costas:demarcaciones_marinas", "2.0.0",
     "Demarcaciones marinas", "MITECO · Costas",
     "https://www.miteco.gob.es/es/costas/", "Costas"),
    ("servidumbre-proteccion-costas", "https://gis.miteco.gob.es/geoserver/costas/wfs",
     "costas:Servidumbre_Proteccion", "2.0.0",
     "Servidumbre de protección de costas", "MITECO · Costas",
     "https://www.miteco.gob.es/es/costas/", "Costas"),
    ("poem-ambito", "https://gis.miteco.gob.es/geoserver/costas/wfs",
     "costas:poem_ambito", "2.0.0",
     "Ámbito espacial del POEM", "MITECO · Costas",
     "https://www.miteco.gob.es/es/costas/", "Costas"),
]

TOPE = {"divisiones-administrativas": 420, "ruido-aglomeraciones-lden": 300,
        "censo-vertidos": 240, "evalacion-co-zonas": 180, "sondeos-catalogo": 180}


def fetch(serv, tn, ver, base, tope=180):
    """GetFeature -> bytes del GeoJSON (o GML si el servicio no da json)."""
    out = tempfile.mktemp(suffix=".json")
    if "ign.es" in serv:
        url = (f"{serv}?SERVICE=WFS&VERSION={ver}&REQUEST=GetFeature"
               f"&TYPENAME={tn}&OUTPUTFORMAT=application/json")
    elif "mapservcm" in serv or "mapservath" in serv:
        url = (f"{serv}?SERVICE=WFS&VERSION={ver}&REQUEST=GetFeature"
               f"&TYPENAME={tn}&OUTPUTFORMAT=json")
    else:
        url = (f"{serv}?SERVICE=WFS&VERSION={ver}&REQUEST=GetFeature"
               f"&TYPENAME={tn}&OUTPUTFORMAT=application/json")
    t0 = time.time()
    r = subprocess.run(["curl", "-s", "-L", "--max-time", str(tope), "-A", UA,
                        "-o", out, "-w", "%{http_code}", url],
                       capture_output=True, text=True, timeout=tope + 30)
    code = (r.stdout or "").strip()[-3:]
    size = os.path.getsize(out) if os.path.exists(out) else 0
    dt = time.time() - t0
    return out, code, size, dt, url


def a_fc(path):
    """Lee el fichero descargado; si es GML, devuelve None."""
    raw = open(path, "rb").read()
    try:
        d = json.loads(raw)
    except Exception:
        return None  # GML
    if d.get("type") == "FeatureCollection":
        return d
    return None


def bbox_simplifica(fc, max_mb=40):
    """Redondea coordenadas a 5 decimales (~1 m) si el fichero pasa de max_mb."""
    size = len(json.dumps(fc)) / 1024 / 1024
    if size <= max_mb:
        return fc, size, "sin simplificar"
    def rd(c):
        if isinstance(c[0], (int, float)):
            return [round(c[0], 5), round(c[1], 5)]
        return [rd(x) for x in c]
    for f in fc["features"]:
        g = f.get("geometry")
        if g and g.get("coordinates") is not None:
            g["coordinates"] = rd(g["coordinates"])
    size2 = len(json.dumps(fc)) / 1024 / 1024
    return fc, size2, "coords a 5 decimales"


def guardar(base, fc, titulo, fuente, url_doc, tn, serv, size_mb, nota, aviso=""):
    n = len(fc["features"])
    geo_path = os.path.join(DATOS, f"{base}.geojson")
    json.dump(fc, open(geo_path, "w", encoding="utf-8"), ensure_ascii=False)
    rb = {"fecha": HOY, "capa": base, "fichero": f"datos/{base}.geojson",
          "titulo": titulo, "fuente": fuente, "url": url_doc,
          "licencia": "Reutilización Ley 37/2007 · " + fuente.split("·")[0].strip(),
          "features": n, "metodo": f"WFS GetFeature {tn} (outputFormat=json)",
          "servicio": serv, "typename": tn, "nota": nota, "aviso": aviso,
          "bytes": os.path.getsize(geo_path)}
    json.dump(rb, open(os.path.join(DATOS, f"{base}_recibo.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"  {base:32} {n:>7} features | {size_mb:6.1f} MB")


for base, serv, tn, ver, titulo, fuente, url_doc, grupo in CAPAS:
    if SOLO and base != SOLO:
        continue
    tope = TOPE.get(base, 180)
    print(f"\n### {base} ({tn})")
    path, code, size, dt, url = fetch(serv, tn, ver, base, tope)
    print(f"  HTTP {code} | {size/1024/1024:.1f} MB | {dt:.0f} s")
    if code not in ("200", "206") or size < 100:
        print("  !! fallo HTTP")
        continue
    fc = a_fc(path)
    if fc is None:
        print("  !! GML (no json) — se convierte aparte")
        continue
    fc, size_mb, nota_simp = bbox_simplifica(fc)
    nota = f"{len(fc['features'])} features; {nota_simp}"
    if PROBAR:
        print(f"  [probar] {nota}")
        continue
    guardar(base, fc, titulo, fuente, url_doc, tn, serv, size_mb, nota,
            aviso="geometría del WFS oficial (sin simplificar topológica)" if "simp" in nota_simp else "")
    os.path.exists(path) and os.unlink(path)

print("\noleada 2 WFS terminada")