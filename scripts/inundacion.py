"""Consulta orientativa de un píxel SNCZI. Sin almacenamiento de ubicaciones."""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore
from urllib.parse import urlencode
from urllib.request import urlopen

IGN = "https://www.cartociudad.es/geocoder/api/geocoder/"
AVISO = ("Consulta de un punto, no del código postal completo. Sin coincidencia puede "
         "significar zona sin estudiar. No estima calado, subida del río ni alertas.")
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
            return dict(lat=lat, lon=lon, cp_referencia=cp, cp_cercano=ref,
                        escenarios=list(escenarios), aviso=AVISO, fuentes="MITECO · SNCZI y CartoCiudad · IGN")
    except (KeyError, TypeError, AttributeError, OSError, json.JSONDecodeError):
        return {"error": "Ubicación no disponible"}
    finally:
        TURNOS.release()
