"""Escenario de una línea unidireccional, con capacidad compartida por tramo."""
from pathlib import Path
import math
import json
from scripts.od_analisis import DIAS,NOMBRES

ROOT=Path(__file__).resolve().parents[1]/'historico'
CODIGOS=[str(7901+i) for i in range(21)]
LIMITES={'hora':(0,23,8),'actual':(1,240,45),'bordo':(1,240,22),'acceso':(0,120,10),
         'frecuencia':(1,120,10),'plazas':(1,3000,70),'cobertura':(0,100,30),'beta':(.001,.2,.04)}
SCHEMA={'type':'object','additionalProperties':False,'required':['paradas'],'properties':{
    'paradas':{'type':'array','items':{'type':'string','enum':CODIGOS},'uniqueItems':True,'minItems':2,'maxItems':8},
    'perfil':{'type':'string','enum':list(DIAS)},
    **{k:{'type':'integer' if k in ('hora','plazas') else 'number','minimum':lo,'maximum':hi,'default':v}
       for k,(lo,hi,v) in LIMITES.items()}}}

def simular(args):
    p=args.get('paradas')
    if not isinstance(p,list) or not 2<=len(p)<=8 or any(x not in CODIGOS for x in p) or len(set(p))!=len(p):
        raise ValueError('Indica de 2 a 8 distritos distintos y ordenados, códigos 7901–7921.')
    perfil=args.get('perfil','laborable')
    if not isinstance(perfil,str) or perfil not in DIAS:
        raise ValueError('Perfil desconocido')
    v={}
    for k,(lo,hi,base) in LIMITES.items():
        x=args.get(k,base)
        if type(x) not in (int,float) or not lo<=x<=hi or (k in ('hora','plazas') and type(x)!=int):
            raise ValueError(f'{k} debe estar entre {lo} y {hi}')
        v[k]=x
    zonas=json.loads((ROOT/'movilidad-madrid.json').read_bytes())['zonas']
    rutas=json.loads((ROOT/'od/rutas-od.json').read_bytes())
    ajuste=json.loads((ROOT/'od/ajuste.json').read_bytes())
    dias=[json.loads((ROOT/f'od/2025-03-{n}.json').read_bytes()) for n in DIAS[perfil]]
    nombres=[NOMBRES[CODIGOS.index(x)] for x in p]
    pares=[]
    for i,o in enumerate(p):
        z=zonas[o]
        car=z['coche']
        for j in range(i+1,len(p)):
            d=p[j]
            k=21*CODIGOS.index(o)+CODIGOS.index(d)
            obs=[x['viajes'][k][v['hora']] for x in dias]
            if None in obs:
                raise ValueError(f'Sin cobertura completa para {o} → {d}. Prueba otra hora.')
            directa=d in car and bool(z['destinos'].get(d))
            driver=car[d]/z['destinos'][d] if directa else ajuste['cuotas'][o+'-'+d]
            tp=(1-driver)*z['tp']/(z['viajes']-car['conductores'])
            share=driver+tp
            f=(j-i)/(len(p)-1)
            nuevo=v['acceso']+v['bordo']*f+v['frecuencia']/2
            actual=v['actual']*f
            pares.append(dict(i=i,j=j,origen=o,destino=d,viajes=sum(obs)/len(obs),cuota_conductor=driver,
                cuota_tp=tp,base='par EDM' if directa else 'estimación logística EDM',
                actual=actual,nuevo=nuevo,participacion=share))
    capacidad=60/v['frecuencia']*v['plazas']
    def escenario(beta):
        tramos=[0.]*(len(p)-1)
        demandas=[]
        for r in pares:
            # Alternativa nueva frente al conjunto elegible. El resto de modos permanece fijo.
            share=r['participacion']
            peso=r['cuota_tp']*math.exp(beta*(r['actual']-r['nuevo']))
            demanda=r['viajes']*v['cobertura']/100*share*peso/(share+peso)
            demandas.append(demanda)
            for k in range(r['i'],r['j']):
                tramos[k]+=demanda
        servidos=[0.]*len(tramos)
        vias={}
        total=coches=0.
        for r,q in zip(pares,demandas):
            carga=q*min(1,capacidad/max(1e-12,max(tramos[r['i']:r['j']])))
            for k in range(r['i'],r['j']):
                servidos[k]+=carga
            total+=carga
            auto=carga*r['cuota_conductor']/r['participacion']
            coches+=auto
            for via,peso in rutas['pares'][r['origen']+'-'+r['destino']].items():
                vias[via]=vias.get(via,0)+auto*peso
        return dict(beta=beta,demanda=sum(demandas),viajeros=total,vehiculos=coches,desde_tp=total-coches,
                    carga=servidos,solicitudes=tramos,vias=sorted(vias.items(),key=lambda x:-x[1]))
    central=escenario(v['beta'])
    sensibilidad=[{k:r[k] for k in ('beta','viajeros','vehiculos')} for r in
                  (escenario(v['beta']*.5),central,escenario(v['beta']*1.5))]
    return dict(**central,mae_pp=ajuste['mae_pp'],pares_ajuste=ajuste['pares'],paradas=nombres,perfil=perfil,parametros=v,capacidad=capacidad,pares=pares,
        sensibilidad=sensibilidad,fuentes=[x['url'] for x in dias],red=rutas['fuente'],
        aviso='Escenario unidireccional por hora. Cuotas basadas en EDM 2018. La captación y las rutas no están validadas con aforos. Se supone que cada conductor captado suprime un coche. No sumar vías ni interpretar como reducción neta de IMD.')
