#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Perfil municipal limpio: tejido productivo y vivienda turística, por CÓDIGO INE.

Dos preguntas que un agente se hace al plantear un proyecto y que el visor no respondía:
«¿de qué vive este municipio?» y «¿cuánta presión turística tiene?». Las dos tienen respuesta
oficial, municipal y con código, así que entran sin estimaciones.

Fuentes (públicas, sin clave):

  69995  Censo de Población · ocupados de 16+ por municipio (>=500 hab), sexo, edad y rama CNAE.
         CSV de jaxiT3, porque la API JSON contesta «No puede mostrarse por restricciones de
         volumen» (medido el 2026-12-01). El CSV trae el código en la primera columna
         («01001 Alegría-Dulantzi»), así que **no hay cruce por nombre**.
         https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/69995.csv
  39363  Viviendas turísticas, plazas y plazas por vivienda turística, por municipio (API Tempus3).
  39366  Porcentaje de viviendas turísticas sobre el total de viviendas censadas (API Tempus3).

Escribe:

  datos/tejido_productivo.geojson    punto en el centroide municipal · ocupados y % por rama
  datos/vivienda_turistica.geojson   punto en el centroide municipal · viviendas, plazas y %
  datos/ine/perfil_municipal.json    {municipios: {cod_ine: {...}}} · para el chat y el mart
  datos/ine/_recibo_perfil.json      recibo con cobertura real por campo

    python3 scripts/ine_perfil_municipal.py             # descarga y escribe capas
    python3 scripts/ine_perfil_municipal.py --aplicar   # y además inyecta en municipios.geojson

Reglas que aplica:
  · sin dato no se escribe el campo (nunca un 0 que parezca medido);
  · el año de cada bloque va en la ficha, no se supone;
  · los puntos van al centro del bbox del polígono municipal: es una posición de dibujo,
    no una sede, y así se declara.
"""
import json
import os
import re
import ssl
import sys
import time
import unicodedata
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "ine")
CACHE = os.path.expanduser("~/.cache/openinfraes-ine")
API = "https://servicios.ine.es/wstempus/js/ES"
UA = {"User-Agent": "Mozilla/5.0 (compatible; OpenInfraES/1.0)", "Accept": "application/json"}

CSV_OCUPACION = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/69995.csv"
TABLA_TURISMO = "39363"      # viviendas turísticas y plazas
TABLA_TURISMO_PCT = "39366"  # % sobre viviendas censadas

# www.ine.es sirve la CADENA INCOMPLETA: manda su certificado y nada más, sin el intermedio de la
# FNMT, así que cualquier cliente con verificación estricta falla («unable to verify the first
# certificate», medido 14-dic-2026 con curl, openssl y urllib). No es la VM ni el almacén de CAs.
# El intermedio está publicado por el propio emisor (campo AIA del certificado): se baja una vez,
# se cachea y se añade al contexto. Si no se puede bajar, se sigue con la verificación normal y el
# aviso lo dice — nunca se desactiva la verificación para «que funcione».
CA_FNMT = "http://www.cert.fnmt.es/certs/ACCOMP.crt"
CA_CACHE = os.path.join(CACHE, "fnmt-accomp.der")
_CTX = None


def contexto():
    global _CTX
    if _CTX is not None:
        return _CTX
    ctx = ssl.create_default_context()
    try:
        if not os.path.exists(CA_CACHE) or os.path.getsize(CA_CACHE) < 500:
            os.makedirs(CACHE, exist_ok=True)
            with urllib.request.urlopen(CA_FNMT, timeout=20) as r:
                datos = r.read()
            with open(CA_CACHE, "wb") as f:
                f.write(datos)
        with open(CA_CACHE, "rb") as f:
            ctx.load_verify_locations(cadata=f.read())
    except Exception as e:
        print(f"  aviso: intermedio FNMT no disponible ({type(e).__name__}); "
              f"la descarga del INE puede fallar al verificar", flush=True)
    _CTX = ctx
    return ctx

RAMAS = {
    "Agricultura, ganadería y pesca": "agrario",
    "Industria": "industria",
    "Construcción": "construccion",
    "Servicios": "servicios",
}


def get(ruta, intentos=3, timeout=120):
    url = ruta if ruta.startswith("http") else API + ruta
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout, context=contexto()) as f:
                return json.loads(f.read().decode("utf-8"))
        except Exception as e:
            if i == intentos - 1:
                print(f"  aviso: {ruta} ({e})", flush=True)
                return None
            time.sleep(2 * (i + 1))


def limpia(s):
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def mapa_municipios(tabla, grupo):
    """{nombre_limpio: cod_ine} desde los valores del grupo territorial (traen Codigo)."""
    valores = get(f"/VALORES_GRUPOSTABLA/{tabla}/{grupo}") or []
    mapa = {}
    for v in valores:
        cod = str(v.get("Codigo") or "")
        if len(cod) == 5 and cod.isdigit():
            mapa[limpia(v.get("Nombre"))] = cod
    return mapa


def descarga_csv(url, destino):
    """Baja el CSV a caché una vez (256 MB): la API JSON se niega por volumen."""
    os.makedirs(CACHE, exist_ok=True)
    if os.path.exists(destino) and os.path.getsize(destino) > 200_000_000:
        return destino
    tmp = destino + ".tmp"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (OpenInfraES)"})
    with urllib.request.urlopen(req, timeout=600, context=contexto()) as r, open(tmp, "wb") as f:
        while True:
            trozo = r.read(1 << 20)
            if not trozo:
                break
            f.write(trozo)
    os.replace(tmp, destino)
    return destino


def ocupacion():
    """{cod: {ocupados, pct_agrario, ...}} del año más reciente publicado (16+ años, ambos sexos).

    El CSV trae TODOS los años, edades y sexos: 256 MB. Se filtra en streaming para no
    cargar el fichero en memoria (la VM tiene 3,9 GB y sin swap).
    """
    ruta = descarga_csv(CSV_OCUPACION, os.path.join(CACHE, "69995.csv"))
    por_clave = {}      # (cod, rama) -> (anyo, valor)
    anyo_max = 0
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        cabeza = f.readline()
        if "Municipios" not in cabeza:
            raise SystemExit("CSV 69995 con cabecera inesperada: " + cabeza[:80])
        for linea in f:
            partes = linea.rstrip("\r\n").split(";")
            if len(partes) < 6:
                continue
            if partes[1] != "16 y más años" or partes[2] != "Total":
                continue
            rama = RAMAS.get(partes[3])
            if rama is None and partes[3] != "Total CNAE":
                continue
            m = re.match(r"^(\d{5})\s+(.*)$", partes[0])
            if not m:
                continue
            try:
                valor = float(partes[5].replace(".", "").replace(",", "."))
                anyo = int(partes[4])
            except ValueError:
                continue
            clave = (m.group(1), rama or "total")
            if clave not in por_clave or anyo > por_clave[clave][0]:
                por_clave[clave] = (anyo, valor)
            anyo_max = max(anyo_max, anyo)

    muni = {}
    for (cod, rama), (anyo, valor) in por_clave.items():
        if anyo != anyo_max:
            continue
        muni.setdefault(cod, {})[f"ocupados_{rama}"] = valor
    for cod, campos in muni.items():
        total = campos.get("ocupados_total")
        if not total or total <= 0:
            continue
        campos["ocupados"] = int(round(total))
        for rama in RAMAS.values():
            v = campos.pop(f"ocupados_{rama}", None)
            if v is not None:
                campos[f"pct_{rama}"] = round(100.0 * v / total, 1)
        campos.pop("ocupados_total", None)
        campos["anyo_ocupacion"] = anyo_max
    return muni


def turismo():
    """{cod: {viv_turisticas, plazas_turisticas, plazas_por_vivienda, pct_viv_turisticas}}."""
    grupos = {g["Id"]: g["Nombre"] for g in (get(f"/GRUPOS_TABLA/{TABLA_TURISMO}") or [])}
    grupo_mun = next((i for i, n in grupos.items() if "municip" in n.lower()), None)
    grupo_dato = next((i for i, n in grupos.items() if "vivienda" in n.lower() or "plaza" in n.lower()), None)
    if not grupo_mun or not grupo_dato:
        raise SystemExit("39363 sin grupos esperados: " + str(grupos))
    mapa = mapa_municipios(TABLA_TURISMO, grupo_mun)
    datos = get(f"/DATOS_TABLA/{TABLA_TURISMO}?nult=1") or []

    muni, anyo = {}, None
    for s in datos:
        partes = [p.strip() for p in (s.get("Nombre") or "").split(".")]
        cod = mapa.get(limpia(partes[0]))
        if not cod or len(partes) < 2:
            continue
        campo = None
        que = limpia(partes[1])
        if que.startswith("viviendas turisticas"):
            campo = "viv_turisticas"
        elif que.startswith("plazas por vivienda"):
            campo = "plazas_por_vivienda"
        elif que.startswith("plazas"):
            campo = "plazas_turisticas"
        if not campo:
            continue
        d = (s.get("Data") or [{}])[-1]
        if d.get("Secreto") or d.get("Valor") is None:
            continue
        muni.setdefault(cod, {})[campo] = round(float(d["Valor"]), 2)
        anyo = d.get("Anyo") or anyo

    # Porcentaje sobre viviendas censadas (tabla aparte, misma fecha)
    grupos = {g["Id"]: g["Nombre"] for g in (get(f"/GRUPOS_TABLA/{TABLA_TURISMO_PCT}") or [])}
    grupo_mun = next((i for i, n in grupos.items() if "municip" in n.lower()), None)
    if grupo_mun:
        mapa = mapa_municipios(TABLA_TURISMO_PCT, grupo_mun)
        for s in (get(f"/DATOS_TABLA/{TABLA_TURISMO_PCT}?nult=1") or []):
            partes = [p.strip() for p in (s.get("Nombre") or "").split(".")]
            cod = mapa.get(limpia(partes[0]))
            if not cod:
                continue
            d = (s.get("Data") or [{}])[-1]
            if d.get("Secreto") or d.get("Valor") is None:
                continue
            muni.setdefault(cod, {})["pct_viv_turisticas"] = round(float(d["Valor"]), 2)

    for campos in muni.values():
        if anyo:
            campos["anyo_turismo"] = anyo
    return muni


def centroides():
    """{cod_ine: [lon, lat]} en el centro del bbox municipal (posición de dibujo, no sede)."""
    ruta = os.path.join(DATOS, "municipios.geojson")
    gj = json.load(open(ruta, encoding="utf-8"))
    salida = {}
    for f in gj["features"]:
        cod = str((f.get("properties") or {}).get("cod_ine") or "")
        geom = f.get("geometry") or {}
        coords = geom.get("coordinates")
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
            salida[cod] = [round((min(xs) + max(xs)) / 2, 5), round((min(ys) + max(ys)) / 2, 5)]
    return salida


def escribe_capa(nombre, titulo, campos_orden, muni, cods, base):
    """GeoJSON de puntos: un punto por municipio con dato. Sin dato no hay punto."""
    puntos = []
    for cod in cods:
        campos = muni.get(cod)
        xy = base.get(cod)
        if not campos or not xy:
            continue
        props = {"cod_ine": cod, "municipio": None, "provincia": None}
        props["municipio"] = (base[cod].get("nombre") if isinstance(base[cod], dict) else None)
        props.update({k: campos[k] for k in campos_orden if k in campos})
        if len(props) <= 3:
            continue
        puntos.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": xy},
                       "properties": props})
    ruta = os.path.join(DATOS, nombre)
    with open(ruta + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": puntos}, f,
                  ensure_ascii=False, separators=(",", ":"))
    os.replace(ruta + ".tmp", ruta)
    print(f"  {nombre}: {len(puntos)} puntos · {os.path.getsize(ruta)/1e6:.2f} MB", flush=True)
    return len(puntos)


def main():
    # Aplica por defecto: es lo que quiere el cron. `--solo-capas` deja los geojson sueltos y no
    # toca municipios.geojson (para inspeccionar sin ensuciar la capa base).
    aplicar = "--solo-capas" not in sys.argv
    t0 = time.time()
    os.makedirs(SALIDA, exist_ok=True)

    print("1/3 ocupados por rama (CSV 69995, 256 MB en streaming)…", flush=True)
    muni = ocupacion()
    print(f"    {len(muni)} municipios con ocupación · {time.time()-t0:.0f} s", flush=True)

    print("2/3 vivienda turística (39363 + 39366)…", flush=True)
    tur = turismo()
    for cod, campos in tur.items():
        muni.setdefault(cod, {}).update(campos)
    print(f"    {len(tur)} municipios con dato turístico", flush=True)

    print("3/3 centroides y capas…", flush=True)
    base = {}
    gj = json.load(open(os.path.join(DATOS, "municipios.geojson"), encoding="utf-8"))
    for f in gj["features"]:
        p = f.get("properties") or {}
        cod = str(p.get("cod_ine") or "")
        if cod:
            base[cod] = {"nombre": p.get("nombre"), "provincia_nombre": p.get("provincia_nombre")}
    xy = centroides()
    del gj

    def props(nombre, orden, origen):
        puntos = []
        for cod, campos in origen.items():
            if cod not in xy:
                continue
            p = {"cod_ine": cod, "municipio": base[cod]["nombre"],
                 "provincia": base[cod]["provincia_nombre"]}
            p.update({k: campos[k] for k in orden if k in campos})
            if len(p) <= 3:
                continue
            puntos.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": xy[cod]},
                           "properties": p})
        ruta = os.path.join(DATOS, nombre)
        with open(ruta + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "features": puntos}, f,
                      ensure_ascii=False, separators=(",", ":"))
        os.replace(ruta + ".tmp", ruta)
        print(f"  {nombre}: {len(puntos)} puntos · {os.path.getsize(ruta)/1e6:.2f} MB", flush=True)
        return len(puntos)

    orden_prod = ["ocupados", "pct_agrario", "pct_industria", "pct_construccion",
                  "pct_servicios", "anyo_ocupacion"]
    orden_tur = ["viv_turisticas", "plazas_turisticas", "plazas_por_vivienda",
                 "pct_viv_turisticas", "anyo_turismo"]
    n_prod = props("tejido_productivo.geojson", orden_prod, muni)
    n_tur = props("vivienda_turistica.geojson", orden_tur, muni)

    # Recibo por capa: es lo que `fuentes_visor.py` lee para la ficha de Fuentes. Sin recibo,
    # la capa sale como «sin declarar» aunque los datos estén bien.
    anyo_oc = max((m.get("anyo_ocupacion") or 0) for m in muni.values())
    anyo_tu = max((m.get("anyo_turismo") or 0) for m in muni.values())
    for capa, fichero, n, titulo, url, metodo, anyo in (
        ("tejido-productivo", "tejido_productivo.geojson", n_prod,
         "Ocupados por rama de actividad (Censo 2024)", CSV_OCUPACION,
         "CSV de jaxiT3 (tabla 69995), filtrado a 16+ años y ambos sexos; el municipio sale del "
         "código de la primera columna, sin cruce por nombre; punto en el centro del bbox municipal",
         anyo_oc),
        ("vivienda-turistica", "vivienda_turistica.geojson", n_tur,
         "Viviendas turísticas por municipio (INE)", f"https://www.ine.es/jaxiT3/Tabla.htm?t={TABLA_TURISMO}",
         "API Tempus3 (tablas 39363 y 39366) por código de municipio; punto en el centro del bbox "
         "municipal, que solo sirve para dibujar", anyo_tu),
    ):
        r = {"capa": capa, "titulo": titulo, "fuente": "INE", "editor": "INE",
             "licencia": "datos abiertos INE · reutilización con atribución",
             "url": url, "metodo": metodo, "origen": "api" if "Tempus3" in metodo else "fichero",  # 39363/39366 = API; 69995 = CSV
             "actualizado": str(anyo) if anyo else None,
             "descargado": time.strftime("%Y-%m-%d", time.gmtime()),
             "features": n, "bytes": os.path.getsize(os.path.join(DATOS, fichero))}
        json.dump(r, open(os.path.join(DATOS, capa.replace("-", "_") + "_recibo.json"), "w",
                          encoding="utf-8"), ensure_ascii=False, indent=1)

    salida = {
        "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "fuente": "INE · Censo de Población (ocupados por rama) y Viviendas turísticas",
        "url_csv": CSV_OCUPACION,
        "url_turismo": f"https://www.ine.es/jaxiT3/Tabla.htm?t={TABLA_TURISMO}",
        "definiciones": {
            "ocupados": "Personas de 16+ años ocupadas (Censo de Población)",
            "pct_agrario": "% de ocupados en agricultura, ganadería y pesca",
            "pct_industria": "% de ocupados en industria (CNAE B-E)",
            "pct_construccion": "% de ocupados en construcción",
            "pct_servicios": "% de ocupados en servicios",
            "viv_turisticas": "Viviendas con fines turísticos (registro INE)",
            "plazas_turisticas": "Plazas en viviendas turísticas",
            "pct_viv_turisticas": "% de viviendas turísticas sobre viviendas censadas",
        },
        "municipios": muni,
    }
    ruta = os.path.join(SALIDA, "perfil_municipal.json")
    with open(ruta + ".tmp", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(ruta + ".tmp", ruta)

    recibo = {
        "generado": salida["generado"],
        "segundos": round(time.time() - t0, 1),
        "municipios_con_datos": len(muni),
        "con_ocupados": sum(1 for m in muni.values() if "ocupados" in m),
        "con_industria": sum(1 for m in muni.values() if "pct_industria" in m),
        "con_viviendas_turisticas": sum(1 for m in muni.values() if m.get("viv_turisticas")),
        "puntos_tejido": n_prod,
        "puntos_vivienda_turistica": n_tur,
        "anyo_ocupacion": max((m.get("anyo_ocupacion") or 0) for m in muni.values()),
        "anyo_turismo": max((m.get("anyo_turismo") or 0) for m in muni.values()),
    }
    with open(os.path.join(SALIDA, "_recibo_perfil.json"), "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)
    print(json.dumps(recibo, ensure_ascii=False), flush=True)

    if aplicar:
        print("aplicando a municipios.geojson…", flush=True)
        campos_ap = ["ocupados", "pct_agrario", "pct_industria", "pct_construccion",
                     "pct_servicios", "viv_turisticas", "plazas_turisticas",
                     "pct_viv_turisticas", "plazas_por_vivienda",
                     "anyo_ocupacion", "anyo_turismo"]
        ruta_m = os.path.join(DATOS, "municipios.geojson")
        gj = json.load(open(ruta_m, encoding="utf-8"))
        puestos = 0
        for f in gj["features"]:
            p = f["properties"]
            datos = muni.get(str(p.get("cod_ine") or ""))
            if not datos:
                continue
            for c in campos_ap:
                if c in datos:
                    p[c] = datos[c]
                    puestos += 1
        with open(ruta_m + ".tmp", "w", encoding="utf-8") as f:
            json.dump(gj, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(ruta_m + ".tmp", ruta_m)
        print(f"  municipios.geojson: {puestos} campos nuevos", flush=True)
        sys.path.insert(0, os.path.join(RAIZ, "scripts"))
        from partir import partir
        partir("municipios", "municipios.geojson", "provincia", "provincia_nombre")
        # El recibo de municipios tiene que decir quién añadió estos campos: si no, el gate de
        # huellas ve el fichero cambiado y no sabe por qué (y `municipios.py` los borraría al
        # regenerar, que es lo que pasaría sin esta nota).
        rec = os.path.join(DATOS, "municipios_recibo.json")
        if os.path.exists(rec):
            with open(rec, encoding="utf-8") as f:
                rr = json.load(f)
            rr["enriquecido"] = {
                "por": "scripts/ine_perfil_municipal.py", "fecha": salida["generado"],
                "campos": campos_ap,
                "fuentes": ["INE 69995 · ocupados por rama (Censo)", "INE 39363/39366 · vivienda turística"],
                "aviso": "municipios.py regenera la capa SIN estos campos: volver a lanzar "
                         "ine_perfil_municipal.py --aplicar después",
            }
            with open(rec, "w", encoding="utf-8") as f:
                json.dump(rr, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
