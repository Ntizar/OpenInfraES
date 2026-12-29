"""Ejecutar tras net.py en carpeta temporal. Solo se publican frecuencias por vía."""
import hashlib,json,math
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.sparse.csgraph import dijkstra
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree
from shapely import contains_xy
from shapely.geometry import shape
from grafo import graph,edges,heads,tails,meta,coords,xy,nodes

root=Path(__file__).resolve().parents[2]
features=json.loads((root/'datos/crtm-esm24.geojson').read_bytes())['features']
pos=np.array([coords[n] for n in nodes])
anchors={}
for f in features:
    code=f['properties']['zt84']
    if len(code)!=4:
        continue
    idx=np.flatnonzero(contains_xy(shape(f['geometry']),*pos.T))
    points=pos[idx]*[84800,111050]
    centroids,clusters=kmeans2(points,3,minit='++',seed=42,iter=30)
    anchors[code]=[(nodes[idx[j]],int(sum(clusters==k))) for k,j in enumerate(cKDTree(points).query(centroids)[1])]
assert len(anchors)==21
output={}
for origin,starts in sorted(anchors.items()):
    counts={d:Counter() for d in anchors if d!=origin}
    for start,wo in starts:
        dd,prev,_=dijkstra(graph,indices=tails[start],return_predecessors=True,min_only=True)
        for dest,c in counts.items():
            for node,wd in anchors[dest]:
                e=min(heads[node],key=lambda t:dd[t])
                assert np.isfinite(dd[e])
                path=Counter()
                while e>=0:
                    u,v,w,_=edges[e]
                    h,ref,name,_=meta[w]
                    if ref or name:
                        path[ref or name]+=math.dist(xy(*coords[u]),xy(*coords[v]))
                    e=prev[e]
                c['total']+=wo*wd
                for road,length in path.items():
                    if length>=500:
                        c[road]+=wo*wd
    for dest,c in counts.items():
        total=c.pop('total')
        output[origin+'-'+dest]={n:round(v/total,4) for n,v in c.most_common()}
Path('rutas-od.json').write_text(json.dumps(dict(sha256=hashlib.sha256(Path('madrid.pbf').read_bytes()).hexdigest(),
    fuente='© OpenStreetMap contributors · ODbL · Geofabrik Madrid 28-12-2026',pares=output),ensure_ascii=False,separators=(',',':')))
