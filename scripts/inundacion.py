"""Consulta orientativa de un píxel SNCZI. Sin almacenamiento de ubicaciones."""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore
from urllib.parse import urlencode
from urllib.request import urlopen

IGN = "https://www.cartociudad.es/geocoder/api/geocoder/"
AVISO = ("Consulta de un punto, no del código postal completo. Sin coincidencia puede "
         "significar zona sin estudiar. Los escenarios no indican calado ni subida actual. Sin alertas.")
TURNOS = BoundedSemaphore(4)


def leer(url):
    with urlopen(url, timeout=8) as r:
        return json.loads(r.read(4_000_000))


def escenario(datos):
    lat, lon, mar, t = datos
    grupo = "costas" if mar else "agua"
    capa = ("zim" if mar else "Zi") + "_laminas_q" + str(t)
    base = f"https://gis.miteco.gob.es/geoserver/{grupo}/{capa}/wms"
    d = .000505
    url = base + "?" + urlencode(dict(
        service="WMS", version="1.1.1", request="GetFeatureInfo", layers=capa,
        query_layers=capa, styles="", srs="EPSG:4326",
        bbox=f"{lon-d},{lat-d},{lon+d},{lat+d}", width=101, height=101,
        x=50, y=50, info_format="application/json", format="image/png"))
    estado = "no disponible"
    try:
        r = leer(url)
        if r.get("type") == "FeatureCollection" and isinstance(r.get("features"), list):
            estado = "coincidencia" if r["features"] else "sin coincidencia"
    except (OSError, ValueError, AttributeError):
        pass
    return dict(origen="Marina" if mar else "Fluvial", retorno=t,
                porcentaje_anual=100/t, estado=estado, fuente=url)


def consultar(args):
    args = dict(args)
    rio = {k: args.pop(k) for k in ("rio_lat","rio_lon","cota") if k in args}
    if rio and not {"rio_lat", "rio_lon"} <= rio.keys():
        raise ValueError("Falta el punto del río")
    cp = args.get("cp")
    if set(args) == {"cp"} and re.fullmatch(r"(?:0[1-9]|[1-4][0-9]|5[0-2])[0-9]{3}", str(cp)):
        url = IGN + "find?id=" + str(cp) + "&type=Codpost"
    elif set(args) == {"lat", "lon"}:
        url = None
    else:
        raise ValueError("Indica lat y lon o un CP de cinco cifras")
    if not TURNOS.acquire(False):
        return {"error": "Servicio ocupado"}
    try:
        if url:
            args = leer(url)
            if str(args.get("postalCode")) != str(cp):
                return {"error": "CP no localizado"}
        lat, lon = float(args["lat"]), float(args["lng" if url else "lon"])
        if not (27 <= lat <= 44 and -19 <= lon <= 5):
            raise ValueError("Coordenadas fuera de ámbito")
        ref = None
        with ThreadPoolExecutor(max_workers=7) as pool:
            escenarios = pool.map(escenario, [(lat, lon, mar, t) for mar in (False, True)
                                               for t in ((100, 500) if mar else (10, 50, 100, 500))])
            if not url:
                try:
                    ref = leer(IGN + f"reverseGeocode?lon={lon}&lat={lat}").get("postalCode")
                except (OSError, ValueError, AttributeError):
                    pass
            extra = {}
            if rio:
                try:
                    extra["subida"] = subida(lat, lon, **rio)
                except (ValueError, OSError, TypeError):
                    extra["subida"] = {"error": "Sin cálculo. Revisa el MDT y el punto del río a menos de 1,5 km."}
            return dict(**extra, lat=lat, lon=lon, cp_referencia=cp, cp_cercano=ref,
                        escenarios=list(escenarios), aviso=AVISO, fuentes="MITECO · SNCZI y CartoCiudad · IGN")
    except (KeyError, TypeError, AttributeError, OSError, json.JSONDecodeError):
        return {"error": "Ubicación no disponible"}
    finally:
        TURNOS.release()


def umbral(malla, inicio, fin):
    """Menor cota que conecta dos celdas por sus lados, sin atravesar huecos."""
    from heapq import heappush, heappop
    alto, ancho = len(malla), len(malla[0])
    pendientes = [(malla[inicio[0]][inicio[1]], inicio)]
    vistos = set()
    while pendientes:
        nivel, celda = heappop(pendientes)
        if celda in vistos:
            continue
        vistos.add(celda)
        y, x = celda
        if not -100 < malla[y][x] < 4000:
            continue
        if celda == fin:
            return nivel
        for a, b in ((y-1,x), (y+1,x), (y,x-1), (y,x+1)):
            if 0 <= a < alto and 0 <= b < ancho and (a,b) not in vistos:
                heappush(pendientes, (max(nivel, malla[a][b]), (a,b)))
    raise ValueError("Sin conexión válida en el MDT")


def subida(lat, lon, rio_lat, rio_lon, cota=None):
    """Lámina horizontal estática. La celda elegida no mide el nivel actual."""
    from math import cos, radians, hypot
    a, b = float(rio_lat), float(rio_lon)
    dx, dy = 5/(111320*cos(radians(lat))), 5/111320
    if not hypot((a-lat)/dy, (b-lon)/dx) <= 300:
        raise ValueError("Elige el cauce a menos de 1,5 km")
    x, y = round((b-lon)/dx), round((a-lat)/dy)
    w, h = abs(x)+101, abs(y)+101
    col, fila = 50-min(x,0), 50+max(y,0)
    oeste, norte = lon-(col+.5)*dx, lat+(fila+.5)*dy
    bbox = f"{oeste},{norte-h*dy},{oeste+w*dx},{norte}"
    url = ("https://servicios.idee.es/wcs-inspire/mdt?SERVICE=WCS&VERSION=1.0.0"
           "&REQUEST=GetCoverage&COVERAGE=Elevacion4258_5&CRS=EPSG:4258"
           f"&BBOX={bbox}&WIDTH={w}&HEIGHT={h}&FORMAT=ArcGrid")
    with urlopen(url, timeout=12) as r:
        lineas = r.read(3000000).decode("ascii").splitlines()
    matriz = [list(map(float, l.split())) for l in lineas if len(l.split()) == w]
    if len(matriz) != h:
        raise ValueError("MDT no disponible")
    inicial = matriz[fila-y][col+x] if cota is None else float(cota)
    if not -100 < inicial < 4000:
        raise ValueError("Cota no válida")
    nivel = umbral(matriz, (fila-y,col+x), (fila,col))
    return dict(subida_cm=max(0, round((nivel-inicial)*100)), cota_inicial_m=inicial,
                cota_umbral_m=nivel, terreno_m=matriz[fila][col], fuente=url,
                referencia="MDT del cauce" if cota is None else "cota aportada",
                aviso="Modelo estático local IGN MDT 5 m. No mide el nivel actual ni predice una crecida. Cotas posiblemente redondeadas al metro.")
