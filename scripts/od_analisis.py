"""Indicadores distritales y consultas de la muestra de Madrid."""
from pathlib import Path
import json
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
DIAS = dict(laborable=[18,19,20], martes=[18], miercoles=[19], jueves=[20],
            viernes=[21], sabado=[22], domingo=[23], lunes=[24])
VISTAS = ('atraccion','generacion','saldo','flujos','sin_directo')
NOMBRES = ('Centro','Arganzuela','Retiro','Salamanca','Chamartín','Tetuán','Chamberí',
           'Fuencarral-El Pardo','Moncloa-Aravaca','Latina','Carabanchel','Usera',
           'Puente de Vallecas','Moratalaz','Ciudad Lineal','Hortaleza','Villaverde',
           'Villa de Vallecas','Vicálvaro','San Blas','Barajas')
NOTA = ('Telefonía del Ministerio, 18–24 marzo 2025, todos los modos entre distritos de Madrid capital. '
        'Se excluyen internos y pares incompletos. EMT directa según calendario base dic 2026–dic 2027, '
        'sin excepciones. No mide saturación ni contempla Metro, tren o transbordos.')

def analizar(vista, dia, hora):
    if vista not in VISTAS or dia not in DIAS or (hora is not None and (type(hora)!=int or not 0<=hora<24)):
        raise ValueError('Vista, día u hora fuera de la muestra')
    root = ROOT/'historico/od'
    fechas = DIAS[dia]
    data = [json.loads((root/f'2025-03-{n}.json').read_bytes()) for n in fechas]
    emt = json.loads((root/'emt.json').read_bytes())['directos']
    servicios = ['SA'] if dia=='sabado' else ['FE'] if dia=='domingo' else ['LA','VV' if dia=='viernes' else 'LJ']
    def valor(r):
        return r[hora] if hora is not None else (sum(r) if None not in r else None)
    zonas = [dict(zona=n,codigo=str(7901+i),atraccion=0,generacion=0,entradas=0,salidas=0)
             for i,n in enumerate(NOMBRES)]
    pares = []
    for k in range(441):
        i,j = divmod(k,21)
        if i==j:
            continue
        vals = [valor(x['viajes'][k]) for x in data]
        if None in vals:
            continue
        v = sum(vals)/len(vals)
        bus = sum(valor(emt[s].get(str(k),[0]*24)) for s in servicios)
        pares.append(dict(origen=NOMBRES[i],destino=NOMBRES[j],viajes=v,emt=bus))
        zonas[i]['generacion']+=v
        zonas[j]['atraccion']+=v
        zonas[i]['salidas']+=1
        zonas[j]['entradas']+=1
    for z in zonas:
        z['saldo']=z['atraccion']-z['generacion']
    if vista in ('flujos','sin_directo'):
        filas=sorted([p for p in pares if vista=='flujos' or not p['emt']],key=lambda p:-p['viajes'])
    else:
        filas=sorted(zonas,key=lambda z:-z[vista])
    return dict(vista=vista,perfil=dia,hora=hora,fechas=[f'2025-03-{n}' for n in fechas],
                pares_validos=len(pares),total_pares=420,filas=filas,nota=NOTA,fuentes=[x['url'] for x in data])

def resumen(r):
    vista=r['vista']
    def item(x):
        if 'zona' in x:
            return f"{x['zona']} {x[vista]:.1f}"
        return f"{x['origen']} → {x['destino']} {x['viajes']:.1f}"
    titulo=dict(atraccion='Viajes recibidos',generacion='Viajes emitidos',saldo='Recibidos menos emitidos',
                flujos='Flujos',sin_directo='Viajes sin EMT directa de referencia')[vista]
    periodo='día completo' if r['hora'] is None else f"{r['hora']:02d}–{r['hora']+1:02d} h"
    dia='media martes a jueves' if r['perfil']=='laborable' else r['perfil']
    lista=', '.join(item(x) for x in r['filas'][:5]) or 'sin coincidencias'
    return f"{titulo} · {dia} · {periodo}. {lista}. Cobertura {r['pares_validos']}/420 pares. {NOTA}"

def normal(text):
    return ''.join(c for c in unicodedata.normalize('NFD',text.lower()) if not unicodedata.combining(c))

def consulta(text):
    q=normal(text)
    if not re.search(r'\b(viajes|desplazamientos|flujos|movilidad|telefonia|viajeros)\b',q):
        return None
    if re.search(r'\b(20\d\d|ayer|hoy|manana mismo|entre las|hasta las|festivo|fin de semana|de \d+ a \d+)\b',q):
        return None
    dias=[d for d in DIAS if re.search(r'\b'+d+r'\b',q)]
    if len(dias)>1:
        return None
    dia=dias[0] if dias else 'laborable'
    match=re.search(r'\b(?:a las |a la |hora )(\d{1,2})\b',q)
    h=int(match[1]) if match else None
    if h is not None and (h>23 or re.search(r':(?!00)\d\d|de la tarde|de la noche',q)):
        return None
    found=sorted((m.start(),i) for i,n in enumerate(NOMBRES)
                 if (m:=re.search(r'\b'+re.escape(normal(n))+r'\b',q)))
    if len(found)==2 and re.search(r'\b(?:de|desde)\b.+\b(?:a|hacia)\b',q):
        i,j=[x[1] for x in found]
        r=analizar('flujos',dia,h)
        r['filas']=[x for x in r['filas'] if x['origen']==NOMBRES[i] and x['destino']==NOMBRES[j]]
    elif not found and re.search(r'\b(madrid|distritos)\b',q):
        vista=next((k for k,p in [('sin_directo','sin (?:bus|emt|autobus|conexion) direct'),
                    ('saldo','saldo|balance'),('atraccion','atraen|reciben|atraccion|atractor'),
                    ('generacion','generan|emiten|generacion'),('flujos','flujos|pares')] if re.search(p,q)),None)
        if not vista:
            return None
        r=analizar(vista,dia,h)
    else:
        return None
    return dict(verbo='responder',texto=resumen(r),acciones=[],pregunta=text,via='reglas',confianza='alta')
