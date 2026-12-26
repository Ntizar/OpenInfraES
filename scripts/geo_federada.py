"""Consultas territoriales de solo lectura. Ninguna URL procede del usuario."""
import contextvars
import json
import math
import re
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import BoundedSemaphore, Lock
from urllib.parse import urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from xml.etree import ElementTree as ET

from pathlib import Path
from functools import lru_cache
from scripts.mapas_espana import mapas, normalizar

SIGPAC = "https://sigpac-hubcloud.es/ogcapi"
IGN = "https://api-features.ign.es"
MDT = "https://servicios.idee.es/wcs-inspire/mdt"
CATASTRO = "https://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx"
COLECCIONES = {
    "sigpac-recintos": (SIGPAC, "recintos"),
    "sigpac-cultivo-declarado": (SIGPAC, "cultivo_declarado"),
    **{"sigpac-paisaje-" + k: (SIGPAC, "elementos_paisaje_" + k) for k in ("area", "linea", "punto")},
    "nucleos": (IGN, "nuc"), "toponimos-ign": (IGN, "namedplace"),
}
MAX_BYTES = 3_000_000
CACHE = OrderedDict()
LOCK = Lock()
TURNOS = BoundedSemaphore(2)


class SinRedireccion(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def leer(url):
    with LOCK:
        entrada = CACHE.get(url)
        if entrada and time.monotonic() - entrada[0] < 900:
            CACHE.move_to_end(url)
            return entrada[1:]
    req = Request(url, headers={"User-Agent": "OpenInfraES/1.0"})
    with build_opener(SinRedireccion).open(req, timeout=7) as r:
        raw = r.read(MAX_BYTES + 1)
    if not raw or len(raw) > MAX_BYTES or raw.lstrip().lower().startswith((b"<html", b"<!doctype html")):
        raise ValueError("Respuesta vacía, HTML o demasiado grande")
    fecha = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with LOCK:
        CACHE[url] = (time.monotonic(), raw, fecha)
        while len(CACHE) > 64 or sum(len(x[1]) for x in CACHE.values()) > 16_000_000:
            CACHE.popitem(last=False)
    return raw, fecha


@lru_cache(maxsize=1)
def vectores_idee():
    html = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
    bloque = html.partition("const IDEE_VECTORES = ")[2]
    filas = json.JSONDecoder().raw_decode(bloque)[0] if bloque else []
    salida = {}
    for _, _, cid, titulo, _, *extra in filas:
        origen = extra[0] if extra else "idee"
        base = {"ign": IGN, "idee": "https://api-features.idee.es"}[origen]
        salida[origen + "-" + cid] = (titulo, base, "OGC API Features", cid)
    return salida


def catalogo():
    """El mismo ID del visor identifica la capa al dibujarla."""
    d = {}
    for cid, (titulo, url, capa) in mapas().items():
        if not url or urlsplit(url).scheme != "https":
            continue
        if capa:
            d[cid] = (titulo, url, "WMS", capa)
        elif "/Hermes/" in url and "/MapServer/" in url:
            d[cid] = (titulo, url, "ArcGIS", None)
    for cid, (url, capa) in COLECCIONES.items():
        titulo = d[cid][0] if cid in d else cid.replace("-", " ")
        d[cid] = (titulo, url, "OGC API Features", capa)
    d.update(vectores_idee())
    d["aemet-zonas"] = ("Avisos activos en el punto", "https://www.aemet.es/es/eltiempo/prediccion/avisos", "Meteoalerta", None)
    d["mdt"] = ("Elevación y pendiente local IGN", MDT, "WCS", "Elevacion4258_5")
    d["catastro-parcelas"] = ("Parcelas catastrales", CATASTRO, "WFS", "cp:CadastralParcel")
    return d


def xml(raw):
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("XML no admitido")
    return ET.fromstring(raw)


def descubrir(url, protocolo):
    if protocolo == "OGC API Features":
        raw, fecha = leer(url + "/collections?f=json")
        filas = [(c["id"], c.get("title")) for c in json.loads(raw)["collections"]]
    elif protocolo == "ArcGIS":
        raw, fecha = leer(url + "?f=json")
        d = json.loads(raw)
        filas = [(str(d["id"]), d["name"])]
    else:
        raw, fecha = leer(url + "?" + urlencode(dict(service=protocolo, request="GetCapabilities")))
        raiz = xml(raw)
        filas = []
        for e in raiz.iter():
            if e.tag.split("}")[-1] in ("Layer", "FeatureType", "CoverageSummary", "CoverageOfferingBrief"):
                campos = {c.tag.split("}")[-1].lower(): c.text for c in e}
                nombre = campos.get("name") or campos.get("coverageid") or campos.get("identifier")
                if nombre:
                    filas.append((nombre, campos.get("title") or campos.get("label")))
    if not filas:
        raise ValueError("Sin catálogo legible")
    return filas, fecha


def perfil(lat, lon, fin):
    """Perfil recto del MDT. Una sola malla limitada a unos 1,5 km de longitud."""
    a, b = fin
    paso = .00005
    x, y = round((b - lon) / paso), round((a - lat) / paso)
    metros = math.hypot((b - lon) * math.cos(math.radians(lat)), a - lat) * 111320
    if not 10 <= metros <= 1500:
        raise ValueError("Distancia de perfil fuera de rango")
    ancho, alto = abs(x) + 5, abs(y) + 5
    col, fila = 2 - min(x, 0), 2 + max(y, 0)
    oeste, norte = lon - (col + .5) * paso, lat + (fila + .5) * paso
    caja = (oeste, norte - alto * paso, oeste + ancho * paso, norte)
    raw, fecha = leer(url_mdt(caja, ancho, alto))
    matriz = [list(map(float, l.split())) for l in raw.decode("ascii").splitlines()
              if len(l.split()) == ancho]
    if len(matriz) != alto:
        raise ValueError("Malla incompleta")
    n = min(40, max(abs(x), abs(y)))
    puntos = []
    for i in range(n + 1):
        z = matriz[fila - round(y * i / n)][col + round(x * i / n)]
        if not -100 < z < 4000:
            raise ValueError("Perfil con huecos")
        puntos.append([round(i * metros / n, 1), z])
    return dict(perfil_distancia_cota_m=puntos, consulta=fecha, ambito="segmento recto del MDT")


def url_mdt(caja, ancho, alto):
    bbox = ",".join(str(round(x, 8)) for x in caja)
    return MDT + "?" + urlencode(dict(SERVICE="WCS", VERSION="1.0.0", REQUEST="GetCoverage",
                         COVERAGE="Elevacion4258_5", CRS="EPSG:4258", BBOX=bbox,
                         WIDTH=ancho, HEIGHT=alto, FORMAT="ArcGrid"))


def terreno(raw, lat):
    lineas = raw.decode("ascii").splitlines()
    matriz = [list(map(float, l.split())) for l in lineas if len(l.split()) == 5]
    if len(matriz) != 5 or any(not -100 < z < 4000 for fila in matriz for z in fila):
        raise ValueError("MDT incompleto")
    # Cinco celdas cuadradas en grados. Distancias este-oeste corregidas por latitud.
    paso = .00005 * 111320
    gx = (matriz[2][3] - matriz[2][1]) / (2 * paso * math.cos(math.radians(lat)))
    gy = (matriz[1][2] - matriz[3][2]) / (2 * paso)
    return {"elevacion_m": matriz[2][2], "pendiente_local_estimada_pct": round(100 * math.hypot(gx, gy), 1)}


def contiene(geom, lat, lon):
    """Prueba sobre los polígonos devueltos en CRS84, incluidos sus huecos."""
    from scripts.mcp_openinfra import punto_en_poligono
    tipo = (geom or {}).get("type")
    if tipo not in ("Polygon", "MultiPolygon"):
        return None
    coords = geom["coordinates"]
    poligonos = [coords] if tipo == "Polygon" else coords

    def dentro(anillo):
        return punto_en_poligono(lat, lon, [xy[:2] for xy in anillo])

    return any(p and dentro(p[0]) and not any(dentro(a) for a in p[1:]) for p in poligonos)


def avisos(fila, lat, lon, limite, offset):
    from scripts.mcp_openinfra import cargar_json, FaltaFichero
    ahora = datetime.now(timezone.utc)
    try:
        fecha = cargar_json("aemet_zonas_recibo.json")["descargado"]
        zonas = cargar_json("aemet_zonas.geojson")
    except FaltaFichero:
        return dict(fila, error="No se dispone de las zonas de Meteoalerta")
    instante = datetime.fromisoformat(fecha)
    if instante.tzinfo is None:
        instante = instante.replace(tzinfo=timezone.utc)
    fila.update(fecha_dato=fecha, ambito="punto")
    if not 0 <= (ahora - instante).total_seconds() <= 3600:
        return dict(fila, error="Datos de avisos sin actualizar en la última hora")
    alertas = []
    for f in zonas["features"]:
        if contiene(f["geometry"], lat, lon):
            p = f["properties"]
            for a in p["avisos"]:
                if datetime.fromisoformat(a["desde"]) <= ahora < datetime.fromisoformat(a["hasta"]):
                    alertas.append(dict(zona=p["zona"], fenomeno=a["fenomeno"], nivel=a["nivel_txt"],
                                        desde=a["desde"], hasta=a["hasta"]))
    if offset + limite < len(alertas):
        fila["siguiente"] = offset + limite
    return dict(fila, resultados=alertas[offset:offset+limite], coincidencias=len(alertas))


def consulta(cid, servicio, lat, lon, radio, limite, offset, detalle, filtro, fin):
    titulo, base, proto, capa = servicio
    fila = dict(id=cid, titulo=titulo, protocolo=proto, fuente=base)
    try:
        if proto == "Meteoalerta":
            if detalle:
                return dict(fila, capas=[("aemet-zonas", titulo)], coincidencias=1)
            return avisos(fila, lat, lon, limite, offset)
        if detalle:
            capas, fecha = descubrir(base, proto)
            halladas = [c for c in capas if normalizar(filtro) in normalizar(" ".join(filter(None, c)))]
            return dict(fila, consulta=fecha, coincidencias=len(halladas), capas=halladas[offset:offset+limite],
                        siguiente=offset+limite if offset+limite < len(halladas) else None)
        dy = radio / 111320
        dx = dy / math.cos(math.radians(lat))
        caja = [round(x, 8) for x in (lon-dx, lat-dy, lon+dx, lat+dy)]
        bbox = ",".join(map(str, caja))
        if proto == "WCS":
            if offset:
                raise ValueError("Sin paginación")
            if fin:
                return dict(fila, **perfil(lat, lon, fin))
            url = url_mdt((lon-.000125, lat-.000125, lon+.000125, lat+.000125), 5, 5)
        elif proto == "WFS":
            url = base + "?" + urlencode(dict(service="WFS", version="2.0.0", request="GetFeature",
                      typenames=capa, bbox=bbox+",EPSG:4326", count=limite, startIndex=offset))
        elif proto == "OGC API Features":
            url = base + "/collections/" + capa + "/items?" + urlencode(dict(
                bbox=bbox, limit=limite, offset=offset, f="json"))
        elif proto == "ArcGIS":
            if offset:
                raise ValueError("Sin paginación")
            servicio, numero = base.rsplit("/", 1)
            url = servicio + "/identify?" + urlencode(dict(f="json", geometry=f"{lon},{lat}",
                    geometryType="esriGeometryPoint", sr=4326, layers="all:" + numero, tolerance=8,
                    mapExtent=bbox, imageDisplay="256,256,96", returnGeometry="false"))
        else:
            if offset:
                raise ValueError("Sin paginación")
            formato = "application/geo+json" if "igme.es" in base else "application/json"
            if "/geoserver/" in base:
                formato = "text/plain"
            url = base + "?" + urlencode(dict(service="WMS", version="1.1.1", request="GetFeatureInfo",
                    layers=capa, query_layers=capa, styles="", srs="EPSG:4326", bbox=bbox,
                    width=101, height=101, x=50, y=50, info_format=formato, format="image/png",
                    feature_count=limite))
        raw, fecha = leer(url)
        fila.update(consulta=fecha, ambito="píxel central" if proto in ("WMS", "WCS", "ArcGIS") else caja)
        if proto == "WCS":
            return dict(fila, **terreno(raw, lat))
        total = None
        if proto == "WFS":
            raiz = xml(raw)
            if not raiz.tag.endswith("FeatureCollection"):
                raise ValueError("WFS no disponible")
            total = raiz.get("numberMatched")
            objetos = [{e.tag.split("}")[-1]: e.text for e in p if e.tag.split("}")[-1] in
                        ("nationalCadastralReference", "areaValue", "label")}
                       for p in raiz.findall(".//{*}CadastralParcel")]
            if not objetos and raiz.get("numberReturned") != "0":
                raise ValueError("Respuesta WFS desconocida")
        elif proto == "WMS" and formato == "text/plain":
            texto = raw.decode("utf-8").strip()
            if texto.lower() == "no features were found":
                objetos = []
            elif texto.startswith("Results for FeatureType"):
                objetos = []
                for bloque in re.split(r"(?m)^-{5,}\s*$", texto):
                    atributos = dict(l.split(" = ", 1) for l in bloque.splitlines() if " = " in l)
                    if atributos:
                        objetos.append(atributos)
                if not objetos:
                    raise ValueError("Formato WMS no reconocido")
            else:
                raise ValueError("Servicio WMS no disponible")
        elif proto == "ArcGIS":
            objetos = [f["attributes"] for f in json.loads(raw)["results"]]
        else:
            d = json.loads(raw)
            total = d.get("numberMatched")
            objetos = []
            for f in d["features"]:
                objeto = f["properties"]
                if proto == "OGC API Features":
                    dentro = contiene(f.get("geometry"), lat, lon)
                    if dentro is not None:
                        objeto = {"contiene_punto": dentro, **objeto}
                objetos.append(objeto)
        fila["resultados"] = [{k: v[:200] if isinstance(v, str) else v for k, v in list(o.items())[:30]
                               if isinstance(v, (str, float, int)) or v is None} for o in objetos[:limite]]
        if str(total).isdigit():
            fila["coincidencias"] = int(total)
        if proto in ("WFS", "OGC API Features") and objetos and (offset+len(objetos) < int(total) if str(total).isdigit()
                                           else len(objetos) >= limite):
            fila["siguiente"] = offset + min(len(objetos), limite)
        if proto in ("OGC API Features", "WFS"):
            fila["descarga"] = url
        return fila
    except (OSError, ValueError, TypeError, KeyError, AttributeError, ET.ParseError, OverflowError, IndexError):
        return dict(fila, error="Consulta no disponible. Comprueba cobertura, formato y tamaño del área.")


def consultar(args):
    if set(args) - {"lat", "lon", "fin", "radio_m", "capas", "limite", "offset", "buscar", "descubrir", "dibujar"}:
        raise ValueError("Parámetro no reconocido")
    if any(type(args.get(k, False)) != bool for k in ("descubrir", "dibujar")):
        raise ValueError("Usa valores booleanos")
    d = catalogo()
    limite, offset = args.get("limite", 5), args.get("offset", 0)
    if type(limite) != int or not 1 <= limite <= 20 or type(offset) != int or not 0 <= offset <= 10000:
        raise ValueError("Límite 1–20 y offset 0–10000")
    filtro = args.get("buscar", "")
    if not isinstance(filtro, str) or len(filtro) > 120:
        raise ValueError("Búsqueda inválida")
    ids = args.get("capas", [])
    if not isinstance(ids, list) or len(ids) > 4 or any(not isinstance(i, str) or i not in d for i in ids):
        raise ValueError("Elige hasta cuatro identificadores del catálogo es.geo.federada")
    lat, lon = args.get("lat"), args.get("lon")
    detalle = args.get("descubrir", False)
    fin = args.get("fin")
    if fin is not None and (not isinstance(fin, list) or len(fin) != 2 or detalle or "mdt" not in ids
                            or any(type(v) not in (int, float) for v in fin)
                            or not (27 <= fin[0] <= 44 and -19 <= fin[1] <= 5)):
        raise ValueError("Perfil MDT requiere fin=[latitud, longitud] en España")
    if not ids:
        if detalle:
            raise ValueError("Indica las capas cuyos servicios quieres explorar")
        palabras = [p for p in normalizar(filtro).split() if len(p) > 2]
        filas = [dict(id=k, titulo=t, protocolo=p, fuente=u) for k, (t, u, p, _) in d.items()
                 if not palabras or any(w in normalizar(k+" "+t+" "+u+" "+p) for w in palabras)]
        return dict(catalogo=filas[offset:offset+limite], total=len(filas),
                    siguiente=offset+limite if offset+limite < len(filas) else None)
    radio = args.get("radio_m", 75)
    if not detalle and (any(type(x) not in (int, float) for x in (lat, lon, radio))
                        or not (27 <= lat <= 44 and -19 <= lon <= 5 and 5 <= radio <= 500)):
        raise ValueError("Indica latitud y longitud españolas y radio de 5 a 500 metros")
    if not TURNOS.acquire(False):
        raise ValueError("Servicio ocupado, reintenta en unos segundos")
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            trabajos = [pool.submit(contextvars.copy_context().run, consulta, i, d[i], lat, lon, radio,
                                    limite, offset, detalle, filtro, fin) for i in dict.fromkeys(ids)]
            filas = [t.result() for t in trabajos]
    finally:
        TURNOS.release()
    salida = dict(fuentes=filas, parcial=any("error" in f for f in filas))
    if args.get("dibujar") is True and not detalle:
        salida["acciones"] = [dict(tipo="volar", centro=[lon, lat], zoom=16)]
        salida["acciones"] += [dict(tipo="capa", id=f["id"], visible=True) for f in filas
                               if (f["id"] in mapas() or f["id"] in ("nucleos", "aemet-zonas")) and "error" not in f]
    return salida
