#!/usr/bin/env python3
"""Índice de TODAS las capas del visor y de la información que aporta cada una.

Una tabla por grupo: qué capa es, **qué información aporta** (título + campos con los que se
consulta), cuántos objetos tiene, quién la publica, con qué licencia, de cuándo es el dato y en qué
URL. Se genera desde `datos/capas.json`, `datos/esquema.json` y `datos/fuentes.json`; no se escribe
a mano, porque a mano miente en la siguiente capa que se añada.

Las capas WMS (imagen servida por otro) y los intermedios del pipeline van en secciones aparte,
porque no son capas de datos: se pintan o alimentan a otras, pero no se cuentan como objetos.

Uso:
    python3 scripts/indice_datos.py            # escribe docs/INDICE-DATOS.md
    python3 scripts/indice_datos.py --probar   # solo cuenta
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import date

import cifras

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(RAIZ, "docs", "INDICE-DATOS.md")
README = os.path.join(RAIZ, "README.md")


def carga(nombre: str) -> dict:
    with open(os.path.join(DATOS, nombre), encoding="utf-8") as f:
        return json.load(f)


def objetos(n) -> str:
    if n is None or not isinstance(n, (int, float)):
        return "—"
    return f"{int(n):,}".replace(",", ".")


def limpia(t) -> str:
    """Texto de una celda: sin saltos, sin barras que rompan la tabla."""
    s = "" if t is None else str(t).strip()
    s = s.replace("|", "\\|").replace("\n", " ")
    return s or "—"


def slug(s: str) -> str:
    """Ancla de GitHub: minúsculas, sin puntuación, espacios a guiones; conserva tildes."""
    s = s.lower()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    return re.sub(r"\s+", "-", s.strip())


def enlace(url: str) -> str:
    u = (url or "").strip()
    if not u:
        return "—"
    if len(u) > 64:
        u = u[:61] + "…"
    return f"[{u}]({url.strip()})"


def _bloque_capas(html: str) -> list[str]:
    """Objetos de primer nivel del array `const CAPAS`; no confunde campos con capas."""
    ini = html.index("const CAPAS = [")
    fin = html.index("\n];", ini)
    arr = html[ini + len("const CAPAS = ["):fin]
    objs, prof, comienzo = [], 0, None
    for i, ch in enumerate(arr):
        if ch == "{":
            if prof == 0:
                comienzo = i
            prof += 1
        elif ch == "}":
            prof -= 1
            if prof == 0 and comienzo is not None:
                objs.append(arr[comienzo:i + 1])
    return objs


def _campo(bloque: str, nombre: str):
    m = re.search(r"\b" + nombre + r"\s*:\s*(\"(?:[^\"\\]|\\.)*\"|[\w.\-]+)", bloque)
    if not m:
        return None
    v = m.group(1)
    return v[1:-1] if v.startswith('"') else v


def _visor() -> list[dict]:
    html = open(os.path.join(RAIZ, "index.html"), encoding="utf-8").read()
    out = []
    for b in _bloque_capas(html):
        cid = _campo(b, "id")
        if cid:
            out.append({
                "id": cid,
                "grupo": _campo(b, "grupo") or "Otros",
                "etiqueta": _campo(b, "label") or cid,
                "tipo": _campo(b, "tipo") or "—",
            })
    return out


def _recibo(cid: str) -> dict:
    ruta = os.path.join(DATOS, f"{cid}_recibo.json")
    if not os.path.exists(ruta):
        return {}
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _aporta(c: dict, e: dict | None, f: dict) -> str:
    """Título + los campos que de verdad se consultan. Si la ficha trae una nota útil, manda."""
    titulo = f.get("titulo") or c.get("etiqueta") or c["id"]
    nota = (f.get("nota") or "").strip()
    if nota and "Colección" not in nota and len(nota) >= 40:
        return f"**{titulo}.** {nota}"

    # Los nombres de campo del MITECO llegan abreviados o truncados (`Agl aglomi`,
    # `Exposedpeo`, `Desc lito`). Solo se enseñan los que se leen en castellano; el resto se
    # queda fuera antes que llenar la ficha de ruido.
    trad = {
        "nom_masa": "Masa de agua",
        "dh_nom": "Demarcación hidrográfica",
        "estcu_nom": "Estado cuantitativo",
        "estqu_nom": "Estado químico",
        "anio_valcu": "Año de validación cuantitativa",
        "anio_valqu": "Año de validación química",
        "nivel_confcu": "Nivel de confianza cuantitativo",
        "nivel_confqu": "Nivel de confianza químico",
        "riesgo_cu": "Riesgo cuantitativo",
        "riesgo_qu": "Riesgo químico",
        "cr_f9d": "Clase de riesgo",
        "ambito": "Ámbito",
        "codine": "Código INE",
        "ccaa": "Comunidad autónoma",
        "lito": "Litología",
        "desc_lito": "Descripción litológica",
        "nom_rnf": "Reserva natural fluvial",
        "nom_ccaa": "Comunidad autónoma",
        "sit_admin": "Situación administrativa",
        "fecha_decl": "Fecha de declaración",
        "nombrecent": "Nombre de la central",
        "sbruto_m": "Salto bruto (m)",
        "potencia_t": "Potencia (t)",
        "tipocent": "Tipo de central",
        "x30_ed50": "Coordenada X (ED50)",
        "y30_ed50": "Coordenada Y (ED50)",
        "sup_km2": "Superficie (km²)",
        "num_mspf": "Número de masas",
        "asoc_eco": "Asociación ecológica",
    }
    bueno = re.compile(
        r"(?i)^(nombre|demarcaci|masa|estaci|provincia|municipio|río|rio|longitud|"
        r"superficie|volumen|severidad|estado|zona|tramo|comunidad|observaciones|"
        r"naturalidad|corriente|categoría|valoración|promedio|unidades|latitud|tipo de|"
        r"litología|descripción|potencia|altura|caudal|población|año|nivel|riesgo|presión|"
        r"temperatura|velocidad|intensidad|emisión|concentración|profundidad|capacidad|número)")

    labels = []
    for raw, meta in ((e or {}).get("campos") or {}).items():
        if raw in ("id", "fid", "gid", "objectid", "geometry"):
            continue
        if re.match(r"^(cod|num|id)_", raw) or re.search(r"_(cod|id)$", raw):
            continue
        lab = trad.get(raw)
        if not lab:
            lab = (meta or {}).get("etiqueta") or ""
            if not lab or "_" in lab or not bueno.match(lab):
                continue
        if lab not in labels:
            labels.append(lab)
    if labels:
        return f"**{titulo}.** {', '.join(labels[:6])}."
    return f"**{titulo}.**"


def _reescribe_readme(tabla: str) -> None:
    """Sustituye lo que hay entre los marcadores INDICE:INICIO y INDICE:FIN del README."""
    try:
        txt = open(README, encoding="utf-8").read()
    except OSError:
        return
    nuevo = re.sub(
        r"<!-- INDICE:INICIO.*?-->.*?<!-- INDICE:FIN -->",
        "<!-- INDICE:INICIO (lo reescribe scripts/indice_datos.py) -->\n"
        + tabla.replace("\\", "\\\\")
        + "\n<!-- INDICE:FIN -->",
        txt, flags=re.S)
    if nuevo != txt:
        open(README, "w", encoding="utf-8").write(nuevo)


def main() -> int:
    probar = "--probar" in sys.argv
    capas = {c["id"]: c for c in carga("capas.json")["capas"]}
    fuentes = carga("fuentes.json").get("capas") or {}
    esquema = {e["id"]: e for e in (carga("esquema.json").get("capas") or [])}
    visor = _visor()
    wms = [v for v in visor if v.get("tipo") == "wms"]

    filas = []
    for cid, c in capas.items():
        f = fuentes.get(cid) or {}
        r = _recibo(cid)
        filas.append({
            "id": cid,
            "grupo": c.get("grupo") or "Otros",
            "tipo": c.get("tipo") or "—",
            "aporta": _aporta(c, esquema.get(cid), f),
            "objetos": f.get("features") if f.get("features") is not None
                       else (c.get("features") if c.get("features") is not None else r.get("features")),
            "editor": f.get("editor") or f.get("fuente") or c.get("organismo") or r.get("organismo"),
            "licencia": f.get("licencia") or r.get("licencia"),
            "fecha": f.get("fecha_dato") or f.get("actualizado"),
            "descargado": f.get("descargado") or r.get("fecha"),
            "url": f.get("url") or r.get("url"),
            "metodo": f.get("metodo") or f.get("origen_detalle") or r.get("metodo"),
        })
    sin_ficha = [cid for cid in capas if cid not in fuentes]

    grupos: dict[str, list[dict]] = {}
    for f in filas:
        grupos.setdefault(f["grupo"], []).append(f)
    for g in grupos.values():
        g.sort(key=lambda x: x["aporta"].lower())

    # El total de objetos lo manda `cifras.py`: cuenta cada fichero una vez por grupo. Hay capas
    # que son dos vistas del mismo GeoJSON (l400/l220, gasgen/resto) y sumarlas por fila inflaría
    # la red; por eso las filas con «—» comparten fichero.
    med = cifras.medidas()
    totales = {g: (n, o) for g, n, o in med["detalle"]}
    total_obj = sum(o for _, _, o in med["detalle"])

    if probar:
        print(f"capas de datos: {len(filas)} · WMS: {len(wms)} · sin ficha: {len(sin_ficha)} "
              f"· objetos: {total_obj:,}")
        print("grupos:", ", ".join(f"{g} ({n})" for g, (n, _) in
                                   sorted(totales.items(), key=lambda kv: -kv[1][0])))
        return 0

    out = [
        "# Índice de capas de OpenInfraES",
        "",
        "<!-- GENERADO por scripts/indice_datos.py — no editar a mano. -->",
        "",
        f"**{len(filas)} capas de datos · {objetos(total_obj)} objetos · {len(grupos)} grupos · "
        f"{len(wms)} capas WMS · actualizado el {date.today().isoformat()}.**",
        "",
        "Cada fila dice **qué información aporta la capa** (título y campos con los que se "
        "consulta), cuántos objetos tiene, **quién publica el dato**, con qué licencia, de cuándo "
        "es el dato y la URL exacta de la fuente. Las capas WMS y los intermedios del pipeline "
        "van en secciones aparte: no son capas de datos.",
        "",
        "El total de objetos cuenta cada fichero una vez por grupo. Hay capas que son dos vistas "
        "del mismo GeoJSON (`l400`/`l220`, `gasgen`/`resto`): en esas filas aparece «—» y la suma "
        "de filas puede ser menor que el total.",
        "",
        "| Grupo | Capas | Objetos |",
        "|---|---:|---:|",
    ]
    for g, v in sorted(grupos.items(), key=lambda kv: -totales.get(kv[0], (0, 0))[0]):
        n, s = totales.get(g, (len(v), 0))
        out.append(f"| [{g}](#{slug(g)}) | {n} | {objetos(s)} |")
    out.append(f"| **Total** | **{len(filas)}** | **{objetos(total_obj)}** |")
    out.append("")

    for g, v in sorted(grupos.items(), key=lambda kv: -len(kv[1])):
        out.append(f"## {g}")
        out.append("")
        out.append("| Capa | Aporta | Objetos | Editor | Licencia | Fecha dato | Descargado | URL | Método |")
        out.append("|---|---|---:|---|---|---|---|---|---|")
        for f in v:
            out.append(
                f"| `{f['id']}` | {limpia(f['aporta'])} | {objetos(f['objetos'])} "
                f"| {limpia(f['editor'])} | {limpia(f['licencia'])} "
                f"| {limpia(f['fecha'])} | {limpia(f['descargado'])} "
                f"| {enlace(f['url'])} | {limpia(f['metodo'])} |")
        out.append("")

    if wms:
        out += [
            "## Capas WMS (imagen servida por otro)",
            "",
            "Se pintan sobre el mapa, pero no son capas de datos: no tienen objetos ni se pueden "
            "contar. Se listan para que el índice esté completo.",
            "",
            "| Capa | Aporta | Editor | Licencia |",
            "|---|---|---|---|",
        ]
        for w in wms:
            m = re.search(r"\(([^)]+)\)\s*$", w["etiqueta"])
            editor = m.group(1) if m else "—"
            out.append(f"| `{w['id']}` | **{limpia(w['etiqueta'])}.** Imagen WMS. "
                       f"| {limpia(editor)} | — |")
        out.append("")

    intermedios = [(cid, f) for cid, f in fuentes.items() if cid not in capas]
    if intermedios:
        out += [
            "## Intermedios y agregados (no se sirven como capa)",
            "",
            "Alimentan a otras capas o son agregados de análisis. No están en el visor y no se "
            "cuentan en el total.",
            "",
            "| Capa | Aporta | Objetos | Editor | Licencia | URL |",
            "|---|---|---:|---|---|---|",
        ]
        for cid, f in sorted(intermedios, key=lambda kv: (kv[1].get("titulo") or kv[0]).lower()):
            out.append(
                f"| `{cid}` | {limpia(f.get('titulo') or f.get('nota') or cid)} "
                f"| {objetos(f.get('features'))} | {limpia(f.get('editor') or f.get('fuente'))} "
                f"| {limpia(f.get('licencia'))} | {enlace(f.get('url'))} |")
        out.append("")

    if sin_ficha:
        teselas = [cid for cid in sin_ficha if (capas.get(cid) or {}).get("tipo") == "tm"]
        out += [
            "## Capas sin ficha de procedencia",
            "",
            f"**{len(sin_ficha)} entradas** ({len(sin_ficha) - len(teselas)} capas de datos y "
            f"{len(teselas)} teselas del NAP) no tienen ficha en `datos/fuentes.json`. Cuando "
            "existe recibo, la fila muestra editor, licencia y fecha de descarga; cuando no, «—». "
            "Es deuda declarada, no un dato inventado.",
            "",
            "| Capa | Grupo | Etiqueta |",
            "|---|---|---|",
        ]
        for cid in sorted(sin_ficha, key=lambda x: (capas[x].get("grupo") or "", x)):
            c = capas[cid]
            out.append(f"| `{cid}` | {limpia(c.get('grupo'))} | {limpia(c.get('etiqueta'))} |")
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
        "| Paradas del NAP en el mapa | 207.881 en PMTiles | `transporte-mapa.js` |",
        "",
    ]

    # La tabla resumen del README también se genera: solo capas de datos, sin WMS ni intermedios.
    resumen = ["| Grupo | Capas | Objetos |", "|---|---:|---:|"]
    for g, v in sorted(grupos.items(), key=lambda kv: -totales.get(kv[0], (0, 0))[0]):
        n, s = totales.get(g, (len(v), 0))
        titulo = "Referencias territoriales" if g == "Cantabria" else g
        resumen.append(f"| **{titulo}** | {n} | {objetos(s)} |")
    resumen.append(f"| **Total** | **{len(filas)}** | **{objetos(total_obj)}** |")
    _reescribe_readme("\n".join(resumen))

    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    open(SALIDA, "w", encoding="utf-8").write("\n".join(out))
    print(f"escrito {os.path.relpath(SALIDA, RAIZ)}: {len(filas)} capas, "
          f"{objetos(total_obj)} objetos, {len(grupos)} grupos, {len(wms)} WMS, "
          f"{len(sin_ficha)} sin ficha")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
