"""Ajuste logístico de cuota de conductor en pares con dato publicable de la EDM."""
import json, hashlib
import numpy as np
from pathlib import Path
from scipy.special import expit
from scipy.optimize import minimize

root=Path(__file__).resolve().parents[1]
src=root/'historico/movilidad-madrid.json'
z=json.loads(src.read_bytes())['zonas']
ids=[str(x) for x in range(7901,7922)]
rows=[]
for i,o in enumerate(ids):
    for j,d in enumerate(ids):
        if i==j:
            continue
        a=z[o]
        v=a['destinos'].get(d)
        c=a['coche'].get(d)
        rows.append((o+'-'+d,i,j,c,v,a['coche']['externos']/(a['viajes']-a['internos'])))
ix=np.array([i for i,r in enumerate(rows) if r[3] is not None and r[4]])
y=np.array([(r[3] or 0)/(r[4] or 1) for r in rows])
w=np.array([r[4] or 0 for r in rows],float)
base=np.array([r[5] for r in rows])
X=np.array([[1,*np.eye(21)[r[1]],*np.eye(21)[r[2]]] for r in rows])

def fit(ind):
    def loss(b):
        t=X[ind]@b
        return (w[ind]@(np.logaddexp(0,t)-y[ind]*t)+500*b[1:]@b[1:],
                X[ind].T@(w[ind]*(expit(t)-y[ind]))+1000*np.r_[0,b[1:]])
    r=minimize(loss,np.zeros(X.shape[1]),method='L-BFGS-B',jac=True)
    if not r.success:
        raise ValueError(r.message)
    return expit(X@r.x)

folds=np.array_split(np.random.default_rng(42).permutation(ix),5)
test=np.zeros(len(rows))
for fold in folds:
    test[fold]=fit(np.setdiff1d(ix,fold))[fold]
def mae(p):
    return round(100*np.average(abs(p[ix]-y[ix]),weights=w[ix]),2)
res=dict(sha256=hashlib.sha256(src.read_bytes()).hexdigest(),pares=len(ix),mae_pp=mae(test),
         referencia_pp=mae(base),cuotas={r[0]:round(float(v),6) for r,v in zip(rows,fit(ix))})
print(res['pares'],res['mae_pp'],res['referencia_pp'])
(root/'historico/od/ajuste.json').write_text(json.dumps(res,separators=(',',':')))
