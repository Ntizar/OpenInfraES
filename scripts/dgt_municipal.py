#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parque de vehículos y conductores por municipio (DGT), por CÓDIGO INE.

Preguntas que el visor no sabía contestar y que tienen respuesta oficial municipal:
«¿cuántos coches hay en Cuenca?», «¿cuántos conductores por habitante?», «¿qué edad media
tiene el parque?», «¿cuánto diésel queda?». Ninguna sale del padrón ni del Censo: es el
registro de vehículos de la DGT, con su año de foto.

Fuente (pública, sin clave, 3 MB):
  https://www.dgt.es/export/sites/web-DGT/.galleries/downloads/dgt-en-cifras/informacion_municipal/
      Datos-municipales-general/DatosMunicipalesGeneral_<año>.xlsx

  · un libro, una hoja, una fila por municipio (8.176 en el libro de 2025) con el CÓDIGO INE de 5 dígitos, así
    que **no hay cruce por nombre**;
  · trae parque por tipo, antigüedad media, propulsión, distintivo ambiental y censo de
    conductores; la población que trae la usamos solo para cuadrar, las tasas se hacen con la
    población del padrón que ya está en la capa municipal (y se dice);
  · las filas de «municipio sin especificar» no existen en la capa municipal y caen solas en el
    cruce por código.

Escribe:
  datos/dgt_municipal.geojson       punto en el centro del bbox municipal · parque y conductores
  datos/dgt_municipal_recibo.json   recibo para la ficha de Fuentes del visor
  datos/dgt/parque_municipal.json   {municipios: {cod_ine: {...}}} · para el chat y el mart

    python3 scripts/dgt_municipal.py                # descarga, escribe capa y aplica a municipios
    python3 scripts/dgt_municipal.py --solo-capas   # sin tocar municipios.geojson
"""
import json
import os
import sys
import time
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "dgt")
CACHE = os.path.expanduser("~/.cache/openinfraes-dgt")
UA = "OpenInfraES/1.0 (datos abiertos; contacto davidantizar.com)"
# La ruta cambió de «informacion-municipal» a «informacion_municipal» en el libro de 2025, así que
# se prueban las dos y se coge el año más nuevo publicado (el del año en curso no suele estar).
URLF = ("https://www.dgt.es/export/sites/web-DGT/.galleries/downloads/dgt-en-cifras/"
        "{carpeta}/Datos-municipales-general/DatosMunicipalesGeneral_{anyo}.xlsx")
ANYO = None
URL = None

# cabecera del libro → nombre en la capa. Solo lo que se usa y se entiende.
COLS = {
    "Censo Conductores": "conductores",
    "Parque Total": "parque_total",
    "Parque Turismos": "turismos",
    "Parque Motocicletas": "motocicletas",
    "Parque Furgonetas": "furgonetas",
    "Parque Camiones": "camiones",
    "Parque Ciclomotores": "ciclomotores",
    "Antigüedad Media de Turismos": "antiguedad_turismos",
    "Antigüedad Media del Parque (<25 años)": "antiguedad_parque",
}
# columnas que solo se usan para las proporciones (miles o unidades del mismo parque)
PROP = {
    "Diesel": "diesel",
    "Gasolina": "gasolina",
    "Electrificado": "electrificado",
    "Distintivo ECO": "eco",
    "Distintivo 0": "cero",
}

ORDEN = ["conductores", "conductores_1000_hab", "parque_total", "turismos", "motocicletas",
         "furgonetas", "camiones", "ciclomotores", "vehiculos_1000_hab", "turismos_1000_hab",
         "antiguedad_turismos", "antiguedad_parque", "pct_diesel", "pct_gasolina",
         "pct_electrificado", "pct_eco_cero", "anyo_parque"]
# Lo que se copia al polígono municipal: lo que se responde en la ficha, no las 17.
APLICAR = ["conductores", "parque_total", "turismos", "vehiculos_1000_hab",
           "turismos_1000_hab", "antiguedad_turismos", "pct_electrificado", "anyo_parque"]


def descarga():
    """Baja el libro a caché una vez (3 MB) y devuelve la ruta.

    Prueba el año en curso y los tres anteriores, en las dos carpetas conocidas; se queda con el
    primero que contesta con un xlsx de verdad. Rellena ANYO y URL (que van en el recibo).
    """
    global ANYO, URL
    os.makedirs(CACHE, exist_ok=True)
    a = int(time.strftime("%Y", time.gmtime()))
    errores = []
    for anyo in (a, a - 1, a - 2, a - 3):
        for carpeta in ("informacion_municipal", "informacion-municipal"):
            u = URLF.format(carpeta=carpeta, anyo=anyo)
            destino = os.path.join(CACHE, "DatosMunicipalesGeneral_%d.xlsx" % anyo)
            if os.path.exists(destino) and os.path.getsize(destino) > 1_000_000:
                ANYO, URL = anyo, u
                return destino
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (OpenInfraES)"})
            tmp = destino + ".tmp"
            try:
                with urllib.request.urlopen(req, timeout=180) as r, open(tmp, "wb") as f:
                    while True:
                        trozo = r.read(1 << 20)
                        if not trozo:
                            break
                        f.write(trozo)
            except Exception as e:
                errores.append("%s (%s)" % (anyo, e))
                continue
            if os.path.getsize(tmp) < 100_000:
                os.remove(tmp)
                errores.append("%s no es un xlsx" % anyo)
                continue
            os.replace(tmp, destino)
            ANYO, URL = anyo, u
            return destino
    motivo = "ningún libro municipal descargable: " + "; ".join(errores[-4:])
    if _heredar(motivo):
        return None
    raise SystemExit("DGT: " + motivo)


def _heredar(motivo):
    """Sin libro nuevo pero con dato anterior: se conserva y el recibo lo declara (rc=0).

    La DGT devuelve 503 a rachas (medido 21-dic-2026: 2023 y 2024). Que su web esté caída no es
    que este script se haya roto: sin esto, una tarde de 503 tumbaba el semanal entero.
    """
    ruta_gj = os.path.join(DATOS, "dgt_municipal.geojson")
    ruta_rec = os.path.join(DATOS, "dgt_municipal_recibo.json")
    if not (os.path.exists(ruta_gj) and os.path.exists(ruta_rec)):
        return False
    try:
        rec = json.load(open(ruta_rec, encoding="utf-8"))
    except (OSError, ValueError):
        rec = {}
    rec["estado"] = "heredado"
    rec["motivo"] = motivo[:200]
    rec["heredado_en"] = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())
    with open(ruta_rec, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    print("  aviso: se mantiene el dato anterior de DGT (%s)" % motivo[:140], flush=True)
    return True


def _num(v):
    """Celda del Excel → número o None. Un vacío es «sin dato», no un cero."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    t = str(v).strip().replace(".", "").replace(",", ".")
    try:
        return float(t) if t else None
    except ValueError:
        return None


def lee(ruta):
    """{cod_ine: {campo: valor}} del libro de la DGT (una fila por municipio)."""
    import openpyxl

    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    filas = ws.iter_rows(values_only=True)
    cab = None
    muni = {}
    for fila in filas:
        if cab is None:
            if fila and any("C" in str(c) and "digo INE" in str(c) for c in fila[:3]):
                cab = [str(c).strip() if c is not None else "" for c in fila]
            continue
        f = dict(zip(cab, fila))
        cod = str(f.get("Código INE") or "").strip()
        if len(cod) == 4 and cod.isdigit():
            cod = "0" + cod          # hay libros que pierden el cero a la izquierda
        if len(cod) != 5 or not cod.isdigit():
            continue
        campos = {}
        for col, clave in COLS.items():
            v = _num(f.get(col))
            if v is not None:
                campos[clave] = int(v) if float(v) == int(v) else round(float(v), 2)
        prop = {}
        for col, clave in PROP.items():
            v = _num(f.get(col))
            if v is not None:
                prop[clave] = float(v)
        total = campos.get("parque_total") or 0
        if total > 0:
            # proporciones sobre el parque total del propio municipio (la DGT ya las cuenta así)
            if "diesel" in prop:
                campos["pct_diesel"] = round(100.0 * prop["diesel"] / total, 1)
            if "gasolina" in prop:
                campos["pct_gasolina"] = round(100.0 * prop["gasolina"] / total, 1)
            if "electrificado" in prop:
                campos["pct_electrificado"] = round(100.0 * prop["electrificado"] / total, 1)
            if "eco" in prop or "cero" in prop:
                campos["pct_eco_cero"] = round(
                    100.0 * (prop.get("eco", 0.0) + prop.get("cero", 0.0)) / total, 1)
        if "antiguedad_turismos" in campos:
            campos["antiguedad_turismos"] = round(float(campos["antiguedad_turismos"]), 1)
        if "antiguedad_parque" in campos:
            campos["antiguedad_parque"] = round(float(campos["antiguedad_parque"]), 1)
        if len(campos) <= 1:
            continue
        muni[cod] = campos
    wb.close()
    return muni


def main():
    aplicar = "--solo-capas" not in sys.argv
    t0 = time.time()
    os.makedirs(SALIDA, exist_ok=True)

    ruta_x = descarga()
    if ruta_x is None:          # sin descarga pero con dato anterior: aviso y rc=0
        return 0
    print(f"libro DGT {ANYO}: {os.path.getsize(ruta_x)/1e6:.1f} MB", flush=True)
    muni = lee(ruta_x)
    print(f"  {len(muni)} municipios con parque de vehículos", flush=True)

    # Posición de dibujo y población (padrón) de la capa municipal ya generada.
    gj = json.load(open(os.path.join(DATOS, "municipios.geojson"), encoding="utf-8"))
    base, xy = {}, {}
    for f in gj["features"]:
        p = f.get("properties") or {}
        cod = str(p.get("cod_ine") or "")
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
            xy[cod] = [round((min(xs) + max(xs)) / 2, 5), round((min(ys) + max(ys)) / 2, 5)]
            base[cod] = {"nombre": p.get("nombre"), "provincia_nombre": p.get("provincia_nombre"),
                         "poblacion": p.get("poblacion")}
    del gj

    # Tasas por 1.000 habitantes con la población del padrón de la capa municipal: así se puede
    # comparar un municipio pequeño con uno grande y la vara es la misma que en el resto del visor.
    for cod, campos in muni.items():
        campos["anyo_parque"] = ANYO
        pob = (base.get(cod) or {}).get("poblacion")
        if isinstance(pob, (int, float)) and pob > 0:
            if campos.get("parque_total"):
                campos["vehiculos_1000_hab"] = round(campos["parque_total"] * 1000.0 / pob, 1)
            if campos.get("turismos"):
                campos["turismos_1000_hab"] = round(campos["turismos"] * 1000.0 / pob, 1)
            if campos.get("conductores"):
                campos["conductores_1000_hab"] = round(campos["conductores"] * 1000.0 / pob, 1)

    puntos = []
    for cod, campos in muni.items():
        if cod not in xy:
            continue
        p = {"cod_ine": cod, "municipio": base[cod]["nombre"],
             "provincia": base[cod]["provincia_nombre"]}
        p.update({k: campos[k] for k in ORDEN if k in campos})
        puntos.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": xy[cod]},
                       "properties": p})
    ruta = os.path.join(DATOS, "dgt_municipal.geojson")
    with open(ruta + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": puntos}, f,
                  ensure_ascii=False, separators=(",", ":"))
    os.replace(ruta + ".tmp", ruta)
    print(f"  dgt_municipal.geojson: {len(puntos)} puntos · "
          f"{os.path.getsize(ruta)/1e6:.2f} MB", flush=True)

    tot_parque = sum(c.get("parque_total") or 0 for c in muni.values())
    tot_tur = sum(c.get("turismos") or 0 for c in muni.values())
    tot_cond = sum(c.get("conductores") or 0 for c in muni.values())
    print(f"  cuadre: {tot_parque:,} vehículos · {tot_tur:,} turismos · "
          f"{tot_cond:,} conductores en los municipios con dato", flush=True)

    recibo = {
        "capa": "dgt-parque-vehicular",
        "titulo": f"Parque de vehículos por municipio (DGT {ANYO})",
        "fuente": "DGT", "editor": "DGT · información municipal",
        "licencia": "datos abiertos DGT · reutilización con atribución",
        "url": URL, "origen": "fichero",
        "metodo": ("libro Excel «Datos municipales · información general» de la DGT leído por código "
                   "INE de 5 dígitos; tasas por 1.000 habitantes con el padrón de la capa municipal; "
                   "punto en el centro del bbox municipal, que solo sirve para dibujar"),
        "actualizado": str(ANYO), "descargado": time.strftime("%Y-%m-%d", time.gmtime()),
        "features": len(puntos), "bytes": os.path.getsize(ruta),
    }
    with open(os.path.join(DATOS, "dgt_municipal_recibo.json"), "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)

    salida = {
        "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "fuente": "DGT · parque de vehículos y conductores por municipio",
        "url": URL, "anyo": ANYO,
        "definiciones": {
            "conductores": "Titulares de algún permiso o licencia de conducción en vigor (31 dic)",
            "conductores_1000_hab": "Conductores por cada 1.000 habitantes del padrón",
            "parque_total": "Automóviles registrados en el municipio (sin bajas definitivas ni temporales)",
            "turismos": "Turismos",
            "motocicletas": "Motocicletas",
            "furgonetas": "Furgonetas",
            "camiones": "Camiones",
            "ciclomotores": "Ciclomotores",
            "vehiculos_1000_hab": "Vehículos por cada 1.000 habitantes del padrón",
            "turismos_1000_hab": "Turismos por cada 1.000 habitantes del padrón",
            "antiguedad_turismos": "Antigüedad media de los turismos de menos de 25 años (DGT)",
            "antiguedad_parque": "Antigüedad media del parque de menos de 25 años (DGT)",
            "pct_diesel": "% del parque total con propulsión diésel (DGT)",
            "pct_gasolina": "% del parque total con propulsión gasolina (DGT)",
            "pct_electrificado": "% del parque total en la categoría «electrificado» de la DGT",
            "pct_eco_cero": "% del parque total con distintivo ambiental ECO o CERO (DGT)",
        },
        "municipios": muni,
    }
    ruta_j = os.path.join(SALIDA, "parque_municipal.json")
    with open(ruta_j + ".tmp", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(ruta_j + ".tmp", ruta_j)

    if aplicar:
        ruta_m = os.path.join(DATOS, "municipios.geojson")
        gj = json.load(open(ruta_m, encoding="utf-8"))
        puestos = 0
        for f in gj["features"]:
            p = f["properties"]
            datos = muni.get(str(p.get("cod_ine") or ""))
            if not datos:
                continue
            for c in APLICAR:
                if c in datos:
                    p[c] = datos[c]
                    puestos += 1
        with open(ruta_m + ".tmp", "w", encoding="utf-8") as f:
            json.dump(gj, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(ruta_m + ".tmp", ruta_m)
        print(f"  municipios.geojson: {puestos} campos puestos", flush=True)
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
            f_dgt = f"DGT · parque de vehículos ({ANYO})"
            if f_dgt not in fuentes:
                fuentes.append(f_dgt)
            rr["enriquecido"] = {
                "por": "scripts/ine_perfil_municipal.py + scripts/sepe_paro.py + scripts/dgt_municipal.py",
                "fecha": salida["generado"], "campos": campos, "fuentes": fuentes,
                "aviso": "municipios.py regenera la capa SIN estos campos: volver a lanzar "
                         "ine_perfil_municipal.py, sepe_paro.py y dgt_municipal.py después",
            }
            with open(rec, "w", encoding="utf-8") as f:
                json.dump(rr, f, ensure_ascii=False, indent=1)

    print(f"hecho en {time.time()-t0:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
