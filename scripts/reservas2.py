# -*- coding: utf-8 -*-
"""reservas2.py — 30 capas de agua de la OGC API del MITECO, pequenas y con fecha.

Son series oficiales (2005, 2011, 2015, 2019, 2021, 2022, 2023, 2027) y estados distintos
(cuantitativo, quimico, global, ecologico, excepciones, fosforo, trofia, plaguicidas). No repiten
un dato exacto: cada una declara su ano y su variable, y `fusion.py` las agrupa en familias.
"""
from __future__ import annotations

import json
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEL = os.path.join(RAIZ, "scripts", "miteco_seleccion.json")
INV = "/home/nan/.hermes/profiles/virgo/cache/scratch/fusion/inventario_miteco.json"

ELEGIDAS = [
    ("agua:masas_aguaspf_a", "Agua", "Masas de agua superficial (DMA 2005)"),
    ("agua:masas_aguaspf_2015_a", "Agua", "Masas de agua superficial (2015)"),
    ("agua:masas_aguaspf_2021_a", "Agua", "Masas de agua superficial (2021)"),
    ("agua:estado_eco_masas_aguaspf_2021_a", "Agua", "Estado ecológico de masas superficiales (2021)"),
    ("agua:estado_masas_aguaspf_2027_a_global", "Agua", "Estado global de masas superficiales (2027)"),
    ("agua:estado_masas_aguaspf_2027_a_qui", "Agua", "Estado químico de masas superficiales (2027)"),
    ("agua:estado_masas_aguasub_2027_global", "Agua", "Estado global de masas subterráneas (2027)"),
    ("agua:estado_masas_aguasub_2027_qui", "Agua", "Estado químico de masas subterráneas (2027)"),
    ("agua:estado_quim_masas_aguasub_2021", "Agua", "Estado químico de masas subterráneas (2021)"),
    ("agua:excepcion_masas_aguaspf_a_oma", "Agua", "Excepciones OMA de masas superficiales"),
    ("agua:excepcion_masas_aguasub", "Agua", "Excepciones OMA de masas subterráneas"),
    ("agua:iasup_fosforo_total_2020", "Calidad del agua", "Fósforo total en lagos (2020)"),
    ("agua:iasup_fosforo_total_2021", "Calidad del agua", "Fósforo total en lagos (2021)"),
    ("agua:iasup_fosforo_total_2022", "Calidad del agua", "Fósforo total en lagos (2022)"),
    ("agua:iasup_grado_trofico_2021", "Calidad del agua", "Grado trófico de aguas lénticas (2021)"),
    ("agua:iasup_grado_trofico_2022", "Calidad del agua", "Grado trófico de aguas lénticas (2022)"),
    ("agua:iasup_macroinvertebrados_2023", "Calidad del agua", "Macroinvertebrados en ríos (2023)"),
    ("agua:zonas_sensibles_inter_2019_a", "Calidad del agua", "Zonas sensibles (2019)"),
    ("agua:zonas_sensibles_inter_2023_a", "Calidad del agua", "Zonas sensibles (2023)"),
    ("agua:zonas_sensibles_q2011_a", "Calidad del agua", "Zonas sensibles (2011)"),
    ("agua:zonas_vulnerables_2011", "Calidad del agua", "Zonas vulnerables a nitratos (2011)"),
    ("agua:zonas_vulnerables_2015", "Calidad del agua", "Zonas vulnerables a nitratos (2015)"),
    ("agua:zonas_vulnerables_2019", "Calidad del agua", "Zonas vulnerables a nitratos (2019)"),
    ("agua:zonas_vulnerables_2021", "Calidad del agua", "Zonas vulnerables a nitratos (2021)"),
    ("agua:zonprot_moluscos_2015", "Agua", "Zonas protegidas de moluscos (2015)"),
    ("agua:zonprot_potables_2015_l", "Agua", "Zonas protegidas de aguas potables (2015)"),
    ("agua:zonsen_captacion_inter_2019", "Calidad del agua", "Captación de zonas sensibles (2019)"),
    ("agua:zonsen_captacion_inter_2023", "Calidad del agua", "Captación de zonas sensibles (2023)"),
    ("agua:iasub_plaguicidas_2021", "Calidad del agua", "Plaguicidas en aguas subterráneas (2021)"),
    ("agua:estado_quim_masas_aguaspf_2021_a", "Agua", "Estado químico de masas superficiales (2021)"),
]
COLOR = {"Agua": "#0ea5e9", "Calidad del agua": "#14b8a6"}


def slug(cid):
    s = cid.split(":", 1)[1].lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return ("miteco-agua-%s" % s)[:48]


def main():
    inv = {c["id"]: c for c in json.load(open(INV, encoding="utf-8"))}
    sel = json.load(open(SEL, encoding="utf-8"))
    existentes = {c["coleccion"] for c in sel}
    n_add = 0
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
        n_add += 1
        print("+", slug(cid), "|", n, "|", label)
    json.dump(sel, open(SEL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("añadidas", n_add, "total", len(sel))


if __name__ == "__main__":
    main()
