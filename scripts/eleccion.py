"""Escenario de movilidad autónoma por 1.000 viajes con vehículo disponible."""
from scripts.laboratorio import read,CODES
from scripts.od_analisis import NOMBRES

BOUNDS={'aparcamiento':(0,100,20),'sustitucion':(0,100,25),'ocupacion':(1,4,1.5),'vacio':(0,100,20)}
SCHEMA={'type':'object','additionalProperties':False,'properties':{
    'zona':{'type':'string','enum':['total']+CODES},
    **{k:{'type':'number','minimum':lo,'maximum':hi,'default':v} for k,(lo,hi,v) in BOUNDS.items()}}}
def escenario(row,p):
    con=row['con']
    parking=row['evita_coche']['aparcamiento']
    if parking is None or not con:return None
    potential=10*con['tp']*parking/100
    from_tp=potential*p['aparcamiento']/100
    from_car=10*con['conductor']*p['sustitucion']/100
    occupied=(from_car+from_tp)/p['ocupacion']
    empty=occupied*p['vacio']/100
    return dict(grupo=potential,desde_tp=from_tp,desde_coche=from_car,ocupados=occupied,
                vacios=empty,cambio=occupied+empty-from_car,
                equilibrio=(from_car+from_tp)*(1+p['vacio']/100)/from_car if from_car else None)

def analizar(args):
    if not isinstance(args,dict) or set(args)-SCHEMA['properties'].keys():raise ValueError('Parámetros desconocidos')
    zone=args.get('zona','total')
    if zone not in ['total']+CODES:raise ValueError('Zona fuera de Madrid')
    params={}
    for k,(lo,hi,base) in BOUNDS.items():
        v=args.get(k,base)
        if type(v) not in (int,float) or not lo<=v<=hi:raise ValueError(k)
        params[k]=v
    db=read('espacial/eleccion.json')
    def item(code):
        r=db[code]
        return dict(**r,nombre='Madrid' if code=='total' else NOMBRES[CODES.index(code)],escenario=escenario(r,params))
    return dict(zona=zone,datos=item(zone),referencia={k:db["total"][k]["tp"] for k in ("con","sin")},diario_madrid=db['diario'],parametros=params,
        mapa={k:dict(con=db[k]['con']['tp'],sin=db[k]['sin']['tp'],cambio=(escenario(db[k],params) or {}).get('cambio')) for k in CODES},
        aviso='CRTM EDM 2018. Viajes laborables entre distritos por origen. Disponibilidad para el viaje, sin medir propiedad ni cambio de hábito. Escenario por 1.000 viajes con vehículo disponible, sin error predictivo medido.')
