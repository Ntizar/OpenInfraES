# -*- coding: utf-8 -*-
"""Vocabulario: mide qué códigos de las fuentes están traducidos y cuáles no.

El problema que resuelve: los datos públicos no fallan por el formato del número, fallan por el
**vocabulario**. OSM dice `designated` y `dismount`; NASA FIRMS dice `D` y `N`; REE dice
`in_service`; el catálogo de puentes dice `yes` para 10.568 puentes, porque «es un puente» no es
un tipo. Un agente que lea eso contesta «10.568 yes», que no es una respuesta.

La fuente de verdad es `datos/vocabulario.json`, escrito a mano y por (capa, campo), porque la
misma letra significa cosas distintas según la fuente. Este script no traduce nada: audita. Dice
cuántos valores de cada campo enumerado tienen etiqueta y cuáles se quedan crudos.

    python scripts/vocabulario.py            # audita y escribe el recibo
    python scripts/vocabulario.py --probar   # solo audita, no escribe
"""
from __future__ import annotations

import glob
import json
import os
import re
import signal
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
VOCABULARIO = os.path.join(DATOS, "vocabulario.json")
RECIBO = os.path.join(DATOS, "vocabulario_recibo.json")

# Un campo es enumerado si tiene pocos valores distintos y parecen códigos. El texto libre no se
# toca: un topónimo puede ser cualquier cosa y no es un código.
TEXTO_LIBRE = {"nombre", "titulo", "descripcion", "mensaje", "lugar", "toma", "nota", "id",
               "estacion", "operador", "autopista", "provincia", "municipio", "demarcacion",
               "fuente", "editor", "rotulo", "titular", "red", "nombre_estacion", "zona"}
MAX_VALORES = 14

# Se audita solo lo que parece un código de máquina: snake_case, camelCase, una sola letra
# mayúscula de las que usan las fuentes, o un código extranjero conocido. «cementerios» o
# «Collado» están en castellano y no se tocan.
CODE_LIKE = re.compile(r"^([a-z][a-z0-9]*(?:_[a-z0-9]+)+|[a-z]+(?:[A-Z][a-z]+)+|[A-Z]|[A-Z]+_?[A-Z0-9]*)$")
INGLES = {"yes", "no", "designated", "dismount", "permissive", "destination", "private",
          "onstreet", "way", "node", "relation", "viaduct", "low_water_crossing", "overhead",
          "underground", "submarine", "unknown", "in_service", "registered", "decommissioned",
          "solar_pv", "solar_thermal", "hydro", "wind", "cogeneration", "ccgt", "nuclear",
          "biomass", "coal", "waste", "fuel", "commercial", "water", "fireseason",
          "openspace", "other", "inbuilding", "30days", "7days"}


def es_codigo(v: str, capa: str, campo: str, voc: dict) -> bool:
    if v in INGLES:
        return True
    if sin_diccionario(voc, capa, campo):
        return True
    return bool(CODE_LIKE.match(v))


def carga_vocabulario() -> dict:
    with open(VOCABULARIO, encoding="utf-8") as f:
        return json.load(f)


def variantes(capa: str) -> list[str]:
    """El fichero se llama `puentes_rce.geojson` y la capa del visor `puentes-rce`: se buscan
    las dos formas, o el vocabulario se queda mirando al tendido."""
    v = [capa, capa.replace("_", "-"), capa.replace("-", "_")]
    return list(dict.fromkeys(v))


def etiqueta(voc: dict, capa: str, campo: str, codigo: str) -> str | None:
    """Resuelve la etiqueta de un código: primero el campo concreto, después los comunes."""
    for c in variantes(capa):
        campo_dic = (voc.get("campos") or {}).get(c, {}).get(campo)
        if campo_dic and codigo in campo_dic:
            return campo_dic[codigo]
    comunes = voc.get("comunes") or {}
    if codigo in comunes:
        return comunes[codigo]
    return None


def es_sigla(voc: dict, codigo: str) -> bool:
    """Siglas y acrónimos que se conservan tal cual pero se explican (BIC, LIC, REE…)."""
    return codigo in (voc.get("siglas") or {})


def sin_diccionario(voc: dict, capa: str, campo: str) -> bool:
    sd = voc.get("sin_diccionario") or {}
    return any(f"{c}.{campo}" in sd for c in variantes(capa))


def main() -> int:
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # `| head` no es un error
    probar = "--probar" in sys.argv
    voc = carga_vocabulario()
    print(f"vocabulario: {sum(len(c) for c in (voc.get('campos') or {}).values())} campos "
          f"declarados · {len(voc.get('comunes') or {})} códigos comunes · "
          f"{len(voc.get('sin_diccionario') or {})} sin diccionario")

    campos, huecos, con_diccionario = 0, {}, 0
    valores_totales = valores_traducidos = 0
    for ruta in sorted(glob.glob(os.path.join(DATOS, "*.geojson"))):
        capa = os.path.basename(ruta)[:-8]
        try:
            gj = json.load(open(ruta, encoding="utf-8"))
        except Exception:
            continue
        cuenta: dict[str, dict[str, int]] = {}
        for f in (gj.get("features") or []):
            for k, v in (f.get("properties") or {}).items():
                kl = k.lower()
                if (kl in TEXTO_LIBRE or kl.endswith("__v") or kl.endswith("__f")
                        or kl.startswith("color") or isinstance(v, (int, float, bool))
                        or v is None):
                    continue
                s = str(v).strip()
                if not s or len(s) > 24 or " " in s:
                    continue
                if not es_codigo(s, capa, kl, voc):
                    continue
                cuenta.setdefault(kl, {})
                cuenta[kl][s] = cuenta[kl].get(s, 0) + 1
        for campo, vals in cuenta.items():
            if len(vals) > MAX_VALORES:
                continue
            campos += 1
            crudos = {}
            for codigo, n in vals.items():
                valores_totales += n
                if etiqueta(voc, capa, campo, codigo):
                    valores_traducidos += n
                elif es_sigla(voc, codigo):
                    valores_traducidos += n      # sigla legítima: se conserva y se explica
                elif sin_diccionario(voc, capa, campo):
                    valores_traducidos += n      # declarado como «código de la fuente»
                else:
                    crudos[codigo] = n
            if crudos:
                huecos[f"{capa}.{campo}"] = dict(sorted(crudos.items(), key=lambda t: -t[1]))
            if any(etiqueta(voc, capa, campo, c) or es_sigla(voc, c) for c in vals):
                con_diccionario += 1

    cobertura = (100.0 * valores_traducidos / valores_totales) if valores_totales else 100.0
    print(f"campos enumerados: {campos} · con diccionario: {con_diccionario} · "
          f"con huecos: {len(huecos)}")
    print(f"valores: {valores_totales} · traducidos o declarados: {valores_traducidos} "
          f"({cobertura:.1f}%) · sin traducir: {valores_totales - valores_traducidos}")
    for clave, vals in sorted(huecos.items(), key=lambda kv: -sum(kv[1].values()))[:12]:
        muestra = ", ".join(f"{v}×{n}" for v, n in list(vals.items())[:4])
        print(f"  {clave}: {len(vals)} — {muestra}")

    recibo = {
        "capa": "vocabulario",
        "titulo": "Vocabulario de códigos de las fuentes",
        "fuente": "datos/vocabulario.json (a mano) medido sobre los GeoJSON publicados",
        "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "campos_declarados": sum(len(c) for c in (voc.get("campos") or {}).values()),
        "codigos_comunes": len(voc.get("comunes") or {}),
        "sin_diccionario": len(voc.get("sin_diccionario") or {}),
        "campos_enumerados": campos,
        "campos_con_diccionario": con_diccionario,
        "campos_con_huecos": len(huecos),
        "valores": valores_totales,
        "cobertura_pct": round(cobertura, 2),
        "huecos": huecos,
        "texto": f"{campos} campos enumerados · {cobertura:.1f}% de los valores con etiqueta · "
                 f"{len(huecos)} campos con códigos sin traducir",
    }
    if probar:
        return 0
    with open(RECIBO, "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)
    print(f"→ {os.path.basename(RECIBO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
