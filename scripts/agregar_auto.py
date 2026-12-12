# -*- coding: utf-8 -*-
"""agregar_auto.py — reconstruye capas_auto.json y fichas_auto.json desde los recibos ya escritos.

Sirve cuando la descarga se corta a medias: no vuelve a pedir nada al GeoServidor, solo agrega
las capas que ya tienen GeoJSON y recibo. `miteco_catalogo.py` hace lo mismo al terminar.
"""
from __future__ import annotations

import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SEL = os.path.join(RAIZ, "scripts", "miteco_seleccion.json")
LIC = "Reutilización Ley 37/2007 con atribución"
LIC_URL = "https://www.miteco.gob.es/es/aviso-legal"


def main():
    sel = json.load(open(SEL, encoding="utf-8"))
    capas, fichas = [], {}
    for c in sel:
        ruta = os.path.join(DATOS, c["id"] + ".geojson")
        rrec = os.path.join(DATOS, c["id"] + "_recibo.json")
        if not (os.path.exists(ruta) and os.path.exists(rrec)):
            continue
        rec = json.load(open(rrec, encoding="utf-8"))
        if not rec.get("features"):
            continue
        capa = {
            "id": c["id"], "grupo": c["grupo"], **({"subgrupo": c["subgrupo"]} if c.get("subgrupo") else {}), "label": c["label"], "tipo": c["tipo"],
            "color": c["color"], "fichero": "datos/%s.geojson" % c["id"],
            "popupTitulo": rec.get("popupTitulo") or "tituloFijo", "tituloFijo": c["label"],
            "campos": rec.get("campos") or {}, "etiquetas": rec.get("etiquetas") or {},
            "zoomMin": c["zoomMin"], "on": False,
        }
        if c.get("zoomDetalle"):
            capa["zoomDetalle"] = c["zoomDetalle"]
        capas.append(capa)
        fichas[c["id"]] = {
            "capa": c["id"], "titulo": c["label"], "fuente": "MITECO · GeoServidor OGC API",
            "editor": "Ministerio para la Transición Ecológica y el Reto Demográfico",
            "organismo": "MITECO", "licencia": LIC, "licencia_url": LIC_URL,
            "url": rec.get("url"), "metodo": rec.get("metodo"), "origen": "api",
            "fecha": rec.get("fecha"),
            "descargado": rec.get("fecha"), "actualizado": rec.get("fecha"),
            "origen_txt": "API OGC",
            "nota": "Colección %s del GeoServidor del MITECO. %d objetos." % (c["coleccion"], rec.get("features", 0)),
        }
    json.dump(capas, open(os.path.join(DATOS, "capas_auto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(fichas, open(os.path.join(DATOS, "fichas_auto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%d capas y %d fichas desde recibos" % (len(capas), len(fichas)))


if __name__ == "__main__":
    main()
