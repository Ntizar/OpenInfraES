"""Indicadores reproducibles. Los errores pertenecen a una variable y una muestra concretas."""
from datetime import date
from scripts.laboratorio import read

def error_pct(real,pred):
    return round(100*abs(pred-real)/real,2) if real and real>0 else None

def calidad():
    pack=read('espacial/contraste.json')
    roads=pack['aforos']
    real=sum(sum(x['real']) for x in roads)
    diff=sum(abs(a-b) for x in roads for a,b in zip(x['real'],x['modelo']))
    return dict(modal=pack['modal'],estaciones=roads,wape=round(100*diff/real,2) if real else None,
        aviso='EDM 2018: minutos declarados y cuota de conductor entre conductor y TP. Aforos 08–09 h, 21–24 marzo 2025, ambos sentidos. Estimación de referencia por nombre de vía. Error de coches retirados sin medir.')

def horario(args):
    if args=={'evento':'SE833'}:
        return read('espacial/evento833.json')
    if not isinstance(args,dict) or set(args)-{'fecha','linea','sentido','hora'}:raise ValueError('Parámetros desconocidos')
    if not args:return calidad()
    line=args.get('linea','159')
    direction=args.get('sentido',0)
    hour=args.get('hora',8)
    if line not in ('159','E5') or type(direction)!=int or direction not in (0,1) or type(hour)!=int or not 0<=hour<=23:
        raise ValueError('Consulta 159 o E5, sentido 0 o 1 y hora de 0 a 23.')
    try:day=date.fromisoformat(args.get('fecha','2023-11-14'))
    except (ValueError,TypeError):raise ValueError('Fecha inválida')
    db=read('espacial/gtfs2023.json')
    stamp=day.strftime('%Y%m%d')
    weekday='monday tuesday wednesday thursday friday saturday sunday'.split()[day.weekday()]
    valid=[r for r in db['calendario'] if r['start_date']<=stamp<=r['end_date']]
    if not valid:raise ValueError('Sin calendario para esa fecha. Archivo del 30/03/2023 al 29/03/2024.')
    active={r['service_id'] for r in valid if r[weekday]=='1'}
    for r in db['excepciones']:
        if r['date']==stamp:
            (active.add if r['exception_type']=='1' else active.discard)(r['service_id'])
    def fmt(t):return f'{t//3600:02}:{t//60%60:02}:{t%60:02}'
    runs=[(t,p,s) for l,c,d,s,t,p in db['viajes'] if l==line and c in active and int(d)==direction and t//3600==hour]
    out=dict(linea=line,fecha=day.isoformat(),hora=hour,sentido=direction,salidas=[fmt(t) for t,_,_ in sorted(runs)],
        aviso='GTFS CRTM edición 31/03/2023. Horas literales de stop_times, con posibles desfases respecto a identificadores de viaje. Calendario previsto sin comprobación de operación ni puntualidad. Error sin medir.')
    if runs:
        t,p,s=min(runs)
        out['primera']=[[db['paradas'][stop][0],fmt(t+a),fmt(t+b)] for stop,a,b in db['patrones'][p]]
        out['traza']=db['trazas'][s]
    return out
