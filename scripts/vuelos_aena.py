#!/usr/bin/env python3
"""Vuelos reales de los aeropuertos españoles, desde Aena, una vez al día.

Fuente: el servidor MCP público `aena-mcp` (envoltorio de las dos APIs de vuelos de Aena:
la REST B2B y el tablón de la web). Desde la VM la web de Aena está bloqueada por su WAF
(«Bloqueada por Seguridad») y OpenSky devuelve 403, así que se tira del worker, que sí responde.
Cuando haya secret de Aena se cambia solo la forma de pedir el token.

Se guarda un snapshot en `datos/vuelos/aena.json`: el planificador lee SIEMPRE de ahí, nunca de
la red, así que una consulta del chat no gasta ni una llamada y el día que el worker caiga se
sigue planificando con el último snapshot.

    python3 scripts/vuelos_aena.py                # todos los aeropuertos de la lista
    python3 scripts/vuelos_aena.py --solo MAD ALC # unos pocos, para probar
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.environ.get("DATOS") or os.path.join(REPO, "datos")
DEST = os.path.join(DATOS, "vuelos")
MCP = "https://aena-mcp.carlos-ls.workers.dev/mcp"
UA = "Mozilla/5.0 (X11; Linux x86_64) OpenInfraES/1.0"
HORAS = 36          # ventana hacia delante de cada petición

# Aeropuertos que se piden. Los 50 de Aena tardan ~2 min; con estos está casi todo el tráfico
# doméstico. Uno más se añade aquí y ya entra.
AEROPUERTOS = [
    "MAD", "BCN", "PMI", "AGP", "ALC", "VLC", "SVQ", "BIO", "IBZ", "LPA",
    "TFS", "TFN", "LPA", "ACE", "FUE", "SPC", "LPA", "SCQ", "VGO", "OVD",
    "SDR", "ZAZ", "PNA", "LEI", "GRX", "XRY", "MLN", "VLL", "SLM", "RMU",
    "MJV", "LCG", "EAS", "BOD", "BJZ", "CQM", "VIT", "PSC", "REU", "GRO",
]


def _rpc(payload, sid=None, timeout=60):
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
         "User-Agent": UA}
    if sid:
        h["mcp-session-id"] = sid
    req = urllib.request.Request(MCP, data=json.dumps(payload).encode(), headers=h)
    r = urllib.request.urlopen(req, timeout=timeout)
    cuerpo = r.read().decode("utf-8", "replace")
    nuevo_sid = r.headers.get("mcp-session-id") or sid
    for ln in cuerpo.splitlines():
        if ln.startswith("data:"):
            try:
                return json.loads(ln[5:].strip()), nuevo_sid
            except Exception:
                continue
    try:
        return json.loads(cuerpo), nuevo_sid
    except Exception:
        return {}, nuevo_sid


def abre():
    d, sid = _rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                              "clientInfo": {"name": "openinfraes", "version": "1"}}})
    _rpc({"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)
    return sid


_RE_VUELO = re.compile(r"^(\S+)(?:\s+\([^)]*\))?\s+([A-Z]{3})\s+→\s+([A-Z]{3})\s*$")
_RE_HORA = re.compile(r"(\d{2}/\d{2}/\d{4})\s+(\d{2}:\d{2})(?:\s*→\s*(\d{2}:\d{2}))?"
                      r"\s*(?:\([^)]*\))?\s*\[([^\]]+)\]")
_RE_TERM = re.compile(r"terminal\s+(\S+)")


def parte(texto):
    """Convierte el texto del MCP en vuelos. El formato es regular, pero se comprueba cada línea:
    si un vuelo no encaja se descarta, no se rellena a ojo."""
    fuera = []
    actual = None
    for ln in texto.splitlines():
        ln = ln.strip()
        m = _RE_VUELO.match(ln)
        if m:
            actual = {"vuelo": m.group(1), "de": m.group(2), "a": m.group(3)}
            fuera.append(actual)
            continue
        if not actual:
            continue
        h = _RE_HORA.search(ln)
        if h:
            actual["salida"] = f"{h.group(1)} {h.group(2)}"
            if h.group(3):
                actual["llega"] = f"{h.group(1)} {h.group(3)}"
            actual["estado"] = h.group(4).split("/")[-1].strip()
            continue
        t = _RE_TERM.search(ln)
        if t:
            actual["terminal"] = t.group(1)
    return [v for v in fuera if v.get("salida")]


def pide(sid, iata, fuente="website", fecha=None):
    args = {"airport": iata, "direction": "departures", "source": fuente,
            "collapseCodeshares": True}
    if fecha:
        args["date"] = fecha
    d, _ = _rpc({"jsonrpc": "2.0", "id": 9, "method": "tools/call",
                 "params": {"name": "search_flights", "arguments": args}}, sid)
    trozos = (d.get("result", {}).get("content") or [])
    texto = "\n".join(c.get("text", "") for c in trozos if c.get("type") == "text")
    if not texto:
        return [], (d.get("error") or {}).get("message") or "sin respuesta"
    return parte(texto), None


def estima_llegadas(vuelos, aps):
    """El tablón de la web da salida y casi nunca llegada (6 % con suerte). Se estima el vuelo:
    25 min de rodaje y subida + distancia de círculo máximo a 700 km/h. Se marca `est` y el plan
    lo dice: la salida es la real, la llegada es una estimación de ±10 min."""
    rellenos = 0
    for v in vuelos:
        # La hora de llegada del tablón no es de fiar: llegan cosas como BCN-AGP en 4 minutos
        # (es la estimación de un vuelo ya cerrado, o la fila de al lado). La salida sí es real,
        # así que la llegada se calcula siempre por distancia y se marca como estimada.
        o, d = aps.get(v["de"]), aps.get(v["a"])
        if not o or not d:
            continue
        from math import asin, cos, radians, sin, sqrt
        la1, lo1, la2, lo2 = radians(o["lat"]), radians(o["lon"]), radians(d["lat"]), radians(d["lon"])
        h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
        km = 2 * 6371 * asin(sqrt(h))
        minutos = 25 + (km / 700.0) * 60
        try:
            t = dt.datetime.strptime(v["salida"], "%d/%m/%Y %H:%M") + dt.timedelta(minutes=minutos)
        except Exception:
            continue
        v["llega"] = t.strftime("%d/%m/%Y %H:%M")
        v["est"] = True
        rellenos += 1
    return rellenos


def aeropuertos():
    """Nombre y coordenadas de cada aeropuerto (OurAirports, una vez y se guarda)."""
    f = os.path.join(DEST, "aeropuertos.json")
    if os.path.exists(f):
        return json.load(open(f, encoding="utf-8"))
    url = "https://davidmegginson.github.io/ourairports-data/airports.csv"
    print("  bajando aeropuertos de OurAirports…", flush=True)
    datos = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}),
                                   timeout=120).read().decode("utf-8", "replace")
    import csv
    import io
    out = {}
    for r in csv.DictReader(io.StringIO(datos)):
        if r.get("iso_country") != "ES" or not r.get("iata_code"):
            continue
        if r.get("scheduled_service") != "yes":
            continue
        out[r["iata_code"]] = {"nombre": r["name"], "lat": float(r["latitude_deg"]),
                               "lon": float(r["longitude_deg"]),
                               "ciudad": (r.get("municipality") or "").strip()}
    os.makedirs(DEST, exist_ok=True)
    json.dump(out, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  {len(out)} aeropuertos españoles", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo", nargs="*", default=None)
    ap.add_argument("--si-toca", type=float, default=0,
                    help="no hace nada si el snapshot tiene menos de N horas (para un cron horario)")
    a = ap.parse_args()
    if a.si_toca:
        f = os.path.join(DEST, "aena.json")
        if os.path.exists(f) and (time.time() - os.path.getmtime(f)) < a.si_toca * 3600:
            print(f"  snapshot de hace {(time.time() - os.path.getmtime(f)) / 3600:.1f} h: se salta")
            return
    os.makedirs(DEST, exist_ok=True)
    aps = aeropuertos()
    lista = a.solo or list(dict.fromkeys(AEROPUERTOS))
    hoy = dt.date.today()
    sid = abre()
    # La fuente REST de Aena da la llegada real, pero el worker la tiene caída a ratos (401).
    # Se prueba UNA vez y se elige para toda la tanda: así no se pierden 40 llamadas fallando.
    # Siempre el tablón público: acepta `date` y devuelve el día entero. La REST da la llegada
    # real, pero como la llegada se recalcula igual y la REST ignora `date`, no aporta y encima
    # el worker la tiene caída a ratos.
    fuente = "website"
    print(f"  fuente: {fuente}", flush=True)
    vuelos, fallos = [], []
    t0 = time.time()
    for i, iata in enumerate(lista, 1):
        if iata not in aps:
            fallos.append((iata, "no está en el catálogo de aeropuertos"))
            continue
        # Hoy y mañana: el tablón del día a las 23:00 ya solo tiene cuatro vuelos, y desde ahí el
        # plan ofrecía esperar ocho horas. Dos peticiones por aeropuerto dan el día entero.
        v, err = [], None
        for fecha in (hoy.isoformat(), (hoy + dt.timedelta(days=1)).isoformat()):
            try:
                trozo, e2 = pide(sid, iata, fuente, fecha)
            except Exception as e:  # noqa: BLE001
                trozo, e2 = [], f"{type(e).__name__}: {e}"
            v.extend(trozo)
            err = err or e2
        if err:
            fallos.append((iata, err))
        vuelos.extend(v)
        print(f"  [{i}/{len(lista)}] {iata}: {len(v)} vuelos", flush=True)
        time.sleep(0.6)
    # solo trayectos con los dos extremos conocidos: un vuelo a un aeropuerto que no tenemos
    # no se puede enlazar y no aporta
    buenos = [v for v in vuelos if v["de"] in aps and v["a"] in aps]
    estimados = estima_llegadas(buenos, aps)
    buenos = [v for v in buenos if v.get("llega")]
    snap = {
        "generado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "fuente": "Aena (vía aena-mcp)",
        "ventana_horas": HORAS,
        "aeropuertos": {k: aps[k] for k in aps if k in {v["de"] for v in buenos} | {v["a"] for v in buenos}},
        "vuelos": buenos,
    }
    f = os.path.join(DEST, "aena.json")
    json.dump(snap, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    recibo = {"generado": snap["generado"], "vuelos": len(buenos), "fuente": fuente,
              "estimados": estimados,
              "descartados": len(vuelos) - len(buenos), "aeropuertos": len(snap["aeropuertos"]),
              "fallos": fallos, "segundos": round(time.time() - t0, 1),
              "kb": round(os.path.getsize(f) / 1024, 1)}
    json.dump(recibo, open(os.path.join(DEST, "_recibo.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"\n{len(buenos)} vuelos · {len(snap['aeropuertos'])} aeropuertos · "
          f"{recibo['kb']} KB · {recibo['segundos']} s · fallos: {len(fallos)}")
    for iata, err in fallos[:5]:
        print(f"  FALLO {iata}: {err}", file=sys.stderr)


if __name__ == "__main__":
    main()
