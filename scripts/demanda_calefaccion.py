#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Demanda energética residencial para calefacción por provincia (ERESEE 2020 · estudio 02).

Lee las tablas F49 (kWh/m²·año) y F50 (índice relativo a la media global) del PDF que publica
MITMA y construye una capa provincial de puntos (centroide provincial, como las capas MIVAU de la
oleada 1).

Es la base provincial del proyecto Urban3R (urban3r.es): la plataforma da además datos a escala de
edificio/municipio, pero su descarga exige registro y su servidor no respondía el 17-dic-2026.

Las dos tablas se leen con el mismo parser y se cruzan: F50 = F49 / 68,0 (media global). Si la
cuenta no cuadra, el script para: así una columna mal asignada no se publica callada.

Uso: python3 scripts/demanda_calefaccion.py [--probar]
"""
import datetime
import json
import os
import re
import shutil
import sys
import unicodedata
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

URL = ("https://cdn.mitma.gob.es/portal-web-drupal/planes_estartegicos/"
       "2_2020_aproximacion_demanda_residencial.pdf")
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "openinfraes",
                     "eresee_demanda_residencial.pdf")

BASE = "demanda_calefaccion"
TITULO = "Demanda de calefacción de las viviendas (provincia)"
FUENTE = "MITMA · ERESEE 2020"
EDITOR = "MITMA · ERESEE 2020 (estudio 02, dic-2018)"
LICENCIA = "Reutilización Ley 37/2007 · MITMA (ERESEE 2020)"
FECHA_DATO = "2018-12-01"
MEDIA_GLOBAL = 68.0
ZONAS = ("Atlántico-Norte", "Continental", "Mediterránea")

# Las 52 provincias tal como salen impresas en F49; sirve para partir los nombres pegados del PDF
# y para comprobar que no falta ni sobra ninguna.
NOMBRES = [
    "Coruña, A", "Ourense", "Girona", "Pontevedra", "León", "Barcelona", "Lugo", "Palencia",
    "Tarragona", "Asturias", "Burgos", "Balears, Illes", "Cantabria", "Araba/Álava",
    "Castellón/Castelló", "Bizkaia", "Rioja, La", "Valencia/Valéncia", "Gipuzkoa", "Navarra",
    "Alicante/Alacant", "Zamora", "Murcia", "Valladolid", "Almería", "Segovia", "Granada",
    "Soria", "Jaén", "Zaragoza", "Málaga", "Huesca", "Córdoba", "Lleida", "Cádiz", "Salamanca",
    "Sevilla", "Ávila", "Huelva", "Madrid", "Ceuta", "Guadalajara", "Melilla", "Teruel",
    "Palmas, Las", "Cáceres", "Sta. C. de Tenerife", "Toledo", "Cuenca", "Badajoz",
    "Ciudad Real", "Albacete",
]
NOMBRES_ORD = sorted(NOMBRES, key=len, reverse=True)

# nombres del estudio -> código INE de provincia (los que no coinciden con el nombre municipal)
ALIAS = {
    "Coruña, A": "15", "Araba/Álava": "01", "Rioja, La": "26", "Balears, Illes": "07",
    "Castellón/Castelló": "12", "Valencia/Valéncia": "46", "Alicante/Alacant": "03",
    "Palmas, Las": "35", "Sta. C. de Tenerife": "38",
}

NUM = re.compile(r"^(?:nd|\d+(?:,\d+)?)$")


def descargar():
    """PDF al caché local; si ya está y pesa lo que debe, no se vuelve a bajar."""
    if os.path.exists(CACHE) and os.path.getsize(CACHE) > 1_000_000:
        return CACHE
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (OpenInfraES)"})
    tmp = CACHE + ".tmp"
    with urllib.request.urlopen(req, timeout=180) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
    os.replace(tmp, CACHE)
    return CACHE


def texto_pdf(ruta):
    import pypdf
    lector = pypdf.PdfReader(ruta)
    return "\n".join(p.extract_text() or "" for p in lector.pages)


def bloque(txt, marca, fin):
    """Trozo de texto de una tabla. La primera aparición de `marca` es el índice (lleva puntos),
    la del cuerpo no; se salta la del índice."""
    for m in re.finditer(marca, txt):
        cab = txt[m.start():txt.find("\n", m.start())]
        if "...." in cab:
            continue
        j = txt.find(fin, m.start())
        if j < 0:
            raise SystemExit("no encuentro el final de %r" % marca)
        return txt[m.start():j]
    raise SystemExit("no encuentro la tabla %r" % marca)


def partir_nombres(s):
    out = []
    s = s.strip()
    while s:
        for n in NOMBRES_ORD:
            if s.startswith(n):
                out.append(n)
                s = s[len(n):].strip()
                break
        else:
            raise SystemExit("provincia no reconocida: %r" % s)
    return out


def leer_tabla(txt):
    """Filas (nombre, columna, valor). Las tres zonas van en columnas: 3 nombres -> 3 columnas;
    2 nombres -> Continental+Mediterránea una vez que Atlántico-Norte ya tiene sus 7 provincias;
    1 nombre -> Continental."""
    filas, cnt = [], [0, 0, 0]
    for linea in txt.splitlines():
        s = linea.strip()
        if not s:
            continue
        toks = s.split()
        nums = []
        while toks and NUM.match(toks[-1]):
            nums.insert(0, toks.pop())
        if not nums:
            continue
        nombres = partir_nombres(" ".join(toks))
        if len(nombres) != len(nums):
            raise SystemExit("línea incoherente: %r" % linea)
        if len(nombres) == 3:
            cols = (0, 1, 2)
        elif len(nombres) == 2:
            cols = (1, 2) if cnt[0] == 7 else (0, 1)
        elif len(nombres) == 1:
            cols = (1,)
        else:
            raise SystemExit("línea incoherente: %r" % linea)
        for n, v, c in zip(nombres, nums, cols):
            filas.append((n, c, None if v == "nd" else float(v.replace(",", "."))))
            cnt[c] += 1
    return filas, cnt


def normaliza(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", s).strip()


def mapa_codigos():
    """nombre municipal normalizado -> código INE (de municipios.geojson, 52 provincias)."""
    d = json.load(open(os.path.join(DATOS, "municipios.geojson"), encoding="utf-8"))
    m = {}
    for f in d["features"]:
        p = f["properties"]
        cod = str(p.get("provincia") or "")
        nom = p.get("provincia_nombre") or ""
        if cod and nom:
            m[normaliza(nom)] = cod
    return m


def provincias_publicadas():
    """código -> {provincia, ccaa} con los nombres de las capas MIVAU ya publicadas."""
    d = json.load(open(os.path.join(DATOS, "parque_viviendas.geojson"), encoding="utf-8"))
    por = {}
    for f in d["features"]:
        p = f["properties"]
        cod = str(p.get("cprov") or "")
        if cod:
            por[cod] = {"provincia": p["provincia"], "ccaa": p["ccaa"]}
    por.setdefault("51", {"provincia": "Ceuta", "ccaa": "Ceuta y Melilla"})
    por.setdefault("52", {"provincia": "Melilla", "ccaa": "Ceuta y Melilla"})
    return por


def main():
    probar = "--probar" in sys.argv
    ruta = descargar()
    txt = texto_pdf(ruta)

    f49, c49 = leer_tabla(bloque(txt, r"F49\.\s+Demanda", "Promedio por Zona"))
    f50, c50 = leer_tabla(bloque(txt, r"F50\.\s+Demanda", "Total por Zona Climática"))
    if c49 != [7, 25, 20] or c50 != [7, 25, 20]:
        raise SystemExit("conteo por zona inesperado: F49=%s F50=%s" % (c49, c50))
    if {n for n, _, _ in f49} != set(NOMBRES):
        raise SystemExit("la tabla F49 no trae las 52 provincias esperadas")

    rel = {n: v for n, _, v in f50}
    for n, _, v in f49:
        if (v is None) != (rel[n] is None):
            raise SystemExit("%s: F49 y F50 no coinciden en el vacío" % n)
        if v is not None and abs(round(v / MEDIA_GLOBAL, 2) - rel[n]) > 0.011:
            raise SystemExit("%s: F50 (%.2f) no es F49/68 (%.2f)" % (n, rel[n], v / MEDIA_GLOBAL))

    cod_mun = mapa_codigos()
    pubs = provincias_publicadas()
    from oleada1 import centro_provincia

    vistos, features = set(), []
    for nombre, col, val in f49:
        cod = ALIAS.get(nombre) or cod_mun.get(normaliza(nombre))
        if not cod:
            raise SystemExit("sin código INE para %r" % nombre)
        if cod in vistos:
            raise SystemExit("código repetido: %s" % cod)
        vistos.add(cod)
        info = pubs.get(cod)
        if not info:
            raise SystemExit("sin nombre publicado para %s" % cod)
        c = centro_provincia(codigo=cod)
        if not c:
            raise SystemExit("sin centroide para %s" % cod)
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": c},
            "properties": {
                "provincia": info["provincia"],
                "cprov": cod,
                "ccaa": info["ccaa"],
                "zona_climatica": ZONAS[col],
                "demanda_kwh_m2": val,
                "demanda_rel": rel[nombre],
            },
        })

    con = [f for f in features if f["properties"]["demanda_kwh_m2"] is not None]
    pos = [f for f in con if f["properties"]["demanda_kwh_m2"] > 0]
    mx = max(con, key=lambda f: f["properties"]["demanda_kwh_m2"])
    mn = min(pos, key=lambda f: f["properties"]["demanda_kwh_m2"])
    print("%s: %d provincias (%d con dato, %d a 0,0) · máx %s %.1f · mín >0 %s %.1f" % (
        BASE, len(features), len(con), len(con) - len(pos),
        mx["properties"]["provincia"], mx["properties"]["demanda_kwh_m2"],
        mn["properties"]["provincia"], mn["properties"]["demanda_kwh_m2"]))
    if probar:
        return

    geo = os.path.join(DATOS, BASE + ".geojson")
    json.dump({"type": "FeatureCollection", "features": features},
              open(geo, "w", encoding="utf-8"), ensure_ascii=False)
    ahora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    recibo = {
        "fecha": ahora,
        "descargado": ahora,
        "capa": BASE,
        "fichero": "datos/%s.geojson" % BASE,
        "titulo": TITULO,
        "fuente": FUENTE,
        "editor": EDITOR,
        "url": URL,
        "licencia": LICENCIA,
        "features": len(features),
        "fecha_dato": FECHA_DATO,
        "metodo": ("PDF ERESEE 2020 (estudio 02) tablas F49/F50 -> provincial "
                   "(centroide provincial)"),
        "nota": "posición = centroide provincial (dibujo, no sede)",
        "aviso": ("demanda media por superficie del parque residencial (no consumo real ni "
                  "demanda por vivienda); Ceuta y Melilla sin dato (nd), Canarias 0,0; "
                  "base provincial de Urban3R (urban3r.es)"),
        "bytes": os.path.getsize(geo),
    }
    json.dump(recibo, open(os.path.join(DATOS, BASE + "_recibo.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("  -> %s (%d KB)" % (geo, os.path.getsize(geo) // 1024))


if __name__ == "__main__":
    main()
