"""Madrid sureste. Procesamiento offline con scipy, shapely, pyshp, pyproj."""
import json,math,collections,shapefile,pyproj,os
from shapely.geometry import shape,Point,LineString
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
import numpy as np
def J(f):return json.load(open(f))
if __package__:
 from .grafo import graph,edges,heads,tails,meta,coords,xy,refs,tree,nodes,ban,only
else:
 from grafo import graph,edges,heads,tails,meta,coords,xy,refs,tree,nodes,ban,only
B=['El Cañaveral','Los Cerros','Los Ahijones','Los Berrocales','Valdecarros']
P=[(-3.559,40.402),(-3.536,40.403),(-3.559,40.388),(-3.577,40.375),(-3.609,40.348)]
homes=[14000,14276,19000,22000,51656]
Z=J('historico/movilidad-madrid.json')['zonas']
A=[round(h*(2.60 if i==4 else 2.70))-(24945 if not i else 0) for i,h in enumerate(homes)]
S=J('historico/datos/estaciones.json')['estaciones']
ann=[{r[0]:r[1] for r in J(f'historico/datos/anual/{a}.json')['filas']} for a in range(2018,2025)]
st=[]
for i in [108,139,43,44,112,113,68]:
 k=f'M-{i}-0';r=S[k];st.append(dict(via=r['carretera'],pk=r['pk'],id=k,x=r['lon'],y=r['lat'],lanes=r['configurac'],imd=[a[k] for a in ann]))
for km in [17.83,19.77,25.75]:
 series=[]
 for y in range(2018,2025):
  f=next(r for r in J(f'datos/trafico-madrid-estaciones-anual/{y}.geojson')['features'] if r['properties']['carretera']=='M-45' and r['properties']['km']==km)
  series.append(f['properties']['imd'])
 x,y=f['geometry']['coordinates'];st.append(dict(via='M-45',pk=km,id=f['properties']['estacion'],x=x,y=y,lanes=None,imd=series))
def seg(k):
 u,v=edges[k][:2];return LineString([xy(*coords[u]),xy(*coords[v])])
cuts={}
for j,r in enumerate(st):
 pt=Point(xy(r['x'],r['y']))
 candidates=sorted((seg(k).distance(pt),k) for k in refs[r['via']] if abs(coords[edges[k][0]][0]-r['x'])<.035)
 d,k=candidates[0];a,b=seg(k).coords;vec=np.subtract(a,b)
 d2,k2=next((dd,l) for dd,l in candidates if np.dot(vec,np.subtract(*seg(l).coords))<0)
 print(r['via'],r['pk'],round(d),round(d2),[meta[edges[i][2]][-1] for i in (k,k2)],flush=True)
 r['orientacion']=[['E' if dx>0 else 'O','N' if dy>0 else 'S'] for idx in (k,k2) for dx,dy in [np.subtract(*list(seg(idx).coords)[::-1])]]
 r['offset']=[round(d),round(d2)];r['osm']=[meta[edges[i][2]][-1] for i in (k,k2)]
 for idx,l in enumerate((k,k2)):cuts[l]=(j,idx)
names=dict(line.strip().split('|',1) for line in open('nombres_distritos.csv') if '|' in line)
flows=collections.Counter()
for f in ['flows.json','flows19.json','flows20.json']:
 for a,b,h,v in J(f):flows[a,b,int(h)]+=v/3
dest={};transform=pyproj.Transformer.from_crs(25830,4326,always_xy=True).transform
for f in shapefile.Reader('zonificacion_distritos.shp').iterShapeRecords():
 k=f.record[0]
 if not k.startswith('28'):continue
 g=shape(f.shape.__geo_interface__);p=g.centroid
 if not g.contains(p):p=g.representative_point()
 x,y=transform(p.x,p.y)
 if -3.95<x<-3.32 and 40.22<y<40.61:
  d,i=tree.query(xy(x,y))
  if d<2500:dest[k]=nodes[i]
print('dest',len(dest),flush=True)
OD={}
for k in ['2807918','2807919']:
 hourly=[sum(v for (a,b,t),v in flows.items() if a==k and b!=a and t==h) for h in range(24)]
 total=sum(v for (a,b,t),v in flows.items() if a==k)
 OD[k]=dict(horas=list(map(round,hourly)),total=round(total),destinos=[(b,names.get(b,b),round(v)) for (a,b,h),v in flows.most_common() if a==k and b!=a and h==8 and v>=10])
def anchors(x,y):
 ds,ii=tree.query(xy(x,y),k=2000);out=[]
 for dist,i in zip(ds,ii):
  n=nodes[i]
  if all(math.dist(xy(*coords[n]),xy(*coords[m]))>550 for m in out):out.append(n)
  if len(out)==3:return out
 return out
sites=[];paths=[];turnflow=collections.Counter()
for site,p in enumerate(P):
 orig='2807918' if site==4 else '2807919'
 v=OD[orig];h=v['horas'][8];tot=v['total'];base=A[site]*2.7*.46/1.25
 area=anchors(*p);tests=[]
 for anchor in area:
  starts=tails[anchor]
  dd,prev,_=dijkstra(graph,indices=starts,return_predecessors=True,min_only=True)
  used=0;counts=np.zeros((len(st),2))
  for code,node in dest.items():
   trips=flows[orig,code,8]
   if orig==code or trips<10:continue
   end=min(heads[node],key=lambda t:dd[t])
   if not math.isfinite(dd[end]):continue
   path=[]
   while end>=0:path.append(end);end=prev[end]
   path.reverse()
   weight=base*trips/tot;used+=trips
   for edge in path:
    if edge in cuts:counts[cuts[edge]]+=weight
   for e1,e2 in zip(path,path[1:]):
    i,n,u,_=edges[e1];w=edges[e2][2];a,b=meta[u],meta[w]
    if a[0]=='motorway' and b[0]=='motorway_link' and a[1] and -3.66<coords[n][0]<-3.48 and 40.31<coords[n][1]<40.45:
     turnflow[(a[1],n)]+=weight/len(area)
   if trips/h>.035 and anchor==area[0]:
    line=LineString([coords[anchor]]+[coords[edges[e][1]] for e in path]).simplify(.00018)
    paths.append(dict(i=site,d=names.get(code,code),v=round(weight),xy=list(line.coords)))
  tests.append(dict(xy=coords[anchor],m=round(math.dist(xy(*p),xy(*coords[anchor]))),coverage=round(used/h,4),load=counts.round(1).tolist()))
 sites.append(dict(nombre=B[site],p=p,hab=A[site],pruebas=tests))
 print(B[site],[(t['m'],t['coverage']) for t in tests],flush=True)
for j,r in enumerate(st):
 r['porZona']=[round(sum(sum(t['load'][j]) for t in s['pruebas'])/len(s['pruebas'])) for s in sites]
 r['extra']=sum(r['porZona'])
 r['min']=round(sum(min(sum(t['load'][j]) for t in s['pruebas']) for s in sites))
 r['max']=round(sum(max(sum(t['load'][j]) for t in s['pruebas']) for s in sites))
 print(r['via'],r['pk'],r['extra'],r['min'],r['max'],r['porZona'])
json.dump(dict(secciones=st,ambitos=sites,od=OD,rutas=paths,salidas=[(a,coords[n],round(v)) for (a,n),v in turnflow.most_common(15)],grafo=[len(edges),len(ban),len(only)]),open('result.json','w'),ensure_ascii=False)
