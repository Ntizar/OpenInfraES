"""Publicación de datos vivos sin modificar código. Solo biblioteca estándar."""
import contextvars
import hashlib
import io
import json
import os
import shutil
import weakref
from pathlib import Path
import tempfile
import threading
import time
import urllib.request
import zipfile

BASE = Path(__file__).resolve().parent / "datos"
URL = "https://raw.githubusercontent.com/Ntizar/OpenInfraES/datos-vivos/vivo.zip"
LIMITE = 40 * 1024 * 1024
ARCHIVOS = set("""
aemet_avisos.json aemet_zonas.geojson aemet_zonas_recibo.json
clima_provincias.geojson clima_provincias_recibo.json clima_viento.geojson clima_viento_recibo.json clima_recibo.json
dgt_incidencias.geojson dgt_incidencias_recibo.json dgt_paneles.geojson dgt_paneles_recibo.json
entsoe_mix.json esios_prevision.json omie_precio.json ree_estado.json ree_vivo.json ree_vivo_recibo.json
consumos_locales.json vuelos/aena.json vuelos/aeropuertos.json vuelos/_recibo.json
horarios/metro-madrid.json ine/descubiertas.json ine/indicadores.json ine/_recibo_indicadores.json
ine/municipios.json ine/_recibo_municipios.json
caminos-naturales.geojson caminos-naturales_recibo.json caminos-naturales-poi.geojson
caminos-naturales-poi_recibo.json denominaciones-origen.geojson denominaciones-origen_recibo.json
resumen/caminos-naturales-poi.json resumen/dgt-incidencias.json resumen/dgt-paneles.json
series/aemet_zonas.json series/dgt_incidencias.json series/entsoe_mix.json series/omie_precio.json series/ree_vivo.json
catalogo.json fuentes.json capas.json agregados.json
""".split())
CARBURANTES = {"carburantes.geojson", "carburantes_recibo.json", "resumen/carburantes.json",
               "carburantes/index.json"} | {
    "carburantes/" + p.name for p in (BASE / "carburantes").glob("*.geojson")
}
ARCHIVOS |= CARBURANTES
DERIVADOS = {"catalogo.json", "fuentes.json", "capas.json", "agregados.json"}
_actual = None
_peticion = contextvars.ContextVar("publicacion")
_estado = {"origen": "imagen", "revision": None}
_lock = threading.Lock()


def estado():
    return dict(_estado)


def fijar():
    return _peticion.set(_actual)


def liberar(token):
    _peticion.reset(token)


def revision():
    foto = _peticion.get(_actual)
    return foto.revision if foto else "imagen"


def ruta(rel):
    foto = _peticion.get(_actual)
    return foto.rutas.get(str(rel)) if foto else None


def empaquetar(destino, base=BASE, instante=None, *, observatorio=None):
    huellas = {}
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for nombre in sorted(ARCHIVOS):
            contenido = (base / nombre).read_bytes()
            huellas[nombre] = hashlib.sha256(contenido).hexdigest()
            z.writestr(nombre, contenido)
        meta = dict(formato=1, fecha=instante or int(time.time()), sha256=huellas)
        if observatorio is not None:
            meta.update(cortes=observatorio[0], ine_mensual=observatorio[1])
        z.writestr("publicacion.json", json.dumps(meta))
    return leer(Path(destino).read_bytes())[0]


def leer(blob):
    if len(blob) > LIMITE:
        raise ValueError("paquete excesivo")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        nombres = z.namelist()
        if len(set(nombres)) != len(nombres) or set(nombres) not in (ARCHIVOS | {"publicacion.json"},
                (ARCHIVOS - CARBURANTES) | {"publicacion.json"}):
            raise ValueError("inventario inesperado")
        if sum(i.file_size for i in z.infolist()) > 4 * LIMITE:
            raise ValueError("contenido excesivo")
        meta = json.loads(z.read("publicacion.json"))
        if meta["formato"] != 1 or not 0 < meta["fecha"] <= time.time()+300:
            raise ValueError("versión o fecha inválida")
        archivos = {}
        for nombre in set(nombres) - {"publicacion.json"}:
            b = z.read(nombre)
            if hashlib.sha256(b).hexdigest() != meta["sha256"][nombre]:
                raise ValueError("huella inválida: " + nombre)
            d = json.loads(b)
            if not isinstance(d, (dict, list)):
                raise ValueError("estructura inválida: " + nombre)
            if nombre.endswith(".geojson") and (d.get("type") != "FeatureCollection" or not isinstance(d.get("features"), list)):
                raise ValueError("GeoJSON inválido: " + nombre)
            if nombre == "ree_vivo.json" and not isinstance(d.get("estado", {}).get("demanda"), (float, int)):
                raise ValueError("demanda ausente")
            if nombre == "aemet_avisos.json" and not isinstance(d.get("intervalos"), list):
                raise ValueError("boletín sin intervalos")
            if nombre == "horarios/metro-madrid.json" and not d.get("paradas"):
                raise ValueError("horario vacío")
            archivos[nombre] = b
        return meta, archivos


def restaurar(origen):
    _, archivos = leer(Path(origen).read_bytes())
    # Una publicación antigua pudo incorporar un INE parcial. Recuperar juntos
    # datos y recibo de la última edición completa disponible en el checkout.
    recibo = "ine/_recibo_indicadores.json"
    indicadores = "ine/indicadores.json"
    if (recibo in archivos and json.loads(archivos[recibo]).get("estado") == "parcial"
            and (BASE / recibo).is_file() and (BASE / indicadores).is_file()):
        local = json.loads((BASE / recibo).read_bytes())
        if local.get("estado") == "ok" and not local.get("n_errores"):
            print("::warning::INE parcial en datos-vivos. Se parte del corte completo", local.get("generado"))
            archivos.pop(recibo)
            archivos.pop(indicadores, None)
    for nombre in archivos.keys() - DERIVADOS:
        (BASE / nombre).write_bytes(archivos[nombre])


class Foto:
    def __init__(self, archivos):
        carpeta = tempfile.mkdtemp(prefix="openinfra-")
        weakref.finalize(self, shutil.rmtree, carpeta, ignore_errors=True)
        self.rutas = {}
        for nombre, contenido in archivos.items():
            p = Path(carpeta) / nombre
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(contenido)
            self.rutas[nombre] = p


def activar(blob, directorio, persistir=True):
    global _actual, _estado
    revision = hashlib.sha256(blob).hexdigest()
    with _lock:
        if _estado["revision"] == revision:
            return False
        meta, archivos = leer(blob)
        if meta["fecha"] <= _estado.get("fecha", 0):
            return False
        # El catálogo contiene además capas estáticas o de la VM que tienen su propio ciclo.
        ids = {"aemet-zonas", "clima", "clima-provincias", "clima-temperatura", "clima-viento",
               "dgt-incidencias", "dgt-paneles", "caminos-naturales", "caminos-naturales-poi",
               "denominaciones-origen"}
        if "carburantes.geojson" in archivos:
            ids.add("carburantes")
        for k in DERIVADOS:
            base = json.loads((BASE / k).read_bytes())
            nuevo = json.loads(archivos[k])
            if k == "agregados.json":
                for clave in ("trafico", "clima", "carburantes"):
                    if clave == "carburantes" and clave not in ids:
                        continue
                    base[clave] = nuevo[clave]
                for clave in ("huellas", "huellas_bytes", "sellado"):
                    base.pop(clave, None)
            elif k == "capas.json":
                cambios = {c["id"]: c for c in nuevo["capas"] if c["id"] in ids}
                base["capas"] = [cambios.get(c["id"], c) for c in base["capas"]]
            else:
                for cid in ids & base["capas"].keys() & nuevo["capas"].keys():
                    base["capas"][cid] = nuevo["capas"][cid]
            base["fecha_publicacion_vivos"] = meta["fecha"]
            archivos[k] = json.dumps(base, ensure_ascii=False).encode()
        directorio = Path(directorio)
        directorio.mkdir(parents=True, exist_ok=True)
        from scripts import cortes_observatorio
        estado_obs, extras = cortes_observatorio.activar(meta)
        foto = Foto({**archivos, **extras})
        foto.revision = revision
        if persistir:
            tmp = directorio / "vivo.tmp"
            tmp.write_bytes(blob)
            tmp.replace(directorio / "vivo.zip")
        _actual = foto
        _estado = dict(origen="datos-vivos", revision=revision, fecha=meta["fecha"], archivos=len(archivos), observatorio=estado_obs)
        return True


def sincronizar(directorio):
    global _estado
    copia = directorio / "vivo.zip"
    if copia.exists():
        try:
            activar(copia.read_bytes(), directorio, False)
        except Exception as e:
            print("Copia local descartada:", e, flush=True)
    etag = None
    while True:
        try:
            headers = {"User-Agent": "OpenInfraES/1.0"}
            if etag:
                headers["If-None-Match"] = etag
            req = urllib.request.Request(URL, headers=headers)
            with urllib.request.urlopen(req, timeout=40) as r:
                activar(r.read(LIMITE+1), directorio)
                etag = r.headers.get("ETag")
            _estado = dict(_estado, comprobado=int(time.time()), error=None)
        except Exception as e:
            fallo = None if getattr(e, "code", None) == 304 else str(e)[:160]
            _estado = dict(_estado, comprobado=int(time.time()), error=fallo)
            if fallo:
                print("Se mantiene la última versión de datos:", e, flush=True)
        time.sleep(120)


def iniciar(volumen):
    if os.getenv("OPENINFRA_VIVOS", "1") != "0":
        threading.Thread(target=sincronizar, args=(Path(volumen)/"publicaciones",), daemon=True).start()


if __name__ == "__main__":
    import sys
    if sys.argv[1] == "restaurar":
        restaurar(sys.argv[2])
    elif sys.argv[1] == "crear":
        from scripts import cortes_observatorio as obs
        previo = Path(sys.argv[2]).with_name("anterior.zip")
        serie = leer(previo.read_bytes())[0].get("ine_mensual") if previo.is_file() else None
        cortes = obs.archivo()[0]
        meta = empaquetar(sys.argv[2], observatorio=(cortes, obs.publicar(serie)))
        print(len(meta["sha256"]), "ficheros validados")
    else:
        raise SystemExit("Usa crear o restaurar y la ruta del ZIP")
