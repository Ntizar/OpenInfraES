# -*- coding: utf-8 -*-
"""CNMC · capacidad de acceso y demanda en la red de distribución.

**Qué es y por qué entra.** El visor tenía 657 subestaciones de la BTN del IGN, todas de
220 y 400 kV: la red de transporte. La red de distribución (30-132 kV) no aparecía por
ninguna parte, y con ella el dato que más se pregunta cuando alguien quiere conectar
autogeneración: **¿cuánta capacidad libre queda en la subestación de mi pueblo?**

Ese dato lo publica la CNMC. Desde el 1-dic-2025 los cuatro operadores de distribución
(E-Redistribución, i-DE, Viesgo y Unesa, más los gestores locales) publican en su visor
oficial, con memoria anual y semestral, la capacidad de acceso disponible nudo a nudo.

**La fuente.** No es un CKAN ni un WFS: es un *experience* de ArcGIS Online (los dos del
visor de capacidad de la CNMC), y el dato se lee del FeatureService que hay detrás:

    Generacion_en_Distribucion/FeatureServer/4   6.215 nudos con capacidad de generación
    Demanda_en_Distribucion/FeatureServer/4     6.237 nudos con demanda

Comprobado con `curl` desde la VM el 23-dic-2026: `returnCountOnly` devuelve 6.215 y
6.237, y la paginación (`resultOffset` + `orderByFields=OBJECTID`, `maxRecordCount` 2.000)
recorre los objetos sin repetir ni saltar ninguno. Se usa `objectIds` por lotes como en
`geologia_suelos.py`, que es lo que da el lote exacto.

**Qué se guarda.** Un punto por nudo y nivel de tensión con su gestor, su provincia, su
municipio, la capacidad disponible, ocupada, comprometida y admitida-no-resuelta, y si el
nudo está limitado por cortocircuito. `NIVEL_TENSION` es 45, 66, 110 o 132 kV: la
distribución, no la BTN.

**Licencia.** Reutilización Ley 37/2007 (el aviso legal de la CNMC se remite a ella); el
visor es público y sin clave, con CORS abierto.

    python scripts/cnmc_distribucion.py            # baja y sella las dos
    python scripts/cnmc_distribucion.py --probar   # un lote de cada una, sin escribir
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

BASE = ("https://services9.arcgis.com/F9FmuOlj5xjEjPRZ/arcgis/rest/services/")
LICENCIA = "Reutilización Ley 37/2007 · CNMC"
URL_CNMC = "https://www.cnmc.es/actividad-energetica/capacidad-acceso-red-distribucion"

# campo del servicio -> nombre en el geojson
RENOM = {
    "GESTOR_RED": "gestor_red",
    "DESCRIPCION": "gestor",
    "PROVINCIA": "provincia",
    "MUNICIPIO": "municipio",
    "SUBESTACION": "subestacion",
    "NIVEL_TENSION": "tension_kv",
    "CAP_DISPONIBLE": "cap_disponible_mw",
    "CAP_COMPROMETIDA": "cap_comprometida_mw",
    "CAP_OCUPADA": "cap_ocupada_mw",
    "CAP_ADMITIDA_NO_RESUELTA": "cap_admitida_no_resuelta_mw",
    "CAP_ADMITIDA_NO_EVALUADA": "cap_admitida_no_evaluada_mw",
    "NUDO_AFECCION_RDT": "nudo_afeccion_rdt",
    "NUDO_LIMITADO_SCC": "nudo_limitado_scc",
    "NUDO_0": "nudo_0",
}
UTM = ["COORDENADA_UTM_X", "COORDENADA_UTM_Y"]

# Los dos FeatureService NO tienen las mismas columnas (medido campo a campo el 23-dic-2026):
#   Generacion_en_Distribucion/4  tiene NUDO_AFECCION_RDT, NUDO_LIMITADO_SCC y
#                                 CAP_ADMITIDA_NO_RESUELTA, y NO tiene CAP_ADMITIDA_NO_EVALUADA.
#   Demanda_en_Distribucion/4     tiene CAP_ADMITIDA_NO_EVALUADA y no las otras tres.
# Pedir un campo que no está en ese servicio responde 400 «outFields parameter is invalid» —
# no un aviso, un 400 en todo el lote. De aquí la lista explícita de cada uno.
CAMPOS_GENERACION = ["GESTOR_RED", "DESCRIPCION", "PROVINCIA", "MUNICIPIO", "SUBESTACION",
                     "NIVEL_TENSION", "CAP_DISPONIBLE", "CAP_COMPROMETIDA", "CAP_OCUPADA",
                     "CAP_ADMITIDA_NO_RESUELTA", "NUDO_AFECCION_RDT", "NUDO_LIMITADO_SCC",
                     "NUDO_0"] + UTM
CAMPOS_DEMANDA = ["GESTOR_RED", "DESCRIPCION", "PROVINCIA", "MUNICIPIO", "SUBESTACION",
                  "NIVEL_TENSION", "CAP_DISPONIBLE", "CAP_COMPROMETIDA", "CAP_OCUPADA",
                  "CAP_ADMITIDA_NO_EVALUADA", "NUDO_0"] + UTM


CAPAS = [
    {
        "id": "cnmc-capacidad-distribucion",
        "titulo": "Capacidad de acceso a la red de distribución (CNMC)",
        "servicio": "Generacion_en_Distribucion/FeatureServer/4",
        "campos": CAMPOS_GENERACION,
        "esperado": 6215,
        "editor": "CNMC · capacidad de acceso a la red de distribución",
        "metodo": ("ArcGIS REST /query paginado por objectIds (f=geojson, outSR=4326) del "
                   "FeatureService del visor de capacidad de la CNMC"),
        "nota": ("Nudo de la red de distribución con la capacidad de generación a la que da "
                 "acceso: disponible, ocupada, comprometida (nudo reservado) y admitida y no "
                 "resuelta. Es el dato que la CNMC publica desde el 1-dic-2025, nudo y nivel de "
                 "tensión por nudo."),
        "aviso": ("La capacidad disponible es la que queda EN ESE NUDO en el momento de la "
                  "publicación; la ocupa quien conecta primero. Un nudo con 0 disponible puede "
                  "aun tener obra de ampliación en curso."),
    },
    {
        "id": "cnmc-demanda-distribucion",
        "titulo": "Demanda en la red de distribución (CNMC)",
        "servicio": "Demanda_en_Distribucion/FeatureServer/4",
        "campos": CAMPOS_DEMANDA,
        "esperado": 6237,
        "editor": "CNMC · demanda en la red de distribución",
        "metodo": ("ArcGIS REST /query paginado por objectIds (f=geojson, outSR=4326) del "
                   "FeatureService del visor de demanda de la CNMC"),
        "nota": ("Nudo de distribución con su demanda registrada y la capacidad admitida y no "
                 "evaluada: el otro lado del mismo mercado. Sirve para ver dónde la red está "
                 "saturada de consumo antes de prometer un nudo."),
        "aviso": ("`CAP_ADMITIDA_NO_EVALUADA` es capacidad admitida que el operador aún no ha "
                  "evaluado: no es capacidad libre, es capacidad sin clasificar."),
    },
]


HOY = datetime.date.today().isoformat()


def pide(url, intentos=4):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(intentos):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            if i == intentos - 1:
                raise
            print("    reintento %d (%s)" % (i + 1, e))
            time.sleep(3 * (i + 1))


def cuantos(url):
    d = pide(url + "/query?" + urllib.parse.urlencode(
        {"where": "1=1", "returnCountOnly": "true", "f": "json"}))
    if "count" not in d:
        raise RuntimeError("el servicio no devolvió count: %s" % str(d)[:200])
    return int(d["count"])


def ids_de(url):
    d = pide(url + "/query?" + urllib.parse.urlencode(
        {"where": "1=1", "returnIdsOnly": "true", "f": "json"}))
    ids = d.get("objectIds")
    if ids is None:
        raise RuntimeError("el servicio no devolvió objectIds: %s" % str(d)[:200])
    return ids


def limpia(v, recorta=None):
    """Espacios sobrantes fuera; vacío a None; texto largo, recortado."""
    if v is None:
        return None
    if isinstance(v, str):
        s = " ".join(v.split())
        if not s or s == "-":
            return None
        if recorta and len(s) > recorta:
            s = s[:recorta].rstrip(" ,;.") + "…"
        return s
    return v


def a_feature(f):
    p = f.get("properties") or {}
    out = {}
    for crudo, nuevo in RENOM.items():
        if crudo not in p:
            continue
        v = limpia(p[crudo], 120 if nuevo in ("gestor", "subestacion", "nudo_afeccion_rdt") else None)
        if v is not None:
            out[nuevo] = v
    return {"type": "Feature", "properties": out, "geometry": f.get("geometry")}


LOTE = 800


def main():
    probar = "--probar" in sys.argv
    solo = [a for a in sys.argv[1:] if not a.startswith("--")]
    for capa in CAPAS:
        cid = capa["id"]
        if solo and cid not in solo:
            continue
        url = BASE + capa["servicio"]
        print("\n== %s" % cid)
        total = cuantos(url)
        print("   el servicio declara %d objetos (esperado %d)" % (total, capa["esperado"]))
        if total != capa["esperado"] and not probar:
            raise SystemExit("NO CUADRA %s: fuente %d, esperado %d" % (cid, total, capa["esperado"]))

        feats = []
        for i in range(0, total, LOTE):
            d = pide(url + "/query?" + urllib.parse.urlencode(
                {"where": "1=1", "outFields": ",".join(capa["campos"]), "returnGeometry": "true",
                 "outSR": "4326", "f": "geojson",
                 "resultOffset": i, "resultRecordCount": LOTE,
                 "orderByFields": "OBJECTID"}))
            fs = d.get("features") or []
            feats.extend(a_feature(f) for f in fs)
            print("   objetos %5d-%5d -> %d" % (i, i + len(fs) - 1, len(fs)))
            if probar:
                break
            time.sleep(0.4)
        if probar:
            print("   muestra:", json.dumps(feats[0]["properties"], ensure_ascii=False)[:500])
            continue

        if len(feats) != total:
            raise SystemExit("NO CUADRA %s: bajaron %d de %d" % (cid, len(feats), total))

        geo = {"type": "FeatureCollection", "features": feats}
        texto = json.dumps(geo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        fichero = cid + ".geojson"
        with open(os.path.join(DATOS, fichero), "wb") as fh:
            fh.write(texto)
        sha = hashlib.sha256(texto).hexdigest()

        # lo que se declara en el recibo se mide sobre lo que se ha escrito
        tensiones, gestores, libres = {}, set(), []
        for f in feats:
            p = f["properties"]
            t = p.get("tension_kv")
            if t is not None:
                tensiones[str(t)] = tensiones.get(str(t), 0) + 1
            if p.get("gestor"):
                gestores.add(p["gestor"])
            if p.get("cap_disponible_mw") is not None:
                libres.append(float(p["cap_disponible_mw"]))
        libres.sort()

        recibo = {
            "capa": cid,
            "titulo": capa["titulo"],
            "fuente": "CNMC",
            "editor": capa["editor"],
            "producto": capa["metodo"],
            "url": url,
            "licencia": LICENCIA,
            "url_terminos": URL_CNMC,
            "crs": "EPSG:4326 (outSR=4326 sobre el servicio)",
            "features": len(feats),
            "descargado": HOY,
            "metodo": capa["metodo"],
            "servicio": url + "/query",
            "lote": LOTE,
            "gestores_distintos": len(gestores),
            "tensiones_kv": dict(sorted(tensiones.items())),
            "capacidad_disponible_mw": {
                "con_dato": len(libres),
                "mediana": libres[len(libres) // 2] if libres else None,
                "max": max(libres) if libres else None,
            },
            "nota": capa["nota"],
            "aviso": capa["aviso"],
            "atribucion": "© CNMC · capacidad de acceso a la red de distribución",
            "sha256": sha,
            "bytes": len(texto),
            "huella_de": fichero,
            "sellado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
        }
        with open(os.path.join(DATOS, cid + "_recibo.json"), "w", encoding="utf-8") as fh:
            json.dump(recibo, fh, ensure_ascii=False, indent=1)
        print("   %s -> %d objetos, %.1f KB (%d gestores, sha %s…)"
              % (fichero, len(feats), len(texto) / 1024, len(gestores), sha[:10]))


if __name__ == "__main__":
    main()