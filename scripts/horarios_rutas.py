#!/usr/bin/env python3
"""Horarios por parada CON LA RUTA REAL, no con el nombre de la línea.

Problema que resuelve: `lineas/<cid>.json` está indexado por `route_id` (670 recorridos en la
red de Renfe), pero `horarios/<cid>.json` guardaba la línea por su NOMBRE («AVE», «Regional»,
«Intercity»). Setenta recorridos distintos comparten el nombre «AVE», así que al planificar solo
se podía subir a uno: el que quedaba el último al cargar. Por eso Madrid-Alicante no encontraba
el AVE aunque estuviera en los datos.

Este script reconstruye el horario por parada desde el GTFS de la red (`red_<cid>.tar.gz`:
st.txt.gz + servicio.json) y lo deja indexado por `route_id` y con HORAS EXACTAS de salida
(no un intervalo medio, que en un tren de 4 salidas al día es una mentira).

    python3 scripts/horarios_rutas.py 897 1515 966          # regenera esas redes
    python3 scripts/horarios_rutas.py --colisiones           # las que tengan nombres repetidos

Salida: datos/gtfs/horarios/<cid>.json
    {parada: [[route_id, modo, [[min...], [min...], [min...]]], ...]}
    perfiles: 0 laborable, 1 sábado, 2 domingo.
"""
import argparse
import gzip
import io
import json
import os
import sys
import tarfile
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GTFS = os.path.join(os.environ.get("DATOS") or os.path.join(REPO, "datos"), "gtfs")
TMP = os.path.join(os.path.expanduser("~"), ".cache", "openinfraes-redes")
BASE = "https://github.com/Ntizar/gtfs-espana/releases/download/gtfs-completo/red_%s.tar.gz"


def descarga(cid):
    os.makedirs(TMP, exist_ok=True)
    f = os.path.join(TMP, f"red_{cid}.tar.gz")
    if os.path.exists(f) and os.path.getsize(f) > 1000:
        return f
    print(f"  bajando red_{cid}.tar.gz…", flush=True)
    urllib.request.urlretrieve(BASE % cid, f)
    return f


def hhmm(s):
    try:
        h, m, _ = s.strip().split(":")
        return int(h) * 60 + int(m)
    except Exception:
        return None


def perfiles_de(cal, servicio):
    """Máscara de perfiles (0 laborable, 1 sábado, 2 domingo) del servicio de un viaje."""
    f = cal.get(servicio)
    if not f:
        return (False, False, False)
    dias = [str(x) == "1" for x in f[:7]]
    return (any(dias[:5]), dias[5] if len(dias) > 5 else False, dias[6] if len(dias) > 6 else False)


def construye(cid):
    tar = descarga(cid)
    with tarfile.open(tar) as t:
        st = t.extractfile(f"{cid}/st.txt.gz").read()
        serv = json.loads(t.extractfile(f"{cid}/servicio.json").read())
    viajes = serv.get("trips") or {}
    cal = serv.get("calendario") or {}
    # modo y nombre de cada ruta, del índice de líneas ya generado
    lin = {}
    f_lin = os.path.join(GTFS, "lineas", cid + ".json")
    if os.path.exists(f_lin):
        lin = json.load(open(f_lin, encoding="utf-8"))
    filas = gzip.GzipFile(fileobj=io.BytesIO(st)).read().decode("utf-8", "replace").splitlines()
    cab = filas[0].split(",")
    ix = {n: cab.index(n) for n in ("trip_id", "departure_time", "stop_id")}
    por = {}          # (parada, ruta) -> [set, set, set]
    vistos = set()
    for linea in filas[1:]:
        p = linea.split(",")
        if len(p) < len(cab):
            continue
        trip = p[ix["trip_id"]]
        info = viajes.get(trip)
        if not info:
            continue
        ruta = info[0]
        m = hhmm(p[ix["departure_time"]])
        if m is None:
            continue
        parada = p[ix["stop_id"]]
        k = (parada, ruta, trip)
        if k in vistos:
            continue
        vistos.add(k)
        per = perfiles_de(cal, info[1] if len(info) > 1 else "")
        conj = por.setdefault((parada, ruta), [set(), set(), set()])
        for i, si in enumerate(per):
            if si:
                conj[i].add(m)
    out = {}
    for (parada, ruta), conj in por.items():
        modo = (lin.get(ruta) or [None, 2])[1]
        out.setdefault(parada, []).append([ruta, modo, [sorted(x) for x in conj]])
    return out


def colisiones():
    """Redes donde varias rutas comparten nombre (ahí el horario por nombre no sirve)."""
    res = []
    d = os.path.join(GTFS, "lineas")
    for f in sorted(os.listdir(d)):
        try:
            lin = json.load(open(os.path.join(d, f), encoding="utf-8"))
        except Exception:
            continue
        nombres = [v[0] for v in lin.values() if v]
        if len(nombres) - len(set(nombres)) > 0:
            res.append(f[:-5])
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("redes", nargs="*")
    ap.add_argument("--colisiones", action="store_true")
    a = ap.parse_args()
    redes = a.redes or (colisiones() if a.colisiones else [])
    if not redes:
        print("nada que hacer")
        return
    destino = os.path.join(GTFS, "horarios")
    os.makedirs(destino, exist_ok=True)
    for cid in redes:
        try:
            h = construye(cid)
        except Exception as e:  # noqa: BLE001
            print(f"  {cid}: FALLO {type(e).__name__}: {e}", file=sys.stderr)
            continue
        f = os.path.join(destino, cid + ".json")
        json.dump(h, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"  {cid}: {len(h)} paradas, {os.path.getsize(f) / 1024:.0f} KB", flush=True)


if __name__ == "__main__":
    main()
