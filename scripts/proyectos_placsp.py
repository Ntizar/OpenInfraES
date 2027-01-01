"""Instantáneas de obras y servicios técnicos. Solo se usa el lugar de ejecución."""
import argparse
import json
import math
import re
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree as ET

if __package__:
    from .proyectos_boe import ROOT, SECTORES
else:
    from proyectos_boe import ROOT, SECTORES

FEEDS = {"643":"licitacionesPerfilesContratanteCompleto3", "1044":"PlataformasAgregadasSinMenores"}
BASE = "https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_"
SALIDA = ROOT / "proyectos-placsp.json"
ESTADOS = {"PUB":"Publicada","EV":"Evaluación","ADJ":"Adjudicación","RES":"Resuelta",
           "ANUL":"Anulada","PRE":"Anuncio previo"}
ZONAS = json.loads((ROOT / "proyectos-zonas.json").read_text(encoding="utf8"))

def expediente(e):
    p = e.find("ContractFolderStatus/ProcurementProject")
    if p is None:
        return
    cpv = [c.text for c in p.findall("RequiredCommodityClassification/ItemClassificationCode") if c.text]
    if p.findtext("TypeCode") != "3" and not any(c.startswith(("45","712","713","714","715")) for c in cpv):
        return
    titulo = e.findtext("title") or p.findtext("Name")
    if not titulo:
        return
    t = unicodedata.normalize("NFKD", titulo.lower()).encode("ascii","ignore").decode()
    sector = next((s for s,pat in SECTORES.items() if re.search(r"\b("+pat+r")\b",t)), "Otras obras y servicios")
    lugar = p.findtext("RealizedLocation/CountrySubentityCode","")
    f = e.find("ContractFolderStatus")
    estado = f.findtext("ContractFolderStatusCode","")
    fecha = datetime.fromisoformat(e.findtext("updated"))
    dato = dict(id=e.findtext("id"), fecha=fecha.date().isoformat(),
                actualizado=fecha.astimezone(timezone.utc).isoformat(), titulo=titulo, sector=sector,
                entidad=f.findtext("LocatedContractingParty/Party/PartyName/Name"),
                clave=f.findtext("ContractFolderID"), hito=ESTADOS.get(estado,estado or "Sin estado"),
                nuts=lugar, zona=ZONAS.get(lugar) or p.findtext("RealizedLocation/CountrySubentity") or lugar,
                cpv=cpv)
    importe = p.find("BudgetAmount/TaxExclusiveAmount")
    if importe is not None and importe.get("currencyID")=="EUR" and math.isfinite(float(importe.text)):
        dato.update(euros=float(importe.text), concepto="Presupuesto sin IVA")
    link = e.find("link")
    if link is not None:
        url = link.get("href","")
        if urlsplit(url).scheme=="https" and urlsplit(url).hostname:
            dato["url"]=url
    return dato

def pagina(origen, datos):
    raiz=ET.parse(origen).getroot()
    for n in raiz.iter():
        n.tag=n.tag.split("}")[-1]
    if raiz.tag!="feed" or not raiz.findall("entry"):
        raise ValueError("Sumario ATOM no válido o vacío")
    for e in raiz.findall("entry"):
        d=expediente(e)
        if d and d["id"]:
            datos[d["id"],d["actualizado"]]=d
    link=raiz.find("link[@rel='next']")
    return link.get("href") if link is not None else None

def importar(canal, datos, limite, hasta):
    prefijo=BASE+canal+"/"+FEEDS[canal]
    url=prefijo+".atom"
    vistos=set()
    for _ in range(limite):
        if not url or url in vistos:
            break
        vistos.add(url)
        with urlopen(url,timeout=60) as f:
            url=pagina(f,datos)
        if url:
            parsed=urlsplit(url)
            if parsed.hostname not in ("contrataciondelestado.es","contrataciondelsectorpublico.gob.es"):
                raise ValueError("Host de paginación inesperado")
            url="https://contrataciondelsectorpublico.gob.es"+parsed.path
            if not re.fullmatch(re.escape(prefijo)+r"_\d{8}(?:_\d+)*\.atom",url):
                raise ValueError("Paginación imprevista: "+url)
            if hasta and url[len(prefijo)+1:len(prefijo)+9]<hasta.replace("-",""):
                break

def guardar(datos):
    if not datos:
        raise ValueError("Sin registros")
    tmp=SALIDA.with_suffix(".tmp")
    tmp.write_text(json.dumps(sorted(datos.values(),key=lambda d:(d["actualizado"],d["id"]),reverse=True),
                              ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf8")
    tmp.replace(SALIDA)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--paginas",type=int,default=5)
    parser.add_argument("--hasta")
    parser.add_argument("archivos",nargs="*")
    args=parser.parse_args()
    datos={(a["id"],a["actualizado"]):a for a in json.loads(SALIDA.read_text(encoding="utf8"))} if SALIDA.exists() else {}
    for ruta in args.archivos:
        if zipfile.is_zipfile(ruta):
            with zipfile.ZipFile(ruta) as z:
                for n in z.namelist():
                    if n.endswith(".atom"):
                        with z.open(n) as f:
                            pagina(f,datos)
        else:
            pagina(ruta,datos)
    if not args.archivos:
        for canal in FEEDS:
            importar(canal,datos,args.paginas,args.hasta)
    guardar(datos)
    print(len(datos),"versiones")
