"""Madrid, datos abiertos CC BY 4.0. Ejecutar desde raíz con la ruta de caché."""
import csv, datetime, hashlib, io, json, pathlib, sys, urllib.request
from collections import defaultdict

DATASET = '300233-0-aforo-trafico-permanentes'
OUT = pathlib.Path('historico/aforos-urbanos.json')


def generar(cache):
    def leer(url):
        with urllib.request.urlopen(url,timeout=90) as f:
            return f.read()
    cache.mkdir(parents=True,exist_ok=True)
    metadata = cache/'catalogo.json'
    if not metadata.exists():
        metadata.write_bytes(leer('https://datos.madrid.es/api/3/action/package_show?id='+DATASET))
    recursos=json.loads(metadata.read_bytes())['result']['resources']
    fuentes={}
    def filas(r):
        url=r['url']
        path=cache/url.split('/resource/')[1].split('/')[0]
        if not path.exists():
            path.write_bytes(leer(url))
        raw=path.read_bytes()
        fuentes[url]=hashlib.sha256(raw).hexdigest()
        return csv.reader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';')
    loc=next(r for r in recursos if r['format']=='CSV' and 'sentidos de calles' in r['description'])
    rows=filas(loc)
    next(rows)
    puntos={}
    for n,via,lat,lon,sentido,orient,*_ in rows:
        if not sentido: continue
        key=('ES'+n.zfill(2),sentido)
        assert key not in puntos and orient
        puntos[key]=dict(via=via.strip(),lat=float(lat.replace(',','.')),lon=float(lon.replace(',','.')),sentido=orient)
    grupos=defaultdict(list)
    for r in recursos:
        if r['format']!='CSV' or not r['description'].endswith(('2024','2025')):continue
        rows=filas(r)
        assert next(rows)[:3]==['FDIA','FEST','FSEN']
        pares=defaultdict(dict)
        for row in rows:
            if not row or not row[0].strip():continue
            fecha,cod,s=row[:3]
            if (cod,s[:1]) not in puntos:continue
            dia=datetime.datetime.strptime(fecha,'%d/%m/%Y').date()
            assert str(dia.year)==r['description'][-4:]
            if len(row)<15 or not all(v.strip().isdigit() for v in row[3:15]):continue
            serie=pares[cod,s[0],dia]
            assert s[1] in '-=' and s[1] not in serie
            serie[s[1]]=list(map(int,row[3:15]))
        for (cod,s,dia),p in pares.items():
            if len(p)==2 and sum(p['-']) and sum(p['=']):
                grupos[cod,s,dia.year].append((dia,p['-']+p['=']))
    datos=[]
    for (cod,s,year),dias in sorted(grupos.items()):
        n=len(dias)
        assert n==len(set(d for d,_ in dias))
        perfil=[round(sum(t)/n,1) for t in zip(*(v for _,v in dias))]
        media=round(sum(sum(v) for _,v in dias)/n)
        datos.append(dict(**puntos[cod,s],estacion=cod,anio=year,dias=n,
                          media=media,perfil=perfil,meses=sorted({d.month for d,_ in dias})))
    assert len(fuentes)==25 and all(sum(d['anio']==y for d in datos)>75 for y in (2024,2025))
    temp=OUT.with_suffix('.tmp')
    temp.write_text(json.dumps(dict(sha256=fuentes,datos=datos),ensure_ascii=False,separators=(',',':')),encoding='utf8')
    temp.replace(OUT)


if __name__=='__main__':
    generar(pathlib.Path(sys.argv[1]))
