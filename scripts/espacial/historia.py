"""Contraste con dotación comercial coetánea y ventanas de inicio de servicio."""
from collections import defaultdict
from datetime import date,timedelta
from statistics import mean
from zipfile import ZipFile
from modelo import OUT, DAYS, TEST, PILOTS, read, fit, score, access
import numpy as np
import json,re,hashlib
from pathlib import Path

fleet=defaultdict(dict)
def parse(data):
    for line in data.decode('utf-8-sig').splitlines():
        p=re.split(r'[;\s]+',line.strip())
        if len(p)!=6 or p[-2]!='8' or not p[0].isdigit():continue
        code,day,_,kind,_,count=p
        if '/' in day:day='-'.join(day.split('/')[::-1])
        fleet[code.zfill(3)][day]=(int(count),kind)

files=['202503ccr.csv','202511ccr.csv','autobusesemt2023.zip','autobusesemt2024.zip']
for f in files[:2]:parse(Path(f).read_bytes())
for f,months in zip(files[2:],[(4,5,6,11),(9,10,11)]):
    with ZipFile(f) as z:
        for m in months:parse(z.read(f'{f[-8:-4]}{m:02}ccr.csv'))
d=read('demand.json')
db=read(OUT/'resumen.json')
lines=db['lineas']
def obs(c,day):
    if day in fleet[c] and day in d.get(c,{}) and fleet[c][day][0]>0:
        return [d[c][day],fleet[c][day][0]]
def sample(c,days):
    rows=[obs(c,t) for t in days]
    if all(rows):return np.mean(rows,axis=0).tolist()
codes=[c for c in lines if sample(c,DAYS) and sample(c,TEST)]
pilot=np.array([c in PILOTS for c in codes])
assert pilot.sum()==4
fold=np.random.default_rng(42).permutation(len(codes))%5
march,nov=[np.array([sample(c,days) for c in codes]) for days in (DAYS,TEST)]
y=np.r_[march[:,0],nov[:,0]]
x=np.log(np.r_[march[:,1],nov[:,1]])[:,None]
spatial=np.array([[np.log1p(lines[c][k]) for k in ('poblacion','potencial')]+[lines[c]['tren'],lines[c]['internos']] for c in codes])
report={}
predictions=[]
for label,features in [('flota',x),('mixto',np.column_stack([x,np.tile(spatial,(2,1))]))]:
    pred=np.zeros_like(y)
    for k in range(-1,5):
        train=~pilot if k<0 else ~pilot&(fold!=k)
        test=pilot if k<0 else ~pilot&(fold==k)
        mask=np.r_[test,test]
        pred[mask]=fit(features,y,np.r_[train,np.zeros_like(train)])[mask]
    report[label]={}
    for period,rows,pp in zip(['marzo','noviembre'],[march,nov],np.split(pred,2)):
        report[label][period]={name:score(rows[m,0],pp[m]) for name,m in [('cruzada',~pilot),('reserva',pilot)]}
    predictions.append(pred)
pred,mix=predictions
data={c:dict(nombre=lines[c]['nombre'],marzo=[*march[i],pred[i],mix[i]],noviembre=[*nov[i],pred[i+len(codes)],mix[i+len(codes)]]) for i,c in enumerate(codes)}
for c,r in data.items():
    for k in ('marzo','noviembre'):r[k]=[round(float(x),2) for x in r[k]]
    r['semana']={str(i):obs(c,f'2025-03-{i}') for i in range(18,25)}
s=read('supply.json')
walk=read('access.json')
sets={c:set(access([z for run in runs for z in run['stops']],walk,400)) for c,runs in s['lines'].items()}
events=[]
for c in ['831','833']:
    start=date.fromisoformat(min(d[c]))
    pairs=[]
    for i in range(28):
        a,b=[(start+timedelta(days=i+t)).isoformat() for t in (-28,0)]
        if obs(c,b) and fleet[c][b][1]=='LA' and fleet['001'].get(a,(0,''))[1]=='LA':pairs.append((a,b))
    def complete(k):return all(obs(k,t) for pair in pairs for t in pair)
    pool=[k for k in sets if k!=c and complete(k)]
    overlap=lambda k:len(sets[c]&sets[k])/max(1,len(sets[c]))
    near=sorted([k for k in pool if overlap(k)>.05],key=lambda k:-overlap(k))[:5]
    far=[k for k in pool if not overlap(k)]
    def series(group):
        return [np.mean([np.sum([obs(k,t) for k in group],axis=0) for t in days],axis=0) for days in zip(*pairs)]
    before,after=series(near)
    base,end=series(far)
    new=np.mean([obs(c,b) for a,b in pairs],axis=0)
    events.append(dict(codigo=c,inicio=str(start),dias=pairs,vecinas=[s['names'][k] for k in near],controles=len(far),
        antes=before.tolist(),despues=after.tolist(),controlAntes=base.tolist(),controlDespues=end.tolist(),
        cambio=round(after[0]-before[0]*end[0]/base[0],1),nueva=new.tolist()))
    data[c]['apertura']={t:obs(c,t) for t in (['2023-11-14','2023-11-21'] if c=='831' else ['2024-11-12','2024-11-19'])}
# Centros ponderados por residentes y proximidad ferroviaria para el cribado OD.
from accesos import inverse
cells=np.load('cells.npy')
district=cells[:,2].astype(int)//10-1
centres=[]
rail=[]
for j in range(21):
    ids=np.where(district==j)[0]
    centres.append(inverse(*np.average(cells[ids,:2],axis=0,weights=cells[ids,3])))
    rail.append(set())
for name,stops in s['rail'].items():
    for i in access(stops,walk):
        rail[district[i]].add(name)
links={str(i*21+j):sorted(set('Cercanías' if k.startswith('c') else 'Metro ligero' if k.startswith('l') else k for k in rail[i]&rail[j])) for i in range(21) for j in range(21) if i!=j}
out=dict(centros=centres,ferroviario=links,lineas=data,pruebas=report,eventos=events,sha256={f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in files+['emt.zip']})
print(report,[(e['codigo'],len(e['dias']),e['cambio'],e['nueva']) for e in events])
(OUT/'historia.json').write_text(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))
