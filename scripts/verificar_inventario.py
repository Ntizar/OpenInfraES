"""Cruza el inventario de trabajo con el índice Git, incluso en una copia parcial."""
import json
from collections import defaultdict
from pathlib import Path
import subprocess

if __package__:
    from .lectura_capas import leer_inventario
else:
    from lectura_capas import leer_inventario

ROOT = Path(__file__).resolve().parents[1]


def verificar():
    blobs = {}
    for linea in subprocess.check_output(["git", "ls-files", "-s", "-z"], cwd=ROOT).split(b"\0"):
        if linea:
            meta, ruta = linea.split(b"\t", 1)
            blobs[ruta.decode()] = meta.split()[1].decode()
    filas = leer_inventario((ROOT / "visor-inventario.js").read_text(encoding="utf-8")).filas
    catalogo = json.loads((ROOT / "datos/catalogo.json").read_text(encoding="utf-8"))["capas"]
    ids = {c["id"] for c in filas}
    rutas = defaultdict(list)
    partes = 0
    errores = []
    for c in filas:
        if c.get("fichero"):
            rutas[c["fichero"]].append(c["id"])
        if c.get("carpeta"):
            base = c["carpeta"]
            indice = base + "/index.json"
            if indice not in blobs or not (ROOT / indice).is_file():
                errores.append(indice)
                continue
            idx = json.loads((ROOT / indice).read_text(encoding="utf-8"))
            if sum(p["n"] for p in idx["partes"]) != idx["total"] or idx["capa"] != c["id"]:
                errores.append(indice)
            for p in idx["partes"]:
                partes += 1
                ruta = base + "/" + p["fichero"]
                if ruta not in blobs:
                    errores.append(ruta)
    mismos = defaultdict(list)
    for ruta in rutas:
        if ruta not in blobs:
            errores.append(ruta)
        else:
            mismos[blobs[ruta]].append(ruta)
    return dict(definiciones=len(filas), rutas=len(rutas), partes=partes, errores=errores,
                compartidas={k:v for k,v in rutas.items() if len(v)>1},
                copias=[v for v in mismos.values() if len(v)>1],
                solo_visor=sorted(ids-set(catalogo)), solo_catalogo=sorted(set(catalogo)-ids))


if __name__ == "__main__":
    resultado = verificar()
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(bool(resultado["errores"]))
