#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deuda viva de los ayuntamientos por municipio (Ministerio de Hacienda), por CÓDIGO INE.

La pregunta «¿cuánto debe mi ayuntamiento?» tiene respuesta oficial, pública y municipal: la
Secretaría General de Financiación Autonómica y Local publica cada ejercicio la deuda viva de
TODOS los ayuntamientos a 31 de diciembre, en miles de euros, con la provincia y el código de
municipio de la DGT/INE de 3 dígitos (provincia 2 + municipio 3 = CÓDIGO INE de 5).

Fuente (sin clave, ~0,7 MB por ejercicio):
  https://www.hacienda.gob.es/cdi/sist%20financiacion%20y%20deuda/informaceells/<año>/
      deuda-viva-ayuntamientos-<año>12.xlsx

Lo que se calcula:
  · deuda_viva         € de deuda viva a 31/12 (el libro la da en miles de €, se pasa a €)
  · deuda_hab          € de deuda por habitante (población del padrón de la capa municipal)
  · pct_var_deuda      variación % respecto al ejercicio anterior (solo si había deuda > 0)

Escribe:
  datos/deuda_municipal.geojson     punto en el centro del bbox municipal
  datos/deuda_municipal_recibo.json recibo para Fuentes del visor
  datos/hacienda/deuda_municipal.json {municipios: {cod_ine: {...}}}

    python3 scripts/deuda_municipal.py
    python3 scripts/deuda_municipal.py --solo-capas
"""
import json
import os
import sys
import time
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "hacienda")
CACHE = os.path.expanduser("~/.cache/openinfraes-hacienda")
URLF = ("https://www.hacienda.gob.es/cdi/sist%20financiacion%20y%20deuda/"
        "informacioneells/{a}/deuda-viva-ayuntamientos-{a}12.xlsx")


def url(anyo):
    return URLF.format(a=anyo)
ANYO = 2025
ANYO_PREV = ANYO - 1

ORDEN = ["deuda_viva", "deuda_hab", "pct_var_deuda", "anyo_deuda"]
APLICAR = ["deuda_viva", "deuda_hab", "anyo_deuda"]


def descarga(anyo):
    """Baja el libro del ejercicio a caché (una vez) y devuelve la ruta."""
    os.makedirs(CACHE, exist_ok=True)
    destino = os.path.join(CACHE, "deuda_ayto_%d.xlsx" % anyo)
    if os.path.exists(destino) and os.path.getsize(destino) > 100_000:
        return destino
    req = urllib.request.Request(url(anyo), headers={"User-Agent": "Mozilla/5.0 (OpenInfraES)"})
    tmp = destino + ".tmp"
    with urllib.request.urlopen(req, timeout=180) as r, open(tmp, "wb") as f:
        while True:
            trozo = r.read(1 << 20)
            if not trozo:
                break
            f.write(trozo)
    os.replace(tmp, destino)
    return destino


def lee(ruta):
    """{cod_ine: {deuda_viva (€), nombre}} del libro de ayuntamientos."""
    import openpyxl

    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    cab = None
    muni = {}
    for fila in ws.iter_rows(values_only=True):
        if cab is None:
            if fila and any(str(c or "").strip() == "Código Municipio" for c in fila):
                cab = [str(c or "").strip() for c in fila]
                i_prov = next(i for i, c in enumerate(cab) if c.startswith("Código Provincia"))
                i_mun = next(i for i, c in enumerate(cab) if c == "Código Municipio")
                i_nom = next(i for i, c in enumerate(cab) if c == "Municipio")
                i_deu = next(i for i, c in enumerate(cab) if c.startswith("Deuda viva"))
            continue
        prov, mun = fila[i_prov], fila[i_mun]
        if prov is None or mun is None:
            continue
        cod = str(prov).strip().zfill(2) + str(mun).strip().split(".")[0].zfill(3)
        if len(cod) != 5 or not cod.isdigit():
            continue
        deu = fila[i_deu]
        if deu is None or str(deu).strip() == "":
            continue
        try:
            # el libro está en miles de euros
            muni[cod] = {"deuda_viva": int(round(float(deu) * 1000.0)),
                         "nombre": str(fila[i_nom] or "").strip()}
        except (TypeError, ValueError):
            continue
    wb.close()
    return muni


def main():
    aplicar = "--solo-capas" not in sys.argv
    t0 = time.time()
    os.makedirs(SALIDA, exist_ok=True)

    ruta = descarga(ANYO)
    muni = lee(ruta)
    print("libro Hacienda %d: %d ayuntamientos" % (ANYO, len(muni)), flush=True)
    prev = {}
    try:
        prev = lee(descarga(ANYO_PREV))
        print("libro Hacienda %d: %d ayuntamientos (para la variación)"
              % (ANYO_PREV, len(prev)), flush=True)
    except Exception as e:                       # sin el año anterior no se cae la capa
        print("  aviso: sin %d (%s); pct_var_deuda no se calcula" % (ANYO_PREV, e), flush=True)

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

    for cod, d in muni.items():
        d["anyo_deuda"] = ANYO
        pob = (base.get(cod) or {}).get("poblacion")
        if isinstance(pob, (int, float)) and pob > 0:
            d["deuda_hab"] = int(round(d["deuda_viva"] / float(pob)))
        p = prev.get(cod)
        if p and p.get("deuda_viva", 0) > 0:
            d["pct_var_deuda"] = round(100.0 * (d["deuda_viva"] - p["deuda_viva"]) / p["deuda_viva"], 1)

    puntos = []
    for cod, d in muni.items():
        if cod not in xy:
            continue
        prop = {"cod_ine": cod, "municipio": base[cod]["nombre"],
                "provincia": base[cod]["provincia_nombre"]}
        prop.update({k: d[k] for k in ORDEN if k in d})
        puntos.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": xy[cod]},
                       "properties": prop})
    ruta_g = os.path.join(DATOS, "deuda_municipal.geojson")
    with open(ruta_g + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": puntos}, f,
                  ensure_ascii=False, separators=(",", ":"))
    os.replace(ruta_g + ".tmp", ruta_g)

    tot = sum(d["deuda_viva"] for d in muni.values())
    con_deuda = sum(1 for d in muni.values() if d["deuda_viva"] > 0)
    print("  deuda_municipal.geojson: %d puntos · %.2f MB" % (len(puntos), os.path.getsize(ruta_g) / 1e6))
    print("  cuadre: %.3f M€ (miles de M€) en %d ayuntamientos · %d con deuda > 0"
          % (tot / 1e6, len(muni), con_deuda), flush=True)

    recibo = {
        "capa": "deuda-municipal",
        "titulo": "Deuda viva de los ayuntamientos (Hacienda, 31/12/%d)" % ANYO,
        "fuente": "MINHAP", "editor": "Ministerio de Hacienda · Secretaría General de Financiación Autonómica y Local",
        "licencia": "Reutilización Ley 37/2007",
        "url": url(ANYO), "origen": "fichero",
        "metodo": ("libro Excel «Deuda viva de los Ayuntamientos» a 31/12 (miles €); código INE "
                   "de 5 dígitos (provincia 2 + municipio 3); deuda por habitante con el padrón "
                   "de la capa municipal; variación % frente al ejercicio anterior; punto en el "
                   "centro del bbox municipal, que solo sirve para dibujar"),
        "actualizado": str(ANYO), "descargado": time.strftime("%Y-%m-%d", time.gmtime()),
        "features": len(puntos), "bytes": os.path.getsize(ruta_g),
    }
    with open(os.path.join(DATOS, "deuda_municipal_recibo.json"), "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)

    salida = {
        "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "fuente": "Ministerio de Hacienda · deuda viva de los ayuntamientos a 31/12",
        "url": url(ANYO), "anyo": ANYO,
        "definiciones": {
            "deuda_viva": "Deuda viva del ayuntamiento a 31 de diciembre (€), tal como la declara "
                          "la Secretaría General de Financiación Autonómica y Local",
            "deuda_hab": "Deuda viva por habitante (€/hab) con la población del padrón",
            "pct_var_deuda": "Variación % de la deuda viva respecto al 31/12 del año anterior",
            "anyo_deuda": "Año de la foto de deuda viva (31/12)",
        },
        "municipios": {c: {k: d[k] for k in ORDEN if k in d} for c, d in muni.items()},
    }
    ruta_j = os.path.join(SALIDA, "deuda_municipal.json")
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
            f_hac = "Hacienda · deuda viva de los ayuntamientos (%d)" % ANYO
            if f_hac not in fuentes:
                fuentes.append(f_hac)
            rr["enriquecido"] = {
                "por": "scripts/ine_perfil_municipal.py + scripts/sepe_paro.py + "
                       "scripts/dgt_municipal.py + scripts/deuda_municipal.py",
                "fecha": salida["generado"], "campos": campos, "fuentes": fuentes,
                "aviso": "municipios.py regenera la capa SIN estos campos: volver a lanzar "
                         "ine_perfil_municipal.py, sepe_paro.py, dgt_municipal.py y "
                         "deuda_municipal.py después",
            }
            with open(rec, "w", encoding="utf-8") as f:
                json.dump(rr, f, ensure_ascii=False, indent=1)

    print("hecho en %.0f s" % (time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
