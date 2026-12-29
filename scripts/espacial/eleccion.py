"""EDM 2018. Solo se publican agregados. Ejecutar junto a edm.zip y zt.json."""
from collections import defaultdict, Counter
from pathlib import Path
import math,json
PRIVATE=['Más caro','Difícil aparcar','Tarda más','Evitar atascos','Menos cómodo','No le gusta el coche','Contamina más','Otros']
PUBLIC=['Mala combinación','Sin servicio','Falta de información','Necesita el vehículo para gestiones','Tarda más','Más caro','Menos cómodo','No le gusta el TP','Circunstancias personales','Destino cercano','Prefiere caminar o bicicleta','Otros']
OUT=Path(__file__).resolve().parents[2]/'historico/espacial/eleccion.json'

def source():
    from contraste import read, ROOT, shape, openpyxl, hashlib
    for f,meta in read(Path(__file__).with_name('fuentes-contraste.json')).items():
        if f in ('edm.zip','zt.json') and hashlib.sha256(Path(f).read_bytes()).hexdigest()!=meta['sha256']:
            raise ValueError(f)
    polygons=[(f['properties']['zt84'],shape(f['geometry'])) for f in read(ROOT/'datos/crtm-esm24.geojson')['features'] if f['properties']['zt84'].startswith('79') and len(f['properties']['zt84'])==4]
    zones={}
    for f in read('zt.json')['features']:
        pt=shape(f['geometry']).representative_point()
        for code,poly in polygons:
            if poly.contains(pt):zones[f['properties']['ZT1259']]=code;break
    book=openpyxl.load_workbook(open('edm.zip','rb'),read_only=True)
    for r in book.worksheets[0].iter_rows(min_row=2,values_only=True):
        a,b=zones.get(r[11]),zones.get(r[12])
        if a and b and a!=b:yield [a,b,r[8],r[9],r[10],r[15],r[17],r[18],r[0],r[1]]

def tp(r):return r[6] in range(1,7)
def car(r):return r[6] in (11,12,13)

def stats(rows):
    if len(rows)<30:return None
    homes=defaultdict(lambda:[0.,0.])
    for r in rows:
        homes[r[8]][0]+=r[7]
        homes[r[8]][1]+=r[7]*tp(r)
    n=len(homes)
    if n<20:return None
    total=sum(r[7] for r in rows)
    share=sum(r[7] for r in rows if tp(r))/total
    se=math.sqrt(n/(n-1)*sum((y-share*x)**2 for x,y in homes.values()))/total
    return dict(n=len(rows),hogares=n,viajes=round(total),tp=round(100*share,2),
        margen=round(196*se,2) if 0<share<1 else None,
        conductor=round(100*sum(r[7] for r in rows if car(r))/total,2))

def reason(rows,test,index,labels):
    answers=[r for r in rows if test(r) and r[index] in range(1,len(labels)+1)]
    count=Counter(r[index] for r in answers)
    weights=Counter()
    for r in answers:weights[r[index]]+=r[7]
    parking=round(100*weights[2]/sum(weights.values()),3) if index==3 and count[2]>=10 and len(answers)>=30 else None
    return dict(n=len(answers),aparcamiento=parking,motivos=[[labels[k-1],round(100*v/sum(weights.values()),1)]
           for k,v in weights.most_common() if count[k]>=10 and len(answers)>=30][:3])

def build(data):
    groups=defaultdict(list)
    people=defaultdict(set)
    for r in data:
        if r[2] not in (1,2) or not r[7] or r[7]<=0:continue
        groups[r[0]].append(r)
        groups['total'].append(r)
        if r[2]==1 and (tp(r) or car(r)):
            people[r[8],r[9]].add('tp' if tp(r) else 'car')
    result={}
    for k,rows in groups.items():
        yes=[r for r in rows if r[2]==1]
        no=[r for r in rows if r[2]==2]
        result[k]=dict(con=stats(yes),sin=stats(no),trabajo=stats([r for r in yes if r[5] in (2,3)]),
            resto=stats([r for r in yes if r[5] not in (2,3)]),
            evita_coche=reason(yes,tp,3,PRIVATE),evita_tp=reason(yes,car,4,PUBLIC))
    result['diario']=dict(conductores=sum('car' in v for v in people.values()),ambos=sum(len(v)==2 for v in people.values()))
    OUT.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))
if __name__=='__main__':build(source())
