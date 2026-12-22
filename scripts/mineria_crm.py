# -*- coding: utf-8 -*-
"""mineria_crm.py — yacimientos de materias primas críticas de España con tonelaje (GSEU 2024).

Fuente: GSEU (Geological Service for Europe), mapa de yacimientos de materias primas críticas
de Europa 2024. Albert & Bertrand (BRGM), Zenodo, DOI 10.5281/zenodo.15234833, CC BY 4.0.
Los datos de España los aportó el IGME-CSIC al proyecto entre abril y octubre de 2024.

Qué trae: los 31 yacimientos españoles (de 842 en 30 países) de la capa europea —solo
medianos, grandes y supergrandes— con la dotación total (producción acumulada + recursos),
recursos, reservas, producción acumulada y el estado de la explotación.

Qué NO es: una reserva probada ni una garantía de extracción. Es una evaluación geológica;
el tonelaje es de la sustancia indicada en `forma` (WO3, Cu metal, Li2O…), no de mineral bruto.

Uso:
    ~/.openinfraes-venv/bin/python scripts/mineria_crm.py            # descarga y escribe
    ~/.openinfraes-venv/bin/python scripts/mineria_crm.py --probar   # enseña, no escribe

Dependencias: openpyxl (está en ~/.openinfraes-venv). Descarga con urllib.

Notas medidas (22-dic-2026):
  - zenodo.org responde 403 «unusual traffic» desde esta IP; se usa el espejo de Wayback
    Machine del mismo fichero (md5 b6bf7923ee553c24fd77e5fe1421df27, el del registro Zenodo).
  - md5 del XLSX = el que publica Zenodo. Si cambia, se para: un v2 se revisa, no se hereda.
  - `dotacion_total` cuadra con recursos + producción cuando las reservas van dentro de los
    recursos (`reserva_en_recurso` = Sí); con San José (`No`) cuadra con recursos + reservas.
  - Alconchel: la coordenada del XLSX (42,55 N) cae en León y el proyecto está en Badajoz.
    No se corrige a mano: se marca con `revisar` en la ficha.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import sys
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
CACHE = os.path.expanduser("~/.cache/openinfraes-mineria")
HOY = datetime.date.today().isoformat()
CID = "mineria-crm"
UA = "Mozilla/5.0 (X11; Linux x86_64) OpenInfraES/1.0"

URL = "https://zenodo.org/records/15234833/files/Data_CRM_deposits_ABC_2024.xlsx?download=1"
URL_ESPEJO = ("https://web.archive.org/web/20250424113249id_/"
              "https://zenodo.org/records/15234833/files/Data_CRM_deposits_ABC_2024.xlsx")
MD5 = "b6bf7923ee553c24fd77e5fe1421df27"

# columnas del XLSX (fila 2 de la hoja «Data»), por índice: la fila 1 tiene celdas combinadas
COLS = ["nombre", "pais", "iso3", "tipo", "crm", "tamano", "lon", "lat", "confidencial",
        "dot", "forma", "minimo", "estado", "rec_t", "rec_tipo", "rec_cat", "rec_met",
        "rsv_t", "rsv_tipo", "rsv_cat", "rsv_met", "rsv_en_rec", "prod_t", "prod_tipo"]

SUSTANCIA = {"Cu": "Cobre", "W": "Wolframio", "Li": "Litio", "Fluorite": "Fluorita",
             "Sr": "Estroncio", "Baryte": "Barita", "Bi": "Bismuto", "Co": "Cobalto",
             "Ni": "Níquel", "Sb": "Antimonio", "Ta": "Tántalo"}

TAMANO = {"A": "Supergrande (A)", "B": "Grande (B)", "C": "Mediano (C)"}

ESTADO = {"operating": "En explotación",
          "operatingContinuously": "En explotación continua",
          "underDevelopment": "En desarrollo",
          "notOperating": "Parada (sin explotar)",
          "closed": "Cerrada",
          "feasibility": "En estudio de viabilidad",
          "abandoned": "Abandonada"}

REC_CAT = {"measuredIndicatedAndInferredMineralResource": "Medidos, indicados e inferidos",
           "measuredAndIndicatedMineralResource": "Medidos e indicados",
           "indicatedMineralResource": "Indicados",
           "indicatedAndInferredMineralResource": "Indicados e inferidos",
           "historicResourceEstimate": "Estimación histórica",
           "poorlyDocumented": "Poco documentado",
           "economicExploredResources": "Recursos explorados económicos",
           "potentiallyEconomicResources": "Recursos potencialmente económicos"}

REC_MET = {"NI43-101": "NI 43-101", "JORCCode": "JORC", "CIMstandards": "CIM",
           "NationalReportingCode": "Código nacional de reporte",
           "historicEstimate": "Estimación histórica",
           "nonCompliantResourceEstimate": "Sin código estándar"}

RSV_CAT = {"provedAndProbableOreReserves": "Probadas y probables"}

RSV_MET = {"NI43-101": "NI 43-101", "JORCCode": "JORC", "CIMstandards": "CIM",
           "nonCompliantReserveEstimate": "Sin código estándar"}

# Coordenadas del XLSX que no cuadran con el yacimiento. No se toca la geometría: se avisa.
REVISAR = {"Alconchel": ("La coordenada del conjunto europeo cae en León (42,55 N, -6,75 O); "
                         "el proyecto de Alconchel está en Badajoz. Coordenada de la fuente, "
                         "sin corregir.")}


def descarga():
    os.makedirs(CACHE, exist_ok=True)
    ruta = os.path.join(CACHE, "Data_CRM_deposits_ABC_2024.xlsx")
    for url in (URL, URL_ESPEJO):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                datos = r.read()
            if datos[:2] != b"PK":
                raise RuntimeError("no es un xlsx (%d bytes)" % len(datos))
            with open(ruta + ".tmp", "wb") as fh:
                fh.write(datos)
            os.replace(ruta + ".tmp", ruta)
            print("   descargado de %s (%d KB)" % (url.split("/")[2], len(datos) / 1024))
            return ruta
        except Exception as e:
            print("   fallo en %s: %s" % (url.split("/")[2], e))
    raise SystemExit("no se ha podido descargar el XLSX ni por Zenodo ni por Wayback: no se toca "
                     "el fichero anterior")


def lee(ruta):
    import openpyxl
    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    if "Data" not in wb.sheetnames:
        raise SystemExit("el XLSX no tiene la hoja «Data»: %s" % wb.sheetnames)
    filas = list(wb["Data"].iter_rows(values_only=True))
    cab = [str(c) for c in filas[1] if c]
    if "Deposit name" not in cab or "Total endowment (remaining + extracted amount of the commodity)" not in cab:
        raise SystemExit("cabecera inesperada en la hoja «Data»: %s" % cab[:8])
    crudos = []
    for f in filas[2:]:
        if not f or not f[0]:
            continue
        r = dict(zip(COLS, f))
        if r.get("pais") == "Spain":
            crudos.append(r)
    return crudos


def num(v):
    if v is None or v == "":
        return None
    try:
        return round(float(v), 1)          # siempre float: el esquema no admite mezclar int y float
    except (TypeError, ValueError):
        return None


def feature(r):
    lon, lat = round(float(r["lon"]), 5), round(float(r["lat"]), 5)
    p = {
        "nombre": " ".join(str(r["nombre"]).split()),
        "sustancia": SUSTANCIA.get(str(r["crm"]), str(r["crm"])),
        "forma": str(r["forma"]),
        "tamano": TAMANO.get(str(r["tamano"]), str(r["tamano"])),
        "clase_tamano": str(r["tamano"]),
        "situacion": ESTADO.get(str(r["estado"])) if r["estado"] else None,
        "dotacion_t": num(r["dot"]),
        "recurso_t": num(r["rec_t"]),
        "reserva_t": num(r["rsv_t"]),
        "produccion_t": num(r["prod_t"]),
        "categoria_recurso": REC_CAT.get(str(r["rec_cat"])) if r["rec_cat"] else None,
        "metodo_recurso": REC_MET.get(str(r["rec_met"])) if r["rec_met"] else None,
        "categoria_reserva": RSV_CAT.get(str(r["rsv_cat"])) if r["rsv_cat"] else None,
        "reserva_en_recurso": {"yes": "Sí", "no": "No"}.get(str(r["rsv_en_rec"])),
    }
    if p["nombre"] in REVISAR:
        p["revisar"] = REVISAR[p["nombre"]]
    p = {k: v for k, v in p.items() if v is not None}
    return {"type": "Feature", "properties": p, "geometry": {"type": "Point", "coordinates": [lon, lat]}}


def audita(feats):
    """Comprobaciones sobre lo que va a salir al visor. Si algo no cuadra, para."""
    if len(feats) != 31:
        raise SystemExit("España trazaba 31 yacimientos y han salido %d: no se escribe" % len(feats))
    for f in feats:
        lon, lat = f["geometry"]["coordinates"]
        if not (-18.5 <= lon <= 4.5 and 27 <= lat <= 44.5):
            raise SystemExit("coordenada fuera de España en %s: %s" % (f["properties"]["nombre"], (lon, lat)))
        p = f["properties"]
        if not p.get("dotacion_t"):
            raise SystemExit("yacimiento sin dotación: %s" % p["nombre"])
        suma = (p.get("recurso_t") or 0) + (p.get("produccion_t") or 0)
        if p.get("reserva_en_recurso") == "No":
            suma += p.get("reserva_t") or 0
        if abs(suma - p["dotacion_t"]) / p["dotacion_t"] > 0.01:
            raise SystemExit("la dotación de %s no cuadra: %.0f frente a %.0f"
                             % (p["nombre"], p["dotacion_t"], suma))
    nombres = [f["properties"]["nombre"] for f in feats]
    if len(set(nombres)) != len(nombres):
        raise SystemExit("hay yacimientos repetidos: %s" % [n for n in nombres if nombres.count(n) > 1])


def main():
    probar = "--probar" in sys.argv
    print("== %s" % CID)
    ruta = os.path.join(CACHE, "Data_CRM_deposits_ABC_2024.xlsx")
    if not os.path.exists(ruta) or "--renovar" in sys.argv:
        ruta = descarga()
    md5 = hashlib.md5(open(ruta, "rb").read()).hexdigest()
    if md5 != MD5:
        raise SystemExit("el XLSX no es el de la v1 publicada (md5 %s, esperado %s): revísalo "
                         "antes de darlo por bueno" % (md5, MD5))
    print("   md5 %s (el de Zenodo) · datos recogidos abr-oct 2024 · publicado 2025-04-17" % md5[:10])
    feats = [feature(r) for r in lee(ruta)]
    feats.sort(key=lambda f: (f["properties"]["sustancia"], -f["properties"]["dotacion_t"]))
    audita(feats)
    print("   %d yacimientos · %d con reserva declarada · %d con producción acumulada"
          % (len(feats), sum(1 for f in feats if f["properties"].get("reserva_t")),
             sum(1 for f in feats if f["properties"].get("produccion_t"))))

    geo = {"type": "FeatureCollection", "features": feats}
    texto = json.dumps(geo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if probar:
        print("   (--probar) %.1f KB; no se escribe nada" % (len(texto) / 1024))
        for f in feats:
            p = f["properties"]
            print("   %-26s %-10s %-20s dot=%12s recurso=%12s reserva=%11s" % (
                p["nombre"][:26], p["sustancia"], p.get("tamano", "?"), p["dotacion_t"],
                p.get("recurso_t"), p.get("reserva_t")))
        return

    fichero = CID + ".geojson"
    tmp = os.path.join(DATOS, fichero + ".tmp")
    with open(tmp, "wb") as fh:
        fh.write(texto)
    os.replace(tmp, os.path.join(DATOS, fichero))
    sha = hashlib.sha256(texto).hexdigest()
    recibo = {
        "capa": CID,
        "titulo": "Yacimientos de materias primas críticas · tonelaje (GSEU 2024)",
        "fuente": "GSEU · Geological Service for Europe",
        "editor": "GSEU (Geological Service for Europe) · C. Albert y G. Bertrand (BRGM) · datos de España: IGME-CSIC",
        "producto": "XLSX de Zenodo (Data_CRM_deposits_ABC_2024.xlsx) -> filtro país=España -> GeoJSON de puntos",
        "url": "https://doi.org/10.5281/zenodo.15234833",
        "licencia": "CC BY 4.0 · © GSEU (Geological Service for Europe); datos de España aportados por IGME-CSIC",
        "crs": "EPSG:4326",
        "features": len(feats),
        "descargado": HOY,
        "actualizado": "2025-04-17",
        "fecha_dato": "2025-04-17",
        "metodo": ("XLSX de Zenodo (842 yacimientos en 30 países) -> filtro país=España (31) "
                   "-> puntos; dotación y recursos en toneladas de la sustancia indicada en «forma»"),
        "nota": ("Yacimientos españoles de materias primas críticas (cobre, wolframio, litio, fluorita, "
                 "estroncio, barita, bismuto, cobalto, níquel, antimonio y tántalo) con dotación total, "
                 "recursos, reservas, producción acumulada y estado. Los datos de España los aportó el "
                 "IGME-CSIC (abr-oct 2024); el mapa europeo se publicó el 17-abr-2025."),
        "aviso": ("Evaluación geológica, no reserva probada ni garantía de extracción: no considera "
                  "infraestructura, condiciones socioeconómicas ni ambientales. Solo yacimientos medianos, "
                  "grandes y supergrandes (umbral de tamaño ProMine), no todos los indicios. El tonelaje es "
                  "de la sustancia de «forma» (WO3, Cu metal, Li2O…), no de mineral bruto. "
                  "31 de los 842 yacimientos del conjunto europeo."),
        "atribucion": "© GSEU · Geological Service for Europe (CC BY 4.0) · Albert y Bertrand (BRGM) · IGME-CSIC",
        "sha256": sha,
        "bytes": len(texto),
        "huella_de": fichero,
        "sellado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
    }
    rtmp = os.path.join(DATOS, CID + "_recibo.json.tmp")
    with open(rtmp, "w", encoding="utf-8") as fh:
        json.dump(recibo, fh, ensure_ascii=False, indent=1)
    os.replace(rtmp, os.path.join(DATOS, CID + "_recibo.json"))
    print("   %s -> %d puntos, %.1f KB (sha %s…)" % (fichero, len(feats), len(texto) / 1024, sha[:10]))


if __name__ == "__main__":
    main()
