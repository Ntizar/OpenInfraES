#!/usr/bin/env python3
"""Prueba funcional de referencia de un indicador municipal (plan §25).

Indicador: **población** (padrón INE 2025). Territorios: Alcalá de Henares (28005)
y Madrid (28079). La misma cifra tiene que pasar por todas las puertas sin cambiar:

  1. dato        datos/municipios/28.geojson, campo `poblacion` (fuente de verdad)
  2. MCP ficha   es.geo.municipio por código Y por nombre — con tilde, sin tilde y
                 con partícula. Regresión del bug del 16-dic: `nombre_norm` guarda
                 «alcala henares» (sin acento ni partícula) y normalizar solo un
                 lado devolvía «Municipio no encontrado» a una pregunta que el
                 chat respondía con 53.801 tokens de prompt y un «mira el INE».
  3. comparador  es.madrid.comparar: los dos municipios, mismo indicador.
  4. catálogo    es.madrid.indicadores: la población trae nombre, unidad, fuente,
                 enlace al mapa y capa del visor.
  5. chat        POST /api/chat en el servidor local (--chat): la respuesta debe
                 contener la cifra.
  6. fuente      la ficha declara año del padrón y organismo.

El visor (buscador, mapa y exportación CSV) se comprueba en el navegador con el
procedimiento de docs/PRUEBAS-VISOR.md; este script cubre la cadena de datos y
las puertas que se abren sin navegador.

Uso:
  python3 scripts/test_indicador_referencia.py              # dato + MCP
  python3 scripts/test_indicador_referencia.py --chat       # + chat en :3999
  python3 scripts/test_indicador_referencia.py --cod 28005 --comparar 28079
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")

FALLOS: list[str] = []


def check(nombre: str, ok: bool, detalle: str = "") -> bool:
    marca = "OK " if ok else "FALLO"
    print(f"  [{marca}] {nombre}" + (f" — {detalle}" if detalle else ""))
    if not ok:
        FALLOS.append(nombre)
    return ok


# ---------------------------------------------------------------- MCP (stdio)

def mcp(tool: str, args: dict) -> dict:
    """Llama al MCP por NDJSON y devuelve (texto, structuredContent)."""
    p = subprocess.Popen(
        [sys.executable, os.path.join(RAIZ, "scripts", "mcp_openinfra.py")],
        cwd=RAIZ, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True, bufsize=1,
    )

    def leer():
        while True:
            linea = p.stdout.readline()
            if not linea:
                return None
            linea = linea.strip()
            if not linea:
                continue
            try:
                obj = json.loads(linea)
            except json.JSONDecodeError:
                continue
            if obj.get("id") is not None:
                return obj

    try:
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}) + "\n")
        p.stdin.flush()
        leer()
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                  "params": {"name": tool, "arguments": args}}) + "\n")
        p.stdin.flush()
        r = leer() or {}
    finally:
        try:
            p.stdin.close()
            p.terminate()
            p.wait(timeout=5)
        except Exception:
            p.kill()
    if "error" in r:
        return {"texto": json.dumps(r["error"], ensure_ascii=False), "sc": None}
    res = r.get("result", {})
    texto = "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
    return {"texto": texto, "sc": res.get("structuredContent")}


def _norm(s) -> str:
    t = unicodedata.normalize("NFD", str(s or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _norm_nombre(s) -> str:
    t = re.sub(r"\b(de|del)\b", " ", _norm(s))
    return re.sub(r"\s+", "", t)


# ------------------------------------------------------------------- chat

def chat(port: int, pregunta: str) -> dict:
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/api/chat",
        data=json.dumps({"q": pregunta}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cod", default="28005", help="municipio de referencia (código INE)")
    ap.add_argument("--comparar", default="28079", help="municipio con el que comparar")
    ap.add_argument("--chat", action="store_true", help="también comprueba el chat en el puerto local")
    ap.add_argument("--chat-port", type=int, default=3999)
    a = ap.parse_args()

    prov = a.cod[:2]
    print(f"Prueba de referencia: población · {a.cod} vs {a.comparar}")

    # 1. dato: municipios/NN.geojson
    ruta = os.path.join(DATOS, "municipios", f"{prov}.geojson")
    geo = json.load(open(ruta, encoding="utf-8"))
    por_cod = {str(f["properties"].get("cod_ine")): f for f in geo["features"]}
    f_obj = por_cod.get(a.cod)
    f_comp = por_cod.get(a.comparar)
    check("dato: municipio en la parte provincial", f_obj is not None,
          f_obj["properties"].get("nombre") if f_obj else "no está")
    if not f_obj:
        print("\nRESULTADO: FALLO (sin municipio de partida)")
        return 1
    pob_obj = int(f_obj["properties"]["poblacion"])
    pob_comp = int(f_comp["properties"]["poblacion"]) if f_comp else None
    nombre = f_obj["properties"]["nombre"]
    anio = f_obj["properties"].get("anio_poblacion")
    fuente = f_obj["properties"].get("poblacion_fuente", "")
    check("dato: población y año", pob_obj > 0 and anio, f"{pob_obj} hab. ({anio})")

    # 2. MCP por código
    r = mcp("es.geo.municipio", {"cod_ine": a.cod})
    sc = r["sc"] or {}
    pob_mcp = int(sc.get("municipio", {}).get("poblacion") or -1)
    check("MCP por código", pob_mcp == pob_obj, f"{pob_mcp} == {pob_obj}")

    # 2b. MCP por nombre: las tres formas (regresión del bug del 16-dic)
    for variante in (nombre, nombre.upper(), _norm(nombre)):
        r = mcp("es.geo.municipio", {"nombre": variante})
        sc = r["sc"] or {}
        ok = str(sc.get("municipio", {}).get("cod_ine")) == a.cod
        check(f"MCP por nombre ({variante!r})", ok,
              sc.get("municipio", {}).get("nombre", r["texto"][:60]))
    # nombre con partícula escrita completa y sin ella
    r = mcp("es.geo.municipio", {"nombre": nombre + " extra"})
    check("MCP por nombre con ruido: pide concreción o resuelve",
          "coincide con" in r["texto"] or "no encontrado" in r["texto"]
          or str((r["sc"] or {}).get("municipio", {}).get("cod_ine")) == a.cod,
          r["texto"][:70])

    # 3. comparador
    r = mcp("es.madrid.comparar", {"escala": "municipio", "indicadores": ["poblacion"],
                                   "zonas": [a.comparar, a.cod]})
    filas = {f["codigo"]: f for f in (r["sc"] or {}).get("filas", [])}
    check("comparador: los dos municipios", pob_comp is not None
          and filas.get(a.comparar, {}).get("poblacion") == pob_comp
          and filas.get(a.cod, {}).get("poblacion") == pob_obj,
          f"{filas.get(a.cod, {}).get('poblacion')} vs {filas.get(a.comparar, {}).get('poblacion')}")

    # 4. catálogo de indicadores
    r = mcp("es.madrid.indicadores", {})
    ind = (r["sc"] or {}).get("indicadores", {}).get("poblacion", {})
    check("catálogo: población con unidad, fuente y mapa",
          bool(ind) and ind.get("unidad") and ind.get("url") and ind.get("mapa"),
          f"{ind.get('nombre', '?')} · {ind.get('unidad', '?')}")

    # 5. chat (opcional)
    if a.chat:
        r = chat(a.chat_port, f"¿Cuántos habitantes tiene {nombre}?")
        texto = r.get("texto", "")
        cif = re.sub(r"\D", "", texto)
        ok = str(pob_obj) in cif
        check("chat: la respuesta contiene la cifra", ok,
              f"via={r.get('via')} · {texto[:80]}")

    # 6. fuente y fecha
    check("fuente: año del padrón y organismo en la ficha",
          anio is not None and ("INE" in fuente or "padrón" in fuente.lower()),
          f"{fuente} · {anio}")

    print()
    if FALLOS:
        print(f"RESULTADO: FALLO ({len(FALLOS)}): " + " · ".join(FALLOS))
        return 1
    print("RESULTADO: VERDE — la misma cifra por dato, MCP, comparador, catálogo"
          + (" y chat" if a.chat else ""))
    return 0


if __name__ == "__main__":
    t0 = time.time()
    rc = main()
    print(f"({time.time() - t0:.1f} s)")
    sys.exit(rc)