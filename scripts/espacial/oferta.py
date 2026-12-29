"""GTFS ordinario de EMT, estaciones por red y demanda independiente por línea."""
from accesos import rows
from collections import defaultdict, Counter
import json,csv,zipfile,io

def seconds(t):
    h,m,s=map(int,t.split(':'))
    return h*3600+m*60+s

def build():
    rail=defaultdict(set)
    for f in json.load(open('metro.json'))['features']:
        for line in (f['properties']['LINEAS'] or '').split(','):
            if line.strip():rail['M'+line.strip()].add('m'+str(f['id']))
    for f in 'cl':
        codes={t['trip_id']:t['route_id'] for t in rows(f,'trips')}
        for r in rows(f,'stop_times'):
            rail[f+codes[r['trip_id']]].add(f+r['stop_id'])
    names={r['route_id']:r['route_short_name']+' · '+r['route_long_name'] for r in rows('b','routes')}
    stops={'b'+r['stop_id']:[r['stop_name'],float(r['stop_lat']),float(r['stop_lon'])] for r in rows('b','stops')}
    trips={r['trip_id']:(r['route_id'],r['direction_id']) for r in rows('b','trips') if r['service_id'] in ('LA','LJ')}
    service=defaultdict(list)
    for r in rows('b','stop_times'):
        if r['trip_id'] in trips:
            service[r['trip_id']].append((int(r['stop_sequence']),'b'+r['stop_id'],seconds(r['departure_time'])))
    routes=defaultdict(list)
    for t,seq in service.items():
        seq.sort()
        if 28800<=seq[0][2]<32400:routes[trips[t]].append(seq)
    lines=defaultdict(list)
    for (code,direction),runs in sorted(routes.items()):
        pattern=Counter(tuple(s[1] for s in seq) for seq in runs).most_common(1)[0][0]
        seq=next(x for x in runs if tuple(s[1] for s in x)==pattern)
        lines[code].append(dict(stops=pattern,minutes=[round((s[2]-seq[0][2])/60,2) for s in seq],n=len(runs)))
    json.dump(dict(rail={k:sorted(x) for k,x in rail.items()},lines=lines,stops=stops,names=names),open('supply.json','w'))
    obs=defaultdict(dict)
    with zipfile.ZipFile('emt.zip') as z:
        for y in range(2023,2026):
            with z.open(f'{y}_dem_linea_franja.csv') as file:
                for date,line,h,n in csv.reader(io.TextIOWrapper(file,encoding='utf-8-sig'),delimiter=';'):
                    if h=='H08':obs[line][date]=int(n)
    json.dump(obs,open('demand.json','w'))
    print(len(lines),[(k,[(x['n'],len(x['stops']),x['minutes'][-1]) for x in lines[k]]) for k in ('831','833')])
if __name__=='__main__':build()
