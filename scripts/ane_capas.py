# -*- coding: utf-8 -*-
"""Atlas Nacional de España (IGN): las capas territoriales de su visor interactivo.

El catálogo de mapas temáticos del ANE (ane.html, datos/ane_mapas.json) son láminas
1:3.000.000 en JPG/PDF: no son capas GIS. Lo que sí es capa es lo que usa el visor
interactivo del Atlas: los FeatureServer públicos de su organización de ArcGIS Online.

Ya estaba dentro `suelos-espana` (scripts/geologia_suelos.py, Suelos_de_España). Aquí van
las demás de ámbito español que no teníamos:

  Densidad de población municipal 2020  8000+ polígonos (municipios)
  Grado de juventud 2018                8000+ polígonos (municipios)
  Crecimiento demográfico 1996–2022     8000+ polígonos (municipios)
  Poblaciones deshabitadas 2016          4.506 puntos
  Áreas urbanas 2018                         86 polígonos
  Paisajes de España (península, Baleares y Norte de África)
  Paisajes de Canarias                       11 polígonos
  Formaciones vegetales actuales             17 polígonos
  Zona de influencia de 30 km de hospitales 875 polígonos (buffers de escrito por el ANE)

Quedan fuera a propósito: los aforos de tráfico del servicio `DGC_TRAFICO` (3.623 estaciones)
duplican `hermes-imd-estacion-*` del Mapa de Tráfico de la DGC de 2024, que es más nuevo y sí
trae año; y las capas del ANE de ámbito mundial (climas de Köppen, placas tectónicas, comercio).

Se lee como el resto de servicios ArcGIS Online: `f=geojson`, `outSR=4326`, paginado por
`objectIds` en lotes de 200 (ArcGIS Online devuelve 404 si la query lleva más ids) y
simplificación en el servidor con `maxAllowableOffset`.

Fuentes: https://services4.arcgis.com/bFQCiZqoe0LrqfWM/arcgis/rest/services?f=json
Licencia: CC BY 4.0 · IGN · Atlas Nacional de España (scne.es)

    python scripts/ane_capas.py            # baja las nueve capas
    python scripts/ane_capas.py --probar   # una página de cada una, sin escribir
    python scripts/ane_capas.py ane-paisajes-espana   # solo una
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
BASE = "https://services4.arcgis.com/bFQCiZqoe0LrqfWM/arcgis/rest/services/"
LIC = "CC BY 4.0 · IGN · Atlas Nacional de España (scne.es)"
LOTE = 200   # ArcGIS Online devuelve 404 con más de ~250 objectIds en una query

CAPAS = [
    {
        "id": "ane-densidad-2020",
        "titulo": "Densidad de población municipal · 2020 (ANE)",
        "servicio": "Densidad_poblacion_municipios_espagna_2020",
        "renom": {"NAMEUNIT": "municipio", "PROV": "provincia", "KM2": "area_km2",
                  "POB20": "poblacion_2020", "DENSI": "densidad_2020"},
        "recorta": {},
        "offset": 0.002, "esperado": 8217,
        "editor": "IGN · Atlas Nacional de España · Densidad de población municipal 2020",
        "metodo": ("ArcGIS Feature Service público (f=geojson, outSR=4326, paginado por "
                   "objectIds de 200 en 200, maxAllowableOffset=0,002°) · 8.217 polígonos"),
        "nota": ("Densidad de población (hab/km²) por término municipal en 2020, con población "
                 "y superficie del municipio. Polígono completo: sirve para ver la España "
                 "vacía y los corredores urbanos de un vistazo."),
        "aviso": ("Cifra de 2020. El visor tiene además la densidad de 2023 del perfil "
                  "municipal del MITECO (capa de puntos): si el dato tiene que ser el más "
                  "reciente, esa manda."),
    },
    {
        "id": "ane-juventud-2018",
        "titulo": "Grado de juventud · 2018 (ANE)",
        "servicio": "grado_juventud_2018",
        "renom": {"NAMEUNIT": "municipio", "CODIGOINE": "cod_ine", "AREA": "area_km2",
                  "POBLA": "poblacion_2018", "PORC_JOV": "porc_jovenes"},
        "recorta": {},
        "offset": 0.002, "esperado": 8205,
        "editor": "IGN · Atlas Nacional de España · Grado de juventud 2018",
        "metodo": ("ArcGIS Feature Service público (f=geojson, outSR=4326, paginado por "
                   "objectIds de 200 en 200, maxAllowableOffset=0,002°) · 8.205 polígonos"),
        "nota": ("Porcentaje de población joven por término municipal en 2018 y población "
                 "total. El campo `porc_jovenes` es el grado de juventud del ANE."),
        "aviso": ("Dato de 2018: foto fija de un indicador que se mueve despacio, no el "
                  "último padrón."),
    },
    {
        "id": "ane-crecimiento-1996-2022",
        "titulo": "Crecimiento de población · 1996–2022 (ANE)",
        "servicio": "Crecimiento_demográfico_en_España__entre_1996_y_2022",
        "renom": {"NOMBRE": "municipio", "COD3": "codigo", "POB96": "poblacion_1996",
                  "POB22": "poblacion_2022", "CRECIM": "variacion_hab"},
        "recorta": {},
        "offset": 0.002, "esperado": 8135,
        "editor": "IGN · Atlas Nacional de España · Crecimiento demográfico 1996–2022",
        "metodo": ("ArcGIS Feature Service público (f=geojson, outSR=4326, paginado por "
                   "objectIds de 200 en 200, maxAllowableOffset=0,002°) · 8.135 polígonos"),
        "nota": ("Población de 1996 y de 2022 y su diferencia (habitantes) por término "
                 "municipal. «variacion_hab» negativa = el municipio ha perdido población en "
                 "26 años."),
        "aviso": ("La variación es absoluta (habitantes), no porcentual: un municipio de "
                  "100 habitantes que pierde 20 sale muy pequeño aunque su caída sea del 20 %."),
    },
    {
        "id": "ane-poblaciones-deshabitadas",
        "titulo": "Poblaciones deshabitadas · 2016 (ANE)",
        "servicio": "Poblaciones_deshabitada_2016",
        "puntos": True,
        "renom": {"Name": "nombre", "descriptio": "descripcion"},
        "recorta": {"nombre": 120, "descripcion": 300},
        "offset": 0, "esperado": 4506,
        "editor": "IGN · Atlas Nacional de España · Poblaciones deshabitadas 2016",
        "metodo": ("ArcGIS Feature Service público (f=geojson, outSR=4326, paginado por "
                   "objectIds de 200 en 200) · 4.506 puntos"),
        "nota": ("Pueblos y lugares abandonados (deshabitados) inventariados en 2016: nombre "
                 "(provincia y topónimo) y descripción si la trae."),
        "aviso": ("Es un inventario: un pueblo que no está en la lista no quiere decir que "
                  "esté habitado, ni al revés."),
    },
    {
        "id": "ane-areas-urbanas-2018",
        "titulo": "Áreas urbanas · 2018 (ANE)",
        "servicio": "Áreas_urbanas__España__2018",
        "renom": {"GIS_SIU__1": "nombre", "CODAU": "codigo", "HABIT": "habitantes",
                  "SHAPE__ARE": "area_m2"},
        "recorta": {},
        "offset": 0.002, "esperado": 86,
        "editor": "IGN · Atlas Nacional de España · Áreas urbanas 2018 (SIU)",
        "metodo": ("ArcGIS Feature Service público (f=geojson, outSR=4326, paginado por "
                   "objectIds de 200 en 200, maxAllowableOffset=0,002°) · 86 polígonos"),
        "nota": ("Las 86 áreas urbanas del Atlas Nacional de España (2018): nombre, código, "
                 "población y superficie (km²)."),
        "aviso": ("El área urbana no es un término municipal: agrupa municipios y su "
                  "población es la del área (el «área urbana» de Madrid suma 6,2 M)."),
    },
    {
        "id": "ane-paisajes-espana",
        "titulo": "Paisajes de España (ANE)",
        "servicio": "Los_paisajes_de_España",
        "renom": {"CODIGO": "codigo", "UNIDAD_PAI": "unidad", "TIPO_PAISA": "tipo_paisaje",
                  "SUBTIPO": "subtipo", "ASOCIACION": "asociacion"},
        "recorta": {"unidad": 160, "tipo_paisaje": 200, "subtipo": 200, "asociacion": 120},
        "offset": 0.002, "esperado": 52,
        "editor": "IGN · Atlas Nacional de España · Los paisajes de España",
        "metodo": ("ArcGIS Feature Service público (f=geojson, outSR=4326, paginado por "
                   "objectIds de 200 en 200, maxAllowableOffset=0,002°) · 52 polígonos"),
        "nota": ("Unidades de paisaje del ANE (península, Baleares y Ciudades Autónomas del "
                 "Norte de África): unidad, tipo de paisaje, subtipo y asociación."),
        "aviso": ("Los paisajes de Canarias van en su propia capa (ane-paisajes-canarias)."),
    },
    {
        "id": "ane-paisajes-canarias",
        "titulo": "Paisajes de Canarias (ANE)",
        "servicio": "Paisajes_canarios",
        "renom": {"CODIGO": "codigo", "UNIDAD_PAI": "unidad", "TIPO_PAISA": "tipo_paisaje",
                  "SUBTIPO": "subtipo", "ASOCIACION": "asociacion"},
        "recorta": {"unidad": 160, "tipo_paisaje": 200, "subtipo": 200, "asociacion": 120},
        "offset": 0.002, "esperado": 11,
        "editor": "IGN · Atlas Nacional de España · Paisajes de Canarias",
        "metodo": ("ArcGIS Feature Service público (f=geojson, outSR=4326, paginado por "
                   "objectIds de 200 en 200, maxAllowableOffset=0,002°) · 11 polígonos"),
        "nota": "Unidades de paisaje de las Canarias: unidad, tipo, subtipo y asociación.",
        "aviso": "Las islas menores no aparecen con el mismo detalle que Tenerife o Gran Canaria.",
    },
    {
        "id": "ane-formaciones-vegetales",
        "titulo": "Formaciones vegetales actuales (ANE)",
        "servicio": "Formaciones_vegetales_actuales",
        "renom": {"IDE": "codigo", "Vegetacion": "vegetacion"},
        "recorta": {"vegetacion": 300},
        "offset": 0.02, "esperado": 17,
        "editor": "IGN · Atlas Nacional de España · Formaciones vegetales actuales",
        "metodo": ("ArcGIS Feature Service público (f=geojson, outSR=4326, paginado por "
                   "objectIds de 200 en 200, maxAllowableOffset=0,02°) · 17 polígonos"),
        "nota": ("Grandes formaciones vegetales de España (bosques eurosiberianos, Mediterráneo, "
                 "estepas, arenales, cultivos…), 17 unidades."),
        "aviso": ("Es la lectura de síntesis del ANE a escala de país, no un mapa de usos del "
                  "suelo ni el Mapa Forestal 1:25.000."),
    },
    {
        "id": "ane-hospitales-30km",
        "titulo": "Zona de influencia de 30 km de hospitales (ANE)",
        "servicio": "Zona_de_influencia_30_km_de_Hospitales_de_España",
        "renom": {"CODCNH": "codigo", "NOMBRE": "hospital", "MUNICIPIOS": "municipio",
                  "PROVINCIAS": "provincia", "COMUNIDADES": "ccaa",
                  "NCAMAS": "camas"},
        "recorta": {"hospital": 160},
        "offset": 0.002, "esperado": 875,
        "editor": "IGN · Atlas Nacional de España · Zona de influencia de 30 km de hospitales",
        "metodo": ("ArcGIS Feature Service público (f=geojson, outSR=4326, paginado por "
                   "objectIds de 200 en 200, maxAllowableOffset=0,002°) · 875 polígonos"),
        "nota": ("Polígono (buffer de 30 km) alrededor de cada hospital del sistema "
                 "nacional de salud, con su nombre, municipio, provincia, comunidad y camas."),
        "aviso": ("El polígono es un análisis automático del ANE: un círculo de 30 km en "
                  "línea recta, no un tiempo de viaje ni un área de cobertura real."),
    },
]

HOY = datetime.date.today().isoformat()


def pide(url, intentos=4):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(intentos):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001
            if i == intentos - 1:
                raise
            print("    reintento %d (%s)" % (i + 1, e))
            time.sleep(3 * (i + 1))


def url_de(capa):
    return BASE + urllib.parse.quote(capa["servicio"], safe="") + "/FeatureServer/0"


def consulta(capa, extra):
    q = {"where": "1=1", "outSR": "4326", "f": "geojson",
         "geometryPrecision": 5 if capa.get("puntos") else 4}
    if not capa.get("puntos"):
        q["maxAllowableOffset"] = capa["offset"]
    q.update(extra)
    return url_de(capa) + "/query?" + urllib.parse.urlencode(q)


def cuantos(capa):
    d = pide(url_de(capa) + "/query?" + urllib.parse.urlencode(
        {"where": "1=1", "returnCountOnly": "true", "f": "json"}))
    if "count" not in d:
        raise RuntimeError("el servicio no devolvió count: %s" % str(d)[:200])
    return int(d["count"])


def ids_de(capa):
    d = pide(url_de(capa) + "/query?" + urllib.parse.urlencode(
        {"where": "1=1", "returnIdsOnly": "true", "f": "json"}))
    ids = d.get("objectIds")
    if ids is None:
        raise RuntimeError("el servicio no devolvió objectIds: %s" % str(d)[:200])
    return ids


def limpia(v, recorta):
    if isinstance(v, str):
        s = " ".join(v.split())
        if s == "":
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
        out[nuevo] = v
    if capa["id"] == "ane-areas-urbanas-2018" and out.get("area_m2"):
        try:
            out["area_km2"] = round(float(out["area_m2"]) / 1e6, 1)
        except (TypeError, ValueError):
            pass
        out.pop("area_m2", None)
    if capa["id"] == "ane-crecimiento-1996-2022":
        a, b = out.get("poblacion_1996"), out.get("poblacion_2022")
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a > 0:
            out["variacion_pct"] = round((b - a) / a * 100, 1)
    return {"type": "Feature", "properties": out, "geometry": f.get("geometry")}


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
        print("   el servicio declara %d objetos y %d ids (esperado %d)"
              % (total, len(ids), capa["esperado"]))
        if not probar and (total != capa["esperado"] or len(ids) != total):
            raise SystemExit("NO CUADRA %s: %d objetos / %d ids / esperado %d"
                             % (cid, total, len(ids), capa["esperado"]))

        feats = []
        for i in range(0, len(ids), LOTE):
            lote = ids[i:i + LOTE]
            d = pide(consulta(capa, {"outFields": ",".join(capa["renom"].keys()),
                                     "returnGeometry": "true",
                                     "objectIds": ",".join(str(x) for x in lote)}))
            fs = d.get("features") or []
            feats.extend(a_feature(f, capa) for f in fs)
            print("   ids %5d-%5d -> %d objetos" % (i, i + len(lote) - 1, len(fs)))
            if probar:
                break
            time.sleep(0.3)
        if probar:
            print("   muestra:", json.dumps(feats[0]["properties"], ensure_ascii=False)[:400])
            continue

        if len(feats) != total:
            raise SystemExit("NO CUADRA %s: bajaron %d de %d" % (cid, len(feats), total))

        geo = {"type": "FeatureCollection", "features": feats}
        texto = json.dumps(geo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        fichero = cid + ".geojson"
        with open(os.path.join(DATOS, fichero), "wb") as fh:
            fh.write(texto)
        sha = hashlib.sha256(texto).hexdigest()
        recibo = {
            "capa": cid,
            "titulo": capa["titulo"],
            "fuente": "IGN",
            "editor": capa["editor"],
            "producto": capa["metodo"],
            "url": url_de(capa),
            "licencia": LIC,
            "crs": "EPSG:4326 (el servicio está en ETRS89; convertido por outSR)",
            "features": len(feats),
            "descargado": HOY,
            "metodo": capa["metodo"],
            "servicio": url_de(capa) + "/query",
            "lote": LOTE,
            "simplificacion_grados": capa["offset"],
            "nota": capa["nota"],
            "aviso": capa["aviso"],
            "atribucion": "© IGN · Atlas Nacional de España (CC BY 4.0)",
            "sha256": sha,
            "bytes": len(texto),
            "huella_de": fichero,
            "sellado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
        }
        with open(os.path.join(DATOS, cid + "_recibo.json"), "w", encoding="utf-8") as fh:
            json.dump(recibo, fh, ensure_ascii=False, indent=1)
        print("   %s -> %d objetos, %.1f MB (sha %s…)" % (fichero, len(feats), len(texto) / 1048576, sha[:10]))


if __name__ == "__main__":
    main()
