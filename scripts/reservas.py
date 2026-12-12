# -*- coding: utf-8 -*-
"""reservas.py — añade 11 capas pequenas y complementarias a la seleccion del MITECO.

No duplican datos ya publicados: son otra fecha, otra geometria o otra variable de la misma
familia (q100 frente a q500, 2020 frente a 2022, estado cuantitativo frente a global). El
sistema de fusion las agrupara y la ficha declarara el ano.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEL = os.path.join(RAIZ, "scripts", "miteco_seleccion.json")
INV = "/home/nan/.hermes/profiles/virgo/cache/scratch/fusion/inventario_miteco.json"

ELEGIDAS = [
    ("costas:pr_sde_crudo_canarias", "Costas", "Daños ecológicos por crudo · Canarias"),
    ("costas:pr_sds_crudo_canarias", "Costas", "Daños socioeconómicos por crudo · Canarias"),
    ("costas:pr_sev_crudo_canarias", "Costas", "Severidad de contaminación por crudo · Canarias"),
    ("costas:pr_vol_crudo_canarias", "Costas", "Volumen de crudo arribado · Canarias"),
    ("costas:zim_area_imp_medamb_q100", "Costas", "Áreas de importancia ambiental marina · T=100"),
    ("costas:zim_laminas_q100", "Costas", "Zona inundable marina · T=100"),
    ("costas:zim_poblacion_afect_q100", "Costas", "Riesgo a la población de origen marino · T=100"),
    ("costas:zim_ptos_esp_import_q100", "Costas", "Riesgo en puntos de importancia marina · T=100"),
    ("agua:estado_cuant_masas_aguasub_2021", "Agua", "Estado cuantitativo de masas subterráneas (2021)"),
    ("agua:iasub_plaguicidas_2020", "Calidad del agua", "Plaguicidas en aguas subterráneas (2020)"),
    ("agua:iasup_grado_trofico_2020", "Calidad del agua", "Grado trófico de aguas lénticas (2020)"),
]
COLOR = {"Costas": "#06b6d4", "Agua": "#0ea5e9", "Calidad del agua": "#14b8a6"}


def slug(cid):
    pre = {"agua": "agua", "costas": "costas"}[cid.split(":")[0]]
    s = cid.split(":", 1)[1].lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return ("miteco-%s-%s" % (pre, s))[:48]


def main():
    inv = {c["id"]: c for c in json.load(open(INV, encoding="utf-8"))}
    sel = json.load(open(SEL, encoding="utf-8"))
    existentes = {c["coleccion"] for c in sel}
    añadidas = 0
    for cid, grupo, label in ELEGIDAS:
        if cid in existentes:
            continue
        d = inv.get(cid)
        if not d:
            print("no en inventario:", cid)
            continue
        g = d.get("geom") or "Polygon"
        tipo = "punto" if g.startswith("Point") else ("linea" if g.startswith("Line") else "poligono")
        n = d.get("n") or 0
        sel.append({
            "id": slug(cid), "coleccion": cid, "grupo": "Agua" if grupo == "Calidad del agua" else grupo,
            **({"subgrupo": grupo} if grupo == "Calidad del agua" else {}), "label": label, "tipo": tipo,
            "color": COLOR[grupo], "n": n, "geom": g, "ttl": 31536000,
            "simplificar": 0 if tipo == "punto" else 0.001,
            "zoomMin": 7 if tipo != "punto" else 8,
            "zoomDetalle": None,
        })
        añadidas += 1
        print("+", slug(cid), "|", n, "|", label)
    json.dump(sel, open(SEL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("añadidas", añadidas, "total", len(sel))


if __name__ == "__main__":
    main()
