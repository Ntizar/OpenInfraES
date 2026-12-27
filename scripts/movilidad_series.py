"""Desde raíz, python scripts/movilidad_series.py DIR. Solo agregados en historico/."""
import csv, gzip, hashlib, io, json, sys, zipfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.request import urlretrieve
import openpyxl

ROOT = Path('historico')
DATES = ['20240514','20240519','20250513']
TEL = 'https://movilidad-opendata.mitma.es/estudios_basicos/por-distritos/viajes/ficheros-diarios/'
EMT = 'https://datos.emtmadrid.es/dataset/29b27217-429f-44a0-a90a-2db7f13529b6/resource/'
URLS = dict(crt='https://www.arcgis.com/sharing/rest/content/items/a7210254c4514a19a51b1617cfd61f75/data',
            emb=EMT+'07622d4b-6c64-43ea-a398-69134d6128bc/download/2026demdialineafranjaanual.csv',
            emz=EMT+'2cb506b7-d236-4ef2-8c4a-71ccd5bfa9a3/download/2019_2025_dem_linea_franja.zip')
for date in DATES:
    URLS[date+'.gz'] = TEL+date[:4]+'-'+date[4:6]+'/'+date+'_Viajes_distritos.csv.gz'


def save(key, data):
    path = ROOT/('serie-'+key+'.json')
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    tmp.replace(path)
    print(key,path.stat().st_size,flush=True)


def telefonia(path, date):
    od = defaultdict(Counter)
    with gzip.open(path) as f:
        assert next(f).split(b'|')[13] == b'viajes'
        for line in f:
            if b'|28' not in line: continue
            r = line.split(b'|')
            if not (r[2].startswith(b'28') and r[3].startswith(b'28')): continue
            assert r[0].decode()==date and float(r[13])>=0
            od[r[2].decode()][r[3].decode()] += float(r[13])
    assert len(od)>50
    save(date,{a:{b:round(v,3) for b,v in dest.items()} for a,dest in od.items()})


def demanda(folder):
    book = openpyxl.load_workbook(io.BytesIO((folder/'crt').read_bytes()),read_only=True,data_only=True)
    data = {}
    for typ, start in [('mensual',3),('diaria',2)]:
        for r in book[typ].iter_rows(min_row=3,values_only=True):
            if not r[1]: continue
            k = f'{r[1]}-{r[2]:02}' if start==3 else r[1].date().isoformat()
            assert k not in data
            data[k]=[None if n is None else round(n) for n in r[start:start+4]]
    assert len(data)>1400
    save('crtm',data)
    lines = defaultdict(lambda:defaultdict(Counter))
    with zipfile.ZipFile(folder/'emz') as z:
        for file in [z.open(n) for n in z.namelist()]+[open(folder/'emb','rb')]:
            with io.TextIOWrapper(file,encoding='utf-8-sig') as stream:
                rows=csv.reader(stream,delimiter=';')
                assert next(rows)==['Fecha','Linea','Franja','TotalViajeros']
                for date,line,h,n in rows:
                    assert len(date)==10 and h[0] in ('H','M') and int(n)>=0
                    lines[date[:4]][line][date[5:7]]+=int(n)
                    lines[date[:4]][line][h]+=int(n)
    for year,vals in lines.items():
        save('emt-'+year,vals)


def encuesta(folder):
    from estudios_movilidad import URLS as edm, features
    from shapely.geometry import shape
    for name,key in [('viajes.xlsx','viajes'),('geom','zonas')]:
        p=folder/name
        if not p.exists(): urlretrieve(edm[key],p)
        assert hashlib.sha256(p.read_bytes()).hexdigest()==json.loads((ROOT/'movilidad-madrid.json').read_bytes())['sha256'][key]
    geo={f['properties']['zt84']:shape(f['geometry']).buffer(0) for f in features('datos/crtm-esm24.geojson')}
    ids={}
    for f in features(folder/'geom'):
        g=shape(f['geometry']).buffer(0)
        k,=[i for i,h in geo.items() if h.contains(g.representative_point())]
        assert geo[k].intersection(g).area>=.95*g.area
        ids[f['properties']['ZT1259']]=k
    cells=defaultdict(Counter)
    for r in openpyxl.load_workbook(folder/'viajes.xlsx',read_only=True).active.iter_rows(min_row=2,values_only=True):
        a,b=ids.get(r[11]),ids.get(r[12])
        if not a or not b: continue
        mode,reason,w=r[17],r[15],r[18]
        hour=int(str(r[4])[:2])
        for key in ['total','modo'+str(mode),'motivo'+str(reason),'hora'+str(hour)]+(['publico'] if mode in range(1,7) else []):
            cells[key,a,b]['n']+=1
            cells[key,a,b]['v']+=w
    out=defaultdict(lambda:defaultdict(dict))
    for (key,a,b),c in cells.items():
        if c['n']>=10:out[key][a][b]=[round(c['v']),c['n']]
    assert len(out['total'])==84
    save('edm',out)



def compactar():
    def read(key):
        return json.loads((ROOT/('serie-'+key+'.json')).read_bytes())
    zona=json.loads((ROOT/'movilidad-madrid.json').read_bytes())['zonas']
    def district(k):
        if not k.isdigit():return None
        code=k[3:] if k.startswith('28079') else k[:5]
        return code if code in zona and not code.startswith('999') else None
    days={}
    for date in DATES:
        sums=defaultdict(Counter)
        for a,row in read(date).items():
            for b,n in row.items():
                x,y=district(a),district(b)
                if x and y:sums[x][y]+=n
        assert len(sums)==71
        days[date]={x:{y:round(n) for y,n in row.items()} for x,row in sums.items()}
    save('telefonia',days)
    for year in range(2019,2027):
        lineas=read('emt-'+str(year))
        for line,row in lineas.items():
            assert sum(n for k,n in row.items() if k.startswith(('H','M')))==sum(n for k,n in row.items() if not k.startswith(('H','M')))
    for date in DATES:(ROOT/('serie-'+date+'.json')).unlink()


if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True,parents=True)
    for k,url in URLS.items():
        if not (folder/k).exists():urlretrieve(url,folder/k)
    for d in DATES:telefonia(folder/(d+'.gz'),d)
    demanda(folder)
    encuesta(folder)
    save('fuentes',{k:dict(url=u,sha256=hashlib.sha256((folder/k).read_bytes()).hexdigest()) for k,u in URLS.items()})
    compactar()
