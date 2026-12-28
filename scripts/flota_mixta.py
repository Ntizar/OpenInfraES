"""Flota por hora. La capacidad es media por sentido, sin programación de salidas."""
from math import ceil, isfinite
from threading import BoundedSemaphore

turnos = BoundedSemaphore(2)


def optimizar(a):
    limits = [(1,50000),(.5,50),(2,60),(50,1500),(1,30),(2,50),(5,80),(0,300),
              (0,20),(1,1500),(0,20),(1,1500),(0,20),(1,1500),(0,20)]
    if not isinstance(a,list) or len(a)!=15 or any(
        type(x) not in (int,float) or not lo<=x<=hi or not isfinite(x)
        or (i not in (1,8,10,12,14) and int(x)!=x)
        for i,(x,(lo,hi)) in enumerate(zip(a,limits))):
        raise ValueError("Parámetros fuera de rango")
    if not turnos.acquire(False):
        raise ValueError("Servicio ocupado")
    try:
        return calcular(a)
    finally:
        turnos.release()


def calcular(a):
    from ortools.sat.python import cp_model
    d,km,paso,p,ratio,c,v,_,k,p2,k2,p4,k4,p6,k6=a
    tipos=[(2,p2,k2),(4,p4,k4),(6,p6,k6),(int(c),p,k)]
    ciclo=120*km/v+6
    minimo=ceil(ciclo/paso)
    # 06–22. Reparto porcentual por hora. 50% en las cuatro horas punta.
    perfil=[3,12,14,6,4,3,4,5,5,4,4,12,12,5,4,3]
    assert sum(perfil)==100
    demanda=[ceil(d*w/100*(.75 if w>=10 else .5)*ciclo/51) for w in perfil]
    if max(demanda)>5000:
        raise ValueError("Reduce la demanda o la longitud del corredor")
    def anual(x,n):
        return x*.04/(1-1.04**-n)
    costes=[330*(120*km/ciclo*t[2]+42/ratio) for t in tipos]
    def resumen(plan,compra):
        capex=600000+sum(q*t[1]*1000 for q,t in zip(compra,tipos))
        opex=90000+sum(sum(x*y for x,y in zip(row,costes)) for row in plan)
        total=opex+anual(capex-600000,8)+anual(600000,20)
        return dict(compra=compra,capex=capex,opex=opex,total=total,viaje=total/(330*d),
                    km=sum(map(sum,plan))*330*120*km/ciclo)
    solos=[]
    for i,(cap,_,_) in enumerate(tipos):
        plan=[[max(minimo,ceil(r/cap)) if j==i else 0 for j in range(4)] for r in demanda]
        solos.append(resumen(plan,[(115*max(row[j] for row in plan)+99)//100 for j in range(4)]))
    bus=[max(minimo,ceil(r/65)) for r in demanda]
    n=(115*max(bus)+99)//100
    km_bus=sum(bus)*330*120*km/ciclo
    op_bus=45000+km_bus*1.05+sum(bus)*330*38
    total_bus=op_bus+anual(n*615000,12)+anual(400000,20)
    autobus=dict(compra=[n],capex=400000+n*615000,opex=op_bus,total=total_bus,
                 km=km_bus,viaje=total_bus/(330*d))
    m=cp_model.CpModel()
    def vector():
        return [m.new_int_var(0,6000,"") for _ in tipos]
    compra=vector()
    bloques={}
    for r in sorted(set(demanda)):
        row=bloques[r]=vector()
        m.add(sum(row)>=minimo)
        m.add(sum(x*t[0] for x,t in zip(row,tipos))>=r)
        for x,y in zip(row,compra):
            m.add(115*x<=100*y)
    plan=[bloques[r] for r in demanda]
    m.minimize(sum(round(anual(t[1]*1000,8)*100)*x for t,x in zip(tipos,compra))+
               sum(round(y*100)*x for row in plan for x,y in zip(row,costes)))
    s=cp_model.CpSolver()
    s.parameters.max_time_in_seconds=1
    s.parameters.num_search_workers=1
    status=s.solve(m)
    if status not in (cp_model.FEASIBLE,cp_model.OPTIMAL):
        raise ValueError("Sin solución en el tiempo disponible")
    horas=[[s.value(x) for x in row] for row in plan]
    return dict(resumen(horas,[s.value(x) for x in compra]),horas=horas,perfil=perfil,
                autobus=autobus,solos=solos,plazas=[t[0] for t in tipos],optimo=status==cp_model.OPTIMAL)
