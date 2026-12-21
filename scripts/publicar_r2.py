#!/usr/bin/env python3
"""Espejo público de capas autorizadas. No cambia el origen del visor/MCP.

Preparar no necesita dependencias ni red. Publicar exige boto3 y secretos R2_*.
El puntero latest solo se escribe tras releer y verificar todos los objetos.
"""
import argparse
import hashlib
import json
import mimetypes
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import urllib.parse
import urllib.request

RAIZ = Path(__file__).resolve().parents[1]
INMUTABLE = "public, max-age=31536000, immutable"


def serializar(valor):
    return (json.dumps(valor, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def huella(f):
    h = hashlib.sha256()
    n = 0
    while bloque := f.read(1024 * 1024):
        h.update(bloque)
        n += len(bloque)
    return n, h.hexdigest()


def segura(raiz, nombre):
    p = PurePosixPath(nombre)
    if p.is_absolute() or ".." in p.parts or "\\" in nombre or not p.parts or p.parts[0] != "datos":
        raise ValueError("Ruta fuera de datos: " + nombre)
    destino = raiz / nombre
    if any(x.is_symlink() for x in [destino, *destino.parents]):
        raise ValueError("Enlace simbólico no publicable: " + nombre)
    if not destino.resolve().is_relative_to((raiz / "datos").resolve()):
        raise ValueError("Ruta fuera del almacén")
    return destino


def preparar(raiz=RAIZ):
    catalogo = json.loads((raiz / "datos/catalogo.json").read_bytes())["capas"]
    capas = json.loads((raiz / "datos/capas.json").read_bytes())["capas"]
    # Solo archivos versionados; nunca cachés, .env, claves o búsquedas recursivas.
    versionados = set(subprocess.check_output(["git", "ls-files", "-z", "--", "datos"], cwd=raiz).decode().split("\0"))
    por_ruta, excluidas = {}, []
    for capa in capas:
        nombre, cid = capa.get("fichero"), capa["id"]
        if not nombre or not nombre.startswith("datos/"):
            excluidas.append({"id": cid, "motivo": "sin fichero local"})
            continue
        por_ruta.setdefault(nombre, []).append(cid)
    archivos = []
    for nombre, ids in sorted(por_ruta.items()):
        fichas = [catalogo.get(cid, {}) for cid in ids]
        # La licencia más restrictiva gana también cuando varios ids comparten fichero.
        if any(f.get("licencia", {}).get("estado") != "si" for f in fichas):
            excluidas.extend({"id": cid, "motivo": "licencia no autorizada o desconocida en fichero compartido"} for cid in ids)
            continue
        if Path(nombre).suffix not in {".json", ".geojson"}:
            excluidas.extend({"id": cid, "motivo": "formato no habilitado"} for cid in ids)
            continue
        if nombre not in versionados:
            raise ValueError("Fichero no versionado: " + nombre)
        ruta = segura(raiz, nombre)
        with ruta.open("rb") as f:
            n, sha = huella(f)
        # Rechazar JSON truncado antes de firmarlo como una publicación válida.
        d = json.loads(ruta.read_bytes())
        if not isinstance(d, (dict, list)):
            raise ValueError("Estructura JSON inválida: " + nombre)
        if nombre.endswith(".geojson") and (not isinstance(d, dict) or d.get("type") != "FeatureCollection" or not isinstance(d.get("features"), list)):
            raise ValueError("GeoJSON inválido: " + nombre)
        archivos.append({"ruta": nombre, "bytes": n, "sha256": sha,
                         "tipo": "application/geo+json" if nombre.endswith(".geojson") else "application/json",
                         "capas": [{"id": cid, "licencia": ficha["licencia"],
                                    "organismo": ficha.get("organismo"), "fuente": ficha.get("endpoint"),
                                    "fecha_dato": ficha.get("fecha_dato"), "fecha_descarga": ficha.get("fecha_descarga")}
                                   for cid, ficha in zip(ids, fichas)]})
    if not archivos:
        raise ValueError("No hay datos autorizados para publicar")
    inventario = {"formato": 1, "archivos": archivos, "excluidas": sorted(excluidas, key=lambda x: x["id"])}
    inventario["revision"] = hashlib.sha256(serializar(inventario)).hexdigest()
    inventario["total_bytes"] = sum(a["bytes"] for a in archivos)
    return inventario


def verificar_flujo(f, entrada):
    if huella(f) != (entrada["bytes"], entrada["sha256"]):
        raise ValueError("Integridad inválida: " + entrada["ruta"])


def publicar(cliente, bucket, manifiesto, raiz=RAIZ):
    prefijo = "release/" + manifiesto["revision"] + "/"
    for a in manifiesto["archivos"]:
        key = prefijo + a["ruta"]
        ruta = segura(raiz, a["ruta"])
        with ruta.open("rb") as f:
            verificar_flujo(f, a)
            f.seek(0)
            # Escritura condicional: una release nunca se sobreescribe.
            try:
                cliente.put_object(Bucket=bucket, Key=key, Body=f, ContentLength=a["bytes"],
                                   ContentType=a["tipo"], CacheControl=INMUTABLE, IfNoneMatch="*")
            except Exception as e:
                if getattr(e, "response", {}).get("ResponseMetadata", {}).get("HTTPStatusCode") != 412:
                    raise
        respuesta = cliente.get_object(Bucket=bucket, Key=key)
        with respuesta["Body"] as f:
            verificar_flujo(f, a)
        if respuesta.get("CacheControl") != INMUTABLE or respuesta.get("ContentType") != a["tipo"]:
            raise ValueError("Cabeceras incorrectas: " + key)
    contenido = serializar(manifiesto)
    key = prefijo + "manifest.json"
    try:
        cliente.put_object(Bucket=bucket, Key=key, Body=contenido, ContentType="application/json",
                           CacheControl=INMUTABLE, IfNoneMatch="*")
    except Exception as e:
        if getattr(e, "response", {}).get("ResponseMetadata", {}).get("HTTPStatusCode") != 412:
            raise
    with cliente.get_object(Bucket=bucket, Key=key)["Body"] as f:
        if f.read() != contenido:
            raise ValueError("Manifiesto remoto diferente")
    return key


def validar_dominio(base):
    u = urllib.parse.urlsplit(base)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment or u.hostname.endswith(".r2.dev"):
        raise ValueError("R2_PUBLIC_URL requiere HTTPS y dominio de producción propio")


def comprobar_cdn(base, manifiesto):
    validar_dominio(base)
    prefijo = base.rstrip("/") + "/release/" + manifiesto["revision"] + "/"
    for a in manifiesto["archivos"]:
        req = urllib.request.Request(prefijo + urllib.parse.quote(a["ruta"], safe="/"), headers={
            "User-Agent": "Mozilla/5.0 OpenInfraES", "Origin": "https://ntizar.github.io"})
        with urllib.request.urlopen(req, timeout=90) as r:
            verificar_flujo(r, a)
            if r.headers.get("Access-Control-Allow-Origin") not in {"*", "https://ntizar.github.io"}:
                raise ValueError("CORS no habilitado: " + a["ruta"])
            if r.headers.get("Cache-Control") != INMUTABLE:
                raise ValueError("Caché inmutable no confirmada")
    req = urllib.request.Request(prefijo + "manifest.json", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        if r.read() != serializar(manifiesto):
            raise ValueError("Manifiesto CDN diferente")


def activar(cliente, bucket, manifiesto):
    # Solo el workflow serializado llama aquí, después de comprobar S3 y CDN.
    contenido = serializar({"formato": 1, "revision": manifiesto["revision"],
                            "manifest": "release/" + manifiesto["revision"] + "/manifest.json",
                            "sha256": hashlib.sha256(serializar(manifiesto)).hexdigest()})
    cliente.put_object(Bucket=bucket, Key="latest/manifest.json", Body=contenido,
                       ContentType="application/json", CacheControl="no-store")
    with cliente.get_object(Bucket=bucket, Key="latest/manifest.json")["Body"] as f:
        if f.read() != contenido:
            raise ValueError("No se confirmó el puntero publicado")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("accion", choices=["preparar", "publicar"])
    p.add_argument("--salida", required=True, type=Path)
    args = p.parse_args()
    if args.accion == "publicar":
        necesarios = ["R2_ACCOUNT_ID", "R2_BUCKET", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_PUBLIC_URL"]
        ausentes = [k for k in necesarios if not os.getenv(k)]
        if ausentes:
            raise SystemExit("Falta configurar: " + ", ".join(ausentes))
        if not re.fullmatch(r"[a-f0-9]{32}", os.environ["R2_ACCOUNT_ID"]):
            raise SystemExit("R2_ACCOUNT_ID no tiene formato válido")
        if subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=RAIZ):
            raise SystemExit("No se publica un árbol modificado")
    m = preparar()
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    temporal = args.salida.with_suffix(".tmp")
    temporal.write_bytes(serializar(m))
    temporal.replace(args.salida)
    print(json.dumps({"revision": m["revision"], "archivos": len(m["archivos"]), "bytes": m["total_bytes"], "excluidas": len(m["excluidas"])}))
    if args.accion == "publicar":
        import boto3
        from botocore.config import Config
        cliente = boto3.client("s3", region_name="auto",
                               endpoint_url="https://" + os.environ["R2_ACCOUNT_ID"] + ".r2.cloudflarestorage.com",
                               aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
                               aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
                               config=Config(retries={"max_attempts": 3, "mode": "standard"},
                                             request_checksum_calculation="when_required", response_checksum_validation="when_required"))
        validar_dominio(os.environ["R2_PUBLIC_URL"])
        # Límite conservador del bucket completo, no una promesa de factura cero:
        # la cuota gratuita se comparte con otros buckets y también cobra operaciones.
        usado = sum(o["Size"] for pagina in cliente.get_paginator("list_objects_v2").paginate(Bucket=os.environ["R2_BUCKET"])
                    for o in pagina.get("Contents", []))
        if usado + m["total_bytes"] + len(serializar(m)) > 8_000_000_000:
            raise SystemExit("Tope preventivo de 8 GB: revisar retención y presupuesto antes de publicar")
        publicar(cliente, os.environ["R2_BUCKET"], m)
        comprobar_cdn(os.environ["R2_PUBLIC_URL"], m)
        activar(cliente, os.environ["R2_BUCKET"], m)
        print("Publicación verificada en R2 y dominio público; latest confirmado por S3")


if __name__ == "__main__":
    main()
