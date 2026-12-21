"""Uso: python scripts/mapas_corredores.py directorio_pdf (PyMuPDF, pyproj, shapely)."""

import json
import hashlib
import datetime
import sys
from pathlib import Path

import fitz
from pyproj import Transformer
from shapely.geometry import LineString, box

utm = Transformer.from_crs(4258, 25830, always_xy=True)
geo = Transformer.from_crs(25830, 4326, always_xy=True)


def extraer(doc, page):
    vp = doc.xref_get_key(page.xref, "VP")[1]

    def valores(key):
        return list(map(float, vp.split("/" + key + "[")[1].split("]")[0].split()))

    assert "30N" in vp and valores("LPTS") == [0, 0, 0, 1, 1, 1, 1, 0]
    x, y, X, Y = valores("BBox")
    g = valores("GPTS")
    a, b = utm.transform(g[1], g[0])
    A, B = utm.transform(g[5], g[4])
    top = page.rect.height - Y
    marco = box(x, top, X, page.rect.height - y)
    lines = []

    def guardar(coords):
        if len(coords) < 2:
            return
        clipped = LineString(coords).intersection(marco)
        for part in getattr(clipped, "geoms", [clipped]):
            if part.length:
                pts = [
                    (a + (u - x) * (A - a) / (X - x), B - (v - top) * (B - b) / (Y - y))
                    for u, v in part.coords
                ]
                lon, lat = geo.transform(*zip(*LineString(pts).simplify(12).coords))
                lines.append([[round(i, 6), round(j, 6)] for i, j in zip(lon, lat)])

    for path in page.get_cdrawings():
        if tuple(round(c * 255) for c in path.get("color") or ()) != (0, 92, 230):
            continue
        coords = []
        for item in path["items"]:
            if item[0] == "qu":
                continue  # marca cuadrangular del extremo
            kind, start, end = item
            assert kind == "l"
            if not coords or coords[-1] != start:
                guardar(coords)
                coords = [start]
            coords.append(end)
        guardar(coords)
    assert lines
    return lines


def ficha(doc, p, f):
    lines = extraer(doc, p)
    title = " ".join(
        p.get_text().split("RUTA:")[-1].split("Parada")[0].split()
    ).replace("Ma drid", "Madrid")
    if not title or len(title) > 220:
        raise ValueError(f"{f.name} pág. {p.number + 1}: revisar título")
    props = dict(
        nombre=title,
        anexo=f.name[:3],
        pagina=p.number + 1,
        fase="Anteproyecto" if f.name.startswith("C01") else "Proyecto",
        fuente="Ministerio de Transportes · Anexo III",
    )
    return dict(
        type="Feature",
        properties=props,
        geometry=dict(type="MultiLineString", coordinates=lines),
    )


def guardar_coleccion(features, files):
    data = Path(__file__).resolve().parents[1] / "datos"
    path = data / "corredores_bus.geojson"
    features.sort(key=lambda f: (f["properties"]["anexo"], f["properties"]["pagina"]))
    path.write_text(
        json.dumps(
            dict(type="FeatureCollection", features=features),
            ensure_ascii=False,
            separators=(",", ":"),
        ),
        encoding="utf8",
    )
    rec = dict(
        features=len(features),
        fuente="Ministerio de Transportes y Movilidad Sostenible",
        generado=datetime.datetime.now(datetime.timezone.utc).isoformat(
            timespec="seconds"
        ),
        derivado_de="Anexo III · Mapas de las rutas · PDF aportados",
        licencia="Reutilización pública sujeta a Ley 37/2007. Condiciones específicas sin verificar.",
        metodo="Itinerario destacado del GeoPDF, ETRS89 UTM 30N a WGS84, simplificación de 12 m.",
        aviso="Trazados de proyecto. El archivo C01 indica C08 en su cartela. Sin adjudicación verificada.",
        originales={f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        bytes=path.stat().st_size,
        huella_de=path.name,
    )
    (data / "corredores_bus_recibo.json").write_text(
        json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    files = sorted(Path(sys.argv[1]).rglob("C??.*pdf"), key=lambda f: f.name)
    features = []
    for f in files:
        with fitz.open(f) as doc:
            for p in list(doc)[1:]:
                features.append(ficha(doc, p, f))
    if not features:
        raise SystemExit("Faltan los anexos")
    guardar_coleccion(features, files)
