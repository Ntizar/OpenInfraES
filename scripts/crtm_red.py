"""Actualiza el inventario CRTM desde la raíz. Requiere los límites ZT84 de ESM24."""
import hashlib
import json
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

BASE = 'https://services5.arcgis.com/UxADft6QPcvFyDU1/arcgis/rest/services/'
LDA = 'https://www.crtm.es/licencia-de-uso/'
PROGRAMA = 'https://crtm.es/tu-transporte-publico/intermodalidad/aparcaplust/'
# Revisión manual de la tabla del programa. La capacidad del recinto puede ser distinta.
APARCA = {'Ciudad Universitaria':1144, 'El Barrial - Centro Comercial - Pozuelo':449,
          'Colmenar Viejo':1837, 'Las Rozas':300, 'Pinar de Las Rozas':890,
          'Las Matas':203, 'Majadahonda':402, 'Antiguo Matadero':294}
RED = {79:'Metro',70:'Cercanías',82:'Metro Ligero',68:'EMT',71:'Interurbanos',62:'Urbanos municipales'}
CAPAS = {
 'disuasion':('Aparcamientos disuasorios y Aparca+T',[85],0,'#ff7600',8),
 'metro':('Estaciones de Metro',[79],0,'#235bdb',10),
 'cercanias':('Estaciones de Cercanías',[70],0,'#c42540',9),
 'ligero':('Estaciones de Metro Ligero',[82],0,'#058189',10),
 'accesos':('Accesos ferroviarios',[79,70,82],1,'#7634db',13),
 'vestibulos':('Vestíbulos ferroviarios',[79,70,82],2,'#b42d7d',14),
 'andenes':('Andenes ferroviarios',[79,70,82],3,'#126278',14),
 'emt':('Paradas EMT',[68],0,'#027acf',13),
 'interurbanos':('Paradas interurbanas',[71],0,'#038556',12),
 'urbanos':('Paradas urbanas de otros municipios',[62],0,'#ca5524',12),
 'oficinas':('Oficinas de gestión TTP',[63],0,'#7046cb',10),
 'venta':('Puntos de venta TTP',[64],0,'#057376',12)}
ROOT = Path('datos')
CACHE = None
TODAY = date.today().isoformat()


def read(url, name):
    return json.loads((CACHE/name).read_bytes() if CACHE else urllib.request.urlopen(url,timeout=90).read())


def save(path, data):
    raw = json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_bytes(raw)
    tmp.replace(path)
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pages(i,j,services):
    url = services[str(i)]['url']+f'/{j}/query?where=1%3D1&outFields=*&outSR=4326&f=geojson&resultRecordCount=2000'
    order = 'FID' if i==2 else 'OBJECTID'
    seen = set()
    while True:
        off = len(seen)
        name = 'd85_0' if i==85 else f't{i}_{j}_{off}'
        d = read(url+f'&orderByFields={order}&resultOffset={off}',name)
        if not d['features']:
            raise ValueError(url)
        for f in d['features']:
            if f['id'] in seen:
                raise ValueError('Página repetida '+url)
            seen.add(f['id'])
            yield f
        if not d.get('properties',{}).get('exceededTransferLimit'):
            break


def boundaries():
    url=BASE+'ZonificacionZT84/FeatureServer/0/query?where=1%3D1&outFields=*&outSR=4326&f=geojson&resultRecordCount=2000'
    for f in read(url,'d78_0')['features']:
        g = f['geometry']
        for rings in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
            xs,ys = zip(*rings[0])
            yield (min(xs),min(ys),max(xs),max(ys),rings,str(f['properties']['CD_ZT84']))


def inside(x,y,ring):
    hit = False
    a,b = ring[-1]
    for c,d in ring:
        if (b>y)!=(d>y) and x < a+(y-b)*(c-a)/(d-b):
            hit = not hit
        a,b = c,d
    return hit


def zone(x,y,limits):
    for l,b,r,t,rings,z in limits:
        if l<=x<=r and b<=y<=t and inside(x,y,rings[0]) and not any(inside(x,y,q) for q in rings[1:]):
            return z


def point(i,j,p):
    if i==85:
        n=p['EMPLAZAMIENTO']
        return dict(nombre=n, codigo=p['IDFEMPLAZAMIENTO'], municipio=p['MUNICIPIO'],
                    plazas=p['PLAZAS'], pago=p['PAGO'], corona=p['CORONA_TARIFARIA'],
                    programa=APARCA.get(n), estancia=('5–15 h' if n=='Colmenar Viejo' else '5–16 h') if n in APARCA else None,
                    contraste={'Aviación Española':'También en ficha municipal 11483771. No sumar.',
                               'Estadio Metropolitano':'Posible solape municipal con ES-02b. No sumar.'}.get(n))
    if i==63:
        return dict(nombre=p['Name'],direccion=p['PopupInfo'])
    if i==64:
        return dict(nombre=p['Txdireccio'],municipio=p['Municipio'],codigo=p['IDPTOVENTA'])
    key=['IDESTACION','IDACCESO','IDVESTIBULO','IDANDEN'][j]
    return dict(nombre=p.get('DENOMINACION') or p[key],codigo=p[key],red=RED[i],
                estacion=str(p['MODO'])+'_'+str(p['CODIGOESTACION']) if j else None,
                corona=p.get('CORONATARIFARIA'),accesibilidad=p.get('GRADOACCESIBILIDAD'),
                fecha=p.get('FECHAACTUAL'))


def directory():
    items = {}
    start = 1
    while start > 0:
        url = ('https://www.arcgis.com/sharing/rest/search?q=owner%3AConsorcioRegional'
               f'&num=100&start={start}&f=json')
        page = read(url,'official' if start==1 else 'official2')
        for r in page['results']:
            if r['owner']!='ConsorcioRegional' or r['access']!='public':
                continue
            items[r['id']] = dict(titulo=r['title'],tipo=r['type'],
                fecha=datetime.fromtimestamp(r['modified']/1000,timezone.utc).date().isoformat())
        following=page['nextStart']
        if following>0 and following<=start:
            raise ValueError('Paginación del directorio CRTM')
        start=following
    if len(items)!=page['total']:
        raise ValueError('Directorio incompleto')
    return items


def run():
    services=json.loads((ROOT/'crtm-servicios.json').read_bytes())
    items=directory()
    for service in services.values():
        service['modificado']=items[service['id']]['fecha']
    limits=list(boundaries())
    zones={z:{'oferta':{},'disuasorios':[]} for *_,z in limits}
    if set(zones)!=set(json.loads(Path('historico/movilidad-madrid.json').read_bytes())['zonas']):
        raise ValueError('Comprobar límites ZT84')
    outputs={}
    for key,(title,ids,j,color,zoom) in CAPAS.items():
        name='crtm-'+key
        fs=[]
        for i in ids:
            for f in pages(i,j,services):
                x,y=f['geometry']['coordinates'][:2]
                if not (-8<x<0 and 37<y<44):
                    raise ValueError((key,x,y))
                p=point(i,j,f['properties'])
                z=zone(x,y,limits)
                if z:
                    p['zt84']=z
                    v=zones[z]['oferta']
                    v[key]=v.get(key,0)+1
                    if i==85:
                        zones[z]['disuasorios'].append(p)
                fs.append(dict(type='Feature',geometry=dict(type='Point',coordinates=[round(x,7),round(y,7)]),
                               properties={k:v for k,v in p.items() if v is not None}))
        if key=='disuasion' and sum(bool(f['properties'].get('programa')) for f in fs)!=7:
            raise ValueError('Revisar correspondencia de Aparca+T')
        sources=[services[str(i)]['url']+'/'+str(j) for i in ids]
        outputs[name]=(fs,dict(titulo='CRTM · '+title,fuente='CRTM',editor='CRTM',
            licencia='LDA CRTM',condiciones=LDA,descargado=TODAY,url=sources[0],servicios=sources,
            actualizado=max(services[str(i)]['modificado'] for i in ids),
            metodo='ArcGIS REST · Powered by CRTM · datos explotados. Asignación por punto en ZT84. '+(
                'Aparca+T a 28/12/2026. No sumar capacidades entre fuentes. '+PROGRAMA if key=='disuasion' else ''),
            features=len(fs),fichero=name+'.geojson'))
    series={}
    modes={}
    extra=[]
    for f in pages(2,0,services):
        p=f['properties']
        if p['Tipo_Registro'] not in ('Diario','Mensual'):
            extra.append(p)
            continue
        mode=p['Modo_Tecnico']
        modes[mode]=p['Modo']
        period=p['Fecha'][:7] if p['Tipo_Registro']=='Mensual' else p['Fecha'][:10]
        values=series.setdefault(period,{}).setdefault(mode,{})
        if p['Metrica'] in values:
            raise ValueError(period)
        values[p['Metrica']]=p['Valor']
    save(ROOT/'crtm-directorio.json',items)
    save(ROOT/'crtm-servicios.json',services)
    for name,(fs,receipt) in outputs.items():
        receipt.update(save(ROOT/receipt['fichero'],dict(type='FeatureCollection',features=fs)))
        save(ROOT/(name+'_recibo.json'),receipt)
    meta=dict(fuente='Powered by CRTM · datos explotados',licencia=LDA,descarga=TODAY)
    save(ROOT/'crtm-demanda.json',dict(**meta,url=services['2']['url'],modos=modes,series=series,indicadores=extra))
    save(ROOT/'crtm-zonas.json',dict(**meta,zonas=zones,capas={k:v[0] for k,v in CAPAS.items()},
         programa=APARCA,programa_url=PROGRAMA,programa_fecha='2026-12-28',
         sin_punto='Antiguo Matadero · Pozuelo de Alarcón · 294 plazas · 5–15 h'))


if __name__=='__main__':
    CACHE=Path(sys.argv[1]) if len(sys.argv)>1 else None
    run()
