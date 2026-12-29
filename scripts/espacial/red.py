"""Build walking network and building proxies from the Madrid OSM extract."""
from pathlib import Path
import osmium, numpy as np
from pyproj import Transformer
from scipy import sparse
from scipy.sparse.csgraph import connected_components

project=Transformer.from_crs(4326,25830,always_xy=True).transform
walk=set('living_street residential unclassified pedestrian path footway steps track primary secondary tertiary service'.split())
business=set('industrial commercial retail office school university kindergarten hospital warehouse supermarket public civic hotel'.split())

class Reader(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.points={}
        self.links=[]
        self.blocks=[]
    def way(self,w):
        t=w.tags
        kind=t.get('highway')
        b=t.get('building')
        if not b and kind not in walk:return
        if len(w.nodes)<2:return
        a=w.nodes[0]
        if not (-3.90<a.lon<-3.45 and 40.29<a.lat<40.64):return
        if b and w.is_closed() and b not in ('garage','garages','roof','shed','construction','ruins'):
            x,y=project(a.lon,a.lat)
            prev=(0,0)
            area=0
            for n in w.nodes:
                p=((n.lon-a.lon)*84800,(n.lat-a.lat)*111050)
                area+=prev[0]*p[1]-prev[1]*p[0]
                prev=p
            try:levels=float(t.get('building:levels','1'))
            except ValueError:levels=1
            floor=min(abs(area)/2,30000)*min(45,max(1,levels))
            work=b in business or any(k in t for k in ('shop','office','amenity'))
            if floor>=15:self.blocks.append((x,y,0 if work else floor,floor if work else 0))
        if kind not in walk or t.get('foot',t.get('access')) in ('no','private') or t.get('sidewalk')=='no' and kind in ('primary','secondary'):return
        prev=None
        for n in w.nodes:
            if n.ref not in self.points:self.points[n.ref]=(len(self.points),n.lon,n.lat)
            idx=self.points[n.ref][0]
            if prev is not None and prev!=idx:self.links.append((prev,idx))
            prev=idx

if __name__=='__main__':
    r=Reader()
    r.apply_file('m.pbf',locations=True,idx='flex_mem')
    _,x,y=np.asarray(list(r.points.values())).T
    xy=np.column_stack(project(x,y))
    i,j=np.unique(np.sort(np.array(r.links),axis=1),axis=0).T
    dist=np.linalg.norm(xy[i]-xy[j],axis=1)
    g=sparse.csr_matrix((dist,(i,j)),shape=(len(x),len(x)))
    g=g+g.T
    _,lab=connected_components(g,directed=False)
    mask=lab==np.bincount(lab).argmax()
    sparse.save_npz('walk.npz',g[mask][:,mask])
    np.save('points.npy',xy[mask])
    np.save('blocks.npy',r.blocks)
    print(mask.sum(),len(r.blocks))
