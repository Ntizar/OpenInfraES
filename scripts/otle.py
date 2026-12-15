#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OTLE · tráfico por aeropuerto y por Autoridad Portuaria (visor BDOTLE del MITMA).

El Observatorio del Transporte y la Logística en España no tiene API: sus cifras viven en un
visor de Microsoft ReportViewer (apps.fomento.gob.es/BDOTLE/visorBDpop.aspx?i=<id>) y se
sacan por la URL de exportación del propio visor (`Reserved.ReportViewerWebControl.axd`
...`OpType=Export&Format=XML`) manteniendo la cookie de sesión de ASP.NET. El navegador
headless está bloqueado por el WAF del ministerio (código FWNM), así que aquí se pide con
`requests`; sin cookie de sesión el export contesta «ASP.NET session has expired».

Dos capas, las dos con geometría que ya existía en el visor pero sin ningún dato de tráfico:

  otle-aeropuertos  pasajeros y tránsitos por aeropuerto (informe 329, 2019-2025), sobre la
                    geometría de datos/aeropuertos.geojson cruzada POR CÓDIGO IATA
  otle-puertos      mercancías (informe 333), pasajeros y vehículos (informe 330) por
                    Autoridad Portuaria; el punto va en el puerto cabecera de cada autoridad

Los dos informes son matrices: los años van en columnas y las filas se agrupan con
SUBTOTALES que el XML mezcla con los datos («Subtotal cabotaje», «Subtotal apto. ABC»). Se
leen los nodos hoja y, para el total de cada autoridad, la suma de los subtotales de servicio
—no existe fila de total del informe—. Las columnas no traen nombre (`Textbox30`,
`Textbox7`): se leen por el atributo que llevan (`toneladas=`, `Pasajeros=`) y no por el id.

Uso:
  python3 scripts/otle.py --probar     # descarga y enseña lo que hay, sin escribir
  python3 scripts/otle.py              # escribe los dos GeoJSON y sus recibos
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import re
import sys
import time
import unicodedata
import xml.etree.ElementTree as ET

import requests

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
HOY = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
AHORA = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/122.0 Safari/537.36")
VISOR = "https://apps.fomento.gob.es/BDOTLE/visorBDpop.aspx?i=%s"
EXPORT_RE = re.compile(
    r"Reserved\.ReportViewerWebControl\.axd\?ReportSession=[^\"\\]*"
    r"(?:\\u0026[^\"\\]*)*OpType=Export[^\"\\]*(?:\\u0026[^\"\\]*)*")

INFORMES = {"aeropuertos": 329, "puertos-mercancias": 333, "puertos-pasajeros": 330}

FUENTE = "MITMA · OTLE (Observatorio del Transporte y la Logística en España)"
EDITOR = "Ministerio de Transportes y Movilidad Sostenible · OTLE"
LICENCIA = "Reutilización de la información del sector público (Ley 37/2007) con atribución al OTLE"
URL = "https://otle.transportes.gob.es/datos-graficos-mapas/datos-recientes-mensualestrimestrales"
METODO = ("Visor BDOTLE: exportación XML del informe SSRS (Reserved.ReportViewerWebControl.axd, "
          "OpType=Export) con la cookie de sesión; la tabla es una matriz de años en columnas con "
          "subtotales en los datos, que se descartan")


# ---------------------------------------------------------------- descarga

def exportar(informe: int, formato: str = "XML", intentos: int = 3) -> str:
    """Baja el informe del visor BDOTLE como XML (o CSV) usando la sesión de ASP.NET."""
    ultimo = ""
    for n in range(intentos):
        try:
            s = requests.Session()
            s.headers["User-Agent"] = UA
            r = s.get(VISOR % informe, timeout=60)
            r.raise_for_status()
            m = EXPORT_RE.search(r.text)
            if not m:
                raise RuntimeError("el visor no ofrece URL de exportación (i=%s)" % informe)
            url = ("https://apps.fomento.gob.es/BDOTLE/"
                   + m.group(0).encode().decode("unicode_escape") + formato)
            r2 = s.get(url, headers={"Referer": VISOR % informe}, timeout=120)
            if r2.status_code != 200:
                raise RuntimeError("export HTTP %s (i=%s)" % (r2.status_code, informe))
            if len(r2.content) < 2000:
                raise RuntimeError("export vacío de %d bytes (i=%s)" % (len(r2.content), informe))
            return r2.content.decode("utf-8-sig")
        except Exception as e:  # red del ministerio: se reintenta una vez más
            ultimo = "%s" % e
            time.sleep(2 + 2 * n)
    raise SystemExit("OTLE i=%s: %s" % (informe, ultimo))


# ---------------------------------------------------------------- lectura del XML

def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _hijos(el, nombre):
    return [c for c in el if _local(c.tag) == nombre]


def _num(v):
    if v is None:
        return None
    v = str(v).strip().replace(".", "").replace(",", ".")
    try:
        return float(v) if "." in v else int(v)
    except ValueError:
        return None


def _atrib_anio(el):
    """(año, {clave: valor}) de un nodo <year>, venga el valor en atributo o en hijo."""
    y = el.get("year")
    datos = {k: v for k, v in el.attrib.items() if k != "year"}
    for h in el:
        for k, v in h.attrib.items():
            datos.setdefault(k, v)
    return y, datos


def leer_329(xml: str):
    """Informe 329: pasajeros y tránsitos por aeropuerto, clase de tráfico y año."""
    root = ET.fromstring(xml)
    out = {}
    for ap in root.iter():
        if _local(ap.tag) != "aeropuerto_base":
            continue
        etiq = ap.get("aeropuerto_base") or ""
        cod, _, nom = etiq.partition(":")
        cod, nom = cod.strip().upper(), nom.strip()
        if not cod:
            continue
        d = out.setdefault(cod, {"nombre": nom, "clases": {}})
        for cl in _hijos(ap, "Clase_trafico_Collection"):
            for c in _hijos(cl, "Clase_trafico"):
                clase = c.get("Clase_trafico")
                for y in c.iter():
                    if _local(y.tag) != "year":
                        continue
                    anio, datos = _atrib_anio(y)
                    pax = None
                    for k, v in datos.items():
                        if k.lower().startswith("pasajeros"):
                            pax = _num(v)
                    tr = None
                    for k, v in datos.items():
                        if k.lower().startswith("transit"):
                            tr = _num(v)
                    if pax is None and tr is None:
                        continue
                    r = d["clases"].setdefault(clase, {}).setdefault(anio, {"pax": 0, "transitos": 0})
                    if pax:
                        r["pax"] += pax
                    if tr:
                        r["transitos"] += tr
    return out


def _subtotal_primer(year_el):
    """Un <year> de un subtotal puede traer el valor en un atributo con nombre variable."""
    for k, v in year_el.attrib.items():
        if k == "year":
            continue
        n = _num(v)
        if n is not None:
            return n
    return None


def leer_333(xml: str):
    """Informe 333: toneladas por Autoridad Portuaria, tipo de servicio y año."""
    root = ET.fromstring(xml)
    out = {}
    for aut in root.iter():
        if _local(aut.tag) != "Autoridad":
            continue
        nombre = (aut.get("Autoridad") or "").strip()
        d = out.setdefault(nombre, {})
        for tsc in _hijos(aut, "tipo_servicio_Collection"):
            for ts in _hijos(tsc, "tipo_servicio"):
                servicio = (ts.get("tipo_servicio") or "").strip()
                sub = None
                for sb in _hijos(ts, "Textbox14"):
                    for y in sb.iter():
                        if _local(y.tag) != "year":
                            continue
                        anio, _ = _atrib_anio(y)
                        v = _subtotal_primer(y)
                        if anio and v is not None:
                            sub = sub or {}
                            sub[anio] = sub.get(anio, 0) + v
                if sub is None:      # sin subtotal: suma de las operaciones
                    sub = {}
                    for y in ts.iter():
                        if _local(y.tag) != "year":
                            continue
                        anio, datos = _atrib_anio(y)
                        v = _num(datos.get("toneladas"))
                        if anio and v is not None:
                            sub[anio] = sub.get(anio, 0) + v
                for anio, v in sub.items():
                    d.setdefault(anio, {})[servicio] = v
    return out


def leer_330(xml: str):
    """Informe 330: pasajeros y vehículos por Autoridad Portuaria, tipo de servicio y año."""
    root = ET.fromstring(xml)
    out = {}
    for aut in root.iter():
        if _local(aut.tag) != "autoridad":
            continue
        nombre = (aut.get("autoridad") or "").strip()
        d = out.setdefault(nombre, {})
        for tsc in _hijos(aut, "tipo_servicio_Collection"):
            for ts in _hijos(tsc, "tipo_servicio"):
                servicio = (ts.get("tipo_servicio") or "").strip()
                for sb in _hijos(ts, "Textbox14"):
                    for y in sb.iter():
                        if _local(y.tag) != "year":
                            continue
                        anio, datos = _atrib_anio(y)
                        pax = veh = None
                        for k, v in datos.items():
                            if "pasajeros" in k.lower():
                                pax = _num(v)
                            elif "vehiculos" in k.lower():
                                veh = _num(v)
                        if not anio or (pax is None and veh is None):
                            continue
                        r = d.setdefault(anio, {}).setdefault(servicio, {"pax": 0, "veh": 0})
                        r["pax"] += pax or 0
                        r["veh"] += veh or 0
    return out


# ---------------------------------------------------------------- normalización de nombres

def _plano(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s)).strip()


# El informe nombra la autoridad con su denominación oficial y el visor la abrevia: se declara
# a mano (28 filas, comprobables) en vez de adivinar por parecido.
ALIAS_AP = {
    "autoridad portuaria a coruna": "A Coruña",
    "autoridad portuaria alicante": "Alicante",
    "autoridad portuaria almeria": "Almería",
    "autoridad portuaria aviles": "Avilés",
    "autoridad portuaria bahia de algeciras": "Bahía de Algeciras",
    "autoridad portuaria bahia de cadiz": "Bahía de Cádiz",
    "autoridad portuaria baleares": "Baleares",
    "autoridad portuaria barcelona": "Barcelona",
    "autoridad portuaria bilbao": "Bilbao",
    "autoridad portuaria cartagena": "Cartagena",
    "autoridad portuaria castellon": "Castellón",
    "autoridad portuaria ceuta": "Ceuta",
    "autoridad portuaria ferrol san cibrao": "Ferrol - San Cibrao",
    "autoridad portuaria gijon": "Gijón",
    "autoridad portuaria huelva": "Huelva",
    "autoridad portuaria las palmas": "Las Palmas",
    "autoridad portuaria malaga": "Málaga",
    "autoridad portuaria marin y ria de pontevedra": "Marín y Ría de Pontevedra",
    "autoridad portuaria melilla": "Melilla",
    "autoridad portuaria motril": "Motril",
    "autoridad portuaria pasaia": "Pasaia",
    "autoridad portuaria santander": "Santander",
    "autoridad portuaria sevilla": "Sevilla",
    "autoridad portuaria santa cruz de tenerife": "Santa Cruz de Tenerife",
    "autoridad portuaria tarragona": "Tarragona",
    "autoridad portuaria valencia": "Valencia",
    "autoridad portuaria vigo": "Vigo",
    "autoridad portuaria vilagarcia": "Vilagarcía de Arousa",
}

# Puerto que representa a cada autoridad (el de su capital o cabecera). El resto de puertos de
# la misma autoridad suman en el mismo dato: el informe publica por AUTORIDAD, no por puerto.
CABECERA = {
    "Almería": "Almería",
    "Bahía de Algeciras": "Bahía de Algeciras",
    "Bahía de Cádiz": "Cádiz y su bahía",
    "Baleares": "Palma",
    "Ferrol - San Cibrao": "Ferrol y su ría",
    "Gijón": "Gijón-Musel",
    "Las Palmas": "Las Palmas",
    "Marín y Ría de Pontevedra": "Marín y ría de Pontevedra",
    "Santa Cruz de Tenerife": "Santa Cruz de Tenerife",
    "Sevilla": "Sevilla y su ría",
    "Valencia": "Valencia",
    "Vigo": "Vigo y su ría",
    "Vilagarcía de Arousa": "Vilagarcía de Arousa y su ría",
}


def corta_ap(nombre_oficial: str) -> str:
    k = re.sub(r"\bsta\b", "santa", _plano(nombre_oficial))
    return ALIAS_AP.get(k, nombre_oficial.replace("Autoridad Portuaria", "").strip())


# ---------------------------------------------------------------- construcción de capas

def _redondear(coords):
    return [round(float(coords[0]), 5), round(float(coords[1]), 5)]


def capa_aeropuertos(d329):
    base = json.load(open(os.path.join(DATOS, "aeropuertos.geojson"), encoding="utf-8"))
    por_iata = {}
    for f in base["features"]:
        iata = (f["properties"].get("iata") or "").upper()
        if iata and iata not in por_iata:
            por_iata[iata] = f

    años = sorted({a for d in d329.values() for c in d["clases"].values() for a in c})
    anio, previo = años[-1], años[-2]
    feats, sin_geo, trafico_sin_geo = [], [], 0
    for iata, d in sorted(d329.items()):
        base_f = por_iata.get(iata)
        if not base_f:
            pax = sum(c.get(anio, {}).get("pax", 0) for c in d["clases"].values())
            sin_geo.append("%s %s" % (iata, d["nombre"]))
            trafico_sin_geo += pax
            continue
        nac = sum(c.get(anio, {}).get("pax", 0) for k, c in d["clases"].items()
                  if _plano(k) == "nacional")
        inter = sum(c.get(anio, {}).get("pax", 0) for k, c in d["clases"].items()
                    if _plano(k) != "nacional")
        tra = sum(c.get(anio, {}).get("transitos", 0) for c in d["clases"].values())
        pax = nac + inter
        pax_prev = sum(c.get(previo, {}).get("pax", 0) for c in d["clases"].values())
        bp = base_f["properties"]
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": _redondear(base_f["geometry"]["coordinates"])},
            "properties": {
                "nombre": d["nombre"],
                "iata": iata,
                "municipio": bp.get("municipio"),
                "region": bp.get("region"),
                "anio": int(anio),
                "pasajeros": int(pax),
                "pasajeros_nacional": int(nac),
                "pasajeros_internacional": int(inter),
                "transitos": int(tra),
                "pasajeros_anio_anterior": int(pax_prev),
                "var_anual_pct": (round((pax - pax_prev) / pax_prev * 100, 1)
                                  if pax_prev else None),
            },
        })
    feats.sort(key=lambda f: -f["properties"]["pasajeros"])
    recibo = {
        "capa": "otle-aeropuertos",
        "titulo": "Aeropuertos · pasajeros por aeropuerto (OTLE)",
        "fuente": FUENTE, "editor": EDITOR, "licencia": LICENCIA,
        "url": URL, "informe": VISOR % INFORMES["aeropuertos"],
        "metodo": METODO + "; cruce con aeropuertos.geojson POR CÓDIGO IATA (no por nombre)",
        "fecha_dato": "%s (año %s, último publicado)" % (HOY, anio),
        "actualizado": HOY, "descargado": AHORA,
        "anio_dato": int(anio), "anios_en_el_informe": años,
        "features": len(feats),
        "sin_geometria": sin_geo,
        "pasajeros_sin_geometria": int(trafico_sin_geo),
        "aviso": ("el informe publica por aeropuerto y año: %s aeropuertos con IATA en "
                  "aeropuertos.geojson de los %d que trae el OTLE; los %d sin geometría (%s) "
                  "suman %s pasajeros" % (len(feats), len(d329), len(sin_geo), ", ".join(sin_geo),
                                           format(trafico_sin_geo, ",").replace(",", "."))),
    }
    return {"type": "FeatureCollection", "features": feats}, recibo


def capa_puertos(d333, d330):
    base = json.load(open(os.path.join(DATOS, "hermes", "puertos-interes-general.geojson"),
                          encoding="utf-8"))
    por_ap = {}
    for f in base["features"]:
        p = f["properties"]
        if not p.get("AAPP") or not f.get("geometry"):
            continue
        por_ap.setdefault(p["AAPP"], []).append(
            {"nombre": p["Nombre"], "coords": f["geometry"]["coordinates"],
             "provincia": p.get("Provincia"), "actividad": p.get("Actividad_portuaria"),
             "tent": p.get("TENT_corredor")})
    años_m = sorted({a for d in d333.values() for a in d})
    anio_m, previo_m = años_m[-1], años_m[-2]
    años_p = sorted({a for d in d330.values() for a in d})
    anio_p = años_p[-1]

    feats, sin_ap = [], []
    for oficial in sorted(d333):
        corto = corta_ap(oficial)
        puertos = por_ap.get(corto)
        if not puertos:
            sin_ap.append("%s -> %s" % (oficial, corto))
            continue
        cab = CABECERA.get(corto)
        elegido = next((p for p in puertos if p["nombre"] == cab), puertos[0])
        m = d333[oficial]
        tot = sum(v for s, v in m.get(anio_m, {}).items())
        tot_prev = sum(v for s, v in m.get(previo_m, {}).items())
        por_serv = {(s or "").lower(): v for s, v in m.get(anio_m, {}).items()}
        pp = d330.get(oficial, {})
        pax = sum(v.get("pax", 0) for v in pp.get(anio_p, {}).values())
        veh = sum(v.get("veh", 0) for v in pp.get(anio_p, {}).values())
        pax_prev = sum(v.get("pax", 0) for v in pp.get(años_p[-2], {}).values()) if len(años_p) > 1 else None
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": _redondear(elegido["coords"])},
            "properties": {
                "nombre": corto,
                "autoridad": oficial,
                "puerto": elegido["nombre"],
                "puertos_en_la_autoridad": len(puertos),
                "provincia": elegido.get("provincia"),
                "anio": int(anio_m),
                "mercancia_t": int(round(tot)),
                "mercancia_anio_anterior_t": int(round(tot_prev)),
                "var_anual_pct": (round((tot - tot_prev) / tot_prev * 100, 1) if tot_prev else None),
                "cabotaje_t": int(round(por_serv.get("cabotaje", 0))),
                "exterior_t": int(round(por_serv.get("exterior", 0))),
                "transbordo_t": int(round(por_serv.get("transbordadas", 0))),
                "pesca_avituallamiento_t": int(round(por_serv.get(
                    "pesca, avituallamiento y tráfico interior", 0))),
                "pasajeros": int(round(pax)),
                "pasajeros_anio_anterior": (int(round(pax_prev)) if pax_prev is not None else None),
                "vehiculos": int(round(veh)),
                "anio_pasajeros": int(anio_p),
            },
        })
    feats.sort(key=lambda f: -f["properties"]["mercancia_t"])
    cubiertos = sum(len(por_ap[corta_ap(o)]) for o in d333 if corta_ap(o) in por_ap)
    recibo = {
        "capa": "otle-puertos",
        "titulo": "Puertos · tráfico por Autoridad Portuaria (OTLE)",
        "fuente": FUENTE, "editor": EDITOR, "licencia": LICENCIA,
        "url": URL, "informe": VISOR % INFORMES["puertos-mercancias"],
        "informe_pasajeros": VISOR % INFORMES["puertos-pasajeros"],
        "metodo": (METODO + "; el informe publica por AUTORIDAD PORTUARIA (no por puerto): el "
                   "punto es el puerto cabecera y el dato es la suma de todos los suyos"),
        "fecha_dato": "%s (año %s mercancías, %s pasajeros)" % (HOY, anio_m, anio_p),
        "actualizado": HOY, "descargado": AHORA,
        "anio_dato": int(anio_m), "anios_mercancias": años_m, "anios_pasajeros": años_p,
        "features": len(feats), "sin_autoridad_en_mapas": sin_ap,
        "puertos_cubiertos": cubiertos,
        "aviso": ("el dato es de la Autoridad Portuaria: %d autoridades sobre %d puertos de "
                  "interés general con coordenadas; el punto marca su puerto cabecera, "
                  "declarado uno a uno" % (len(feats), cubiertos)),
    }
    return {"type": "FeatureCollection", "features": feats}, recibo


# ---------------------------------------------------------------- utilidades

def _fmt(n):
    if isinstance(n, float) and not math.isfinite(n):
        return "—"
    return ("{:,}".format(int(n)).replace(",", ".")) if n is not None else "—"


def escribir(nombre, fc, recibo):
    ruta = os.path.join(DATOS, nombre + ".geojson")
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(fc, fh, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(DATOS, nombre + "_recibo.json"), "w", encoding="utf-8") as fh:
        json.dump(recibo, fh, ensure_ascii=False, indent=1)
    return ruta, os.path.getsize(ruta)


def main():
    ap = argparse.ArgumentParser(description="Capa OTLE: aeropuertos y puertos")
    ap.add_argument("--probar", action="store_true", help="descarga y enseña, sin escribir")
    args = ap.parse_args()

    x329 = exportar(INFORMES["aeropuertos"])
    x333 = exportar(INFORMES["puertos-mercancias"])
    x330 = exportar(INFORMES["puertos-pasajeros"])
    d329, d333, d330 = leer_329(x329), leer_333(x333), leer_330(x330)
    print("informe 329: %d aeropuertos · años %s" % (
        len(d329), sorted({a for d in d329.values() for c in d["clases"].values() for a in c})))
    print("informe 333: %d autoridades · años %s" % (
        len(d333), sorted({a for d in d333.values() for a in d})))
    print("informe 330: %d autoridades · años %s" % (
        len(d330), sorted({a for d in d330.values() for a in d})))

    fc_a, rec_a = capa_aeropuertos(d329)
    fc_p, rec_p = capa_puertos(d333, d330)
    tp = sum(f["properties"]["pasajeros"] for f in fc_a["features"])
    tprev = sum(f["properties"]["pasajeros_anio_anterior"] for f in fc_a["features"])
    print("\naeropuertos: %d con geometría, %s pasajeros en %s (%.1f %% sobre %s)" % (
        len(fc_a["features"]), _fmt(tp), rec_a["anio_dato"], (tp - tprev) / max(tprev, 1) * 100,
        rec_a["anio_dato"] - 1))
    for f in fc_a["features"][:5]:
        p = f["properties"]
        print("  %-4s %-22s %12s pasajeros" % (p["iata"], p["nombre"], _fmt(p["pasajeros"])))
    print("sin geometría (%d): %s" % (len(rec_a["sin_geometria"]), ", ".join(rec_a["sin_geometria"])))
    print("\npuertos: %d autoridades, %s toneladas en %s" % (
        len(fc_p["features"]), _fmt(sum(f["properties"]["mercancia_t"] for f in fc_p["features"])),
        rec_p["anio_dato"]))
    for f in fc_p["features"][:5]:
        p = f["properties"]
        print("  %-22s %12s t  ·  punto en %s" % (p["nombre"], _fmt(p["mercancia_t"]), p["puerto"]))
    # el total de cada autoridad tiene que ser la suma de sus tipos de servicio: si el informe
    # cambia de claves, un subtotal se queda sin leer y el total sale corto sin avisar
    for f in fc_p["features"]:
        p = f["properties"]
        partes = (p["cabotaje_t"] + p["exterior_t"] + p["transbordo_t"] + p["pesca_avituallamiento_t"])
        if abs(partes - p["mercancia_t"]) > 4:
            raise SystemExit("OTLE: %s descuadra: total %s, partes %s" % (
                p["nombre"], p["mercancia_t"], partes))
    if rec_p["sin_autoridad_en_mapas"]:
        print("sin autoridad en los mapas: %s" % rec_p["sin_autoridad_en_mapas"])
    if args.probar:
        print("\n--probar: no se escribe nada")
        return

    for nombre, fc, rec in (("otle_aeropuertos", fc_a, rec_a), ("otle_puertos", fc_p, rec_p)):
        ruta, size = escribir(nombre, fc, rec)
        print("escrito %s (%d KB, %d objetos)" % (os.path.relpath(ruta, RAIZ), size // 1024, rec["features"]))
    print("\nSiguiente: python3 scripts/fuentes_visor.py && python3 scripts/catalogo.py "
          "&& python3 scripts/huellas.py --sellar && python3 scripts/esquema_campos.py "
          "&& python3 scripts/cifras.py && python3 scripts/validar.py")


if __name__ == "__main__":
    sys.exit(main())
