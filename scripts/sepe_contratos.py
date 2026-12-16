#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contratos registrados por municipio en el año (SEPE), por CÓDIGO INE.

El paro registrado dice cuánta gente buscan empleo; los contratos dicen cuánto empleo se firma.
El SEPE los publica por municipio y mes desde 2007, en CSV:
  https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/
      Contratos_por_municipios_<año>_csv.csv
9,6 MB por año, una fila por mes y municipio, con total, tipo de contrato y sector.

Trampa de la fuente: **«<5» es secreto estadístico**, no un cinco (pasa en el 23 % de las filas
del total). Se deja sin dato, nunca como 0. Por eso el total anual lleva `contratos_meses` (cuántos
de los 12 meses traen número): si faltan meses, la cifra es el MÍNIMO conocido, y así se dice en
la capa y en el chat («al menos N contratos»).

Se toma el último año COMPLETO (12 meses). Si el año en curso aún está a medias, se usa el
anterior y se dice en el recibo.

Escribe:
  datos/contratos_municipal.geojson     punto en el centro del bbox municipal
  datos/contratos_municipal_recibo.json recibo para Fuentes del visor
  datos/sepe/contratos_municipal.json   {municipios: {cod_ine: {...}}}

    python3 scripts/sepe_contratos.py
    python3 scripts/sepe_contratos.py --solo-capas
"""
import collections
import csv
import io
import json
import os
import sys
import time
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "sepe")
CACHE = os.path.expanduser("~/.cache/openinfraes-sepe")
UA = "OpenInfraES/1.0 (datos abiertos; contacto davidantizar.com)"
BASE = ("https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/"
        "datos/Contratos_por_municipios_{anyo}_csv.csv")

ORDEN = ["contratos", "contratos_meses", "contratos_1000_hab", "anyo_contratos"]
APLICAR = ["contratos", "contratos_meses", "anyo_contratos"]


def descarga_texto(anyo):
    """Texto del CSV del año (en caché la descarga, 9,6 MB), o None si no está publicado."""
    os.makedirs(CACHE, exist_ok=True)
    destino = os.path.join(CACHE, "contratos_%d.csv" % anyo)
    if not (os.path.exists(destino) and os.path.getsize(destino) > 1_000_000):
        req = urllib.request.Request(BASE.format(anyo=anyo), headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=300) as r, open(destino + ".tmp", "wb") as f:
                while True:
                    trozo = r.read(1 << 20)
                    if not trozo:
                        break
                    f.write(trozo)
        except Exception as e:
            print("  %d: %s" % (anyo, e), flush=True)
            return None
        os.replace(destino + ".tmp", destino)
    with open(destino, encoding="latin-1") as f:
        return f.read()


def numero(v):
    """«<5» es secreto estadístico del SEPE, no un cinco. Sin dato, no cero."""
    v = (v or "").strip()
    if not v or v.startswith("<"):
        return None
    try:
        return int(v.replace(".", ""))
    except ValueError:
        return None


def lee(texto):
    """{cod_ine: {meses: set, contratos: suma conocida, lote: (nombre, provincia)}}."""
    agg = collections.defaultdict(lambda: {"contratos": 0, "meses": set(),
                                           "nombre": "", "provincia": ""})
    cab = None
    for fila in csv.reader(io.StringIO(texto), delimiter=";"):
        if cab is None:
            if fila and any("Código mes" in c for c in fila):
                cab = [c.strip() for c in fila]
            continue
        if not fila or len(fila) < len(cab):
            continue
        f = dict(zip(cab, [c.strip() for c in fila]))
        cod = f.get("Codigo Municipio") or ""
        if len(cod) != 5 or not cod.isdigit():
            continue                       # agregados provinciales/autonómicos
        mes = f.get("Código mes") or ""
        if len(mes) != 6:
            continue
        a = agg[cod]
        a["nombre"] = f.get("Municipio") or a["nombre"]
        a["provincia"] = f.get("Provincia") or a["provincia"]
        t = numero(f.get("Total Contratos"))
        if t is not None:
            a["contratos"] += t
            a["meses"].add(mes)
    return agg


def main():
    aplicar = "--solo-capas" not in sys.argv
    t0 = time.time()
    os.makedirs(SALIDA, exist_ok=True)
    anyo_actual = int(time.strftime("%Y", time.gmtime()))

    # el último año con los 12 meses completos
    anyo, agg, url_usada = None, None, None
    for y in (anyo_actual, anyo_actual - 1):
        texto = descarga_texto(y)
        if not texto:
            continue
        a = lee(texto)
        meses = set()
        for v in a.values():
            meses |= v["meses"]
        print("  %d: %d municipios · %d meses con dato" % (y, len(a), len(meses)), flush=True)
        if len(meses) >= 12:
            anyo, agg, url_usada = y, a, BASE.format(anyo=y)
            break
    if not anyo:
        print("no hay ningún año completo en el SEPE", flush=True)
        return 1

    gj = json.load(open(os.path.join(DATOS, "municipios.geojson"), encoding="utf-8"))
    base, xy = {}, {}
    for f in gj["features"]:
        p = f.get("properties") or {}
        cod = str(p.get("cod_ine") or "")
        coords = (f.get("geometry") or {}).get("coordinates")
        if not cod or not coords:
            continue
        xs, ys = [], []

        def recorre(c):
            if isinstance(c, (list, tuple)) and c and isinstance(c[0], (int, float)):
                xs.append(c[0]); ys.append(c[1])
            elif isinstance(c, (list, tuple)):
                for z in c:
                    recorre(z)

        recorre(coords)
        if xs:
            xy[cod] = [round((min(xs) + max(xs)) / 2, 5), round((min(ys) + max(ys)) / 2, 5)]
            base[cod] = {"nombre": p.get("nombre"),
                         "provincia_nombre": p.get("provincia_nombre"),
                         "poblacion": p.get("poblacion")}
    del gj

    muni = {}
    for cod, a in agg.items():
        d = {"anyo_contratos": anyo, "contratos_meses": len(a["meses"])}
        # 0 contratos con meses sin dato no es «0 contratos»: el año real es desconocido (0 a 4
        # por cada mes callado), mejor sin dato que un cero engañoso
        if a["meses"] and (a["contratos"] > 0 or len(a["meses"]) == 12):
            d["contratos"] = a["contratos"]
        pob = (base.get(cod) or {}).get("poblacion")
        if d.get("contratos") is not None and isinstance(pob, (int, float)) and pob > 0:
            d["contratos_1000_hab"] = int(round(d["contratos"] * 1000.0 / pob))
        muni[cod] = d

    puntos = []
    for cod, d in muni.items():
        if cod not in xy:
            continue
        p = {"cod_ine": cod, "municipio": base[cod]["nombre"],
             "provincia": base[cod]["provincia_nombre"]}
        p.update({k: d[k] for k in ORDEN if k in d})
        puntos.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": xy[cod]},
                       "properties": p})
    ruta = os.path.join(DATOS, "contratos_municipal.geojson")
    with open(ruta + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": puntos}, f,
                  ensure_ascii=False, separators=(",", ":"))
    os.replace(ruta + ".tmp", ruta)

    tot = sum(d.get("contratos") or 0 for d in muni.values())
    completos = sum(1 for d in muni.values() if d["contratos_meses"] == 12)
    print("  contratos_municipal.geojson: %d puntos · %.2f MB · total conocido %s · %d con 12 meses"
          % (len(puntos), os.path.getsize(ruta) / 1e6, f"{tot:,}", completos), flush=True)

    recibo = {
        "capa": "contratos-registrados",
        "titulo": "Contratos registrados por municipio (%d)" % anyo,
        "fuente": "SEPE", "editor": "SEPE · datos abiertos",
        "licencia": "Reutilización Ley 37/2007",
        "url": url_usada, "origen": "fichero",
        "metodo": ("CSV anual del SEPE «Contratos por municipios» (una fila por mes y municipio): "
                   "se suma el total de los 12 meses; los valores «<5» son secreto estadístico y "
                   "se dejan sin dato; contratos por 1.000 habitantes con el padrón de la capa "
                   "municipal; punto en el centro del bbox municipal"),
        "actualizado": "%d" % anyo, "descargado": time.strftime("%Y-%m-%d", time.gmtime()),
        "features": len(puntos), "bytes": os.path.getsize(ruta),
    }
    with open(os.path.join(DATOS, "contratos_municipal_recibo.json"), "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)

    salida = {
        "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "fuente": "SEPE · contratos registrados por municipio",
        "url": url_usada, "anyo": anyo,
        "definiciones": {
            "contratos": "Contratos registrados en el año (suma de los meses con dato; si "
                         "contratos_meses < 12 es el mínimo conocido: «<5» es secreto estadístico)",
            "contratos_meses": "Meses del año con dato publicado (0-12)",
            "contratos_1000_hab": "Contratos del año por cada 1.000 habitantes del padrón",
            "anyo_contratos": "Año de los contratos",
        },
        "municipios": muni,
    }
    ruta_j = os.path.join(SALIDA, "contratos_municipal.json")
    with open(ruta_j + ".tmp", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(ruta_j + ".tmp", ruta_j)

    if aplicar:
        ruta_m = os.path.join(DATOS, "municipios.geojson")
        gj = json.load(open(ruta_m, encoding="utf-8"))
        puestos = 0
        for f in gj["features"]:
            p = f["properties"]
            d = muni.get(str(p.get("cod_ine") or ""))
            if not d:
                continue
            for c in APLICAR:
                if c in d:
                    p[c] = d[c]
                    puestos += 1
        with open(ruta_m + ".tmp", "w", encoding="utf-8") as f:
            json.dump(gj, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(ruta_m + ".tmp", ruta_m)
        print("  municipios.geojson: %d campos puestos" % puestos, flush=True)
        sys.path.insert(0, os.path.join(RAIZ, "scripts"))
        from partir import partir
        partir("municipios", "municipios.geojson", "provincia", "provincia_nombre")
        rec = os.path.join(DATOS, "municipios_recibo.json")
        if os.path.exists(rec):
            with open(rec, encoding="utf-8") as f:
                rr = json.load(f)
            enr = rr.get("enriquecido") or {}
            campos = list(dict.fromkeys((enr.get("campos") or []) + APLICAR))
            fuentes = list(enr.get("fuentes") or [])
            f_sepe = "SEPE · contratos registrados (%d)" % anyo
            if f_sepe not in fuentes:
                fuentes.append(f_sepe)
            rr["enriquecido"] = {
                "por": "scripts/ine_perfil_municipal.py + scripts/sepe_paro.py + "
                       "scripts/dgt_municipal.py + scripts/deuda_municipal.py + "
                       "scripts/sepe_contratos.py",
                "fecha": salida["generado"], "campos": campos, "fuentes": fuentes,
                "aviso": "municipios.py regenera la capa SIN estos campos: volver a lanzar "
                         "ine_perfil_municipal.py, sepe_paro.py, dgt_municipal.py, "
                         "deuda_municipal.py y sepe_contratos.py después",
            }
            with open(rec, "w", encoding="utf-8") as f:
                json.dump(rr, f, ensure_ascii=False, indent=1)

    print("hecho en %.0f s" % (time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
