"""Contraste por línea. Los viajeros publicados nunca son una variable explicativa."""
import json, hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.distance import cdist
from accesos import repo,inverse

PILOTS=('831','833','159','405')
DAYS=['2025-03-18','2025-03-19','2025-03-20']
TEST=['2025-11-'+d for d in ('11','12','13','18','19','20')]
OUT=repo/'historico/espacial'
def read(p):
    return json.loads(Path(p).read_bytes())

def trips(cells):
    # Normalización separada por par de distritos, incluidos internos.
    district=cells[:,2].astype(int)//10-1
    people=cells[:,3]
    target=.45*people/people.sum()+.55*cells[:,4]/cells[:,4].sum()
    seed=cdist(cells[:,:2],cells[:,:2]).astype('f')
    seed/= -4500
    np.exp(seed,out=seed)
    seed*=people[:,None]
    seed*=target
    idx=[np.flatnonzero(district==d) for d in range(21)]
    od=np.mean([[r[8] for r in read(repo/f'historico/od/{date}.json')['viajes']] for date in DAYS],axis=0)
    for k,n in enumerate(od):
        mask=np.ix_(idx[k//21],idx[k%21])
        block=seed[mask]
        seed[mask]=block*(n/block.sum())
        assert abs(seed[mask].sum()-n)<.1
    return seed,district

def access(stops,walk,limit=800):
    best={}
    for j,s in enumerate(stops):
        for i,d in walk.get(s,[]):
            if d<=limit and (i not in best or d<best[i][0]):best[i]=(d,j)
    return best

def features(s,walk,cells,seed,district):
    n=len(cells)
    rail=np.zeros((n,len(s['rail'])),bool)
    for j,stops in enumerate(s['rail'].values()):
        rail[list(access(stops,walk)),j]=True
    coverage={code:access([x for r in runs for x in r['stops']],walk) for code,runs in s['lines'].items()}
    parallel=np.zeros((n,len(coverage)),np.float32)
    for j,best in enumerate(coverage.values()):
        parallel[[i for i,(d,_) in best.items() if d<=500],j]=1
    for j,(code,runs) in enumerate(s['lines'].items()):
        if len(runs)!=2 or not coverage[code]:continue
        potential=overlap=internal=weighted=duration=0.
        for r in runs:
            best=access(r['stops'],walk)
            if not best:continue
            i=np.array(list(best))
            d,k=np.array(list(best.values())).T
            t=np.array(r['minutes'])[k]
            ride=t[None,:]-t[:,None]
            leg=(d[:,None]+d[None,:])/75
            valid=(ride>=3)&(cdist(cells[i,:2],cells[i,:2])>750)
            flow=seed[np.ix_(i,i)]*valid
            rail_alt=rail[i]@rail[i].T
            rival=parallel[i].copy()
            rival[:,j]=0
            others=rival@rival.T
            cost=leg+np.maximum(ride,0)+30/r['n']
            unit=flow*np.exp(-cost/40)/(1+.25*others+rail_alt)
            potential+=flow.sum()
            overlap+=flow[rail_alt].sum()
            internal+=flow[district[i,None]==district[None,i]].sum()
            weighted+=unit.sum()
            duration+=(cost*flow).sum()
        if potential<=0:continue
        best=coverage[code]
        ids=list(best)
        residents=cells[ids,3].sum()
        freq=sum(r['n'] for r in runs)
        length=sum(len(r['stops']) for r in runs)
        output=dict(nombre=s['names'][code],salidas=freq,paradas=length,
                    poblacion=round(residents),potencial=round(float(potential),1),
                    tren=round(float(100*overlap/potential),1),internos=round(float(100*internal/potential),1),
                    minutos=round(duration/potential,1))
        x=[np.log(freq),np.log(length),np.log1p(residents),np.log1p(potential),np.log1p(weighted),
           overlap/potential,internal/potential,np.mean(rail[ids].any(axis=1))]
        yield code,x,output,best

def fit(x,y,train):
    # Regresión logarítmica con penalización fija. Estandarización solo en entrenamiento.
    z=(x-x[train].mean(axis=0))/np.maximum(x[train].std(axis=0),1e-8)
    target=np.log1p(y[train])
    coeff=np.linalg.solve(z[train].T@z[train]+5*np.eye(z.shape[1]),z[train].T@(target-target.mean()))
    return np.maximum(0,np.expm1(z@coeff+target.mean()))

def score(y,p):
    return dict(n=len(y),mae=round(float(abs(y-p).mean()),1),wape=round(float(100*abs(y-p).sum()/y.sum()),1))

def build():
    OUT.mkdir(exist_ok=True)
    s=read('supply.json')
    walk=read('access.json')
    cells=np.load('cells.npy')
    seed,dist=trips(cells)
    observed=read('demand.json')
    codes=[]; features_all=[]; lines={}; maps={}; targets=[]
    for code,x,row,best in features(s,walk,cells,seed,dist):
        obs=observed.get(code,{})
        if not all(d in obs for d in DAYS):continue
        codes.append(code);features_all.append(x);targets.append(np.mean([obs[d] for d in DAYS]))
        row['noviembre']=round(np.mean([obs[d] for d in TEST]),1) if all(d in obs for d in TEST) else None
        lines[code]=row
        maps[code]=best
    x=np.array(features_all);y=np.array(targets)
    pilot=np.array([c in PILOTS for c in codes])
    assert pilot.sum()==4
    fold=np.random.default_rng(42).permutation(len(y))%5
    results={}
    for label,xx in [('simple',x[:,:2]),('espacial',x)]:
        pred=fit(xx,y,~pilot)
        for k in range(5):
            test=(fold==k)&~pilot
            pred[test]=fit(xx,y,(fold!=k)&~pilot)[test]
        nov=np.array([lines[c]["noviembre"] if lines[c]["noviembre"] is not None else np.nan for c in codes])
        ok=np.isfinite(nov)
        results[label]=dict(cruzada=score(y[~pilot],pred[~pilot]),reservadas=score(y[pilot],pred[pilot]),
                            noviembre=score(nov[ok],pred[ok]))
        for c,r,p in zip(codes,y,pred):
            lines[c].update(real=round(r,1),**{label:round(p,1)})
    print(results,flush=True)
    for c in PILOTS:
        print(c,lines[c])
        rows=[]
        for i,(d,_) in maps[c].items():
            x0,y0=cells[i,:2]
            lon,lat=inverse([x0-125,x0+125],[y0-125,y0+125])
            rows.append([round(lat[0],6),round(lon[0],6),round(lat[1],6),round(lon[1],6),d,round(cells[i,3],2),int(cells[i,2])])
        stops=[[s['stops'][z] for z in r['stops']] for r in s['lines'][c]]
        (OUT/f'{c}.json').write_text(json.dumps(dict(celdas=rows,paradas=stops),ensure_ascii=False,separators=(',',':')))
    hashes={f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ('b.zip','c.zip','l.zip','emt.zip','metro.json','m.pbf','barrios.json')}
    (OUT/'resumen.json').write_text(json.dumps(dict(lineas=lines,pruebas=results,reserva=PILOTS,fechas=DAYS,
        contraste=TEST,celdas=len(cells),poblacion=round(cells[:,3].sum()),sha256=hashes),ensure_ascii=False,separators=(',',':'),allow_nan=False))
if __name__=='__main__':build()
