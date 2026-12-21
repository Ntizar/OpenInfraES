# -*- coding: utf-8 -*-
"""Instalaciones de servicio ferroviario de Adif (PISERVI).

Qué es: el Portal de Instalaciones de Servicio (PISERVI) publica, por obligación de la
Directiva (UE) 2012/34 y del Reglamento (UE) 2017/2177, dónde están y cómo son las
instalaciones de servicio de la Red Ferroviaria de Interés General: estaciones de viajeros,
terminales de mercancías (TTM), talleres, cargaderos privados, puertos y cambiadores. Es la
otra mitad del mapa de https://piservi.adif.es/piservi/map, cuya primera mitad —la
tramificación común— ya está en la capa `adif-tramos`.

De dónde sale: el mapa es una SPA Angular que pide la lista entera de instalaciones a su API
(`GET /pse/apiRest/portalPiservi/obtenerListaEspaciosMapa`), con Basic auth pública que va
en el propio bundle (`PORTAL_PISERVI:PORTAL_PISERVI01`). Todo el sitio está detrás de Akamai:
sin cabeceras de navegador (UA, Accept, Accept-Language, Origin, Referer y Sec-Fetch-*)
contesta 403, y en ráfagas de peticiones también. Por eso el script hace UNA petición, con
reintentos espaciados; no se pide ficha por ficha (1.976 llamadas no las aguanta).

Geometría: COORDENADA_X/COORDENADA_Y vienen en WGS84 (lon, lat) y todas las instalaciones
del mapa las traen. La `URL_FICHA` del API apunta a un tomcat interno (tomcat.adif.es): no
se publica; se guarda `id` (IDESPACIO) para poder cruzar con el portal.

    python scripts/piservi.py            # descarga y escribe datos/piservi_instalaciones.geojson
    python scripts/piservi.py --probar   # descarga, cuenta y no escribe
    python scripts/piservi.py --desde <respuesta_api.json>   # reconstruye sin red
"""
import argparse
import datetime
import hashlib
import json
import os
import time
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
FICHERO = "piservi_instalaciones.geojson"
RECIBO = "piservi_instalaciones_recibo.json"
CAPA = "piservi-instalaciones"

API = "https://piservi.adif.es/pse/apiRest/portalPiservi/"
LISTA = "obtenerListaEspaciosMapa"
PORTAL = "https://piservi.adif.es/piservi/map"

# Basic auth que el propio frontend manda por GET (no es secreto: va en main.*.js)
BASIC = "Basic UE9SVEFMX1BJU0VSVkk6UE9SVEFMX1BJU0VSVkkwMQ=="
CABECERAS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "es-ES,es;q=0.9",
    "Authorization": BASIC,
    "Origin": "https://piservi.adif.es",
    "Referer": "https://piservi.adif.es/piservi/map",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
}

# Familia por el TIPOESPACIO que publica Adif. Es la que pinta el color y la leyenda; el
# tipo exacto (27 valores, con «Ancho Métrico», «TTM Carga General»…) va en `tipo`.
# Regla por prefijo, en orden: la primera que encaja manda.
FAMILIAS = (
    ("Estación de viajeros", "#38bdf8"),
    ("Estación de viajeros y mercancías", "#a78bfa"),
    ("Mercancías y terminales (TTM)", "#f59e0b"),
    ("Talleres y mantenimiento", "#22c55e"),
    ("Cargadero privado", "#f472b6"),
    ("Puerto", "#06b6d4"),
    ("Cambiadores de ancho y ejes", "#ef4444"),
)
OTRA = ("Otras instalaciones", "#94a3b8")

# Banderas del API que se resumen en el campo legible `usos`
USOS = (("VIAJEROS", "Viajeros"), ("MERCANCIAS_ADIF", "Mercancías"),
        ("MERCANCIAS_INTERMODAL", "Mercancías"), ("MERCANCIAS_OTRAS", "Mercancías"),
        ("TALLER", "Taller"), ("CARGADERO_PRIV", "Cargadero privado"),
        ("CARGADERO_PRIV_NP", "Cargadero privado"), ("PUERTO", "Puerto"),
        ("CAMBIADOR", "Cambiador"))


def pide(ruta, intentos=5):
    """Una llamada al API, con paciencia: Akamai devuelve 403 en ráfagas."""
    url = API + ruta
    ultimo = None
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers=CABECERAS)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            ultimo = e
            if e.code in (403, 429, 500, 502, 503) and i < intentos - 1:
                espera = 20 * (i + 1)
                print("   HTTP %d en %s; espero %d s y reintento" % (e.code, ruta, espera))
                time.sleep(espera)
                continue
            raise SystemExit("api PISERVI: HTTP %d en %s" % (e.code, ruta))
    raise SystemExit("api PISERVI: sin respuesta (%s)" % ultimo)


def familia(tipo):
    """TIPOESPACIO (texto de Adif) -> familia legible con su color.

    Ojo con el prefijo: «Estación de Viajeros / Ancho Metrico» sigue siendo de viajeros;
    solo es mixta si comparte espacio con mercancías («/ Mercanc…» o «/ TTM…»).
    """
    if tipo.startswith("Estación de Viajeros"):
        if "/ Mercanc" in tipo or "/ TTM" in tipo:
            return FAMILIAS[1]
        return FAMILIAS[0]
    if tipo.startswith(("Terminal de Transporte", "Instalación de Mercanc")):
        return FAMILIAS[2]
    if tipo.startswith("Taller"):
        return FAMILIAS[3]
    if tipo.startswith("Cargadero privado"):
        return FAMILIAS[4]
    if tipo.startswith("Puerto"):
        return FAMILIAS[5]
    if tipo.startswith("Cambiador"):
        return FAMILIAS[6]
    return OTRA


def limpia(v):
    if v is None:
        return None
    v = " ".join(str(v).split())
    return v or None


def instalacion(x):
    """Una instalación del API -> Feature puntual del visor."""
    lat, lon = x.get("COORDENADA_Y"), x.get("COORDENADA_X")
    if lat is None or lon is None:
        return None
    tipo = limpia(x.get("TIPOESPACIO")) or "Instalación de servicio"
    fam, color = familia(tipo)
    props = {
        "nombre": limpia(x.get("NOMBREESPACIO")) or "(sin nombre)",
        "tipo": tipo,
        "familia": fam,
        "titular": limpia(x.get("TITULAR")),
        "municipio": limpia(x.get("MUNICIPIO")),
        "provincia": limpia(x.get("NOMBREPROVINCIA")),
        "comunidad": limpia(x.get("NOMBRECOMUNIDAD")),
        "direccion": limpia(x.get("VIAUNICA")),
        "codigo_postal": limpia(x.get("CODIGO_POSTAL")),
        "codigo": limpia(x.get("REFERENCIAESPACIO")),
        "id": x.get("IDESPACIO"),
        "color": color,
    }
    usos = []
    for k, etq in USOS:
        if str(x.get(k) or "").strip().lower() in ("sí", "si", "s", "true", "1"):
            if etq not in usos:
                usos.append(etq)
    if usos:
        props["usos"] = ", ".join(usos)
    cat = x.get("CATEGORIAESPACIO")
    if cat not in (None, "", 0, "0"):
        try:
            props["categoria"] = int(cat)
        except (TypeError, ValueError):
            pass
    props = {k: v for k, v in props.items() if v is not None}
    return {"type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(float(lon), 5),
                                                           round(float(lat), 5)]},
            "properties": props}


def main():
    ap = argparse.ArgumentParser(description="Instalaciones de servicio ferroviario (PISERVI).")
    ap.add_argument("--probar", action="store_true", help="cuenta y no escribe")
    ap.add_argument("--desde", help="lee una respuesta ya guardada del API en vez de la red")
    a = ap.parse_args()

    if a.desde:
        d = json.load(open(a.desde, encoding="utf-8"))
    else:
        print("   pidiendo %s…" % LISTA)
        d = pide(LISTA)

    lista = d.get("listaEspacios") or d.get("listaEspaciosMapa") or []
    if isinstance(lista, dict):
        lista = lista.get("listaEspacios") or []
    feats, sin_geom = [], 0
    for x in lista:
        f = instalacion(x)
        if f is None:
            sin_geom += 1
            continue
        feats.append(f)

    fams, titulares = {}, {}
    for f in feats:
        p = f["properties"]
        fams[p["familia"]] = fams.get(p["familia"], 0) + 1
        t = (p.get("titular") or "sin declarar").split(" ")[0]
        titulares[t] = titulares.get(t, 0) + 1
    print("   %d instalaciones · %d sin coordenadas" % (len(feats), sin_geom))
    for k, n in sorted(fams.items(), key=lambda x: -x[1]):
        print("     %-34s %5d" % (k, n))
    print("   titulares:", ", ".join("%s %d" % (k, n) for k, n in
                                       sorted(titulares.items(), key=lambda x: -x[1])[:6]))
    if a.probar:
        print("   muestra:", json.dumps(feats[0]["properties"], ensure_ascii=False)[:600])
        return

    if not feats:
        raise SystemExit("PISERVI devolvió 0 instalaciones: no se toca el fichero anterior")
    if sin_geom:
        print("   aviso: %d instalaciones sin coordenada se quedan fuera (así lo dice el recibo)"
              % sin_geom)

    geo = {"type": "FeatureCollection", "features": feats}
    texto = json.dumps(geo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    destino = os.path.join(DATOS, FICHERO)
    with open(destino, "wb") as fh:
        fh.write(texto)
    sha = hashlib.sha256(texto).hexdigest()

    recibo = {
        "capa": CAPA,
        "titulo": "Instalaciones de servicio ferroviario (PISERVI, Adif)",
        "fuente": "Adif",
        "editor": "Adif · Portal de Instalaciones de Servicio (PISERVI)",
        "producto": "Instalaciones de servicio de la RFIG (estaciones, TTM, talleres, "
                    "cargaderos, puertos, cambiadores)",
        "url": PORTAL,
        "servicio": API + LISTA,
        "licencia": ("Sin cláusula de reutilización publicada: el aviso legal de adif.es "
                     "(§6) reserva la reproducción de sus contenidos. Los datos se publican "
                     "por obligación de la Directiva (UE) 2012/34 y del Reglamento (UE) "
                     "2017/2177. Pendiente de confirmar con Adif."),
        "crs": "EPSG:4326 (COORDENADA_X/Y del API, ya en lon/lat)",
        "features": len(feats),
        "sin_coordenadas": sin_geom,
        "descargado": datetime.date.today().isoformat(),
        "metodo": ("GET %s sobre el API del portal PISERVI (Basic auth pública del "
                   "frontend; Akamai exige cabeceras de navegador y corta ráfagas) · "
                   "sin filtro: lo que el mapa pinta" % LISTA),
        "aviso": ("Es la instalación, no el servicio: el portal no dice qué trenes para. "
                  "La categoría (1-6) solo viene en estaciones de viajeros. Las fichas "
                  "técnicas (vías, longitud, servicios) están en el portal, no aquí: el "
                  "API de ficha es una llamada por instalación."),
        "atribucion": "© Adif · Portal de Instalaciones de Servicio (PISERVI)",
        "sha256": sha,
        "bytes": len(texto),
        "huella_de": FICHERO,
        "sellado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(os.path.join(DATOS, RECIBO), "w", encoding="utf-8") as fh:
        json.dump(recibo, fh, ensure_ascii=False, indent=1)
    print("   %s -> %d objetos, %.0f KB (sha %s…)" % (FICHERO, len(feats), len(texto) / 1024,
                                                      sha[:10]))


if __name__ == "__main__":
    main()
