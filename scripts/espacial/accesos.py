"""Malla ETRS89 30N y accesos por red. Ejecutar en directorio de insumos."""
import json, csv, io, zipfile
from pathlib import Path
import numpy as np
from shapely import contains_xy
from shapely.geometry import shape
from scipy.spatial import cKDTree
from scipy.sparse import load_npz
from scipy.sparse.csgraph import dijkstra
from pyproj import Transformer
from red import project

repo=Path(__file__).resolve().parents[2]
inverse=Transformer.from_crs(25830,4326,always_xy=True).transform
def rows(file,name):
    with zipfile.ZipFile(file+'.zip') as z:
        yield from csv.DictReader(io.TextIOWrapper(z.open(name+'.txt'),encoding='utf-8-sig'))

def build():
    blocks=np.load('blocks.npy')
    zones=json.loads((repo/'historico/movilidad-madrid.json').read_bytes())['zonas']
    ll=inverse(*blocks[:,:2].T)
    cells=[]
    for f in json.load(open('barrios.json'))['features']:
        b=int(f['properties']['codigo'])
        pop=zones[str(7900+b//10)]['barrios'][str(b)]['serie']['2025']
        p=blocks[contains_xy(shape(f['geometry']),*ll)]
        if not len(p):raise ValueError(b)
        grid,idx=np.unique(np.floor(p[:,:2]/250),axis=0,return_inverse=True)
        people,work=[np.bincount(idx.flatten(),weights=w) for w in p[:,2:].T]
        assert people.sum()>0
        for co,n,w in zip(grid*250+125,people*pop/people.sum(),work):
            cells.append([*co,b,n,w])
    cells=np.array(cells)
    np.save('cells.npy',cells)
    print('cells, residents',len(cells),cells[:,3].sum(),flush=True)
    stops={}
    for f in 'bcl':
        for s in rows(f,'stops'):
            stops[f+s['stop_id']]=project(float(s['stop_lon']),float(s['stop_lat']))
    for f in json.load(open('metro.json'))['features']:
        stops['m'+str(f['id'])]=project(*f['geometry']['coordinates'])
    tree=cKDTree(np.load('points.npy'))
    g=load_npz('walk.npz')
    cd,ci=tree.query(cells[:,:2])
    sd,si=tree.query(list(stops.values()))
    access={}
    keys=list(stops)
    for k in range(0,len(keys),12):
        ds=dijkstra(g,indices=si[k:k+12],limit=1000)[:,ci]+cd
        for j,d in enumerate(ds,k):
            d+=sd[j]
            ok=np.where((d<=1000)&(sd[j]<=100)&(cd<=180))[0]
            access[keys[j]]=[[int(i),int(round(d[i]))] for i in ok]
    json.dump(access,open('access.json','w'))
    print('stops',len(access))
if __name__=='__main__':build()
