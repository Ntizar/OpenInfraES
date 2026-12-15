"""Verifica el corte local y emite la auditoría sin modificar datos."""
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def validate(rows):
    check(set(rows) == {f"{i:02}" for i in range(1, 22)}, "Cobertura 28M")
    totals = Counter()
    for code, row in rows.items():
        votes = row["votos"]
        check(len(votes) == 21 and votes.keys() == rows["01"]["votos"].keys(), code)
        counts = {k: row[k] for k in ("emitidos", "abstenciones", "blancos", "nulos")}
        check(all(type(x) is int and x >= 0 for x in [*counts.values(), *votes.values()]), code)
        check(sum(votes.values()) + row["blancos"] + row["nulos"] == row["emitidos"], code)
        totals.update(counts)
        totals.update(votes)
    for k, v in dict(emitidos=1651025, abstenciones=735268, blancos=14093,
                     nulos=12349, PP=729302).items():
        check(totals[k] == v, k)


if __name__ == "__main__":
    rows = read("territorio/28m.json")
    validate(rows)
    for level, size in (("distritos", 21), ("barrios", 131)):
        features = read(f"datos/madrid-{level}.geojson")["features"]
        codes = set()
        for f in features:
            p = f["properties"]
            codes.add(p["codigo"])
            check(p["codigo"][:2] in rows, p["nombre"])
            check(f["geometry"]["type"] in ("Polygon", "MultiPolygon"), p["nombre"])
            for k in ("siniestros", "siniestros_2024", "siniestros_2023", "con_peaton", "con_bicicleta"):
                check(type(p[k]) is int and p[k] >= 0, (k, p["nombre"]))
        check(len(codes) == len(features) == size, level)
    layers = read("datos/capas.json")["capas"]
    viewer = {x["id"] for x in layers}
    check(len(viewer) == len(layers), "ID duplicado")
    catalog = set(read("datos/catalogo.json")["capas"])
    print(json.dumps(dict(comunes=len(viewer & catalog), solo_visor=sorted(viewer-catalog),
                          solo_catalogo=sorted(catalog-viewer)), indent=2))
