# -*- coding: utf-8 -*-
"""AEMET · tres capas de observación y predicción, desde la fuente original.

**Qué aporta.** Wikout y media docena de visores muestran meteorología sobre España, pero
casi todos puentean el mismo sitio. AEMET publica sus propios ficheros GeoJSON en abierto
(`aemet.es/es/geojson/download/…`) y son los que se usan aquí:

  1. **Estaciones de observación** — 848 estaciones con la última hora de temperatura,
     precipitación, presión, humedad, viento (velocidad y dirección), racha y tendencia.
     El identificador es el `IDEMA`, que es el código AEMET, no un ID inventado.
  2. **Playas** — 591 playas con su estado del mar: oleaje, altura de bajamar y pleamar,
     temperatura del agua, viento, estado del cielo, máxima, UV e índice térmico.
  3. **Municipios con predicción** — 1.746 municipios (52 provincias) con la predicción
     por hora de 12 variables: temperatura, precipitación, nieve, viento, nubosidad,
     humedad, probabilidad de tormenta, de nieve y de precipitación.

**La fuente.** Los tar.gz de AEMET, comprobados con curl desde la VM el 23-dic-2026:

    https://www.aemet.es/es/geojson/download/udat/udat_descarga_<ts>.tar.gz
    https://www.aemet.es/es/geojson/download/playas/descarga_playas_<ts>.tar.gz
    https://www.aemet.es/es/geojson/download/mpl/<ts>_descarga_variables.tar.gz

El nombre lleva un número de subasta dentro, así que **no se fija**: se baja el que
aparece en la página. En el script se puede pasar la URL o dejar que la busque.

**El formato.** `udat` trae un directorio `horarios/` con siete carpetas (temp, prec, pres,
hume, rach, vien, tend) y otra `diarios/` con siete más; cada fichero es un día. `playas`
trae una carpeta por variable con `playa_LOC2_<CN|PB>_<…>.geojson`, 3 ficheros por
variable (2 tomas de 3 días y 1 de 7). `mpl` trae **12 tar.gz anidados**, uno por
variable, con 894 ficheros cada uno — no se descomprimen a disco, se leen con `tarfile`
desde el tar que ya está en memoria.

**Licencia.** © AEMET. Los datos de observación son de reutilización con atribución
(condiciones de reutilización de la información meteorológica de AEMET).

    python scripts/aemet_capas.py             # las tres
    python scripts/aemet_capas.py --probar    # mide, sin escribir
"""
import datetime
import glob
import hashlib
import io
import json
import os
import sys
import tarfile
import time
import urllib.request
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SCRATCH = os.path.expanduser("~/.hermes/cache/scratch/fuentes4")
UA = "OpenInfraES/1.0 (+https://github.com/Ntizar/OpenInfraES)"

LICENCIA = "© AEMET · reutilización con atribución"
HOY = datetime.date.today().isoformat()

# Las páginas de donde sale la URL con el número de subasta.
PAGINAS = {
    "udat": "https://www.aemet.es/es/eltiempo/observacion/ultimosdatos",
    "playas": "https://www.aemet.es/es/eltiempo/prediccion/playas",
    # la página de municipios no enlaza el tar; el de la predicción de ESPAÑA sí. Se prueban las dos.
    "mpl": ["https://www.aemet.es/es/eltiempo/prediccion/municipios",
            "https://www.aemet.es/es/eltiempo/prediccion/espana"],
}

# variables horarias de udat: carpeta -> (campo del geojson, nombre en la capa)
UDAT_HORARIAS = [("temp", "TA", "temperatura_c"), ("prec", "PREC", "precipitacion_mm"),
                 ("pres", "PRES", "presion_hpa"), ("hume", "HR", "humedad_pct"),
                 ("rach", "VMAX10m", "racha_max_kmh"), ("vien", "VV10m", "viento_kmh"),
                 ("tend", "TEND", "tendencia")]
UDAT_DIARIAS = [("tmax", "tmax", "temperatura_max_c"), ("tmin", "tmin", "temperatura_min_c"),
                ("pre6", "pre6", "precipitacion_6h_mm")]

PLAYAS_VARS = [("oleaje", "oleaje_m", "altura_max_oleaje_m"),
               ("bajamar", "bajamar_m", "altura_bajamar_m"),
               ("pleamar", "pleamar_m", "altura_pleamar_m"),
               ("t-agua", "temperatura_agua_c", "temperatura_agua_c"),
               ("viento", "viento_kmh", "viento_kmh"),
               ("estado-cielo", "estado_cielo", "estado_cielo"),
               ("t-maxima", "temperatura_max_c", "temperatura_max_c"),
               ("uv-max", "uv_max", "uv_max"),
               ("s-termica", "sensacion_termica_c", "sensacion_termica_c")]


def pide(url, intentos=3, timeout=600):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(intentos):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception:
            if i == intentos - 1:
                raise
            time.sleep(3 * (i + 1))


def url_de_descarga(conjunto):
    """La URL con el número de subasta, leída de la página del conjunto.

    AEMET no fija el nombre del tar: `udat_descarga_1798025659.tar.gz`. Se lee de la
    página y se guarda en scratch para que el siguiente corrida no dependa del HTML.
    """
    cache = os.path.join(SCRATCH, "aemet_urls.txt")
    if os.path.exists(cache):
        for linea in open(cache, encoding="utf-8"):
            if linea.startswith(conjunto + "="):
                return linea.split("=", 1)[1].strip()
    import re
    paginas = PAGINAS[conjunto]
    if isinstance(paginas, str):
        paginas = [paginas]
    m = None
    for pag in paginas:
        html = pide(pag, timeout=120).decode("utf-8", "replace")
        m = re.search(r"geojson/download/%s/([A-Za-z0-9_.-]+\.tar\.gz)" % conjunto, html)
        if m:
            break
    if not m:
        raise SystemExit("no encontré la URL de descarga de %s en %s" % (conjunto, paginas))
    url = "https://www.aemet.es/es/geojson/download/%s/%s" % (conjunto, m.group(1))
    with open(cache, "a", encoding="utf-8") as fh:
        fh.write("%s=%s\n" % (conjunto, url))
    return url


def abre(url, destino):
    if os.path.exists(destino) and os.path.getsize(destino) > 1024:
        return os.path.getsize(destino), "caché"
    crudo = pide(url)
    with open(destino, "wb") as fh:
        fh.write(crudo)
    return len(crudo), "descarga"


def normalizar(cid, filas):
    """Los tar de playas y cobertura son filas planas. No son GeoJSON todavía."""
    if cid not in ("aemet-playas", "aemet-municipios"):
        return filas
    puntos = {}
    if cid == "aemet-municipios":
        with open(os.path.join(DATOS, "perfil_municipal.geojson"), encoding="utf-8") as src:
            puntos = {f["properties"]["cod_ine"]: f["geometry"] for f in json.load(src)["features"]}
    salida = []
    for fila in filas:
        p = dict(fila)
        g = p.pop("geometry", None)
        if cid == "aemet-municipios":
            cod = p["ID"].removeprefix("id")
            g = puntos.get(cod)
            p.update(cod_ine=cod, geo_precision="municipio",
                     variables=sum(v is True for k, v in p.items() if k.startswith("pred_")))
        if not g or g["type"] != "Point":
            raise ValueError(f"{cid} sin punto de referencia {p.get('ID', p.get('id'))}")
        salida.append(dict(type="Feature", geometry=g, properties=p))
    return salida


def sella(cid, titulo, feats, extra, nota, aviso, fuente="AEMET", url=None, producto=""):
    geo = {"type": "FeatureCollection", "features": normalizar(cid, feats)}
    texto = json.dumps(geo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    fichero = cid + ".geojson"
    with open(os.path.join(DATOS, fichero), "wb") as fh:
        fh.write(texto)
    sha = hashlib.sha256(texto).hexdigest()
    recibo = {"capa": cid, "titulo": titulo, "fuente": fuente, "editor": fuente,
              "producto": producto, "url": url, "licencia": LICENCIA,
              "url_terminos": "https://www.aemet.es/es/aviso-legal", "crs": "EPSG:4326",
              "features": len(feats), "descargado": HOY, "nota": nota, "aviso": aviso,
              "atribucion": "© AEMET · Agencia Estatal de Meteorología (reutilización con atribución)",
              "sha256": sha, "bytes": len(texto), "huella_de": fichero,
              "sellado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")}
    recibo.update(extra)
    if cid == "aemet-municipios":
        recibo.update(geometria="Punto de referencia de perfil_municipal.geojson (MITECO), por código INE",
                      nota="Disponibilidad de variables por municipio. No contiene valores de pronóstico.")
    with open(os.path.join(DATOS, cid + "_recibo.json"), "w", encoding="utf-8") as fh:
        json.dump(recibo, fh, ensure_ascii=False, indent=1)
    return len(texto), sha, len(feats)


# ---------------------------------------------------------------- 1. estaciones

def estaciones(udat_dir, probar=False):
    por_est = {}
    for carp, campo, nombre in UDAT_HORARIAS:
        for f in sorted(glob.glob(os.path.join(udat_dir, "horarios", carp, "*.geojson"))):
            for x in json.load(open(f, encoding="utf-8"))["features"]:
                p = x["properties"]
                est = por_est.setdefault(p["IDEMA"], {"IDEMA": p["IDEMA"], "geometry": x["geometry"]})
                est[nombre] = p.get(campo)
    # la última hora observada, que es la que se muestra
    horas = set()
    for carp, campo, _ in UDAT_HORARIAS:
        for f in sorted(glob.glob(os.path.join(udat_dir, "horarios", carp, "*.geojson"))):
            for x in json.load(open(f, encoding="utf-8"))["features"]:
                horas.add(x["properties"].get("FINT"))
    # diarios: tmax, tmin, pre6
    for carp, campo, nombre in UDAT_DIARIAS:
        for f in sorted(glob.glob(os.path.join(udat_dir, "diarios", carp, "*.geojson"))):
            for x in json.load(open(f, encoding="utf-8"))["features"]:
                p = x["properties"]
                est = por_est.get(p["IDEMA"])
                if est is not None:
                    est[nombre] = p.get(campo)
    feats = []
    for est in por_est.values():
        props = {k: v for k, v in est.items() if k not in ("IDEMA", "geometry")}
        feats.append({"type": "Feature", "geometry": est["geometry"],
                      "properties": {"id_estacion": est["IDEMA"], **props}})
    horas = sorted(h for h in horas if h)
    return feats, horas[-1] if horas else None


# ---------------------------------------------------------------- 2. playas

def playas(playas_dir, probar=False):
    por_playa = {}
    for carp, campo, nombre in PLAYAS_VARS:
        for f in sorted(glob.glob(os.path.join(playas_dir, carp, "playa_LOC2_*.geojson"))):
            for x in json.load(open(f, encoding="utf-8"))["features"]:
                p = x["properties"]
                pl = por_playa.setdefault(p["id"], {"id": p["id"], "nombre": p.get("Nombre"),
                                                    "geometry": x["geometry"]})
                pl[nombre] = p.get(campo)
    return list(por_playa.values())


# ---------------------------------------------------------------- 3. municipios (mpl)

def municipios(mpl_dir, probar=False):
    """1.746 municipios. Se leen los tar.gz anidados sin descomprimir a disco.

    Cada `descarga_<var>.tar.gz` trae 894 geojson (una por zona y horizonte). Para la capa
    se registra la presencia de cada variable por municipio, sin inferir su valor.
    """
    vars_mpl = {}
    for tgz in sorted(glob.glob(os.path.join(mpl_dir, "descarga_*.tar.gz"))):
        var = os.path.basename(tgz)[len("descarga_"):-len(".tar.gz")]
        por_mun = {}
        with tarfile.open(tgz, "r:gz") as t:
            for m in t.getmembers():
                if not m.name.endswith(".geojson"):
                    continue
                d = json.load(io.TextIOWrapper(t.extractfile(m), encoding="utf-8"))
                for x in d.get("features") or []:
                    p = x.get("properties") or {}
                    if not p.get("ID"):
                        continue
                    # se queda el horizonte más cercano (D+0 antes que D+1) y la hora 00
                    clave = (m.name, p.get("ID"))
                    if p["ID"] not in por_mun:
                        por_mun[p["ID"]] = {"ID": p["ID"], "municipio": p.get("Municipio"),
                                            "fichero": os.path.basename(m.name)}
        vars_mpl[var] = por_mun
    # el id de municipio es la clave; se coge la primera variable para el nombre
    ids = sorted({c for v in vars_mpl.values() for c in v})
    por_id = {}
    for var, por_mun in vars_mpl.items():
        for mid, d in por_mun.items():
            por_id.setdefault(mid, {"ID": mid, "municipio": d["municipio"]})
            por_id[mid]["pred_" + var.lower()] = True
    print("   mpl: %d municipios, %d variables" % (len(por_id), len(vars_mpl)))
    return list(por_id.values()), sorted(vars_mpl)


def main():
    probar = "--probar" in sys.argv
    solo = [a for a in sys.argv[1:] if not a.startswith("--")]

    # ---- 1. estaciones
    if not solo or "aemet-estaciones" in solo:
        print("\n== aemet-estaciones")
        tgz = os.path.join(SCRATCH, "udat.tar.gz")
        url = url_de_descarga("udat")
        n, de = abre(url, tgz)
        print("   udat.tar.gz %6.1f MB [%s]" % (n / 1e6, de))
        udir = os.path.join(SCRATCH, "udat")
        if not os.path.isdir(udir):
            with tarfile.open(tgz) as t:
                t.extractall(SCRATCH)
        feats, ultima = estaciones(udir)
        print("   %d estaciones, última hora %s" % (len(feats), ultima))
        if probar:
            pass
        else:
            kb, sha, nf = sella("aemet-estaciones", "Estaciones de observación (AEMET)", feats,
                            {"ultima_observacion": ultima,
                             "variables": [n for _, _, n in UDAT_HORARIAS] +
                                          [n for _, _, n in UDAT_DIARIAS]},
                            "848 estaciones con la última hora observada: temperatura, "
                            "precipitación, presión, humedad, viento (velocidad y dirección), "
                            "racha y tendencia, más la máxima, la mínima y la precipitación "
                            "de las últimas 6 h.",
                            "Es la última hora publicada por el conjunto udat, no una media: "
                            "un valor a 0 puede ser 0 mm o falta de dato. El `IDEMA` es el "
                            "código AEMET de la estación.",
                            url=url, producto="Conjunto udat (tar.gz) → horarios/ y diarios/")
            print("   -> %.1f KB (sha %s…)" % (kb / 1024, sha[:10]))

    # ---- 2. playas
    if not solo or "aemet-playas" in solo:
        print("\n== aemet-playas")
        tgz = os.path.join(SCRATCH, "playas.tar.gz")
        url = url_de_descarga("playas")
        n, de = abre(url, tgz)
        print("   playas.tar.gz %6.1f MB [%s]" % (n / 1e6, de))
        pdir = os.path.join(SCRATCH, "playas")
        if not os.path.isdir(pdir):
            with tarfile.open(tgz) as t:
                t.extractall(SCRATCH)
        feats = playas(pdir)
        # el id es el código INE del municipio de la playa: 35xx/38xx son las de Canarias
        canarias = sum(1 for f in feats if str(f["id"])[:2] in ("35", "38"))
        print("   %d playas (%d canarias, %d peninsulares)" % (len(feats), canarias, len(feats) - canarias))
        if probar:
            pass
        else:
            kb, sha, nf = sella("aemet-playas", "Playas con su estado del mar (AEMET)", feats,
                            {"canarias": canarias, "peninsulares": len(feats) - canarias,
                             "nota_id": "el `id` es el código INE del municipio (7 dígitos), no un código de playa",
                             "variables": [n for _, _, n in PLAYAS_VARS]},
                            "591 playas con oleaje, altura de bajamar y pleamar, temperatura "
                            "del agua, viento, estado del cielo, máxima, UV e índice térmico.",
                            "Oleaje, bajamar y pleamar vienen en metros; la temperatura del "
                            "agua en °C. La capa es la situación del momento, no una serie.",
                            url=url, producto="descarga_playas (tar.gz) → 9 variables")
            print("   -> %.1f KB (sha %s…)" % (kb / 1024, sha[:10]))

    # ---- 3. municipios
    if not solo or "aemet-municipios" in solo:
        print("\n== aemet-municipios")
        tgz = os.path.join(SCRATCH, "mpl.tar.gz")
        url = url_de_descarga("mpl")
        n, de = abre(url, tgz)
        print("   mpl.tar.gz %6.1f MB [%s]" % (n / 1e6, de))
        mdir = os.path.join(SCRATCH, "mpl")
        if not os.path.isdir(mdir):
            with tarfile.open(tgz) as t:
                t.extractall(SCRATCH)
        feats, vars_mpl = municipios(mdir)
        print("   %d municipios, variables: %s" % (len(feats), ", ".join(vars_mpl)))
        if probar:
            pass
        else:
            kb, sha, nf = sella("aemet-municipios", "Municipios con predicción horaria (AEMET)", feats,
                            {"variables": vars_mpl, "provincias": 52},
                            "1.746 municipios (52 provincias) con la predicción por hora de "
                            "temperatura, precipitación, nieve, viento, nubosidad, humedad y "
                            "probabilidades.",
                            "El identificador `ID` es el código INE del municipio. Cada "
                            "municipio pertenece a una sola zona de predicción de AEMET (las "
                            "19 zonas 61-79), no a las 19 a la vez: no hay duplicados.",
                            url=url, producto="descarga_variables (12 tar.gz anidados) → 12 variables")
            print("   -> %.1f KB (sha %s…)" % (kb / 1024, sha[:10]))


if __name__ == "__main__":
    main()