from base import *
from collections import Counter
import zipfile,io

DATES={'20261215':'tuesday','20261219':'saturday','20261220':'sunday'}
def sec(t):
    h,m,s=map(int,t.split(':'))
    return h*3600+m*60+s

def services(f):
    network=f.split('_de_')[1].replace('_',' ')
    z=zipfile.ZipFile(I/f)
    def read(name):
        return csv.DictReader(io.TextIOWrapper(z.open(name+'.txt'),encoding='utf-8-sig'))
    active={day:set() for day in DATES}
    for r in read('calendar'):
        for day,dow in DATES.items():
            if r['start_date']<=day<=r['end_date'] and r[dow]=='1':
                active[day].add(r['service_id'])
    for r in (read('calendar_dates') if 'calendar_dates.txt' in z.namelist() else []):
        if r['date'] in active:
            fn=active[r['date']].add if r['exception_type']=='1' else active[r['date']].discard
            fn(r['service_id'])
    routes={r['route_id']:r for r in read('routes')}
    trips={r['trip_id']:r for r in read('trips')}
    times={}
    first={}
    for r in csv.reader(io.TextIOWrapper(z.open('stop_times.txt'),encoding='utf-8-sig')):
        if r[0] in trips and r[0] not in times and r[2]:
            seq=int(r[4])
            if r[0] not in first or seq<first[r[0]][0]:first[r[0]]=(seq,r[2])
    for tid,(_,time) in first.items():times[tid]=[sec(time)]
    for day,ids in active.items():
        counts={}
        for tid,t in trips.items():
            if t['service_id'] not in ids:continue
            k=t['route_id'],t.get('direction_id','')
            counts.setdefault(k,Counter()).update(i//3600 for i in times[tid])
        print(network,day,len(counts))
        for (rid,direction),c in sorted(counts.items()):
            r=routes[rid]
            yield [network,day,r['route_short_name'],r['route_long_name'].strip(),rid,direction,sum(c.values()),*[c[h] for h in range(24)],sum(n for h,n in c.items() if h>=24)]

files=sorted(p.name for p in I.glob('GTFS_*'))
publish('gtfs','Viajes GTFS por línea, sentido y hora · GTFS', ['Red','Fecha','Línea','Recorrido','Ruta','Sentido','Total']+[f'{h:02d} h' for h in range(24)]+['24 h o más'],
    (r for f in files for r in services(f)),'CRTM · tres días de servicio de diciembre de 2026. Primer horario por trip_id de stop_times. Sin multiplicar por frequencies de EMT, que repite intervalos por expedición. No son pasos por parada ni servicios realizados. Sentido vacío si no está informado. Las horas ≥24 pertenecen al día de servicio de origen.',files)
