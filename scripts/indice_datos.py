#!/usr/bin/env python3
"""Índice de TODOS los datos del proyecto y de dónde viene cada uno → docs/DATOS.md.

Una tabla por grupo: capa, qué es, cuántos objetos, quién lo publica, con qué licencia, de cuándo
es el dato, de cuándo es la descarga y en qué URL. Se genera, no se escribe a mano: si se edita a
mano, miente en la siguiente capa que se añada.

Uso:
    python3 scripts/indice_datos.py            # escribe docs/DATOS.md
    python3 scripts/indice_datos.py --probar   # solo cuenta
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DATOS = os.path.join(RAIZ, "datos")
# Ojo: docs/DATOS.md es el mapa del almacén y está escrito a mano. El índice generado vive
# aparte para no pisarlo.
SALIDA = os.path.join(RAIZ, "docs", "INDICE-DATOS.md")

# Cómo se llama la fuente la primera vez... se deja al dato: no hay lista paralela de grupos.


def carga(nombre: str) -> dict:
    with open(os.path.join(DATOS, nombre), encoding="utf-8") as f:
        return json.load(f)


def objetos(n) -> str:
    if n is None:
        return "—"
    if not isinstance(n, (int, float)):
        return "—"
    return f"{int(n):,}".replace(",", ".")


def limpia(t) -> str:
    """Texto de una celda: sin saltos, sin barras que rompan la tabla."""
    s = "" if t is None else str(t).strip()
    s = s.replace("|", "\\|").replace("\n", " ")
    return s or "—"


def slug(s: str) -> str:
    """Ancla de GitHub: minúsculas, sin tildes ni puntuación, espacios a guiones. Sin esto, un
    grupo con paréntesis o «·» genera un enlace roto."""
    import re
    import unicodedata
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9 \-]", "", s).strip().replace(" ", "-")


def enlace(url: str) -> str:
    u = (url or "").strip()
    if not u:
        return "—"
    if len(u) > 64:
        u = u[:61] + "…"
    return f"[{u}]({url.strip()})"


README = os.path.join(RAIZ, "README.md")


def _reescribe_readme(tabla: str) -> None:
    """Sustituye lo que hay entre los marcadores INDICE:INICIO y INDICE:FIN del README."""
    import re
    try:
        with open(README, encoding="utf-8") as f:
            txt = f.read()
    except OSError:
        return
    nuevo = re.sub(r"<!-- INDICE:INICIO.*?-->.*?<!-- INDICE:FIN -->",
                   "<!-- INDICE:INICIO (lo reescribe scripts/indice_datos.py) -->\n"
                   + tabla.replace("\\", "\\\\")
                   + "\n<!-- INDICE:FIN -->",
                   txt, flags=re.S)
    if nuevo != txt:
        with open(README, "w", encoding="utf-8") as f:
            f.write(nuevo)


def main() -> int:
    capas = {c["id"]: c for c in carga("capas.json")["capas"]}
    fuentes = carga("fuentes.json").get("capas") or {}
    probar = "--probar" in sys.argv

    filas = []
    for cid, f in fuentes.items():
        c = capas.get(cid) or {}
        filas.append({
            "id": cid,
            "titulo": f.get("titulo") or c.get("etiqueta") or cid,
            # Las que tienen recibo pero no son capa del visor son agregados e intermedios del
            # pipeline: se listan aparte en vez de caer en un cajón «sin grupo».
            "grupo": (c.get("grupo") if c else "Intermedios y agregados"),
            "tipo": c.get("tipo") or "—",
            "objetos": f.get("features") if f.get("features") is not None else c.get("features"),
            "editor": f.get("editor") or f.get("fuente"),
            "licencia": f.get("licencia"),
            "actualizado": f.get("actualizado"),
            "descargado": f.get("descargado"),
            "url": f.get("url"),
            "metodo": f.get("metodo") or f.get("origen_detalle"),
        })
    sin_ficha = [cid for cid in capas if cid not in fuentes]

    grupos: dict[str, list[dict]] = {}
    for f in filas:
        grupos.setdefault(f["grupo"], []).append(f)
    for g in grupos.values():
        g.sort(key=lambda x: x["titulo"].lower())

    total_obj = sum(f["objetos"] for f in filas if isinstance(f["objetos"], (int, float)))

    if probar:
        print(f"capas con ficha: {len(filas)} · sin ficha: {len(sin_ficha)} · objetos: {total_obj:,}")
        print("grupos:", ", ".join(f"{g} ({len(v)})" for g, v in sorted(grupos.items())))
        return 0

    out = [
        "# Índice de datos de OpenInfraES",
        "",
        "<!-- GENERADO por scripts/indice_datos.py — no editar a mano. -->",
        "",
        f"**{len(filas)} capas con ficha de procedencia · {objetos(total_obj)} objetos · "
        f"actualizado el {date.today().isoformat()}.**",
        "",
        "Cada fila dice qué es la capa, cuántos objetos tiene, **quién publica el dato**, con qué "
        "licencia, de cuándo es el dato y de cuándo la descarga, y la URL exacta de la fuente. "
        "La columna «método» es cómo se obtiene: WFS, CSV, GTFS, API o fichero.",
        "",
        "| Grupo | Capas | Objetos |",
        "|---|---:|---:|",
    ]
    for g, v in sorted(grupos.items(), key=lambda kv: -len(kv[1])):
        s = sum(f["objetos"] for f in v if isinstance(f["objetos"], (int, float)))
        out.append(f"| [{g}](#{slug(g)}) | {len(v)} | {objetos(s)} |")
    out.append(f"| **Total** | **{len(filas)}** | **{objetos(total_obj)}** |")
    out.append("")

    for g, v in sorted(grupos.items(), key=lambda kv: -len(kv[1])):
        out.append(f"## {g}")
        out.append("")
        out.append("| Capa | Qué es | Objetos | Editor | Licencia | Dato | Descarga | URL | Método |")
        out.append("|---|---|---:|---|---|---|---|---|---|")
        for f in v:
            out.append(
                f"| `{f['id']}` | {limpia(f['titulo'])} | {objetos(f['objetos'])} "
                f"| {limpia(f['editor'])} | {limpia(f['licencia'])} "
                f"| {limpia(f['actualizado'])} | {limpia(f['descargado'])} "
                f"| {enlace(f['url'])} | {limpia(f['metodo'])} |")
        out.append("")

    if sin_ficha:
        out += [
            "## Capas sin ficha de procedencia",
            "",
            "Están en el catálogo pero su origen no está declarado en `datos/fuentes.json`. Es deuda: "
            "una capa sin fuente no se puede auditar.",
            "",
            "| Capa | Etiqueta | Grupo | Tipo |",
            "|---|---|---|---|",
        ]
        for cid in sorted(sin_ficha):
            c = capas[cid]
            out.append(f"| `{cid}` | {limpia(c.get('etiqueta'))} | {limpia(c.get('grupo'))} "
                       f"| {limpia(c.get('tipo'))} |")
        out.append("")

    out += [
        "## Datos de transporte que no son capas",
        "",
        "Los horarios no se sirven por fichero suelto sino a través de las herramientas del MCP "
        "(`es.transporte.cerca`), porque hay que calcular «la próxima salida» en el momento.",
        "",
        "| Qué | Volumen | De dónde |",
        "|---|---:|---|",
        "| Redes GTFS del NAP | 168 en el release `gtfs-completo` | "
        "https://nap.transportes.gob.es/ |",
        "| Índices de paradas y líneas | 165 redes | `tp/indices.tar.gz` del repo |",
        "| `stop_times` por red | bajo demanda, tope 25 MB | release `red_<cid>.tar.gz` |",
        "| Frecuencias de Metro de Madrid | 230 estaciones | CRTM · "
        "`scripts/horarios_frecuencia.py` |",
        "| Paradas del NAP en el mapa | 207.943 en PMTiles | `transporte-mapa.js` |",
        "",
    ]

    # La tabla resumen del README también se genera: entre marcadores, para que no vuelva a
    # quedarse con los números de hace tres capas.
    resumen = ["| Grupo | Capas | Objetos |", "|---|---:|---:|"]
    for g, v in sorted(grupos.items(), key=lambda kv: -len(kv[1])):
        s = sum(f["objetos"] for f in v if isinstance(f["objetos"], (int, float)))
        resumen.append(f"| **{g}** | {len(v)} | {objetos(s)} |")
    resumen.append(f"| **Total** | **{len(filas)}** | **{objetos(total_obj)}** |")
    _reescribe_readme("\n".join(resumen))

    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with open(SALIDA, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"escrito {os.path.relpath(SALIDA, RAIZ)}: {len(filas)} capas, "
          f"{objetos(total_obj)} objetos, {len(grupos)} grupos, {len(sin_ficha)} sin ficha")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
