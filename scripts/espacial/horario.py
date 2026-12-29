"""Publicar expediciones, secuencias de paradas y trazados históricos del piloto."""
import json,zipfile,csv,io,hashlib
from pathlib import Path
src=Path('old.zip')
assert hashlib.sha256(src.read_bytes()).hexdigest()=='83eecf8d77342766abee77b736c1c782961cbc497099a7061503e558892d8b39'
z=zipfile.ZipFile(src)
def rows(name):
    with z.open(name+'.txt') as f:
        yield from csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig'))
routes={r['route_id']:r['route_short_name'] for r in rows('routes') if r['route_short_name'] in ('159','E5')}
trips={r['trip_id']:[routes[r['route_id']],r['service_id'],r['direction_id'],r['shape_id'],[]] for r in rows('trips') if r['route_id'] in routes}
def sec(t):
    h,m,s=map(int,t.split(':'))
    return h*3600+m*60+s
for r in rows('stop_times'):
    if r['trip_id'] in trips:
        trips[r['trip_id']][4].append((int(r['stop_sequence']),r['stop_id'],sec(r['arrival_time']),sec(r['departure_time'])))
shapes={t[3]:[] for t in trips.values()}
for r in rows('shapes'):
    if r['shape_id'] in shapes:shapes[r['shape_id']].append((int(r['shape_pt_sequence']),float(r['shape_pt_lat']),float(r['shape_pt_lon'])))
shapes={k:[p[1:] for p in sorted(v)] for k,v in shapes.items()}
assert all(shapes.values())
ids={p[1] for t in trips.values() for p in t[4]}
stops={r['stop_id']:[r['stop_name'],float(r['stop_lat']),float(r['stop_lon'])] for r in rows('stops') if r['stop_id'] in ids}
patterns={};runs=[]
for line,service,direction,shape,seq in trips.values():
    seq.sort()
    t=seq[0][3]
    pattern=tuple((s,a-t,b-t) for _,s,a,b in seq)
    runs.append([line,service,direction,shape,t,patterns.setdefault(pattern,len(patterns))])
out=dict(calendario=list(rows('calendar')),excepciones=list(rows('calendar_dates')),trazas=shapes,paradas=stops,patrones=list(patterns),viajes=sorted(runs))
print(len(runs),len(patterns),len(stops))
(Path(__file__).resolve().parents[2]/'historico/espacial/gtfs2023.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))
