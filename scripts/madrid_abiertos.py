"""Reproduce las ediciones indicadas desde CSV oficiales. Ejecutar desde la raíz."""
import csv, io, json, urllib.request, datetime
from pathlib import Path
from collections import defaultdict
try:
    from .publicar_geojson import publicar, atomico
except ImportError:
    from publicar_geojson import publicar, atomico

D = Path('datos')
CSV = {
 'carga':('208072-0-carga-descarga',1,'2026-11-30','Carga y descarga · Madrid'),
 'pmr':('208083-0-estacionamiento-pmr',1,'2026-09-04','Reservas PMR · Madrid'),
 'acusticos':('202539-0-semaforos-avisadores',2,'2026-11','Avisadores acústicos fijos · Madrid'),
 'demanda':('900011-0-semaforos-avisadores-once',0,'2026-11','Avisadores acústicos a demanda · Madrid'),
 'ornamentales':('300159-0-inventario-hidraulicas',0,'2025','Instalaciones ornamentales en vías · Madrid 2025'),
 'parques':('300151-0-iho',13,'2017','Instalaciones ornamentales en parques · Madrid 2017'),
 'bici':('300321-0-aforos-peatones-bicicletas',24,'2022','Aforos ciclistas · Madrid 2022'),
 'peatones':('300321-0-aforos-peatones-bicicletas',None,'2023','Aforos peatonales · Madrid 2023'),
 'tanques':('300641-0-tanques-tormentas',1,'Ficha de julio de 2026','Tanques de tormenta · Madrid'),
}

def rows(raw):
    try: s = raw.decode('utf-8-sig')
    except UnicodeDecodeError: s = raw.decode('cp1252',errors='replace')
    reader = csv.reader(io.StringIO(s),delimiter=';')
    next(reader)
    return (r for r in reader if r and any(r))

def coord(s):
    s=s.strip().replace(',','.')
    if s.count('.')>1:
        a,b=s.split('.',1)
        s=a+'.'+b.replace('.','')
    return round(float(s),6)

def points(k, raw):
    counts=defaultdict(dict)
    for r in rows(raw):
        if k in ('bici','peatones'):
            if not r[3].isdigit() or not all(r[-2:]): continue
            key=(coord(r[-1]),coord(r[-2]),r[2])
            counts[key][(r[0].split()[0],r[1])]=int(r[3])
            continue
        if k=='tanques':
            yield coord(r[8]),coord(r[9]),dict(nombre=r[1],volumen_m3=int(r[2]),construccion=r[3],vaciado=r[4],cauce=r[5],distrito=r[11].strip())
            continue
        if k in ('carga','pmr'):
            x,y=r[-2:]
            p=dict(calle=r[-9],barrio=r[-10],plazas=r[-5],metros=r[-4])
        elif k in ('acusticos','demanda'):
            x,y=r[-2:]
            p=dict(id=r[2],cruce=r[3],distrito=r[1])
        elif k=='parques':
            x,y=r[12:14]
            p=dict(nombre=r[0],distrito=r[7])
        else:
            x,y=r[17:19]
            p=dict(nombre=r[2],distrito=r[3],volumen_m3=r[6])
        if x and y and 'Error' not in (x,y): yield coord(x),coord(y),p
    for (x,y,sensor),values in counts.items():
        yield x,y,dict(sensor=sensor,horas=len(values),media_horaria=round(sum(values.values())/len(values),2))

def build(fetch,source):
    fichas={}
    receipt=D/'madrid-abiertos_recibo.json'
    previous=json.loads(receipt.read_text(encoding='utf8')) if receipt.exists() else {}
    for k,(dataset,n,date,title) in CSV.items():
        resources=source(dataset)
        item=next(i for i in resources if i['format']=='CSV' and
            (str(n) == i['name'].split('-')[1] if n is not None else 'peatones. 2023' in i['description']))
        url=item['url']
        prior=previous.get('mad-'+k,{})
        if prior.get('fecha_dato')==date and prior.get('url')!=url:
            raise ValueError('Revisar edición y fecha antes de sustituir '+url)
        features=[]
        for x,y,p in points(k,fetch(url)):
            if -3.91<x<-3.48 and 40.30<y<40.65:
                features.append(dict(type='Feature',geometry=dict(type='Point',coordinates=[x,y]),properties=p))
        if not features: raise ValueError(url)
        cid='mad-'+k
        path=D/(cid+'.geojson')
        content=json.dumps(dict(type='FeatureCollection',features=features),ensure_ascii=False,separators=(',',':'))
        if len(content.encode())>3000000: raise ValueError('Trocear '+cid)
        method='Media por detector y coordenada, solo horas con conteo numérico. No equivale a viajeros únicos ni a una media anual.' if k in ('bici','peatones') else 'CSV municipal. Coordenadas declaradas en Madrid, redondeadas a seis decimales.'
        fichas[cid]=dict(capa=cid,titulo=title,fuente='Ayuntamiento de Madrid · Datos abiertos',editor='Ayuntamiento de Madrid',licencia='Reutilización con atribución al Ayuntamiento de Madrid',url=url,metodo=method,fecha_dato=date,actualizado=date,descargado=datetime.date.today().isoformat(),features=len(features),bytes=len(content.encode('utf8')),origen='descarga',origen_txt='CSV')
        publicar(path, D/(cid+'_recibo.json'), features, fichas[cid], compacto=True)
        print(cid,len(features),path.stat().st_size)
    atomico(receipt, json.dumps(fichas,ensure_ascii=False,indent=2).encode('utf8'))

if __name__=='__main__':
    def download(url):
        with urllib.request.urlopen(url,timeout=120) as r: return r.read()
    build(download,lambda key:json.loads(download('https://datos.madrid.es/api/3/action/package_show?id='+key))['result']['resources'])
