#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Huellas del dato: demuestra que el fichero es el que dice su recibo.

POR QUE EXISTE
--------------
El validador comprueba `features`, sumas y cobertura, pero ninguna de esas cosas detecta
el fallo mas caro: que alguien (o un agente) sobrescriba un GeoJSON y el recibo siga
diciendo lo de ayer. El recibo seria cierto sobre un fichero que ya no existe. Un SHA-256
en el recibo cierra ese agujero: si el fichero cambia, la huella deja de cuadrar.

QUE COMPRUEBA (por fichero de datos versionado)
----------------------------------------------
  1. Recibo.        Sin recibo no hay procedencia. Un dato sin recibo no se publica.
  2. URL.           De donde salio. Sin URL no se puede reconstruir ni defender.
  3. Licencia.      Con que derecho se publica. Sin licencia, el conjunto entero es
                    un riesgo legal si se mezcla.
  4. Fecha.         Cuando se descargo, y que no sea del futuro.
  5. Huella.        sha256 + bytes del fichero, congelados en el recibo. Si no cuadra,
                    el fichero cambio sin pasar por quien lo firma.
  6. Duplicados.    El mismo contenido en dos rutas = dos verdades del mismo dato.

QUE NO COMPRUEBA (y por que)
---------------------------
- No re-cuenta `features` de cada GeoJSON: cuesta segundos por fichero y la huella ya
  responde a la misma pregunta («¿es este el fichero que declare?») en milisegundos.
  Los conteos siguen donde estaban, en validar.py, para las capas que importan.
- No inventa recibos ni licencias. Si falta, lo lista y para ahi: rellenarlo es una
  decision de David, no un valor por defecto que luego nadie revisa.

LA DEUDA SE CONGELA, NO SE TAPA
-------------------------------
Hoy faltan licencias y recibos. Un gate que arranca en rojo se ignora en una semana, asi
que `--congelar-deuda` guarda la lista de lo que falta HOY en datos/_huellas_deuda.json.
El gate se pone rojo solo con lo NUEVO. Cuando se arregla algo, se vuelve a congelar y la
lista encoge: la deuda se ve, se mide y se salda; no se esconde.

USO
---
    python scripts/huellas.py                  # comprueba (rc=0 verde, rc=1 rojo)
    python scripts/huellas.py --sellar         # escribe sha256+bytes en los recibos
    python scripts/huellas.py --estricto       # exige huella en TODOS (falla si falta)
    python scripts/huellas.py --congelar-deuda # fija la deuda actual como aceptada
    python scripts/huellas.py --json

--sellar es idempotente: si la huella ya cuadra, no reescribe el recibo (no ensucia git).
Va DESPUES de descargar y ANTES de commitear; entonces la huella publicada es la real.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys
from collections import defaultdict

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
DEUDA = os.path.join(DATOS, "_huellas_deuda.json")

# Solo se le pide recibo a lo que es DATO. Los indices, catalogos y diccionarios son
# documentacion del conjunto y no tienen descarga propia: pedirles recibo seria ruido.
EXT_DATO = (".geojson", ".csv", ".parquet")
NO_DATO = {"index.json", "catalogo.json", "fuentes.json", "esquema.json", "vocabulario.json",
           "capas.json", "ambitos.json", "agregados.json", "_procedencia.json",
           "_huellas_deuda.json", "alias_demarcaciones.json", "cp_municipios.json"}
CLAVES_FECHA = ("descargado", "capturado", "generado", "actualizado", "elaborado")
CLAVES_URL = ("url", "url_geojson", "url_csv", "enlace", "origen")
CLAVES_DERIVADO = ("derivado_de", "derivado")  # un fichero propio cita de que se calculo


def rel(ruta):
    return os.path.relpath(ruta, RAIZ)


def versionados():
    """El universo es lo que esta en git, no lo que hay en el disco.

    En CI el disco solo tiene lo commiteado; en la VM hay capas pesadas sin versionar.
    Medir el disco daria dos veredictos distintos para el mismo commit. Se mide git.
    """
    salida = subprocess.run(["git", "ls-files", "-z", "datos"], cwd=RAIZ,
                            capture_output=True, text=True, check=True).stdout
    rutas = [os.path.join(RAIZ, p) for p in salida.split("\0") if p]
    datos = []
    for r in rutas:
        nombre = os.path.basename(r)
        if nombre in NO_DATO:
            continue
        if r.endswith(EXT_DATO):
            datos.append(r)
    return sorted(datos)


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def recibo_de(ruta):
    """Recibo que cubre un fichero: el de al lado, el de su carpeta o el de su capa.

    Una capa partida (52 provincias en una carpeta) no tiene 52 recibos porque no son 52
    descargas: es una capa, un recibo. Se sube un nivel y se busca ahi. Asi el gate mide
    procedencia real, no la forma en que se troceo el fichero. Si no se hiciera, el gate
    marcaria 500 ficheros que si tienen procedencia y se convertiria en ruido ignorable.
    """
    base = ruta[:-len(".geojson")] if ruta.endswith(".geojson") else os.path.splitext(ruta)[0]
    propio = base + "_recibo.json"
    if os.path.exists(propio):
        return propio, "fichero"

    nombre = os.path.basename(ruta)
    carpeta = os.path.dirname(ruta)
    # los agregados se calculan de los GeoJSON que ya tienen recibo: su procedencia es
    # datos/agregados.json, que declara la fecha de calculo y de donde salen.
    if nombre.startswith("agregado_"):
        p = os.path.join(DATOS, "agregados.json")
        if os.path.exists(p):
            return p, "grupo"

    # recibo dentro de la propia carpeta (capas ya troceadas que lo llevan consigo)
    for cand in sorted(os.listdir(carpeta)):
        if cand == nombre:
            continue
        if cand.startswith("_recibo") or cand.endswith("_recibo.json"):
            return os.path.join(carpeta, cand), "carpeta"

    # recibo de la capa, que vive en la carpeta de arriba: datos/<capa>_recibo.json
    padre = os.path.dirname(carpeta)
    stem = os.path.basename(carpeta).replace("-", "_")
    for cand in (stem + "_recibo.json", "_recibo.json"):
        p = os.path.join(padre, cand)
        if os.path.exists(p):
            return p, "capa"
    return None, None


def campos(rec):
    """Normaliza un recibo: unos declaran `url`, otros `origen`; la fecha igual.

    `fuente` NO cuenta como URL: «MITECO» no permite reconstruir nada. O hay enlace, o hay
    `derivado_de` que diga de que fichero/capa se calculo este.
    """
    if not isinstance(rec, dict):
        return {"url": "", "licencia": "", "fecha": None, "derivado": ""}
    url = next((str(rec[k]) for k in CLAVES_URL if rec.get(k)), "")
    # Un fichero calculado aqui (simplificado, agregados, perfil municipal) no tiene URL de
    # origen porque no viene de fuera: pedirle una es pedir la cosa equivocada. Lo que hace
    # falta es saber DE QUE se deriva. Sin esta salida, el gate marcaria 16 capas propias como
    # si les faltara la fuente, y el que lo lea perderia el tiempo buscando una URL que no
    # existe (o peor: se la inventaria para callar el aviso).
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


def cargar_deuda():
    if not os.path.exists(DEUDA):
        return {"congelado": None, "sin_recibo": [], "sin_url": [], "sin_licencia": [],
                "sin_fecha": []}
    with open(DEUDA, encoding="utf-8") as fh:
        return json.load(fh)


def escribir_json(ruta, datos):
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(tmp, ruta)


def huella_en(rec, ruta):
    """Huella que el recibo declara para ESTE fichero, o None.

    Un recibo de capa partida (52 provincias) no puede llevar un sha256 unico: guarda un
    mapa `huellas` {fichero: sha}. Si el recibo cubre un solo fichero, lleva `sha256` suelto.
    Sin esta distincion, sellar una capa de 52 trozos dejaria en el recibo la huella del
    ultimo trozo y las otras 51 quedarian sin vigilar creyendo que si.
    """
    if isinstance(rec.get("huellas"), dict):
        return rec["huellas"].get(os.path.basename(ruta))
    if rec.get("huella_de") not in (None, os.path.basename(ruta)):
        return None
    return rec.get("sha256")


def sellar(datos, seco=False):
    """Escribe la huella en el recibo. Idempotente a proposito: reescribir 700 recibos
    identicos en cada commit hace que nadie mire el diff.

    Se agrupa por recibo y se escribe UNA vez por recibo: una capa de 52 trozos tiene un
    recibo, no 52, y reescribirlo 52 veces dejaria solo la huella del ultimo.
    """
    grupos = defaultdict(list)
    for ruta in datos:
        rec_path, origen = recibo_de(ruta)
        if rec_path:
            grupos[rec_path].append(ruta)
        else:
            grupos[None].append(ruta)

    escritos, iguales = [], 0
    sin = [rel(r) for r in grupos.pop(None, [])]
    ahora = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()

    for rec_path, rutas in grupos.items():
        try:
            with open(rec_path, encoding="utf-8") as fh:
                rec = json.load(fh)
        except Exception as e:
            print("  ! recibo ilegible %s: %s" % (rel(rec_path), e))
            continue
        if not isinstance(rec, dict):
            print("  ! recibo no es objeto %s" % rel(rec_path))
            continue

        if len(rutas) == 1:
            ruta = rutas[0]
            nuevas = {"sha256": sha256(ruta), "bytes": os.path.getsize(ruta),
                      "huella_de": os.path.basename(ruta)}
            if rec.get("huellas") and {k: rec[k] for k in nuevas} != nuevas:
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
        escritos.append((rel(rec_path), len(rutas)))
    return escritos, iguales, sin


def revisar(datos, deuda, estricto, dias_aviso):
    ahora = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    errores, saldadas, avisos = [], [], []
    por_hash = defaultdict(list)
    sin_sellar = 0
    con_huella = 0
    marcas = {}          # clave del recibo -> (n ficheros, {tipos de falta})
    deuda_viva = []

    def marcar(clave, tipo):
        n, tipos = marcas.setdefault(clave, (0, set()))
        tipos.add(tipo)

    for ruta in datos:
        nombre = rel(ruta)
        rec_path, origen = recibo_de(ruta)
        clave = rel(rec_path) if rec_path else rel(ruta)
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
        # linaje = de donde viene: un enlace real, o de que se deriva si se calculo aqui
        if not es_url(f["url"]) and not f["derivado"]:
            marcar(clave, "sin_url")
        if not f["licencia"]:
            marcar(clave, "sin_licencia")
        if not f["fecha"]:
            marcar(clave, "sin_fecha")
        elif f["fecha"] > ahora + datetime.timedelta(hours=2):
            errores.append("%s: fecha de descarga en el futuro (%s)" % (nombre, f["fecha"]))
        elif (ahora - f["fecha"]).days > dias_aviso:
            avisos.append("%s: descargado hace %d dias (%s)"
                          % (nombre, (ahora - f["fecha"]).days, f["fecha"].date()))

        declarada = huella_en(rec, ruta)
        if declarada:
            con_huella += 1
            real = sha256(ruta)
            if real != declarada:
                errores.append("%s: la huella no cuadra con %s (el fichero cambio sin "
                               "recibo nuevo; vuelve a descargarlo o sella)"
                               % (nombre, rel(rec_path)))
            elif rec.get("huella_de") == os.path.basename(ruta) \
                    and rec.get("bytes") not in (None, os.path.getsize(ruta)):
                errores.append("%s: bytes %s != %d" % (nombre, rec.get("bytes"),
                                                       os.path.getsize(ruta)))
        else:
            sin_sellar += 1
            if estricto:
                errores.append("%s: recibo sin huella (lanza --sellar)" % nombre)
        por_hash[declarada or sha256(ruta)].append(nombre)

    # La deuda se cuenta por RECIBO, no por fichero: un recibo de capa partida sin licencia
    # son 52 ficheros, pero es UNA tarea. Contada por fichero, la lista asusta (495 marcas)
    # y nadie la cierra; contada por recibo son 20 lineas de trabajo y se acaba.
    deuda_viva = [(tipo, clave, n) for clave, (n, tipos) in marcas.items() for tipo in tipos]

    # La deuda congelada no es un error: es lo que ya sabiamos. Lo nuevo si.
    congelado = {k: set(deuda.get(k) or []) for k in ("sin_recibo", "sin_url",
                                                      "sin_licencia", "sin_fecha")}
    nuevos = [(t, c, n) for t, c, n in deuda_viva if c not in congelado.get(t, set())]
    MOTIVO = {"sin_recibo": "sin recibo de procedencia",
              "sin_url": "recibo sin URL de origen",
              "sin_licencia": "recibo sin licencia",
              "sin_fecha": "recibo sin fecha de descarga"}
    for tipo, clave_rec, n in nuevos:
        errores.append("%s: %s (cubre %d fichero%s)"
                       % (clave_rec, MOTIVO[tipo], n, "" if n == 1 else "s"))
    for tipo, claves_rec in congelado.items():
        vivos = {c for t, c, _ in deuda_viva if t == tipo}
        for c in sorted(claves_rec - vivos):
            saldadas.append((tipo, c))

    duplicados = {h: v for h, v in por_hash.items() if len(v) > 1}
    return {
        "ficheros": len(datos), "con_huella": con_huella, "sin_sellar": sin_sellar,
        "errores": errores, "avisos": avisos, "deuda": deuda_viva,
        "nuevos": nuevos, "saldadas": saldadas, "duplicados": duplicados,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Huellas y procedencia del dato")
    ap.add_argument("--sellar", action="store_true", help="escribe sha256+bytes en los recibos")
    ap.add_argument("--seco", action="store_true", help="con --sellar, no escribe nada")
    ap.add_argument("--estricto", action="store_true", help="exige huella en todos")
    ap.add_argument("--congelar-deuda", action="store_true", help="fija la deuda actual")
    ap.add_argument("--dias", type=int, default=45, help="avisa de datos mas viejos (45)")
    ap.add_argument("--json", action="store_true", help="salida para maquinas")
    a = ap.parse_args(argv)

    datos = versionados()
    if not datos:
        print("no hay ficheros de datos versionados en datos/")
        return 1

    if a.sellar:
        escritos, iguales, sin = sellar(datos, seco=a.seco)
        modo = " (seco, sin escribir)" if a.seco else ""
        print("  sellados ......... %d recibos nuevos%s" % (len(escritos), modo))
        print("  ya cuadraban ..... %d" % iguales)
        if sin:
            print("  sin recibo ....... %d (no se sella un dato sin procedencia: %s)"
                  % (len(sin), ", ".join(sin[:4])))
        for r, n in escritos[:6]:
            print("    + %s (cubre %d fichero%s)" % (r, n, "" if n == 1 else "s"))
        if len(escritos) > 6:
            print("    ... y %d mas" % (len(escritos) - 6))

    r = revisar(datos, cargar_deuda(), a.estricto, a.dias)

    if a.congelar_deuda:
        nueva = {"congelado": datetime.datetime.now(datetime.timezone.utc).replace(
            microsecond=0).isoformat(), "nota": "Deuda medida y aceptada. Solo se paga "
            "cuando se salda; lo nuevo es error desde ya.", "ficheros": r["ficheros"]}
        for tipo in ("sin_recibo", "sin_url", "sin_licencia", "sin_fecha"):
            nueva[tipo] = sorted(c for t, c, _ in r["deuda"] if t == tipo)
        escribir_json(DEUDA, nueva)
        print("  deuda congelada .. %d marcas en %s" % (sum(len(nueva[t]) for t in
              ("sin_recibo", "sin_url", "sin_licencia", "sin_fecha")), rel(DEUDA)))

    if a.json:
        print(json.dumps({k: (v if k != "duplicados" else
                              {h[:12]: v for h, v in v.items()})
                          for k, v in r.items()}, ensure_ascii=False, indent=1))
        return 1 if r["errores"] else 0

    pct = lambda n: 100.0 * n / max(1, r["ficheros"])
    print("=" * 58)
    print(" OPENINFRAES · HUELLAS DEL DATO")
    print("=" * 58)
    print("  ficheros de datos .... %d versionados" % r["ficheros"])
    print("  con huella ........... %d (%.0f %%)" % (r["con_huella"], pct(r["con_huella"])))
    print("  sin sellar ........... %d (lanza --sellar)" % r["sin_sellar"])
    print("  deuda congelada ...... %d marcas" % len(r["deuda"]))
    if r["saldadas"]:
        print("  SALDADAS (recongela) . %d: %s" % (len(r["saldadas"]),
              ", ".join(n for _, n in r["saldadas"][:4])))
    if r["duplicados"]:
        print("  contenido repetido ... %d grupos" % len(r["duplicados"]))
        for h, v in list(r["duplicados"].items())[:3]:
            print("    %s en %d rutas: %s" % (h[:12], len(v), " · ".join(v[:3])))
    if r["avisos"]:
        print("  datos viejos ......... %d (mas de %d dias)" % (len(r["avisos"]), a.dias))
    if r["errores"]:
        print("-" * 58)
        for e in r["errores"][:25]:
            print("  x " + e)
        if len(r["errores"]) > 25:
            print("  ... y %d errores mas (--json para la lista)" % (len(r["errores"]) - 25))
        print(" RESULTADO: ROJO")
        return 1
    print(" RESULTADO: VERDE")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        # `| head` cierra la tuberia y Python escupe un traceback: en un gate eso parece un
        # fallo del gate cuando solo es que el que lee cerro antes. Se sale limpio.
        os._exit(0)
