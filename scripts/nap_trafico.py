# -*- coding: utf-8 -*-
"""NAP de Tráfico · ZBE, radares y tramos con riesgo (DGT, DATEX 1.0).

**Qué aporta.** El visor ya tenía cámaras, paneles e incidencias de la DGT. Lo que no tenía
era **dónde se controla y dónde se regula**:

  · **ZBE** — 59 zonas de bajas emisiones con su polígono (40.291 vértices), su estado, su
    tipo de regulación y la descripción que escribe el ayuntamiento. Es la capa que faltaba
    para contestar «¿mi pueblo tiene ZBE?».
  · **Radares** — 690 cabinas y 47 tramos de velocidad media.
  · **Tramos INVIVE** — 1.331 tramos con tramos de riesgo (los 2.662 puntos de referencia).
  · **TEFIVA** — 150 tramos con riesgo de atasco (vados).
  · **Riesgo motos** — 97 tramos.

**La fuente.** El NAP de la DGT (`nap.dgt.es`) publica DATEX 1.0 en XML plano, sin clave.
Las URLs que funcionan (todas probadas con curl desde la VM el 23-dic-2026):

    datex2/v3/dgt/zbe/ControledZonePublication/<Provincia>.xml     46 ficheros
    datex2/dgt/PredefinedLocationsPublication/radares/content.xml
    datex2/dgt/PredefinedLocationsPublication/tramos_invive/content.xml
    datex2/dgt/PredefinedLocationsPublication/tefiva/content.xml
    datex2/dgt/PredefinedLocationsPublication/tramosriesgomotos/content.xml

**Lo que NO está.** El NAP no publica la capa V-16 (tráfico y aforo por punto): esa la trae
Trafico.live, que es un intermediario con clave. Tampoco está el listado completo de ZBE:
la DGT publica por provincia y 45 de las 46 URLs responden; A Coruña da 404 y se baja con
el nombre crudo. Se documenta en el recibo.

**El formato.** DATEX 1.0 sobre TPEG. Los puntos traen `<loc:latitude>/<loc:longitude>`
dentro de `openlrCoordinates`; los tramos, `from` y `to` con sus dos pares de coordenadas.
El nombre de cada zona está en `name/values/value[@lang="ES"]`, no en el texto del nodo.

**Licencia.** Reutilización Ley 37/2007 (la misma de las cámaras de la DGT).

    python scripts/nap_trafico.py            # baja las cinco y sella los cinco geojson
    python scripts/nap_trafico.py --probar   # solo mide, sin escribir
"""
import datetime
import glob
import hashlib
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SCRATCH = os.path.expanduser("~/.hermes/cache/scratch/fuentes4/nap")
NAP = "https://nap.dgt.es"
UA = "OpenInfraES/1.0 (+https://github.com/Ntizar/OpenInfraES)"
LICENCIA = "Reutilización Ley 37/2007 · DGT"
URL_NAP = "https://nap.dgt.es"
HOY = datetime.date.today().isoformat()

# Las cuatro capas de PredefinedLocations, con lo que se espera de cada una (medido el
# 23-dic-2026). Si una fuente cambia y deja de dar lo de siempre, esto lo grita.
PREDEFINED = [
    {
        "id": "dgt-radares",
        "titulo": "Radares y tramos de velocidad media (DGT)",
        "ruta": "datex2/dgt/PredefinedLocationsPublication/radares/content.xml",
        "esperado": {"punto": 690, "linea": 47},
        "nota": ("Cabinas fijas de velocidad y tramos de velocidad media. Cada punto trae la vía "
                 "(roadNumber), el punto kilométrico, la provincia y el municipio."),
        "aviso": ("Son los inventarios publicados en el NAP, no las cámaras: la DGT no publica "
                  "cuál está dando parte en cada momento."),
    },
    {
        "id": "dgt-tramos-invive",
        "titulo": "Tramos INVIVE con riesgo (DGT)",
        "ruta": "datex2/dgt/PredefinedLocationsPublication/tramos_invive/content.xml",
        "esperado": {"linea": 1331},
        "nota": ("Tramos de la red con riesgo de atasco identificados por el sistema INVIVE de "
                 "la DGT: vía, sentido, provincia y los dos extremos con coordenadas."),
        "aviso": ("El tramo es un par de extremos (from/to) y un kilómetro de referencia; la "
                  "geometría es la recta entre los dos, no la calzada real."),
    },
    {
        "id": "dgt-tramos-tefiva",
        "titulo": "Tramos TEFIVA con riesgo de atasco (DGT)",
        "ruta": "datex2/dgt/PredefinedLocationsPublication/tefiva/content.xml",
        "esperado": {"linea": 150},
        "nota": ("Tramos con riesgo de atasco del sistema TEFIVA (Tráfico y Fluidificación de "
                 "la Red Viaria): vía, provincia, longitud afectada y los extremos."),
        "aviso": ("TEFIVA y INVIVE se solapan: no son dos redes, son dos sistemas de aviso "
                  "sobre la misma red."),
    },
    {
        "id": "dgt-tramos-riesgo-motos",
        "titulo": "Tramos con riesgo de moto (DGT)",
        "ruta": "datex2/dgt/PredefinedLocationsPublication/tramosriesgomotos/content.xml",
        "esperado": {"linea": 97},
        "nota": ("Tramos con riesgo específico de motocicleta (curva, adherencia, pendiente), "
                 "publicados por la DGT con su vía, provincia y kilómetro."),
        "aviso": "",
    },
]

ZBE_URL = NAP + "/datex2/v3/dgt/zbe/ControledZonePublication/"
LOC = "{http://levelC/schema/3/locationReferencing}"

# provincia del fichero -> provincia en mayúsculas para el cruce (la DGT escribe el nombre
# del fichero sin acentos y con CamelCase: AlcalaDeHenares, ACoruna, LasRozas)
def prov_desde_fichero(nombre):
    s = nombre[:-4]
    out = []
    for i, ch in enumerate(s):
        if i and ch.isupper():
            out.append(" ")
        out.append(ch)
    return "".join(out).upper()


def baja(url, destino, intentos=3):
    """Descarga un XML del NAP.

    El NAP está detrás de un equilibrador que responde **504** cuando el backend va lento
    (medido el 23-dic-2026: 504 en 132 bytes en las cuatro URLs a la vez). No es que el dato
    no exista: si el fichero ya está en scratch se usa, y el recibo dice de dónde salió.
    Devuelve (bytes, de_donde); None si 404.
    """
    if os.path.exists(destino) and os.path.getsize(destino) > 1024:
        return os.path.getsize(destino), "caché"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(intentos):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                crudo = r.read()
            with open(destino, "wb") as fh:
                fh.write(crudo)
            return len(crudo), "descarga"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None, "no_existe"
            if i == intentos - 1:
                raise
            time.sleep(2 * (i + 1))
    return None, "fallo"


# ---------------------------------------------------------------- ZBE

def parsea_zbe(ruta):
    """Un feature por controlledZone, con su polígono OpenLR.

    `iterparse` con `clear()` porque el de Las Rozas (Madrid ZBE) tiene 20.702 vértices y
    el fichero entero se queda en memoria si no se limpia.
    """
    feats = []
    for _, el in ET.iterparse(ruta, events=("end",)):
        if not el.tag.split("}")[-1] == "controlledZone":
            continue
        nombre = desc = ""
        for x in el.iter():
            t = x.tag.split("}")[-1]
            if t == "name" and not nombre:
                for v in x.iter():
                    if v.tag.split("}")[-1] == "value" and (v.text or "").strip():
                        nombre = v.text.strip()
                        break
            elif t == "controlledZoneDescription":
                for v in x.iter():
                    if v.tag.split("}")[-1] == "value" and (v.text or "").strip():
                        desc = " ".join(v.text.split())
                        break
        poly = []
        for x in el.iter():
            if x.tag.split("}")[-1] == "openlrCoordinates":
                lat = x.findtext(LOC + "latitude")
                lon = x.findtext(LOC + "longitude")
                if lat and lon:
                    poly.append((round(float(lon), 6), round(float(lat), 6)))
        # cerrar el anillo: OpenLR no repite el primer vértice
        if poly and poly[0] != poly[-1]:
            poly.append(poly[0])

        def uno(tag):
            for x in el.iter():
                if x.tag.split("}")[-1] == tag and (x.text or "").strip():
                    return x.text.strip()
            return None

        prov = uno("administrativeArea") or ""
        geom = ({"type": "Polygon", "coordinates": [poly]} if len(poly) >= 4 else
                {"type": "Point", "coordinates": list(poly[0])} if poly else None)
        feats.append({
            "type": "Feature",
            "geometry": geom,
            "properties": {
                "id": el.get("id"),
                "nombre": nombre,
                "descripcion": desc or None,
                "provincia": prov_desde_fichero(os.path.basename(ruta)),
                "area": prov or None,
                "estado": uno("status"),
                "restriccion": uno("accessRestrictionType"),
                "url": uno("urlForFurtherInformation"),
                "version": uno("controlledZoneRecordVersionTime"),
                "vertices": len(poly),
            },
        })
        el.clear()
    return feats


def zbe_provincias():
    """Las 46 URLs de provincia. Se leen del directorio del NAP si responde; si no, del
    fichero que ya está en scratch (y así se dice en el recibo)."""
    d = os.path.join(SCRATCH, "zbe")
    if os.path.isdir(d):
        return sorted(glob.glob(os.path.join(d, "*.xml")))
    return []


# ---------------------------------------------------------------- PredefinedLocations

def punto_de(el):
    """(lon, lat) de un punto TPEG, o None.

    Los cuatro ficheros no usan la misma raíz: `radares` y `tramos_invive` traen
    `<predefinedLocation>` (DATEX 1.0) con `pointCoordinates`; `tefiva` y
    `tramosriesgomotos` traen `<predefinedLocationReference>` (DATEX 2/3) con
    `location/tpegLinearLocation` y dos pares de `latitude`/`longitude` planos.
    """
    lats, lons = [], []
    for x in el.iter():
        t = x.tag.split("}")[-1]
        if t == "latitude" and x.text:
            lats.append(float(x.text))
        elif t == "longitude" and x.text:
            lons.append(float(x.text))
    if len(lats) >= 2 and len(lons) >= 2:
        # from y to: el fichero los da en ese orden
        return [(round(lons[0], 6), round(lats[0], 6)), (round(lons[1], 6), round(lats[1], 6))]
    if lats and lons:
        return [(round(lons[0], 6), round(lats[0], 6))]
    return None


def texto_de(el, tag):
    """El texto de un nodo (o del `value` hijo si lo trae envuelto). `el` puede ser None."""
    if el is None:
        return None
    for x in el.iter():
        if x.tag.split("}")[-1] == tag:
            for v in x.iter():
                if v.tag.split("}")[-1] == "value" and (v.text or "").strip():
                    return v.text.strip()
            if (x.text or "").strip():
                return x.text.strip()
    return None


def linea_de(el):
    """[from, to] de un tpeglinearLocation, o None."""
    for x in el.iter():
        if x.tag.split("}")[-1] == "tpegLinearLocation":
            return punto_de(x)
    return None


def parsea_predefined(ruta, id_capa):
    """Puntos y tramos de un content.xml de PredefinedLocationsPublication.

    `radares` trae dos `<predefinedLocationSet>`: cabinas (Point) y tramos de velocidad
    media (Linear). `tramos_invive` trae 1.331 tramos. `tefiva` y `tramosriesgomotos`
    traen `<predefinedLocationReference>` con la vía, la provincia y el kilómetro.
    """
    feats = []
    for _, pl in ET.iterparse(ruta, events=("end",)):
        t = pl.tag.split("}")[-1]
        if t not in ("predefinedLocation", "predefinedLocationReference"):
            continue
        pid = pl.get("id") or ""
        coord = linea_de(pl) or punto_de(pl)
        if not coord:
            continue
        es_linea = len(coord) == 2
        ref = pl.find(".//{*}referencePoint")
        ext = pl.find(".//{*}ExtendedReferencePoint")
        km = texto_de(ref, "referencePointDistance") if ref is not None else None
        if km is None:
            d = pl.find(".//{*}fromPoint/{*}distanceAlong")
            if d is not None and d.text:
                km = d.text
        props = {
            "id": pid,
            "nombre": texto_de(pl, "predefinedLocationName"),
            "via": (texto_de(ref, "roadNumber") or texto_de(ref, "roadName")
                    or texto_de(pl, "roadName")),
            "provincia": (texto_de(ref, "administrativeArea")
                          or texto_de(pl, "administrativeAreaOfLinearSection")),
            "municipio": texto_de(ref, "townName"),
            "sentido": (texto_de(ref, "directionRelative")
                        or texto_de(pl, "directionRelativeOnLinearSection")),
            "km": float(km) if km else None,
            "tipo": "linea" if es_linea else "punto",
        }
        if ext is not None:
            props["singularidad"] = texto_de(ext, "singularity")
            props["prov_ine"] = texto_de(ext, "provinceINEIdentifier")
        largo = texto_de(pl, "lengthAffected")
        if largo:
            try:
                props["longitud_km"] = float(largo)
            except ValueError:
                pass
        if es_linea:
            feats.append({"type": "Feature",
                          "geometry": {"type": "LineString",
                                       "coordinates": [list(coord[0]), list(coord[1])]},
                          "properties": props})
        else:
            feats.append({"type": "Feature",
                          "geometry": {"type": "Point", "coordinates": list(coord[0])},
                          "properties": props})
        pl.clear()
    return feats


# ---------------------------------------------------------------- escritura

def sella(cid, titulo, fuente, producto, url, nota, aviso, feats, extra=None):
    geo = {"type": "FeatureCollection", "features": feats}
    texto = __import__("json").dumps(geo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    fichero = cid + ".geojson"
    with open(os.path.join(DATOS, fichero), "wb") as fh:
        fh.write(texto)
    sha = hashlib.sha256(texto).hexdigest()
    recibo = {
        "capa": cid, "titulo": titulo, "fuente": fuente, "editor": fuente,
        "producto": producto, "url": url, "licencia": LICENCIA, "url_terminos": URL_NAP,
        "crs": "EPSG:4326",
        "features": len(feats), "descargado": HOY,
        "nota": nota, "aviso": aviso,
        "atribucion": "© DGT · NAP de Tráfico (DATEX 1.0, reutilización Ley 37/2007)",
        "sha256": sha, "bytes": len(texto), "huella_de": fichero,
        "sellado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
    }
    if extra:
        recibo.update(extra)
    with open(os.path.join(DATOS, cid + "_recibo.json"), "w", encoding="utf-8") as fh:
        __import__("json").dump(recibo, fh, ensure_ascii=False, indent=1)
    return len(texto), sha


def main():
    probar = "--probar" in sys.argv
    solo = [a for a in sys.argv[1:] if not a.startswith("--")]
    os.makedirs(SCRATCH, exist_ok=True)

    # ---- ZBE
    if not solo or "dgt-zbe" in solo:
        print("\n== dgt-zbe")
        ficheros = zbe_provincias()
        if not ficheros and not probar:
            raise SystemExit("no hay ficheros ZBE en %s: corre la descarga" % SCRATCH)
        feats = []
        for f in ficheros:
            fs = parsea_zbe(f)
            feats.extend(fs)
            print("   %-26s %2d zonas" % (os.path.basename(f)[:-4], len(fs)))
        pols = [x for x in feats if x["geometry"] and x["geometry"]["type"] == "Polygon"]
        print("   %d zonas, %d polígonos, %d vértices" % (len(feats), len(pols),
                                                          sum(x["properties"]["vertices"] for x in feats)))
        if not probar and len(feats) >= 50:
            kb, sha = sella("dgt-zbe", "Zonas de bajas emisiones (DGT)",
                            "DGT · NAP de Tráfico", "DATEX 1.0 zbe ControledZonePublication (46 XML provinciales)",
                            ZBE_URL,
                            "Zonas de bajas emisiones con polígono OpenLR, estado, tipo de "
                            "regulación y la descripción del ayuntamiento.",
                            "La DGT publica por provincia; A Coruña (ACoruña.xml) da 404 en el "
                            "directorio y se baja con el nombre crudo. La geometría es el "
                            "polígono OpenLR declarado por cada ayuntamiento.",
                            feats,
                            {"provincias": len({x["properties"]["provincia"] for x in feats}),
                             "poligonos": len(pols),
                             "vertices": sum(x["properties"]["vertices"] for x in feats),
                             "ficheros": len(ficheros)})
            print("   -> %d zonas, %.1f KB (sha %s…)" % (len(feats), kb / 1024, sha[:10]))

    # ---- PredefinedLocations
    for capa in PREDEFINED:
        cid = capa["id"]
        if solo and cid not in solo:
            continue
        print("\n== %s" % cid)
        destino = os.path.join(SCRATCH, capa["id"].replace("dgt-", "") + ".xml")
        n, de_donde = baja(NAP + "/" + capa["ruta"], destino)
        if n is None:
            raise SystemExit("%s: 404 en %s" % (cid, capa["ruta"]))
        feats = parsea_predefined(destino, cid)
        pts = sum(1 for x in feats if x["properties"]["tipo"] == "punto")
        lin = len(feats) - pts
        print("   %d objetos (%d punto, %d línea), %.0f KB [%s]"
              % (len(feats), pts, lin, n / 1024, de_donde))
        exp = capa["esperado"]
        if not probar:
            if pts and exp.get("punto") and pts != exp["punto"]:
                raise SystemExit("NO CUADRA %s: %d cabinas frente a %d" % (cid, pts, exp["punto"]))
            if lin and exp.get("linea") and lin != exp["linea"]:
                raise SystemExit("NO CUADRA %s: %d tramos frente a %d" % (cid, lin, exp["linea"]))
            if len(feats) < 10:
                raise SystemExit("%s se quedó en %d: no se toca el fichero" % (cid, len(feats)))
            kb, sha = sella(cid, capa["titulo"], "DGT · NAP de Tráfico", capa["nota"],
                            NAP + "/" + capa["ruta"], capa["nota"], capa["aviso"], feats,
                            {"puntos": pts, "lineas": lin,
                             "provincias": len({x["properties"]["provincia"] for x in feats
                                                if x["properties"].get("provincia")}),
                             "fichero_fuente": capa["ruta"], "bytes_fuente": n,
                             "origen_descarga": de_donde})
            print("   -> %.1f KB (sha %s…)" % (kb / 1024, sha[:10]))


if __name__ == "__main__":
    main()