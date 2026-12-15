"""Genera un corte municipal reproducible. Solo biblioteca estándar."""
import json
import sys
import math
from pathlib import Path
from collections import Counter

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "datos"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def ring(x, y, coords):
    inside = False
    a, b = coords[-1][:2]
    for pt in coords:
        c, d = pt[:2]
        if (b > y) != (d > y) and x < a + (y-b)*(c-a)/(d-b):
            inside = not inside
        a, b = c, d
    return inside


def contains(point, geometry):
    x, y = point
    polys = geometry["coordinates"]
    if geometry["type"] == "Polygon":
        polys = [polys]
    elif geometry["type"] != "MultiPolygon":
        raise ValueError("Se necesita cartografía municipal poligonal")
    return any(ring(x, y, p[0]) and not any(ring(x, y, h) for h in p[1:]) for p in polys)


def index(cfg, filename, key):
    result = {}
    for feature in read(DATA / filename)["features"]:
        code = str(feature["properties"][key]).zfill(5)
        if code[:2] not in cfg["provincias"]:
            continue
        if not (code.isdigit() and len(code) == 5) or code in result:
            raise ValueError((filename, code))
        result[code] = feature
    return result


def build(cfg):
    geo = index(cfg, cfg["geometria"], cfg["clave"])
    if len(geo) != cfg["municipios"]:
        raise ValueError("Cobertura territorial incompleta")
    rows = {k: {"nombre": f["properties"]["municipio"]} for k, f in geo.items()}
    for file, key, fields in cfg["tablas"]:
        table = index(cfg, file, key)
        if table.keys() != geo.keys():
            raise ValueError((file, table.keys() ^ geo.keys()))
        for code, row in rows.items():
            for field in fields:
                v = table[code]["properties"][field]
                if field in row or (v is not None and not math.isfinite(v)):
                    raise ValueError((field, code))
                row[field] = v
    for file, prefix, field in cfg["puntos"]:
        counts, seen = Counter(), set()
        outside = ambiguous = 0
        for f in read(DATA / file)["features"]:
            uid = f["properties"]["id"]
            if not uid.startswith(prefix):
                continue
            if not uid or uid in seen:
                raise ValueError((file, uid))
            seen.add(uid)
            hits = [k for k, g in geo.items() if contains(f["geometry"]["coordinates"], g["geometry"])]
            if len(hits) == 1:
                counts[hits[0]] += 1
            elif hits:
                ambiguous += 1
            else:
                outside += 1
        if not counts:
            raise ValueError("Sin puntos coincidentes. Revisar cobertura y prefijo " + field)
        print(field, sum(counts.values()), "fuera", outside, "ambiguos", ambiguous, file=sys.stderr)
        for k, row in rows.items():
            row[field] = counts[k]
    return rows


if __name__ == "__main__":
    cfg = read(HERE / (sys.argv[1] + ".json"))
    print(json.dumps(build(cfg), ensure_ascii=False, sort_keys=True, separators=(",", ":")))
