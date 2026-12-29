"""Generar desde un directorio con los insumos fijados en fuentes-contraste.json."""
import json, csv, hashlib
from collections import defaultdict
from pathlib import Path
import numpy as np
from shapely.geometry import shape
import openpyxl
from scipy.special import expit
from scipy.optimize import minimize

ROOT=Path(__file__).resolve().parents[2]
def read(p):return json.loads(Path(p).read_bytes())
def survey():
    polygons=[(f['properties']['zt84'],shape(f['geometry'])) for f in read(ROOT/'datos/crtm-esm24.geojson')['features'] if f['properties']['zt84'].startswith('79') and len(f['properties']['zt84'])==4]
    zones={}
    for f in read('zt.json')['features']:
        pt=shape(f['geometry']).representative_point()
        for code,poly in polygons:
            if poly.contains(pt):zones[f['properties']['ZT1259']]=code;break
    book=openpyxl.load_workbook(open('edm.zip','rb'),read_only=True)
    records=[]
    def mins(t):
        h,m=divmod(int(t),100)
        if not 0<=m<60 or not 0<=h<24:raise ValueError
        return h*60+m
    for r in book.worksheets[0].iter_rows(min_row=2,values_only=True):
        a,b=zones.get(r[11]),zones.get(r[12])
        if not a or not b or a==b:continue
        try:
            t=mins(r[4]); duration=(mins(r[6])-t)%1440
            wt=float(r[18]);km=float(r[16])
        except (TypeError,ValueError):continue
        if not 0<duration<=180 or not 0<km<100 or not 0<wt or not r[17]:continue
        mode=0 if r[17] in (11,12,13) else 1 if r[17] in (1,2,3,4,5,6) else 2
        fold=int(hashlib.sha256(str(r[0]).encode()).hexdigest()[:8],16)%5
        records.append([fold,int(a)-7901,int(b)-7901,int(t//60 in (7,8,9,17,18,19)),km,duration,mode,wt])
    return np.array(records)

def modal(records):
    fold,i,j,peak,km,time,mode,w=records.T
    pair=(21*i+j).astype(int)
    centres=read(ROOT/'historico/espacial/historia.json')['centros']
    def features(o,d,rush):
        x,y=np.array(centres)[o.astype(int)].T
        u,v=np.array(centres)[d.astype(int)].T
        dist=np.hypot((x-u)*84.8,(y-v)*111.05)
        return np.column_stack([np.ones(len(o)),dist,rush,np.eye(21)[o.astype(int)],np.eye(21)[d.astype(int)]])
    grid=np.arange(882)
    design=features(grid%441//21,grid%21,grid//441)
    idx=pair+441*peak.astype(int)
    preds=[];errors=[]
    for k in (0,1):
        train=(mode==k)&np.isin(fold,[1,2])
        X=design[idx[train]]
        W=w[train]/w[train].mean()
        b=np.linalg.solve((X.T*W)@X+np.eye(X.shape[1])*10,(X.T*W)@time[train])
        t=np.clip(design@b,3,180)
        preds.append(t)
        test=(mode==k)&(fold==0)
        err=abs(t[idx[test]]-time[test])
        errors.append(dict(n=int(test.sum()),mae=round(float(np.average(err,weights=w[test])),2),
                           wape=round(float(100*(err@w[test])/(time[test]@w[test])),2)))
    # Elección entre conductor y TP. El tiempo de la alternativa se estima sin usar el viaje evaluado.
    choice=np.column_stack([design[:,0],(preds[1]-preds[0])/10,design[:,1:]])
    train=(fold>=3)&(mode<2)
    X=choice[idx[train]]
    W=w[train]/w[train].mean()
    y=1-mode[train]
    def loss(b):
        a=X@b
        return float(W@(np.logaddexp(0,a)-a*y)+10*(b[1:]@b[1:])),X.T@(W*(expit(a)-y))+20*np.r_[0,b[1:]]
    fit=minimize(loss,np.zeros(X.shape[1]),jac=True,method='L-BFGS-B')
    if not fit.success:raise ValueError(fit.message)
    prob=expit(choice@fit.x)
    test=(fold==0)&(mode<2)
    def sums(v):return np.bincount(pair[test],weights=w[test]*v,minlength=441)
    mask=np.bincount(pair[test],minlength=441)>=10
    total=sums(1)[mask]
    actual=sums(1-mode[test])[mask]
    def mae(p):return round(float(100*abs(sums(p)[mask]-actual).sum()/total.sum()),2)
    report=dict(viajes=len(records),tiempos=errors,pares=int(mask.sum()),n=int(mask[pair[test]].sum()),
                mae_pp=mae(prob[idx[test]]),base_pp=mae(np.average(y,weights=W)))
    return report,{str(k):[round(float(a[k]),4) for a in (*preds,prob)] for k in grid if k%441//21!=k%21}

def traffic():
    # Calibrar escalas de referencia locales solo el 18–20. Reservar del viernes al lunes.
    folder=ROOT/'historico/od'
    paths=read(folder/'rutas-od.json')['pares']
    zones=read(ROOT/'historico/movilidad-madrid.json')['zonas']
    shares=read(folder/'ajuste.json')['cuotas']
    with open('af0',encoding='utf-8-sig') as f:
        stations={'ES'+r[0].zfill(2):r[1] for r in list(csv.reader(f,delimiter=';'))[1:]}
    obs=defaultdict(dict)
    with open('af1',encoding='utf-8-sig') as f:
        for r in list(csv.reader(f,delimiter=';'))[1:]:
            if r[2].endswith('-') and r[11].isdigit():obs[r[1],int(r[0][:2])][r[2]]=int(r[11])
    trips=[read(folder/f'2025-03-{day}.json')['viajes'] for day in range(18,25)]
    output=[]
    for id,name in stations.items():
        terms=[]
        for key,links in paths.items():
            if name not in links:continue
            o,d=key.split('-')
            z=zones[o]
            quota=z['coche'][d]/z['destinos'][d] if d in z['coche'] and z['destinos'].get(d) else shares[key]
            terms.append(((int(o)-7901)*21+int(d)-7901,quota*links[name]))
        if not terms or any(day[k][8] is None for day in trips for k,_ in terms):continue
        model=np.array([sum(day[k][8]*q for k,q in terms) for day in trips])
        if any(set(obs[id,i])!={'1-','2-'} for i in range(18,25)) or min(model)<=0:continue
        counts=np.array([sum(obs[id,i].values()) for i in range(18,25)])
        if min(counts)<=0:continue
        adjusted=model[3:]*counts[:3].sum()/model[:3].sum()
        output.append(dict(estacion=id,via=name,real=counts[3:].tolist(),modelo=adjusted.round(1).tolist(),
            wape=round(float(100*abs(counts[3:]-adjusted).sum()/counts[3:].sum()),1),
            base=round(float(100*abs(counts[3:]-counts[:3].mean()).sum()/counts[3:].sum()),1)))
    return output

if __name__=='__main__':
    sources=read(Path(__file__).with_name('fuentes-contraste.json'))
    for f,meta in sources.items():
        if hashlib.sha256(Path(f).read_bytes()).hexdigest()!=meta['sha256']:raise ValueError(f)
    report,params=modal(survey())
    roads=traffic()
    print(report,roads)
    (ROOT/'historico/espacial/contraste.json').write_text(json.dumps(dict(modal=report,pares=params,aforos=roads),ensure_ascii=False,separators=(',',':'),allow_nan=False))
