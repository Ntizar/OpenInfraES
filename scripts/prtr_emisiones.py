# -*- coding: utf-8 -*-
"""PRTR · emisiones declaradas por las centrales eléctricas (MITECO).

**Qué aporta.** El registro PRTR (Registro Europeo de Vertidos y Transferencias de
Contaminantes) es la lista oficial de las instalaciones que contaminan por encima de un umbral,
con la cantidad de cada contaminante que declaran al año. De ella salen **125 complejos con
actividad eléctrica** (CNAE 35.x) que declararon emisión en 2024, con su CO₂, NOx, SO₂, PM10
y mercurio.

El visor tenía `plantas` (5.797 instalaciones de la REDIAM de MITECO) pero no la cifra
declarada de emisión: sabía qué planta había, no cuánto echa.

**El problema de las coordenadas.** El XML del PRTR trae `CodigoPRTR`, `NombreDelComplejo`,
la dirección, el municipio y la provincia — **y ninguna coordenada**. Las 125 no se pueden
dibujar por sí solas. Lo que sí se puede:

  1. Cruzar con las 119 centrales que ClaraRed geocodifica (una por complejo PRTR, con
     punto en OSM). De esas, 101 son de las 125 con emisión 2024.
  2. Documentar el resto en el recibo, con nombre y código, para que no se pierdan.

**La fuente.** `prtr-es.miteco.gob.es/informes/descargas.aspx`, dos ZIP oficiales:

    PRTR_Espana_MITECO_Emisiones2024.zip   224.432 <Emision> (una por complejo, contaminante y medio)
    PRTR_Espana_MITECO_Complejos.xml        8.279 <Complejo> con CNAE-2009

Comprobado con `curl` desde la VM el 23-dic-2026. Se leen con `iterparse` (el de emisiones
son 60 MB de XML) y se limpian los nodos.

**Licencia.** Reutilización Ley 37/2007 con atribución (MITECO).

    python scripts/prtr_emisiones.py            # baja, cruza y sella
    python scripts/prtr_emisiones.py --probar   # mide, sin escribir
"""
import datetime
import hashlib
import io
import json
import os
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SCRATCH = os.path.expanduser("~/.hermes/cache/scratch/fuentes4/prtr")
UA = "OpenInfraES/1.0 (+https://github.com/Ntizar/OpenInfraES)"

BASE = "https://prtr-es.miteco.gob.es/informes/descargas.aspx"
ZIP_EMISIONES = "https://prtr-es.miteco.gob.es/PRTR_Espana_MITECO_Emisiones2024.zip"
ZIP_COMPLEJOS = "https://prtr-es.miteco.gob.es/PRTR_Espana_MITECO_Complejos.zip"
XML_EMISIONES = "PRTR_Espana_MITECO_Emisiones2024.xml"
XML_COMPLEJOS = "PRTR_Espana_MITECO_Complejos.xml"

LICENCIA = "Reutilización Ley 37/2007 con atribución · MITECO"
URL_MITECO = "https://www.miteco.gob.es/es/aviso-legal"

# Los CNAE que son actividad eléctrica. Se piden exactos: 35.11 producción, 35.12/13/14
# transporte y distribución, 35.15/16/17 servicios, 35.21/22/23/24 producción y combustibles.
# `startswith('35.')` también coge 35.30 (vapor y aire acondicionado), que no es central.
CNAE_ELECTRICO = {"35.11", "35.12", "35.13", "35.14", "35.15", "35.16", "35.17",
                  "35.21", "35.22", "35.23", "35.24"}
HOY = datetime.date.today().isoformat()

# Contaminante del XML -> campo del geojson. El XML no escribe «CO2»: escribe el nombre
# completo tal cual lo llama el registro («Dióxido de carbono (CO2)»). Los cinco que
# importan para una central, medidos sobre los 47.317 registros del fichero.
CONTAMINANTES = {
    "Dióxido de carbono (CO2)": "co2_ton",
    "Óxidos de nitrógeno (NOx/NO2)": "nox_ton",
    "Óxidos de azufre (SOx/SO2)": "so2_ton",
    "Partículas (PM10)": "pm10_ton",
    "Mercurio y compuestos (como Hg)": "hg_ton",
    "Monóxido de carbono (CO)": "co_ton",
    "Partículas totales en suspensión (PST)": "pst_ton",
    "Metano (CH4)": "ch4_ton",
    "Óxido nitroso (N2O)": "n2o_ton",
    "Amoniaco (NH3)": "nh3_ton",
}


def baja(url, destino, intentos=3):
    if os.path.exists(destino) and os.path.getsize(destino) > 1024:
        return os.path.getsize(destino), "caché"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(intentos):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                crudo = r.read()
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            with open(destino, "wb") as fh:
                fh.write(crudo)
            return len(crudo), "descarga"
        except Exception:
            if i == intentos - 1:
                raise
            time.sleep(3 * (i + 1))
    return None, "fallo"


def abre_zip(ruta, interno):
    z = zipfile.ZipFile(ruta)
    return io.TextIOWrapper(z.open(interno), encoding="utf-8", errors="replace")


def complejos():
    """CodigoPRTR -> ficha. Con CNAE para saber cuáles son eléctricos."""
    ruta = os.path.join(SCRATCH, "complejos.zip")
    if not os.path.exists(ruta):
        baja(ZIP_COMPLEJOS, ruta)
    out = {}
    for _, el in ET.iterparse(abre_zip(ruta, XML_COMPLEJOS), events=("end",)):
        if el.tag != "Complejo":
            continue
        ficha = {}
        for c in el:
            ficha[c.tag] = (c.text or "").strip() or None
        ficha["codigo_prtr"] = el.findtext("CodigoPRTR")
        out[ficha["codigo_prtr"]] = ficha
        el.clear()
    return out


def emisiones():
    """CodigoPRTR -> {contaminante: toneladas}. Solo los de aire, que es lo que declara."""
    ruta = os.path.join(SCRATCH, "em2024.zip")
    if not os.path.exists(ruta):
        baja(ZIP_EMISIONES, ruta)
    out = {}
    for _, el in ET.iterparse(abre_zip(ruta, XML_EMISIONES), events=("end",)):
        if el.tag != "Emision":
            continue
        cod = el.findtext("CodigoPRTR")
        cont = (el.findtext("Contaminante") or "").strip()
        medio = (el.findtext("MedioReceptor") or "").strip()
        cantidad = el.findtext("CantidadTotalkgporaño")
        if medio == "Aire" and cont in CONTAMINANTES and cantidad:
            try:
                # el XML trae kg; se pasa a toneladas para que se lean sin ceros de más
                out.setdefault(cod, {})[CONTAMINANTES[cont]] = round(float(cantidad) / 1000.0, 3)
            except ValueError:
                pass
        el.clear()
    return out


def main():
    probar = "--probar" in sys.argv
    os.makedirs(SCRATCH, exist_ok=True)

    print("== PRTR · descargas")
    ne, de = baja(ZIP_EMISIONES, os.path.join(SCRATCH, "em2024.zip"))
    nc, dc = baja(ZIP_COMPLEJOS, os.path.join(SCRATCH, "complejos.zip"))
    print("   em2024.zip    %8.1f MB [%s]" % (ne / 1e6, de))
    print("   complejos.zip %8.1f MB [%s]" % (nc / 1e6, dc))

    print("== leyendo complejos")
    comp = complejos()
    elec = {c: v for c, v in comp.items() if (v.get("CNAE-2009") or "") in CNAE_ELECTRICO}
    print("   %d complejos, %d con CNAE eléctrico" % (len(comp), len(elec)))

    print("== leyendo emisiones 2024")
    em = emisiones()
    con_em = sorted(c for c in elec if c in em)
    print("   %d códigos con emisión declarada, de los cuales %d son eléctricos"
          % (len(em), len(con_em)))

    # ---- el cruce con las coordenadas de ClaraRed
    geo_clara = os.path.join(SCRATCH, "..", "cl_emisiones-centrales.geojson")
    cr = {}
    if os.path.exists(os.path.abspath(geo_clara)):
        d = json.load(open(os.path.abspath(geo_clara), encoding="utf-8"))
        for f in d["features"]:
            p = f["properties"]
            cr[str(p.get("prtr"))] = f
        print("   ClaraRed: %d centrales geocodificadas" % len(cr))

    feats, sin_punto = [], []
    for cod in con_em:
        ficha, e = elec[cod], em[cod]
        props = {
            "codigo_prtr": cod,
            "nombre": ficha.get("NombreDelComplejo"),
            "actividad": ficha.get("ActividadPRTR") or ficha.get("Actividad"),
            "cnae": ficha.get("CNAE-2009"),
            "municipio": ficha.get("Municipio"),
            "provincia": ficha.get("Provincia"),
            "direccion": ficha.get("Direccion"),
            "anio": 2024,
            **e,
        }
        f = cr.get(cod)
        if f:
            props["coordenada"] = "OSM (vía ClaraRed)"
            feats.append({"type": "Feature", "geometry": f["geometry"], "properties": props})
        else:
            sin_punto.append({"codigo_prtr": cod, "nombre": ficha.get("NombreDelComplejo"),
                              "provincia": ficha.get("Provincia"), "cnae": ficha.get("CNAE-2009")})

    print("\n== resultado: %d con coordenada, %d sin coordenada" % (len(feats), len(sin_punto)))
    if probar:
        print("   muestra:", json.dumps(feats[0], ensure_ascii=False)[:400])
        return
    if len(feats) < 70:
        raise SystemExit("se quedó en %d: no se toca el fichero" % len(feats))

    geo = {"type": "FeatureCollection", "features": feats}
    texto = json.dumps(geo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    fichero = "prtr-emisiones-electricas.geojson"
    with open(os.path.join(DATOS, fichero), "wb") as fh:
        fh.write(texto)
    sha = hashlib.sha256(texto).hexdigest()

    recibo = {
        "capa": "prtr-emisiones-electricas",
        "titulo": "Emisiones declaradas por centrales eléctricas (PRTR 2024)",
        "fuente": "MITECO · PRTR",
        "editor": "MITECO · Registro de Emisiones y Transferencias de Contaminantes",
        "producto": ("Los dos ZIP oficiales del PRTR (Emisiones2024 + Complejos), leídos con "
                     "iterparse; CNAE 35.x para lo eléctrico; coordenadas por cruce con OSM "
                     "(geocodificación de ClaraRed)"),
        "url": BASE,
        "licencia": LICENCIA,
        "url_terminos": URL_MITECO,
        "crs": "EPSG:4326",
        "features": len(feats),
        "descargado": HOY,
        "anio_emision": 2024,
        "contaminantes": sorted(set().union(*[set(e.values()) for e in em.values()])),
        "complejos_prtr": len(comp),
        "complejos_electricos": len(elec),
        "complejos_electricos_con_emision": len(con_em),
        "geocodificados": len(feats),
        "sin_coordenada": sin_punto,
        "sin_coordenada_n": len(sin_punto),
        "nota": ("Complejos con actividad eléctrica (CNAE 35.1 a 35.24) que declararon emisión "
                 "al aire en 2024, con la cantidad declarada de CO₂, NOx, SO₂, PM10 y Hg. El "
                 "XML del PRTR no trae coordenadas: las que hay vienen de la geocodificación "
                 "en OSM que publica ClaraRed; %d de %d." % (len(feats), len(con_em))),
        "aviso": ("`co2_ton` y derivados son TONELADAS por año declaradas (el XML trae kg). "
                  "No es una medición: es la cantidad que el operador declara en su memoria. "
                  "Una central con CO₂ a cero puede ser una de reserva o de arranque."),
        "atribucion": "© MITECO · PRTR (reutilización Ley 37/2007 con atribución)",
        "sha256": sha,
        "bytes": len(texto),
        "huella_de": fichero,
        "sellado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(os.path.join(DATOS, "prtr-emisiones-electricas_recibo.json"), "w",
              encoding="utf-8") as fh:
        json.dump(recibo, fh, ensure_ascii=False, indent=1)
    print("   -> %s: %d objetos, %.1f KB (sha %s…)" % (fichero, len(feats), len(texto) / 1024, sha[:10]))


if __name__ == "__main__":
    main()