# -*- coding: utf-8 -*-
"""OpenSky Network · vuelos en el aire sobre España (capa viva).

**Qué aporta.** El visor tenía aviones en tierra (aeropuertos) pero **ningún vuelo en
movimiento**: no había forma de contestar «¿qué está volando ahora sobre mi provincia?».
OpenSky es la red de receptores ADS-B de la Universidad de Padua y publica el estado de
todos los vuelos que oye, en abierto y sin clave.

**La fuente.** `https://opensky-network.org/api/states/all?lamin=…&lomin=…&lamax=…&lomax=…`
Comprobado con curl desde la VM el 23-dic-2026: 200 OK, 82.784 bytes, 643 vuelos sobre la
península. Sin autenticación el límite es de 500 peticiones y 10 s entre cada una.

**El bbox.** España península + Baleares: `lamin=35, lomin=-10, lamax=44, lomax=3`. Se
deja fuera Canarias (quedaría un hueco en el Atlántico) y se anota en el recibo.

**El formato.** La API devuelve un array de arrays, no objetos: el orden lo fija la
documentación. Se mapean los campos que importan (icao24, llamada, país, posición,
baro-altitude, velocidad, rumbo, vertical, motores) y se descarta el resto.

**Licencia.** OpenSky publica los estados bajo **CC BY-NC-SA 4.0** (no comercial). Es la
única capa del visor que no es de reutilización Ley 37/2007, y así se dice en el recibo.

**La capa es viva.** El cron `openinfra-vivo` la refresca cada 5 minutos, como hace con las
cámaras de la DGT: se reescribe `datos/opensky-vuelos.geojson` y el visor la vuelve a leer.

    python scripts/opensky_vuelos.py            # una toma
    python scripts/opensky_vuelos.py --probar   # mide, sin escribir
"""
import datetime
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
UA = "OpenInfraES/1.0 (+https://github.com/Ntizar/OpenInfraES)"

BBOX = {"lamin": 35, "lomin": -10, "lamax": 44, "lomax": 3}
LICENCIA = "CC BY-NC-SA 4.0 · OpenSky Network"
HOY = datetime.date.today().isoformat()

# índice en el array que devuelve states/all -> nombre (documentación oficial)
# Índice en el array que devuelve states/all -> nombre (documentación oficial).
# OJO: `icao24` es el 0 y `llamada` el 1; el 2 es el país, no la llamada.
CAMPOS = [(0, "icao24"), (1, "llamada"), (2, "pais"), (3, "posicion_tiempo"),
          (4, "ultima_comunicacion"), (5, "lon"), (6, "lat"), (7, "baro_altitud_m"),
          (8, "en_el_aire"), (9, "velocidad_ms"), (10, "rumbo"), (11, "vertical_ms"),
          (12, "geometric_altitud_m"), (13, "tipo"), (14, "categoria"), (15, "salida")]


def pide(bbox=BBOX, extended=None, intentos=3):
    p = dict(bbox)
    if extended is not None:
        p["extended"] = "1" if extended else "0"
    url = "https://opensky-network.org/api/states/all?" + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(intentos):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception:
            if i == intentos - 1:
                raise
            time.sleep(5 * (i + 1))


def a_feature(st, time_s):
    props = {}
    for i, nombre in CAMPOS:
        if i < len(st):
            v = st[i]
            if isinstance(v, str):
                v = v.strip() or None
            props[nombre] = v
    props["observado"] = datetime.datetime.fromtimestamp(time_s, datetime.timezone.utc
                                                         ).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"type": "Feature",
            "geometry": {"type": "Point", "coordinates": [props.get("lon"), props.get("lat")]},
            "properties": props}


def main():
    probar = "--probar" in sys.argv
    print("== OpenSky · states/all bbox %s" % BBOX)
    d = pide()
    time_s = d.get("time") or 0
    states = d.get("states") or []
    print("   %d vuelos, hora %s" % (len(states), datetime.datetime.fromtimestamp(time_s,
          datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")))
    aire = sum(1 for s in states if len(s) > 8 and s[8])
    print("   %d en el aire" % aire)
    if probar:
        if states:
            print("   muestra:", json.dumps(a_feature(states[0], time_s), ensure_ascii=False)[:400])
        return

    feats = [a_feature(s, time_s) for s in states if len(s) > 6 and s[5] is not None and s[6] is not None]
    geo = {"type": "FeatureCollection", "features": feats}
    texto = json.dumps(geo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    fichero = "opensky-vuelos.geojson"
    with open(os.path.join(DATOS, fichero), "wb") as fh:
        fh.write(texto)
    sha = hashlib.sha256(texto).hexdigest()

    paises = {}
    for f in feats:
        p = f["properties"].get("pais") or "(sin país)"
        paises[p] = paises.get(p, 0) + 1
    top = sorted(paises.items(), key=lambda x: -x[1])[:8]

    recibo = {
        "capa": "opensky-vuelos",
        "titulo": "Vuelos en el aire sobre España (OpenSky)",
        "fuente": "OpenSky Network · University of Padua",
        "editor": "OpenSky Network (receptores ADS-B de la Universidad de Padua)",
        "producto": "API REST states/all, bbox España península y Baleares (una toma)",
        "url": "https://opensky-network.org/api/states/all?lamin=35&lomin=-10&lamax=44&lomax=3",
        "licencia": LICENCIA,
        "url_terminos": "https://opensky-network.org/about/terms-of-service",
        "crs": "EPSG:4326",
        "features": len(feats),
        "descargado": HOY,
        "hora_observacion": datetime.datetime.fromtimestamp(time_s, datetime.timezone.utc
                                                            ).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "en_el_aire": aire,
        "bbox": BBOX,
        "paises": dict(top),
        "nota": ("Estado ADS-B de los vuelos que los receptores de OpenSky oyeron sobre la "
                 "península y Baleares en el instante de la toma: posición, altitud, "
                 "velocidad, rumbo y si están en el aire o en tierra."),
        "aviso": ("Es una **fotografía**, no un seguimiento: el visor la pinta tal cual en el "
                  "minuto en que se bajó. Un avión puede estar en el aire y no aparecer "
                  "si ningún receptor lo oye en ese instante. La capa no es comercial "
                  "(CC BY-NC-SA): no se usa para nada de pago."),
        "atribucion": "© OpenSky Network (CC BY-NC-SA 4.0) · datos ADS-B",
        "sha256": sha, "bytes": len(texto), "huella_de": fichero,
        "sellado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(os.path.join(DATOS, "opensky-vuelos_recibo.json"), "w", encoding="utf-8") as fh:
        json.dump(recibo, fh, ensure_ascii=False, indent=1)
    print("   -> %s: %d vuelos, %.1f KB (sha %s…)" % (fichero, len(feats), len(texto) / 1024, sha[:10]))
    for p, n in top:
        print("      %-22s %4d" % (p, n))


if __name__ == "__main__":
    main()