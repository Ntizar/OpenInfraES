#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""comovaespana.py — cliente del MCP público de ¿Cómo va España? (comovaespana.es/mcp).

OpenInfraES no copia sus 54 herramientas: los esquemas pesan 119 KB (≈30.000 tokens en cada
turno del modelo). Las federamos con dos puertas del MCP de OpenInfraES —`es.espana.catalogo`
y `es.espana.consultar`— que hablan con el servidor de ¿Cómo va España? a través de este módulo.

El servidor remoto es Streamable HTTP sin sesión y sin clave: se le manda JSON-RPC 2.0 por POST
y contesta un evento SSE (`text/event-stream`) o JSON. Se aceptan las dos formas. La lista de
herramientas se cachea 6 horas en memoria y en un fichero del directorio temporal: no se pide
`tools/list` en cada consulta.

Uso desde la línea de órdenes:

    python scripts/comovaespana.py --buscar paro
    python scripts/comovaespana.py --llamar consultar_indicador '{"indicador":"tasa de paro"}'
    python scripts/comovaespana.py --probar
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

URL = os.environ.get("COMOVA_MCP_URL", "https://comovaespana.es/mcp").strip()
AGENTE = "OpenInfraES/1.9 (+https://github.com/Ntizar/OpenInfraES)"
TIEMPO_MAX = 30.0
TTL_HERRAMIENTAS = 6 * 3600
_CACHE = Path(tempfile.gettempdir()) / "openinfraes-comovaespana-herramientas.json"
_MEMORIA: dict = {"instante": 0.0, "herramientas": None, "origen": None}
_ID = iter(range(1, 1_000_000_000))


class Fallo(Exception):
    """El MCP de ¿Cómo va España? no contesta, o contesta un error."""


# --------------------------------------------------------------------------
# Transporte (Streamable HTTP sin sesión: SSE o JSON)
# --------------------------------------------------------------------------

def _post(cuerpo: dict, timeout: float = TIEMPO_MAX) -> tuple[str, bytes]:
    datos = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
    peticion = urllib.request.Request(URL, data=datos, method="POST", headers={
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": AGENTE,
    })
    try:
        with urllib.request.urlopen(peticion, timeout=timeout) as respuesta:
            return respuesta.headers.get("Content-Type") or "", respuesta.read()
    except urllib.error.HTTPError as exc:
        detalle = exc.read()[:400].decode("utf-8", "replace")
        if exc.code == 429:
            raise Fallo("límite de comovaespana.es agotado (450 unidades por minuto): "
                        "prueba en un minuto") from exc
        raise Fallo(f"HTTP {exc.code} de {URL}: {detalle}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise Fallo(f"sin respuesta de {URL}: {getattr(exc, 'reason', exc)}") from exc


def _cuerpo_json(tipo: str, crudo: bytes) -> dict:
    texto = crudo.decode("utf-8", "replace").strip()
    if not texto:
        raise Fallo("respuesta vacía")
    if "text/event-stream" in (tipo or "").lower():
        objeto = None
        for linea in texto.splitlines():
            if not linea.startswith("data:"):
                continue
            datos = linea[5:].strip()
            if not datos:
                continue
            try:
                objeto = json.loads(datos)
            except json.JSONDecodeError as exc:
                raise Fallo(f"evento SSE ilegible: {datos[:120]}") from exc
        if objeto is None:
            raise Fallo("stream SSE sin eventos")
        return objeto
    try:
        return json.loads(texto)
    except json.JSONDecodeError as exc:
        raise Fallo(f"respuesta no JSON: {texto[:120]}") from exc


def rpc(metodo: str, params: dict | None = None, timeout: float = TIEMPO_MAX) -> dict:
    cuerpo = {"jsonrpc": "2.0", "id": next(_ID), "method": metodo}
    if params is not None:
        cuerpo["params"] = params
    obj = _cuerpo_json(*_post(cuerpo, timeout))
    if "error" in obj:
        err = obj["error"]
        raise Fallo(f"{metodo}: {err.get('message', err) if isinstance(err, dict) else err}")
    return obj.get("result") or {}


# --------------------------------------------------------------------------
# Catálogo de herramientas (cache 6 h)
# --------------------------------------------------------------------------

def _leer_cache(aceptar_caducada: bool = False):
    try:
        obj = json.loads(_CACHE.read_text(encoding="utf-8"))
        lista = obj.get("herramientas") or []
        if not lista:
            return None
        if aceptar_caducada or time.time() - float(obj.get("instante") or 0) < TTL_HERRAMIENTAS:
            return lista
    except (OSError, ValueError, TypeError):
        return None
    return None


def _escribir_cache(lista: list) -> None:
    try:
        tmp = _CACHE.with_name(_CACHE.name + f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps({"instante": time.time(), "herramientas": lista},
                                  ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, _CACHE)
    except OSError:
        pass


def herramientas(refrescar: bool = False) -> list:
    """Las 54 herramientas de ¿Cómo va España?. Si la red falla, vale la copia de disco."""
    if not refrescar and _MEMORIA["herramientas"] and \
            time.time() - _MEMORIA["instante"] < TTL_HERRAMIENTAS:
        return _MEMORIA["herramientas"]
    if not refrescar:
        de_disco = _leer_cache()
        if de_disco:
            _MEMORIA.update(instante=time.time(), herramientas=de_disco, origen="disco")
            return de_disco
    try:
        lista = rpc("tools/list", {}).get("tools") or []
        if not lista:
            raise Fallo("tools/list vino vacío")
    except Fallo:
        if not refrescar:
            de_disco = _leer_cache(aceptar_caducada=True)
            if de_disco:
                _MEMORIA.update(instante=0.0, herramientas=de_disco, origen="respaldo")
                return de_disco
        raise
    _MEMORIA.update(instante=time.time(), herramientas=lista, origen="red")
    _escribir_cache(lista)
    return lista


def llamar(nombre: str, argumentos: dict | None = None, timeout: float = TIEMPO_MAX) -> dict:
    """Ejecuta una herramienta remota. Devuelve su texto, el JSON (si lo es) y si falló."""
    r = rpc("tools/call", {"name": nombre, "arguments": argumentos or {}}, timeout=timeout)
    textos = [c.get("text", "") for c in (r.get("content") or []) if isinstance(c, dict)]
    texto = "\n".join(t for t in textos if t)
    datos = None
    try:
        datos = json.loads(texto)
    except (ValueError, TypeError):
        datos = None
    return {"texto": texto, "datos": datos, "isError": bool(r.get("isError")),
            "structured": r.get("structuredContent")}


# --------------------------------------------------------------------------
# Búsqueda entre las herramientas (para es.espana.catalogo)
# --------------------------------------------------------------------------

_STOP = {"de", "la", "el", "los", "las", "que", "y", "en", "un", "una", "por", "para", "con",
         "del", "al", "se", "lo", "su", "sus", "como", "mas", "es", "son", "o", "a", "e",
         "si", "mi", "tu", "me", "te", "le", "les", "nos", "hay", "cuando", "donde", "cuanto",
         "cuanta", "cual", "cuales", "sobre", "entre", "hasta", "desde", "este", "esta", "ese",
         "esa", "eso", "tan", "muy", "ya", "no", "ni", "pero", "porque", "tambien"}

# Grupos de la guía de ¿Cómo va España? (comovaespana.es/mcp/), para el catálogo sin consulta.
GRUPOS = [
    ("Indicadores y territorios",
     ("resumen_de_espana", "buscar_indicadores", "consultar_indicador", "consultar_territorio",
      "informe_de_lugar", "comparar_territorios", "proximas_publicaciones", "ultimos_datos",
      "informes_de_organismos", "previsiones_economicas")),
    ("Comprobar un texto", ("comprobar_cifras",)),
    ("Presidentes del Gobierno", ("comparar_presidentes", "balance_presidente")),
    ("Gobierno, Congreso y elecciones",
     ("gobierno", "seguimiento_del_gobierno", "congreso_de_los_diputados", "buscar_votaciones",
      "parlamento_europeo", "resultados_elecciones", "simular_escanos", "encuestas_electorales",
      "barometro_cis")),
    ("Leyes y Presupuestos",
     ("buscar_leyes", "consultar_ley", "iniciativas_legislativas", "presupuestos_del_estado")),
    ("Actualidad y dinero público",
     ("estudios_consumo", "fuentes_lgtbi", "titulares_de_prensa", "medios_de_comunicacion",
      "contratos_y_subvenciones", "datos_a_fondo", "cruzar_datos", "historias", "calculadoras",
      "donde_vivir", "desde_que_naciste", "juego_mas_o_menos", "juegos_del_dia",
      "calcular_tu_inflacion", "parametros_oficiales")),
    ("En directo: INE, Eurostat, Banco de España y AEMPS",
     ("buscar_catalogo", "ver_dimensiones", "consultar_ine", "consultar_eurostat",
      "consultar_bde", "buscar_datasets", "en_directo", "problemas_de_suministro")),
    ("Para entender y citar",
     ("actividades_de_clase", "glosario", "sobre_los_datos", "search", "fetch")),
]

# Palabras de la calle que no están en el nombre de ninguna herramienta. Sin esto, «paro» o
# «IPC» solo encuentran descripciones largas y la herramienta buena queda enterrada.
_PISTAS = {
    ("cuando sale", "cuando se publica", "cuando se publican", "proximo dato", "proximos datos",
     "calendario", "que se publica", "cuando publican"):
        ("proximas_publicaciones",),
    ("paro", "desempleo", "empleo", "trabajo", "afiliacion", "afiliados", "cotizantes",
     "salario", "salarios", "sueldo", "sueldos", "contrato", "contratos laborales"):
        ("consultar_indicador", "consultar_territorio", "comparar_territorios",
         "buscar_indicadores", "resumen_de_espana"),
    ("pib", "economia", "crecimiento", "recesion", "productividad"):
        ("consultar_indicador", "resumen_de_espana", "previsiones_economicas", "buscar_indicadores"),
    ("ipc", "inflacion", "precios", "carestia", "cesta de la compra"):
        ("consultar_indicador", "resumen_de_espana", "calcular_tu_inflacion",
         "proximas_publicaciones", "buscar_indicadores"),
    ("vivienda", "alquiler", "alquileres", "hipoteca", "hipotecas", "piso", "casa", "euribor",
     "precio del metro", "compraventa"):
        ("consultar_indicador", "consultar_territorio", "comparar_territorios",
         "buscar_indicadores", "datos_a_fondo", "calculadoras"),
    ("deuda", "deficit", "cuentas publicas", "cuentas del estado"):
        ("consultar_indicador", "resumen_de_espana", "comparar_presidentes",
         "presupuestos_del_estado", "buscar_indicadores"),
    ("poblacion", "habitantes", "padron", "empadronados", "demografia", "nacimientos",
     "esperanza de vida"):
        ("consultar_indicador", "consultar_territorio", "comparar_territorios",
         "informe_de_lugar", "datos_a_fondo"),
    ("pobreza", "desigualdad", "renta", "poder adquisitivo", "salario medio", "arope"):
        ("consultar_indicador", "consultar_territorio", "buscar_indicadores", "datos_a_fondo"),
    ("pension", "pensiones", "jubilacion", "jubilados"):
        ("consultar_indicador", "presupuestos_del_estado", "parametros_oficiales",
         "resumen_de_espana"),
    ("elecciones", "votos", "votaciones", "escanos", "urnas", "generales"):
        ("resultados_elecciones", "encuestas_electorales", "simular_escanos",
         "congreso_de_los_diputados", "buscar_votaciones"),
    ("ley", "leyes", "norma", "normas", "boe", "decreto", "reglamento"):
        ("buscar_leyes", "consultar_ley", "iniciativas_legislativas", "en_directo"),
    ("presupuesto", "presupuestos", "pge", "gasto publico", "partidas"):
        ("presupuestos_del_estado", "consultar_indicador"),
    ("gobierno", "ministros", "ministro", "presidente", "moncloa"):
        ("gobierno", "seguimiento_del_gobierno", "balance_presidente", "comparar_presidentes"),
    ("encuesta", "encuestas", "cis", "barometro", "intencion de voto"):
        ("encuestas_electorales", "barometro_cis"),
    ("contratos", "subvenciones", "adjudicaciones", "licitaciones"):
        ("contratos_y_subvenciones",),
    ("prensa", "noticias", "titulares", "medios"):
        ("titulares_de_prensa", "medios_de_comunicacion"),
    ("medicamento", "medicamentos", "aemps", "desabastecimiento"):
        ("problemas_de_suministro",),
    ("luz", "electricidad", "precio de la luz", "pvpc", "energia"):
        ("en_directo", "datos_a_fondo", "consultar_indicador"),
    ("impuestos", "irpf", "sueldo neto", "nomina", "nomina neta", "iprem", "salario minimo",
     "smi"):
        ("calculadoras", "parametros_oficiales"),
    ("embalses", "agua embalsada", "sequia"):
        ("datos_a_fondo",),
    ("turismo", "turistas", "pernoctaciones"):
        ("consultar_indicador", "buscar_indicadores"),
    ("municipio", "pueblo", "provincia", "comunidad"):
        ("consultar_territorio", "informe_de_lugar", "comparar_territorios"),
    ("ine", "eurostat", "banco de espana", "bde", "series", "tablas"):
        ("buscar_catalogo", "consultar_ine", "consultar_eurostat", "consultar_bde",
         "ver_dimensiones", "buscar_datasets"),
}


def normaliza(texto: str) -> str:
    """Minúsculas y sin acentos: «Cuándo» y «cuando» son la misma palabra."""
    plano = unicodedata.normalize("NFD", (texto or "").lower())
    return "".join(c for c in plano if unicodedata.category(c) != "Mn")


def tokens(texto: str) -> list:
    return [t for t in re.findall(r"[a-z0-9]{2,}", normaliza(texto)) if t not in _STOP]


def _puntos(consulta: str, h: dict) -> float:
    q = tokens(consulta)
    if not q:
        return 0.0
    nombre = normaliza(h.get("name") or "").replace("_", " ")
    titulo = normaliza(h.get("title") or "")
    desc = normaliza(h.get("description") or "")
    en_nombre = set(nombre.split())
    en_titulo = set(re.findall(r"[a-z0-9]+", titulo))
    p = 0.0
    for t in set(q):
        if t in en_nombre:
            p += 6
        if t in en_titulo:
            p += 4
        p += min(desc.count(t), 3)
        p += min(titulo.count(t), 2)
    frase = " ".join(q)
    if len(frase) > 3 and frase in f"{nombre} {titulo} {desc}":
        p += 6
    for a, b in zip(q, q[1:]):
        if f"{a} {b}" in f"{titulo} {desc} {nombre}":
            p += 3
    return p


def _pistas(consulta: str) -> dict:
    """Herramientas que la consulta pide sin nombrarlas, con su prima por orden de la lista."""
    q = f" {normaliza(consulta)} "
    fuera: dict = {}
    for temas, nombres in _PISTAS.items():
        if any(f" {t} " in q or f" {t}," in q or f" {t}." in q for t in temas):
            for i, nombre in enumerate(nombres):
                fuera[nombre] = max(fuera.get(nombre, 0.0), 14.0 - 2.5 * i)
    return fuera


def buscar(consulta: str, limite: int = 6, lista: list | None = None) -> list:
    """Herramientas que encajan con la consulta, de más a menos puntuación."""
    catalogo = lista if lista is not None else herramientas()
    consulta = (consulta or "").strip()
    if not consulta:
        return []
    pistas = _pistas(consulta)
    puntos = []
    for h in catalogo:
        p = _puntos(consulta, h) + pistas.get(h.get("name") or "", 0.0)
        if p > 0:
            puntos.append((p, h))
    puntos.sort(key=lambda x: -x[0])
    try:
        tope = max(1, min(int(limite), 15))
    except (TypeError, ValueError):
        tope = 6
    return [h for _, h in puntos[:tope]]


def recorta(texto: str, tope: int) -> str:
    """Primer trozo con sentido: corta en un espacio y avisa con puntos suspensivos."""
    limpio = " ".join((texto or "").split())
    if len(limpio) <= tope:
        return limpio
    corte = limpio[:tope].rsplit(" ", 1)[0].rstrip(",;:")
    return corte + "…"


def ficha(h: dict, tope_desc: int = 380, tope_arg: int = 110) -> dict:
    """Vista compacta de una herramienta remota: nombre, título, qué hace y argumentos."""
    esquema = h.get("inputSchema") or {}
    props = esquema.get("properties") or {}
    requeridos = set(esquema.get("required") or [])
    argumentos = []
    for nombre, dato in props.items():
        dato = dato if isinstance(dato, dict) else {}
        tipo = dato.get("type") or ("varios" if "anyOf" in dato else "texto")
        fila = {"nombre": nombre, "tipo": tipo, "obligatorio": nombre in requeridos,
                "descripcion": recorta(dato.get("description") or "", tope_arg)}
        if dato.get("enum"):
            fila["valores"] = [str(v) for v in dato["enum"]][:12]
        argumentos.append(fila)
    return {"nombre": h.get("name"), "titulo": h.get("title") or "",
            "descripcion": recorta(h.get("description") or "", tope_desc),
            "argumentos": argumentos}


def linea_ficha(f: dict) -> str:
    """La ficha en texto para el modelo: una herramienta, sus argumentos y qué contesta."""
    partes = []
    for a in f["argumentos"]:
        trozo = f"{a['nombre']}{'*' if a['obligatorio'] else ''} ({a['tipo']}"
        if a.get("valores"):
            trozo += ": " + "|".join(a["valores"])
        trozo += ")"
        if a["descripcion"]:
            trozo += " " + a["descripcion"]
        partes.append(trozo)
    args = "; ".join(partes) if partes else "(sin argumentos)"
    return f"{f['nombre']} — {f['titulo']}\n  Qué: {f['descripcion']}\n  Args: {args}"


# --------------------------------------------------------------------------
# Línea de órdenes
# --------------------------------------------------------------------------

def _probar() -> int:
    print(f"== ¿Cómo va España? — {URL} ==")
    lista = herramientas(refrescar=True)
    print(f"tools/list: {len(lista)} herramientas · origen {_MEMORIA.get('origen')}")
    paro = buscar("tasa de paro", 3, lista)
    print("buscar «tasa de paro» →", [h["name"] for h in paro])
    r = llamar("consultar_indicador", {"indicador": "tasa de paro", "max_puntos": 3})
    print(f"consultar_indicador: isError={r['isError']} · {len(r['texto'])} caracteres")
    if isinstance(r["datos"], dict):
        ultimo = r["datos"].get("ultimo_dato") or {}
        print("  último:", ultimo.get("texto"), "·", (r["datos"].get("fuente") or {}).get("nombre"))
    return 0 if lista and not r["isError"] else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Cliente del MCP de ¿Cómo va España?")
    ap.add_argument("--buscar", metavar="TEXTO", help="busca herramientas por texto")
    ap.add_argument("--limite", type=int, default=6)
    ap.add_argument("--llamar", nargs=2, metavar=("HERRAMIENTA", "JSON"),
                    help="ejecuta una herramienta con sus argumentos en JSON")
    ap.add_argument("--probar", action="store_true", help="smoke test contra comovaespana.es")
    ap.add_argument("--esquema", action="store_true", help="con --buscar, muestra los argumentos")
    args = ap.parse_args()

    try:
        if args.probar:
            return _probar()
        if args.buscar:
            resultado = buscar(args.buscar, args.limite)
            if not resultado:
                print("ninguna herramienta coincide")
                return 1
            for h in resultado:
                f = ficha(h)
                print(linea_ficha(f) if args.esquema else
                      f"{f['nombre']} — {f['titulo']} — {f['descripcion'][:160]}")
            return 0
        if args.llamar:
            nombre, crudo = args.llamar
            try:
                argumentos = json.loads(crudo)
            except json.JSONDecodeError as exc:
                print(f"argumentos no JSON: {exc}", file=sys.stderr)
                return 2
            r = llamar(nombre, argumentos)
            print(r["texto"])
            return 1 if r["isError"] else 0
        ap.print_help()
        return 0
    except Fallo as exc:
        print(f"FALLO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
