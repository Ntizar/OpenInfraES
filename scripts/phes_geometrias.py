#!/usr/bin/env python3
"""Convierte los KML del Shortlisting Tool de ANU en GeoJSON para el visor.

Los KML traen, por cada par: un punto (atributos del sitio), una linea (tuberia/
tunel), dos poligonos de embalse (superior/inferior) y dos poligonos de presa.
No hay ids de par en los embalses: se emparejan por el nombre del reservorio
que aparece en el `pair_id` (`A & B`) y, si un reservorio se repite en varios
pares, por proximidad al extremo de la linea del par.
"""
from __future__ import annotations

import argparse
import collections
import glob
import html
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

NS = "{http://www.opengis.net/kml/2.2}"


def tag(e):
    return e.tag.split("}")[-1]


def parse_coords(text):
    out = []
    if not text:
        return out
    for tok in text.split():
        p = tok.split(",")
        if len(p) >= 2:
            try:
                out.append((round(float(p[0]), 6), round(float(p[1]), 6)))
            except ValueError:
                pass
    return out


def ring_coords(el):
    c = el.find(".//" + NS + "coordinates")
    return parse_coords(c.text if c is not None else "")


def polygons(pm):
    """Lista de polígonos; cada uno es [anillo exterior, agujeros...]."""
    out = []
    for p in pm.findall(".//" + NS + "Polygon"):
        rings = []
        for child in list(p):
            if tag(child) == "outerBoundaryIs":
                r = ring_coords(child)
                if len(r) >= 3:
                    rings.append(r)
            elif tag(child) == "innerBoundaryIs":
                r = ring_coords(child)
                if len(r) >= 3:
                    rings.append(r)
        if rings:
            out.append(rings)
    return out


def line_coords(pm):
    for c in pm.findall(".//" + NS + "LineString/" + NS + "coordinates"):
        r = parse_coords(c.text)
        if len(r) >= 2:
            return r
    return []


def point_coords(pm):
    for c in pm.findall(".//" + NS + "Point/" + NS + "coordinates"):
        r = parse_coords(c.text)
        if r:
            return r[0]
    return None


def ext_data(pm):
    out = {}
    ed = pm.find(NS + "ExtendedData")
    if ed is None:
        return out
    for d in ed:
        v = d.find(NS + "value")
        out[d.get("name")] = (v.text or "").strip() if v is not None else ""
    return out


def desc_data(pm):
    """Valores de la tabla HTML de la descripción (elevación, área, presa...)."""
    desc = pm.findtext(NS + "description", default="", namespaces={})
    if not desc:
        return {}
    out = {}
    for k, v in re.findall(r"<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>", desc, re.S | re.I):
        k = re.sub(r"<[^>]+>", "", k).strip()
        v = re.sub(r"<[^>]+>", "", v).strip()
        if k and v:
            out[k] = html.unescape(v)
    return out


def norm_type(s):
    s = (s or "").strip().lower()
    if "turkey" in s:
        return "turkey"
    return s.replace(" ", "")


def norm_size(s):
    # "50GWh, 18h" -> "50gwh_18h"
    m = re.match(r"\s*(\d+)\s*GWh\s*,\s*(\d+)\s*h", s or "", re.I)
    return f"{m.group(1)}gwh_{m.group(2)}h" if m else (s or "").strip().lower()


def pair_key(name, dat):
    prot = str(dat.get("Protected_area?", "")).strip()
    if prot in ("0", "1"):
        prot = int(prot)
    else:
        prot = None
    return (name, norm_type(dat.get("Reservoir_type")), norm_size(dat.get("System_size")), prot)


def dist_km(a, b):
    return math.hypot(
        (a[0] - b[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2.0)),
        (a[1] - b[1]) * 110.57,
    )


def centroid(polys):
    pts = [p for poly in polys for p in poly[0]]
    if not pts:
        return None
    return (sum(x for x, y in pts) / len(pts), sum(y for x, y in pts) / len(pts))


def _perp(p, a, b):
    if a == b:
        return dist_km(p, a)
    # distancia aproximada punto-segmento en grados locales
    x, y = p
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    return dist_km(p, (ax + t * dx, ay + t * dy))


def simplify_ring(ring, tol=0.00002):
    """Douglas-Peucker sencillo; conserva cierre."""
    if len(ring) <= 4:
        return ring
    closed = ring[0] == ring[-1]
    pts = ring[:-1] if closed else ring[:]
    if len(pts) <= 3:
        return ring
    # pipeline iterativo
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = pts[i], pts[j]
        best = -1.0
        idx = -1
        for k in range(i + 1, j):
            d = _perp(pts[k], a, b)
            if d > best:
                best, idx = d, k
        if best > tol:
            keep[idx] = True
            stack.append((i, idx))
            stack.append((idx, j))
    out = [p for p, k in zip(pts, keep) if k]
    if closed:
        out.append(out[0])
    return out


def multi_polygon(polys, tol=0.00002):
    coords = []
    for poly in polys:
        rings = []
        for r in poly:
            rr = simplify_ring(r, tol)
            if rr and rr[0] != rr[-1]:
                rr.append(rr[0])
            if len(rr) >= 4:
                rings.append([[round(x, 6), round(y, 6)] for x, y in rr])
        if rings:
            coords.append(rings)
    return {"type": "MultiPolygon", "coordinates": coords} if coords else None


def line_geojson(pts):
    if not pts or len(pts) < 2:
        return None
    return {"type": "LineString", "coordinates": [[round(x, 6), round(y, 6)] for x, y in pts]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kml-dir", required=True)
    ap.add_argument("--sitios", required=True, help="GeoJSON de los 901 puntos")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--tol", type=float, default=0.00002)
    args = ap.parse_args()

    sitios = json.load(open(args.sitios, encoding="utf-8"))
    feats = sitios["features"]
    # clave exacta -> propiedades
    by_key = {}
    for f in feats:
        p = f["properties"]
        by_key[(p["pair_id"], p.get("atlas"), p.get("layer"), p.get("en_protegido"))] = p

    # recs[(pair,atlas,layer,prot)] = {"line":..., "res": {name: [(polys,isUpper,dat)]}, "dam": {name:...}}
    recs = {}
    res_by_name = collections.defaultdict(list)
    dam_by_name = collections.defaultdict(list)

    def rec_for(key):
        # Los polígonos de embalse/presa no traen `Protected_area?`; se guardan
        # bajo la misma clave sin protegido para que emparejen con punto y línea.
        key = (key[0], key[1], key[2], None)
        return recs.setdefault(key, {"line": None, "res": collections.defaultdict(list), "dam": collections.defaultdict(list)})

    files = sorted(glob.glob(os.path.join(args.kml_dir, "*.kml")))
    for fn in files:
        print("leyendo", os.path.basename(fn), file=sys.stderr)
        root = ET.parse(fn).getroot()
        doc = root.find(NS + "Document")
        if doc is None:
            continue
        for pm in [c for c in doc if tag(c) == "Placemark"]:
            name = pm.findtext(NS + "name", default="").strip()
            dat = ext_data(pm)
            if not name:
                continue
            key = pair_key(name, dat)
            p = point_coords(pm)
            l = line_coords(pm)
            polys = polygons(pm)
            if p:
                # el punto no se usa aquí: los atributos vienen del GeoJSON
                rec_for(key)
                continue
            if l and not polys:
                r = rec_for(key)
                if r["line"] is None:
                    r["line"] = l
                continue
            if not polys:
                continue
            sub = (norm_type(dat.get("Reservoir_type")), norm_size(dat.get("System_size")))
            if name.endswith(" Dam"):
                rid = name[:-4].strip()
                dam_by_name[(rid,) + sub].append((polys, dat, desc_data(pm)))
            else:
                rid = name
                up = str(dat.get("isUpper", "")).strip()
                res_by_name[(rid,) + sub].append((polys, up, dat, desc_data(pm)))

    # Los reservorios no llevan el id del par: se reparten por nombre entre los
    # pares que los citan (`A & B`) y, si hay varios, por cercanía a su línea.
    for (pair, atlas, layer, _prot), rec in recs.items():
        comps = [x.strip() for x in pair.split("&") if x.strip()]
        for comp in comps:
            cands = list(res_by_name.get((comp, atlas, layer), []))
            if cands:
                rec["res"][comp].extend(cands)
            dams = list(dam_by_name.get((comp, atlas, layer), []))
            if dams:
                rec["dam"][comp].extend(dams)

    out = {"sup": [], "inf": [], "presa": [], "tunel": []}
    missing = []
    stats = collections.Counter()

    for exact_key, p in by_key.items():
        pair, atlas, layer, prot = exact_key
        candidates = [exact_key]
        # si no hay coincidencia exacta de protegido, probar el otro valor
        for alt in (0, 1, None):
            k = (pair, atlas, layer, alt)
            if k not in candidates:
                candidates.append(k)
        rec = None
        for k in candidates:
            if k in recs:
                rec = recs[k]
                break
        if rec is None:
            # último recurso: cualquier escenario del mismo par
            for k, r in recs.items():
                if k[0] == pair:
                    rec = r
                    break
        if rec is None:
            missing.append(pair)
            stats["sin_rec"] += 1
            continue

        comps = [x.strip() for x in pair.split("&") if x.strip()]
        chosen = {}
        for comp in comps:
            cands = rec["res"].get(comp) or []
            if not cands:
                continue
            # si hay varias, elegir la más cercana al extremo de la línea
            if len(cands) > 1 and rec["line"]:
                a, b = rec["line"][0], rec["line"][-1]
                cands = sorted(cands, key=lambda c: min(_perp(centroid(c[0]) or a, a, b),
                                                        _perp(centroid(c[0]) or b, a, b)))
            polys, up, dat, desc = cands[0]
            chosen[comp] = (polys, up, desc)

        # ordenar superior/inferior por isUpper; si falta, por elevación o por orden
        upper = lower = None
        for comp, (polys, up, desc) in chosen.items():
            is_up = str(up).strip() == "1"
            if is_up and upper is None:
                upper = (comp, polys, desc)
            elif (not is_up) and lower is None:
                lower = (comp, polys, desc)
        if upper is None and len(chosen) == 2:
            # sin isUpper: el de mayor elevación
            vals = list(chosen.items())
            def elev(x):
                try:
                    return float(x[1][2].get("Elevation (m)", "nan"))
                except ValueError:
                    return float("nan")
            vals.sort(key=elev, reverse=True)
            upper = (vals[0][0], vals[0][1][0], vals[0][1][2])
            lower = (vals[1][0], vals[1][1][0], vals[1][1][2])
        elif upper is None and len(chosen) == 1:
            # océano: el único es el superior
            upper = (next(iter(chosen)), next(iter(chosen.values()))[0], next(iter(chosen.values()))[2])

        base = {
            "pair_id": pair,
            "nombre": p.get("nombre"),
            "atlas": p.get("atlas"),
            "layer": p.get("layer"),
            "cls": p.get("cls"),
            "energy_gwh": p.get("energy_gwh"),
            "head": p.get("head"),
            "sep": p.get("sep"),
            "provincia": p.get("provincia"),
            "en_protegido": p.get("en_protegido"),
        }

        for capa, item in (("sup", upper), ("inf", lower)):
            if not item:
                stats[f"{capa}_sin_geom"] += 1
                continue
            comp, polys, desc = item
            geom = multi_polygon(polys, args.tol)
            if not geom:
                stats[f"{capa}_vacio"] += 1
                continue
            prop = dict(base)
            prop.update({
                "id": f"{p.get('id', pair)}-{capa}",
                "capa": "superior" if capa == "sup" else "inferior",
                "reservoir_id": comp,
                "is_upper": 1 if capa == "sup" else 0,
                "nombre": f"{p.get('nombre') or pair} · embalse {'superior' if capa == 'sup' else 'inferior'}",
                "elevation_m": _num(desc.get("Elevation (m)")),
                "area_ha": _num(desc.get("Area (ha)")),
                "vol_gl": _num(desc.get("Volume (GL)")),
                "dam_height_m": _num(desc.get("Dam Wall Height (m)")),
                "dam_length_m": _num(desc.get("Dam Length (m)")),
            })
            out[capa].append({"type": "Feature", "properties": prop, "geometry": geom})
            stats[f"{capa}_ok"] += 1

        if rec["line"]:
            prop = dict(base)
            prop.update({
                "id": f"{p.get('id', pair)}-tunel",
                "capa": "tunel",
                "nombre": f"{p.get('nombre') or pair} · conducción",
            })
            geom = line_geojson(rec["line"])
            if geom:
                out["tunel"].append({"type": "Feature", "properties": prop, "geometry": geom})
                stats["tunel_ok"] += 1
        else:
            stats["tunel_sin_geom"] += 1

        # presas: una por reservorio elegido
        for comp, (polys, up, desc) in chosen.items():
            dams = rec["dam"].get(comp) or []
            if not dams:
                continue
            dpolys = []
            ddesc = {}
            for dp, ddat, dd in dams:
                dpolys.extend(dp)
                ddesc.update(dd)
            geom = multi_polygon(dpolys, args.tol)
            if not geom:
                continue
            prop = dict(base)
            prop.update({
                "id": f"{p.get('id', pair)}-presa-{comp}",
                "capa": "presa",
                "reservoir_id": comp,
                "is_upper": 1 if str(up).strip() == "1" else 0,
                "nombre": f"{p.get('nombre') or pair} · presa {comp}",
                "dam_height_m": _num(ddesc.get("Dam Wall Height (m)")),
                "dam_length_m": _num(ddesc.get("Dam Length (m)")),
            })
            out["presa"].append({"type": "Feature", "properties": prop, "geometry": geom})
            stats["presa_ok"] += 1

    os.makedirs(args.out_dir, exist_ok=True)
    meta = {
        "fuente": "ANU RE100",
        "editor": "ANU RE100 · Global PHES Atlas (Shortlisting Tool)",
        "licencia": "pendiente",
        "url": "https://re100.anu.edu.au/shortlisting/",
        "descargado": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "metodo": "KML del Shortlisting Tool (embalse superior/inferior, presas y conducción) convertido a GeoJSON",
        "kml_ficheros": [os.path.basename(f) for f in files],
    }
    for capa, features in out.items():
        path = os.path.join(args.out_dir, f"phes_{capa}.geojson")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "features": features}, f, ensure_ascii=False, separators=(",", ":"))
        rec = dict(meta)
        rec["titulo"] = {
            "sup": "PHES · embalse superior",
            "inf": "PHES · embalse inferior",
            "presa": "PHES · presas",
            "tunel": "PHES · conducción",
        }[capa]
        rec["features"] = len(features)
        with open(os.path.join(args.out_dir, f"phes_{capa}_recibo.json"), "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=2)
        print(f"{capa}: {len(features)} features, {os.path.getsize(path)/1e6:.2f} MB")
    print("stats", dict(stats), "missing", len(missing), missing[:10], file=sys.stderr)


def _num(v):
    if v is None or v == "":
        return None
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


if __name__ == "__main__":
    main()
