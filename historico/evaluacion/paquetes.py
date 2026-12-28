"""Publicación de cortes estáticos, independiente del catálogo vivo y sus recibos."""
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

BASE = Path(__file__).resolve().parent
MARCAS = {"observatorio": "DATOS_GZIP", "series": "DATA_HERE"}


def validar(nombre, bruto):
    ficha = json.loads((BASE / "cortes.json").read_text())[nombre]
    if hashlib.sha256(bruto).hexdigest() != ficha["sha256_json"]:
        raise ValueError(f"{nombre}: corte distinto al revisado. Verificar entradas y cobertura antes de publicar.")
    datos = json.loads(bruto)
    if nombre == "observatorio":
        if len(datos) != 8131 or len({r[9] for r in datos}) != len(datos):
            raise ValueError("Municipios incompletos o repetidos")
        if any(len(r) != 19 for r in datos):
            raise ValueError("Columnas municipales incompatibles")
    else:
        if {k: len(v) for k, v in datos.items()} != ficha["filas"]:
            raise ValueError("Serie incompleta")
    return datos


def escribir(path, contenido):
    path = Path(path)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temporal = Path(tmp.name)
        try:
            tmp.write(contenido)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            temporal.chmod(0o644)
            temporal.replace(path)
        finally:
            temporal.unlink(missing_ok=True)


def montar(nombre, bloque):
    plantilla = (BASE / f"plantilla-{nombre}.html").read_text(encoding="utf-8")
    marca = MARCAS[nombre]
    if plantilla.count(marca) != 1:
        raise ValueError("Marcador de plantilla ausente o duplicado")
    return plantilla.replace(marca, bloque)


def verificar(nombre, html):
    bloque = html.split("atob('", 1)[1].split("'", 1)[0]
    datos = validar(nombre, gzip.decompress(base64.b64decode(bloque, validate=True)))
    if html != montar(nombre, bloque):
        raise ValueError("La vista publicada no corresponde a su plantilla")
    return datos


def publicar(nombre, datos):
    bruto = json.dumps(datos, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
    validar(nombre, bruto)
    bloque = base64.b64encode(gzip.compress(bruto, mtime=0)).decode()
    html = montar(nombre, bloque)
    verificar(nombre, html)
    if nombre == "series":
        escribir("series.json", bruto)
    escribir(nombre + ".html", html.encode())
