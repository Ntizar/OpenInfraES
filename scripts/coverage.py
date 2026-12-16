#!/usr/bin/env python3
"""Matriz de cobertura: las 339 entradas del catálogo, por grupo, organismo y TTL.

DOC-002 del ROADMAP. Se regenera desde datos/catalogo.json —la única puerta de
lectura del estado medido— y escribe docs/COBERTURA.md. El estado VIVO es
/api/salud (el contenedor); este fichero es la matriz estática que sobrevive al
contenedor y se puede auditar a ojo.

    python3 scripts/coverage.py            # escribe docs/COBERTURA.md
    python3 scripts/coverage.py --stdout   # solo consola, sin escribir
"""
from __future__ import annotations

import argparse
import json
import os
from collections import Counter
from datetime import datetime, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOGO = os.path.join(RAIZ, "datos", "catalogo.json")
SALIDA = os.path.join(RAIZ, "docs", "COBERTURA.md")
VISOR = os.path.join(RAIZ, "index.html")


def grupos_del_visor() -> dict:
    """id → grupo, leído del `const CAPAS` de index.html.

    El catálogo no guarda grupo: lo pone el visor (CAPAS es la lista de lo que se
    pinta). Sin este cruce, la matriz sale entera en «sin grupo».
    """
    import re
    mapa: dict = {}
    try:
        html = open(VISOR, encoding="utf-8").read()
        m = re.search(r"const CAPAS\s*=\s*\[", html)
        if not m:
            return mapa
        bloque = html[m.end(): html.find("\n];", m.end())]
        marcas = [(x.start(), x.group(1)) for x in re.finditer(r'\{\s*id:\s*"([a-z0-9\-_.]+)"', bloque)]
        for i, (pos, cid) in enumerate(marcas):
            trozo = bloque[pos: marcas[i + 1][0] if i + 1 < len(marcas) else len(bloque)]
            g = re.search(r'grupo:\s*"([^"]+)"', trozo[:900])
            if g:
                mapa[cid] = g.group(1)
    except OSError:
        pass
    return mapa


def ttl_corto(c: dict) -> str:
    s = c.get("ttl_segundos") or 0
    if s >= 31536000:
        return "anual"
    if s >= 15552000:
        return "semestral"
    if s >= 7776000:
        return "trimestral"
    if s >= 2592000:
        return "mensual"
    if s >= 604800:
        return "semanal"
    if s >= 86400:
        return "diario"
    if s >= 3600:
        return "horario"
    return "vivo" if s else "sin TTL"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stdout", action="store_true", help="no escribir el fichero")
    args = ap.parse_args()

    d = json.load(open(CATALOGO, encoding="utf-8"))
    capas = list(d.get("capas", {}).values())
    resumen = d.get("resumen", {})
    total = len(capas)
    caducadas = [c for c in capas if c.get("caducado")]
    sin_ttl = [c for c in capas if not c.get("ttl_declarado")]
    objetos = sum(c.get("features") or 0 for c in capas)

    por_grupo: Counter = Counter()
    por_organismo: Counter = Counter()
    por_ttl: Counter = Counter()
    cad_por_grupo: Counter = Counter()
    gv = grupos_del_visor()
    for c in capas:
        c["grupo"] = c.get("grupo") or gv.get(c.get("id"))
        por_grupo[c.get("grupo") or "sin grupo"] += 1
        por_organismo[c.get("organismo") or "sin organismo"] += 1
        por_ttl[ttl_corto(c)] += 1
        if c.get("caducado"):
            cad_por_grupo[c.get("grupo") or "sin grupo"] += 1

    hoy = datetime.now(timezone.utc).strftime("%d-%m-%Y %H:%M UTC")
    lineas: list[str] = []
    a = lineas.append
    a("# Cobertura de OpenInfraES")
    a("")
    a(f"_Generado el {hoy} por `scripts/coverage.py` desde `datos/catalogo.json`. "
      "El estado vivo está en `/api/salud`; esto es la matriz estática._")
    a("")
    a(f"**{total} entradas de catálogo** · {objetos:,} objetos · "
      f"{len(por_grupo)} grupos · {len(por_organismo)} organismos · "
      f"**{len(caducadas)} caducadas** · {len(sin_ttl)} sin TTL declarado")
    a("")
    if caducadas:
        a("## Caducadas")
        a("")
        a("| capa | grupo | edad (días) | TTL | fecha del dato |")
        a("|---|---|---|---|---|")
        for c in sorted(caducadas, key=lambda x: -(x.get("edad_dias") or 0)):
            a(f"| `{c['id']}` | {c.get('grupo')} | {c.get('edad_dias')} | {ttl_corto(c)} | {c.get('fecha_dato')} |")
        a("")
    a("## Por grupo")
    a("")
    a("| grupo | capas | caducadas |")
    a("|---|---|---|")
    for g, n in por_grupo.most_common():
        a(f"| {g} | {n} | {cad_por_grupo.get(g, 0)} |")
    a("")
    a("## Por organismo")
    a("")
    a("| organismo | capas |")
    a("|---|---|")
    for o, n in por_organismo.most_common():
        a(f"| {o} | {n} |")
    a("")
    a("## Por TTL declarado")
    a("")
    a("| TTL | capas |")
    a("|---|---|")
    for t, n in por_ttl.most_common():
        a(f"| {t} | {n} |")
    a("")
    a("## Matriz completa")
    a("")
    a("| capa | grupo | organismo | TTL | fecha del dato | edad (d) | objetos | estado |")
    a("|---|---|---|---|---|---|---|---|")
    for c in sorted(capas, key=lambda x: (x.get("grupo") or "", x.get("id") or "")):
        estado = "CADUCADA" if c.get("caducado") else ("sin TTL" if not c.get("ttl_declarado") else "ok")
        a(f"| `{c.get('id')}` | {c.get('grupo')} | {c.get('organismo')} | {ttl_corto(c)} | "
          f"{c.get('fecha_dato')} | {c.get('edad_dias')} | {c.get('features')} | {estado} |")
    a("")

    texto = "\n".join(lineas)
    if args.stdout:
        print(texto)
    else:
        with open(SALIDA, "w", encoding="utf-8") as f:
            f.write(texto)
        print(f"docs/COBERTURA.md · {total} capas · {len(caducadas)} caducadas · "
              f"{len(sin_ttl)} sin TTL · {len(lineas)} líneas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())