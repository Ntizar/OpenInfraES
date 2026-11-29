# -*- coding: utf-8 -*-
"""Dos capas del MITECO que no están en ningún otro sitio: vertidos y nitratos.

- **Puntos de vertido** (`agua:puntos_vertido_q2019`): 2.453 puntos con su nombre, el tipo de masa
  que reciben (río, costa, embalse, estuario) y el código de la depuradora que vierte.
- **Nitratos en aguas subterráneas** (`agua:concmedia_no3_aguasub_2023`): 5.005 puntos de control
  con la media 2020-2023, el máximo, la tendencia y si están en zona vulnerable. El límite legal
  de nitratos en agua de consumo es 50 mg/L: la capa lo marca.

GeoServer del MITECO con salida GeoJSON directa, sin clave y sin parsear GML.

    python scripts/miteco_agua.py --probar
    python scripts/miteco_agua.py
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
from paradas_autobus import indice_municipios, indice_rejilla, municipio_rejilla  # noqa: E402
DATOS = os.path.join(RAIZ, "datos")
WFS = "https://gis.miteco.gob.es/geoserver/agua/ows"
UA = "OpenInfraES/1.0 (datos abiertos; davidantizar.com)"

# el tipo de masa receptora viene en código; decirlo en castellano es medio trabajo de la capa
MASA = {"FW": "Agua dulce (río o arroyo)", "CW": "Agua costera", "LF": "Lago o embalse",
        "ES": "Estuario", "LC": "Lago costero", "TW": "Agua de transición"}

CAPAS = {
    "vertidos": {
        "wfs": "agua:puntos_vertido_q2019",
        "fichero": "vertidos.geojson",
        "titulo": "Puntos de vertido de aguas residuales (MITECO)",
        "texto": "Vertidos urbanos declarados (Q2019): qué depuradora vierte y a qué masa de agua",
        "aviso": "Es el censo de 2019 (Directiva 91/271/CEE). Un vertido puede haber cesado desde "
                 "entonces: la capa dice dónde se declaró, no que siga activo.",
    },
    "nitratos": {
        "wfs": "agua:concmedia_no3_aguasub_2023",
        "fichero": "nitratos_aguasubterraneas.geojson",
        "titulo": "Nitratos en aguas subterráneas (MITECO)",
        "texto": "5.005 puntos de control: media 2020-2023, máximo y tendencia de nitratos",
        "aviso": "Son aguas subterráneas de control, no agua de grifo. El límite legal de 50 mg/L "
                 "es para agua de consumo humano: se marca como referencia, no como incumplimiento.",
    },
}


def descarga(capa: str) -> list:
    q = urllib.parse.urlencode({"service": "WFS", "version": "2.0.0", "request": "GetFeature",
                                "typeNames": capa, "outputFormat": "application/json",
                                "count": 300000})
    req = urllib.request.Request(f"{WFS}?{q}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as r:
        return (json.loads(r.read().decode("utf-8")).get("features") or [])


def props_vertido(p: dict) -> dict:
    out = {"nombre": (p.get("dcp_name") or "").strip()}
    if p.get("dcp_wbtyp"):
        out["masa"] = MASA.get(p["dcp_wbtyp"].strip(), p["dcp_wbtyp"])
    if p.get("uww_code"):
        out["depuradora"] = p["uww_code"].strip()
    return out


def _si(valor) -> bool:
    """Los booleanos vienen como texto libre: «En Zona Vulnerable», «Abastecimiento». No son S/N."""
    t = str(valor or "").strip().lower()
    return bool(t) and not t.startswith(("no", " \u00a0")) and (
        t.startswith(("s", "y", "en ", "si", "abast", "verdad")) or t in ("1", "true"))


def props_nitrato(p: dict) -> dict:
    out = {"nombre": (p.get("nom_pto") or "").strip() or p.get("cod_pto")}
    if p.get("nom_masa"):
        out["masa"] = p["nom_masa"]
    if p.get("med_20_23") is not None:
        out["nitratos_mg_l"] = round(float(p["med_20_23"]), 2)
    if p.get("max_no3") is not None:
        out["maximo_mg_l"] = round(float(p["max_no3"]), 1)
    if p.get("tend_16_23") is not None:
        out["tendencia"] = round(float(p["tend_16_23"]), 2)
    if p.get("prof_m") is not None:
        out["profundidad_m"] = p["prof_m"]
    if str(p.get("activo") or "").lower().startswith("inact"):
        out["inactivo"] = True
    if _si(p.get("en_zv")):
        out["zona_vulnerable"] = True
    if _si(p.get("abastecim")):
        out["abastecimiento"] = True
    return out


def main() -> int:
    probar = "--probar" in sys.argv
    # el municipio no viene en la fuente: se pone por polígono del INE, que es lo que permite
    # contestar «¿cuántos hay en Santander?» y no solo dar el total de España
    muns = indice_municipios()
    rej = indice_rejilla(muns)
    # Los emisarios costeros vierten mar adentro y caen fuera de todo término municipal. Se probó a
    # darles el municipio más cercano y salía mal: la EDAR de San Román (Santander) acababa en
    # Santa Cruz de Bezana. Un municipio inventado es peor que ninguno, así que se dejan sin él.
    for clave, cfg in CAPAS.items():
        print(f"{cfg['titulo']} · {cfg['wfs']}")
        feats = descarga(cfg["wfs"])
        conv = props_vertido if clave == "vertidos" else props_nitrato
        salida = []
        for f in feats:
            g = f.get("geometry") or {}
            if g.get("type") != "Point":
                continue
            lon, lat = g["coordinates"][:2]
            pr = conv(f.get("properties") or {})
            m = municipio_rejilla(lon, lat, rej)
            if m:
                pr["municipio"] = m["nombre"]
                if m.get("provincia"):
                    pr["provincia"] = str(m["provincia"]).upper()
            salida.append({"type": "Feature",
                           "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
                           "properties": pr})
        print(f"  {len(salida)} puntos")
        if clave == "nitratos":
            altos = sum(1 for x in salida if (x["properties"].get("nitratos_mg_l") or 0) >= 50)
            zv = sum(1 for x in salida if x["properties"].get("zona_vulnerable"))
            print(f"  · {altos} por encima de 50 mg/L · {zv} en zona vulnerable")
        elif clave == "vertidos":
            from collections import Counter
            c = Counter(x["properties"].get("masa") for x in salida)
            print(f"  · {dict(c.most_common(4))}")
        if probar:
            continue
        dest = os.path.join(DATOS, cfg["fichero"])
        with open(dest, "w", encoding="utf-8") as fh:
            json.dump({"type": "FeatureCollection", "features": salida}, fh, ensure_ascii=False)
        recibo = {
            "capa": {"vertidos": "vertidos", "nitratos": "nitratos"}[clave],
            "titulo": cfg["titulo"],
            "texto": f"{len(salida)} puntos",
            "fuente": "MITECO · Dirección General del Agua",
            "editor": "Ministerio para la Transición Ecológica y el Reto Demográfico",
            "licencia": "Datos abiertos del MITECO",
            "url": f"{WFS}?service=WFS&request=GetFeature&typeNames={cfg['wfs']}",
            "puntos": len(salida),
            "descargado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "aviso": cfg["aviso"],
            "ttl_horas": 8760,
        }
        # el recibo se llama como el fichero: es lo que busca validar.py
        nombre_recibo = cfg["fichero"].replace(".geojson", "_recibo.json")
        with open(os.path.join(DATOS, nombre_recibo), "w", encoding="utf-8") as fh:
            json.dump(recibo, fh, ensure_ascii=False, indent=1)
        print(f"  escrito {cfg['fichero']} ({os.path.getsize(dest) / 1048576:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
