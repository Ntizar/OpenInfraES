"""Cribado distrital de Madrid. Escenarios, sin identificación de viajeros."""
import json
import math
from functools import lru_cache
from statistics import mean
from scripts.od_analisis import DIAS,NOMBRES,ROOT

CODES=[str(7901+i) for i in range(21)]
SCHEMA={'type':'object','additionalProperties':False,'properties':{
    'perfil':{'type':'string','enum':list(DIAS)},'hora':{'type':'integer','minimum':0,'maximum':23},
    'origen':{'type':'string','enum':CODES},'destino':{'type':'string','enum':CODES},
    'objetivo':{'type':'string','enum':['coches','viajeros','eficiencia']},
    'cobertura':{'type':'integer','minimum':0,'maximum':100},
    'intervalo':{'type':'integer','minimum':3,'maximum':60},
    'max_buses':{'type':'integer','minimum':1,'maximum':200},
    'sin_directo':{'type':'boolean'},'calibrar':{'type':'boolean'},
    'linea':{'type':'string','maxLength':48}}}
NOTE=('Madrid capital · marzo 2025. Cribado hipotético con EDM 2018, geometría y oferta de referencia 2026. '
      'Los modos son supuestos y las cadenas son cotas independientes. Sin inferencia individual, capacidad viaria ni reducción validada de IMD.')

@lru_cache(maxsize=16)
def read(path):
    return json.loads((ROOT/'historico'/path).read_bytes())

def history(name):
    db=read('espacial/historia.json')
    ids=[k for k,r in db['lineas'].items() if r['nombre'].split(' · ')[0].upper()==name.strip().upper()]
    if not ids and name in ('831','833','405'):ids=[name]
    if len(ids)!=1:raise ValueError('Usa el nombre comercial de una línea disponible, por ejemplo BR1.')
    c=ids[0]
    from scripts.contraste import error_pct
    errores={k:error_pct(db['lineas'][c][k][0],db['lineas'][c][k][3]) for k in ('marzo','noviembre')}
    return dict(error_mixto_pct=errores,**db['lineas'][c],pruebas=db['pruebas'],columnas=['viajes','buses','modelo_flota','modelo_mixto'],
        evento=next((e for e in db['eventos'] if e['codigo']==c),None),
        aviso='EMT 08–09 h. Marzo 18–20 y noviembre 11–13 y 18–20 de 2025. Semana y apertura en pares viajes, buses. Dotación real comercial, sin equivalencia con frecuencia. Modelo mixto con geometría posterior. Cambios en vecinas ajustados por control, sin atribución causal.')

def run(args):
    if not isinstance(args,dict) or set(args)-SCHEMA['properties'].keys():raise ValueError('Parámetros desconocidos')
    for k,v in args.items():
        spec=SCHEMA['properties'][k]
        if spec['type']=='boolean':
            if type(v)!=bool:raise ValueError(k)
        elif spec['type']=='integer':
            if type(v)!=int or not spec['minimum']<=v<=spec['maximum']:raise ValueError(k)
        elif type(v)!=str or len(v)>48 or ('enum' in spec and v not in spec['enum']):raise ValueError(k)
    if 'linea' in args:
        if len(args)>1:raise ValueError('Consulta el histórico usando solo linea')
        return history(args['linea'])
    perfil=args.get('perfil','laborable')
    h=args.get('hora',8)
    cover=args.get('cobertura',30)/100
    objective=args.get('objetivo','coches')
    starts=args.get('origen')
    ends=args.get('destino')
    if ends and (not starts or starts==ends):raise ValueError('Selecciona dos distritos distintos')
    dates=DIAS[perfil]
    days=[read(f'od/2025-03-{n}.json')['viajes'] for n in dates]
    zones=read('movilidad-madrid.json')['zonas']
    fleet=read('od/emt.json')['directos']
    geo=read('espacial/historia.json')
    contrast=read('espacial/contraste.json')
    calibrated=args.get('calibrar',False)
    services=['SA'] if perfil=='sabado' else ['FE'] if perfil=='domingo' else ['LA','VV' if perfil=='viernes' else 'LJ']
    def flow(i,j,t):
        vals=[day[i*21+j][t] for day in days]
        return None if None in vals else mean(vals)
    def direction(i,j,km):
        q=flow(i,j,h)
        if q is None:return
        key=str(i*21+j)
        bus=sum(fleet[s].get(key,[0]*24)[h] for s in services)
        rail=geo['ferroviario'][key]
        z=zones[CODES[i]]
        dest=CODES[j]
        driver=(z['coche'][dest]/z['destinos'][dest] if dest in z['coche'] and z['destinos'].get(dest)
                else read('od/ajuste.json')['cuotas'][CODES[i]+'-'+dest])
        transit=(1-driver)*z['tp']/(z['viajes']-z['coche']['conductores'])
        mins_car,mins_tp,conditional=contrast['pares'][str(i*21+j+441*int(h in (7,8,9,17,18,19)))]
        if calibrated:
            pool=driver+transit
            driver,transit=pool*conditional,pool*(1-conditional)
        residual=1-driver-transit
        # Ponderaciones ilustrativas. Siempre existe la alternativa con transbordo.
        weights={'EMT':math.sqrt(bus),'Metro':3*any(m.startswith('M') for m in rail),
                 'Cercanías':2*('Cercanías' in rail),'Otro TP':1}
        modes={k:q*transit*w/sum(weights.values()) for k,w in weights.items()}
        walk=math.exp(-km/1.6)
        bike=.12*math.exp(-km/8)
        modes.update({'Conductor':q*driver,'A pie':q*residual*walk,'Bici':q*residual*bike,
                      'Otros':q*residual*(1-walk-bike)})
        return dict(viajes=q,emt=bus,tren=rail,modos=modes,minutos_edm=[mins_car,mins_tp],cuota_condicional=conditional)
    def propose(i,j):
        a,b=[geo['centros'][x] for x in (i,j)]
        km=max(.5,1.3*math.hypot((a[0]-b[0])*84.8,(a[1]-b[1])*111.05))
        dirs=[direction(i,j,km),direction(j,i,km)]
        if not all(dirs) or (args.get("sin_directo") and any(r["emt"] for r in dirs)):return
        options=[]
        for interval in ([args['intervalo']] if 'intervalo' in args else [5,10,15,20,30]):
            ride=km*60/20
            buses=math.ceil((ride*2+10)/interval)
            if buses>args.get("max_buses",200):continue
            capacity=70*60/interval
            loads=[]
            for row in dirs:
                # Comparación de tiempo generalizado frente a cada modo de procedencia.
                times={'EMT':km*60/16+10+min(30,30/max(1,row['emt'])),
                       'Metro':km*60/32+15,'Cercanías':km*60/40+21,
                       'Otro TP':km*60/17+23,'Conductor':km*60/25+9}
                if calibrated:
                    times={k:row['minutos_edm'][0 if k=='Conductor' else 1] for k in times}
                new=ride+10+interval/2
                take={k:cover*row['modos'][k]/(1+math.exp(.06*(new-t))) for k,t in times.items()}
                ratio=min(1,capacity/max(1e-8,sum(take.values())))
                loads.append({k:v*ratio for k,v in take.items()})
            pax=sum(sum(r.values()) for r in loads)
            cars=sum(r['Conductor'] for r in loads)
            options.append(dict(intervalo=interval,flota=buses,viajeros=pax,coches=cars,eficiencia=pax/buses,captacion=loads))
        if not options:return
        best=max(options,key=lambda r:(r[objective],-r['flota']))
        return dict(origen=NOMBRES[i],destino=NOMBRES[j],ids=[i,j],km=km,sentidos=dirs,opciones=options,**best)
    candidates=[]
    for i,c in enumerate(CODES):
        if starts and starts!=c:continue
        for j,d in enumerate(CODES):
            if (not starts and j<=i) or i==j or (ends and ends!=d):continue
            r=propose(i,j)
            if r:candidates.append(r)
    if not candidates:raise ValueError('Sin pares completos y viables con estos filtros')
    candidates.sort(key=lambda r:-r[objective])
    best=candidates[0]
    i,j=best['ids']
    chains=[]
    if h<=16:
        for k in range(21):
            if k in (i,j):continue
            limits=[]
            for day in days:
                values=[day[i*21+j][h],day[j*21+k][h+4],day[k*21+i][h+7]]
                if None in values:break
                limits.append(min(values))
            if len(limits)==len(days):chains.append([NOMBRES[k],mean(limits)])
    paths=read('od/rutas-od.json')['pares']
    roads={}
    for (a,b),load in zip([(i,j),(j,i)],best['captacion']):
        for road,frac in paths[CODES[a]+'-'+CODES[b]].items():
            roads[road]=roads.get(road,0)+frac*load['Conductor']
    counts=[{k:r[k] for k in ['via','estacion','sentido','media']} for r in read('aforos-urbanos.json')['datos']
            if r['anio']==2025 and r['via'] in dict(sorted(roads.items(),key=lambda r:-r[1])[:10])]
    fields=['origen','destino','ids','viajeros','coches','eficiencia','intervalo','flota']
    return dict(calibrar=calibrated,validacion=contrast['modal'],error_captacion=None,max_buses=args.get("max_buses",200),sin_directo=args.get("sin_directo",False),perfil=perfil,hora=h,cobertura=cover*100,objetivo=objective,evaluados=len(candidates),
        ranking=[{k:r[k] for k in fields} for r in candidates[:10]],seleccion=best,
        cadenas=sorted(chains,key=lambda r:-r[1])[:5],vias=sorted(roads.items(),key=lambda r:-r[1])[:10],
        aforos=counts[:12],aviso=NOTE)
