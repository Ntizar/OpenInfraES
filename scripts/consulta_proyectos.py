"""Consulta paginada de la misma selección que usa proyectos.html."""
import json
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLECCIONES = {"placsp":"proyectos-placsp.json", "boe":"proyectos.json", "radar":"proyectos-radar.json"}

def normal(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii","ignore").decode()

def consultar(args):
    fuente = args.get("fuente","placsp")
    inicio = max(0,int(args.get("inicio",0)))
    limite = min(25,max(1,int(args.get("limite",10))))
    q = normal(args.get("buscar","").strip())
    grupos = {}
    filas = json.loads((ROOT / COLECCIONES[fuente]).read_text(encoding="utf8"))
    for h in sorted(filas,key=lambda x:x["fecha"],reverse=True):
        clave = (h["entidad"],h["clave"]) if fuente=="boe" and h.get("clave") else h["id"]
        grupos.setdefault(clave,[]).append(h)
    resultados = []
    for grupo in grupos.values():
        h = grupo[0]
        if any(args.get(k) and args[k]!=h.get(k) for k in ("nuts","sector","hito")):
            continue
        if q and not any(q in normal(" ".join(map(str,x.values()))) for x in grupo):
            continue
        url = h.get("url") if fuente=="placsp" else "https://www.boe.es/diario_boe/txt.php?id="+h["id"]
        resultados.append(dict(h,url=url,versiones=len(grupo)))
    return dict(fuente=fuente,total=len(resultados),inicio=inicio,
                resultados=resultados[inicio:inicio+limite])
