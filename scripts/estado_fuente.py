"""Vista de procedencia sobre el catálogo activo. Nunca descarga URLs suministradas."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

import canal_datos
from scripts import huellas

RAIZ = Path(__file__).resolve().parents[1]
CFG = huellas.cargar_config(str(RAIZ))
DIRS = huellas.directorios_datos(str(RAIZ), CFG)


def web(url):
    try:
        p = urlsplit(url or "")
        if p.scheme in ("http", "https") and p.hostname and not p.username:
            return url
    except (ValueError, TypeError, AttributeError):
        pass
    return None


def resumen(cid, c, v, f):
    lic = c.get("licencia") or {}
    url = web(c.get("endpoint")) or web(f.get("url"))
    edad = c.get("edad_dias")
    vencida = c.get("caducado")
    estado = "sin verificar"
    if c.get("ttl_segundos") and edad is not None and edad >= 0 and vencida is not None:
        estado = "desactualizado" if vencida else "en plazo"
    return dict(id=cid, titulo=c.get("titulo") or v.get("etiqueta") or cid,
                organismo=c.get("organismo") or f.get("fuente") or v.get("organismo"),
                vigencia=estado, fecha_dato=c.get("fecha_dato"), fecha_descarga=c.get("fecha_descarga"),
                licencia=lic.get("estado"), con_url=bool(url), visor=bool(v), catalogo=bool(c))


@lru_cache(maxsize=512)
def digest(ruta, mtime_ns, size, inode):
    with ruta.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def integridad(fichero):
    resultado = {"estado": "sin verificar", "alcance": "archivo base de la capa"}
    if not fichero:
        return dict(resultado, motivo="Sin archivo base en el índice del visor")
    base = (RAIZ / fichero).resolve()
    if not base.is_relative_to(RAIZ / "datos"):
        return dict(resultado, estado="error", motivo="Ruta fuera de datos")
    rel = base.relative_to(RAIZ / "datos")
    ruta = canal_datos.ruta(str(rel)) or base
    try:
        stat = ruta.stat()
        resultado["bytes"] = stat.st_size
        recibo, _ = huellas.recibo_de(str(base), CFG, DIRS)
        if not recibo:
            return dict(resultado, motivo="Sin recibo asociado")
        nombre = Path(recibo).relative_to(RAIZ / "datos")
        archivo = canal_datos.ruta(str(nombre)) or Path(recibo)
        info = json.loads(archivo.read_bytes())
        resultado["recibo"] = "datos/" + nombre.as_posix()
        resultado["sellado"] = info.get("sellado")
        esperado = huellas.huella_en(info, str(base))
        if not esperado:
            return dict(resultado, motivo="Sin huella declarada para este archivo")
        real = digest(ruta, stat.st_mtime_ns, stat.st_size, stat.st_ino)
        return dict(resultado, sha256=real, sha256_recibo=esperado,
                    estado="coincide" if real == esperado else "error",
                    motivo=None if real == esperado else "SHA-256 diferente del recibo")
    except (OSError, ValueError, AttributeError):
        return dict(resultado, estado="error", motivo="Archivo o recibo inaccesible o inválido")


def consultar(m, cid=None):
    cat = m.catalogo()
    capas = cat["capas"]
    visor = {x["id"]: x for x in m.cargar_json("capas.json")["capas"]}
    fuentes = m.cargar_json("fuentes.json")["capas"]
    ids = capas.keys() | visor.keys()
    def fila(k):
        return resumen(k, capas.get(k, {}), visor.get(k, {}), fuentes.get(k, {}))
    meta = dict(revision=canal_datos.revision(), generado=cat.get("generado"))
    if cid is None:
        return dict(meta, capas=[fila(k) for k in sorted(ids)])
    if not isinstance(cid, str) or cid not in ids:
        raise KeyError("Identificador de capa desconocido")
    c, v, f = capas.get(cid, {}), visor.get(cid, {}), fuentes.get(cid, {})
    lic = c.get("licencia") or {}
    return dict(fila(cid), **meta, producto=c.get("producto"), metodo=f.get("metodo"),
                origen=f.get("origen_detalle"), cadena=f.get("cadena"), alias_de=c.get("alias_de"),
                url=web(c.get("endpoint")) or web(f.get("url")), url_fuente=web(f.get("url")),
                licencia_nombre=lic.get("nombre") or f.get("licencia"), terminos=web(lic.get("url_terminos")),
                registros=c.get("features", f.get("features")), frecuencia=c.get("frecuencia_fuente"),
                ttl_segundos=c.get("ttl_segundos"), edad_dias=c.get("edad_dias"),
                acceso_externo="sin verificar", integridad=integridad(v.get("fichero")))
