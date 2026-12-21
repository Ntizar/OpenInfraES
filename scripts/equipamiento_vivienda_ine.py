#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Equipamiento de las viviendas principales: refrigeración (aire acondicionado) y calefacción.

INE · Censo de Población y Viviendas 2021 (Encuesta de características esenciales), por la API
pública JSON del INE (`servicios.ine.es/wstempus`), sin clave:

  56787  provincias · viviendas según si tienen sistema de refrigeración
  56782  provincias · viviendas según tipo de calefacción
  56804  municipios (> 50.000 hab. y capitales) · sistema de refrigeración
  56799  municipios (> 50.000 hab. y capitales) · tipo de calefacción

Salen dos capas de puntos con los mismos campos:

  equipamiento_vivienda_provincia.geojson    52 provincias (centroide provincial)
  equipamiento_vivienda_municipios.geojson   ~150 municipios (centroide municipal del repo)

  viviendas            viviendas principales censadas
  con_refrigeracion    viviendas con sistema de refrigeración
  pct_refrigeracion    % sobre las viviendas principales
  pct_refrig_post1990  % en edificios posteriores a 1990
  pct_refrig_pre1991   % en edificios de 1990 o anterior
  con_calefaccion      viviendas con instalación de calefacción (colectiva o individual)
  pct_calefaccion      % sobre las viviendas principales
  pct_calef_colectiva  % con calefacción colectiva
  pct_calef_individual % con calefacción individual
  pct_sin_calefaccion  % sin calefacción ni aparato alguno
  pct_solo_aparatos    % sin instalación, pero con aparatos sueltos

Es equipamiento declarado en el Censo (si la vivienda tiene el sistema), no consumo ni demanda.
La demanda de calefacción (kWh/m²·año) está en las capas demanda-calefaccion y
demanda-calef-vivienda (ERESEE 2020, solo calefacción: ese estudio no calcula refrigeración).

Controles antes de publicar (si uno falla, no se escribe nada):
  · en cada territorio, refrigeración Sí + No = Total (tolerancia 0,5 %: el INE redondea)
  · las cuatro categorías de calefacción suman el Total (0,5 %)
  · la suma provincial de «Total» es el total nacional (0,5 %)
  · 52 provincias y ≥ 100 municipios resueltos; todo nombre sin código INE es un error

Uso: python3 scripts/equipamiento_vivienda_ine.py [--probar]
"""
import datetime
import json
import os
import re
import sys
import unicodedata
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

API = "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/%d?nult=1"
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "openinfraes", "censo2021_equipamiento")
TABLAS = {56787: "refrigeracion_provincia", 56782: "calefaccion_provincia",
          56804: "refrigeracion_municipios", 56799: "calefaccion_municipios"}

FUENTE = "INE · Censo 2021"
EDITOR = "Instituto Nacional de Estadística (Censo de Población y Viviendas 2021)"
URL = ("https://www.ine.es/dyngs/INEbase/operacion.htm?c=Estadistica_C&cid=1254736177066"
       "&menu=resultados&idp=1254735572981")
LICENCIA = ("si", "Reutilización Ley 37/2007 · INE (Censo 2021)",
            "https://www.ine.es/ss/Satellite?c=Page&cid=1254735850528&p=1254735850528&pagename=ProductosYServicios%2FAYSLayout")
FECHA_DATO = "Censo 2021 (referencia 1 de noviembre de 2021)"

COLECTIVA, INDIVIDUAL, SIN_CALEF, SOLO_APARATOS = "colectiva", "individual", "sin calefacción", "solo aparatos"
CATEGORIAS_CALEF = {
    "No tiene calefacción": SIN_CALEF,
    "Sí, colectiva": COLECTIVA,
    "Sí, individual": INDIVIDUAL,
    "No tiene instalación de calefacción pero sí algún aparato": SOLO_APARATOS,   # el texto sigue: «…que permite calentar…»
}
TOTAL, NACIONAL = "Total", "Total Nacional"


def normaliza(s):
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def tabla(tp):
    """Descarga (con caché de 30 días) una tabla del INE y devuelve [(partes_del_nombre, valor)]."""
    os.makedirs(CACHE, exist_ok=True)
    ruta = os.path.join(CACHE, "%d.json" % tp)
    if not os.path.exists(ruta) or (datetime.datetime.now().timestamp() - os.path.getmtime(ruta)) > 30 * 86400:
        req = urllib.request.Request(API % tp, headers={"User-Agent": "OpenInfraES/1.0 (visor de datos públicos)"})
        with urllib.request.urlopen(req, timeout=120) as r, open(ruta, "wb") as f:
            f.write(r.read())
    filas = json.load(open(ruta, encoding="utf-8"))
    out = []
    for fila in filas:
        d = (fila.get("Data") or [{}])[0]
        if d.get("Secreto"):
            continue
        partes = [p.strip() for p in fila["Nombre"].split(",")]
        out.append((partes, d.get("Valor"), fila["Nombre"]))
    return out


def _pct(n, total):
    return round(100.0 * n / total, 1) if total else None


def _revisa(nombre, partes, valor, esperado, donde):
    if valor is None or abs(partes - esperado) > 0.005 * max(esperado, 1):
        raise SystemExit("%s: %s suma %.0f, esperado %.0f" % (donde, nombre, partes, esperado))


def equipamiento(filas, categorias, donde, n_dims):
    """Agrupa una tabla por territorio. `categorias` mapea la última parte a una clave.

    El INE pega nombre y dimensiones con comas y cuatro provincias llevan coma en el nombre
    («Coruña, A», «Illes, Balears»…): se cuentan `n_dims` dimensiones DESDE EL FINAL y el territorio
    es todo lo anterior. Se toman solo las filas de tipo de edificio Total, año Total y tamaño Total."""
    def clave_de(texto):
        for cat, k in categorias.items():
            if texto == cat or texto.startswith(cat):
                return k
        return None

    terr = {}
    for partes, valor, _nombre in filas:
        # «Sí, colectiva» llega partido por la coma en dos partes: se vuelve a unir.
        if len(partes) >= 2 and partes[-2] == "Sí":
            partes = partes[:-2] + ["Sí, " + partes[-1]]
        dims = partes[-n_dims:]
        territorio = ", ".join(partes[:-n_dims])
        ultimo = dims[-1]
        if clave_de(ultimo) is None and ultimo != TOTAL:
            continue
        if any(p != TOTAL for p in dims[:-1]):
            continue
        t = terr.setdefault(territorio, {k: 0.0 for k in list(categorias.values()) + [TOTAL]})
        t[clave_de(ultimo) or TOTAL] += valor or 0.0
    for nombre, t in terr.items():
        total = t[TOTAL]
        _revisa(nombre, sum(v for k, v in t.items() if k != TOTAL), total, total, donde)
    return terr


def principal(filas, clave):
    """Filas «Total edificio, año X, Sí» -> {territorio: viviendas con sistema en edificios de esa época}."""
    out = {}
    for partes, valor, _n in filas:
        if partes[1] == TOTAL and partes[-1] == "Sí" and partes[2] != TOTAL and valor:
            out.setdefault(", ".join(partes[:-4]), {})[partes[2]] = valor
    return {k: v.get(clave) for k, v in out.items()}


def totales_por_epoca(filas, clave):
    out = {}
    for partes, valor, _n in filas:
        if partes[1] == TOTAL and partes[-1] == TOTAL and partes[2] == clave and valor:
            out[", ".join(partes[:-4])] = valor
    return out


def main():
    probar = "--probar" in sys.argv
    ref_p = equipamiento(tabla(56787), {"Sí": "si", "No": "no"}, "refrigeración provincias", 4)
    cal_p = equipamiento(tabla(56782), CATEGORIAS_CALEF, "calefacción provincias", 4)
    ref_m = equipamiento(tabla(56804), {"Sí": "si", "No": "no"}, "refrigeración municipios", 3)
    cal_m = equipamiento(tabla(56799), CATEGORIAS_CALEF, "calefacción municipios", 3)

    nac = ref_p.get(NACIONAL) or cal_p.get(NACIONAL)
    if not nac:
        raise SystemExit("la tabla provincial no trae el Total Nacional")
    suma = sum(t[TOTAL] for n, t in ref_p.items() if n != NACIONAL)
    _revisa("suma provincial", suma, suma, nac[TOTAL], "refrigeración")
    suma_c = sum(t[TOTAL] for n, t in cal_p.items() if n != NACIONAL)
    _revisa("suma provincial", suma_c, suma_c, cal_p[NACIONAL][TOTAL], "calefacción")

    # --- provincias: nombre INE -> código (mismo mapa que demanda_calefaccion) ---
    import demanda_calefaccion as dc
    from oleada1 import centro_provincia
    cod_mun, pubs = dc.mapa_codigos(), dc.provincias_publicadas()
    post_p, pre_p = principal(tabla(56787), "Posterior a 1990"), principal(tabla(56787), "1990 y anterior")
    tot_post, tot_pre = totales_por_epoca(tabla(56787), "Posterior a 1990"), totales_por_epoca(tabla(56787), "1990 y anterior")

    def campos(t_ref, t_cal, post=None, pre=None, tp=None, tq=None):
        viv = t_ref[TOTAL]
        con_cal = t_cal.get(COLECTIVA, 0) + t_cal.get(INDIVIDUAL, 0)
        c = {
            "viviendas": int(round(viv)),
            "con_refrigeracion": int(round(t_ref["si"])),
            "pct_refrigeracion": _pct(t_ref["si"], viv),
            "con_calefaccion": int(round(con_cal)),
            "pct_calefaccion": _pct(con_cal, t_cal[TOTAL]),
            "pct_calef_colectiva": _pct(t_cal.get(COLECTIVA, 0), t_cal[TOTAL]),
            "pct_calef_individual": _pct(t_cal.get(INDIVIDUAL, 0), t_cal[TOTAL]),
            "pct_sin_calefaccion": _pct(t_cal.get(SIN_CALEF, 0), t_cal[TOTAL]),
            "pct_solo_aparatos": _pct(t_cal.get(SOLO_APARATOS, 0), t_cal[TOTAL]),
        }
        if post is not None and tp:
            c["pct_refrig_post1990"] = _pct(post, tp)
        if pre is not None and tq:
            c["pct_refrig_pre1991"] = _pct(pre, tq)
        return c

    feats_p, sin_cod = [], []
    cod_por_norm = {normaliza(n): c for n, c in cod_mun.items()}     # mapa_codigos ya trae nombres normalizados
    # El INE ordena distinto las cuatro provincias con coma en el nombre.
    alias_ine = {"Illes, Balears": "07", "Coruña, A": "15", "Palmas, Las": "35", "Rioja, La": "26",
                 "Valencia/València": "46"}
    for nombre, t in ref_p.items():
        if nombre == NACIONAL:
            continue
        cod = alias_ine.get(nombre) or dc.ALIAS.get(nombre) or cod_por_norm.get(normaliza(nombre))
        if not cod:
            sin_cod.append(nombre)
            continue
        info, centro = pubs.get(cod), centro_provincia(codigo=cod)
        if not info or not centro:
            raise SystemExit("sin centroide o nombre publicado para la provincia %s" % cod)
        props = {"provincia": info["provincia"], "cprov": cod, "ccaa": info["ccaa"],
                 "tipo": "provincia", "nombre": info["provincia"]}
        props.update(campos(t, cal_p[nombre], post_p.get(nombre), pre_p.get(nombre),
                            tot_post.get(nombre), tot_pre.get(nombre)))
        feats_p.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": centro},
                        "properties": props})
    if sin_cod or len(feats_p) != 52:
        raise SystemExit("provincias sin código INE: %s (resueltas %d de 52)" % (sin_cod, len(feats_p)))

    # --- municipios: nombre INE -> código INE por el índice de centroides del repo ---
    deuda = json.load(open(os.path.join(DATOS, "deuda_municipal.geojson"), encoding="utf-8"))
    ind = {}
    for f in deuda["features"]:
        p = f["properties"]
        ind.setdefault((normaliza(p["municipio"]), normaliza(p["provincia"])), (p["cod_ine"], p["provincia"], f["geometry"]["coordinates"]))
    # Nombres bilingües del INE («Alcoy/Alcoi», «Donostia/San Sebastián»): se prueba cada variante.
    # Con dos homónimos (Torrent, Girona y Valencia) gana el más poblado (perfil_municipal, INE 2023).
    por_nombre = {}
    for (m, _), v in ind.items():
        por_nombre.setdefault(m, []).append(v)
    pobl = {f["properties"]["cod_ine"]: f["properties"].get("poblacion_2023") or 0
            for f in json.load(open(os.path.join(DATOS, "perfil_municipal.geojson"), encoding="utf-8"))["features"]}
    feats_m, sin_mun = [], []
    for nombre, t in ref_m.items():
        if nombre == NACIONAL:
            continue
        variantes = [normaliza(nombre)] + [normaliza(x) for x in re.split(r"[/–-]", nombre)]
        cands = {v[0]: v for x in variantes for v in por_nombre.get(x, [])}
        if not cands:
            sin_mun.append((nombre, 0))
            continue
        cod, prov, xy = max(cands.values(), key=lambda v: pobl.get(v[0], 0))
        props = {"municipio": nombre, "cod_ine": cod, "provincia": prov, "tipo": "municipio"}
        props.update(campos(t, cal_m[nombre]))
        feats_m.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": xy},
                        "properties": props})
    if sin_mun or len(feats_m) < 100:
        raise SystemExit("municipios sin código INE único: %s (resueltos %d)" % (sin_mun, len(feats_m)))

    for f in feats_p + feats_m:
        p = f["properties"]
        if not (0 <= p["pct_refrigeracion"] <= 100 and 0 <= p["pct_calefaccion"] <= 100):
            raise SystemExit("porcentaje fuera de rango en %s" % p["nombre"] if "nombre" in p else p["municipio"])

    mx = max(feats_m, key=lambda f: f["properties"]["pct_refrigeracion"])
    mn = min(feats_m, key=lambda f: f["properties"]["pct_refrigeracion"])
    print("provincias: %d · municipios: %d · nacional: %.1f %% con refrigeración, %.1f %% con calefacción" % (
        len(feats_p), len(feats_m), _pct(nac.get("si", 0), nac[TOTAL]),
        _pct(cal_p[NACIONAL].get(COLECTIVA, 0) + cal_p[NACIONAL].get(INDIVIDUAL, 0), cal_p[NACIONAL][TOTAL])))
    print("municipios: máx refrigeración %s %.1f %% · mín %s %.1f %%" % (
        mx["properties"]["municipio"], mx["properties"]["pct_refrigeracion"],
        mn["properties"]["municipio"], mn["properties"]["pct_refrigeracion"]))
    if probar:
        return

    ahora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for base, titulo, feats, metodo, nota in (
        ("equipamiento_vivienda_provincia", "Equipamiento de las viviendas: refrigeración y calefacción (provincia) · Censo 2021",
         feats_p, "INE Censo 2021 · tablas 56787 y 56782 (API JSON) · tipo de edificio y año: total · centroide provincial",
         "posición = centroide provincial (dibujo, no sede)"),
        ("equipamiento_vivienda_municipios", "Equipamiento de las viviendas: refrigeración y calefacción (municipios) · Censo 2021",
         feats_m, "INE Censo 2021 · tablas 56804 y 56799 (API JSON) · municipios de más de 50.000 habitantes y capitales · centroide municipal",
         "el INE solo publica estos municipios: no hay dato para el resto"),
    ):
        geo = os.path.join(DATOS, base + ".geojson")
        json.dump({"type": "FeatureCollection", "features": feats},
                  open(geo, "w", encoding="utf-8"), ensure_ascii=False)
        recibo = {
            "fecha": ahora, "descargado": ahora, "capa": base, "fichero": "datos/%s.geojson" % base,
            "titulo": titulo, "fuente": FUENTE, "editor": EDITOR, "url": URL, "licencia": LICENCIA,
            "features": len(feats), "fecha_dato": FECHA_DATO, "metodo": metodo, "nota": nota,
            "aviso": ("equipamiento declarado en el Censo (la vivienda tiene el sistema), no consumo ni "
                      "demanda; la demanda de calefacción está en demanda-calefaccion (ERESEE 2020)"),
            "bytes": os.path.getsize(geo),
        }
        json.dump(recibo, open(os.path.join(DATOS, base + "_recibo.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("  -> %s (%d KB)" % (geo, os.path.getsize(geo) // 1024))


if __name__ == "__main__":
    main()
