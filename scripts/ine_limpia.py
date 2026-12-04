#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Clasifica el barrido del INE para que la búsqueda no escupa ruido.

`descubiertas.json` trae 638 series elegidas por reglas, y entre ellas hay cosas que no son un
dato: ponderaciones (pesos de una cesta, no precios), índices sin base declarada, series repetidas
en dos tablas y series que se quedaron sin publicar. Todo eso, mezclado con lo bueno, hace que
buscar «alquiler» devuelva primero un peso de 1.000 por mil.

Aquí NO se borra nada: se etiqueta. Cada serie recibe

    tipo      total | desglose | indice | ponderacion | duplicado | caduca
    buscable  False para ponderación, duplicado y caduca (las demás sí, con su etiqueta)

y el fichero guarda un `resumen` con el recuento, para poder decir en voz alta cuántas quedan.

    python scripts/ine_limpia.py            # clasifica el fichero que ya hay
    python scripts/ine_limpia.py --ver      # solo enseña el recuento
"""
import collections
import datetime
import json
import os
import re
import sys
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA = os.path.join(RAIZ, "datos", "ine", "descubiertas.json")

# Una serie es un desglose si su nombre trocea la población o el territorio.
DESGLOSE = ("hombres", "mujeres", "varones", "ambos sexos", "espanola", "extranjera",
            "nacionalidad", "nivel de educacion", "ocupacion", "sector", "tipo de",
            "grupo de edad", "y mas anos", "de 16 a", "de 25 a", "de 55", "menores de")
# Una ponderación no es una magnitud: es cuánto pesa algo en una cesta.
PONDERACION = ("ponderacion", "peso relativo", "pesos")
# Series que el INE dejó de publicar o que van con retraso estructural.
ANIOS_TOLERANCIA = 2


def norm(s):
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


def anio(periodo):
    m = re.match(r"(\d{4})", str(periodo or ""))
    return int(m.group(1)) if m else None


def clasifica(s, hoy):
    """(tipo, buscable) de una serie. El orden de las reglas importa: lo más específico primero."""
    n = norm(s.get("nombre"))
    if any(t in n for t in PONDERACION):
        return "ponderacion", False
    a = anio((s.get("ultimo") or {}).get("p"))
    if a and a < hoy - ANIOS_TOLERANCIA:
        return "caduca", False
    if "indice" in norm(s.get("unidad")) or norm(s.get("unidad")) == "tanto por mil":
        return "indice", True
    if any(t in n for t in DESGLOSE):
        return "desglose", True
    return "total", True


def main():
    with open(RUTA, encoding="utf-8") as f:
        d = json.load(f)
    series = d.get("series") or []
    hoy = datetime.date.today().year

    for s in series:
        tipo, buscable = clasifica(s, hoy)
        s["tipo"], s["buscable"] = tipo, buscable

    # Duplicados: mismo nombre en dos tablas. Se queda la del nombre más corto (suele ser la tabla
    # matriz) y, a igualdad, la que tenga el dato más reciente y más puntos.
    grupos = collections.defaultdict(list)
    for s in series:
        if s.get("buscable"):
            grupos[norm(s.get("nombre"))].append(s)
    dupes = 0
    for nombre, grupo in grupos.items():
        if len(grupo) < 2:
            continue
        grupo.sort(key=lambda s: (-(anio((s.get("ultimo") or {}).get("p")) or 0),
                                  -int(s.get("n") or 0), len(norm(s.get("nombre")))))
        for otro in grupo[1:]:
            otro["tipo"], otro["buscable"] = "duplicado", False
            otro["duplicado_de"] = grupo[0]["serie"]
            dupes += 1

    cuenta = collections.Counter(s["tipo"] for s in series)
    d["resumen"] = {
        "series": len(series),
        "buscables": sum(1 for s in series if s["buscable"]),
        "por_tipo": dict(cuenta.most_common()),
        "duplicados_retirados": dupes,
        "regla": ("Ponderaciones, duplicados y series sin dato reciente no se buscan: se quedan en "
                  "el fichero etiquetadas para poder consultarlas a mano. Los índices y los "
                  "desgloses sí, marcados como tales."),
    }

    if "--ver" in sys.argv:
        print(json.dumps(d["resumen"], ensure_ascii=False, indent=1))
        return

    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    r = d["resumen"]
    print("buscables %d de %d · %s" % (r["buscables"], r["series"], r["por_tipo"]))
    print("-> datos/ine/descubiertas.json")


if __name__ == "__main__":
    main()
