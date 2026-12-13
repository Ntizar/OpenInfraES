#!/usr/bin/env python3
"""Viajes baratos entre ciudades españolas: tren + vuelo con PRECIOS REALES.

Port a biblioteca estándar de las ideas de dos proyectos MIT, con crédito:

  · tripes (https://github.com/ahorrandocon20/tripes, MIT «chollotrip contributors»):
    los patrones tren→vuelo, vuelo→tren y tren→vuelo→tren, el colchón de 150 min,
    los traslados estación⇄aeropuerto (su `airports_es.csv`, en vendor/tripes/),
    la poda por precio, la caché de 6 h y los enlaces de compra.
  · renfe-cli (https://github.com/luisgonzaleznf/renfe-cli, MIT «luisgonzaleznf»):
    el flujo anónimo de la tienda legacy de Renfe (formulario → DWR → lista de
    trenes con tarifas) y el de la API nueva (token público → search-travel →
    journey-search), el listado de estaciones (vendor/renfe-cli/stations.json)
    y el lector de literales JavaScript que nunca evalúa nada.

Qué NO entra, y se declara: Alsa y Vueling. Sus endpoints exigen huella TLS de
navegador (curl-cffi) y este servidor es stdlib a propósito (Dockerfile sin
dependencias). Aquí el terrestre es Renfe y el aéreo Ryanair (farfnd, endpoint
público no oficial: puede cambiar o caer sin aviso).

Mejora sobre tripes: las horas de farfnd son LOCALES de cada aeropuerto. tripes
las trata todas como peninsulares y en Canarias se equivoca una hora; aquí cada
aeropuerto lleva su zona (Atlantic/Canary o Europe/Madrid) y la cuenta se hace
en hora peninsular.

Uso:
    python3 viaje_barato.py Alicante Tenerife 2026-12-21
    python3 viaje_barato.py Madrid Palma --json
    python3 viaje_barato.py Madrid Santiago            # fecha por defecto: mañana

Desde el chat: «cómo ir más barato de X a Y el 21 de diciembre» (chat_openinfra)
y la herramienta MCP `es.viaje.barato`. La búsqueda tarda 10-25 s en frío y menos
de 1 s con la caché de 6 h. Nunca inventa un precio: si un proveedor falla, se
dice y se busca con el otro.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import http.cookiejar
import json
import os
import re
import secrets
import string
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

RAIZ = os.path.dirname(os.path.abspath(__file__))
CSV_AEROPUERTOS = os.path.join(RAIZ, "vendor", "tripes", "airports_es.csv")
JSON_ESTACIONES = os.path.join(RAIZ, "vendor", "renfe-cli", "stations.json")

MADRID = ZoneInfo("Europe/Madrid")
CANARIA = ZoneInfo("Atlantic/Canary")
CANARIAS = {"TFN", "TFS", "LPA", "FUE", "ACE", "SPC", "VDE", "GMZ"}

# Renfe vende en su API nueva a partir de esta fecha; antes, la tienda legacy.
NSV_PRIMER_DIA = date(2027, 1, 25)
MARGEN_MIN = 150          # colchón entre llegar a la ciudad del vuelo y despegar
TTL_CACHE = 6 * 3600      # los precios cambian despacio; los proveedores, no tanto
MAX_ESPERA_REV = 24 * 60  # en vuelo→tren se tolera pasar la noche, no más de un día
RADIO_DIRECTO_KM = 60     # aeropuerto «del sitio» si está a menos de esto
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36 OpenInfraES/1.0")

WEB_RENFE = "https://venta.rsv.renfe.com"
API_RENFE = "https://api.rsv.renfe.com"
LEGACY_BASE = "https://venta.renfe.com/vol"
RYANAIR_URL = "https://www.ryanair.com/api/farfnd/v4/oneWayFares"

COLOR_LINEA = ["#3b82f6", "#22c55e", "#a855f7", "#f59e0b", "#ef4444", "#06b6d4"]


class ViajeError(RuntimeError):
    """Fallo de un proveedor, con mensaje enseñable."""


class RenfeBloqueo(ViajeError):
    """403/429 o página de challenge: no se reintenta, se espera."""


class RenfeTransitorio(ViajeError):
    """5xx o corte de conexión: vale otro intento."""


# ------------------------------------------------------------------ utilidades

def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", str(t or ""))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _km(la1, lo1, la2, lo2) -> float:
    from math import asin, cos, radians, sin, sqrt
    la1, lo1, la2, lo2 = map(radians, (la1, lo1, la2, lo2))
    a = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * asin(sqrt(a))


def _dt(x) -> datetime:
    """ISO (con zona) a datetime aware en Madrid."""
    d = datetime.fromisoformat(x)
    return d.astimezone(MADRID) if d.tzinfo else d.replace(tzinfo=MADRID)


def _iso(d: datetime) -> str:
    return d.astimezone(MADRID).isoformat()


def _hhmm(d: datetime) -> str:
    return d.astimezone(MADRID).strftime("%H:%M")


def _eur(x) -> str:
    return ("%.2f" % x).replace(".", ",") + " €"


# ------------------------------------------------------------------ caché 6 h
# Port de tripes/cache.py (MIT). En producción va a /data (sobrevive al deploy);
# en la VM, a ~/.cache. Sin disco se sigue buscando en vivo: cachear es optimización.

_CACHE_LOCK = threading.Lock()


def _cache_path() -> str:
    env = os.environ.get("OPENINFRAES_VIAJES_CACHE")
    if env:
        return env
    datos = os.environ.get("DATOS") or ""
    if datos.startswith("/data"):
        return os.path.join(datos, "viajes-cache.json")
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return os.path.join(base, "openinfraes-viajes", "cache.json")


def _cache_load() -> dict:
    try:
        with open(_cache_path(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def cache_lookup(kind: str, args: tuple, ttl: int = TTL_CACHE):
    with _CACHE_LOCK:
        e = _cache_load().get(kind + ":" + hashlib.sha1("|".join(map(str, args)).encode()).hexdigest())
    if not e or time.time() - e.get("t", 0) > ttl:
        return None
    return e.get("v")


def cache_store(kind: str, args: tuple, valor) -> None:
    clave = kind + ":" + hashlib.sha1("|".join(map(str, args)).encode()).hexdigest()
    with _CACHE_LOCK:
        d = _cache_load()
        d[clave] = {"t": time.time(), "v": valor}
        d = {k: e for k, e in d.items() if time.time() - e.get("t", 0) <= TTL_CACHE}
        try:
            os.makedirs(os.path.dirname(_cache_path()), exist_ok=True)
            tmp = _cache_path() + ".par"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False)
            os.replace(tmp, _cache_path())
        except OSError:
            pass


# ------------------------------------------------------------------ aeropuertos y estaciones

_AEROPUERTOS = None
_ESTACIONES = None


def aeropuertos() -> list[dict]:
    """El CSV de tripes (MIT): iata, ciudad, coords, ciudad con tren, traslado min/€."""
    global _AEROPUERTOS
    if _AEROPUERTOS is None:
        out = []
        with open(CSV_AEROPUERTOS, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                out.append({
                    "iata": row["iata"], "ciudad": row["city"],
                    "lat": float(row["lat"]), "lon": float(row["lon"]),
                    "tren": (row.get("renfe_city") or "").strip(),
                    "traslado_min": int(row["transfer_minutes"]),
                    "traslado_eur": float(row["transfer_cost_eur"]),
                })
        _AEROPUERTOS = out
    return _AEROPUERTOS


def estaciones() -> list[dict]:
    global _ESTACIONES
    if _ESTACIONES is None:
        with open(JSON_ESTACIONES, encoding="utf-8") as f:
            _ESTACIONES = json.load(f)["stations"]
    return _ESTACIONES


def _estacion_rank(q: str, s: dict):
    """0 código, 1 nombre exacto, 2 prefijo, 3 palabra que empieza, 4 contiene (renfe-cli, MIT)."""
    if q.upper() == s["_u_i_c_station_code"].upper():
        return 0
    n = _norm(s["name"]).replace("todas", " ").strip()
    n = re.sub(r"\s+", " ", n)
    if not q:
        return None
    if n == q:
        return 1
    if n.startswith(q):
        return 2
    if re.search(r"(?:^| )" + re.escape(q), n):
        return 3
    if q in n:
        return 4
    return None


def estacion(txt: str) -> dict | None:
    """La estación (o grupo «(Todas)») que casa con el texto; None si no hay.

    A igualdad de rango mandan los grupos de ciudad y las estaciones principales:
    «Madrid» es MADRI (Todas), no una parada concreta.
    """
    q = _norm(txt)
    if not q:
        return None
    scored = []
    for s in estaciones():
        r = _estacion_rank(q, s)
        if r is not None:
            scored.append((r, not (s.get("agglomeration_type") == "geographical"),
                           not s.get("main_station"), len(s["name"]), s))
    if not scored:
        return None
    scored.sort(key=lambda x: x[:4])
    s = scored[0][4]
    return {"code": s["_u_i_c_station_code"], "name": s["name"],
            "group": s.get("agglomeration_type") == "geographical"}


# Alias de ciudades: como llama la gente a los sitios de la tabla.
_ALIAS = {
    "palma": "mallorca", "palma de mallorca": "mallorca",
    "gran canaria": "las palmas", "donostia": "san sebastian",
    "la coruna": "a coruna", "coruna": "a coruna", "alacant": "alicante",
    "valencia": "valencia", "valladolid": "valladolid",
    "santiago": "santiago de compostela", "jerez": "jerez de la frontera",
    "castellon": "castello de la plana", "castello": "castello de la plana",
    "tenerife": "tenerife", "menorca": "menorca", "ibiza": "ibiza",
    "lanzarote": "lanzarote", "fuerteventura": "fuerteventura",
    "la palma": "la palma", "el hierro": "el hierro", "la gomera": "la gomera",
    "melilla": "melilla",
}


def resolver(txt: str, lat=None, lon=None) -> dict | None:
    """Sitio → aeropuertos propios + estación de tren de su ciudad.

    Tres caminos, en orden: ciudad de la tabla (con alias), cercanía real (si hay
    coordenadas) y estación de tren. Las islas no tienen tren: su ciudad_tren es
    None y los patrones con tren se descartan solos.
    """
    n = _norm(txt)
    aps = aeropuertos()
    if n in ("aqui", "mi ubicacion", "donde estoy", "desde aqui") and lat is not None and lon is not None:
        cerca = sorted(aps, key=lambda a: _km(float(lat), float(lon), a["lat"], a["lon"]))
        if cerca and _km(float(lat), float(lon), cerca[0]["lat"], cerca[0]["lon"]) <= RADIO_DIRECTO_KM:
            txt = cerca[0]["ciudad"]
            n = _norm(txt)
    if not n:
        return None
    n = _ALIAS.get(n, n)
    propios = [a for a in aps if _norm(a["ciudad"]) == n]
    if not propios:
        pref = [a for a in aps if _norm(a["ciudad"]).startswith(n + " ") or
                _norm(a["ciudad"]).startswith(n)]
        if pref:
            ciudad = min({_norm(a["ciudad"]) for a in pref}, key=len)
            propios = [a for a in pref if _norm(a["ciudad"]) == ciudad]
    if lat is not None and lon is not None and not propios:
        # la cercanía solo decide cuando el nombre no casa con ninguna ciudad de la
        # tabla: si casa, sus aeropuertos son los propios (LCG no es «de Santiago»
        # por estar a 48 km; para eso ya está el patrón vuelo→tren)
        propios = [a for a in aps if _km(float(lat), float(lon), a["lat"], a["lon"]) <= RADIO_DIRECTO_KM]
    est = None
    if propios:
        nombres = {a["tren"] for a in propios if a["tren"]}
        for nombre in sorted(nombres, key=len):
            est = estacion(nombre)
            if est:
                break
    if est is None:
        est = estacion(txt)
    if not propios and est is None:
        return None
    if not propios:
        # Sin aeropuerto propio pero con tren (p. ej. Toledo): los vuelos llegan
        # por un aeropuerto alternativo y el último tramo es tren.
        ciudad = est["name"].replace(" (Todas)", "")
        return {"nombre": txt.strip(), "lat": lat, "lon": lon, "aeropuertos": [],
                "estacion": est, "ciudad": ciudad}
    la = lat if lat is not None else sum(a["lat"] for a in propios) / len(propios)
    lo = lon if lon is not None else sum(a["lon"] for a in propios) / len(propios)
    ciudad = propios[0]["ciudad"]
    return {"nombre": ciudad, "lat": float(la), "lon": float(lo),
            "aeropuertos": [a["iata"] for a in propios],
            "estacion": est, "ciudad": ciudad}


# ------------------------------------------------------------------ Ryanair (farfnd)

def _ryanair_origen(iata: str, fecha: str) -> list[dict]:
    """Una petición por aeropuerto de salida: la tarifa más barata a cada destino.

    farfnd da horas LOCALES sin zona: se les pone la del aeropuerto y se pasan a
    peninsular para la cuenta. Endpoint no oficial: dos intentos y se declara.
    """
    guardado = cache_lookup("ryanair", (iata, fecha))
    if guardado is not None:
        return guardado
    params = urllib.parse.urlencode({
        "departureAirportIataCode": iata,
        "outboundDepartureDateFrom": fecha, "outboundDepartureDateTo": fecha,
        "currency": "EUR", "market": "es-es"})
    req = urllib.request.Request(RYANAIR_URL + "?" + params,
                                 headers={"User-Agent": UA, "Accept": "application/json",
                                          "Accept-Language": "es-ES"})
    ultimo = None
    for intento in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=12) as r:
                doc = json.load(r)
            break
        except Exception as e:
            ultimo = e
            if intento == 1:
                time.sleep(1)
    else:
        raise ViajeError("Ryanair no respondió para %s: %s" % (iata, str(ultimo)[:120]))
    tz = CANARIA if iata in CANARIAS else MADRID
    legs = []
    for fare in doc.get("fares") or []:
        out = fare.get("outbound") or {}
        try:
            a = out["arrivalAirport"]["iataCode"]
            precio = out["price"]
            if precio.get("currencyCode") not in (None, "EUR"):
                continue
            dep = datetime.fromisoformat(out["departureDate"]).replace(tzinfo=tz)
            arr_tz = CANARIA if a in CANARIAS else MADRID
            arr = datetime.fromisoformat(out["arrivalDate"]).replace(tzinfo=arr_tz)
            legs.append({
                "de": iata, "a": a, "aerolinea": "Ryanair",
                "salida": _iso(dep), "llegada": _iso(arr),
                "salida_local": dep.isoformat(), "llegada_local": arr.isoformat(),
                "min": int((arr - dep).total_seconds() // 60),
                "vuelo": out.get("flightNumber") or "",
                "precio": round(float(precio["value"]), 2),
                "url": ("https://www.ryanair.com/es/es/trip/flights?origin=%s&destination=%s"
                        "&dateOut=%s&adults=1&teens=0&children=0&infants=0" % (iata, a, fecha)),
            })
        except (KeyError, TypeError, ValueError):
            continue
    cache_store("ryanair", (iata, fecha), legs)
    return legs


# ------------------------------------------------------------------ Renfe: sesión anónima

_SESION = {"key": None, "token": None, "expira": 0.0, "terminal": None, "session": None}
_SESION_LOCK = threading.Lock()
_MINT_ERROR = [None, 0.0]


def _http_json(method: str, url: str, headers: dict, body=None, timeout=25):
    h = {"User-Agent": UA, "Accept": "application/json, text/plain, */*",
         "Accept-Language": "es-ES"}
    h.update(headers or {})
    data = json.dumps(body).encode() if body is not None else None
    if data is not None:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            ctype = r.headers.get("Content-Type", "").lower()
            txt = r.read().decode("utf-8", "replace")
            if "html" in ctype:
                raise RenfeBloqueo("Renfe devolvió HTML en vez de JSON (protección antibot)")
            return json.loads(txt)
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode("utf-8", "replace")[:200]
        if "html" in (e.headers.get("Content-Type") or "").lower():
            raise RenfeBloqueo("Renfe devolvió una página de challenge (%s)" % e.code)
        if e.code in (403, 429):
            raise RenfeBloqueo("Renfe rechazó la petición (%s); hay que esperar" % e.code)
        if e.code == 401:
            raise ViajeError("Renfe rechazó la sesión anónima (401)")
        if e.code >= 500:
            raise RenfeTransitorio("Renfe devolvió %s" % e.code)
        raise ViajeError("Renfe rechazó la petición (%s): %s" % (e.code, cuerpo))
    except urllib.error.URLError as e:
        raise RenfeTransitorio("Renfe no respondió: %s" % str(e.reason)[:120])
    except ValueError:
        raise ViajeError("Renfe devolvió algo que no es JSON")


def _sesion_renfe() -> dict:
    """Token anónimo de la API nueva (30 min), como la web antes de iniciar sesión.

    La x-api-key se lee en cada mint de la config pública: si Renfe la rota, se
    cura sola. El terminal id sale del JWT. (Flujo de renfe-cli, MIT.)
    """
    with _SESION_LOCK:
        if _SESION["token"] and time.time() < _SESION["expira"]:
            return dict(_SESION)
        if _MINT_ERROR[0] and time.time() - _MINT_ERROR[1] < 30:
            raise _MINT_ERROR[0]
        try:
            cfg = _http_json("GET", WEB_RENFE + "/config/arch-config.json", {})
            key = ((cfg.get("arch") or {}).get("security") or {}).get("apiKey")
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9]{20,80}", key):
                raise ViajeError("la config pública de Renfe no trae apiKey usable")
            tok = _http_json("GET", API_RENFE + "/user/external-users-login/v1/tokens/public",
                             {"x-api-key": key, "channel": "VLP"})
            token = tok.get("accessToken")
            if not isinstance(token, str) or token.count(".") != 2:
                raise ViajeError("Renfe no devolvió accessToken")
            vida = tok.get("expiresIn")
            vida = min(vida if isinstance(vida, int) and vida > 0 else 1800, 1800)
            import base64
            claims = json.loads(base64.urlsafe_b64decode(token.split(".")[1] + "=="))
            terminal = claims.get("custom:terminal_id")
            _SESION.update(key=key, token=token, expira=time.time() + max(vida - 60, 30),
                           terminal=terminal if isinstance(terminal, str) else None,
                           session=str(uuid.uuid4()))
            _MINT_ERROR[0] = None
            return dict(_SESION)
        except ViajeError as e:
            _MINT_ERROR[0], _MINT_ERROR[1] = e, time.time()
            raise


def _cabeceras_renfe(s: dict) -> dict:
    h = {"authorization": "Bearer " + s["token"], "x-api-key": s["key"], "channel": "VLP",
         "session-id": s["session"], "origin": WEB_RENFE, "referer": WEB_RENFE + "/"}
    if s["terminal"]:
        h["x-terminal-id"] = s["terminal"]
    return h


# ------------------------------------------------------------------ Renfe: tienda legacy
# Las cuatro peticiones de una búsqueda de invitado (renfe-cli/legacy.py, MIT),
# con cookiejar de stdlib. El literal JavaScript se lee como dato, nunca se evalúa.

_ADMIN = "0071"
_RE_SESION_DWR = re.compile(r'r\.handleCallback\("0","0","([A-Za-z0-9$*_.!-]{8,64})"\)')
_LLAMADA_TRENES = 'r.handleCallback("1","0",'
_RE_PRECIO = re.compile(r"([0-9]{1,5})(?:,([0-9]{1,2}))?")
_RE_HORA = re.compile(r"([01][0-9]|2[0-3])[:.]([0-5][0-9])(?:[:.][0-5][0-9])?")
_EN_VENTA = ("", "8")


def _formulario_legacy(o: dict, d: dict, dia: date) -> dict:
    mostrado = dia.strftime("%d/%m/%Y")
    clave_o = "%s,%s,%s" % (_ADMIN, o["code"], "null" if o["group"] else o["code"])
    clave_d = "%s,%s,%s" % (_ADMIN, d["code"], "null" if d["group"] else d["code"])
    return {
        "tipoBusqueda": "autocomplete", "currenLocation": "menuBusqueda", "vengoderenfecom": "SI",
        "desOrigen": o["name"].upper(), "desDestino": d["name"].upper(),
        "cdgoOrigen": clave_o, "cdgoDestino": clave_d,
        "idiomaBusqueda": "ES", "FechaIdaSel": mostrado, "FechaVueltaSel": "",
        "_fechaIdaVisual": mostrado, "_fechaVueltaVisual": "",
        "minPriceDeparture": "false", "minPriceReturn": "false", "adultos_": "1",
        "ninos_": "0", "ninosMenores": "0", "codPromocional": "", "plazaH": "false",
        "sinEnlace": "false", "conMascota": "false", "conBicicleta": "false",
        "asistencia": "false", "Idioma": "es", "Pais": "ES", "franjaHoraI": "", "franjaHoraV": "",
    }


def url_renfe(o: dict, d: dict, dia: date) -> str:
    """Donde se elige el tren y se paga. Antes del corte, la lista de ese día."""
    if dia < NSV_PRIMER_DIA:
        return LEGACY_BASE + "/buscarTren.do?" + urllib.parse.urlencode(_formulario_legacy(o, d, dia))
    return (WEB_RENFE + "/coext/search?" +
            urllib.parse.urlencode({"originUicStationCode": o["code"],
                                    "destinationUicStationCode": d["code"], "isOneWay": "true"}))


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _legacy_busca(o: dict, d: dict, dia: date) -> list[dict]:
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), _SinRedireccion)

    def pide(method, url, data=None, headers=None, timeout=15):
        h = {"User-Agent": UA, "Accept-Language": "es-ES"}
        h.update(headers or {})
        req = urllib.request.Request(url, data=data.encode() if isinstance(data, str) else data,
                                     headers=h, method=method)
        try:
            r = opener.open(req, timeout=timeout)
            return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read().decode("utf-8", "replace")
        except urllib.error.URLError as e:
            raise RenfeTransitorio("tienda legacy: %s" % str(e.reason)[:120])

    def cookies(extra=None):
        parts = ["%s=%s" % (c.name, c.value) for c in cj]
        if extra:
            parts.append(extra)
        return "; ".join(parts)

    # 1) el formulario de www.renfe.com, que responde 302 a la página de resultados
    st, hd, _ = pide("POST", LEGACY_BASE + "/buscarTren.do?Idioma=es&Pais=ES",
                     urllib.parse.urlencode(_formulario_legacy(o, d, dia)),
                     {"Content-Type": "application/x-www-form-urlencoded",
                      "Origin": "https://www.renfe.com", "Referer": "https://www.renfe.com/"})
    loc = hd.get("Location") or hd.get("location") or ""
    if st != 302 or "buscarTrenEnlaces.do" not in loc:
        raise RenfeBloqueo("la tienda legacy no mandó a la página de resultados (%s)" % st)
    # 2) la página de resultados (su script la rellena)
    st, _, txt = pide("GET", loc, headers={"Referer": "https://www.renfe.com/"})
    if st != 200 or "trainEnlacesManager" not in txt:
        raise RenfeBloqueo("la tienda legacy no devolvió la página de resultados (%s)" % st)
    # 3) sesión DWR
    lineas = ["callCount=1", "c0-scriptName=__System", "c0-methodName=generateId", "c0-id=0",
              "batchId=0", "instanceId=0", "page=%2Fvol%2FbuscarTrenEnlaces.do",
              "scriptSessionId=", "windowName="]
    st, hd, txt = pide("POST", LEGACY_BASE + "/dwr/call/plaincall/__System.generateId.dwr",
                       "\n".join(lineas) + "\n",
                       {"Content-Type": "text/plain", "Origin": "https://venta.renfe.com",
                        "Referer": LEGACY_BASE + "/buscarTrenEnlaces.do", "Cookie": cookies()})
    m = _RE_SESION_DWR.search(txt)
    if st != 200 or "html" in (hd.get("Content-Type") or "").lower() or not m:
        raise RenfeBloqueo("la tienda legacy no dio sesión DWR (%s)" % st)
    sesion = m.group(1)
    # 4) la lista de trenes con tarifas
    campos = {"origen": o["code"], "destino": d["code"], "fechaSalida": dia.strftime("%d/%m/%Y"),
              "fechaVuelta": "", "trayecto": "I", "idaVuelta": "", "adultos": "1", "ninos": "0",
              "ninosMenores": "0", "sinEnlace": "false", "conMascota": "false",
              "conBicicleta": "false", "plazaH": "false", "atendo": "false", "tipoFranjaI": "",
              "horaFranjaIda": "", "tipoFranjaV": "", "horaFranjaVuelta": "", "codPromo": ""}
    lineas = ["callCount=1", "nextReverseAjaxIndex=0", "c0-scriptName=trainEnlacesManager",
              "c0-methodName=getTrainsList", "c0-id=0"]
    lineas += ["c0-e%d=string:%s" % (n, urllib.parse.quote(v, safe=""))
               for n, v in enumerate(campos.values(), 1)]
    refs = ", ".join("%s:reference:c0-e%d" % (k, n) for n, k in enumerate(campos, 1))
    page_id = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(10)) + "-" + \
              "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(9))
    lineas += ["c0-param0=Object_Object:{%s}" % refs, "batchId=1", "instanceId=0",
               "page=%2Fvol%2FbuscarTrenEnlaces.do", "scriptSessionId=%s/%s" % (sesion, page_id),
               "windowName="]
    akamai = ", ".join({"true": "1", "false": "0"}.get(v, v) for v in campos.values()).strip()
    st, hd, txt = pide("POST", LEGACY_BASE + "/dwr/call/plaincall/trainEnlacesManager.getTrainsList.dwr",
                       "\n".join(lineas) + "\n",
                       {"Content-Type": "text/plain", "Origin": "https://venta.renfe.com",
                        "Referer": LEGACY_BASE + "/buscarTrenEnlaces.do",
                        "Cookie": cookies("DWRSESSIONID=" + sesion), "akamai-key": akamai})
    if st in (403, 429):
        raise RenfeBloqueo("la tienda legacy rechazó la lista de trenes (%s)" % st)
    if st >= 500:
        raise RenfeTransitorio("la tienda legacy devolvió %s" % st)
    if st != 200 or "html" in (hd.get("Content-Type") or "").lower():
        raise RenfeBloqueo("la tienda legacy no devolvió la lista de trenes (%s)" % st)
    i = txt.find(_LLAMADA_TRENES)
    if i < 0:
        if 'r.handleException("1","0"' in txt:
            raise RenfeTransitorio("la tienda legacy no pudo listar trenes")
        raise ViajeError("la tienda legacy cambió la respuesta (no hay lista de trenes)")
    doc, fin = _read_literal(txt, i + len(_LLAMADA_TRENES))
    if not re.match(r"\s*\);", txt[fin:]):
        raise ViajeError("la tienda legacy cambió la respuesta (literal ilegible)")
    return _legacy_trenes(doc, o, d)


def _legacy_trenes(doc, o: dict, d: dict) -> list[dict]:
    if isinstance(doc, dict) and "listadoTrenes" in doc and doc["listadoTrenes"] is None:
        raise RenfeTransitorio("la tienda legacy no está listando trenes ahora mismo")
    try:
        (salida,) = doc["listadoTrenes"]
    except (TypeError, ValueError, KeyError):
        raise ViajeError("la tienda legacy cambió la respuesta (listadoTrenes)")
    if salida.get("hayError") is True:
        raise RenfeTransitorio("la tienda legacy reportó un error para esta búsqueda")
    filas = salida.get("listviajeViewEnlaceBean") or []
    if not isinstance(filas, list):
        raise ViajeError("la tienda legacy cambió la respuesta (trenes)")
    trenes = []
    for fila in filas:
        try:
            trenes.append(_legacy_tren(fila))
        except (KeyError, IndexError, TypeError, ValueError):
            continue  # una fila corrupta no tumba la lista
    return trenes


def _legacy_tren(fila: dict) -> dict:
    tramos = fila["trayectos"]
    if not tramos:
        raise ValueError("sin trayectos")
    piernas = []
    for tr in tramos:
        dia = date.fromisoformat(tr["fecha"])
        ms, ml = _RE_HORA.fullmatch(tr["horaSalida"]), _RE_HORA.fullmatch(tr["horaLlegada"])
        if not ms or not ml:
            raise ValueError("hora ilegible")
        sale = datetime(dia.year, dia.month, dia.day, int(ms.group(1)), int(ms.group(2)), tzinfo=MADRID)
        llega = datetime(dia.year, dia.month, dia.day, int(ml.group(1)), int(ml.group(2)), tzinfo=MADRID)
        if llega <= sale:
            llega += timedelta(days=1)  # la respuesta no trae fecha de llegada
        servicio = tr["cdgoTren"]
        if not isinstance(servicio, str) or not re.fullmatch(r"[0-9]{1,6}", servicio):
            raise ValueError("sin número de tren")
        piernas.append({"servicio": servicio, "tipo": tr.get("tipoTren"),
                        "de": tr["cdgoEstacionOrigenTrayecto"], "a": tr["cdgoEstacionDestinoTrayecto"],
                        "salida": sale, "llegada": llega})
    tarifas = []
    for f in fila.get("tarifasDisponibles") or []:
        m = _RE_PRECIO.fullmatch(f.get("precioTarifa") or "")
        if m:
            tarifas.append({"nombre": html.unescape(f.get("titulo") or "") or None,
                            "precio": round(float("%s.%s" % (m.group(1), m.group(2) or "0")), 2)})
    tarifas.sort(key=lambda x: x["precio"])
    en_venta = (fila.get("razonNoDisponible") in _EN_VENTA and fila.get("completo") is not True
                and not (fila.get("soloPlazaH") is True and fila.get("plazaHDisponible") is True)
                and bool(tarifas))
    dur = fila.get("duracionViajeTotalEnMinutos")
    return {"servicio": "+".join(p["servicio"] for p in piernas),
            "tipo": " + ".join(p["tipo"] for p in piernas if p["tipo"]) or None,
            "salida": piernas[0]["salida"], "llegada": piernas[-1]["llegada"],
            "min": dur if isinstance(dur, int) else int((piernas[-1]["llegada"] - piernas[0]["salida"]).total_seconds() // 60),
            "cambios": len(piernas) - 1, "disponible": en_venta,
            "precio": tarifas[0]["precio"] if tarifas else None,
            "tarifas": tarifas}


# El lector de literales JavaScript de renfe-cli (MIT), tal cual: objetos, arrays,
# strings, números, true/false/null. Nada se evalúa; lo raro es un error.
_TOKEN = re.compile(r"""
    (?P<string>"(?:[^"\\\x00-\x1f]|\\.)*")
  | (?P<key>[A-Za-z_$][A-Za-z0-9_$]*)(?=\s*:)
  | (?P<word>true|false|null)
  | (?P<number>-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)
  | (?P<open>[{\[]) | (?P<close>[}\]]) | (?P<mark>[:,]) | (?P<space>\s+)
""", re.VERBOSE)


def _read_literal(text: str, start: int = 0):
    parts, depth, i = [], 0, start
    while True:
        token = _TOKEN.match(text, i)
        if token is None:
            raise ViajeError("literal ilegible (token)")
        i, kind, part = token.end(), token.lastgroup, token.group()
        if kind == "key":
            part = json.dumps(part)
        elif kind == "string":
            part = re.sub(r"\\(.)", lambda m: "'" if m.group(1) == "'" else m.group(), part)
        depth += {"open": 1, "close": -1}.get(kind, 0)
        if not 0 <= depth <= 40:
            raise ViajeError("literal ilegible (profundidad)")
        parts.append(part)
        if depth == 0 and kind in ("string", "word", "number", "close"):
            break
    try:
        return json.loads("".join(parts)), i
    except ValueError:
        raise ViajeError("literal ilegible (json)")


# ------------------------------------------------------------------ Renfe: API nueva

def _ventana_utc(dia: date):
    ini = datetime(dia.year, dia.month, dia.day, tzinfo=MADRID)
    fin = ini + timedelta(days=1)
    f = lambda t: t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    return f(ini), f(fin)


def _nuevo_busca(o: dict, d: dict, dia: date) -> list[dict]:
    s = _sesion_renfe()
    ini, fin = _ventana_utc(dia)
    doc = _http_json("POST", API_RENFE + "/browsing/traveloptions/v1/search-travel",
                     _cabeceras_renfe(s),
                     {"depart_after_datetime": ini, "depart_before_datetime": fin,
                      "travel_path": [{"code": o["code"]}, {"code": d["code"]}],
                      "direction": "OUTBOUND"})
    opciones = doc.get("travel_options")
    if not isinstance(opciones, list):
        raise ViajeError("search-travel cambió la respuesta (travel_options)")
    trenes = []
    for op in opciones:
        path = op.get("travel_path") or []
        if not path:
            continue
        piernas = []
        for p in path:
            try:
                dep = datetime.fromisoformat(p["departure_datetime"].replace("Z", "+00:00"))
                arr = datetime.fromisoformat(p["arrival_datetime"].replace("Z", "+00:00"))
                piernas.append({"servicio": p["service_name"], "tipo": p.get("service_type_code"),
                                "de": p["origin_stop_code"], "a": p["destination_stop_code"],
                                "salida": dep.astimezone(MADRID), "llegada": arr.astimezone(MADRID),
                                "_dep_utc": dep.astimezone(timezone.utc),
                                "_arr_utc": arr.astimezone(timezone.utc),
                                "_schedule": p["schedule_date"]})
            except (KeyError, TypeError, ValueError):
                piernas = []
                break
        if not piernas:
            continue
        dur = op.get("travel_duration")
        trenes.append({"servicio": "+".join(p["servicio"] for p in piernas),
                       "tipo": None,
                       "salida": piernas[0]["salida"], "llegada": piernas[-1]["llegada"],
                       "min": dur if isinstance(dur, int) else int((piernas[-1]["llegada"] - piernas[0]["salida"]).total_seconds() // 60),
                       "cambios": len(piernas) - 1, "disponible": None, "precio": None,
                       "tarifas": [], "_piernas": piernas})
    # tarifas: journey-search en tandas de 3, como la web (Renfe rechaza 22 de golpe)
    with _SESION_LOCK:
        s = dict(_SESION)
    for i in range(0, len(trenes), 3):
        tanda = trenes[i:i + 3]
        rutas = [{"legs": [{"origin": p["de"], "destination": p["a"],
                            "departure": p["_dep_utc"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                            "arrival": p["_arr_utc"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                            "service_name": p["servicio"], "service_type": p["tipo"],
                            "service_schedule_date": p["_schedule"]} for p in t["_piernas"]]}
                 for t in tanda]
        cuerpo = {"is_aftersales": False,
                  "passengers": [{"disability_type": "SD", "type": "A", "id": "passenger_1",
                                  "travel_passes": [], "discount_cards": []}],
                  "travels": [{"direction": "outbound", "origin": o["code"], "destination": d["code"],
                               "excluded_product_types": ["DG", "BK"], "id": "travel_outbound",
                               "departure": dia.isoformat(), "routes": rutas}],
                  "promos": []}
        try:
            doc = _http_json("POST", API_RENFE + "/browsing/journey/v1/orientations/journey-search",
                             _cabeceras_renfe(s), cuerpo)
            precios = _nuevo_precios(doc)
        except ViajeError:
            continue  # sin tarifas se queda el horario, declarado
        for t in tanda:
            clave = tuple((p["servicio"], p["_dep_utc"].strftime("%Y-%m-%dT%H:%M")) for p in t["_piernas"])
            hit = precios.get(clave)
            if hit:
                t["disponible"] = hit["disponible"]
                t["tarifas"] = hit["tarifas"]
                t["precio"] = hit["tarifas"][0]["precio"] if hit["tarifas"] else None
                t["tipo"] = hit["tipo"] or t["tipo"]
    for t in trenes:
        t.pop("_piernas", None)
    return trenes


def _nuevo_precios(doc) -> dict:
    offer = ((doc.get("data") or {}).get("offer") or {})
    rutas = ((offer.get("travels") or [{}])[0]).get("routes") or []
    familias = {f.get("id"): f.get("name") for f in offer.get("product_families") or []
                if isinstance(f, dict)}
    out = {}
    for ruta in rutas:
        piernas = ruta.get("legs") or []
        if not piernas:
            continue
        try:
            clave = tuple((p["service_name"],
                           datetime.fromisoformat(p["departure_station"]["departure_timestamp"]
                                                  .replace("Z", "+00:00"))
                           .astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M"))
                          for p in piernas)
        except (KeyError, TypeError, ValueError):
            continue
        tarifas = []
        for b in ruta.get("bundles") or []:
            precio = b.get("price")
            if isinstance(precio, (int, float)) and not isinstance(precio, bool) and precio >= 0:
                nombre = familias.get(b.get("product_family_id")) or b.get("product_family_id")
                tarifas.append({"nombre": nombre if isinstance(nombre, str) else None,
                                "precio": round(float(precio), 2)})
        tarifas.sort(key=lambda x: x["precio"])
        disp = ruta.get("bundle_availability")
        tipos = [p.get("service_type") for p in piernas]
        nombres = [t.get("name") if isinstance(t, dict) else None for t in tipos]
        out[clave] = {"disponible": disp.get("availability") if isinstance(disp, dict) else None,
                      "tipo": " + ".join(nombres) if all(isinstance(n, str) for n in nombres) else None,
                      "tarifas": tarifas}
    return out


# ------------------------------------------------------------------ trenes (fachada)

_PACE_LOCK = threading.Lock()
_ULTIMA_BUSQUEDA = [0.0]


def trenes(de: str, a: str, dia: date) -> list[dict]:
    """Trenes con tarifa entre dos ciudades en una fecha. Caché 6 h, 1 búsqueda/s.

    `de`/`a` son nombres de ciudad o estación; se resuelven al grupo «(Todas)»
    cuando existe. Antes del corte vende la tienda legacy (todos los trenes con
    tarifa); desde el corte, la API nueva.
    """
    o, d = estacion(de), estacion(a)
    if not o or not d:
        raise ViajeError("no encuentro la estación de %s o de %s" % (de, a))
    guardado = cache_lookup("renfe", (o["code"], d["code"], dia.isoformat()))
    if guardado is not None:
        return [_tren_desde_cache(t) for t in guardado]
    with _PACE_LOCK:  # como renfe-cli: como mucho una búsqueda por segundo
        espera = 1.0 - (time.time() - _ULTIMA_BUSQUEDA[0])
        if espera > 0:
            time.sleep(espera)
        _ULTIMA_BUSQUEDA[0] = time.time()
    ultimo = None
    for intento in (1, 2):
        try:
            if dia < NSV_PRIMER_DIA:
                crudos = _legacy_busca(o, d, dia)
            else:
                crudos = _nuevo_busca(o, d, dia)
            break
        except RenfeTransitorio as e:
            ultimo = e
            if intento == 1:
                time.sleep(1)
    else:
        raise ultimo
    url = url_renfe(o, d, dia)
    out = []
    for t in crudos:
        out.append({"de": de, "a": a, "servicio": t["servicio"], "tipo": t["tipo"],
                    "salida": _iso(t["salida"]), "llegada": _iso(t["llegada"]),
                    "min": t["min"], "cambios": t["cambios"],
                    "disponible": t["disponible"], "precio": t["precio"], "url": url})
    cache_store("renfe", (o["code"], d["code"], dia.isoformat()), out)
    return out


def _tren_desde_cache(t: dict) -> dict:
    return dict(t)


# ------------------------------------------------------------------ combinación (tripes, MIT)

def _espera_ok(vuelo: dict, tren: dict, info: dict, margen: int) -> bool:
    hueco = (_dt(tren["salida"]) - _dt(vuelo["llegada"])).total_seconds() / 60
    return margen + info["traslado_min"] <= hueco <= MAX_ESPERA_REV


def combina_forward(iatas_directos: set, cand: dict, ground_fwd: dict,
                    vuelos: list, margen: int) -> list:
    """Tren hasta la ciudad del vuelo y vuelo al destino (o vuelo directo)."""
    ops = []
    for v in vuelos:
        if v["de"] in iatas_directos:
            ops.append({"total": v["precio"], "patron": "directo", "tren": None,
                        "traslado": None, "vuelo": v, "tren2": None, "traslado2": None,
                        "espera": None, "espera2": None})
            continue
        info = cand.get(v["de"])
        if not info:
            continue
        validos = [t for t in ground_fwd.get(info["tren"], [])
                   if t["precio"] is not None and t["disponible"] is not False
                   and (_dt(v["salida"]) - _dt(t["llegada"])).total_seconds() / 60
                   >= margen + info["traslado_min"]]
        if not validos:
            continue
        barato = min(validos, key=lambda t: t["precio"] if t["precio"] is not None else 1e9)
        if barato["precio"] is None:
            continue
        ops.append({"total": round(barato["precio"] + v["precio"] + info["traslado_eur"], 2),
                    "patron": "tren_vuelo", "tren": barato,
                    "traslado": {"min": info["traslado_min"], "eur": info["traslado_eur"],
                                 "aeropuerto": info["iata"]},
                    "vuelo": v, "tren2": None, "traslado2": None,
                    "espera": int((_dt(v["salida"]) - _dt(barato["llegada"])).total_seconds() // 60),
                    "espera2": None})
    return ops


def combina_reverse(cand: dict, ground_rev: dict, vuelos: list, margen: int) -> list:
    """Vuelo a una ciudad con tren y tren al destino final (se tolera la noche)."""
    ops = []
    for v in vuelos:
        info = cand.get(v["a"])
        if not info:
            continue
        validos = [t for t in ground_rev.get(info["tren"], [])
                   if t["precio"] is not None and t["disponible"] is not False
                   and _espera_ok(v, t, info, margen)]
        if not validos:
            continue
        barato = min(validos, key=lambda t: t["precio"])
        ops.append({"total": round(v["precio"] + info["traslado_eur"] + barato["precio"], 2),
                    "patron": "vuelo_tren", "tren": None, "traslado": None, "vuelo": v,
                    "tren2": barato,
                    "traslado2": {"min": info["traslado_min"], "eur": info["traslado_eur"],
                                  "aeropuerto": info["iata"]},
                    "espera": None,
                    "espera2": int((_dt(barato["salida"]) - _dt(v["llegada"])).total_seconds() // 60)})
    return ops


def combina_triple(cand_ida: dict, cand_vuelta: dict, ground_fwd: dict, ground_rev: dict,
                   vuelos: list, margen: int) -> list:
    """Tren al aeropuerto de salida, vuelo, y tren del de llegada al destino."""
    ops = []
    for v in vuelos:
        io, ii = cand_ida.get(v["de"]), cand_vuelta.get(v["a"])
        if not io or not ii:
            continue
        salida = [t for t in ground_fwd.get(io["tren"], [])
                  if t["precio"] is not None and t["disponible"] is not False
                  and (_dt(v["salida"]) - _dt(t["llegada"])).total_seconds() / 60
                  >= margen + io["traslado_min"]]
        llegada = [t for t in ground_rev.get(ii["tren"], [])
                   if t["precio"] is not None and t["disponible"] is not False
                   and _espera_ok(v, t, ii, margen)]
        if not salida or not llegada:
            continue
        t1, t2 = min(salida, key=lambda t: t["precio"]), min(llegada, key=lambda t: t["precio"])
        ops.append({"total": round(t1["precio"] + io["traslado_eur"] + v["precio"]
                                   + ii["traslado_eur"] + t2["precio"], 2),
                    "patron": "tren_vuelo_tren", "tren": t1,
                    "traslado": {"min": io["traslado_min"], "eur": io["traslado_eur"],
                                 "aeropuerto": io["iata"]},
                    "vuelo": v, "tren2": t2,
                    "traslado2": {"min": ii["traslado_min"], "eur": ii["traslado_eur"],
                                  "aeropuerto": ii["iata"]},
                    "espera": int((_dt(v["salida"]) - _dt(t1["llegada"])).total_seconds() // 60),
                    "espera2": int((_dt(t2["salida"]) - _dt(v["llegada"])).total_seconds() // 60)})
    return ops


def llega_el_dia(op: dict, dia: date) -> bool:
    piernas = [p for p in (op["tren"], op["vuelo"], op["tren2"]) if p]
    return max(_dt(p["llegada"]) for p in piernas).date() == dia


# ------------------------------------------------------------------ búsqueda

def busca(origen: str, destino: str, fecha: str | None = None, tope: int = 5,
          margen: int = MARGEN_MIN, coords_o=None, coords_d=None,
          presupuesto_s: float = 55.0) -> dict:
    """Las N formas más baratas de ir de origen a destino en una fecha.

    Devuelve {opciones, avisos, meta} o {error}. Los precios son tarifa básica de
    adulto sin descuentos, del momento de la búsqueda (caché 6 h). Los billetes
    de patrones combinados son SEPARADOS: self-transfer, se declara.
    """
    t0 = time.time()
    hoy = datetime.now(MADRID).date()
    if fecha:
        try:
            dia = date.fromisoformat(fecha)
        except ValueError:
            return {"error": "fecha inválida «%s»: se espera YYYY-MM-DD" % fecha}
        if dia < hoy:
            return {"error": "el %s ya pasó; dime una fecha de hoy en adelante" % dia.isoformat()}
    else:
        dia = hoy + timedelta(days=1)
    o = resolver(origen, *(coords_o or (None, None)))
    d = resolver(destino, *(coords_d or (None, None)))
    if not o:
        return {"error": "no encuentro «%s» como ciudad con aeropuerto o estación" % origen}
    if not d:
        return {"error": "no encuentro «%s» como ciudad con aeropuerto o estación" % destino}
    if o["nombre"] == d["nombre"] and o["aeropuertos"] == d["aeropuertos"]:
        return {"error": "el origen y el destino son el mismo sitio"}
    avisos, fallos = [], []
    aps = {a["iata"]: a for a in aeropuertos()}
    excluidos = set(o["aeropuertos"]) | set(d["aeropuertos"])
    # candidatos con tren: para salir volando desde otra ciudad o llegar a ella
    cand_ida = {a["iata"]: a for a in aps.values()
                if a["tren"] and a["iata"] not in excluidos} if o["estacion"] else {}
    cand_vuelta = {a["iata"]: a for a in aps.values()
                   if a["tren"] and a["iata"] not in excluidos} if d["estacion"] else {}
    # --- fase aérea: una petición farfnd por aeropuerto de salida (unión de A, B y C)
    origenes_a = list(o["aeropuertos"]) + list(cand_ida)
    origenes_a = list(dict.fromkeys(origenes_a))
    if not origenes_a:
        return {"error": "%s no tiene aeropuerto ni estación: no hay forma de salir de ahí" % o["nombre"]}
    por_origen, fallos_aire = {}, []

    def _uno(iata):
        try:
            por_origen[iata] = _ryanair_origen(iata, dia.isoformat())
        except ViajeError as e:
            fallos_aire.append(str(e))

    with ThreadPoolExecutor(max_workers=6) as pool:
        # tren directo en paralelo con el aire (si los dos extremos tienen tren)
        futuro_tren = (pool.submit(_tren_directo, o, d, dia, fallos)
                       if o["estacion"] and d["estacion"] else None)
        list(pool.map(_uno, origenes_a))
    if not por_origen and not (futuro_tren and futuro_tren.result()):
        return {"error": "Ryanair no respondió para ningún aeropuerto (%s). Sin ese dato no "
                         "hay precios de vuelo; prueba más tarde." % (fallos_aire[0] if fallos_aire else "—"),
                "proveedor": True}
    if fallos_aire:
        avisos.append("Ryanair falló en %d aeropuertos de salida; la búsqueda sigue con los demás."
                      % len(fallos_aire))

    def vuelos_de(origenes, destinos):
        wanted = set(destinos)
        out = [v for iata in dict.fromkeys(origenes) for v in por_origen.get(iata, [])
               if v["a"] in wanted]
        out.sort(key=lambda v: v["precio"])
        return out

    vuelos_a = vuelos_de(origenes_a, d["aeropuertos"])           # directos y tren→vuelo
    vuelos_b = vuelos_de(o["aeropuertos"], list(cand_vuelta))    # vuelo→tren
    vuelos_c = vuelos_de(list(cand_ida), list(cand_vuelta))      # tren→vuelo→tren

    tren_directo = futuro_tren.result() if futuro_tren else None
    solo_tren = []
    if tren_directo:
        con_precio = [t for t in tren_directo if t["precio"] is not None and t["disponible"] is not False]
        if con_precio:
            barato = min(con_precio, key=lambda t: t["precio"])
            solo_tren = [{"total": barato["precio"], "patron": "solo_tren", "tren": barato,
                          "traslado": None, "vuelo": None, "tren2": None, "traslado2": None,
                          "espera": None, "espera2": None}]

    ground_fwd, ground_rev, buscados = {}, {}, set()

    def combinar():
        ops = (combina_forward(set(o["aeropuertos"]), cand_ida, ground_fwd, vuelos_a, margen)
               + combina_reverse(cand_vuelta, ground_rev, vuelos_b, margen)
               + combina_triple(cand_ida, cand_vuelta, ground_fwd, ground_rev, vuelos_c, margen)
               + solo_tren)
        ops.sort(key=lambda x: (x["total"], x["espera"] or 0, x["espera2"] or 0))
        return ops

    def trabajos():
        """Suelo de precio por ciudad candidata: vuelo más barato + traslado.

        Ningún tren baja de 0 €: si el suelo ya no entra en el top, no se pide
        su tren (la poda de tripes).
        """
        jobs = []
        for iata, info in cand_ida.items():
            if ("ida", info["tren"]) in buscados:
                continue
            precios = [v["precio"] for v in vuelos_a + vuelos_c if v["de"] == iata]
            if precios:
                jobs.append((min(precios) + info["traslado_eur"], "ida", info))
        for iata, info in cand_vuelta.items():
            if ("vuelta", info["tren"]) in buscados:
                continue
            precios = [v["precio"] for v in vuelos_b + vuelos_c if v["a"] == iata]
            if precios:
                jobs.append((min(precios) + info["traslado_eur"], "vuelta", info))
        jobs.sort(key=lambda j: j[0])
        return jobs

    def traer(lado, info):
        buscados.add((lado, info["tren"]))
        try:
            if lado == "ida":
                legs = trenes(o["ciudad"], info["tren"], dia)
                if legs:
                    ground_fwd[info["tren"]] = legs
            else:
                legs = [t for t in trenes(info["tren"], d["ciudad"], dia)
                        if _dt(t["llegada"]).date() == dia]
                if legs:
                    ground_rev[info["tren"]] = legs
        except ViajeError as e:
            fallos.append("%s→%s: %s" % (o["ciudad"] if lado == "ida" else info["tren"],
                                         info["tren"] if lado == "ida" else d["ciudad"], str(e)[:100]))

    opciones = combinar()
    jobs = trabajos()
    i = 0
    while i < len(jobs):
        if time.time() - t0 > presupuesto_s:
            avisos.append("búsqueda parcial: se agotó el presupuesto de %.0f s; "
                          "repite la pregunta para completar la caché." % presupuesto_s)
            break
        if len(fallos) >= 3 and not ground_fwd and not ground_rev:
            avisos.append("Búsqueda parcial. Se interrumpen las consultas a Renfe tras tres fallos.")
            break
        suelo = jobs[i][0]
        if len(opciones) >= tope and suelo >= opciones[tope - 1]["total"]:
            break  # ningún tren restante puede mejorar el top
        for _, lado, info in jobs[i:i + 3]:
            traer(lado, info)
        opciones = combinar()
        jobs = trabajos()
        i = 0  # los suelos cambian al entrar trenes: se reordena y se vuelve a podar
    # llegada el mismo día; si no hay nada, se permite el día siguiente y se dice
    mismo_dia = [x for x in opciones if llega_el_dia(x, dia)]
    if mismo_dia:
        opciones = mismo_dia
    elif opciones:
        avisos.append("ninguna opción llega el %s; las que ves llegan al día siguiente." % dia.isoformat())
    if fallos:
        avisos.append("Renfe falló en %d búsquedas de tren; puede haber opciones más baratas "
                      "sin explorar." % len(fallos))
    if not opciones:
        directos = [v for iata in o["aeropuertos"] for v in por_origen.get(iata, [])
                    if v["a"] in d["aeropuertos"]]
        alternativas = bool(vuelos_a or vuelos_b or vuelos_c)
        if not directos and not fallos_aire:
            msg = "Ryanair no vuela directo de %s a %s esa fecha" % (o["nombre"], d["nombre"])
            if not alternativas:
                msg += ", ni con aeropuertos alternativos y tren"
            msg += (". Vueling sí suele cubrir rutas que Ryanair no, pero no está integrada: "
                    "su web exige huella de navegador.")
            avisos.append(msg)
        if alternativas and not fallos:
            avisos.append("con aeropuertos alternativos hay vuelo, pero ningún tren encaja con el "
                          "colchón de %d min o llega al día siguiente." % margen)
    meta = {"fecha": dia.isoformat(), "origen": o, "destino": d,
            "aeropuertos_salida": origenes_a, "vuelos_vistos": sum(len(v) for v in por_origen.values()),
            "trenes_buscados": len(buscados), "fallos_renfe": fallos, "fallos_ryanair": fallos_aire,
            "t_s": round(time.time() - t0, 1), "margen_min": margen}
    return {"opciones": opciones[:tope], "avisos": avisos, "meta": meta}


def _tren_directo(o: dict, d: dict, dia: date, fallos: list):
    try:
        return [t for t in trenes(o["ciudad"], d["ciudad"], dia)
                if _dt(t["llegada"]).date() == dia]
    except ViajeError as e:
        fallos.append("%s→%s: %s" % (o["ciudad"], d["ciudad"], str(e)[:100]))
        return None


# ------------------------------------------------------------------ presentación (chat y MCP)

def _arco(p1, p2, n=24):
    """Arco orientativo entre dos puntos (el vuelo no va en recta, pero se declara)."""
    la1, lo1 = p1
    la2, lo2 = p2
    mx, my = (la1 + la2) / 2, (lo1 + lo2) / 2
    dx, dy = lo2 - lo1, la2 - la1
    largo = (dx * dx + dy * dy) ** 0.5 or 1e-9
    cx, cy = mx - dy / largo * largo * 0.18, my + dx / largo * largo * 0.18
    pts = []
    for k in range(n + 1):
        t = k / n
        la = (1 - t) ** 2 * la1 + 2 * (1 - t) * t * cy + t ** 2 * la2
        lo = (1 - t) ** 2 * lo1 + 2 * (1 - t) * t * cx + t ** 2 * lo2
        pts.append([round(lo, 5), round(la, 5)])
    return pts


def _coord(info: dict, iata: str | None = None):
    aps = {a["iata"]: a for a in aeropuertos()}
    if iata and iata in aps:
        return [aps[iata]["lon"], aps[iata]["lat"]]
    if info.get("lat") is not None:
        return [info["lon"], info["lat"]]
    return None


def presenta(r: dict, o_txt: str, d_txt: str) -> dict:
    """Opciones → texto + acciones de visor, para el chat y para el MCP.

    La geometría es ORIENTATIVA (recta el tren, arco el vuelo): el dato bueno
    son las horas, los precios y los enlaces, no el trazado.
    """
    meta = r.get("meta") or {}
    o, d = meta.get("origen") or {}, meta.get("destino") or {}
    dia = meta.get("fecha") or ""
    try:
        fecha_txt = date.fromisoformat(dia).strftime("%d %b").lstrip("0")
    except ValueError:
        fecha_txt = dia
    opciones = r.get("opciones") or []
    if not opciones:
        texto = "No hay viaje barato de %s a %s para el %s. " % (o.get("nombre") or o_txt,
                                                                 d.get("nombre") or d_txt, fecha_txt)
        texto += " ".join(r.get("avisos") or [])
        return {"verbo": "ruta", "texto": texto.strip(), "acciones": [],
                "dato": {"viaje_barato": True, "opciones": [], "avisos": r.get("avisos") or []}}
    acciones, partes = [], []
    for i, op in enumerate(opciones):
        tramos, lineas, enlaces = [], [], []
        c0 = _coord(o)
        if op["tren"]:
            t = op["tren"]
            info_ap = op["traslado"]["aeropuerto"] if op["traslado"] else None
            # el tren acaba en el aeropuerto si hay vuelo después; si no, en el destino
            c1 = _coord(o, info_ap) if info_ap else (_coord(d) if not op["vuelo"] else _coord(o))
            nombre = "%s %s" % (t["tipo"] or "Tren", t["servicio"])
            tramos.append({"linea": nombre, "de": t["de"], "a": t["a"],
                           "salida": _hhmm(_dt(t["salida"])), "llega": _hhmm(_dt(t["llegada"])),
                           "espera": 0, "color": COLOR_LINEA[0],
                           "geom": [c0, c1] if c0 and c1 else [], "avion": False,
                           "precio_eur": t["precio"]})
            lineas.append(nombre)
            enlaces.append({"titulo": "Renfe (%s)" % _eur(t["precio"]), "url": t["url"]})
            if op["traslado"]:
                lineas.append("traslado a %s (%d min · ~%s)" %
                              (info_ap, op["traslado"]["min"], _eur(op["traslado"]["eur"])))
        if op["vuelo"]:
            v = op["vuelo"]
            p1, p2 = _coord(o, v["de"]), _coord(d, v["a"])
            nombre = "Vuelo %s %s→%s" % (v["vuelo"], v["de"], v["a"])
            tramos.append({"linea": nombre, "de": v["de"], "a": v["a"],
                           "salida": _hhmm(_dt(v["salida"])), "llega": _hhmm(_dt(v["llegada"])),
                           "espera": op["espera"] or 0, "color": COLOR_LINEA[1],
                           "geom": _arco((p1[1], p1[0]), (p2[1], p2[0])) if p1 and p2 else [],
                           "avion": True, "precio_eur": v["precio"]})
            lineas.append(nombre)
            enlaces.append({"titulo": "Ryanair (%s)" % _eur(v["precio"]), "url": v["url"]})
            if op["traslado2"]:
                lineas.append("traslado desde %s (%d min · ~%s)" %
                              (op["traslado2"]["aeropuerto"], op["traslado2"]["min"],
                               _eur(op["traslado2"]["eur"])))
        if op["tren2"]:
            t = op["tren2"]
            c1 = _coord(d, op["traslado2"]["aeropuerto"] if op["traslado2"] else None)
            c2 = _coord(d)
            nombre = "%s %s" % (t["tipo"] or "Tren", t["servicio"])
            tramos.append({"linea": nombre, "de": t["de"], "a": t["a"],
                           "salida": _hhmm(_dt(t["salida"])), "llega": _hhmm(_dt(t["llegada"])),
                           "espera": op["espera2"] or 0, "color": COLOR_LINEA[2],
                           "geom": [c1, c2] if c1 and c2 else [], "avion": False,
                           "precio_eur": t["precio"]})
            lineas.append(nombre)
            enlaces.append({"titulo": "Renfe (%s)" % _eur(t["precio"]), "url": t["url"]})
        piernas = [p for p in (op["tren"], op["vuelo"], op["tren2"]) if p]
        sale, llega = _dt(piernas[0]["salida"]), _dt(piernas[-1]["llegada"])
        minutos = int((llega - sale).total_seconds() // 60)
        geom = [c for t in tramos for c in t["geom"]]
        acciones.append({
            "tipo": "ruta_tp", "modo": "tp",
            "titulo": "%s → %s desde %s" % (o.get("nombre") or o_txt, d.get("nombre") or d_txt,
                                            _eur(op["total"])),
            "lineas": lineas, "tramos": tramos, "geom": geom,
            "color": COLOR_LINEA[i % len(COLOR_LINEA)],
            "origen": {**(o or {}), "nombre": o.get("nombre") or o_txt, "letra": "A"},
            "destino": {**(d or {}), "nombre": d.get("nombre") or d_txt, "letra": "B"},
            "salida": _hhmm(sale), "llega": _hhmm(llega), "min": minutos, "km": 0,
            "precio_eur": op["total"], "enlaces": enlaces,
            "fuente": "Precios de ahora: Ryanair (farfnd) + Renfe (tarifa básica). Trazado orientativo.",
            "principal": i == 0,
        })
        if i < 3:
            detalle = " + ".join(lineas)
            partes.append("%s: %s → %s (%s) con %s" %
                          ("la más barata" if i == 0 else "otra", _hhmm(sale), _hhmm(llega),
                           _eur(op["total"]), detalle))
    texto = "%s → %s (%s). " % (o.get("nombre") or o_txt, d.get("nombre") or d_txt, fecha_txt)
    texto += ". ".join(partes) + ". "
    if any(op["patron"] not in ("directo", "solo_tren") for op in opciones[:3]):
        texto += ("Son billetes SEPARADOS (self-transfer): si el tren se retrasa y pierdes el "
                  "vuelo, la aerolínea no responde. ")
    texto += ("Precios de tarifa básica de adulto del momento (caché 6 h); el traslado "
              "estación⇄aeropuerto es estimación de tiempo y coste. Compra en los enlaces. ")
    texto += " ".join(r.get("avisos") or [])
    return {"verbo": "ruta", "texto": texto.strip(), "acciones": acciones,
            "dato": {"viaje_barato": True, "fecha": dia,
                     "opciones": [{"patron": op["patron"], "total_eur": op["total"],
                                   "salida": _hhmm(_dt([p for p in (op["tren"], op["vuelo"], op["tren2"]) if p][0]["salida"])),
                                   "llega": _hhmm(_dt([p for p in (op["tren"], op["vuelo"], op["tren2"]) if p][-1]["llegada"]))}
                                  for op in opciones],
                     "avisos": r.get("avisos") or [], "meta": {k: v for k, v in meta.items()
                                                               if k not in ("origen", "destino")}}}


# ------------------------------------------------------------------ CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description="Viaje más barato tren+vuelo con precios reales")
    ap.add_argument("origen")
    ap.add_argument("destino")
    ap.add_argument("fecha", nargs="?", default=None, help="YYYY-MM-DD (por defecto, mañana)")
    ap.add_argument("--tope", type=int, default=5)
    ap.add_argument("--margen", type=int, default=MARGEN_MIN)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    r = busca(a.origen, a.destino, a.fecha, tope=a.tope, margen=a.margen)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2, default=str))
        return 1 if r.get("error") else 0
    if r.get("error"):
        print("ERROR:", r["error"])
        return 1
    m = r["meta"]
    print("%s → %s · %s · %.1f s · %d aeropuertos de salida · %d búsquedas de tren"
          % (m["origen"]["nombre"], m["destino"]["nombre"], m["fecha"], m["t_s"],
             len(m["aeropuertos_salida"]), m["trenes_buscados"]))
    for i, op in enumerate(r["opciones"], 1):
        print("\n%d) %s · %s · %s" % (i, _eur(op["total"]), op["patron"],
                                      "self-transfer" if op["patron"] not in ("directo", "solo_tren") else "un billete"))
        for p in (op["tren"], op["vuelo"], op["tren2"]):
            if not p:
                continue
            if "vuelo" in p:
                print("   ✈ %s %s→%s %s→%s %s" % (p["vuelo"], p["de"], p["a"],
                                                  _hhmm(_dt(p["salida"])), _hhmm(_dt(p["llegada"])), _eur(p["precio"])))
            else:
                print("   🚆 %s %s %s→%s %s→%s %s%s" % (p["tipo"] or "Tren", p["servicio"], p["de"], p["a"],
                                                       _hhmm(_dt(p["salida"])), _hhmm(_dt(p["llegada"])),
                                                       _eur(p["precio"]) if p["precio"] is not None else "sin tarifa",
                                                       "" if p["disponible"] is not False else " (NO disponible)"))
        for tr in (op["traslado"], op["traslado2"]):
            if tr:
                print("   🚕 estación⇄%s: %d min · ~%s" % (tr["aeropuerto"], tr["min"], _eur(tr["eur"])))
        for p in (op["tren"], op["vuelo"], op["tren2"]):
            if p:
                print("   🔗", p["url"])
    for av in r["avisos"]:
        print("\nAVISO:", av)
    return 0


if __name__ == "__main__":
    sys.exit(main())