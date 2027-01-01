"""Desde raíz, python scripts/agua_sectorial.py [directorio de caché]. Requiere GDAL."""
import csv, datetime, hashlib, io, json, subprocess, sys, tempfile, urllib.request
from pathlib import Path

D = Path('datos')
tmp = tempfile.TemporaryDirectory()
cache = Path(sys.argv[1]) if len(sys.argv)>1 else Path(tmp.name)
cache.mkdir(exist_ok=True)
stage = Path(tmp.name)/'salidas'
stage.mkdir()
hoy = datetime.date.today().isoformat()
fuentes, capas = {}, []
agua = 'Abastecimiento y saneamiento'
agro = 'Agua de riego'
zonas = 'Andalucía|Aragón|Asturias, Principado de|Balears, Illes|Canarias|Cantabria|Castilla y León|Castilla-La Mancha|Cataluña|Comunitat Valenciana|Extremadura|Galicia|Madrid, Comunidad de|Murcia, Región de|Navarra, Comunidad Foral de|País Vasco|Rioja, La'.split('|')
geo = {f['properties']['codigo']:f['geometry'] for f in json.loads((D/'gis-ccaa.geojson').read_text())['features']}
def unir(ids):
    pol = []
    for i in ids:
        g = geo[i]
        pol.extend(g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']])
    return dict(type='MultiPolygon',coordinates=pol)

def leer(id,url):
    p = cache/id
    if not p.exists():
        p.write_bytes(urllib.request.urlopen(url,timeout=120).read())
    return p.read_bytes()

def dump(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)

def registrar(id,titulo,grupo,sub,nota,editor,url,licencia,features,etiquetas,raw,periodo):
    if not features or any(not f['geometry'] for f in features):
        raise ValueError(id)
    (stage/(id+'.geojson')).write_text(dump(dict(type='FeatureCollection',features=features))+'\n')
    fuentes[id]=dict(capa=id,titulo=titulo,fuente=editor,editor=editor,url=url,licencia=licencia,
        actualizado=periodo,descargado=hoy,features=len(features),metodo=nota,origen='fichero',
        origen_txt='Fichero',sha256=hashlib.sha256(raw).hexdigest())
    capas.append(dict(id=id,grupo=grupo,subgrupo=sub,label=titulo,tipo='poligono',on=False,
        color='#0785ad' if grupo=='Agua' else '#26935c',opacidad=.32,peso=1,zoomMin=7 if len(features)>20 else 4,
        fichero='datos/'+id+'.geojson',popupTitulo='nombre',campos=list(etiquetas),etiquetas=etiquetas,nota=nota))

def feature(g,**p):
    return dict(type='Feature',geometry=g,properties=p)

def tabla(n,titulo,nombres,unidades):
    agr=n.startswith('0')
    url=('https://www.ine.es/jaxi/files/_px/es/csv_bdsc/t26/p067/p03/serie/l0/' if agr else
         'https://www.ine.es/jaxi/files/tpx/csv_bdsc/')+n+'.csv'
    raw=leer(n,url)
    filas=list(csv.reader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';'))[1:]
    year=max(int(r[-2]) for r in filas)
    if year != (2018 if agr else 2024):
        raise ValueError('Validar nuevo corte '+n)
    data={}
    for row in filas:
        if int(row[-2])!=year: continue
        z = row[-4] if len(row)>3 else 'España'
        k,v = row[-3],row[-1]
        if not z or z=='España' and n!='53449': continue
        d=data.setdefault(z,{})
        if k in d: raise ValueError(k)
        v=v.replace('.','').replace(',','.')
        d[k]=float(v) if v else None
    if len(data)!=(10 if agr else 1 if n=='53449' else 18): raise ValueError((n,len(data)))
    keys=list(next(iter(data.values())))
    fields=nombres.split()
    units=unidades.split()
    if len(units)==1: units*=len(keys)
    if len(keys)!=len(fields) or len(keys)!=len(units): raise ValueError(keys)
    labels=dict(nombre='Ámbito',anio='Año')
    labels.update({f:k.lstrip('- ')+' · '+u for f,k,u in zip(fields,keys,units)})
    fs=[]
    for z,d in data.items():
        if list(d)!=keys: raise ValueError(z)
        g=unir(geo) if z=='España' else unir(['18','19']) if z=='Ceuta y Melilla' else geo[f'{zonas.index(z)+1:02}']
        fs.append(feature(g,nombre=z,anio=year,**dict(zip(fields,d.values()))))
    nota=('INE · Serie histórica de diez comunidades. Los totales por técnica y cultivo describen la misma agua.' if agr else
        'INE · Total nacional de agua de red. Excluye captaciones industriales propias. No repartir por municipio.' if n=='53449' else
        'INE · Ceuta y Melilla comparten un único dato. Los valores ausentes no equivalen a cero.')
    if n=='53452': nota+=' Porcentaje del agua reutilizada, no del consumo de cada sector.'
    id='ine-agua-'+n
    registrar(id,titulo+' · '+str(year),'Agricultura' if agr else 'Agua',agro if agr else agua,nota,
              'INE',url,'https://www.ine.es/aviso_legal',fs,labels,raw,str(year))
    (stage/(id+'.csv')).write_bytes(raw)
    fuentes[id]['historico']='datos/'+id+'.csv'

tabla('53446','Recursos disponibles para abastecimiento','sin_potabilizar para_potabilizar','miles-m³')
tabla('53447','Suministro y pérdidas de red','suministro registrada no_registrada reales aparentes','miles-m³')
tabla('53448','Hogares, empresas y consumos municipales','total economia hogares municipal factura inversion longitud','miles-m³ miles-m³ miles-m³ miles-m³ miles-€ miles-€ km')
tabla('53449','Agua de red por actividad · España','total hogares industria servicios turismo agricultura construccion municipal','miles-m³')
tabla('53450','Depuración y reutilización','tratada reutilizada factura longitud lodos','m³/día m³/día miles-€ km t/año')
tabla('53451','Destino de las aguas residuales','mar cauce reutilizada terreno otros','%')
tabla('53452','Agua reutilizada por actividad','agricultura industria jardines limpieza otros','%')
tabla('53453','Destino de los lodos','agricultura energia vertedero','%')
tabla('53454','Dotación por habitante y pérdidas','disponible suministro registrada hogares no_registrada reales aparentes perdida_pct','L/hab/día L/hab/día L/hab/día L/hab/día L/hab/día L/hab/día L/hab/día %')
tabla('53456','Coste unitario del agua','total suministro depuracion','€/m³')
tabla('53457','Longitud de redes y tanques de tormenta','suministro alcantarillado perdidas tanques','m/hab m/hab m³/km/año unidades')
tabla('02001','Origen del agua de riego','total superficial subterranea otros','miles-m³')
tabla('02002','Agua adquirida y cedida por regantes','adquirida cedida agricultura industria urbano','miles-m³')
tabla('02003','Riego por cultivo y técnica','cultivos herbaceos frutales olivar horticolas otros tecnicas aspersion goteo gravedad','miles-m³')

url='https://datos.comunidad.madrid/dataset/d6e66e7a-7276-4b5a-8937-07cadcc168cb/resource/9903f0c3-731a-4c65-8ec9-c7c090789b11/download/abastecimiento-canal-isabel-ii.-volumen-de-agua-facturado-m3.-municipios.csv'
raw=leer('fact',url)
municipios={f['properties']['cod_ine']:f for f in json.loads((D/'municipios/28.geojson').read_text())['features']}
valores={}
for y,t,c,m,k,v,u,e in list(csv.reader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';'))[1:]:
    if y!='2025' or t!='Municipios': continue
    ine='28'+c[:3]
    if len(c)!=4 or ine not in municipios or k in valores.setdefault(ine,{}): raise ValueError(c)
    valores[ine][k]=float(v) if v and not e else None
if len(valores)!=179: raise ValueError('Cobertura municipal')
fs=[feature(municipios[i]['geometry'],nombre=municipios[i]['properties']['nombre'],cod_ine=i,anio=2025,
            volumen=d['Total'],por_persona=d['Per cápita']) for i,d in valores.items()]
registrar('agua-canal-municipios','Canal de Isabel II · facturación municipal 2025','Agua',agua,
    'Volumen facturado por Canal. Un cero publicado puede indicar falta de servicio. Incluye usos no domésticos. Código municipal sin dígito de control.',
    'Comunidad de Madrid',url,'CC BY',fs,dict(nombre='Municipio',cod_ine='INE',anio='Año',volumen='Facturado (m³)',por_persona='Facturado (m³/hab)'),raw,'2025')
(stage/'agua-canal-municipios.csv').write_bytes(raw)
fuentes['agua-canal-municipios']['historico']='datos/agua-canal-municipios.csv'
url='https://datos.comunidad.madrid/dataset/2d61ed86-380b-485d-a1a4-666c3d3b52e8/resource/8910622e-ce39-4451-b470-a87b1278ae8f/download/indicadores-de-distribucion-y-consumo-de-agua.csv'
raw=leer('m.csv',url)
filas=[r for r in csv.reader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';') if r[0]=='2025']
if len(filas)!=10: raise ValueError('Indicadores Canal')
campos={f'ind{i}':r[1]+' · '+r[6] for i,r in enumerate(filas)}
registrar('agua-canal-red','Canal de Isabel II · distribución 2025','Agua',agua,
    'Indicadores agregados del operador. El contorno regional sirve de referencia y no delimita su área de servicio.',
    'Comunidad de Madrid',url,'CC BY',[feature(geo['13'],nombre='Red de Canal de Isabel II',anio=2025,
    **{k:float(r[5]) if r[5] and not r[7] else None for k,r in zip(campos,filas)})],dict(nombre='Red',anio='Año',**campos),raw,'2025')
(stage/'agua-canal-red.csv').write_bytes(raw)
fuentes['agua-canal-red']['historico']='datos/agua-canal-red.csv'
url='https://www.chsegura.es/export/sites/chs/descargas/cuenca/resumendedatosbasicos/cartografia/docsdescarga/ph2227/UdasPlan2227.zip'
raw=leer('u.zip',url)
out=Path(tmp.name)/'uda.geojson'
subprocess.run(['ogr2ogr','-f','GeoJSON','-simplify','80','-t_srs','EPSG:4326','-lco','COORDINATE_PRECISION=5','-makevalid',str(out),'/vsizip/'+str((cache/'u.zip').resolve())],check=True)
fs=json.loads(out.read_text())['features']
for f in fs:
    p=f['properties']
    f['properties']=dict(nombre=p['Nombre_UDA'],codigo=p['COD_UDA'],area=p['Shape_Area'])
if len({f['properties']['codigo'] for f in fs})!=64: raise ValueError('UDA')
registrar('segura-uda','Segura · unidades de demanda agraria 2022–2027','Agricultura',agro,
    'Plan hidrológico del Segura. Geometría simplificada a 80 m. El área original no mide la superficie efectivamente regada ni el consumo.',
    'Confederación Hidrográfica del Segura',url,'https://www.chsegura.es/es/aviso-legal/',fs,
    dict(nombre='Unidad de demanda',codigo='Código UDA',area='Área original (m²)'),raw,'2022-2027')

for id,nombre,ruta,capa,nota in [
    ('siar-estaciones','Estaciones agroclimáticas SiAR','InfoAgroclimatica/Estaciones','Estaciones','Ubicación de estaciones. No representa series de evapotranspiración.'),
    ('mapa-zin','Zonas regables de interés nacional','Regadios/ZIN','Zonas Regables de Interés Nacional','Delimitación administrativa. No acredita riego efectivo.')]:
    url='https://wms.mapama.gob.es/sig/DesarrolloRural/'+ruta
    raw=leer(ruta.split('/')[-1],url+'?SERVICE=WMS&REQUEST=GetCapabilities')
    if ('<Name>'+capa+'</Name>').encode() not in raw: raise ValueError(capa)
    capas.append(dict(id=id,grupo='Agricultura',subgrupo=agro,label=nombre,tipo='wms',on=False,url=url,
         wmsCapa=capa,version='1.3.0',formato='image/png',opacidad=.85,zoomMin=5,atribucion='© MAPA',infoWms='application/json',nota=nota))
    fuentes[id]=dict(capa=id,titulo=nombre,fuente='MAPA',editor='MAPA',url=url,licencia='WMS · acceso público',
        metodo=nota,origen='api',origen_txt='WMS',descargado=hoy,sha256=hashlib.sha256(raw).hexdigest())
for clave,datos in fuentes.items():
    if 'features' not in datos: continue
    registro = dict(datos)
    registro['sha256_origen']=registro.pop('sha256')
    registro['huellas']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in stage.glob(clave+'.*')}
    (stage/(clave+'_recibo.json')).write_text(json.dumps(registro,ensure_ascii=False,indent=2)+'\n')
(stage/'agua-sectorial_recibo.json').write_text(json.dumps(fuentes,ensure_ascii=False,indent=2)+'\n')
html=Path('visor-inventario.js').read_text()
a,b='  // INICIO AGUA SECTORIAL','  // FIN AGUA SECTORIAL'
if a in html:
    html=html[:html.index(a)]+html[html.index(b)+len(b)+1:]
key='  { id:"embalses",'
if html.count(key)!=1: raise ValueError('Anclaje CAPAS')
bloque=a+'\n'+''.join('  '+dump(x).replace('{"id":','{ id:').replace('{"nombre":','{nombre:').replace(',"',', "')+',\n' for x in capas)+b+'\n'
import re
bloque=re.sub(r'([,{] )"([a-zA-Z_0-9]+)":',r'\1\2:',bloque)
for p in stage.iterdir():
    (D/p.name).write_bytes(p.read_bytes())
Path('visor-inventario.js').write_text(html.replace(key,bloque+key))
