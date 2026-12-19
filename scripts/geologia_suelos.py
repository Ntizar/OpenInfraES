# -*- coding: utf-8 -*-
"""Geología y suelos de España a 1:1.000.000 (IGME + IGN).

Lo que aporta: el visor tiene fallas (QAFI) y clases agrológicas de Madrid, pero no decía
qué hay debajo: ni la litología, ni la permeabilidad, ni el karst, ni el riesgo de arcillas
expansivas, ni el tipo de suelo. Siete capas nuevas, todas a escala de contexto (1:1M).

Fuentes (todas comprobadas con curl desde la VM, sin clave y con CORS abierto):

  · IGME, ArcGIS REST (`mapas.igme.es/gis/rest/services/.../MapServer/N/query`): es la
    misma puerta que ya usa fallas_qafi.py. No hay WFS en el IGME. Se pide `f=geojson`,
    `outSR=4326`, y se pagina de 1.000 en 1.000 con `resultOffset` y `orderByFields=OBJECTID`
    (importante: sin orden estable, ArcGIS puede repetir o saltar objetos entre páginas).
    La simplificación se hace EN EL SERVIDOR con `maxAllowableOffset` (grados) y
    `geometryPrecision=4`; no hay que pasar luego Douglas-Peucker.

      - geologia-1m        IGME_Geologico_1M/MapServer/4        19.137 polígonos
      - permeabilidad-1m   IGME_Permeabilidad_1M/MapServer/2      2.310 polígonos
      - karst-1m           IGME_Karst_1M/MapServer/10             1.236 polígonos
      - arcillas-expansivas-1m IGME_Arcillas_1M/MapServer/3         852 polígonos
      - lugares-interes-geologico IGME_IELIG/MapServer/1          1.735 puntos
      - movimientos-terreno IGME_BDMoves_ES/MapServer/0           4.533 puntos

  · IGN, Atlas Nacional de España: «Mapa de Suelos de España» 1:1.000.000 (clasificación
    Soil Taxonomy USDA 2003; autor Vicente Gómez-Miguel para el IGN). Se lee de un Feature
    Service público en ArcGIS Online (misma paginación, `orderByFields=FID`). La descarga
    oficial en shapefile está en el Centro de Descargas del CNIG; este servicio es una
    edición «con fines educativos» de esos mismos datos y así se dice en el aviso.

Qué NO se mete: el 1:50.000 (MAGNA 50, GEODE 50) va por hojas y GEODE no admite /query; el
WMS de erosión del INES (wms.mapama.gob.es/sig/Biodiversidad/INES...) devuelve 500/561
NullReference desde aquí.

Licencias: IGME, reutilización Ley 37/2007 con atribución; IGN, CC BY 4.0 (scne.es).

    python scripts/geologia_suelos.py            # baja y sella las siete
    python scripts/geologia_suelos.py --probar   # una página de cada una, sin escribir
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
UA = "OpenInfraES/1.0 (+ntizar.github.io)"

IGME = "https://mapas.igme.es/gis/rest/services/"
SUELOS = ("https://services4.arcgis.com/bFQCiZqoe0LrqfWM/arcgis/rest/services/"
          "Suelos_de_Espa%C3%B1a/FeatureServer/0")

LIC_IGME = "Reutilización Ley 37/2007 · IGME (con atribución)"
LIC_IGN = "CC BY 4.0 · IGN · Atlas Nacional de España (scne.es)"

# riesgo de expansividad de arcillas (PELIGROSISDAD 0-4, según la propia DESCRIPCION del IGME)
RIESGO_ARCILLAS = {0: "sin arcillas (sustrato no arcilloso)",
                   1: "nulo a bajo",
                   2: "bajo a moderado",
                   3: "moderado a alto",
                   4: "alto a muy alto"}

CAPAS = [
    {
        "id": "geologia-1m",
        "titulo": "Litología · Mapa Geológico 1:1.000.000 (IGME)",
        "url": IGME + "Cartografia_Geologica/IGME_Geologico_1M/MapServer/4",
        "campos": ["SIGLA", "DOMINIO", "LITOGENER", "DLO", "EON_ERA", "SISTEMA", "SERIE", "PISO"],
        "renom": {"SIGLA": "sigla", "DOMINIO": "dominio", "LITOGENER": "litologia_generica",
                  "DLO": "litologia", "EON_ERA": "eon_era", "SISTEMA": "sistema",
                  "SERIE": "serie", "PISO": "piso"},
        "recorta": {"litologia": 260, "litologia_generica": 160},
        "offset": 0.004, "pagina": 1000, "esperado": 19137,
        "editor": "IGME-CSIC · Mapa Geológico de España 1:1.000.000",
        "metodo": ("ArcGIS REST /query paginado (f=geojson, outSR=4326, maxAllowableOffset=0,004° "
                   "≈ 450 m, geometryPrecision=4) · 19.137 unidades cartográficas"),
        "nota": ("Unidad cartográfica del Mapa Geológico 1:1.000.000: litología genérica y específica "
                 "y edad (eón-era, sistema, serie, piso). Es la lectura de conjunto, no el detalle "
                 "del 1:50.000."),
        "aviso": ("A escala 1:1.000.000 los contactos son aproximados: vale para saber qué hay bajo "
                  "una comarca, no para cimentar. La cartografía de detalle es el MAGNA 1:50.000."),
        "gestion": "Geo",
    },
    {
        "id": "permeabilidad-1m",
        "titulo": "Permeabilidad del terreno 1:1.000.000 (IGME)",
        "url": IGME + "Cartografia_Tematica/IGME_Permeabilidad_1M/MapServer/2",
        "campos": ["LITO_PERME", "DES_PERME"],
        "renom": {"LITO_PERME": "clase_permeabilidad", "DES_PERME": "permeabilidad"},
        "recorta": {"permeabilidad": 420},
        "offset": 0.004, "pagina": 1000, "esperado": 2310,
        "editor": "IGME-CSIC · Mapa Hidrogeológico de España 1:1.000.000 (permeabilidad)",
        "metodo": "ArcGIS REST /query paginado · 2.310 polígonos de permeabilidad (clase y descripción)",
        "nota": ("Clase de permeabilidad del terreno según el Mapa Hidrogeológico 1:1.000.000: "
                 "clase (p. ej. A-1, B-2, D-1) y descripción de la permeabilidad."),
        "aviso": ("Describe la permeabilidad de las formaciones, no la profundidad del agua ni el "
                  "nivel freático. Para caudales hay que ir a piezometría o a los sondeos."),
        "gestion": None,
    },
    {
        "id": "karst-1m",
        "titulo": "Karst de España 1:1.000.000 (IGME)",
        "url": IGME + "Cartografia_Tematica/IGME_Karst_1M/MapServer/10",
        "campos": ["NATURALEZA", "KARSTIFICACION"],
        "renom": {"NATURALEZA": "naturaleza_karst", "KARSTIFICACION": "karstificacion"},
        "recorta": {"karstificacion": 300, "naturaleza_karst": 120},
        "offset": 0.004, "pagina": 1000, "esperado": 1236,
        "editor": "IGME-CSIC · Mapa del Karst de España 1:1.000.000",
        "metodo": "ArcGIS REST /query paginado · 1.236 polígonos de intensidad del karst",
        "nota": ("Litologías karstificables y grado de karstificación (naturaleza de la roca y "
                 "descripción de la intensidad)."),
        "aviso": "Zonas susceptibles de karst: no localiza cuevas ni simas concretas.",
        "gestion": None,
    },
    {
        "id": "arcillas-expansivas-1m",
        "titulo": "Arcillas expansivas · riesgo 1:1.000.000 (IGME)",
        "url": IGME + "Cartografia_Tematica/IGME_Arcillas_1M/MapServer/3",
        "campos": ["PELIGROSISDAD", "DESCRIPCION"],
        "renom": {"PELIGROSISDAD": "nivel", "DESCRIPCION": "descripcion"},
        "recorta": {"descripcion": 260},
        "offset": 0.003, "pagina": 1000, "esperado": 852,
        "editor": "IGME-CSIC · Mapa previsor de riesgo por expansividad de arcillas 1:1.000.000",
        "metodo": ("ArcGIS REST /query paginado · 852 polígonos de peligrosidad; el código 0-4 del "
                   "servicio se traduce a texto con la propia leyenda del IGME"),
        "nota": ("Riesgo de expansividad de arcillas: nivel (0-4) y descripción. El 0 es «sustrato no "
                 "arcilloso», el 4 «riesgo alto a muy alto»."),
        "aviso": ("Mapa previsor a 1:1.000.000: señala zonas a revisar, no sustituye al ensaye del "
                  "terreno ni a un estudio geotécnico."),
        "gestion": "Geo",
    },
    {
        "id": "lugares-interes-geologico",
        "titulo": "Lugares de interés geológico (IELIG)",
        "puntos": True,
        "url": IGME + "BasesDatos/IGME_IELIG/MapServer/1",
        "campos": ["Codigo", "Denominacion", "InteresPrincipal", "InteresSecundario",
                   "UnidadGeologica", "UnidadGeotectonica", "Descripcion"],
        "renom": {"Codigo": "codigo_ielig", "Denominacion": "nombre",
                  "InteresPrincipal": "interes_principal", "InteresSecundario": "interes_secundario",
                  "UnidadGeologica": "unidad_geologica", "UnidadGeotectonica": "unidad_geotectonica",
                  "Descripcion": "descripcion"},
        "recorta": {"descripcion": 520, "interes_secundario": 120, "unidad_geologica": 120},
        "offset": 0.00003, "pagina": 1000, "esperado": 1735,
        "editor": "IGME-CSIC · Inventario Español de Lugares de Interés Geológico (IELIG)",
        "metodo": ("ArcGIS REST /query paginado · 1.735 puntos; solo los de confidencialidad pública "
                   "que sirve la capa del IELIG"),
        "nota": ("Patrimonio geológico: lugar, interés principal y secundario, unidad geológica y "
                 "descripción del afloramiento."),
        "aviso": "El punto marca el lugar del inventario; el perímetro protegido no va en esta capa.",
        "gestion": "Geo",
    },
    {
        "id": "movimientos-terreno",
        "titulo": "Movimientos del terreno registrados (IGME)",
        "puntos": True,
        # este servicio devuelve 400 «Failed to execute query» si se pide una lista de campos:
        # solo acepta outFields=* (comprobado con curl). Se filtra en local.
        "todos": True,
        "url": IGME + "BasesDatos/IGME_BDMoves_ES/MapServer/0",
        "campos": ["Nombre", "TipoMT", "GradoCertezaCoordenadas", "NombreVelocidad", "TipoEstado",
                   "FechaInicio", "CotaCoronacion", "LongMax", "Area", "NumMuertos", "NumHeridos"],
        "renom": {"Nombre": "nombre", "TipoMT": "tipo_movimiento",
                  "GradoCertezaCoordenadas": "certeza_coordenadas",
                  "NombreVelocidad": "velocidad_movimiento", "TipoEstado": "estado_movimiento",
                  "FechaInicio": "fecha_inicio", "CotaCoronacion": "cota_coronacion", "LongMax": "longitud_max_m",
                  "Area": "area_m2", "NumMuertos": "num_muertos", "NumHeridos": "num_heridos"},
        "recorta": {"nombre": 180, "tipo_movimiento": 60},
        "offset": 0.00003, "pagina": 1000, "esperado": 4533,
        "editor": "IGME-CSIC · BDMOVES · Base de Datos de Movimientos del Terreno",
        "metodo": ("ArcGIS REST /query paginado · 4.533 eventos observados (deslizamientos, flujos, "
                   "desprendimientos, subsidencias y colapsos)"),
        "nota": ("Eventos de movimiento del terreno registrados en BDMOVES: nombre, tipo, velocidad, "
                 "estado, área y longitud máxima, daños y víctimas si constan."),
        "aviso": ("Es un inventario de lo que ya ha pasado, no un mapa de susceptibilidad: "
                  "donde no hay evento no significa que no pueda ocurrir."),
        "gestion": "Geo",
    },
    {
        "id": "suelos-espana",
        "titulo": "Tipos de suelo · España 1:1.000.000 (IGN)",
        "url": SUELOS,
        "campos": ["SUELO", "SUBORDEN", "GRUPO1"],
        "renom": {"SUELO": "orden_suelo", "SUBORDEN": "suborden_suelo", "GRUPO1": "grupo_suelo"},
        "recorta": {},
        "offset": 0.002, "pagina": 2000, "esperado": 7294,
        # ArcGIS Online devuelve 404 a partir de ~250 objectIds en la query: con 200 va (medido)
        "lote": 200,
        "editor": "IGN · Atlas Nacional de España · Mapa de Suelos de España 1:1.000.000",
        "metodo": ("ArcGIS Feature Service público (f=geojson, outSR=4326, paginado de 2.000 en 2.000, "
                   "maxAllowableOffset=0,002°) · 7.294 polígonos"),
        "nota": ("Suelos clasificados con Soil Taxonomy (USDA): orden, suborden y gran grupo "
                 "(ALFISOL · CALCIXEREPT · TORRIORTHENT)."),
        "aviso": ("Edición de los datos del IGN del Atlas Nacional de España en un servicio público de "
                  "ArcGIS Online (la descarga oficial en shapefile está en el Centro de Descargas del "
                  "CNIG). Escala 1:1.000.000: no sustituye a una calicata ni al mapa de suelos de la CCAA."),
        "gestion": None,
    },
]

HOY = datetime.date.today().isoformat()


def pide(url, intentos=4):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(intentos):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:                            # reintento con espera creciente
            if i == intentos - 1:
                raise
            print("    reintento %d (%s)" % (i + 1, e))
            time.sleep(3 * (i + 1))


def consulta(capa, extra):
    q = {"where": "1=1", "outSR": "4326", "f": "geojson",
         "geometryPrecision": 5 if capa.get("puntos") else 4}
    if not capa.get("puntos"):
        q["maxAllowableOffset"] = capa["offset"]
    q.update(extra)
    return capa["url"] + "/query?" + urllib.parse.urlencode(q)


def cuantos(capa):
    # el recuento va con los parámetros mínimos: con outSR/maxAllowableOffset el servicio
    # de IELIG responde 400 «Invalid or missing input parameters»
    d = pide(capa["url"] + "/query?" + urllib.parse.urlencode(
        {"where": "1=1", "returnCountOnly": "true", "f": "json"}))
    if "count" not in d:
        raise RuntimeError("el servicio no devolvió count: %s" % str(d)[:200])
    return int(d["count"])


def limpia(v, recorta):
    """Espacios sobrantes fuera; vacíos y el '0/0/0' de fechas del IGME, a None."""
    if isinstance(v, str):
        s = " ".join(v.split())
        if s in ("", "0/0/0"):
            return None
        if recorta and len(s) > recorta:
            s = s[:recorta].rstrip(" ,;.") + "…"
        return s
    return v


def a_feature(f, capa):
    p = f.get("properties") or {}
    out = {}
    for campo, nuevo in capa["renom"].items():
        v = limpia(p.get(campo), (capa["recorta"] or {}).get(nuevo))
        if v is None:
            continue
        if nuevo == "nivel" and capa["id"] == "arcillas-expansivas-1m":
            # el código 0-4, a texto con la leyenda del propio IGME
            try:
                out["riesgo_expansividad"] = RIESGO_ARCILLAS.get(int(v), "nivel %s" % v)
            except (TypeError, ValueError):
                out["riesgo_expansividad"] = str(v)
            continue
        out[nuevo] = v
    return {"type": "Feature", "properties": out, "geometry": f.get("geometry")}


def ids_de(capa):
    """Los ids internos de la capa. Se descarga por `objectIds` y no por `resultOffset`:
    en estos servicios el offset da 400 o desordena entre páginas, y con los ids el lote
    es exactamente el pedido (comprobado en IELIG, que no tiene OBJECTID: su id es ESRI_OID)."""
    d = pide(capa["url"] + "/query?" + urllib.parse.urlencode(
        {"where": "1=1", "returnIdsOnly": "true", "f": "json"}))
    ids = d.get("objectIds")
    if ids is None:
        raise RuntimeError("el servicio no devolvió objectIds: %s" % str(d)[:200])
    return ids


LOTE = 800


def main():
    probar = "--probar" in sys.argv
    solo = [a for a in sys.argv[1:] if not a.startswith("--")]
    for capa in CAPAS:
        if solo and capa["id"] not in solo:
            continue
        cid = capa["id"]
        print("\n== %s" % cid)
        total = cuantos(capa)
        ids = ids_de(capa)
        print("   el servicio declara %d objetos y %d ids (esperado %d)" % (total, len(ids), capa["esperado"]))
        if total != capa["esperado"] and not probar:
            raise SystemExit("NO CUADRA el conteo de %s: fuente %d, esperado %d"
                             % (cid, total, capa["esperado"]))
        if len(ids) != total and not probar:
            raise SystemExit("NO CUADRA %s: %d ids frente a %d objetos" % (cid, len(ids), total))

        feats = []
        tam = min(LOTE, capa.get("lote") or LOTE)
        for i in range(0, len(ids), tam):
            lote_ids = ids[i:i + tam]
            d = pide(consulta(capa, {"outFields": "*" if capa.get("todos") else ",".join(capa["campos"]),
                                     "returnGeometry": "true",
                                     "objectIds": ",".join(str(x) for x in lote_ids)}))
            fs = d.get("features") or []
            feats.extend(a_feature(f, capa) for f in fs)
            print("   ids %5d-%5d -> %d objetos" % (i, i + len(lote_ids) - 1, len(fs)))
            if probar:
                break
            time.sleep(0.4)
        if probar:
            print("   muestra:", json.dumps(feats[0]["properties"], ensure_ascii=False)[:500])
            continue

        if len(feats) != total:
            raise SystemExit("NO CUADRA %s: bajaron %d de %d" % (cid, len(feats), total))
        if len(feats) < 100:
            raise SystemExit("%s se quedó en %d objetos: no se toca el fichero anterior" % (cid, len(feats)))

        geo = {"type": "FeatureCollection", "features": feats}
        texto = json.dumps(geo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        fichero = cid + ".geojson"
        with open(os.path.join(DATOS, fichero), "wb") as fh:
            fh.write(texto)
        sha = hashlib.sha256(texto).hexdigest()
        recibo = {
            "capa": cid,
            "titulo": capa["titulo"],
            "fuente": "IGME" if capa["url"].startswith(IGME) else "IGN",
            "editor": capa["editor"],
            "producto": capa["metodo"],
            "url": capa["url"],
            "licencia": LIC_IGN if capa["url"] == SUELOS else LIC_IGME,
            "crs": "EPSG:4326 (el servicio está en ETRS89/4258; convertido por outSR)",
            "features": len(feats),
            "descargado": HOY,
            "metodo": capa["metodo"],
            "servicio": capa["url"] + "/query",
            "lote": tam,
            "simplificacion_grados": capa["offset"],
            "nota": capa["nota"],
            "aviso": capa["aviso"],
            "atribucion": ("© IGN · Atlas Nacional de España (CC BY 4.0)" if capa["url"] == SUELOS
                           else "© IGME-CSIC · " + capa["editor"].split("·")[-1].strip()),
            "sha256": sha,
            "bytes": len(texto),
            "huella_de": fichero,
            "sellado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
        }
        with open(os.path.join(DATOS, cid + "_recibo.json"), "w", encoding="utf-8") as fh:
            json.dump(recibo, fh, ensure_ascii=False, indent=1)
        print("   %s -> %d objetos, %.1f KB (sha %s…)" % (fichero, len(feats), len(texto) / 1024, sha[:10]))


if __name__ == "__main__":
    main()
