# -*- coding: utf-8 -*-
"""Teselas de Hermes pre-renderizadas para el zoom bajo (z6-z9): vista nacional instantánea.

`mapas.fomento.gob.es` responde por HTTP/1.1 (6 teselas en vuelo) a 0,3-0,7 s cada una y sin
cabeceras de caché: una vista de España de una capa Hermes son ~30 teselas → 2-3 s la primera vez.
GitHub Pages sirve HTTP/2 con CDN. Este script pinta una vez las teselas de z6 a z9 de cada capa
de teselas de Hermes (las que declara scripts/hermes_visor.py), recorriendo un cuadrante: sólo baja
a los hijos de las teselas con contenido, así que no se guardan mar ni Francia.

Salida: datos/teselas-hermes/<id>/<z>/<x>/<y>.png y _recibo.json (teselas, bytes, fecha). El visor
usa esas teselas en z ≤ 9 (TeselasArcgis) y sigue pidiendo `export` al MITMA a mayor zoom.

Reanudable: salta lo que ya existe. Uso:
    python scripts/hermes_teselas.py                 # todas las capas
    python scripts/hermes_teselas.py --solo a,b      # sólo esas
    python scripts/hermes_teselas.py --hilos 4 --zmax 9
"""
import datetime
import json
import math
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(RAIZ, "datos", "teselas-hermes")
RECIBO = os.path.join(DEST, "_recibo.json")
VISOR = os.path.join(RAIZ, "datos", "hermes", "_recibo_hermes_visor.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; OpenInfraES/1.0)"}
ESP = (-9.5, 35.8, 4.5, 43.9)
ZMIN, ZMAX = 6, 9
VACIA = 700  # una tesela 256×256 totalmente transparente en png24 ocupa ~650 bytes


def xy(lon, lat, z):
    n = 2 ** z
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def bbox(x, y, z):
    n = 2 ** z
    lon = lambda x: x / n * 360 - 180
    lat = lambda y: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    return lon(x), lat(y + 1), lon(x + 1), lat(y)


def es_vacia(b):
    if len(b) < VACIA:
        return True
    try:
        pos, datos = 8, b""
        while pos < len(b):
            ln = int.from_bytes(b[pos:pos + 4], "big")
            if b[pos + 4:pos + 8] == b"IDAT":
                datos += b[pos + 8:pos + 8 + ln]
            pos += 12 + ln
        raw = zlib.decompress(datos)
    except Exception:
        return False
    return sum(1 for v in raw[:6000] if v) < 40  # primer ~6 KB: en una tesela vacia sólo hay filtros


def pedir(url, timeout=90):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def export_url(servicio, capa, x, y, z):
    w, s, e, n = bbox(x, y, z)
    return (servicio + "/export?" + urllib.parse.urlencode({
        "bbox": "%.6f,%.6f,%.6f,%.6f" % (w, s, e, n), "bboxSR": "4326", "imageSR": "3857",
        "size": "256,256", "format": "png24", "transparent": "true", "layers": "show:%d" % capa, "f": "image"}))


def camino(cid, x, y, z):
    d = os.path.join(DEST, cid, str(z), str(x))
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "%d.png" % y)


class Capa:
    def __init__(self, cid, servicio, capa, timeout):
        self.cid, self.servicio, self.capa, self.timeout = cid, servicio, capa, timeout
        self.n = self.bytes = 0
        self.lock = threading.Lock()

    def tesela(self, x, y, z, h):
        f = camino(self.cid, x, y, z)
        if os.path.exists(f) and os.path.getsize(f) > 0:
            return os.path.getsize(f) >= VACIA and not es_vacia(open(f, "rb").read())
        try:
            b = pedir(export_url(self.servicio, self.capa, x, y, z), self.timeout)
        except Exception:
            return False
        if not b.startswith(b"\x89PNG"):
            return False
        with open(f, "wb") as fh:
            fh.write(b)
        with self.lock:
            self.n += 1
            self.bytes += len(b)
        return len(b) >= VACIA and not es_vacia(b)

    def cuadrante(self, x, y, z, h):
        if self.tesela(x, y, z, h) and z < ZMAX:
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                self.cuadrante(2 * x + dx, 2 * y + dy, z + 1, h)


def main(solo=None, hilos=4, zmax=9):
    global ZMAX
    ZMAX = zmax
    capas = json.load(open(VISOR, encoding="utf-8"))["teselas"]
    if solo:
        capas = [c for c in capas if c["id"] in solo]
    recibo = json.load(open(RECIBO, encoding="utf-8")) if os.path.exists(RECIBO) else {}
    t0 = time.time()
    for i, c in enumerate(capas, 1):
        cid = c["id"]
        # Las de pernoctaciones tardan hasta 60 s por tesela nacional: más margen y menos hilos.
        lenta = cid.startswith("hermes-pernoctaciones")
        capa = Capa(cid, c["servicio"], c["layer"], 150 if lenta else 90)
        x0, y0 = xy(ESP[0], ESP[3], ZMIN)
        x1, y1 = xy(ESP[2], ESP[1], ZMIN)
        raices = [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
        with ThreadPoolExecutor(max_workers=1 if lenta else hilos) as ex:
            list(ex.map(lambda p: capa.cuadrante(p[0], p[1], ZMIN, None), raices))
        total = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(os.path.join(DEST, cid)) for f in fs)
        recibo[cid] = {"teselas": capa.n, "mb_nuevas": round(capa.bytes / 1e6, 1), "mb_total": round(total / 1e6, 1),
                       "zmax": zmax, "fecha": datetime.date.today().isoformat()}
        json.dump(recibo, open(RECIBO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("%2d/%d %-34s %4d teselas nuevas  %.1f MB  (%.0f s)" % (i, len(capas), cid, capa.n, capa.bytes / 1e6, time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--ids" in a:
        # Reescribe la lista de ids del visor con las capas que tienen teselas propias.
        recibo = json.load(open(RECIBO, encoding="utf-8"))
        ids = sorted(k for k, v in recibo.items() if v.get("teselas", 0) > 0)
        p = os.path.join(RAIZ, "index.html")
        h = open(p, encoding="utf-8").read()
        import re
        nuevo = "const TESELAS_HERMES = new Set([" + ", ".join('"%s"' % i for i in ids) + "]);"
        h, n = re.subn(r"const TESELAS_HERMES = new Set\(\[[^\]]*\]\);", nuevo, h)
        if n != 1:
            print("no se encontró TESELAS_HERMES en index.html"); sys.exit(1)
        open(p, "w", encoding="utf-8").write(h)
        print("TESELAS_HERMES:", len(ids), "capas")
        sys.exit(0)
    if "--solo" in a:
        sys.exit(main(set(a[a.index("--solo") + 1].split(",")), zmax=int(a[a.index("--zmax") + 1]) if "--zmax" in a else 9))
    sys.exit(main(hilos=int(a[a.index("--hilos") + 1]) if "--hilos" in a else 4,
                  zmax=int(a[a.index("--zmax") + 1]) if "--zmax" in a else 9))
