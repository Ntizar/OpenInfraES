#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""nueva_capa.py — la aduana de una capa antes de que entre en el visor.

Mide un GeoJSON que quieres incorporar y contesta las preguntas que si no se hace aquí se pagan
una tarde después: ¿ya existe algo igual?, ¿cuánto pesa y cuántos objetos trae?, ¿cabe en el visor
tal cual o hay que trocearlo, simplificarlo o mandarlo a WMS?, ¿por qué campo se trocea?, ¿qué
zoom mínimo le toca?, ¿qué campos y qué nombre de popup?, ¿falta su fuente o su licencia?

No escribe nada en `datos/` ni en `visor-inventario.js`: solo lee, mide y propone. El procedimiento completo
está en docs/INCORPORAR-DATOS.md.

Uso:
  python3 scripts/nueva_capa.py datos/nueva.geojson
  python3 scripts/nueva_capa.py datos/nueva.geojson --id mi-capa --grupo Transporte
  python3 scripts/nueva_capa.py datos/nueva.geojson --fuente "MITECO · WFS" --licencia "CC BY 4.0"
  python3 scripts/nueva_capa.py datos/nueva.geojson --fragmento     # objeto listo para CAPAS
  python3 scripts/nueva_capa.py datos/nueva.geojson --json          # salida para agentes
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))

# Presupuesto medido en este proyecto (ver docs/DATOS.md y docs/RENDIMIENTO-Y-DATOS.md):
# · partir.py: un fichero de 9 MB se nota (un tercio de segundo de parseo antes de pintar); troceado
#   por provincia, cada trozo son unos cientos de KB y el visor baja solo los que cortan la vista.
# · simplificar.py: líneas a ~13 m (Douglas-Peucker); 142 vías verdes: 27 MB -> 2,8 MB.
# · La mayor parte de los trozos existentes queda por debajo de 1 MB.
MAX_MB_SIN_PARTIR = 3.0      # por encima: trocear por provincia/ccaa si hay campo; si no, simplificar
MAX_MB_SIMPLE = 1.0          # por encima: simplificar líneas y coordenadas a 5 decimales
MAX_OBJETOS_SIMPLE = 40000   # muchas filas: partir o PMTiles
MAX_PUNTOS_ZOOM7 = 25000     # más que esto a zoom 7 es una alfombra: zoomMin 8
MAX_PUNTOS_ZOOM8 = 4000

CAMPOS_TERRITORIO = [
    ("provincia", "provincia"), ("provincia_nombre", "provincia"), ("prov_nombre", "provincia"),
    ("cod_prov", "provincia"), ("ine_prov", "provincia"),
    ("ccaa", "ccaa"), ("comunidad", "ccaa"), ("comunidad_autonoma", "ccaa"), ("ccaa_nombre", "ccaa"),
    ("municipio", "municipio"), ("municipio_nombre", "municipio"), ("nom_muni", "municipio"),
]
# Cajas aproximadas: España peninsular + Baleares + Canarias + Ceuta/Melilla (y una pizca de mar).
CAJAS = [(27.5, 44.6, -18.5, 4.6), (27.5, 30.0, -18.5, -13.0)]


def _leer(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict) or d.get("type") != "FeatureCollection":
        raise SystemExit("No es un FeatureCollection GeoJSON: %s" % path)
    return d


def _tipo_geom(g) -> str:
    return (g or {}).get("type", "?")


def _primer_anillo(g) -> list:
    """Puntos para medir la caja: primer punto de cada anillo o punto."""
    t = _tipo_geom(g)
    c = (g or {}).get("coordinates")
    if not c:
        return []
    if t == "Point":
        return [c]
    if t in ("MultiPoint", "LineString"):
        return c
    if t in ("MultiLineString", "Polygon"):
        return [p for anillo in c for p in anillo]
    if t == "MultiPolygon":
        return [p for poli in c for anillo in poli for p in anillo]
    return []


def medir(path: str) -> dict:
    d = _leer(path)
    feats = d.get("features") or []
    bytes_ = os.path.getsize(path)
    geoms: dict[str, int] = {}
    campos: dict[str, dict] = {}
    lat_min = lon_min = 90.0
    lat_max = lon_max = -180.0
    decimales = 0
    sin_geom = 0
    for f in feats:
        g = f.get("geometry")
        if not g:
            sin_geom += 1
            continue
        t = _tipo_geom(g)
        geoms[t] = geoms.get(t, 0) + 1
        props = f.get("properties") or {}
        for k, v in props.items():
            c = campos.setdefault(k, {"n": 0, "vacios": 0, "tipos": set(), "ejemplos": []})
            if v is None or v == "":
                c["vacios"] += 1
            else:
                c["n"] += 1
                c["tipos"].add(type(v).__name__)
                if len(c["ejemplos"]) < 3 and v not in c["ejemplos"]:
                    c["ejemplos"].append(v)
        if decimales < 6:
            for p in _primer_anillo(g):
                if not p or len(p) < 2:
                    continue
                lon, lat = p[0], p[1]
                lat_min, lat_max = min(lat_min, lat), max(lat_max, lat)
                lon_min, lon_max = min(lon_min, lon), max(lon_max, lon)
                if decimales == 0:
                    sx, sy = ("%.8f" % lon), ("%.8f" % lat)
                    decimales = max(len(sx.split(".")[1].rstrip("0")), len(sy.split(".")[1].rstrip("0")))
    en_caja = any(lat_min >= a and lat_max <= b and lon_min >= c and lon_max <= d
                  for a, b, c, d in CAJAS)
    for c in campos.values():
        c["tipos"] = sorted(c["tipos"])
    return {
        "fichero": path,
        "bytes": bytes_,
        "mb": round(bytes_ / 1e6, 2),
        "objetos": len(feats),
        "geometrias": geoms,
        "sin_geometria": sin_geom,
        "campos": campos,
        "caja": {"lat": [round(lat_min, 4), round(lat_max, 4)],
                 "lon": [round(lon_min, 4), round(lon_max, 4)]},
        "dentro_de_espana": bool(en_caja),
        "decimales": decimales,
    }


def capas_actuales() -> list[dict]:
    try:
        import cifras
        html = open(os.path.join(RAIZ, "visor-inventario.js"), encoding="utf-8").read()
        return cifras.leer_array_capas(html)
    except Exception:
        return []


def _normal(k: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", k.lower()).strip("_")


def buscar_duplicados(m: dict, capas: list[dict], cid: str | None) -> dict:
    """Tres puertas: mismo id, mismo fichero o misma pinta (mismos campos y mismo número de objetos)."""
    campos_nuevos = {_normal(k) for k in m["campos"] if m["campos"][k]["n"] > 0.8 * max(1, m["objetos"])}
    pelos = re.sub(r"[^a-z0-9]+", "_", os.path.basename(m["fichero"]).lower()).strip("_")
    pelas = []
    for c in capas:
        if cid and c.get("id") == cid:
            pelas.append(("mismo id", c.get("id"), "ya hay una capa con ese id en CAPAS"))
        fich = str(c.get("fichero") or "")
        if fich and os.path.basename(fich).lower() == os.path.basename(m["fichero"]).lower():
            pelas.append(("mismo fichero", c.get("id"), "CAPAS ya pinta " + fich))
        cm = {_normal(k) for k in (c.get("campos") or [])}
        if cm and campos_nuevos and len(cm & campos_nuevos) / max(1, len(cm | campos_nuevos)) >= 0.75:
            pelas.append(("misma pinta (campos)", c.get("id"),
                          "comparte %d de %d campos con la capa '%s'" % (
                              len(cm & campos_nuevos), len(cm | campos_nuevos), c.get("id"))))
    return {"filas": pelas, "posible": bool(pelas)}


def _campo_territorio(m: dict) -> dict | None:
    mejor = None
    for campo in m["campos"]:
        clave = _normal(campo)
        for cand, tipo in CAMPOS_TERRITORIO:
            if clave == cand:
                pct = round(100 * m["campos"][campo]["n"] / max(1, m["objetos"]))
                if pct >= 60 and (mejor is None or pct > mejor["cobertura_pct"]):
                    mejor = {"campo": campo, "tipo": tipo, "cobertura_pct": pct,
                             "ejemplos": m["campos"][campo]["ejemplos"][:2]}
    return mejor


def _campo_titulo(m: dict) -> str | None:
    for cand in ("nombre", "name", "titulo", "title", "denominacion", "etiqueta", "label", "toponimo"):
        for campo in m["campos"]:
            if _normal(campo) == cand and m["campos"][campo]["n"] > 0:
                return campo
    return None


def encaje(m: dict, capas: list[dict], cid: str | None, grupo: str | None) -> dict:
    """La recomendación de encaje en el visor: qué hay que hacerle antes de enseñarla."""
    notas, pasos, avisos = [], [], []
    ter = _campo_territorio(m)
    titulo = _campo_titulo(m)
    geo = m["geometrias"]
    hay_punto = any("Point" in k for k in geo)
    hay_linea = any("LineString" in k for k in geo)
    hay_poligono = any("Polygon" in k for k in geo)

    if hay_punto and (hay_linea or hay_poligono):
        avisos.append("geometrías mezcladas (%s): el visor pinta un tipo por capa; sepáralas en dos capas "
                      "o conviértelas al mismo tipo antes de entrar" % ", ".join(sorted(geo)))
    if m["sin_geometria"]:
        avisos.append("%d objetos sin geometría: no se pueden pintar; o se les busca punto o se descartan "
                      "declarándolo" % m["sin_geometria"])
    if not m["dentro_de_espana"]:
        avisos.append("la caja [lat %s, lon %s] se sale de España: revisa el orden de coordenadas "
                      "(GeoJSON es lon,lat) o el datum" % (m["caja"]["lat"], m["caja"]["lon"]))
    if m["decimales"] > 5:
        pasos.append("coordenadas a 5 decimales: `python3 scripts/redondear_coords.py %s`"
                     % os.path.basename(m["fichero"]))
    if m["mb"] > MAX_MB_SIMPLE or m["decimales"] > 6:
        if hay_linea or hay_poligono:
            pasos.append("simplificar a ~13 m: `python3 scripts/simplificar.py %s`" % os.path.basename(m["fichero"]))
        else:
            pasos.append("puntos densos: trocear o reducir filas; un .geojson de más de 1 MB con puntos "
                         "tarda en parsearse")

    partir = False
    if m["mb"] > MAX_MB_SIN_PARTIR or m["objetos"] > MAX_OBJETOS_SIMPLE:
        if ter:
            partir = True
            if ter["tipo"] == "municipio":
                avisos.append("el campo territorial es municipio: partir.py trocea por provincia o ccaa; "
                              "añade/quita el campo o cambia PARTIR en scripts/partir.py")
            pasos.append("trocear por %s: añade la capa a PARTIR en scripts/partir.py "
                         "(`(\"<id>\", \"<fichero>\", \"%s\", \"%s\")`) y corre `python3 scripts/partir.py`"
                         % (ter["tipo"], ter["campo"], ter["campo"]))
        else:
            avisos.append("pasa de %.1f MB o de %d objetos y no hay campo provincia/ccaa/municipio: "
                          "sin campo territorial no se puede trocear. Pide ese campo a la fuente; si no "
                          "lo hay, simplifica o pasa la capa a WMS/PMTiles" % (MAX_MB_SIN_PARTIR, MAX_OBJETOS_SIMPLE))

    # zoom y radio: las capas de puntos del visor van de 3 a 4.5 de radio; zoomDetalle entre 9 y 14.
    zoom_min, zoom_detalle, radio = 7, 11, 3.6
    if hay_punto:
        if m["objetos"] > MAX_PUNTOS_ZOOM7:
            zoom_min = 8
        if m["objetos"] > 50000:
            zoom_min = 9
        if m["objetos"] <= 2000:
            zoom_min = 8
        zoom_detalle = max(9, zoom_min + 2)
    elif hay_linea:
        zoom_min, radio = 6, None
    elif hay_poligono:
        zoom_min, radio = 6, None
    if partir:
        notas.append("troceada no cambia el zoom: el visor baja solo los trozos que cortan la vista")

    if not m["campos"]:
        avisos.append("sin propiedades: la ficha de cada objeto saldría vacía; el esquema no tendría qué describir")
    if not titulo:
        avisos.append("no veo un campo de nombre para popupTitulo (nombre/name/titulo): la lista del panel "
                      "necesita uno; declara `popupTitulo` con el campo que haga de nombre")
    return {
        "tipo": "punto" if hay_punto and not (hay_linea or hay_poligono)
                else "linea" if hay_linea and not hay_poligono
                else "poligono" if hay_poligono and not hay_linea
                else "punto" if hay_punto else "mixto",
        "partir": partir,
        "partir_por": ter["campo"] if partir and ter else None,
        "simplificar": (hay_linea or hay_poligono) and (m["mb"] > MAX_MB_SIMPLE or m["decimales"] > 6),
        "zoomMin": zoom_min, "zoomDetalle": zoom_detalle, "radio": radio,
        "popupTitulo": titulo,
        "campos": [k for k, c in m["campos"].items() if c["n"] > 0][:24],
        "territorio": ter,
        "pasos": pasos, "avisos": avisos, "notas": notas,
        "grupos_existentes": sorted({c.get("grupo") for c in capas if c.get("grupo")}),
    }


def fragmento_capas(m: dict, e: dict, cid: str, grupo: str, etiqueta: str, licencia: str) -> str:
    """Objeto listo para pegar en `const CAPAS = [...]` de visor-inventario.js."""
    campos = ", ".join('"%s"' % c for c in e["campos"][:12])
    partes = ['  { id:"%s", grupo:"%s", label:"%s", tipo:"%s", on:false,' % (cid, grupo, etiqueta, e["tipo"]),
              '    color:"#0ea5e9", fichero:"datos/%s",' % os.path.basename(m["fichero"])]
    if e.get("partir_por"):
        partes.append('    carpeta:"datos/%s",' % cid)
    if e.get("radio"):
        partes.append('    radio:%s,' % e["radio"])
    partes.append('    zoomMin:%s, zoomDetalle:%s,' % (e["zoomMin"], e["zoomDetalle"]))
    if e.get("popupTitulo"):
        partes.append('    popupTitulo:"%s",' % e["popupTitulo"])
    partes.append('    campos:[%s] }' % campos)
    return "\n".join(partes)


def informe(m: dict, capas: list[dict], cid: str | None, grupo: str | None,
           fuente: str | None, licencia: str | None, etiqueta: str | None) -> str:
    e = encaje(m, capas, cid, grupo)
    dup = buscar_duplicados(m, capas, cid)
    out = []
    out.append("# Ficha de encaje · %s" % os.path.basename(m["fichero"]))
    out.append("")
    out.append("- **Tamaño** %.2f MB · **objetos** %d · **geometría** %s" % (
        m["mb"], m["objetos"], ", ".join("%s %d" % (k, v) for k, v in sorted(m["geometrias"].items())) or "—"))
    out.append("- **Campos** %d · **dentro de España** %s · **decimales** %d" % (
        len(m["campos"]), "sí" if m["dentro_de_espana"] else "NO", m["decimales"]))
    out.append("- **Encaje** tipo=%s · zoomMin=%s · zoomDetalle=%s · radio=%s · trocear=%s%s" % (
        e["tipo"], e["zoomMin"], e["zoomDetalle"], e["radio"], "sí" if e["partir"] else "no",
        " (por %s)" % e["partir_por"] if e["partir_por"] else ""))
    out.append("- **Fuente** %s" % (fuente or "FALTA (declárala con --fuente)"))
    out.append("- **Licencia** %s" % (licencia or "FALTA (declárala con --licencia)"))
    out.append("")
    out.append("## Duplicados antes de añadir")
    if dup["posible"]:
        for motivo, otra, detalle in dup["filas"]:
            out.append("- ⚠️ **%s** con `%s`: %s — extiende esa capa en vez de duplicar" % (motivo, otra, detalle))
    else:
        out.append("- Ninguno de los %d capas del visor tiene ese id, ese fichero ni esa pinta." % len(capas))
    if e["avisos"]:
        out.append("")
        out.append("## Avisos")
        out.extend("- %s" % a for a in e["avisos"])
    if e["pasos"]:
        out.append("")
        out.append("## Antes de enseñarla (en este orden)")
        out.extend("%d. %s" % (i + 1, p) for i, p in enumerate(e["pasos"]))
    if not e["avisos"] and not e["pasos"]:
        out.append("")
        out.append("## Advertencia\n- Cabe tal cual: sin trocear ni simplificar.")
    out.append("")
    out.append("## Campos (presencia, tipo, ejemplo)")
    for k, c in sorted(m["campos"].items(), key=lambda kv: -kv[1]["n"]):
        pct = round(100 * c["n"] / max(1, m["objetos"]))
        ej = ", ".join(str(x)[:28] for x in c["ejemplos"])
        out.append("- `%s` %d %%%s%s — %s" % (k, pct, "" if len(c["tipos"]) == 1 else " · VARIOS TIPOS: " +
                                               "/".join(c["tipos"]), "", ej or "vacío"))
    if e["territorio"]:
        out.append("")
        out.append("## Troceado\n- Campo territorial: `%s` (%s, cobertura %d %% · ej. %s)" % (
            e["territorio"]["campo"], e["territorio"]["tipo"], e["territorio"]["cobertura_pct"],
            ", ".join(str(x) for x in e["territorio"]["ejemplos"])))
    out.append("")
    out.append("## Grupos existentes del visor")
    out.append(", ".join(e["grupos_existentes"]))
    out.append("")
    out.append("## Siguiente paso")
    out.append("Sigue `docs/INCORPORAR-DATOS.md`: recibo → CAPAS → fuentes_visor → esquema_campos → "
               "catalogo → cifras → validar. Nada entra si `validar.py` no sale VERDE.")
    return "\n".join(out)


def main(argv=None) -> int:
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # `| head` no es un error
    p = argparse.ArgumentParser(description="Mide un GeoJSON y propone su encaje en el visor de OpenInfraES.")
    p.add_argument("fichero")
    p.add_argument("--id", help="id de la capa en CAPAS (por defecto, del nombre del fichero)")
    p.add_argument("--grupo", help="grupo temático (por defecto, uno existente que encaje por nombre)")
    p.add_argument("--etiqueta", help="label legible de la capa")
    p.add_argument("--fuente", help="organismo y producto, p. ej. «MITECO · WFS»")
    p.add_argument("--licencia", help="licencia de la fuente, p. ej. «CC BY 4.0»")
    p.add_argument("--fragmento", action="store_true", help="imprime el objeto para CAPAS y sale")
    p.add_argument("--json", action="store_true", help="salida JSON para agentes")
    a = p.parse_args(argv)

    if not os.path.exists(a.fichero):
        raise SystemExit("No existe %s" % a.fichero)
    m = medir(a.fichero)
    capas = capas_actuales()
    cid = a.id or re.sub(r"[^a-z0-9]+", "-", os.path.splitext(os.path.basename(a.fichero))[0].lower()).strip("-")
    e = encaje(m, capas, cid, a.grupo)
    dup = buscar_duplicados(m, capas, cid)
    if a.fragmento:
        print(fragmento_capas(m, e, cid, a.grupo or "Otros", a.etiqueta or cid, a.licencia or ""))
        return 0
    if a.json:
        print(json.dumps({"id": cid, "medida": {k: v for k, v in m.items() if k != "campos"},
                          "encaje": e, "duplicados": dup,
                          "campos": {k: {"n": v["n"], "vacios": v["vacios"], "tipos": v["tipos"],
                                         "ejemplos": v["ejemplos"]} for k, v in m["campos"].items()},
                          "fragmento": fragmento_capas(m, e, cid, a.grupo or "Otros",
                                                      a.etiqueta or cid, a.licencia or "")},
                         ensure_ascii=False, indent=1))
        return 0
    print(informe(m, capas, cid, a.grupo, a.fuente, a.licencia, a.etiqueta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
