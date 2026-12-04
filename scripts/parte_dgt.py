#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Convierte un barrido de cámaras (JSONL de vision_dgt.py) en un parte de tráfico.

    python3 scripts/parte_dgt.py /home/nan/data/vision/nacional-XXXX.jsonl

Cruza lo que ve cada cámara con `datos/dgt_incidencias.geojson` (DATEX2) para separar
lo confirmado de lo no declarado, y saca:
  - resumen numérico,
  - items ordenados por gravedad (incidente visto > retención > denso),
  - un texto de parte listo para leer en radio,
  - un JSON con todo (`*-parte.json`).
"""
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INCIDENCIAS = os.path.join(RAIZ, "datos", "dgt_incidencias.geojson")
RADIO_KM = 5.0

PESO = {"si": 3, "dudoso": 1, "no": 0}
PESO_VEH = {"parado": 3, "denso": 2, "pocos": 0, "ninguno": 0}


def incidencias_activas():
    if not os.path.exists(INCIDENCIAS):
        return []
    d = json.load(open(INCIDENCIAS))
    salida = []
    for f in d["features"]:
        p = f["properties"]
        if p.get("estado") != "active":
            continue
        try:
            km = float(p.get("km") or 0)
        except ValueError:
            km = 0.0
        salida.append({"carretera": (p.get("carretera") or "").strip(),
                       "km": km, "provincia": (p.get("provincia") or "").strip().upper(),
                       "tipo": p.get("tipo"), "subtipo": p.get("subtipo"),
                       "municipio": p.get("municipio")})
    return salida


def confirma(item, incidencias):
    """¿Hay incidencia DATEX2 activa en la misma vía y provincia a menos de RADIO_KM?"""
    for i in incidencias:
        if i["carretera"] != item["carretera"]:
            continue
        if i["provincia"] and item["provincia"] and i["provincia"] != item["provincia"].upper():
            continue
        try:
            km = float(item["km"])
        except (TypeError, ValueError):
            continue
        if abs(i["km"] - km) <= RADIO_KM:
            return i
    return None


def main():
    if len(sys.argv) < 2:
        sys.exit("uso: parte_dgt.py <barrido.jsonl>")
    ruta = sys.argv[1]
    datos = [json.loads(l) for l in open(ruta) if l.strip()]
    ok = [d for d in datos if "error" not in d and isinstance(d.get("visto"), dict)]
    con = [d for d in ok if "vehiculos" in d["visto"]]
    incidencias = incidencias_activas()

    atascos, incidentes = [], []
    for d in con:
        v = d["visto"]
        item = {"carretera": d["carretera"], "km": d["km"], "provincia": d["provincia"],
                "destino": d.get("destino"), "vehiculos": v.get("vehiculos"),
                "retencion": v.get("retencion"), "incidente": v.get("incidente"),
                "nota": v.get("nota"), "escena": v.get("escena"), "imagen": d.get("imagen")}
        item["confirmado"] = confirma(item, incidencias)
        prioridad = PESO.get(item["retencion"], 0) + PESO_VEH.get(item["vehiculos"], 0)
        incidente = (item["incidente"] or "ninguno").lower()
        if incidente not in ("ninguno", "none", ""):
            prioridad += 3
            incidentes.append(dict(item, prioridad=prioridad))
        if prioridad >= 2:
            atascos.append(dict(item, prioridad=prioridad))
    atascos.sort(key=lambda x: -x["prioridad"])

    por_prov = Counter(d["provincia"] for d in atascos)
    confirmados = sum(1 for a in atascos if a["confirmado"])
    noche = sum(1 for d in con if d["visto"].get("escena") == "noche")
    sin_ver = sum(1 for d in con if d["visto"].get("escena") == "no_se_ve")

    resumen = {
        "barrido": os.path.basename(ruta),
        "cuando": datetime.now().isoformat(timespec="seconds"),
        "camaras": len(datos), "miradas": len(ok), "fallos": len(datos) - len(ok),
        "con_datos": len(con),
        "vehiculos": dict(Counter(d["visto"].get("vehiculos") for d in con)),
        "retencion": dict(Counter(d["visto"].get("retencion") for d in con)),
        "escena": dict(Counter(d["visto"].get("escena") for d in con)),
        "nocturnas": noche, "sin_vision": sin_ver,
        "atascos": len(atascos), "con_incidencia_vista": len(incidentes),
        "confirmados_por_datex2": confirmados,
        "sin_confirmar": len(atascos) - confirmados,
        "por_provincia": dict(por_prov.most_common(12)),
        "top": atascos[:25],
        "incidentes": incidentes[:15],
    }

    parte = []
    parte.append("PARTE DE CARRETERAS — barrido de %d cámaras DGT (%d con imagen válida)."
                 % (len(datos), len(con)))
    parte.append("Tráfico denso o con retención en %d cámaras; de ellas %d coinciden con una "
                 "incidencia declarada por la DGT a menos de 5 km." % (len(atascos), confirmados))
    if incidentes:
        parte.append("Con incidente a la vista: " + "; ".join(
            "%s km %s (%s)" % (i["carretera"], i["km"], (i["incidente"] or "").strip()[:40])
            for i in incidentes[:6]) + ".")
    if atascos:
        provincias = ", ".join("%s (%d)" % (p.title(), n) for p, n in por_prov.most_common(5))
        parte.append("Más puntos con tráfico lento en: %s." % provincias)
    parte.append("Sin imagen válida %d cámaras (aviso de la DGT o corte de red)." % sin_ver)
    resumen["parte_texto"] = "\n".join(parte)

    destino = ruta.replace(".jsonl", "-parte.json")
    json.dump(resumen, open(destino, "w"), ensure_ascii=False, indent=1)
    print(resumen["parte_texto"])
    print()
    print("%d cámaras · %d miradas · %d fallos" % (resumen["camaras"], resumen["miradas"], resumen["fallos"]))
    print("vehículos:", resumen["vehiculos"])
    print("retención:", resumen["retencion"])
    print("confirmados DATEX2:", confirmados, "· sin confirmar:", len(atascos) - confirmados)
    print("JSON:", destino)


if __name__ == "__main__":
    main()
