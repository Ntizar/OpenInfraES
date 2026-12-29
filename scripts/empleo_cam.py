"""Actualiza el cruce municipal CAM desde las dos descargas oficiales."""
import csv, json, hashlib, io
from pathlib import Path
from urllib.request import urlopen

URLS = ["https://datos.comunidad.madrid/dataset/3bb17a03-5689-46fa-8cea-14e09111d834/resource/e2542872-7859-4c1b-9a2a-bb2fb0ae3398/download/trabajadores-afiliados-en-alta-laboral-a-la-seguridad-social-por-ubicacion-del-centro-de-trabajo.csv", "https://datos.comunidad.madrid/dataset/ec2166a6-2988-45a1-a1bc-71450ce95c18/resource/419f7aa5-221a-4b20-9347-4f007519525e/download/afiliados-a-la-seguridad-social-por-lugar-de-residencia-y-sexo.-municipios.csv"]
def build(raw):
    result = {}
    for i, data in enumerate(raw):
        for row in csv.reader(io.StringIO(data.decode("utf-8-sig")), delimiter=";"):
            if len(row)!=8 or row[1]!="Municipios" or not row[2].isdigit() or len(row[2])!=4:
                continue
            y=int(row[0])-i
            if not 2021<=y<=2025 or (i and row[4]!="Total") or row[2][:3] in ("000","999"):
                continue
            code="28"+row[2][:3]
            rec=result.setdefault(code,{"nombre":row[3],"serie":{}})
            vals=rec["serie"].setdefault(y,[{},{}])[i]
            if row[4] in vals:
                raise ValueError(row)
            vals[row[4]]=int(row[5])
    if len(result)!=179:
        raise ValueError(len(result))
    for rec in result.values():
        for year in range(2021,2026):
            a,b=rec["serie"][year]
            if len(a)!=6 or len(b)!=1:
                raise ValueError(rec)
            rec["serie"][year]=[sum(a.values()),b["Total"]]
    return dict(fuente="Instituto de Estadística de la Comunidad de Madrid · CC BY",urls=URLS,
                sha256=[hashlib.sha256(d).hexdigest() for d in raw],municipios=result)

if __name__=="__main__":
    out=build([urlopen(url,timeout=60).read() for url in URLS])
    (Path(__file__).resolve().parents[1]/"historico/empleo-cam.json").write_text(
        json.dumps(out,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
