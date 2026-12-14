#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""huellas — un solo gate de procedencia e integridad del dato, para CUALQUIER proyecto.

    huellas                    comprueba (rc=0 verde, rc=1 rojo). No escribe nada.
    huellas --sellar           escribe sha256+bytes en los recibos (idempotente)
    huellas --congelar-deuda   acepta como deuda lo que falte hoy; solo bloquea lo nuevo
    huellas --json             salida para maquinas (incluye resumen por campo)
    huellas --init             escribe huellas.json con lo que ha detectado
    huellas --exportar RUTA    copia este fichero a RUTA (para vendorizar en un repo con CI)

POR QUE EXISTE
--------------
`features`, sumas y fechas pueden cuadrar mientras el GeoJSON ya no es el que era: el recibo
jura sobre un fichero que se sobrescribio. Un sha256 del contenido DENTRO del recibo cierra
eso, y ademas demuestra de donde viene (URL o `derivado_de`) y con que derecho se publica
(licencia). Sin esas tres cosas, un dato no se puede defender en una reunion ni en un juzgado.

EL CONTRATO (lo que el proyecto tiene que cumplir)
--------------------------------------------------
Un recibo JSON junto al dato (o en su carpeta padre), con:

    url            enlace de origen            (o `derivado_de` si se calculo en casa)
    licencia       texto de licencia/atribucion
    descargado     fecha ISO (o capturado/generado/actualizado)
    sha256+bytes   lo escribe `--sellar` (o `huellas` {fichero: sha} en capas partidas)

Nada mas. Sin SDK, sin dependencias, sin base de datos. Un recibo lo puede escribir un script
de shell, un notebook o un agente: por eso sirve para todos los proyectos.

POR QUE NO HAY UN FICHERO DE HUELLAS APARTE
------------------------------------------
Dos ficheros que dicen lo mismo se desincronizan y el dia que discrepan no sabes cual miente.
La evidencia vive con la afirmacion, y el recibo ya se commitea: cero ruido extra.

POR QUE LA DEUDA SE CONGELA
---------------------------
Un gate que arranca en rojo se ignora en una semana. `--congelar-deuda` guarda lo que falta
hoy; a partir de ahi solo bloquea lo nuevo, y la lista encoge cuando se salda. Medida, no
escondida. Y se cuenta por RECIBO, no por fichero: 52 provincias sin licencia son una tarea.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
from collections import defaultdict

VERSION = "1.1"
CONFIG = "huellas.json"

# Defaults pensados para no tener que configurar nada en el 90% de los proyectos.
DEFECTOS = {
    "datos": ["datos", "data", "datos-crudos", "datasets"],   # o la raiz si no hay ninguna
    "ext": [".geojson", ".csv", ".parquet", ".xlsx", ".ndjson", ".gpkg", ".json.gz", ".json"],
    "recibo": "_recibo.json",          # <fichero>_recibo.json
    "recibo_capa": "_recibo.json",     # datos/<capa>_recibo.json para capas partidas
    # `.json` entra porque en la mitad de los proyectos el dato ES un JSON (catalogos, snapshots,
    # series). Se excluyen los ficheros de configuracion por nombre: si no, el gate contaria
    # package.json como dato sin procedencia y el ruido se comeria la senal.
    "no_dato": ["index.json", "catalogo.json", "fuentes.json", "esquema.json", "vocabulario.json",
                "capas.json", "ambitos.json", "agregados.json", "huellas.json",
                "_huellas_deuda.json", "_procedencia.json", "package.json", "package-lock.json",
                "tsconfig.json", "jsconfig.json", "vercel.json", "netlify.json", "manifest.json",
                "composer.json", "bower.json", ".eslintrc.json", "deno.json", "wrangler.json"],
    "grupo": {},                        # {"agregado_": "datos/agregados.json"}
    # Qué NO es dato en este proyecto: i18n, snapshots derivados, contenido escrito a mano...
    # Se compara por ruta relativa. Sin esto, un blog contaria sus posts como datos sin
    # procedencia y el gate pediria una licencia para un articulo propio.
    "excluir": [],
    "deuda": "_huellas_deuda.json",
    "universo": "git",                  # git = lo commiteado; disco = todo lo que hay
    "dias_aviso": 45,
}

CLAVES_FECHA = ("descargado", "capturado", "generado", "actualizado", "elaborado", "fecha")
CLAVES_URL = ("url", "url_geojson", "url_csv", "enlace", "origen", "download_url")
CLAVES_DERIVADO = ("derivado_de", "derivado")


RUTAS_CONFIG = ("huellas.json", ".huellas.json", "config/huellas.json", "datos/huellas.json")


def ruta_config(raiz):
    """La config se busca en varios sitios porque hay repos que ignoran /*.json en la raiz
    (credenciales, pruebas). Si solo se mirara ahi, esos proyectos no podrian configurar el
    gate y acabarian con los defaults: contando ficheros que no son dato y en rojo perpetuo."""
    for r in RUTAS_CONFIG:
        p = os.path.join(raiz, r)
        if os.path.exists(p):
            return p
    return None


def cargar_config(raiz):
    cfg = dict(DEFECTOS)
    ruta = ruta_config(raiz) or os.path.join(raiz, CONFIG)
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as fh:
            cfg.update({k: v for k, v in json.load(fh).items() if k in DEFECTOS})
    return cfg


def raiz_proyecto():
    """La raiz es el repo git (o el cwd si no hay git): asi el gate da lo mismo desde
    cualquier subcarpeta y en CI, donde el cwd puede ser otro."""
    try:
        out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except Exception:
        pass
    return os.getcwd()


def directorios_datos(raiz, cfg):
    dirs = [os.path.join(raiz, d) for d in cfg["datos"]]
    dirs = [d for d in dirs if os.path.isdir(d)]
    return dirs or [raiz]


def universo(raiz, cfg):
    """El universo es lo que esta en git, no lo que hay en el disco.

    En CI el disco solo tiene lo commiteado y en la VM hay capas pesadas sin versionar:
    medir el disco daria dos veredictos distintos del mismo commit. Si el proyecto no usa
    git (o pide `--sin-git`), se mide el disco y se dice.
    """
    dirs = directorios_datos(raiz, cfg)
    if cfg["universo"] == "git" and os.path.exists(os.path.join(raiz, ".git")):
        try:
            rels = [os.path.relpath(d, raiz) for d in dirs]
            out = subprocess.run(["git", "-C", raiz, "ls-files", "-z", "--"] + rels,
                                 capture_output=True, text=True, timeout=120, check=True).stdout
            rutas = [os.path.join(raiz, p) for p in out.split("\0") if p]
        except Exception:
            rutas = _disco(dirs)
    else:
        rutas = _disco(dirs)
    datos = []
    for r in rutas:
        n = os.path.basename(r)
        rel = os.path.relpath(r, raiz)
        if n in cfg["no_dato"] or n.startswith("."):
            continue
        if any(x and x in rel for x in cfg.get("excluir") or []):
            continue
        if os.path.exists(r) and r.endswith(tuple(cfg["ext"])) and not _es_recibo(n, cfg):
            datos.append(r)
    return sorted(set(datos))


def _disco(dirs):
    rutas = []
    for d in dirs:
        for dp, dn, fn in os.walk(d):
            dn[:] = [x for x in dn if x not in (".git", "node_modules", ".venv", "cache", ".cache",
                                               "dist", "build", ".next", "out", "vendor",
                                               "__pycache__", ".svelte-kit", "coverage")]
            for f in fn:
                rutas.append(os.path.join(dp, f))
    return rutas


def _es_recibo(nombre, cfg):
    return nombre.endswith(cfg["recibo"]) and nombre != cfg["recibo"]


def recibo_de(ruta, cfg, dirs=()):
    """Recibo que cubre un fichero: el de al lado, el de su carpeta o el de su capa.

    Una capa partida (52 provincias) no tiene 52 recibos porque no son 52 descargas: es una
    capa, un recibo. Sin esto, el gate marcaria 500 ficheros que si tienen procedencia y se
    convertiria en ruido que nadie lee.
    """
    stem = ruta[:-len(".geojson")] if ruta.endswith(".geojson") else os.path.splitext(ruta)[0]
    if ruta.endswith(".json.gz"):
        stem = ruta[:-len(".json.gz")]
    for sufijo in ("_recibo", "_recibo" + os.path.splitext(ruta)[1]):
        p = stem + sufijo + ".json"
        if os.path.exists(p):
            return p, "fichero"

    nombre = os.path.basename(ruta)
    carpeta = os.path.dirname(ruta)
    for pref, objetivo in (cfg.get("grupo") or {}).items():
        if nombre.startswith(pref):
            p = objetivo if os.path.isabs(objetivo) else os.path.join(os.path.dirname(carpeta), objetivo)
            if not os.path.exists(p):
                p = os.path.join(carpeta, objetivo)
            if os.path.exists(p):
                return p, "grupo"

    # La raiz del almacen NO es una capa partida: si se buscara ahi, cualquier fichero suelto
    # heredaria el primer recibo que aparezca por orden alfabetico y el gate diria «tiene
    # procedencia» citando la capa equivocada. Un dato sin recibo propio tiene que salir como
    # tal, no disfrazado del recibo del vecino.
    es_almacen = os.path.abspath(carpeta) in [os.path.abspath(d) for d in dirs]
    if os.path.isdir(carpeta) and not es_almacen:
        for cand in sorted(os.listdir(carpeta)):
            if cand != nombre and (cand.startswith("_recibo") or _es_recibo(cand, cfg)):
                return os.path.join(carpeta, cand), "carpeta"

    padre = os.path.dirname(carpeta)
    if es_almacen:
        return None, None
    stempadre = os.path.basename(carpeta).replace("-", "_")
    for cand in (stempadre + cfg["recibo"], cfg["recibo_capa"]):
        p = os.path.join(padre, cand)
        if os.path.exists(p):
            return p, "capa"
    return None, None


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def huella_en(rec, ruta):
    """Huella que el recibo declara para ESTE fichero, o None.

    Un recibo de capa partida no puede llevar un sha256 unico: guarda `huellas`
    {fichero: sha}. Sin esa distincion, sellar una capa de 52 trozos dejaria la huella del
    ultimo y las otras 51 quedarian sin vigilar creyendo que si.
    """
    if isinstance(rec.get("huellas"), dict):
        return rec["huellas"].get(os.path.basename(ruta))
    if rec.get("huella_de") not in (None, os.path.basename(ruta)):
        return None
    return rec.get("sha256")


def campos(rec):
    """`fuente` NO cuenta como URL: «MITECO» no permite reconstruir nada. O hay enlace, o hay
    `derivado_de` que diga de que fichero/capa se calculo este."""
    if not isinstance(rec, dict):
        return {"url": "", "licencia": "", "fecha": None, "derivado": ""}
    url = next((str(rec[k]) for k in CLAVES_URL if rec.get(k)), "")
    derivado = next((str(rec[k]) for k in CLAVES_DERIVADO if rec.get(k)), "").strip()
    lic = str(rec.get("licencia") or "")
    fecha = None
    for k in CLAVES_FECHA:
        v = rec.get(k)
        if not isinstance(v, str) or len(v) < 8:
            continue
        crudo = v.strip().replace("Z", "+00:00")
        for fmt in (None, "%Y%m%d%H%M%S", "%Y-%m-%d", "%Y%m%d"):
            try:
                fecha = datetime.datetime.fromisoformat(crudo) if fmt is None \
                    else datetime.datetime.strptime(crudo[:14], fmt)
                break
            except ValueError:
                continue
        if fecha:
            break
    if fecha and fecha.tzinfo:
        fecha = fecha.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    return {"url": url, "licencia": lic, "fecha": fecha, "derivado": derivado}


def es_url(v):
    return v.lower().startswith(("http://", "https://", "ftp://"))


def escribir_json(ruta, datos):
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(tmp, ruta)


def parece_completo(ruta):
    """Un JSON/GeoJSON truncado no se sella: se denuncia.

    Por qué: sellar calcula el sha de lo que haya, así que un fichero cortado por una escritura
    interrumpida quedaba firmado como bueno y viajaba al repo. La corrupción solo se veía después,
    y como «capa sin ámbito medido» — un síntoma que apunta al script equivocado.
    Comprobación barata y suficiente: un JSON empieza por { o [ y cierra con } o ].
    """
    if os.path.splitext(ruta)[1].lower() not in (".json", ".geojson"):
        return True
    try:
        with open(ruta, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            if fh.tell() == 0:
                return False
            fh.seek(0)
            primero = fh.read(1)
            fh.seek(-1, os.SEEK_END)
            ultimo = fh.read(1)
        return primero in (b"{", b"[") and ultimo in (b"}", b"]", b"\n", b" ")
    except OSError:
        return False


def sellar(raiz, datos, cfg, seco=False):
    dirs = directorios_datos(raiz, cfg)
    grupos = defaultdict(list)
    for ruta in datos:
        rec_path, _ = recibo_de(ruta, cfg, dirs)
        grupos[rec_path].append(ruta)
    sin = [os.path.relpath(r, raiz) for r in grupos.pop(None, [])]

    escritos, iguales = [], 0
    rotos = []
    ahora = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    for rec_path, rutas in grupos.items():
        cortados = [os.path.relpath(r, raiz) for r in rutas if not parece_completo(r)]
        if cortados:
            # No se sella lo que no está entero: se avisa y se deja el recibo con la huella vieja
            # (que ya no cuadrará, y eso es exactamente lo que hay que ver).
            rotos.extend(cortados)
            print("  ! no se sella, fichero truncado: %s" % ", ".join(cortados))
            continue
        try:
            with open(rec_path, encoding="utf-8") as fh:
                rec = json.load(fh)
        except Exception as e:
            print("  ! recibo ilegible %s: %s" % (os.path.relpath(rec_path, raiz), e))
            continue
        if not isinstance(rec, dict):
            continue
        if len(rutas) == 1:
            ruta = rutas[0]
            nuevas = {"sha256": sha256(ruta), "bytes": os.path.getsize(ruta),
                      "huella_de": os.path.basename(ruta)}
            if rec.get("huellas"):
                rec.pop("huellas", None)
            cambio = any(rec.get(k) != v for k, v in nuevas.items())
            rec.update(nuevas)
        else:
            huellas = {os.path.basename(r): sha256(r) for r in rutas}
            cambio = rec.get("huellas") != huellas
            rec["huellas"] = huellas
            rec.setdefault("huellas_bytes", sum(os.path.getsize(r) for r in rutas))
        if not cambio:
            iguales += 1
            continue
        rec["sellado"] = ahora
        if not seco:
            escribir_json(rec_path, rec)
        escritos.append((os.path.relpath(rec_path, raiz), len(rutas)))
    return escritos, iguales, sin, rotos


def revisar(raiz, datos, cfg, deuda, estricto, dias_aviso):
    ahora = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    errores, saldadas, avisos = [], [], []
    por_hash = defaultdict(list)
    marcas = {}
    dirs = directorios_datos(raiz, cfg)
    sin_sellar = con_huella = 0
    cobertura = defaultdict(int)

    def marcar(clave, tipo):
        n, tipos = marcas.setdefault(clave, (0, set()))
        tipos.add(tipo)

    for ruta in datos:
        nombre = os.path.relpath(ruta, raiz)
        rec_path, _ = recibo_de(ruta, cfg, dirs)
        clave = os.path.relpath(rec_path, raiz) if rec_path else nombre
        previo = marcas.get(clave, (0, set()))
        marcas[clave] = (previo[0] + 1, previo[1])
        if not rec_path:
            marcar(clave, "sin_recibo")
            por_hash[sha256(ruta)].append(nombre)
            continue
        try:
            with open(rec_path, encoding="utf-8") as fh:
                rec = json.load(fh)
        except Exception as e:
            errores.append("%s: recibo ilegible (%s)" % (nombre, e))
            continue
        f = campos(rec)
        if es_url(f["url"]) or f["derivado"]:
            cobertura["linaje"] += 1
        else:
            marcar(clave, "sin_url")
        if f["licencia"]:
            cobertura["licencia"] += 1
        else:
            marcar(clave, "sin_licencia")
        if not f["fecha"]:
            marcar(clave, "sin_fecha")
        elif f["fecha"] > ahora + datetime.timedelta(hours=2):
            errores.append("%s: fecha de descarga en el futuro (%s)" % (nombre, f["fecha"]))
        elif (ahora - f["fecha"]).days > dias_aviso:
            avisos.append("%s: descargado hace %d dias" % (nombre, (ahora - f["fecha"]).days))

        declarada = huella_en(rec, ruta)
        if declarada:
            con_huella += 1
            real = sha256(ruta)
            if real != declarada:
                errores.append("%s: la huella no cuadra con %s (el fichero cambio sin recibo "
                               "nuevo; vuelve a descargarlo o sella)"
                               % (nombre, os.path.relpath(rec_path, raiz)))
            elif rec.get("huella_de") == os.path.basename(ruta) \
                    and rec.get("bytes") not in (None, os.path.getsize(ruta)):
                errores.append("%s: bytes %s != %d" % (nombre, rec.get("bytes"),
                                                       os.path.getsize(ruta)))
        else:
            sin_sellar += 1
            if estricto:
                errores.append("%s: recibo sin huella (lanza --sellar)" % nombre)
        por_hash[declarada or sha256(ruta)].append(nombre)

    deuda_viva = [(t, c, n) for c, (n, tipos) in marcas.items() for t in tipos]
    congelado = {k: set(deuda.get(k) or []) for k in ("sin_recibo", "sin_url",
                                                      "sin_licencia", "sin_fecha")}
    MOTIVO = {"sin_recibo": "sin recibo de procedencia", "sin_url": "recibo sin linaje (URL)",
              "sin_licencia": "recibo sin licencia", "sin_fecha": "recibo sin fecha"}
    for tipo, clave_rec, n in [(t, c, n) for t, c, n in deuda_viva
                               if c not in congelado.get(t, set())]:
        errores.append("%s: %s (cubre %d fichero%s)"
                       % (clave_rec, MOTIVO[tipo], n, "" if n == 1 else "s"))
    for tipo, claves in congelado.items():
        vivos = {c for t, c, _ in deuda_viva if t == tipo}
        for c in sorted(claves - vivos):
            saldadas.append((tipo, c))

    return {
        "proyecto": os.path.basename(raiz), "ficheros": len(datos),
        "con_huella": con_huella, "sin_sellar": sin_sellar,
        "linaje": cobertura["linaje"], "licencia": cobertura["licencia"],
        "errores": errores, "avisos": avisos, "deuda": deuda_viva,
        "saldadas": saldadas,
        "duplicados": {h: v for h, v in por_hash.items() if len(v) > 1},
    }


def ruta_deuda(raiz, cfg):
    """La deuda se busca donde este: raiz, dentro del almacen o un nivel arriba. Buscarla en
    un solo sitio garantiza que el dia que alguien la mueva, el gate deje de verla y se ponga
    rojo por toda la deuda vieja de golpe."""
    candidatos = [os.path.join(raiz, cfg["deuda"])]
    candidatos += [os.path.join(d, cfg["deuda"]) for d in directorios_datos(raiz, cfg)]
    candidatos.append(os.path.join(os.path.dirname(raiz), cfg["deuda"]))
    for p in candidatos:
        if os.path.exists(p):
            return p
    return candidatos[0]


def cargar_deuda(raiz, cfg):
    p = ruta_deuda(raiz, cfg)
    if not os.path.exists(p):
        return {"congelado": None}
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def _main(argv=None):
    ap = argparse.ArgumentParser(description="huellas: procedencia e integridad del dato (v%s)"
                                            % VERSION)
    ap.add_argument("--sellar", action="store_true", help="escribe sha256+bytes en los recibos")
    ap.add_argument("--seco", action="store_true", help="con --sellar, no escribe")
    ap.add_argument("--estricto", action="store_true", help="exige huella en todos")
    ap.add_argument("--congelar-deuda", action="store_true", help="acepta la deuda actual")
    ap.add_argument("--sin-git", action="store_true", help="mide el disco, no lo commiteado")
    ap.add_argument("--dias", type=int, default=None, help="avisa de datos mas viejos")
    ap.add_argument("--json", action="store_true", help="salida para maquinas")
    ap.add_argument("--resumen", action="store_true", help="una linea, para cron")
    ap.add_argument("--init", action="store_true", help="escribe huellas.json detectado")
    ap.add_argument("--exportar", metavar="RUTA", help="vendoriza el script en RUTA")
    ap.add_argument("--version", action="version", version="huellas " + VERSION)
    a = ap.parse_args(argv)

    if a.exportar:
        shutil.copy2(os.path.abspath(__file__), a.exportar)
        print("copiado en %s (v%s)" % (a.exportar, VERSION))
        return 0

    raiz = raiz_proyecto()
    cfg = cargar_config(raiz)
    if a.sin_git:
        cfg["universo"] = "disco"
    if a.dias is not None:
        cfg["dias_aviso"] = a.dias

    if a.init:
        detectados = [os.path.relpath(d, raiz) for d in directorios_datos(raiz, cfg)]
        cfg["datos"] = detectados or ["."]
        escribir_json(os.path.join(raiz, CONFIG), cfg)
        print("escrito %s con datos=%s" % (CONFIG, cfg["datos"]))
        return 0

    datos = universo(raiz, cfg)
    if not datos:
        print("%s: no hay ficheros de datos (%s)" % (cfg["universo"], cfg["datos"]))
        return 0

    if a.sellar:
        escritos, iguales, sin, rotos = sellar(raiz, datos, cfg, seco=a.seco)
        print("  sellados ......... %d recibos%s" % (len(escritos),
                                                    " (seco)" if a.seco else ""))
        print("  ya cuadraban ..... %d" % iguales)
        if sin:
            print("  sin recibo ....... %d (no se sella un dato sin procedencia)" % len(sin))
        if rotos:
            print("  TRUNCADOS ........ %d ficheros no se sellan: %s" % (len(rotos), ", ".join(rotos[:5])))
            return 1

    r = revisar(raiz, datos, cfg, cargar_deuda(raiz, cfg), a.estricto, cfg["dias_aviso"])

    if a.congelar_deuda:
        nueva = {"congelado": datetime.datetime.now(datetime.timezone.utc).replace(
            microsecond=0).isoformat(), "version": VERSION, "ficheros": r["ficheros"],
            "nota": "Deuda medida y aceptada; solo se paga al saldarla; lo nuevo es error."}
        for t in ("sin_recibo", "sin_url", "sin_licencia", "sin_fecha"):
            nueva[t] = sorted(c for tt, c, _ in r["deuda"] if tt == t)
        escribir_json(ruta_deuda(raiz, cfg), nueva)
        print("  deuda congelada .. %d marcas" % sum(len(nueva[t]) for t in
              ("sin_recibo", "sin_url", "sin_licencia", "sin_fecha")))

    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
        return 1 if r["errores"] else 0

    pct = lambda n: 100.0 * n / max(1, r["ficheros"])
    if a.resumen:
        print("%s: %d ficheros · huella %d%% · linaje %d%% · licencia %d%% · %s"
              % (r["proyecto"], r["ficheros"], pct(r["con_huella"]), pct(r["linaje"]),
                 pct(r["licencia"]), "ROJO" if r["errores"] else "VERDE"))
        return 1 if r["errores"] else 0

    print("=" * 58)
    print(" %s · HUELLAS DEL DATO (v%s)" % (r["proyecto"].upper(), VERSION))
    print("=" * 58)
    print("  ficheros de datos .... %d (%s)" % (r["ficheros"], cfg["universo"]))
    print("  con huella ........... %d (%.0f %%)" % (r["con_huella"], pct(r["con_huella"])))
    print("  linaje ............... %d (%.0f %%)" % (r["linaje"], pct(r["linaje"])))
    print("  licencia ............. %d (%.0f %%)" % (r["licencia"], pct(r["licencia"])))
    print("  sin sellar ........... %d%s" % (r["sin_sellar"],
          "" if r["con_huella"] else " (lanza --sellar)"))
    tipos = {t: sum(1 for x in r["deuda"] if x[0] == t)
             for t in ("sin_recibo", "sin_url", "sin_licencia", "sin_fecha")}
    print("  deuda congelada ...... %d marcas (sin recibo %d · sin URL %d · sin licencia %d "
          "· sin fecha %d)" % (len(r["deuda"]), tipos["sin_recibo"], tipos["sin_url"],
                               tipos["sin_licencia"], tipos["sin_fecha"]))
    if r["saldadas"]:
        print("  SALDADAS (recongela) . %d" % len(r["saldadas"]))
    if r["duplicados"]:
        print("  contenido repetido ... %d grupos" % len(r["duplicados"]))
        for h, v in list(r["duplicados"].items())[:3]:
            print("    %s en %d rutas: %s" % (h[:12], len(v), " · ".join(v[:3])))
    if r["avisos"]:
        print("  datos viejos ......... %d" % len(r["avisos"]))
    if r["errores"]:
        print("-" * 58)
        for e in r["errores"][:20]:
            print("  x " + e)
        if len(r["errores"]) > 20:
            print("  ... y %d mas (--json para la lista)" % (len(r["errores"]) - 20))
        print(" RESULTADO: ROJO")
        return 1
    print(" RESULTADO: VERDE")
    return 0


def main(argv=None):
    try:
        if __package__:
            from .publicar_geojson import bloqueo_huellas
        else:
            from publicar_geojson import bloqueo_huellas
    except ImportError:
        return _main(argv)  # utilidad también se distribuye como fichero independiente
    with bloqueo_huellas(raiz_proyecto()):
        return _main(argv)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        # `| head` cierra la tuberia; en un gate eso no puede parecer un fallo del gate.
        os._exit(0)
