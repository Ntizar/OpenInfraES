"""Impide que un sellado masivo legitime cambios sin recibo nuevo."""
import json
import sys
from pathlib import Path
import huellas as h


def comprobar(ruta, rec, anterior, digest):
    if h.huella_en(rec, str(ruta)) == digest:
        return
    if rec == anterior:
        raise ValueError(f"{ruta}: contenido cambiado sin recibo nuevo")
    campos = h.campos(rec)
    if not (h.es_url(campos["url"]) or campos["derivado"]) or not campos["fecha"]:
        raise ValueError(f"{ruta}: falta fuente o fecha")
    if ruta.suffix in (".geojson", ".json"):
        d = json.loads(ruta.read_bytes())
        if ruta.suffix == ".geojson":
            fs = d.get("features")
            if d.get("type") != "FeatureCollection" or not isinstance(fs, list) or not fs:
                raise ValueError(f"{ruta}: colección vacía o inválida")
            # El total del recibo corresponde al fichero nacional, no a cada provincia.
            esperado = rec.get("por_fichero", {}).get(ruta.name, rec.get("features", len(fs)))
            if not rec.get("huellas") and esperado != len(fs):
                raise ValueError(f"{ruta}: recuento incompatible con el recibo")


def main():
    raiz = h.raiz_proyecto()
    cfg = h.cargar_config(raiz)
    dirs = h.directorios_datos(raiz, cfg)
    archivo = Path(sys.argv[1])
    inicio = "--inicio" in sys.argv
    previos = {} if inicio else json.loads(archivo.read_bytes())
    recibos = {}
    for ruta in h.universo(raiz, cfg):
        recibo, _ = h.recibo_de(ruta, cfg, dirs)
        if not recibo:
            continue  # la deuda y sus regresiones se comprueban con huellas.py
        if recibo not in recibos:
            recibos[recibo] = json.loads(Path(recibo).read_bytes())
        rec = recibos[recibo]
        digest = h.sha256(ruta)
        if inicio and h.huella_en(rec, ruta) != digest:
            raise ValueError(f"{ruta}: discrepancia previa al refresco")
        comprobar(Path(ruta), rec, previos.get(recibo), digest)
    if inicio:
        archivo.write_text(json.dumps(recibos), encoding="utf-8")
    print(json.dumps({"recibos_revisados": len(recibos), "inicio": inicio}))


if __name__ == "__main__":
    main()
