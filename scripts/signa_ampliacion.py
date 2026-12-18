#!/usr/bin/env python3
"""Descubre y descarga equipamientos complementarios del IGN SignA.

Por defecto solo descubre candidatos; --descargar guarda en un directorio de
revisión, nunca en datos/. No se publican capas vacías, parciales ni duplicadas
por identificador. Revisar solapamientos semánticos y licencia antes de integrar.
"""
import argparse
import json
import math
import re
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://serviciosgis.ign.es/servicios/rest/services/Signa"
SERVICIOS = ("03_construcciones_otros", "05_servicios_industria")
# Solo usos públicos complementarios; no redes, instalaciones sensibles ni domicilios.
CANDIDATOS = {
    "bibliotecas": ("Bibliotecas", r"\bbibliotecas?\b"),
    "museos": ("Museos", r"\bmuseos?\b"),
    "teatros": ("Teatros y auditorios", r"\b(teatros?|auditorios?)\b"),
    "refugios": ("Refugios de montaña", r"\brefugios?\b"),
    "miradores": ("Miradores", r"\bmiradores?\b"),
    "paradores": ("Paradores nacionales", r"\bparadores?\b"),
    "oficinas-turismo": ("Oficinas de turismo", r"oficinas? de turismo"),
    "mercados": ("Mercados", r"\bmercados?\b"),
    "centros-culturales": ("Centros culturales", r"centros? culturales?"),
    "jardines": ("Jardines históricos", r"jardines? historicos?"),
    "deporte-puntos": ("Instalaciones deportivas puntuales", r"instalaciones? deportivas?"),
}
UA = "OpenInfraES/1.0 (datos abiertos; IGN SignA)"

def norm(value):
    return "".join(c for c in unicodedata.normalize("NFKD", value.lower())
                   if not unicodedata.combining(c))

def pide(url, **params):
    for intento in range(3):
        try:
            with urlopen(Request(url + "?" + urlencode(params),
                                 headers={"User-Agent": UA}), timeout=90) as respuesta:
                d = json.load(respuesta)
            if "error" in d:
                raise RuntimeError(str(d["error"]))
            return d
        except (OSError, ValueError, RuntimeError):
            if intento == 2:
                raise
            time.sleep(2 * (intento + 1))

def descubre():
    for servicio in SERVICIOS:
        url = f"{BASE}/{servicio}/MapServer"
        for capa in pide(url, f="json").get("layers", []):
            if capa.get("subLayerIds"):
                continue
            nombre = capa.get("name", "")
            for clave, (titulo, patron) in CANDIDATOS.items():
                if re.search(patron, norm(nombre)):
                    yield clave, titulo, nombre, f"{url}/{capa['id']}"
                    break

def descarga(url):
    meta = pide(url, f="json")
    if meta.get("geometryType") != "esriGeometryPoint":
        raise ValueError("No es capa puntual; requiere revisión de geometría")
    d = pide(url + "/query", where="1=1", returnIdsOnly="true", f="json")
    ids = sorted(set(d.get("objectIds") or []))
    campo = d.get("objectIdFieldName") or meta.get("objectIdField")
    if not ids or not campo:
        raise ValueError("Sin identificadores de origen")
    vistos = set()
    features = []
    for inicio in range(0, len(ids), 100):
        lote = ids[inicio:inicio+100]
        resultado = pide(url + "/query", where="1=1", objectIds=",".join(map(str, lote)),
                         outFields="*", returnGeometry="true", outSR=4326, f="geojson")
        if resultado.get("exceededTransferLimit"):
            raise ValueError("Respuesta truncada")
        for f in resultado.get("features", []):
            p = f.get("properties") or {}
            oid = p.get(campo, f.get("id"))
            if oid not in lote or oid in vistos:
                raise ValueError("Identificador ausente, repetido o ajeno al lote")
            vistos.add(oid)
            g = f.get("geometry") or {}
            if g.get("type") != "Point":
                raise ValueError("Geometría ausente o incompatible")
            x, y = g["coordinates"][:2]
            if not (math.isfinite(x) and math.isfinite(y) and -19 <= x <= 5 and 27 <= y <= 44):
                raise ValueError("Coordenadas fuera del ámbito esperado")
            props = {k: v for k, v in p.items() if v is not None and v != ""}
            props.update({"id_origen": oid, "fuente": "IGN · SignA",
                          "url_fuente": url,
                          "url_registro": url + "/query?" + urlencode({
                              "objectIds": oid, "outFields": "*", "f": "pjson"})})
            features.append({"type": "Feature", "geometry": g, "properties": props})
    if vistos != set(ids):
        raise ValueError(f"Descarga incompleta: {len(vistos)}/{len(ids)}")
    return features

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--descargar", action="store_true")
    parser.add_argument("--solo", choices=CANDIDATOS)
    parser.add_argument("--salida", type=Path, default=Path("revision_signa"))
    args = parser.parse_args()
    fallos = 0
    encontrados = 0
    for clave, titulo, nombre, url in descubre():
        if args.solo and args.solo != clave:
            continue
        encontrados += 1
        print(f"{clave}: {nombre} | {url}", flush=True)
        if not args.descargar:
            continue
        try:
            features = descarga(url)
            # ID estable por servicio y subcapa; nunca fusionar fuentes por cercanía.
            base = "signa-" + clave + "-" + url.split("/")[-3][:2] + "-" + url.split("/")[-1]
            args.salida.mkdir(parents=True, exist_ok=True)
            data = args.salida / (base + ".geojson")
            recibo = args.salida / (base + "_recibo.json")
            data.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                       ensure_ascii=False, allow_nan=False, separators=(",", ":")),
                            encoding="utf-8")
            recibo.write_text(json.dumps({
                "titulo": titulo + " · " + nombre, "fuente": "IGN · SignA",
                "editor": "Instituto Geográfico Nacional", "url": url, "endpoint": url + "/query",
                "licencia": "CC BY 4.0", "descargado": datetime.now(timezone.utc).isoformat(),
                "features": len(features), "kb": round(data.stat().st_size/1024, 1),
                "metodo": "ArcGIS REST: inventario de IDs y comprobación exhaustiva por lotes",
                "estado": "pendiente de revisión de licencia y solapamientos"
            }, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"  {len(features)} registros completos", flush=True)
        except (OSError, ValueError, RuntimeError) as e:
            fallos += 1
            print(f"  ERROR: {e}", flush=True)
    print(f"Candidatos encontrados: {encontrados}; errores: {fallos}")
    return int(bool(fallos) or not encontrados)

if __name__ == "__main__":
    raise SystemExit(main())
