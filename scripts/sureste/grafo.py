"""Grafo de arcos compartido por los generadores offline. Lee net.json en el directorio de trabajo."""
import collections,json,math
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
import numpy as np
def J(f):return json.load(open(f))
ways,turns=J('net.json')
coords={};heads=collections.defaultdict(list);tails=collections.defaultdict(list)
types={'motorway':90,'trunk':70,'primary':45,'secondary':38,'tertiary':32,'unclassified':25,'residential':20,'living_street':12}
edges=[];local=set();meta={};refs=collections.defaultdict(list)
def xy(x,y):return (x*84800,y*111050)
for wid,h,ref,name,o,lanes,pts in ways:
 meta[wid]=[h,ref,name,lanes]
 for a,b in zip(pts,pts[1:]):
  u,v=a[0],b[0];coords[u]=a[1:];coords[v]=b[1:]
  dist=math.dist(xy(*a[1:]),xy(*b[1:]))
  if not dist or u==v:continue
  if h in ['primary','secondary','tertiary','unclassified','residential']:local.update([u,v])
  for i,j in [(u,v)] if o in ('yes','true','1') else [(v,u)] if o=='-1' else [(u,v),(v,u)]:
   k=len(edges);edges.append((i,j,wid,dist*3.6/types.get(h,35)));heads[j].append(k);tails[i].append(k)
   if ref and h in ['motorway','trunk']:refs[ref].append(k)
ban=collections.defaultdict(set);only=collections.defaultdict(set)
for a,v,b,r in turns:
 if v not in coords:continue
 if r.startswith('no_') and a!=b:ban[a,v].add(b)
 if r.startswith('only_'):only[a,v].add(b)
I=[];K=[];W=[]
for k,(u,v,w,cost) in enumerate(edges):
 for l in tails[v]:
  _,end,w2,t=edges[l]
  if u==end or w2 in ban.get((w,v),()) or ((w,v) in only and w2 not in only[w,v]):continue
  I.append(k);K.append(l);W.append(t+(0 if w==w2 else 4))
graph=csr_matrix((W,(I,K)),shape=(len(edges),)*2)
from scipy.sparse.csgraph import connected_components
_,labels=connected_components(graph,directed=True,connection="strong");component=np.bincount(labels).argmax()
local={n for n in local if any(labels[e]==component for e in tails[n])}
nodes=sorted(n for n in local if heads[n] and tails[n]);tree=cKDTree([xy(*coords[n]) for n in nodes])
print('graph',len(edges),len(I),len(ban),len(only),flush=True)
