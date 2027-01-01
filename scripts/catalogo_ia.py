# -*- coding: utf-8 -*-
"""catalogo_ia.py — el catálogo que lee el asistente.

`scripts/catalogo.py` responde «¿de quién es este dato y puedo publicarlo?» (licencia,
jerarquía, TTL). Este responde «¿con qué capa hablo y qué puedo hacer con ella?»: grupo,
etiqueta, geometría, campos de la primera feature y **clave territorial** (el campo por el
que se puede cruzar con otra capa).

Se parte de `datos/catalogo.json` —no de visor-inventario.js— para no duplicar la política de
licencias: todas las fichas son descubribles; el permiso de servir datos es independiente.

    python3 scripts/catalogo_ia.py            # escribe datos/capas.json
    python3 scripts/catalogo_ia.py --probar   # solo cuenta y avisa de lo que falta
"""
from __future__ import annotations

import json
import os
import re
import sys

if __package__:
    from .lectura_capas import leer_inventario
else:
    from lectura_capas import leer_inventario

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(RAIZ, "visor-inventario.js")
CATALOGO = os.path.join(RAIZ, "datos", "catalogo.json")
SALIDA = os.path.join(RAIZ, "datos", "capas.json")

# Campo que permite cruzar la capa con otra. Es la pieza que hace posible el «mix».
TERRITORIAL = {
    "cod_ine_municipio": "municipio",
    "municipio_ine": "municipio",
    "cod_ine": "municipio",
    "cod_municipio": "municipio",
    "provincia": "provincia",
    "carretera": "carretera",
    "demarcacion": "demarcacion",
}

# Verbo del asistente que tiene sentido por geometría y por contenido.
VERBOS = {
    "punto": ["volar", "capa", "filtrar", "ficha", "cerca"],
    "linea": ["volar", "capa", "filtrar"],
    "poligono": ["volar", "capa", "filtrar", "mezclar", "ficha"],
}


def _bloque_capas(html: str) -> list[str]:
    return [html[a:b] for a, b in leer_inventario(html).intervalos]


def _campo(bloque: str, nombre: str):
    m = re.search(r'\b' + nombre + r'\s*:\s*("(?:[^"\\]|\\.)*"|[\w.\-]+)', bloque)
    if not m:
        return None
    v = m.group(1)
    if v.startswith('"'):
        return v[1:-1]
    return v


def _parsea_visor() -> dict[str, dict]:
    with open(INDEX, encoding="utf-8") as f:
        html = f.read()
    out = {}
    for b in _bloque_capas(html):
        cid = _campo(b, "id")
        if not cid:
            continue
        out[cid] = {
            "grupo": _campo(b, "grupo"),
            "tecnologia": _campo(b, "tecnologia"),
            "subgrupo": _campo(b, "subgrupo"),
            "busqueda": _campo(b, "busqueda"),
            "etiqueta": _campo(b, "label"),
            "tipo": _campo(b, "tipo"),
            "fichero": _campo(b, "fichero"),
            "carpeta": _campo(b, "carpeta"),
            "color": _campo(b, "color"),
            "titulo": _campo(b, "popupTitulo"),
            "color_campo": _campo(b, "colorCampo"),
            "zoom_min": _campo(b, "zoomMin"),
            "url": _campo(b, "url"),
            "wmsCapa": _campo(b, "wmsCapa"),
            "nota": _campo(b, "nota"),
            "atribucion": _campo(b, "atribucion"),
            "plantilla": _campo(b, "plantilla"),
            "servicioArcgis": _campo(b, "servicioArcgis"),
            "arcgisCapa": _campo(b, "arcgisCapa"),
            "on": _campo(b, "on") == "true",
        }
    return out


_CACHE: dict[str, list[str] | None] = {}


def _campos(fichero: str | None) -> list[str] | None:
    """Propiedades de la primera feature. Cachea por fichero: `plantas.geojson` sirve a 4 capas."""
    if not fichero:
        return None
    if fichero in _CACHE:
        return _CACHE[fichero]
    ruta = os.path.join(RAIZ, fichero)
    props = None
    try:
        if os.path.isfile(ruta):
            with open(ruta, encoding="utf-8") as f:
                fs = json.load(f).get("features") or []
            if fs:
                props = list((fs[0].get("properties") or {}).keys())
    except Exception:
        props = None
    _CACHE[fichero] = props
    return props


def _clave(campos: list[str] | None) -> str | None:
    for c in campos or []:
        if c in TERRITORIAL:
            return TERRITORIAL[c]
    return None


def servicio_imagen(v):
    """El visor reutiliza el renderizador de imágenes para dos protocolos."""
    if v.get("servicioArcgis"):
        return dict(protocolo="ArcGIS REST", es_wms=False, url_wms=None,
                    wms_capa=None, url_arcgis=v["servicioArcgis"],
                    arcgis_capa=int(v["arcgisCapa"]))
    return dict(protocolo="WMS", es_wms=True, url_wms=v.get("url"),
                wms_capa=v.get("wmsCapa"))


def procedencia_vista(cid, v):
    """Referencia del visor, independiente del dictamen de licencia del catálogo."""
    tipo = v.get("tipo")
    if tipo == "tm":
        # Rutas del cliente transporte-mapa.js, incluida la red de baja resolución.
        archivos = {
            "tm-paradas": ["stops.pmtiles"], "tm-bus": ["lines.pmtiles"],
            "tm-ferry": ["lines.pmtiles"], "tm-rail": ["lines.pmtiles", "red-baja.pmtiles"],
            "tm-aereo": ["aereo.geojson"],
        }
        if cid not in archivos:
            return {}
        return {"clase": "transporte", "atribucion": "AECFA · arcos generados" if cid == "tm-aereo" else "NAP · MITRAMS",
                "url": "https://ntizar.github.io/gtfs-espana/", "recursos": archivos[cid]}
    if tipo == "wms":
        clase = "ArcGIS REST" if v.get("servicioArcgis") else "WMS"
    elif tipo == "raster-local":
        clase = "producto local"
    elif tipo == "xyz" and v.get("plantilla") and not v.get("fichero"):
        clase = "teselas"
    else:
        return {}
    return {"clase": clase, "atribucion": v.get("atribucion"),
            "url": v.get("plantilla") if tipo == "xyz" else v.get("url")}


def construir() -> dict:
    cat = json.load(open(CATALOGO, encoding="utf-8"))["capas"]
    visor = _parsea_visor()

    capas = []
    for cid, v in visor.items():
        if v.get("tipo") in ("wms","raster-local"):
            continue          # se añade abajo con su ficha; no tiene campos ni responde a consultas
        tec = v.get("tecnologia") if v.get("fichero") == "datos/plantas.geojson" else None
        base = cat.get("plantas" if tec else cid) or {}
        campos = _campos(v.get("fichero"))
        clave = _clave(campos)
        capas.append({
            "id": cid,
            "etiqueta": v.get("etiqueta") or base.get("titulo") or cid,
            "grupo": v.get("grupo") or "otros",
            "subgrupo": v.get("subgrupo"),
            "busqueda": v.get("busqueda"),
            "tipo": v.get("tipo") or "punto",
            "color": v.get("color"),
            "fichero": v.get("fichero"),
            "titulo_campo": v.get("titulo"),
            "color_campo": v.get("color_campo"),
            "zoom_min": v.get("zoom_min"),
            "campos": campos,
            "clave_territorial": clave,
            "verbos": VERBOS.get(v.get("tipo") or "punto", VERBOS["punto"]),
            "organismo": base.get("organismo"),
            "oficial": base.get("oficial"),
            "jerarquia": base.get("jerarquia"),
            "licencia": (base.get("licencia") or {}).get("estado"),
            "features": None if tec else base.get("features"),
            **({"filtro": {"technology_normalized": tec}, "capa_base": "plantas"} if tec else {}),
            "kb": base.get("kb"),
            "caducado": base.get("caducado"),
            "en_catalogo": bool(base),
        })

    # Las WMS también son capas del catálogo y deben encontrarse por tema y lenguaje de usuario.
    # No tienen fichero vectorial ni campos, pero su ficha permite descubrirlas y enlazar la WMS.
    for cid, v in visor.items():
        if v.get("tipo") not in ("wms","raster-local"):
            continue
        base = cat.get(cid) or {}
        capas.append({
            "id": cid, "etiqueta": v.get("etiqueta") or base.get("titulo") or cid,
            "grupo": v.get("grupo") or "otros", "subgrupo": v.get("subgrupo"),
            "busqueda": v.get("busqueda"), "tipo": "wms", "color": v.get("color"),
            "fichero": None,
            "campos": [], "clave_territorial": None, "verbos": [],
            "organismo": base.get("organismo"), "oficial": base.get("oficial"),
            "jerarquia": base.get("jerarquia"),
            "licencia": (base.get("licencia") or {}).get("estado"),
            "features": None, "kb": base.get("kb"), "caducado": base.get("caducado"),
            "en_catalogo": bool(base),
            **(servicio_imagen(v) if v["tipo"] == "wms" else {}),
            **({"organismo": "ECCC · MSC GeoMet", "oficial": True, "descripcion": v["nota"]}
               if v["url"] == "https://geo.weather.gc.ca/geomet" else {}),
            **({"organismo": "EUMETSAT", "oficial": True, "descripcion": v["nota"]}
               if v["url"] == "https://view.eumetsat.int/geoserver/wms" else {}),
            **({"tipo":"raster-local","url_producto":v.get("url"),"url_wms":None,"es_wms":False,"organismo":"IGN/CNIG","oficial":True} if v.get("tipo")=="raster-local" else {}),
        })

    for capa in capas:
        referencia = procedencia_vista(capa["id"], visor[capa["id"]])
        if referencia:
            capa["procedencia"] = referencia

    grupos = {}
    for c in capas:
        g = c["grupo"]
        d = grupos.setdefault(g, {"capas": 0, "kb": 0, "territoriales": 0})
        d["capas"] += 1
        d["kb"] = round(d["kb"] + (c.get("kb") or 0), 1)
        if c["clave_territorial"]:
            d["territoriales"] += 1

    return {
        "_meta": {
            "generado_por": "scripts/catalogo_ia.py",
            "base": "datos/catalogo.json + visor-inventario.js (const CAPAS)",
            "capas": len(capas),
            "grupos": grupos,
            "con_clave_territorial": sum(1 for c in capas if c["clave_territorial"]),
            "sin_catalogo": [c["id"] for c in capas if not c["en_catalogo"]],
            "vetadas": [c["id"] for c in capas if c["licencia"] == "no"],
        },
        "capas": capas,
    }


def main() -> int:
    if not os.path.exists(CATALOGO):
        print("falta datos/catalogo.json: ejecuta antes scripts/catalogo.py")
        return 1
    d = construir()
    m = d["_meta"]
    if "--probar" not in sys.argv:
        with open(SALIDA, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"capas: {m['capas']} · con clave territorial: {m['con_clave_territorial']}")
    for g, v in sorted(m["grupos"].items(), key=lambda x: -x[1]["capas"]):
        print(f"  {g:18s} {v['capas']:3d} capas · {v['kb']:8.0f} KB · {v['territoriales']:2d} territoriales")
    if m["sin_catalogo"]:
        print("sin ficha en el catálogo:", ", ".join(m["sin_catalogo"][:8]))
    if m["vetadas"]:
        print("licencia restringida:", ", ".join(m["vetadas"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
