"""Extrae las muestras PNG y las etiquetas publicadas por Transportes para cada capa.
Con --cache se leen respuestas /legend?f=json descargadas previamente, por nombre de servicio.
"""
import argparse
import base64
import json
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main(cache):
    servicios = {}
    datos = {}
    html = (ROOT / 'visor-inventario.js').read_text()
    for cid, servicio, numero in re.findall(
            r'\{ id:"([^"]+)"[^\n]*?servicioArcgis:"(https://mapas\.fomento\.gob\.es/[^"]+)", arcgisCapa:(\d+)', html):
        if servicio not in servicios:
            if cache:
                doc = json.loads((cache / (servicio.split("/")[-2]+".json")).read_text())
            else:
                with urllib.request.urlopen(servicio+"/legend?f=json", timeout=45) as f:
                    doc = json.load(f)
            servicios[servicio] = {x["layerId"]: x for x in doc["layers"]}
        capa = servicios[servicio].get(int(numero))
        if not capa and cid == "dana-redes":
            continue  # grupo 9 sin subcapas en el servicio
        if not capa or not capa["legend"]:
            raise ValueError(f"Falta leyenda {cid}")
        datos[cid] = []
        for fila in capa["legend"]:
            png = fila["imageData"]
            if not base64.b64decode(png, validate=True).startswith(b'\x89PNG\r\n\x1a\n'):
                raise ValueError(cid)
            datos[cid].append([fila["label"].strip() or capa["layerName"], png])
    if not datos:
        raise ValueError("No se localizaron capas de HERMES")
    (ROOT / "datos" / "leyendas-hermes.json").write_text(json.dumps({
        "fuente": "Ministerio de Transportes · HERMES · CC BY 4.0", "servicios": list(servicios),
        "capas": datos}, ensure_ascii=False, separators=(",", ":")))
    print(len(datos), "leyendas")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path)
    main(parser.parse_args().cache)
