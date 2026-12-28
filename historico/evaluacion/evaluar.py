"""Evalúa accesos, cambios de parada y servicios alimentadores. Todas las hipótesis en params.json."""
import json,math,functools,numpy as np,pandas as pd
from ortools.sat.python import cp_model
P=json.load(open('params.json'))
m,s=json.load(open('ms.json'))
M=pd.DataFrame(m,columns='lon lat ine municipio provincia ccaa poblacion'.split())
S=pd.DataFrame(s,columns='lon lat id parada'.split())
sn=np.loadtxt('snap.txt')
M['enlace_km']=sn[:len(m)]
S['enlace_km']=sn[len(m):]
z=pd.read_csv('zonas.csv',sep='|',dtype=str)
# Una zona repartida entre varios municipios se distribuye por población.
# Si hay varias zonas para el mismo INE se elige la de más secciones.
z=z.groupby(['municipio_ine','municipio_mitma']).size().reset_index(name='n').sort_values(['n','municipio_mitma']).drop_duplicates('municipio_ine',keep='last')
M['zona']=M.ine.map(z.set_index('municipio_ine').municipio_mitma)
od=pd.read_csv('od.csv',dtype={'origen':str,'destino':str})
o=od[(od.origen!=od.destino)&(od.destino!='externo')].groupby('origen')[['viajes','pkm','punta']].sum()
M['peso']=M.poblacion/M.groupby('zona').poblacion.transform('sum')
for col in o:M[col]=M.zona.map(o[col])*M.peso
r=pd.read_csv('routes.txt',sep=' ',names=['i','tipo','j','min','km'])
for u,tag in [(0,'base'),(1,'alt')]:
    a=r[r.tipo==u].set_index('i')
    for col in ['j','min','km']:M[tag+col]=a[col]
    M[tag+'nombre']=M[tag+'j'].map(S.parada)
    M[tag+'enlace']=M[tag+'j'].map(S.enlace_km)
M['apta']=(M.enlace_km<=3)&(M.baseenlace<=3)&M.basemin.notna()
M['Q']=M.viajes.fillna(0)*P['captacion']
H=P['anos'];rate=P['descuento'];D=P['dias']
def ann(x,h=H):return h if x==0 else (1-(1+x)**(-h))/x
def irr(cost,b):
    if b<=0 or cost<=0:return None
    lo=-.8;hi=1.
    while ann(hi)*b>cost:hi*=2
    for _ in range(60):
        mid=(lo+hi)/2
        if ann(mid)*b>cost:lo=mid
        else:hi=mid
    return 100*hi
def changes(close):
    if close:
        x=pd.DataFrame(dict(i=M.index,j=M.basej,newmin=M.altmin,newkm=M.altkm)).dropna()
        x=x[M.altenlace.reindex(x.index)<=3]
        result=S.copy()
    else:
        x=r[r.tipo==2].rename(columns={'min':'newmin','km':'newkm'}).copy()
        x=x[x.j.map(M.enlace_km)<=3]
        result=M[['ine','municipio','lon','lat','provincia','enlace_km']].copy()
    x=x[x.i.map(M.apta)].copy()
    x['j']=x.j.astype(int)
    x['t']=x.i.map(M.basemin)-x.newmin
    x['dist']=x.i.map(M.basekm)-x.newkm
    x['res']=x.i.map(M.poblacion)
    x['cruce']=x.res*((x.i.map(M.basemin)<=30)!=(x.newmin<=30))
    x['diez']=x.res*(x.t.abs()>=10)
    x['viajes_dia']=x.i.map(M.Q)
    x['sin_od']=x.res*x.i.map(M.viajes.isna())
    x['horas']=x.viajes_dia*D*x.t/60
    x['tCO2']=x.viajes_dia*D*x.dist*P['coche_g_pkm']/1e6
    cols=['res','cruce','diez','viajes_dia','sin_od','horas','tCO2']
    result=result.join(x.groupby('j')[cols].sum()).fillna({k:0 for k in cols})
    cap=P['cierre_capex'] if close else P['estacion_capex']
    fixed=P['cierre_ahorro'] if close else -P['estacion_opex']
    cost=cap+(0 if close else P['obra_t']*P['carbono_t'])
    benefit=result.horas*P['valor_hora']+result.tCO2*P['carbono_t']
    result['capital']=cap;result['saldo_anual']=fixed+benefit
    result['VAN']=ann(rate)*result.saldo_anual-cost
    result['TIR_pct']=[irr(cost,b) for b in result.saldo_anual]
    result['CO2_neto_30']=result.tCO2*H-(0 if close else P['obra_t'])
    result['captacion_equilibrio_pct']=100*P['captacion']*(cost/ann(rate)-fixed)/benefit.replace(0,np.nan)
    result['evaluado']=(result.enlace_km<=3)&(result.res>0)&(result.sin_od==0)
    result.loc[~result.evaluado,['VAN','TIR_pct','captacion_equilibrio_pct','CO2_neto_30','saldo_anual']]=np.nan
    result.to_csv(('cierres' if close else 'aperturas')+'.csv',index=False,float_format='%.5f')
    print(close,result.evaluado.sum(),(result.cruce>0).sum(),result.nlargest(4,'cruce').iloc[:,:10].to_string(index=False))
changes(False);changes(True)
@functools.lru_cache(None)
def fleet(peak,cycles,km10):
    # Una salida cada hora y sentido durante 12 h. Las unidades tardan cycles horas en volver a salir.
    km=km10/10*24*D
    choices=P['flota']
    costs=[round(100*(cycles*(cap/ann(rate,10)+fixed)+km*(var+kwh*P['energia_eur_kwh']))) for name,seats,cap,fixed,kwh,var in choices]
    model=cp_model.CpModel()
    ns=[model.new_int_var(0,math.ceil(peak/(1-P['reserva'])),name) for name,*_ in choices]
    model.add(sum(n*v[1] for n,v in zip(ns,choices))>=math.ceil(peak/(1-P['reserva'])))
    model.minimize(sum(c*n for c,n in zip(costs,ns)))
    solver=cp_model.CpSolver();solver.parameters.num_search_workers=1;solver.parameters.random_seed=1
    assert solver.solve(model)==cp_model.OPTIMAL
    counts=[solver.value(n) for n in ns]
    def pack(q):
        capital=sum(v[2]*cycles*n for n,v in zip(q,choices))
        op=sum((cycles*v[3]+km*(v[5]+v[4]*P['energia_eur_kwh']))*n for n,v in zip(q,choices))
        co=sum(km*n*(v[4]*P['red_g_kwh'] if v[4] else P['bus_g_km']) for n,v in zip(q,choices))/1e6
        return capital,op,co,capital/ann(rate,10)+op
    bus=[0]*(len(ns)-1)+[math.ceil(peak/(choices[-1][1]*(1-P['reserva'])))]
    return [n*cycles for n in counts]+list(pack(counts))+list(pack(bus))
rows=[]
for i,x in M[M.apta&(M.Q>0)&(M.basekm>0)].iterrows():
    peak=math.ceil(max(x.punta*P['captacion'],x.Q/12))
    cycles=math.ceil((2*x.basemin+P['espera_min'])/60)
    rows.append([i,peak,cycles]+fleet(peak,cycles,max(1,round(x.basekm*10))))
R=pd.DataFrame(rows,columns=['i','punta_dimension','ciclo_h']+[v[0] for v in P['flota']]+['CAPEX','OPEX','CO2','anual','CAPEX_bus','OPEX_bus','CO2_bus','anual_bus']).set_index('i')
M=M.join(R)
M['eur_viaje']=M.anual/(M.Q*D);M['eur_pkm']=M.eur_viaje/M.basekm
M['VAN_vs_bus']=(M.anual_bus-M.anual+(M.CO2_bus-M.CO2)*P['carbono_t'])*ann(rate)
M.to_csv('accesos.csv',index=False,float_format='%.6f')
print('rutas, fiables, flota, OD',M.basemin.count(),M.apta.sum(),len(R),M.viajes.count())
print(M[M.apta].groupby(M.basemin>30).poblacion.agg(['count','sum']))
