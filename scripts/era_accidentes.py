# -*- coding: utf-8 -*-
"""Accidentes e incidentes ferroviarios de España con informe de investigación (CIAF · ERA).

Sale del repositorio `era-visor` (Ntizar): una base plana, auditada y geolocalizada de los
informes de investigación de la Comisión de Investigación de Accidentes Ferroviarios (CIAF,
Ministerio de Transportes) y de la Agencia Ferroviaria de la Unión Europea (ERA/eRAIL).
Cada punto es UN informe; la ficha lleva fecha, lugar, tipo, víctimas, subsistema y causa directa,
y enlaza al PDF oficial. Las cifras y la causa salen del informe (anti-invención en origen), no
de un recuento de prensa.

Lo que NO se hace aquí: volver a leer los PDF (eso vive en era-visor) ni inventar coordenadas
para los informes sin ellas (se descartan y se cuentan en el recibo).

Salida: datos/accidentes-ferroviarios.geojson + datos/accidentes-ferroviarios_recibo.json
"""
import datetime
import json
import os
import sys
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(RAIZ, "datos", "accidentes-ferroviarios.geojson")
RECIBO = DEST.replace(".geojson", "_recibo.json")
URL = "https://raw.githubusercontent.com/Ntizar/era-visor/main/data/db/index.json"
FUENTE = "CIAF · ERA (era-visor)"
LICENCIA = "CC BY 4.0 · informes oficiales CIAF / ERA; red de referencia ADIF e IGN (© IGN)"
UA = {"User-Agent": "Mozilla/5.0 (compatible; OpenInfraES/1.0)"}

ENTEROS = ("anio", "fallecidos", "heridos_graves", "heridos_leves", "victimas_total",
           "n_recomendaciones", "geo_dist_m")
TEXTO = ("titulo_normalizado", "tipo_categoria", "tipo", "provincia", "estacion", "pk", "linea",
         "subsistema", "sistema_proteccion", "tipo_red", "explotacion", "causa_directa",
         "metodo_geo", "url_pdf", "clave", "pais")


def entero(v):
    try:
        return int(float(str(v).replace(",", ".")))
    except (TypeError, ValueError):
        return None


def texto(v):
    s = "" if v is None else str(v).strip()
    return None if s.lower() in ("", "none", "null", "nan") else s


def clase_de(p):
    """Tres clases legibles en el mapa: con fallecidos, con heridos, sin víctimas."""
    if (p.get("fallecidos") or 0) > 0:
        return "Con fallecidos", "#ef4444"
    if (p.get("heridos_graves") or 0) + (p.get("heridos_leves") or 0) > 0:
        return "Con heridos", "#f59e0b"
    return "Sin víctimas", "#60a5fa"


def descargar():
    req = urllib.request.Request(URL, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def convertir(filas):
    feats, sin_coords = [], 0
    for f in filas:
        if f.get("pais") not in (None, "ES"):
            continue
        lat, lng = _flotante(f.get("lat")), _flotante(f.get("lng"))
        if lat is None or lng is None:
            sin_coords += 1
            continue
        p = {"id": f.get("id")}
        p["fecha"] = (texto(f.get("fecha")) or "")[:10] or None
        for k in ENTEROS:
            p[k] = entero(f.get(k))
        for k in TEXTO:
            p[k] = texto(f.get(k))
        p["url_pdf"] = texto(f.get("url_pdf"))
        p["clase"], p["color"] = clase_de(p)
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [lng, lat]},
                      "properties": p})
    feats.sort(key=lambda x: x["properties"]["fecha"] or "")
    return feats, sin_coords


def _flotante(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def main():
    try:
        filas = descargar()
    except Exception as e:  # una fuente caída no es un rojo: se hereda el GeoJSON anterior
        if not os.path.exists(DEST):
            print("  era: sin descarga y sin GeoJSON previo (%s)" % e)
            return 1
        recibo = json.load(open(RECIBO, encoding="utf-8")) if os.path.exists(RECIBO) else {}
        recibo.update({"estado": "heredado", "aviso": "descarga fallida: %s" % e})
        json.dump(recibo, open(RECIBO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("  era: descarga fallida, se hereda el GeoJSON anterior (%s)" % e)
        return 0
    if not isinstance(filas, list) or len(filas) < 100:
        print("  era: respuesta inesperada (%s filas), no se publica" % (
            len(filas) if isinstance(filas, list) else type(filas).__name__))
        return 1
    feats, sin_coords = convertir(filas)
    with open(DEST, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh, ensure_ascii=False)
    por_clase = {}
    for f in feats:
        por_clase[f["properties"]["clase"]] = por_clase.get(f["properties"]["clase"], 0) + 1
    recibo = {
        "features": len(feats),
        "fecha": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sin_coordenadas": sin_coords,
        "por_clase": por_clase,
        "anio_min": min((f["properties"]["anio"] for f in feats if f["properties"]["anio"]), default=None),
        "anio_max": max((f["properties"]["anio"] for f in feats if f["properties"]["anio"]), default=None),
        "ultimo_informe": max((f["properties"]["fecha"] or "" for f in feats), default=None) or None,
        # El dato es el inventario completo a la fecha de descarga, no la fecha del último accidente
        # (si no, una base al día con el último informe hace 4 meses saldría «caducada»).
        "fecha_dato": datetime.date.today().isoformat(),
        "fuente": FUENTE,
        "licencia": LICENCIA,
        "url": URL,
        "url_visitor": "https://ntizar.github.io/era-visor/",
        "fichero": os.path.basename(DEST),
        "metodo": "JSON plano data/db/index.json del repositorio era-visor (informes CIAF + ERA "
                  "estructurados y geolocalizados sobre la red ADIF); un punto por informe",
        "estado": "ok",
    }
    with open(RECIBO, "w", encoding="utf-8") as fh:
        json.dump(recibo, fh, ensure_ascii=False, indent=1)
    print("  accidentes ferroviarios con informe: %d (%s) · sin coordenadas %d"
          % (len(feats), ", ".join("%s %d" % kv for kv in por_clase.items()), sin_coords))
    return 0


if __name__ == "__main__":
    sys.exit(main())
