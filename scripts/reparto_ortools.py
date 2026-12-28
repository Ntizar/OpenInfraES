"""Reparto capacitado con depósito común (nodo 0). Google OR-Tools, Apache-2.0."""
from math import radians, sin, cos, asin, sqrt
from threading import BoundedSemaphore

_turnos = BoundedSemaphore(2)


def distancia(p, q):
    a, b = map(radians, p)
    c, d = map(radians, q)
    h = sin((a-c)/2)**2 + cos(a)*cos(c)*sin((b-d)/2)**2
    return round(12742000 * asin(sqrt(min(1, h))))


def resolver(args):
    def lista(x, lo, hi, minimo=1):
        return isinstance(x, list) and lo <= len(x) <= hi and all(
            type(v) is int and minimo <= v <= 100_000_000 for v in x)

    cargas, caps = args.get("cargas"), args.get("capacidades")
    if not lista(cargas, 1, 100) or not lista(caps, 1, 20):
        raise ValueError("Se requieren 1–100 cargas y 1–20 capacidades enteras positivas.")
    n = len(cargas)+1
    m, puntos = args.get("metros"), args.get("puntos")
    if m is not None:
        if not isinstance(m, list) or len(m) != n or not all(
                lista(row, n, n, 0) and row[i] == 0 for i, row in enumerate(m)):
            raise ValueError("Matriz en metros enteros no negativos, con depósito y diagonal cero.")
        fuente = "Matriz aportada en metros"
    else:
        if not isinstance(puntos, list) or len(puntos) != n or not all(
                isinstance(p, list) and len(p) == 2 and
                all(type(v) in (float, int) and abs(v) <= lim for v, lim in zip(p, (90, 180)))
                for p in puntos):
            raise ValueError("Indica [latitud,longitud] del depósito y después de cada entrega.")
        m = [[distancia(p, q) for q in puntos] for p in puntos]
        fuente = "Distancia geodésica aproximada, sin red viaria"
    if sum(cargas) > sum(caps) or max(cargas) > max(caps):
        raise ValueError("Capacidad insuficiente para atender todas las entregas.")
    if not _turnos.acquire(False):
        raise ValueError("Optimizador ocupado. Reintenta en unos segundos.")
    try:
        return _rutas(m, [0]+cargas, caps, fuente)
    finally:
        _turnos.release()


def _rutas(m, cargas, caps, fuente):
    from ortools.constraint_solver import pywrapcp as cp, routing_enums_pb2 as enums
    manager = cp.RoutingIndexManager(len(m), len(caps), 0)
    model = cp.RoutingModel(manager)
    model.SetArcCostEvaluatorOfAllVehicles(model.RegisterTransitMatrix(m))
    model.AddDimensionWithVehicleCapacity(model.RegisterUnaryTransitVector(cargas),
                                          0, caps, True, "Carga")
    params = cp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = enums.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION
    params.time_limit.seconds = 2
    sol = model.SolveWithParameters(params)
    if not sol:
        raise ValueError("Sin solución encontrada en la búsqueda limitada. Revisa las capacidades.")
    rutas = []
    for v, cap in enumerate(caps):
        i = model.Start(v)
        orden = [0]
        while not model.IsEnd(i):
            i = sol.Value(model.NextVar(i))
            orden.append(manager.IndexToNode(i))
        if len(orden) > 2:
            rutas.append(dict(vehiculo=v+1, orden=orden, capacidad=cap,
                              carga=sum(cargas[j] for j in orden),
                              metros=sum(m[a][b] for a, b in zip(orden, orden[1:]))))
    return dict(base=fuente, rutas=rutas, metros_totales=sum(r["metros"] for r in rutas),
                entregas=len(cargas)-1, vehiculos_usados=len(rutas))


EJEMPLO = dict(puntos=[[40.42,-3.70],[40.43,-3.71],[40.41,-3.69],[40.44,-3.72]],
               cargas=[2,3,1], capacidades=[3,3])


if __name__ == "__main__":
    assert resolver(EJEMPLO)["vehiculos_usados"] == 2
    assert resolver(dict(cargas=[1,1], capacidades=[2],
                         metros=[[0,1,7],[7,0,2],[3,7,0]]))["metros_totales"] == 6
    for flota in (8, 7):
        r = resolver(dict(puntos=[[40.4+i//10*.005,-3.7+i%10*.005] for i in range(101)],
                          cargas=[1]*100, capacidades=([25] if flota == 8 else []) + [15]*7))
        assert sorted(j for v in r["rutas"] for j in v["orden"] if j) == list(range(1,101))
        assert all(v["carga"] <= v["capacidad"] for v in r["rutas"])
        print(flota, r["vehiculos_usados"], r["metros_totales"])
    for cambio in (dict(capacidades=[5]), dict(metros=[[0]]), dict(cargas=[True])):
        try:
            resolver(EJEMPLO | cambio)
        except ValueError:
            continue
        raise AssertionError(cambio)
