"""Publica cortes revisados y una comparación mensual independiente del archivo."""
import base64
import csv
import gzip
import hashlib
import io
import json
import re
import time
import urllib.request
from functools import lru_cache

from historico.evaluacion import paquetes

TABLAS = ("49359", "49360", "49361")
URL = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{}.csv"


@lru_cache(maxsize=1)
def archivo():
    fichas = json.loads((paquetes.BASE / "cortes.json").read_bytes())
    salidas = {}
    for nombre in paquetes.MARCAS:
        html = (paquetes.BASE / (nombre + ".html")).read_text(encoding="utf-8")
        filas = paquetes.verificar(nombre, html)
        bloque = html.split("atob('", 1)[1].split("'", 1)[0]
        salidas[nombre + ".json"] = gzip.decompress(base64.b64decode(bloque))
        if nombre == "series":
            claves = [(t, etiqueta) for t, etiqueta, *_ in filas["ine"]]
    return fichas, salidas, claves


def descargar(tabla):
    with urllib.request.urlopen(URL.format(tabla), timeout=20) as r:
        contenido = r.read(8_000_001)
    if len(contenido) > 8_000_000:
        raise ValueError("CSV excesivo")
    return contenido


def mensual(obtener):
    valores, fuentes = {}, {}
    for tabla in TABLAS:
        bruto = obtener(tabla)
        fuentes[tabla] = dict(url=URL.format(tabla), sha256=hashlib.sha256(bruto).hexdigest())
        lector = csv.reader(io.StringIO(bruto.decode("utf-8-sig")), delimiter=";")
        if next(lector)[-3:] != ["Viajeros y tasas", "Periodo", "Total"]:
            raise ValueError("Cabecera del INE desconocida")
        for r in lector:
            if not r or r[-3] != "Viajeros transportados" or r[-2] < "2025M10":
                continue
            etiqueta = " · ".join(r[:2]) if tabla == "49361" else next(x for x in reversed(r[:-3]) if x)
            numero = r[-1].strip()
            if re.fullmatch(r"[0-9]+(?:[.][0-9]{3})*", numero):
                serie = valores.setdefault((tabla, etiqueta), {})
                if r[-2] in serie:
                    raise ValueError("Mes duplicado")
                serie[r[-2]] = int(numero.replace(".", "")) * 1000
    claves = archivo()[2]
    mes = max(valores[claves[0]])
    previo = str(int(mes[:4])-1) + mes[4:]
    filas = [[t, e, valores[t, e][mes], valores[t, e][previo]] for t, e in claves]
    return dict(mes=mes, anterior=previo, unidad="viajeros", filas=filas, fuentes=fuentes,
                comprobado=int(time.time()))


def validar(d):
    m = d["mes"]
    if (not re.fullmatch(r"[0-9]{4}M(?:0[1-9]|1[012])", m) or m < "2026M10"
            or m > time.strftime("%YM%m", time.gmtime())
            or d["anterior"] != str(int(m[:4])-1) + m[4:] or d["unidad"] != "viajeros"
            or not 0 < d["comprobado"] <= time.time()+300):
        raise ValueError("Periodo o unidad incompatible")
    if [(t, e) for t, e, *_ in d["filas"]] != archivo()[2]:
        raise ValueError("Cobertura distinta al corte revisado")
    for _, _, a, b in d["filas"]:
        if any(type(n) is not int or n < 0 or n % 1000 for n in (a, b)):
            raise ValueError("Viajeros inválidos")
    for t in TABLAS:
        fuente = d["fuentes"][t]
        if fuente["url"] != URL.format(t) or not re.fullmatch("[a-f0-9]{64}", fuente["sha256"]):
            raise ValueError("Procedencia inválida")


def publicar(anterior=None, obtener=descargar):
    if anterior:
        validar(anterior)
        if time.time() - anterior["comprobado"] < 86400:
            return anterior
    try:
        nuevo = mensual(obtener)
        validar(nuevo)
        if anterior and nuevo["mes"] < anterior["mes"]:
            raise ValueError("Retroceso del INE")
        return nuevo
    except Exception as exc:
        print("INE mensual sin renovar, se conserva el último corte:", type(exc).__name__)
        return anterior


def activar(meta):
    fichas, datos, _ = archivo()
    estado = {"cortes": fichas, "coincide": meta.get("cortes") == fichas}
    rutas = {"observatorio/" + k: v for k, v in datos.items()}
    if meta.get("ine_mensual"):
        try:
            d = meta["ine_mensual"]
            validar(d)
            rutas["observatorio/ine.json"] = json.dumps(d, ensure_ascii=False).encode()
            estado["ine"] = {k: d[k] for k in ("mes", "comprobado")}
        except (ValueError, KeyError, TypeError, IndexError):
            estado["error"] = "Serie mensual incompatible"
    rutas["observatorio/estado.json"] = json.dumps(estado, ensure_ascii=False).encode()
    return estado, rutas
