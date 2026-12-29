"""python scripts/od_oferta.py /tmp/bus.zip"""
import csv, hashlib, io, json, sys, zipfile
from pathlib import Path
from functools import lru_cache

def inside(x,y,ring):
    hit=False
    a,b=ring[-1]
    for c,d in ring:
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:
            hit=not hit
        a,b=c,d
    return hit

def polygons():
    for f in json.load(open('datos/crtm-esm24.geojson'))['features']:
        k=f['properties']['zt84']
        if len(k)!=4 or not k.startswith('79'):
            continue
        g=f['geometry']
        for p in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
            xx,yy=zip(*p[0])
            yield int(k[2:])-1,min(xx),min(yy),max(xx),max(yy),p

areas=list(polygons())
@lru_cache(None)
def district(x,y):
    for i,a,b,c,d,p in areas:
        if a<=x<=c and b<=y<=d and inside(x,y,p[0]) and not any(inside(x,y,r) for r in p[1:]):
            return i

def generate(path):
    z=zipfile.ZipFile(path)
    def rows(name):
        return csv.DictReader(io.TextIOWrapper(z.open(name+'.txt'),encoding='utf-8-sig'))
    stops={r['stop_id']:district(float(r['stop_lon']),float(r['stop_lat'])) for r in rows('stops')}
    trips={r['trip_id']:r['service_id'] for r in rows('trips')}
    calendar={r['service_id']:r for r in rows('calendar')}
    counts={k:[[0]*24 for _ in range(441)] for k in calendar}
    def count(t,seq):
        service=trips[t]
        if service not in counts:
            return
        dest=set()
        pairs={}
        for _,i,h,board,exit_ok in sorted(seq,reverse=True):
            if board:
                for j in dest:
                    if i!=j:
                        pairs[i,j]=h
            if exit_ok:
                dest.add(i)
        for (i,j),h in pairs.items():
            counts[service][21*i+j][h%24]+=1
    prev=None
    seen=set()
    seq=[]
    for r in rows('stop_times'):
        t=r['trip_id']
        if prev!=t:
            if prev:
                count(prev,seq)
            if t in seen:
                raise ValueError('GTFS sin agrupar')
            seen.add(t)
            seq=[]
            prev=t
        i=stops[r['stop_id']]
        if i is not None:
            seq.append((int(r['stop_sequence']),i,int(r['departure_time'].split(':')[0]),r['pickup_type']!='1',r['drop_off_type']!='1'))
    count(prev,seq)
    sensors={}
    for n,r in enumerate(json.load(open('historico/aforos-urbanos.json'))['datos']):
        if r['anio']==2025:
            i=district(r['lon'],r['lat'])
            if i is not None:
                sensors.setdefault(i,[]).append([r['estacion'],r['sentido']])
    out=dict(sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),calendar=calendar,
             directos={s:{i:r for i,r in enumerate(a) if sum(r)} for s,a in counts.items()},aforos=sensors)
    Path('historico/od/emt.json').write_text(json.dumps(out,separators=(',',':')))

if __name__=='__main__':
    generate(sys.argv[1])
