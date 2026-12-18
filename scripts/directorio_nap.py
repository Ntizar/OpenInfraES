"""Directorio público del NAP. La clave y las URL firmadas nunca salen del servidor."""
import json
import os
import time
import threading
from functools import lru_cache
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

DATOS = Path(__file__).resolve().parents[1] / "datos"
CACHE = Path(os.getenv("DATOS", "/data")) / "directorio-nap.json"
FUENTE = "https://nap.transportes.gob.es/api/Fichero/GetList"


def normaliza(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.casefold())
                   if not unicodedata.combining(c))


def nombres(lista):
    return sorted({x["nombre"].strip() for x in lista or [] if x.get("nombre")})


def construye(catalogo, empresas):
    redes = []
    asociados = {}
    if not isinstance(empresas, list) or not empresas:
        raise ValueError("Operadores vacíos")
    for op in empresas:
        for red in op.get("conjuntosDatos") or []:
            asociados.setdefault(red["conjuntoDatoId"], []).append(op)
    for red in catalogo["conjuntosDatoDto"]:
        cid = int(red["conjuntoDatoId"])
        if cid <= 0 or not red["nombre"]:
            raise ValueError("Red sin identificar")
        archivos = [{k: f.get(k) for k in (
            "ficheroId", "tipoFicheroNombre", "numeroViajes", "numeroRutas",
            "numeroParadas", "fechaActualizacion", "fechaDesde", "fechaHasta", "validado")}
            for f in red.get("ficherosDto") or []]
        redes.append(dict(id=cid, nombre=red["nombre"], obsoleto=red.get("isObsolete"),
                          operadores=nombres((red.get("operadores") or []) + asociados.get(cid, [])),
                          modos=nombres(red.get("tiposTransporte")), regiones=nombres(red.get("regiones")),
                          archivos=archivos))
    if not redes or len({r["id"] for r in redes}) != len(redes) or not any(r["archivos"] for r in redes):
        raise ValueError("Catálogo incompleto")
    return dict(fuente=FUENTE, consulta=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                redes=redes, empresas=sorted(set(nombres(empresas)).union(*(r["operadores"] for r in redes))))


def leer():
    try:
        return json.loads(CACHE.read_text(encoding="utf8"))
    except (OSError, ValueError):
        return json.loads((DATOS / "nap_base.json").read_text(encoding="utf8"))


def refrescar():
    from scripts.nap import pide
    while True:
        try:
            d = construye(pide("Fichero/GetList"), pide("Operador"))
            anterior = leer()
            if any(len(d[k]) < .8 * len(anterior[k]) for k in ("redes", "empresas")):
                raise ValueError("Caída de cobertura")
            tmp = CACHE.with_suffix(".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf8")
            tmp.replace(CACHE)
        except (Exception, SystemExit) as exc:
            print("NAP: se conserva la copia anterior", type(exc).__name__, flush=True)
            time.sleep(1800)
        else:
            time.sleep(86400)


_lock_indice = threading.Lock()


@lru_cache(maxsize=1)
def indice():
    base = DATOS / "gtfs"
    redes = []
    for archivo in sorted((base / "lineas").glob("*.json")):
        paradas = base / "paradas" / archivo.name
        if not paradas.is_file() or not archivo.stem.isdecimal():
            continue
        p = json.loads(paradas.read_bytes())
        nombres = {k: (v[0], normaliza(v[0]), v[1:3]) for k, v in p.items() if v and v[0]}
        redes.append((int(archivo.stem), nombres, json.loads(archivo.read_bytes())))
    return redes


@lru_cache(maxsize=1)
def horarios_ruta():
    """Solo guarda las redes que publican minutos por route_id, sin extraer ficheros."""
    import tarfile
    archivo = DATOS.parent / "tp" / "indices.tar.gz"
    salida = {}
    if not archivo.exists():
        return salida
    with tarfile.open(archivo, "r|gz") as tar:
        for m in tar:
            if not m.isfile() or not re.fullmatch(r"(?:\./)?horarios/\d+\.json", m.name):
                continue
            h = json.load(tar.extractfile(m))
            exactos = {}
            for sid, filas in h.items():
                for rid, _, dias in filas:
                    if any(d and isinstance(d[0], int) and (len(d)==1 or isinstance(d[1], int)) for d in dias):
                        exactos[sid, rid] = dias
            if exactos:
                salida[int(Path(m.name).stem)] = exactos
    return salida


def horas(red, sid, rid, codigo, h):
    with _lock_indice:
        minutos = horarios_ruta().get(int(red), {}).get((sid, rid))
    if minutos:
        return [dict(dia=dia, pasos=[f"{t//60:02}:{t%60:02}" for t in valores])
                for dia, valores in zip(("laborable", "sábado", "domingo"), minutos) if valores]
    return perfiles(h, sid, codigo)


def perfiles(horarios, parada, linea):
    if not linea:
        return []
    return [dict(dia=dia, primera=f[1], ultima=f[2], frecuencia_min=f[3])
            for codigo, _, dias in horarios.get(parada, []) if codigo == linea
            for dia, f in zip(("laborable", "sábado", "domingo"), dias) if f and len(f) >= 4]


def directas(args, offset, limit):
    def patron(campo):
        s = args.get(campo)
        if not isinstance(s, str) or not 2 <= len(s.strip()) <= 100:
            raise ValueError("Indica origen y destino")
        return re.compile(r"(?<!\w)" + re.escape(normaliza(s.strip())) + r"(?!\w)")
    a, b = patron("origen"), patron("destino")
    if a.pattern == b.pattern:
        raise ValueError("Indica dos paradas diferentes")
    red = int(str(args["red"])) if "red" in args else None
    filtro = normaliza(args.get("q", "")).strip()
    catalogo = leer()
    nombres = {r["id"]: r["nombre"] for r in catalogo["redes"]}
    with _lock_indice:
        redes = indice()
    filas = []
    for cid, p, rutas in redes:
        if red is not None and red != cid:
            continue
        origenes = {k for k, (_, n, _) in p.items() if a.search(n)}
        if not origenes:
            continue
        destinos = {k for k, (_, n, _) in p.items() if b.search(n)}
        if not destinos:
            continue
        for rid, (codigo, modo, ids) in rutas.items():
            if filtro and filtro not in normaliza(f"{nombres.get(cid,'')} {codigo} {rid}"):
                continue
            inicio = None
            for i,k in enumerate(ids):
                if inicio is not None and k in destinos and k != ids[inicio]:
                    sid = ids[inicio]
                    filas.append(dict(red=cid, nombre=nombres.get(cid), ruta=rid, linea=codigo,
                                      modo=modo, origen=p[sid][0], destino=p[k][0], parada=sid,
                                      parada_destino=k, tramos=i-inicio, subida=p[sid][2], bajada=p[k][2],
                                      fuente=f"https://nap.transportes.gob.es/ConjuntoDato/Detail/{cid}"))
                    break
                if k in origenes:
                    inicio = i
    def prioridad(f):
        return (sum(normaliza(f[k]) != normaliza(args[k].strip()) for k in ("origen", "destino")), f["tramos"])
    filas.sort(key=prioridad)
    pagina = filas[offset:offset+limit]
    for cid in {r["red"] for r in pagina}:
        archivo = DATOS / "gtfs" / "horarios" / f"{cid}.json"
        h = json.loads(archivo.read_bytes()) if archivo.is_file() else {}
        for r in pagina:
            if r["red"] == cid:
                r["horarios_origen"] = horas(cid, r["parada"], r["ruta"], r["linea"], h)
    return dict(total=len(filas), resultados=pagina, offset=offset, redes_indexadas=len(redes),
                siguiente=offset+limit if offset+limit < len(filas) else None,
                aviso="Coincidencias por nombre en orden de paso. Comprueba los topónimos. Franjas por línea y parada, sin garantía de sentido, fecha ni hora exacta. Sin coincidencias no excluye variantes o transbordos.")


def consultar_lineas(args, q, offset, limit):
    cid = str(args.get("red", ""))
    if not cid.isascii() or not cid.isdecimal() or len(cid) > 7 or args.get("formato"):
        raise ValueError("Indica el identificador de red GTFS")
    base = DATOS / "gtfs"
    lineas = json.loads((base / "lineas" / (cid + ".json")).read_text())
    fichas = base / "paradas" / (cid + ".json")
    paradas = json.loads(fichas.read_bytes()) if fichas.exists() else {}
    terminos = normaliza(q).split()
    ruta = str(args.get("ruta", ""))
    filas = []
    total = 0
    for rid, (codigo, modo, ids) in lineas.items():
        if ruta and ruta != rid:
            continue
        nombres = [(paradas.get(k) or [None])[0] for k in ids]
        if terminos:
            texto = normaliza(" ".join([rid, codigo or "", *filter(None, nombres)]))
            if not all(t in texto for t in terminos):
                continue
        total += 1
        if not offset < total <= offset + limit:
            continue
        fila = dict(ruta=rid, linea=codigo, modo=modo, paradas=len(ids),
                    primera=nombres[0] if ids else None, ultima=nombres[-1] if ids else None)
        if ruta:
            archivo = base / "horarios" / (cid + ".json")
            h = json.loads(archivo.read_bytes()) if archivo.is_file() else {}
            fila["secuencia"] = [dict(id=k, nombre=n, horarios=horas(cid, k, rid, codigo, h))
                                 for k, n in zip(ids, nombres)]
        filas.append(fila)
    return dict(red=int(cid), total=total, offset=offset, resultados=filas,
                siguiente=offset+limit if offset+limit < total else None,
                fuente="https://nap.transportes.gob.es/ConjuntoDato/Detail/" + cid,
                aviso="Secuencia representativa de hasta 400 paradas. Pasos por ruta o franjas por línea según perfil de día, sin confirmación para una fecha concreta.")


def consultar(args):
    q = args.get("q", "")
    formato = args.get("formato", "")
    vista = args.get("vista", "redes")
    if (vista not in ("redes", "empresas", "lineas", "directas") or not isinstance(q, str)
            or not isinstance(formato, str) or len(q) > 160 or len(formato) > 50):
        raise ValueError("Consulta no válida")
    offset, limit = int(str(args.get("offset", 0))), int(str(args.get("limit", 10)))
    if not 0 <= offset <= 100000 or not 1 <= limit <= 50:
        raise ValueError("Paginación no válida")
    if vista == "directas":
        return directas(args, offset, min(limit, 10))
    if vista == "lineas":
        return consultar_lineas(args, q, offset, limit)
    d = leer()
    redes = d["redes"]
    formatos = sorted({f["tipoFicheroNombre"] for r in redes for f in r["archivos"] if f["tipoFicheroNombre"]})
    if formato:
        redes = [r for r in redes if any(f["tipoFicheroNombre"] == formato for f in r["archivos"])]
    if vista == "empresas":
        lista = sorted({o for r in redes for o in r["operadores"]}) if formato else d["empresas"]
        filas = [o for o in lista if normaliza(q) in normaliza(o)]
    else:
        filas = []
        for r in redes:
            cadena = " ".join([str(r["id"]), r["nombre"], *r["modos"], *r["regiones"], *r["operadores"]])
            if not all(t in normaliza(cadena) for t in normaliza(q).split()):
                continue
            filas.append(dict(r, ficha=f'https://nap.transportes.gob.es/ConjuntoDato/Detail/{r["id"]}',
                              indices=[k for k in ("lineas", "paradas", "horarios")
                                       if (DATOS / "gtfs" / k / f'{r["id"]}.json').is_file()]))
    return dict(fuente=d["fuente"], consulta=d["consulta"], formatos=formatos,
                redes=len(d["redes"]), empresas=len(d["empresas"]), total=len(filas),
                resultados=filas[offset:offset+limit], offset=offset,
                siguiente=offset+limit if offset+limit < len(filas) else None,
                aviso="GTFS RT y SIRI indican recursos declarados, sin garantía de conexión.")
