"""Paradas de proyecto del Anexo III. Usar con los mismos originales que mapas_corredores."""

import json
from pathlib import Path
import math
import sys
import hashlib
import datetime
import fitz
from pyproj import Transformer
from concurrent.futures import ProcessPoolExecutor

utm = Transformer.from_crs(4258, 25830, always_xy=True)
geo = Transformer.from_crs(25830, 4326, always_xy=True)


def convert(vp, h):
    def values(k):
        return list(map(float, vp.split("/" + k + "[")[1].split("]")[0].split()))

    x, y, X, Y = values("BBox")
    g = values("GPTS")
    a, b = utm.transform(g[1], g[0])
    A, B = utm.transform(g[5], g[4])
    return lambda u, v: geo.transform(
        a + (u - x) * (A - a) / (X - x), B - (v - h + Y) * (B - b) / (Y - y)
    )


def scan(f):
    code = f.name[:3]
    with fitz.open(f) as d:
        for p in list(d)[1:]:
            dots = []
            labels = []
            for s in p.get_cdrawings():
                if tuple(round(v * 255) for v in s.get("fill") or ()) != (0, 92, 230):
                    continue
                a, b, c, e = s["rect"]
                if b < 757 and s["items"][0][0] == "c":
                    dots.append(((a + c) / 2, (b + e) / 2))
            for block in p.get_text("dict", flags=0)["blocks"]:
                for l in block["lines"]:
                    for s in l["spans"]:
                        if s["color"] == 23782 and s["text"].strip():
                            labels.append([s["bbox"], s["text"].strip()])
            yield (
                code,
                p.number + 1,
                [dots, labels, d.xref_get_key(p.xref, "VP")[1], p.rect.height],
            )


def procesar(f, cache=None):
    out = {}
    with fitz.open(f) as doc:
        pages = (
            scan(f)
            if not cache
            else (
                (
                    f.name[:3],
                    i,
                    json.loads((cache / f"{f.name[:3]}-{i:03}.json").read_bytes()),
                )
                for i in range(2, len(doc) + 1)
            )
        )
        for code, i, (dots, labels, vp, height) in pages:
            if not dots:
                raise ValueError((code, i))
            if len(dots) != len(labels):
                labels = []
                for s in doc[i - 1].get_texttrace():
                    if tuple(round(v * 255) for v in s["color"]) != (0, 92, 230):
                        continue
                    text = "".join(chr(c[0]) for c in s["chars"]).strip()
                    if not text:
                        continue
                    a, b, c, d = s["bbox"]
                    if (
                        labels
                        and abs(labels[-1][0][2] - a) < 1.5
                        and abs(labels[-1][0][1] - b) < 1.5
                    ):
                        prev, t = labels.pop()
                        labels.append(((prev[0], prev[1], c, d), t + text))
                    else:
                        labels.append((s["bbox"], text))
                # Un nombre puede aparecer en dos líneas en la cartela.
                for j in range(len(labels) - 1, 0, -1):
                    if labels[j][1].startswith("(") and len(labels) > len(dots):
                        labels[j - 1] = (
                            labels[j - 1][0],
                            labels[j - 1][1] + " " + labels[j][1],
                        )
                        labels.pop(j)
            xy = convert(vp, height)
            stops = []
            for j, (x, y) in enumerate(dots):
                # El orden de rotulación puede cambiar. Nunca asignar por mera proximidad.
                nombre = None
                if len(labels) == len(dots):
                    (a, b, c, d), text = labels[j]
                    dist = math.hypot(max(a - x, 0, x - c), max(b - y, 0, y - d))
                    if dist < 24 and not any(
                        math.hypot(max(a - u, 0, u - c), max(b - v, 0, v - d)) + 4
                        < dist
                        for u, v in dots
                    ):
                        nombre = text
                stops.append(
                    dict(nombre=nombre, coordinates=[round(t, 6) for t in xy(x, y)])
                )
            out[f"{code}-{i}"] = stops
    return out


def guardar(files, grupos):
    data = Path(__file__).resolve().parents[1] / "datos"
    paradas = {k: v for g in grupos for k, v in g.items()}
    origen = json.loads((data / "corredores_bus_recibo.json").read_bytes())
    if (
        len(paradas) != origen["features"]
        or {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
        != origen["originales"]
    ):
        raise ValueError("Los anexos no coinciden con la capa de itinerarios")
    dest = data / "paradas_corredores.json"
    dest.write_text(
        json.dumps(paradas, ensure_ascii=False, separators=(",", ":")), encoding="utf8"
    )
    rec = dict(
        derivado_de=origen["derivado_de"],
        licencia=origen["licencia"],
        fuente=origen["fuente"],
        generado=datetime.datetime.now(datetime.timezone.utc).isoformat(
            timespec="seconds"
        ),
        rutas=len(paradas),
        paradas=sum(map(len, paradas.values())),
        sin_rotulo=sum(not p["nombre"] for ps in paradas.values() for p in ps),
        sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
        bytes=dest.stat().st_size,
        huella_de=dest.name,
    )
    dest.with_name("paradas_corredores_recibo.json").write_text(
        json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print(rec)


if __name__ == "__main__":
    files = sorted(Path(sys.argv[1]).rglob("C??.*pdf"), key=lambda f: f.name)
    with ProcessPoolExecutor(2) as pool:
        guardar(files, pool.map(procesar, files))
