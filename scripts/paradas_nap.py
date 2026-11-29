# -*- coding: utf-8 -*-
"""Paradas de autobús del NAP (MITMA), sin pasar por OpenStreetMap.

De dónde salen: de los mismos índices GTFS que usa el planificador de transporte, que ya viajan
en el repo (`tp/indices.tar.gz`, 9 MB, 164 redes). Son **207.881 paradas oficiales** —las que
declaran los operadores, no las que alguien se acordó de dibujar— frente a las 87.401 de OSM.

El municipio no viene en el índice: se pone aquí con el polígono del INE, igual que en
`paradas_autobus.py`, para poder contestar «¿cuántas paradas hay en Santander?» con el término
municipal. Cada parada guarda `red` e `id`, que son lo que permite pedir sus horarios reales.

Escribe el **mismo** fichero y la **misma** capa que la versión de OSM: cambia la fuente, no el
visor ni el asistente.

    python scripts/paradas_nap.py --probar
    python scripts/paradas_nap.py
"""
from __future__ import annotations

import glob
import json
import os
import sys
import tarfile
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "paradas_autobus.geojson")
RECIBO = os.path.join(DATOS, "paradas_autobus_recibo.json")
TAR = os.path.join(RAIZ, "tp", "indices.tar.gz")
CACHE = "/tmp/nap_idx"

sys.path.insert(0, os.path.join(RAIZ, "scripts"))
from paradas_autobus import indice_municipios, indice_rejilla, municipio_rejilla  # noqa: E402


def indices() -> str:
    """Extrae `tp/indices.tar.gz` si no está ya (en la VM se descomprime aquí para no ensuciar)."""
    d = os.path.join(CACHE, "paradas")
    if os.path.isdir(d) and os.listdir(d):
        return d
    os.makedirs(CACHE, exist_ok=True)
    with tarfile.open(TAR, "r:gz") as t:
        t.extractall(CACHE)
    return d


def main() -> int:
    probar = "--probar" in sys.argv
    print("Paradas de autobús · NAP (MITMA) · índices GTFS del propio repo")
    d = indices()
    ficheros = sorted(glob.glob(os.path.join(d, "*.json")))
    print(f"  {len(ficheros)} redes")

    rej = indice_rejilla(indice_municipios())
    print(f"  rejilla de municipios lista ({len(rej['celdas'])} celdas)", flush=True)

    feats, sin_muni, total = [], 0, 0
    for i, f in enumerate(ficheros, 1):
        cid = os.path.basename(f)[:-5]
        try:
            with open(f, encoding="utf-8") as fh:
                paradas = json.load(fh)
        except Exception:
            continue
        for sid, datos in paradas.items():
            if not isinstance(datos, list) or len(datos) < 3:
                continue
            nom, lat, lon = datos[0], datos[1], datos[2]
            try:
                lat, lon = float(lat), float(lon)
            except (TypeError, ValueError):
                continue
            total += 1
            props = {"red": cid, "id": str(sid)}
            if nom:
                props["nombre"] = nom
            else:
                props["sin_nombre"] = True
            m = municipio_rejilla(lon, lat, rej)
            if m:
                props["municipio"] = m["nombre"]
                if m.get("provincia"):
                    # el visor parte y filtra por este campo; sin él no hay trozos ni selector
                    props["provincia"] = str(m["provincia"]).upper()
            else:
                sin_muni += 1
            feats.append({"type": "Feature",
                          "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
                          "properties": props})
        if i % 40 == 0:
            print(f"  {i}/{len(ficheros)} redes · {len(feats)} paradas", flush=True)

    from collections import Counter
    por_muni = Counter(f["properties"]["municipio"] for f in feats
                       if f["properties"].get("municipio"))
    print(f"  → {len(feats)} paradas · {len(por_muni)} municipios · {sin_muni} sin municipio")
    for nombre in ("Santander", "Madrid", "Barcelona", "Sevilla"):
        print(f"     {nombre}: {por_muni.get(nombre, 0)}")

    if probar:
        return 0 if feats else 1

    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f, ensure_ascii=False)

    # el recibo de OSM se sustituye: si quedan sus cifras, el visor dirá 87.401 con 207.881 dentro
    previo = {}
    if os.path.exists(RECIBO):
        try:
            with open(RECIBO, encoding="utf-8") as f:
                previo = json.load(f)
        except Exception:
            previo = {}
    recibo = {
        "capa": "paradas-autobus",
        "titulo": "Paradas de autobús (NAP)",
        "fuente": "NAP · MITMA (GTFS de 164 redes)",
        "editor": "Ministerio de Transportes y Movilidad Sostenible",
        "licencia": "Datos abiertos del NAP (MITMA)",
        "url": "https://nap.transportes.gob.es/",
        "paradas": len(feats),
        "paradas_con_nombre": sum(1 for f in feats if f["properties"].get("nombre")),
        "redes": len(ficheros),
        "municipios_con_paradas": len(por_muni),
        "santander": por_muni.get("Santander", 0),
        "top_municipios": dict(por_muni.most_common(12)),
        "estaciones": previo.get("estaciones"),
        "descargado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "metodo": "Índices GTFS del NAP que ya viajan en tp/indices.tar.gz; el municipio se asigna "
                  "por polígono del INE, no por radio",
        "aviso": "Es lo que cada operador declara en su GTFS: una parada dada de baja puede seguir "
                 "apareciendo hasta que su red actualice. El municipio se calcula por polígono; una "
                 "parada en el borde puede caer en el municipio vecino.",
        "ttl_horas": 8760,
        "texto": f"{len(feats)} paradas de {len(ficheros)} redes en {len(por_muni)} municipios",
    }
    with open(RECIBO, "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)
    print(f"  escrito {os.path.basename(SALIDA)} ({os.path.getsize(SALIDA) / 1048576:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
