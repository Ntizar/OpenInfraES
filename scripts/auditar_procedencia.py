#!/usr/bin/env python3
"""Auditoría exhaustiva de fichas de puntos: no solo la primera feature.

Lee el catálogo y las fuentes del proyecto; no modifica ni publica datos.
python scripts/auditar_procedencia.py [--json informe.json] [--estricto]
"""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

RAIZ = Path(__file__).resolve().parents[1]
INTERNOS = {"id", "gid", "objectid", "osm_id", "slug", "fuente", "source", "color"}
def url(v):
    if not isinstance(v, str):
        return False
    try:
        p = urlsplit(v)
        return p.scheme in ("http", "https") and bool(p.hostname)
    except ValueError:
        return False

def tiene_dato(p):
    return any(k.lower() not in INTERNOS and not k.startswith(("color", "_"))
               and v is not None and v != "" and v != [] and v != {}
               for k, v in p.items())

def cuenta(features, fuente):
    total = con_datos = con_enlace = sin_geometria = 0
    campos = {}
    for f in features:
        total += 1
        p = f.get("properties") or {}
        con_datos += tiene_dato(p)
        con_enlace += any(url(v) and any(t in k.lower() for t in
                          ("url", "web", "enlace", "link", "fuente", "source", "ficha", "document"))
                          for k, v in p.items())
        sin_geometria += not bool(f.get("geometry"))
        for k, v in p.items():
            if v is not None and v != "":
                campos[k] = campos.get(k, 0) + 1
    return {"objetos": total, "con_atributos": con_datos,
            "sin_atributos": total-con_datos, "con_enlace_registro": con_enlace,
            "sin_enlace_ni_fuente": 0 if fuente else total-con_enlace,
            "sin_geometria": sin_geometria, "campos": campos}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--estricto", action="store_true")
    args = parser.parse_args()
    capas = json.loads((RAIZ/"datos/capas.json").read_text(encoding="utf-8"))["capas"]
    fuentes = json.loads((RAIZ/"datos/fuentes.json").read_text(encoding="utf-8"))["capas"]
    salida = []
    for c in capas:
        if c.get("tipo") != "punto":
            continue
        cid = c["id"]
        f = fuentes.get(cid) or {}
        fuente = url(f.get("url"))
        row = {"id": cid, "fuente_documentada": fuente, "fichero": c.get("fichero")}
        if not c.get("fichero"):
            row["estado"] = "sin fichero propio: requiere comprobación específica"
        else:
            try:
                d = json.loads((RAIZ/c["fichero"]).read_text(encoding="utf-8"))
                if not isinstance(d.get("features"), list):
                    raise ValueError("No es FeatureCollection")
                row.update(cuenta(d["features"], fuente))
                row["estado"] = "auditada"
                row["nota"] = "cuenta del fichero completo; no aplica filtros del visor"
            except (OSError, ValueError) as e:
                row["estado"] = "no auditada"
                row["error"] = str(e)
        salida.append(row)
    for r in salida:
        print(r["id"], r["estado"], "sin atributos:", r.get("sin_atributos", "?"),
              "sin procedencia:", r.get("sin_enlace_ni_fuente", "?"))
    if args.json:
        args.json.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    problemas = sum(r["estado"] != "auditada" or not r.get("objetos") or
                    bool(r.get("sin_atributos") or r.get("sin_enlace_ni_fuente") or r.get("sin_geometria"))
                    for r in salida)
    print(f"{len(salida)} capas puntuales; {problemas} requieren revisión")
    return int(args.estricto and bool(problemas))

if __name__ == "__main__":
    raise SystemExit(main())
