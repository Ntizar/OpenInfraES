from territorio import *
import openpyxl
from collections import defaultdict

def mapping(k):
    result={}
    for f in json.loads((I/k).read_bytes())['features']:
        g=shapely.make_valid(shapely.geometry.shape(f['geometry']))
        code=str(f['properties']['cd_zt1172_' if k=='zt04' else 'ZT1259'])
        z=zone(g.representative_point())
        if z:
            p=next(p for p,r in zip(polys,lim) if str(r['properties']['CD_ZT84'])==z)
            if p.covers(g) or p.intersection(g).area>=.95*g.area:
                result[code]=z
    print(k,len(result))
    return result

def raw(f):
    path=I/('etapa04' if f=='EDM2004ETAPAS' else 'raw'+f)
    if not path.exists():
        book=openpyxl.load_workbook((I/f).open('rb'),read_only=True)
        with path.open('w') as stream:csv.writer(stream).writerows(book.worksheets[0].values)
    reader=rows(path.name,',')
    next(reader)
    return reader

names={str(r['properties']['CD_ZT84']):r['properties']['ZT84'] for r in lim}
names.update({f['properties']['zt84']:f['properties']['nombre'] for f in json.load(open('datos/crtm-esm24.geojson'))['features']})
m04=['Pie','Metro','Cercanías','Resto Renfe','EMT','Bus urbano municipal','Interurbano','Discrecional','Coche conductor','Coche pasajero','Moto conductor','Moto pasajero','Taxi','Otros privados','Bicicleta']
m18=['Pie','Bicicleta','Moto','Metro','Cercanías','EMT','Resto Renfe','Interurbano','Bus urbano municipal','Metro Ligero','Discrecional','Largo recorrido','Coche conductor','Coche pasajero','Taxi','Otros']
def run(year):
    old=year==2004
    k='zt04' if old else 'zt18'
    zones=mapping(k)
    e='EDM2004ETAPAS' if old else 'EDM2018XETAPAS'
    v='EDM'+str(year)+'VIAJES'
    chains=defaultdict(list)
    for r in raw(e):
        id_=r[4] if old else tuple(r[:3])
        chains[id_].append((int(r[7 if old else 3]),int(r[11 if old else 4])))
    modes=m04 if old else m18
    tp={2,3,5,6,7} if old else {4,5,6,8,9,10}
    od=defaultdict(list)
    changes=defaultdict(list)
    totals=defaultdict(list)
    missing=0
    for r in raw(v):
        a,b=[zones.get(i) for i in (r[33:35] if old else r[11:13])]
        h=int(r[15] if old else r[4][:2])
        w=float(r[-1])
        if not a or h not in range(24):continue
        if b:od[a,b,h].append(w)
        stages=chains.get(r[2] if old else tuple(r[:3]))
        if not stages:
            missing+=1
            continue
        chain=[mode for _,mode in sorted(stages)]
        public=[m for m in chain if m in tp]
        totals[a,h].append((w,w*len(chain),w if public else 0,w if len(public)>1 else 0))
        for x,y in zip(public,public[1:]):
            changes[a,modes[x-1],modes[y-1]].append(w)
    print(year,'sin etapas',missing)
    label=' · EDM '+str(year)
    note='CRTM · día laborable ponderado. ZT84 asignada con solape mínimo del 95 % de cada zona original. Se omiten celdas con menos de 10 observaciones. No sumar el subconjunto para reconstruir totales. '
    publish('od'+str(year),'Origen y destino por hora'+label,['ZT84','Origen','Destino ZT84','Destino','Hora','Muestra','Viajes estimados'],
        ([a,names[a],b,names[b],h,len(ws),round(sum(ws))] for (a,b,h),ws in sorted(od.items()) if len(ws)>=10),
        note+'Hora de salida. Viajes con ambos extremos asignados. No son aforos.',[v,k,'zt84'])
    publish('etapas'+str(year),'Viajes y etapas por hora'+label,['ZT84','Origen','Hora','Muestra','Viajes','Etapas','Con transporte público','Con varias etapas públicas'],
        ([a,names[a],h,len(ws),*[round(sum(col)) if sum(t>0 for t in col)>=10 else None for col in zip(*ws)]] for (a,h),ws in sorted(totals.items()) if len(ws)>=10),
        note+'Se usa el peso del viaje. Transporte público urbano y metropolitano. Varias etapas no prueban una validación de transbordo.',[v,e,k,'zt84'])
    publish('enlaces'+str(year),'Enlaces entre modos públicos'+label,['ZT84','Origen del viaje','Primer modo','Modo siguiente','Muestra','Enlaces estimados'],
        ([a,names[a],x,y,len(ws),round(sum(ws))] for (a,x,y),ws in sorted(changes.items()) if len(ws)>=10),
        note+'Pares consecutivos de etapas públicas del mismo viaje, omitiendo otros modos. La zona es la del inicio del viaje, no del intercambio.',[v,e,k,'zt84'])
for year in (2004,2018):run(year)
