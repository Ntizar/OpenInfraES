"""Reservas rurales agrupadas. Padrón INE 2025 y centroides de datos/municipios/{28,39}.geojson."""
import math
from functools import lru_cache
from threading import BoundedSemaphore

ZONAS = {"Buitrago":[[28027,"Buitrago del Lozoya",2034,-3.62677,40.98874],[28001,"Acebeda, La",70,-3.6347,41.09341],[28024,"Braojos",233,-3.6597,41.06002],[28064,"Gascones",252,-3.67352,41.03539],[28070,"Horcajo de la Sierra-Aoslos",219,-3.58121,41.07974],[28078,"Madarcos",69,-3.57217,41.04193],[28114,"Piñuécar-Gandullas",183,-3.5992,41.02986],[28126,"Robregordo",79,-3.60578,41.12331],[28138,"Serna del Monte, La",110,-3.62275,41.03735],[28143,"Somosierra",93,-3.5692,41.142],[28182,"Villavieja del Lozoya",332,-3.70228,41.02846],[28069,"Hiruela, La",88,-3.45502,41.06903],[28088,"Montejo de la Sierra",404,-3.51056,41.09148],[28117,"Prádena del Rincón",146,-3.50988,41.03955],[28071,"Horcajuelo de la Sierra",104,-3.54306,41.09096],[28118,"Puebla de la Sierra",98,-3.4516,41.00465]],"Lozoya":[[28076,"Lozoya",598,-3.78455,40.96255],[28120,"Rascafría",1704,-3.89573,40.8637],[28003,"Alameda del Valle",267,-3.85019,40.9201],[28112,"Pinilla del Valle",200,-3.83117,40.9374],[28063,"Gargantilla del Lozoya y Pinilla de Buitrago",396,-3.70367,40.9668],[28097,"Navarredonda y San Mamés",163,-3.72871,41.00532],[28062,"Garganta de los Montes",441,-3.68439,40.92886],[28034,"Canencia",475,-3.76095,40.89338]],"Torrelaguna":[[28151,"Torrelaguna",5081,-3.54719,40.82369],[28153,"Torremocha de Jarama",1157,-3.50047,40.83497],[28121,"Redueña",288,-3.5933,40.81592],[28107,"Patones",617,-3.48399,40.88257],[28168,"Vellón, El",2281,-3.56096,40.76941]],"La Cabrera":[[28030,"Cabrera, La",2889,-3.61281,40.86362],[28028,"Bustarviejo",2870,-3.72741,40.8413],[28094,"Navalafuente",1693,-3.6769,40.81682],[28901,"Lozoyuela-Navas-Sieteiglesias",1468,-3.62158,40.91624],[28029,"Cabanillas de la Sierra",961,-3.63408,40.82632],[28158,"Valdemanco",1097,-3.66552,40.86278],[28169,"Venturada",2622,-3.62236,40.79813],[28016,"Atazar, El",110,-3.46545,40.9404],[28039,"Cervera de Buitrago",165,-3.52396,40.91655],[28021,"Berrueco, El",795,-3.55787,40.88204],[28902,"Puentes Viejas",759,-3.56082,40.97853],[28020,"Berzosa del Lozoya",242,-3.52665,40.97395],[28124,"Robledillo de la Jara",118,-3.5208,40.94755]],"Selaya":[[39082,"Selaya",1868,-3.76662,43.20185],[39098,"Villacarriedo",1670,-3.83303,43.22274],[39081,"Saro",480,-3.8023,43.26347],[39100,"Villafufre",1022,-3.88424,43.26365],[39097,"Vega de Pas",776,-3.76499,43.14873],[39071,"San Pedro del Romeral",432,-3.82834,43.11706]],"Liérganes":[[39037,"Liérganes",2365,-3.76342,43.33645],[39045,"Miera",397,-3.71836,43.28562],[39072,"San Roque de Riomiera",333,-3.71803,43.21793],[39048,"Penagos",2253,-3.81421,43.33262]],"Puente Viesgo":[[39056,"Puente Viesgo",2893,-3.97982,43.29467],[39019,"Castañeda",3290,-3.92856,43.31777],[39026,"Corvera de Toranzo",2204,-3.95367,43.21061],[39039,"Luena",600,-3.90118,43.10678],[39078,"Santiurde de Toranzo",1726,-3.91574,43.2294],[39074,"Santa María de Cayón",9538,-3.84916,43.30065]],"Rincón":[[28027,"Buitrago del Lozoya",2034,-3.62677,40.98874],[28069,"Hiruela, La",88,-3.45502,41.06903],[28088,"Montejo de la Sierra",404,-3.51056,41.09148],[28117,"Prádena del Rincón",146,-3.50988,41.03955],[28071,"Horcajuelo de la Sierra",104,-3.54306,41.09096],[28118,"Puebla de la Sierra",98,-3.4516,41.00465]],"Pisueña":[[39082,"Selaya",1868,-3.76662,43.20185],[39098,"Villacarriedo",1670,-3.83303,43.22274],[39081,"Saro",480,-3.8023,43.26347],[39100,"Villafufre",1022,-3.88424,43.26365]]}
turno = BoundedSemaphore(2)


def distancia(p,q):
    lat=math.radians((p[4]+q[4])/2)
    return round(1350*111.2*math.hypot((p[3]-q[3])*math.cos(lat),p[4]-q[4]))


def agrupar(puntos, cargas):
    from ortools.constraint_solver import pywrapcp as cp, routing_enums_pb2 as enums
    nodos=[0]
    pesos=[0]
    for i,c in enumerate(cargas,1):
        while c:
            nodos.append(i)
            pesos.append(min(c,8))
            c-=pesos[-1]
    if len(nodos)==1:
        return []
    matriz=[[distancia(puntos[i],puntos[j]) for j in nodos] for i in nodos]
    tiempos=[[math.ceil(m*60/35000)+ (2 if i else 0) for m in row] for i,row in enumerate(matriz)]
    n=len(nodos)
    manager=cp.RoutingIndexManager(n,n-1,0)
    model=cp.RoutingModel(manager)
    model.SetArcCostEvaluatorOfAllVehicles(model.RegisterTransitMatrix(matriz))
    model.SetFixedCostOfAllVehicles(200000)
    model.AddDimensionWithVehicleCapacity(model.RegisterUnaryTransitVector(pesos),0,[8]*(n-1),True,"plazas")
    model.AddDimension(model.RegisterTransitMatrix(tiempos),0,110,True,"min")
    params=cp.DefaultRoutingSearchParameters()
    params.first_solution_strategy=enums.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION
    params.time_limit.FromMilliseconds(350)
    sol=model.SolveWithParameters(params)
    if not sol:
        raise ValueError("No se obtuvo una ruta en 110 min por vuelta. Revisa las reservas.")
    rutas=[]
    for v in range(n-1):
        i=model.Start(v)
        camino=[0]
        while not model.IsEnd(i):
            i=sol.Value(model.NextVar(i))
            camino.append(manager.IndexToNode(i))
        if len(camino)>2:
            pares=list(zip(camino,camino[1:]))
            rutas.append(dict(paradas=[[puntos[nodos[j]][1],pesos[j]] for j in camino[1:-1]],
                              metros=sum(matriz[a][b] for a,b in pares),
                              minutos=sum(tiempos[a][b] for a,b in pares)))
    return rutas


def rural(args):
    if not isinstance(args,dict) or not isinstance(args.get("zona"),str) or args["zona"] not in ZONAS:
        raise ValueError("Zona incorrecta")
    z=args["zona"]
    datos=ZONAS[z]
    tasa=args.get("tasa",10)
    if type(tasa)!=int or tasa not in (4,5,10,20):
        raise ValueError("Tasa incorrecta")
    reservas=args.get("reservas",[(p[2]*tasa+500)//1000 for p in datos[1:]])
    if (not isinstance(reservas,list) or len(reservas)!=len(datos)-1 or
            any(type(n)!=int or n<0 for n in reservas) or not 1<=sum(reservas)<=500):
        raise ValueError("Indica entre 1 y 500 personas en total, con enteros por municipio.")
    if not turno.acquire(False):
        raise ValueError("Servicio ocupado")
    try:
        return planificar(z,tuple(reservas))
    finally:
        turno.release()


@lru_cache(maxsize=64)
def planificar(z,reservas):
    datos=ZONAS[z]
    primero=[round(n*.6) for n in reservas]
    olas=[agrupar(datos,primero),agrupar(datos,[n-m for n,m in zip(reservas,primero)])]
    activos=max(map(len,olas))
    compra=activos+math.ceil(activos*.15)
    km=2*sum(r["metros"] for ola in olas for r in ola)*300/1000
    viajes=600*sum(reservas)
    def coste(auto):
        # Equipo y base por zona. Turnos partidos equivalentes a 8 h por activo y día.
        capex=40000+compra*(190000 if auto else 65000)
        opex=36000+compra*4500+km*(.43 if auto else .32)+2400*(42*math.ceil(activos/5) if auto else 28*activos)
        anual=opex+capex*.04/(1-1.04**-8)
        return dict(capex=capex,opex=round(opex),anual=round(anual),precio=round(anual/viajes,2),
                    brecha=round(anual-2*viajes))
    return dict(olas=olas,activos=activos,compra=compra,km=round(km),viajes=viajes,
                convencional=coste(False),autonomo=coste(True),reservas=list(reservas))
