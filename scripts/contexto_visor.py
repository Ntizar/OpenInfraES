"""Contrato del visor. Las referencias de origen y las vistas tienen cardinalidades distintas."""
import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def dinamicas():
    ruta = Path(__file__).with_name("vistas_dinamicas.json")
    return tuple(json.loads(ruta.read_text(encoding="utf-8")))


def contexto(raw, capas):
    if not isinstance(raw, dict):
        return {}
    ids = raw.get("activas")
    salida = {}
    if isinstance(ids, list):
        validas = list(dict.fromkeys(i for i in ids if isinstance(i, str) and i in capas))
        salida["activas"] = validas
        salida["desconocidas"] = len(ids) - len(validas)
    caja = raw.get("bbox")
    if (isinstance(caja, list) and len(caja) == 4 and
            all(type(n) in (float, int) and -540 <= n <= 540 for n in caja)
            and caja[0] <= caja[2] and -90 <= caja[1] <= caja[3] <= 90):
        salida["bbox"] = caja
    z = raw.get("zoom")
    if type(z) in (float, int) and 0 <= z <= 24:
        salida["zoom"] = z
    return salida


def respuesta(q, mapa, capas, registros):
    frase = unicodedata.normalize("NFKD", q.casefold()).encode("ascii","ignore").decode()
    frase = " ".join(re.findall(r"\w+", frase))
    if re.fullmatch(r"(?:(?:dime |muestrame |lista )?(?:que |cuantas |las |mis )?capas (?:tengo |hay |estan |tengo ahora |estan ahora )?(?:activas|activadas|encendidas)(?: ahora| en el (?:mapa|visor))?|que capas tengo (?:en el mapa|seleccionadas))", frase):
        if "activas" not in mapa:
            return "Necesito la selección del visor para saber qué capas están activas."
        ids = mapa["activas"]
        nombres = [capas[k].get("etiqueta") or k for k in ids]
        texto = f"Capas activas reconocidas: {len(ids)}."
        if nombres:
            texto += "\n• " + "\n• ".join(nombres)
        if mapa["desconocidas"]:
            texto += f"\nSin identificar: {mapa['desconocidas']}. Actualiza el visor."
        return texto
    if re.fullmatch(r"(?:dime )?cuantas capas (?:hay|tiene|tenemos|existen)(?: en)?(?: el)?(?: visor| mapa| openinfraes| catalogo)?(?: en total)?", frase):
        return (f"El visor ofrece {len(capas)} vistas de capa. El catálogo de procedencia "
                f"contiene {registros()} registros. Varias vistas pueden compartir una fuente. "
                "La disponibilidad de consultas depende de cada vista.")
    if frase in {"que zona estoy viendo", "cual es la extension del mapa", "que zoom tengo"} and "bbox" in mapa:
        return f"Extensión visible (oeste, sur, este, norte): {mapa['bbox']}. Zoom: {mapa.get('zoom', 'desconocido')}."
    return None


def coordenadas(cuerpo):
    valores = []
    for campo, limite in (("lat", 90), ("lon", 180)):
        n = cuerpo.get(campo)
        if n is not None:
            if isinstance(n, bool):
                raise ValueError
            n = float(n)
            if not math.isfinite(n) or abs(n) > limite:
                raise ValueError
        valores.append(n)
    return valores
