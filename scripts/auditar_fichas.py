#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audita las FICHAS del visor: qué capa no va a poder enseñar nada al pinchar.

Hermano de `auditar_capas.py` (aquel mira el catálogo: ficheros huérfanos y duplicados; este mira
el dato de dentro). Abre la cabeza de cada GeoJSON y dice, capa por capa:

    sin_fichero  la capa apunta a un fichero que no existe
    vacia        el fichero no tiene ni una feature (el visor pinta una capa muerta)
    solo_id      las properties son solo {id}, que no dice nada al usuario
    sin_numeros  hay ficha pero ningún valor numérico: sirve de etiqueta, no de dato
    ok           hay al menos un número que enseñar

No arregla nada: mide y ordena el trabajo por gravedad.

    python scripts/auditar_fichas.py
    python scripts/auditar_fichas.py --json /tmp/fichas.json
"""
import json
import os
import re
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMITE = 12 * 1024 * 1024


def _node():
    """El primer node que arranque. En la VM el del PATH puede no tener libatomic y el bueno es
    el de ~/.hermes/node; probar `node` a secas revienta según cómo venga el PATH."""
    candidatos = [shutil.which("node"), os.path.expanduser("~/.hermes/node/bin/node"),
                  os.path.expanduser("~/.local/bin/node")]
    for c in candidatos:
        if not c or not os.path.exists(c):
            continue
        try:
            if subprocess.run([c, "--version"], capture_output=True, timeout=30).returncode == 0:
                return c
        except Exception:  # noqa: BLE001
            continue
    raise SystemExit("no hay ningún node que arranque (falta libatomic?)")


def capas_del_visor():
    """Las capas de visor-inventario.js. Se evalúan con node: son un literal de JS con funciones dentro."""
    js = ("const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');"
          "const i=s.indexOf('const CAPAS = [');const j=s.indexOf('\\n];', i);"
          "const CAPAS=eval(s.slice(i+14, j+2));process.stdout.write(JSON.stringify(CAPAS));")
    r = subprocess.run([_node(), "-e", js, os.path.join(RAIZ, "visor-inventario.js")],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise SystemExit("no se pudo leer CAPAS de visor-inventario.js: " + r.stderr[:200])
    return json.loads(r.stdout)


def propiedades(ruta):
    if not os.path.exists(ruta):
        return None
    if os.path.getsize(ruta) > LIMITE:
        return "grande"
    try:
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
    except Exception:  # noqa: BLE001
        return "ilegible"
    for ft in d.get("features") or []:
        return ft.get("properties")
    return {}


def audita(capa):
    # Un punto (una cámara, un faro) no tiene por qué llevar un número: su ficha es su nombre y su
    # tipo. El listón de «esto no enseña nada» se aplica a los polígonos, que son coropletas.
    tipo = capa.get("tipo")
    fichero = capa.get("fichero")
    if not fichero:
        return "ok", "sin fichero propio"
    ruta = os.path.join(RAIZ, fichero)
    p = propiedades(ruta)
    if p is None:
        return "sin_fichero", fichero
    if p in ("grande", "ilegible"):
        return "ok", str(p)
    if not p:
        return "vacia", fichero
    claves = [k for k in p if k != "id"]
    if not claves:
        return ("solo_id" if tipo == "poligono" else "etiqueta"), ",".join(list(p)[:3])
    numeros = [k for k in claves
               if isinstance(p[k], (int, float)) and not isinstance(p[k], bool)
               and not re.match(r"^(color_|tramo_)", k)]
    if not numeros:
        if tipo == "poligono":
            return "sin_numeros", ",".join(claves[:4])
        return "etiqueta", ",".join(claves[:3])
    return "ok", "%d campos · %s" % (len(claves), ",".join(numeros[:3]))


def main():
    capas = capas_del_visor()
    filas, cuenta = [], {}
    for c in capas:
        estado, detalle = audita(c)
        cuenta[estado] = cuenta.get(estado, 0) + 1
        filas.append({"id": c.get("id"), "grupo": c.get("grupo"), "estado": estado,
                      "detalle": detalle})
    orden = {"sin_fichero": 0, "vacia": 1, "solo_id": 2, "sin_numeros": 3, "etiqueta": 4, "ok": 5}
    filas.sort(key=lambda f: (orden.get(f["estado"], 9), f["id"]))
    print("capas en el visor: %d · %s" % (len(capas), cuenta))
    for f in filas:
        if f["estado"] not in ("ok", "etiqueta"):
            print("  %-11s %-26s %s" % (f["estado"], f["id"], str(f["detalle"])[:64]))
    if "--json" in sys.argv:
        ruta = sys.argv[sys.argv.index("--json") + 1]
        with open(ruta, "w", encoding="utf-8") as fh:
            json.dump({"capas": len(capas), "cuenta": cuenta, "filas": filas}, fh,
                      ensure_ascii=False, indent=1)
        print("-> %s" % ruta)


if __name__ == "__main__":
    main()
