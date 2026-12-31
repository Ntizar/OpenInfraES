"""Publica una pareja dato/recibo con huella de los bytes exactos y bloqueo local."""
import contextlib
import datetime
import hashlib
import json
import os
from pathlib import Path
import tempfile

@contextlib.contextmanager
def bloqueo_huellas(raiz):
    # El fichero de bloqueo nunca entra en Git ni en el catálogo.
    import fcntl
    clave = hashlib.sha256(os.fsencode(Path(raiz).resolve())).hexdigest()
    with open(Path(tempfile.gettempdir()) / ("openinfra-huellas-" + clave + ".lock"), "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield

def atomico(ruta, contenido):
    ruta = Path(ruta)
    fd, tmp = tempfile.mkstemp(dir=ruta.parent, prefix="." + ruta.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(contenido)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, ruta)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def publicar(ruta, recibo_ruta, feats, recibo, *, compacto=False):
    ruta, recibo_ruta = Path(ruta), Path(recibo_ruta)
    if recibo.get("features") != len(feats):
        raise ValueError("El recuento del recibo no coincide con el GeoJSON")
    contenido = json.dumps({"type": "FeatureCollection", "features": feats},
                           ensure_ascii=False, allow_nan=False,
                           separators=(",", ":") if compacto else None).encode("utf-8")
    info = dict(recibo, sha256=hashlib.sha256(contenido).hexdigest(),
                bytes=len(contenido), huella_de=ruta.name,
                sellado=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
    # El hash se calcula antes de escribir: nunca se firma una versión ajena.
    with bloqueo_huellas(ruta.parent.parent):
        atomico(ruta, contenido)
        atomico(recibo_ruta, (json.dumps(info, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
