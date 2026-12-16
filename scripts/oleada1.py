#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Oleada 1 (v2): CSV/JSON de ministerios -> GeoJSON + recibo.

Ajustes tras inspección de cabeceras reales:
  - MIVAU: series por PROVINCIA/CCAA (sin coords) -> coropleta territorial. Se guardan como
    tabla GeoJSON con punto en el centroide provincial (posición de dibujo) + campos.
  - Subastas judiciales: 14 columnas SIN coords -> tabla (se cruza por NIF acreedor).
  - Telecom CNMC: estadística por PROVINCIA -> tabla provincial.
  - Recarga VE: UTF-16LE con LATITUD/LONGITUD -> puntos.
  - Flota: CKAN dump con coords -> puntos.
  - Guardia Civil: CSV con coords -> puntos.
  - AEMET normales: índice de estaciones (coords vía API AEMET, pendiente).

Uso:  python3 scripts/oleada1.py [--probar]
"""
from __future__ import annotations
import csv, io, json, os, re, subprocess, sys, datetime, tempfile, math

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
UA = "Mozilla/5.0 (X11; Linux x86_64) OpenInfraES/1.0"
HOY = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
PROBAR = "--probar" in sys.argv

# centroides provinciales (para dar posición de dibujo a las tablas provinciales)
# indexado por CÓDIGO de provincia (2 dígitos) y por NOMBRE normalizado
import unicodedata
def _norm(s):
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.strip().lower()

PROV_CENTRO = {}
PROV_CENTRO_NOM = {}
try:
    _d = json.load(open(os.path.join(DATOS, "municipios.geojson")))
    _acc = {}
    for f in _d["features"]:
        p = f["properties"]
        prov = p.get("provincia")          # código 2 dígitos
        provn = p.get("provincia_nombre")  # nombre
        if not prov or not f.get("geometry"):
            continue
        g = f["geometry"]
        if g["type"] == "Point":
            x, y = g["coordinates"]
        else:
            xs, ys = [], []
            def _walk(c):
                if isinstance(c[0], (int, float)):
                    xs.append(c[0]); ys.append(c[1])
                else:
                    for cc in c:
                        _walk(cc)
            _walk(g["coordinates"])
            x, y = sum(xs)/len(xs), sum(ys)/len(ys)
        _acc.setdefault(prov, []).append((x, y))
        if provn:
            _acc.setdefault("NOM:" + _norm(provn), []).append((x, y))
    for prov, pts in _acc.items():
        c = [sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts)]
        if prov.startswith("NOM:"):
            PROV_CENTRO_NOM[prov[4:]] = c
        else:
            PROV_CENTRO[prov] = c
except Exception as e:
    print("  (aviso: centroides provinciales:", e, ")")


def centro_provincia(codigo=None, nombre=None):
    """Centroide provincial por código (2 díg) o por nombre normalizado."""
    if codigo:
        c = str(codigo).strip().zfill(2)
        if c in PROV_CENTRO:
            return PROV_CENTRO[c]
    if nombre:
        n = _norm(nombre)
        if n in PROV_CENTRO_NOM:
            return PROV_CENTRO_NOM[n]
        # alias frecuentes
        alias = {"alacant": "alicante", "alacant/alicante": "alicante",
                 "castello/castellon": "castellon", "girona/girona": "girona",
                 "gua/guipuzcoa": "guipuzcoa", "euskal herria": "guipuzcoa",
                 "araba/alava": "alava", "ceuta y melilla": "melilla",
                 "palmas, las": "las palmas", "rioja, la": "la rioja",
                 "balears, illes": "baleares", "formentera": "baleares",
                 "santa cruz de tenerife": "tenerife"}
        for k, v in alias.items():
            if k in n:
                return PROV_CENTRO_NOM.get(v)
    return None


def curl(url, tmp, tope=120, method=None, data=None, ctype=None):
    cmd = ["curl", "-s", "-L", "--max-time", str(tope), "-A", UA, "-o", tmp, "-w", "%{http_code}"]
    if method:
        cmd += ["-X", method]
    if data:
        cmd += ["-d", data]
    if ctype:
        cmd += ["-H", f"Content-Type: {ctype}"]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=tope + 30)
    return (r.stdout or "").strip()[-3:], (os.path.getsize(tmp) if os.path.exists(tmp) else 0)


def leer_txt(url, tmp, encoding="utf-8-sig", tope=120, method=None, data=None, ctype=None):
    code, size = curl(url, tmp, tope, method, data, ctype)
    if code not in ("200", "206") or size < 50:
        return None, code, size
    raw = open(tmp, "rb").read()
    if encoding == "utf-16":
        txt = raw.decode("utf-16", "replace")
    elif raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        txt = raw.decode("utf-16", "replace")
    else:
        txt = raw.decode(encoding, "replace")
    return txt, code, size


def filas(txt, delim=None):
    if delim is None:
        delim = ";" if txt.count(";") > txt.count(",") else ","
    # newline='' evita que csv interprete \r\n dentro de campos entrecomillados
    return list(csv.reader(io.StringIO(txt, newline=""), delimiter=delim, strict=False))


def num(v):
    if v is None:
        return None
    s = str(v).strip()
    # celdas Excel ="39.59" -> 39.59
    if s.startswith('="') and s.endswith('"'):
        s = s[2:-1]
    s = s.replace("\u00a0", "").replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def punto(lat, lon):
    if lat is None or lon is None:
        return None
    def _n(v):
        v = str(v).strip()
        if v.startswith('="') and v.endswith('"'):
            v = v[2:-1]
        return float(v.replace(",", "."))
    try:
        lat, lon = _n(lat), _n(lon)
    except (TypeError, ValueError):
        return None
    if -90 <= lat <= 90 and -180 <= lon <= 180:
        return [round(lon, 6), round(lat, 6)]
    return None


def fc(features):
    return {"type": "FeatureCollection", "features": features}


RESULTADOS = []


def guardar(base, titulo, fuente, url, licencia, datos, metodo, fecha_dato="", nota="", aviso=""):
    n = len(datos["features"])
    RESULTADOS.append({"base": base, "titulo": titulo, "fuente": fuente, "url": url,
                       "licencia": licencia, "features": n, "metodo": metodo,
                       "fecha_dato": fecha_dato, "nota": nota, "aviso": aviso})
    if PROBAR:
        print(f"  [probar] {base}: {n} features")
        return
    geo_path = os.path.join(DATOS, f"{base}.geojson")
    json.dump(datos, open(geo_path, "w", encoding="utf-8"), ensure_ascii=False)
    rb = {"fecha": HOY, "capa": base, "fichero": f"datos/{base}.geojson",
          "titulo": titulo, "fuente": fuente, "url": url, "licencia": licencia,
          "features": n, "fecha_dato": fecha_dato, "metodo": metodo, "nota": nota,
          "aviso": aviso, "bytes": os.path.getsize(geo_path)}
    json.dump(rb, open(os.path.join(DATOS, f"{base}_recibo.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"  {base}: {n} features -> {os.path.getsize(geo_path)//1024} KB")


def cols(hdr, *nombres):
    """Busca la primera columna cuyo header contenga alguno de los nombres (case-insensitive)."""
    hl = [h.lower() for h in hdr]
    for n in nombres:
        nl = n.lower()
        for i, h in enumerate(hl):
            if nl in h:
                return i
    return None


# ================================================================ MIVAU (territorial)
def mivau():
    """4 series provinciales -> GeoJSON provincial (punto en centroide + campos)."""
    tmp = tempfile.mktemp(suffix=".csv")
    series = [
        ("VDP006_01", "valor_tasado", "Valor tasado de la vivienda (provincia)",
         "Año, Trimestre, Valor, Régimen, CPRO, Provincia, Comunidad_Autónoma, CODAUTO",
         lambda r, g: {"anio": r[0], "trimestre": r[1], "valor": num(r[2]), "regimen": r[3],
                        "cpro": r[4], "provincia": r[5], "ccaa": r[6]}),
        ("VDP004_01", "precio_suelo", "Precio medio del suelo (€/m², provincia)",
         "COD_CCAA, NOM_CCAA, COD_PROV, NOM_PROV, ANIO, TRIMESTRE, TRAMO_POBLACION, PRECIO_MEDIO_SUELO_EUR_M2, NIVEL_TERRITORIAL",
         lambda r, g: {"ccaa": r[1], "cprov": r[2], "provincia": r[3], "anio": r[4],
                        "trimestre": r[5], "tramo_poblacion": r[6],
                        "precio_suelo_eur_m2": num(r[7]), "nivel": r[8]}),
        ("VDP007_01", "vivienda_protegida", "Vivienda protegida y rehabilitación (provincia)",
         "COD_CCAA, NOM_CCAA, COD_PROV, NOM_PROV, ANIO, MES, TIPOLOGIA_VIVIENDA, TIPO_TRAMITE, ESTADO_TRAMITACION, NUM_VIVIENDAS",
         lambda r, g: {"ccaa": r[1], "cprov": r[2], "provincia": r[3], "anio": r[4], "mes": r[5],
                        "tipologia": r[6], "tipo_tramite": r[7], "estado": r[8],
                        "viviendas": num(r[9])}),
        ("VDP002_01", "parque_viviendas", "Parque de viviendas (provincia/CCAA)",
         "COD_CCAA, NOM_CCAA, COD_PROV, NOM_PROV, ANIO, CATEGORIA_PARQUE, NUM_VIVIENDAS",
         lambda r, g: {"ccaa": r[1], "cprov": r[2], "provincia": r[3], "anio": r[4],
                        "categoria": r[5], "viviendas": num(r[6])}),
    ]
    for cod, base, titulo, _hdr, mapper in series:
        url = f"https://cdn.mivau.gob.es/portal-web-mivau/Datos_MIVAU/CSV/{cod}.csv"
        txt, code, size = leer_txt(url, tmp)
        if not txt:
            print(f"  !! {base}: HTTP {code}")
            continue
        rows = filas(txt)
        # agregar al último año/trimestre por provincia (evitar 60k filas)
        ult = {}
        for r in rows[1:]:
            try:
                m = mapper(r, None)
            except IndexError:
                continue
            codprov = m.get("cpro") or m.get("cprov") or ""
            prov = m.get("provincia") or m.get("ccaa") or ""
            if not (codprov or prov) or str(prov).upper().startswith("TOTAL"):
                continue
            clave = (codprov or prov, m.get("anio"), m.get("trimestre") or m.get("mes"))
            ult[clave] = m
        # quedarnos con el registro más reciente por provincia
        por_prov = {}
        for (cp, anio, per), m in ult.items():
            if cp not in por_prov or (anio or "") > (por_prov[cp].get("anio") or ""):
                por_prov[cp] = m
        features = []
        for cp, m in por_prov.items():
            c = centro_provincia(codigo=m.get("cpro") or m.get("cprov"),
                                 nombre=m.get("provincia") or m.get("ccaa"))
            if not c:
                continue
            features.append({"type": "Feature",
                             "geometry": {"type": "Point", "coordinates": c},
                             "properties": m})
        guardar(base, titulo, "Ministerio de Vivienda y Agenda Urbana", url, "CC BY 4.0",
                fc(features), f"CSV MIVAU {cod} -> provincial (último periodo, centroide provincial)",
                nota="posición = centroide provincial (dibujo, no sede)",
                aviso="tabla provincial sin coords propias; se cruza por provincia")
    os.path.exists(tmp) and os.unlink(tmp)


# ================================================================ SUBASTAS (tabla)
def subastas():
    url = "https://catalogodatos.justicia.es/csv/Subastas_Judiciales.csv"
    tmp = tempfile.mktemp(suffix=".csv")
    txt, code, size = leer_txt(url, tmp, encoding="utf-8", tope=120)
    if not txt:
        print(f"  !! subastas: HTTP {code}")
        return
    rows = filas(txt)
    hdr = [h.strip().lstrip("\ufeff") for h in rows[0]]
    features = []
    for r in rows[1:]:
        if len(r) < len(hdr):
            r += [""] * (len(hdr) - len(r))
        props = {h: r[i].strip() for i, h in enumerate(hdr) if h}
        # punto: centroide provincial si se puede deducir (no trae provincia explícita)
        features.append({"type": "Feature", "geometry": None, "properties": props})
    guardar("subastas_judiciales", "Subastas judiciales", "Ministerio de Justicia", url,
            "CC BY 4.0", fc(features), "CSV justicia -> tabla (sin coords; se cruza por NIF acreedor)",
            nota=f"{len(features)} procedimientos de subasta",
            aviso="sin geonomía: tabla de subastas, no capa de puntos")
    os.path.exists(tmp) and os.unlink(tmp)


# ================================================================ TELECOM (provincial)
def telecom():
    url = "https://catalogodatos.cnmc.es/datastore/dump/84ad8266-b922-47f9-8d06-25a9a6cefb35"
    tmp = tempfile.mktemp(suffix=".csv")
    txt, code, size = leer_txt(url, tmp, encoding="utf-8")
    if not txt:
        print(f"  !! telecom: HTTP {code}")
        return
    rows = filas(txt)
    hdr = [h.strip() for h in rows[0]]
    i_prov, i_ccaa = cols(hdr, "provincia"), cols(hdr, "ccaa", "comunidad")
    i_anio, i_serv = cols(hdr, "anno", "anio"), cols(hdr, "servicio")
    i_lineas, i_eb = cols(hdr, "lineas_o_accesos", "lineas"), cols(hdr, "estaciones_base")
    # último año por provincia+servicio
    ult = {}
    for r in rows[1:]:
        prov = r[i_prov] if i_prov is not None else ""
        anio = r[i_anio] if i_anio is not None else ""
        serv = r[i_serv] if i_serv is not None else ""
        clave = (prov, serv)
        if clave not in ult or anio > ult[clave]["anio"]:
            ult[clave] = {"provincia": prov, "ccaa": r[i_ccaa] if i_ccaa is not None else "",
                          "anio": anio, "servicio": serv,
                          "lineas_o_accesos": num(r[i_lineas]) if i_lineas is not None else None,
                          "estaciones_base": num(r[i_eb]) if i_eb is not None else None,
                          "operador": r[cols(hdr, "operador")] if cols(hdr, "operador") is not None else "",
                          "tecnologia": r[cols(hdr, "tecnologia_de_acceso")] if cols(hdr, "tecnologia_de_acceso") is not None else ""}
    por_prov = {}
    for (prov, serv), m in ult.items():
        por_prov.setdefault(prov, []).append(m)
    features = []
    for prov, ms in por_prov.items():
        c = centro_provincia(nombre=prov)
        if not c:
            continue
        # una feature por provincia con el desglose por servicio
        props = {"provincia": prov, "ccaa": ms[0]["ccaa"], "anio": ms[0]["anio"]}
        for m in ms:
            key = re.sub(r"\W+", "_", m["servicio"].lower())[:24]
            props[key] = m["lineas_o_accesos"]
        features.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": c},
                         "properties": props})
    guardar("telecom_geografico", "Telecomunicaciones · cobertura por provincia", "CNMC", url,
            "CC BY 4.0", fc(features), "CKAN dump CNMC -> provincial (último año, centroide)",
            nota="accesos y estaciones base por provincia y servicio",
            aviso="estadística provincial (no puntos de instalación)")
    os.path.exists(tmp) and os.unlink(tmp)


# ================================================================ FLOTA (puntos)
def flota():
    url = "https://servicio.mapa.gob.es/ckan/datastore/dump/618355ac-d554-4bee-8206-a7d643c8e18f"
    tmp = tempfile.mktemp(suffix=".csv")
    txt, code, size = leer_txt(url, tmp, encoding="utf-8", tope=200)
    if not txt:
        print(f"  !! flota: HTTP {code}")
        return
    rows = filas(txt)
    hdr = [h.strip().lower() for h in rows[0]]
    i_lat, i_lon = cols(hdr, "latitud", "lat"), cols(hdr, "longitud", "lon")
    features = []
    for r in rows[1:]:
        coord = punto(r[i_lat] if i_lat is not None else None,
                      r[i_lon] if i_lon is not None else None)
        if not coord:
            continue
        props = {h[:30]: r[i].strip() for i, h in enumerate(rows[0]) if h and i < len(r)}
        features.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": coord},
                         "properties": props})
    guardar("flota_espanola", "Situación de la flota española", "Ministerio de Agricultura, Pesca y Alimentación",
            url, "CC BY 4.0", fc(features), "CKAN dump MAPA -> puntos (posición actual)",
            nota="buques pesqueros con posición",
            aviso="posición = última reportada (AIS/VMS), no tiempo real")
    os.path.exists(tmp) and os.unlink(tmp)


# ================================================================ RECARGA VE (UTF-16)
def recarga_ve():
    url = "https://energia.serviciosmin.gob.es/Ripree/ExportarInstalaciones/GenerarExcel"
    tmp = tempfile.mktemp(suffix=".csv")
    txt, code, size = leer_txt(url, tmp, encoding="utf-16", tope=150,
                               method="POST", data='{"model":{},"soloConsolidado":true}',
                               ctype="application/json")
    if not txt:
        print(f"  !! recarga_ve: HTTP {code}")
        return
    rows = filas(txt)
    hdr = [h.strip().upper() for h in rows[0]]
    i_lat, i_lon = cols(hdr, "LATITUD"), cols(hdr, "LONGITUD")
    i_mun, i_prov = cols(hdr, "MUNICIPIO"), cols(hdr, "PROVINCIA")
    i_nom, i_op = cols(hdr, "NOMBRE INSTALACION"), cols(hdr, "NOMBRE OPERADOR")
    features = []
    for r in rows[1:]:
        coord = punto(r[i_lat] if i_lat is not None else None,
                      r[i_lon] if i_lon is not None else None)
        if not coord:
            continue
        props = {}
        for i, h in enumerate(rows[0]):
            if h and i < len(r):
                props[h.strip().lower().replace(" ", "_")[:30]] = r[i].strip()
        features.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": coord},
                         "properties": props})
    guardar("recarga_vehiculos", "Puntos de recarga de vehículos eléctricos", "MITECO",
            url, "CC BY 4.0", fc(features), "Ripree GenerarExcel (UTF-16) -> puntos",
            nota="registro oficial MITECO de puntos de recarga",
            aviso="pueden solapar con dgt_electrolineras (fuente DGT)")
    os.path.exists(tmp) and os.unlink(tmp)


# ================================================================ GUARDIA CIVIL (puntos)
def guardia_civil():
    url = "https://web.guardiacivil.es/.galleries/Documentos/listado-dependenciasde-atencion-ciudadania-Guardia-Civil.csv"
    tmp = tempfile.mktemp(suffix=".csv")
    txt, code, size = leer_txt(url, tmp, encoding="utf-8")
    if not txt:
        print(f"  !! gc: HTTP {code}")
        return
    rows = filas(txt)
    hdr = [h.strip().upper() for h in rows[0]]
    i_lat, i_lon = cols(hdr, "LATITUD"), cols(hdr, "LONGITUD")
    i_mun, i_prov = cols(hdr, "MUNICIPIO"), cols(hdr, "PROVINCIA")
    i_unidad, i_dir, i_tel = cols(hdr, "UNIDAD"), cols(hdr, "DIRECCION"), cols(hdr, "TELEFONO")
    features = []
    for r in rows[1:]:
        coord = punto(r[i_lat] if i_lat is not None else None,
                      r[i_lon] if i_lon is not None else None)
        if not coord:
            continue
        props = {"unidad": r[i_unidad].strip() if i_unidad is not None else "",
                 "direccion": r[i_dir].strip() if i_dir is not None else "",
                 "municipio": r[i_mun].strip() if i_mun is not None else "",
                 "provincia": r[i_prov].strip() if i_prov is not None else "",
                 "telefono": r[i_tel].strip() if i_tel is not None else ""}
        features.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": coord},
                         "properties": props})
    guardar("guardia_civil_dependencias", "Dependencias de atención a la ciudadanía · Guardia Civil",
            "Guardia Civil (Ministerio del Interior)", url, "CC BY 4.0", fc(features),
            "CSV GC -> puntos", nota="oficinas/puestos de atención al ciudadano",
            aviso="coordenadas aproximadas de la unidad")
    os.path.exists(tmp) and os.unlink(tmp)


# ================================================================ AEMET normales (estaciones)
def aemet_normales():
    url_idx = "https://www.aemet.es/documentos/es/serviciosclimaticos/datosclimatologicos/indices/indices_climato_valnormales.csv"
    tmp = tempfile.mktemp(suffix=".csv")
    txt, code, size = leer_txt(url_idx, tmp, encoding="utf-8")
    if not txt:
        print(f"  !! aemet: HTTP {code} (índice estaciones) — se omite")
        return
    rows = filas(txt)
    hdr = [h.strip().lower() for h in rows[0]]
    i_ind, i_nom, i_prov = cols(hdr, "indicativo", "id"), cols(hdr, "nombre", "estacion"), cols(hdr, "provincia")
    i_alt, i_lat, i_lon = cols(hdr, "altitud"), cols(hdr, "latitud", "lat"), cols(hdr, "longitud", "lon")
    features = []
    for r in rows[1:]:
        props = {}
        if i_ind is not None: props["indicativo"] = r[i_ind].strip()
        if i_nom is not None: props["nombre"] = r[i_nom].strip()
        if i_prov is not None: props["provincia"] = r[i_prov].strip()
        if i_alt is not None: props["altitud"] = num(r[i_alt])
        coord = punto(r[i_lat] if i_lat is not None else None,
                      r[i_lon] if i_lon is not None else None)
        features.append({"type": "Feature",
                         "geometry": {"type": "Point", "coordinates": coord} if coord else None,
                         "properties": props})
    con = sum(1 for f in features if f["geometry"])
    guardar("aemet_normales", "Valores climatológicos normales 1981-2010 · estaciones", "AEMET",
            url_idx, "CC BY 4.0 (AEMET)", fc(features),
            "CSV índice AEMET -> estaciones (coords si vienen)",
            nota=f"{con} de {len(features)} con coordenadas en el índice",
            aviso="normales 1981-2010; las series se descargan por estación")
    os.path.exists(tmp) and os.unlink(tmp)


if __name__ == "__main__":
    print("OLEADA 1 v2 — CSV/JSON ministerios -> GeoJSON", "(PROBAR)" if PROBAR else "")
    for fn in (mivau, subastas, telecom, flota, recarga_ve, guardia_civil, aemet_normales):
        try:
            fn()
        except Exception as e:
            print(f"  !! {fn.__name__}: {type(e).__name__}: {e}")
    print(f"\n{len(RESULTADOS)} capas")
    print(json.dumps([{"base": r["base"], "features": r["features"]} for r in RESULTADOS],
                     ensure_ascii=False, indent=1))