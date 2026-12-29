"""Indicadores del catálogo de la revisión servida, sin abrir geometrías."""
import json
from functools import lru_cache
from pathlib import Path

def resumen(doc):
    capas = doc["capas"]
    if not capas or len(capas) != doc["total"]:
        raise ValueError("Total de catálogo incoherente")
    ids = {v["alias_de"] if v.get("alias_de") in capas else k for k,v in capas.items()}
    licencias = dict(si=0, no=0, pendiente=0)
    for v in capas.values():
        licencias[v["licencia"]["estado"]] += 1
    return dict(esquema=1, generado=doc["generado"],
                publicacion_vivos=doc.get("fecha_publicacion_vivos"),
                entradas=len(capas), sin_alias=len(ids),
                objetos=sum(capas[k].get("features") or 0 for k in ids),
                sin_recuento=sum(capas[k].get("features") is None for k in ids),
                organismos=len({v["organismo"] for v in capas.values() if v.get("organismo")}),
                licencias=licencias,
                caducadas_al_generar=sum(bool(v.get("caducado")) for v in capas.values()))

@lru_cache(maxsize=3)
def leer(ruta, revision):
    return resumen(json.loads(Path(ruta).read_bytes()))

def guardar(doc, carpeta):
    path = Path(carpeta) / "status.json"
    path.write_text(json.dumps(resumen(doc),ensure_ascii=False,indent=2)+"\n", encoding="utf-8")

if __name__=="__main__":
    base=Path(__file__).resolve().parents[1]/"datos"
    guardar(json.loads((base/"catalogo.json").read_bytes()),base)

def incidencias(doc):
    """Distinción entre fecha del producto y fecha del último acceso."""
    from scripts.catalogo import vigencia
    resultados=[]
    for clave,c in doc["capas"].items():
        ttl=c.get("ttl_segundos")
        dias,vence=vigencia(c.get("fecha_dato"),c.get("fecha_descarga"),ttl) if ttl else (None,None)
        licencia=c["licencia"]["estado"]
        if not vence and licencia=="si":
            continue
        resultados.append(dict(id=clave,organismo=c["organismo"],fecha_dato=c.get("fecha_dato"),
            fecha_descarga=c.get("fecha_descarga"),edad_dias=dias,ttl_segundos=ttl,
            caducado=vence,licencia=licencia,terminos=c["licencia"].get("url_terminos")))
    return dict(generado=doc["generado"],incidencias=resultados,
                caducadas=sum(bool(c["caducado"]) for c in resultados),
                pendientes=sum(c["licencia"]=="pendiente" for c in resultados),
                restringidas=sum(c["licencia"]=="no" for c in resultados))
