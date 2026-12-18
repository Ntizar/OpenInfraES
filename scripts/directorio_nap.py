"""Directorio público del NAP. La clave y las URL firmadas nunca salen del servidor."""
import json
import os
import time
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


def consultar_lineas(args, q, offset, limit):
    cid = str(args.get("red", ""))
    if not cid.isascii() or not cid.isdecimal() or len(cid) > 7 or args.get("formato"):
        raise ValueError("Indica el identificador de red GTFS")
    base = DATOS / "gtfs"
    lineas = json.loads((base / "lineas" / (cid + ".json")).read_text())
    paradas = json.loads((base / "paradas" / (cid + ".json")).read_text())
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
            fila["secuencia"] = [dict(id=k, nombre=n) for k, n in zip(ids, nombres)]
        filas.append(fila)
    return dict(red=int(cid), total=total, offset=offset, resultados=filas,
                siguiente=offset+limit if offset+limit < total else None,
                fuente="https://nap.transportes.gob.es/ConjuntoDato/Detail/" + cid,
                aviso="Secuencia GTFS representativa, hasta 400 paradas. No acredita trazado ni servicio para una fecha.")


def consultar(args):
    q = args.get("q", "")
    formato = args.get("formato", "")
    vista = args.get("vista", "redes")
    if (vista not in ("redes", "empresas", "lineas") or not isinstance(q, str)
            or not isinstance(formato, str) or len(q) > 160 or len(formato) > 50):
        raise ValueError("Consulta no válida")
    offset, limit = int(str(args.get("offset", 0))), int(str(args.get("limit", 10)))
    if not 0 <= offset <= 100000 or not 1 <= limit <= 50:
        raise ValueError("Paginación no válida")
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
