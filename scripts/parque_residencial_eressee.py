#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Demanda de calefacción por vivienda y superficie media de la vivienda (ERESEE 2020 · estudio 02).

Lee las nueve tablas de clúster × provincia del PDF de MITMA (mismo que demanda_calefaccion.py):

  F32–F34  demanda por superficie   kWh/m²·año      (unifamiliar · plurifamiliar 1-3 · ≥4 plantas)
  F39–F41  demanda por vivienda     kWh/vivienda·año
  F63–F65  superficie por vivienda  m²/vivienda
  F66–F68  viviendas                (Censo de Población y Vivienda 2011, viviendas principales)

Con las tres últimas se agrega la provincia y salen dos capas:

  demanda_calef_vivienda.geojson     demanda_kwh_viv   kWh/vivienda·año (media del parque)
  superficie_media_vivienda.geojson  sup_media_m2      m²/vivienda

Controles antes de publicar:
  · cada tabla trae sus provincias (52 en F32–F41; 50 en F63–F68, sin Ceuta ni Melilla)
  · F39 = F32 × F63 en cada celda (tolerancia 0,5 %)
  · la media provincial de F32–F34 ponderada por superficie (viviendas × m²) es el F49 que ya
    publica la capa demanda-calefaccion (tolerancia 0,2 kWh/m²·año)
  · total de viviendas ~ 15,1 M (las viviendas principales del Censo 2011)
Si algo no cuadra, no se escribe nada.

Además deja los 750 casos (15 clústeres × 50 provincias) en datos/parque_residencial_cluster.csv.

Uso: python3 scripts/parque_residencial_eressee.py [--probar]
"""
import csv
import datetime
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demanda_calefaccion as dc  # noqa: E402  (descargar, texto_pdf, bloque, códigos…)

URL = dc.URL
CACHE = dc.CACHE
EDITOR = dc.EDITOR
LICENCIA = dc.LICENCIA
FECHA_DATO = dc.FECHA_DATO

TIPOS = (
    ("uU", "Unifamiliar", ("F32", "F39", "F63", "F66")),
    ("cC", "Plurifamiliar 1-3 plantas", ("F33", "F40", "F64", "F67")),
    ("bB", "Plurifamiliar ≥4 plantas", ("F34", "F41", "F65", "F68")),
)
PERIODOS = ("≤1940", "1941-1960", "1961-1980", "1981-2007", "2008-2011")
MARCA = {
    "F32": r"F32\.\s+Demanda", "F33": r"F33\.\s+Demanda", "F34": r"F34\.\s+Demanda",
    "F39": r"F39\.\s+Demanda", "F40": r"F40\.\s+Demanda", "F41": r"F41\.\s+Demanda",
    "F63": r"F63\.\s+Superficie", "F64": r"F64\.\s+Superficie", "F65": r"F65\.\s+Superficie",
    "F66": r"F66\.\s+Unidades", "F67": r"F67\.\s+Unidades", "F68": r"F68\.\s+Unidades",
}
NUM = re.compile(r"-|\d[\d.]*(?:,\d+)?")


def num(s):
    if s == "-":
        return None
    if "," in s:
        return float(s.replace(".", "").replace(",", "."))
    return float(s.replace(".", ""))


def leer(txt, clave):
    """Las 50-52 filas de una tabla de clúster: nombre + 5 cifras (periodos)."""
    bloque = dc.bloque(txt, MARCA[clave], "Fuente:")
    filas = {}
    for linea in bloque.splitlines():
        s = linea.strip()
        if not s or s.startswith("≤ 1940"):
            continue
        toks = s.split()
        vals = []
        while toks and NUM.fullmatch(toks[-1]):
            vals.insert(0, toks.pop())
        if len(vals) != 5:
            continue
        nombre = " ".join(toks).strip()
        if nombre not in dc.NOMBRES:
            raise SystemExit("%s: provincia desconocida %r" % (clave, nombre))
        filas[nombre] = [num(v) for v in vals]
    return filas


def main():
    probar = "--probar" in sys.argv
    txt = dc.texto_pdf(dc.descargar())

    tablas = {k: leer(txt, k) for k in MARCA}
    for k in ("F32", "F33", "F34", "F39", "F40", "F41"):
        if set(tablas[k]) != set(dc.NOMBRES):
            raise SystemExit("%s: faltan provincias (%d filas)" % (k, len(tablas[k])))
    for k in ("F63", "F64", "F65", "F66", "F67", "F68"):
        if len(tablas[k]) != 50 or set(tablas[k]) & {"Ceuta", "Melilla"}:
            raise SystemExit("%s: se esperaban 50 provincias sin Ceuta ni Melilla (%d)"
                             % (k, len(tablas[k])))

    # F39 = F32 × F63 (kWh/vivienda ≈ kWh/m²·año × m²/vivienda). Las fuentes van redondeadas
    # (F32 y F63 a 0,1; F39 a la unidad), así que la tolerancia es lo que aguanta ese redondeo:
    # ±0,05 en F32 × la superficie + ±0,05 en F63 × la demanda + ±0,5 en F39.
    peor = (0.0, None)
    for _cod, _tip, (fm, fd, fs, _fv) in TIPOS:
        for p in tablas[fs]:
            for i in range(5):
                a, b, c = tablas[fm][p][i], tablas[fd][p][i], tablas[fs][p][i]
                if a in (None, 0) or b is None or c is None:
                    continue
                tol = 0.05 * (c + a) + 0.5
                r = abs(a * c - b) / tol
                if r > peor[0]:
                    peor = (r, "%s %s %s (%.1f vs %.1f)" % (fm, p, PERIODOS[i], a * c, b))
    if peor[0] > 1.0:
        raise SystemExit("F39 ≠ F32×F63: peor %s (%.2f %% del margen)"
                         % (peor[1], peor[0] * 100))

    # F49 (capa ya publicada) = media provincial de F32–F34 ponderada por superficie
    g49 = json.load(open(os.path.join(DATOS, "demanda_calefaccion.geojson"), encoding="utf-8"))
    f49 = {f["properties"]["cprov"]: f["properties"]["demanda_kwh_m2"] for f in g49["features"]}
    codigos = dc.mapa_codigos()
    pubs = dc.provincias_publicadas()
    from oleada1 import centro_provincia

    # nombres del estudio -> código INE
    cod_de = {}
    for n in dc.NOMBRES:
        c = dc.ALIAS.get(n) or codigos.get(dc.normaliza(n))
        if not c:
            raise SystemExit("sin código INE para %r" % n)
        cod_de[n] = c

    peor49 = (0.0, None)
    prov = {}
    for p in tablas["F63"]:
        viv = sup_t = dem_viv = dem_m2s = 0.0
        for _cod, _tip, (fm, fd, fs, fv) in TIPOS:
            for i in range(5):
                v, s = tablas[fv][p][i], tablas[fs][p][i]
                if s is None or v is None:
                    continue
                viv += v
                sup_t += v * s
                dem_viv += v * tablas[fd][p][i]
                dem_m2s += v * s * tablas[fm][p][i]
        if viv <= 0 or sup_t <= 0:
            raise SystemExit("%s: sin viviendas/superficie" % p)
        prov[p] = {
            "viviendas": int(round(viv)),
            "sup_media_m2": round(sup_t / viv, 1),
            "demanda_kwh_viv": int(round(dem_viv / viv)),
            "demanda_kwh_m2": round(dem_m2s / sup_t, 1),
        }
        c = cod_de[p]
        if f49.get(c) is not None:
            d = abs(dem_m2s / sup_t - f49[c])
            if d > peor49[0]:
                peor49 = (d, p)
    if peor49[0] > 0.2:
        raise SystemExit("la ponderada por superficie no da F49: peor %s (%.2f)" % (peor49[1], peor49[0]))

    total_viv = sum(v["viviendas"] for v in prov.values())
    if not (14_500_000 < total_viv < 15_800_000):
        raise SystemExit("total de viviendas fuera de lo esperado: %d" % total_viv)

    # features: 52 provincias (Ceuta y Melilla sin tabla de clúster -> null)
    feats_viv, feats_sup = [], []
    for n in dc.NOMBRES:
        cod = cod_de[n]
        info = pubs.get(cod) or {}
        c = centro_provincia(codigo=cod)
        if not c:
            raise SystemExit("sin centroide para %s" % cod)
        zc = None
        for f in g49["features"]:
            if f["properties"]["cprov"] == cod:
                zc = f["properties"].get("zona_climatica")
        base = {"provincia": info.get("provincia"), "cprov": cod, "ccaa": info.get("ccaa")}
        v = prov.get(n)
        feats_viv.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": c},
            "properties": dict(base, zona_climatica=zc,
                               demanda_kwh_viv=v["demanda_kwh_viv"] if v else None,
                               demanda_kwh_m2=v["demanda_kwh_m2"] if v else None,
                               viviendas=v["viviendas"] if v else None),
        })
        feats_sup.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": c},
            "properties": dict(base,
                               sup_media_m2=v["sup_media_m2"] if v else None,
                               viviendas=v["viviendas"] if v else None),
        })

    con = [v for v in prov.values() if v["demanda_kwh_viv"] > 0]
    mx = max(con, key=lambda v: v["demanda_kwh_viv"])
    mn = min(con, key=lambda v: v["demanda_kwh_viv"])
    smx = max(prov.items(), key=lambda kv: kv[1]["sup_media_m2"])
    smn = min(prov.items(), key=lambda kv: kv[1]["sup_media_m2"])
    print("demanda_kwh_viv: %d provincias · máx %d · mín>0 %d · sup_media %.1f–%.1f · %.2f M viviendas"
          % (len(feats_viv), mx["demanda_kwh_viv"], mn["demanda_kwh_viv"],
             smn[1]["sup_media_m2"], smx[1]["sup_media_m2"], total_viv / 1e6))
    print("control F39=F32×F63: peor %.0f %% del margen de redondeo (%s) · F49 ponderada: peor %.2f (%s)"
          % (peor[0] * 100, peor[1], peor49[0], peor49[1]))
    if probar:
        return

    ahora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    salidas = [
        ("demanda_calef_vivienda", "Demanda de calefacción por vivienda (provincia)",
         "MITMA · ERESEE 2020", feats_viv,
         "PDF ERESEE 2020 (estudio 02) tablas F39-F41 × F66-F68 -> provincial (centroide provincial)",
         "demanda media por vivienda del parque (viviendas principales, Censo 2011); Ceuta y "
         "Melilla sin dato, Canarias 0; no es consumo real"),
        ("superficie_media_vivienda", "Superficie media de la vivienda (provincia)",
         "MITMA · ERESEE 2020", feats_sup,
         "PDF ERESEE 2020 (estudio 02) tablas F63-F65 × F66-F68 -> provincial (centroide provincial)",
         "superficie media por vivienda (viviendas principales, Censo 2011), ponderada por el "
         "número de viviendas de cada clúster; Ceuta y Melilla sin dato"),
    ]
    for base, titulo, fuente, feats, metodo, aviso in salidas:
        geo = os.path.join(DATOS, base + ".geojson")
        json.dump({"type": "FeatureCollection", "features": feats},
                  open(geo, "w", encoding="utf-8"), ensure_ascii=False)
        recibo = {
            "fecha": ahora, "descargado": ahora, "capa": base,
            "fichero": "datos/%s.geojson" % base, "titulo": titulo, "fuente": fuente,
            "editor": EDITOR, "url": URL, "licencia": LICENCIA,
            "features": len(feats), "fecha_dato": FECHA_DATO, "metodo": metodo,
            "nota": "posición = centroide provincial (dibujo, no sede)", "aviso": aviso,
            "bytes": os.path.getsize(geo),
        }
        json.dump(recibo, open(os.path.join(DATOS, base + "_recibo.json"), "w",
                               encoding="utf-8"), ensure_ascii=False, indent=1)
        print("  -> %s (%d KB)" % (geo, os.path.getsize(geo) // 1024))

    # los 750 casos, para análisis (no es capa del visor)
    ruta_csv = os.path.join(DATOS, "parque_residencial_cluster.csv")
    with open(ruta_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cprov", "provincia", "tipologia", "periodo", "cluster", "viviendas",
                    "sup_media_m2", "demanda_kwh_m2", "demanda_kwh_viv", "superficie_total_m2"])
        n = 0
        for p in dc.NOMBRES:
            if p not in tablas["F63"]:
                continue  # Ceuta y Melilla no tienen tabla de clúster
            for cod, tip, (fm, fd, fs, fv) in TIPOS:
                for i, per in enumerate(PERIODOS):
                    s = tablas[fs][p][i]
                    if s is None:
                        continue
                    v, dm, dv = tablas[fv][p][i], tablas[fm][p][i], tablas[fd][p][i]
                    w.writerow([cod_de[p], pubs.get(cod_de[p], {}).get("provincia", p), tip, per,
                                "%s%s" % (cod, per), int(v), s, dm, int(round(dv)),
                                int(round(v * s))])
                    n += 1
    print("  -> %s (%d casos)" % (ruta_csv, n))

    recibo_csv = {
        "fecha": ahora, "descargado": ahora, "capa": "parque_residencial_cluster",
        "fichero": "datos/parque_residencial_cluster.csv",
        "titulo": "Parque residencial por clúster y provincia (750 casos)",
        "fuente": "MITMA · ERESEE 2020", "editor": EDITOR, "url": URL, "licencia": LICENCIA,
        "filas": n, "fecha_dato": FECHA_DATO,
        "metodo": "PDF ERESEE 2020 (estudio 02) tablas F32-F34/F39-F41/F63-F65/F66-F68 -> tabla",
        "aviso": "no es capa del visor; 15 clústeres x 50 provincias; Ceuta y Melilla sin tabla",
        "bytes": os.path.getsize(ruta_csv),
    }
    json.dump(recibo_csv, open(os.path.join(DATOS, "parque_residencial_cluster_recibo.json"),
                               "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
