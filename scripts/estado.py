"""Diagnóstico reproducible del checkout. No modifica datos ni recibos."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def leer(path):
    return json.loads((ROOT / path).read_bytes())


def informe():
    cat = leer("datos/catalogo.json")
    capas = cat["capas"]
    visor = leer("datos/capas.json")["capas"] + leer("scripts/vistas_dinamicas.json")
    ids = {c["id"] for c in visor}
    if len(ids) != len(visor) or len(capas) != cat["total"]:
        raise ValueError("Identificadores repetidos o total incoherente")
    proceso = subprocess.run([sys.executable, "scripts/huellas.py", "--json"],
                             cwd=ROOT, capture_output=True, check=False)
    h = json.loads(proceso.stdout)
    h.pop("proyecto", None)
    archivos = {}
    for c in visor:
        ruta = c.get("fichero")
        if ruta and ruta not in archivos:
            with (ROOT / ruta).open("rb") as f:
                archivos[ruta] = hashlib.file_digest(f, "sha256").hexdigest()
    deuda = [x for x in h["deuda"] if x not in h["saldadas"]]
    return dict(
        generado=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        catalogo=cat["generado"],
        sha_catalogo=hashlib.sha256((ROOT / "datos/catalogo.json").read_bytes()).hexdigest(),
        estado="error" if proceso.returncode or h["errores"] else "degradado" if deuda else "correcto",
        alcance="Integridad y procedencia del checkout. Los recuentos del catálogo pueden solaparse.",
        capas=len(capas), capas_visor=len(ids),
        solo_catalogo=sorted(capas.keys()-ids), solo_visor=sorted(ids-capas.keys()),
        registros_declarados=sum(c["features"] for c in capas.values() if isinstance(c.get("features"), int)),
        sin_recuento=[k for k,c in capas.items() if c.get("features") is None],
        organismos=sorted({c["organismo"] for c in capas.values() if c.get("organismo")}),
        campos=len({k for c in visor for k in c.get("campos") or []}),
        caducadas_en_catalogo=[k for k,c in capas.items() if c.get("caducado")],
        sin_url_catalogo=[k for k,c in capas.items() if not c.get("endpoint")],
        huellas=h, sha256=archivos,
        no_verificado=["Hermes", "commit desplegado", "fuentes externas", "cobertura espacial",
                       "última y próxima ejecución", "pruebas en producción", "errores JS de otros usuarios"])


if __name__ == "__main__":
    d = informe()
    with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as t:
        t.write(json.dumps(d, ensure_ascii=False, indent=1).encode())
    os.replace(t.name, ROOT / "ESTADO.json")
    print(d["estado"], d["capas"], d["capas_visor"], len(d["sha256"]))
    sys.exit(int(d["estado"] == "error"))
