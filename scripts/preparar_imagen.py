"""Derivados de lectura para la imagen de NaN. No modifica los datos originales."""
import gzip
import json
import math
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[1]
PUNTOS = {"recarga-vehiculos":"recarga_vehiculos.geojson", "censo-vertidos":"censo-vertidos.geojson"}

def dividir(filas, maximo=1200):
    """Mediana del eje más largo. El índice conserva cajas ajustadas a los puntos."""
    x,y=zip(*(f["geometry"]["coordinates"][:2] for f in filas))
    caja=[min(x),min(y),max(x),max(y)]
    if not all(math.isfinite(n) for n in caja):
        raise ValueError("Coordenadas no válidas")
    if len(filas)<=maximo:
        yield caja,filas
        return
    eje=int(caja[3]-caja[1]>caja[2]-caja[0])
    filas.sort(key=lambda f:f["geometry"]["coordinates"][eje])
    medio=len(filas)//2
    yield from dividir(filas[:medio],maximo)
    yield from dividir(filas[medio:],maximo)

def generar(origen, carpeta):
    filas=json.loads(origen.read_bytes())["features"]
    if not filas or any((f.get("geometry") or {}).get("type")!="Point" for f in filas):
        raise ValueError(f"{origen}: se esperaban puntos")
    carpeta.mkdir(parents=True,exist_ok=True)
    partes=[]
    for i,(bbox,grupo) in enumerate(dividir(filas)):
        slug=f"zona-{i:03}"
        nombre=slug+".geojson.gz"
        data=json.dumps(dict(type="FeatureCollection",features=grupo),separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
        z=gzip.compress(data,compresslevel=5,mtime=0)
        (carpeta/nombre).write_bytes(z)
        partes.append(dict(slug=slug,fichero=nombre,n=len(grupo),bytes=len(data),comprimido=len(z),bbox=bbox))
    if sum(p["n"] for p in partes)!=len(filas):
        raise ValueError("Recuento incoherente")
    idx=dict(capa=carpeta.name,total=len(filas),partes=partes)
    (carpeta/"index.json").write_text(json.dumps(idx),encoding="utf-8")
    print(carpeta.name,len(filas),len(partes),sum(p["comprimido"] for p in partes))
    return idx

def preparar_gtfs(origen,destino):
    if not origen.is_file():
        print("GTFS sin paquete de índices en esta imagen")
        return
    destino.mkdir(parents=True,exist_ok=True)
    with tarfile.open(origen,"r:gz") as t:
        if not any(m.isfile() and "paradas" in Path(m.name).parts for m in t):
            raise ValueError("Paquete sin paradas")
        t.extractall(destino,filter="data")
    (destino/".listo").write_text(f"{origen.stat().st_mtime:.0f}:{origen.stat().st_size}")

if __name__=="__main__":
    for key,name in PUNTOS.items():
        generar(ROOT/"datos"/name,ROOT/"bloques"/key)
    preparar_gtfs(ROOT/"tp/indices.tar.gz",Path("/opt/indices-gtfs"))
    index=ROOT/"index.html"
    index.write_text(index.read_text(encoding="utf-8").replace('<html lang="es"', '<html data-bloques="1" lang="es"',1),encoding="utf-8")
