"""Generador del atlas. Ejecutar desde la raíz con las fuentes en el directorio de trabajo."""
import csv, json, glob, math, collections, re, unicodedata
import shapely as sh
from shapely.geometry import shape, mapping, Point
from pyproj import Transformer
import openpyxl

def read(path):
    with open(path,encoding='utf8') as f:return json.load(f)
def save(p,obj):
    with open(p,'w',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def rows(p):
    with open(p,encoding='utf-8-sig',newline='') as f:yield from csv.DictReader(f,delimiter=';')
def norm(v):
    return ''.join(sorted(re.findall('[a-z0-9]+',unicodedata.normalize('NFD',v.lower()).encode('ascii','ignore').decode())))
def num(v):
    try:return float(str(v).replace(',','.'))
    except ValueError:return None

levels=['municipio','distrito','barrio']
data={k:{} for k in levels}
fig={}
areas={}
cam='https://datos.comunidad.madrid/dataset/'
arc='https://www.arcgis.com/home/item.html?id='
org=read('org')['results']
link=lambda i:arc+org[i]['id']
cat=read('datos/catalogo.json')['capas']
repo='https://github.com/Ntizar/OpenInfraES/blob/main/datos/'
bounds=arc+'5e56fdef090343728a144a197854836e'
meta={}
def field(key,title,src,scopes=levels,unit='registros',rate=False):
    meta[key]=dict(nombre=title,url=src,escalas=scopes,unidad=unit,tasa=rate)
mun=['municipio']
city=levels[1:]
M,D,B=data.values()
for level,path,n in zip(levels,['datos/municipios/28.geojson','b2','b1'],[179,21,131]):
    for f in read(path)['features']:
        p=f['properties']
        code=p.get('cod_ine') or p.get('COD_BAR') or p['COD_DIS_TX']
        g=shape(f["geometry"]).buffer(0)
        areas[code]=g
        fig[code]=mapping(sh.set_precision(g.simplify(.00014),.00001))['coordinates']
        r={'nombre':p.get('nombre') or p['NOMBRE'],'area':p['area_km2'] if level=='municipio' else round(p.get('AREA',p.get('Area'))/1e6,4)}
        if level=='municipio':
            r.update(poblacion=p['poblacion'],turisticas=p.get('viv_turisticas'),plazas=p.get('plazas_turisticas'))
        if level=='barrio':r['distrito']=p['NOMDIS']
        data[level][code]=r
    assert len(data[level])==n
field('area','Superficie',bounds,levels,'km²')
field('poblacion','Población · padrón 2025 / panel municipal 2025',cat['municipios']['endpoint'],levels,'personas')
for k,t in [('turisticas','Viviendas turísticas 2026'),('plazas','Plazas turísticas 2026')]:
    field(k,t,cat['vivienda-turistica']['endpoint'],mun,rate=True)
for level,i in zip(city,[23,35]):
    for f in read('tmp/'+str(i))['features']:
        p=f['properties']
        code=p.get('COD_BAR',p['COD_DIS']).zfill(3 if i==35 else 2)
        r=data[level][code]
        year=p['Periodo_panel']
        r['pob'+year]=p['Poblacion_total']
        r['ref'+year]=p['annio']
        if year=='2025':
            r['poblacion']=p['Poblacion_total']
            for k,v in list(p.items())[8:82]:
                if type(v) in (float,int):r[k]=v
for y in range(2020,2026):
    field('pob'+str(y),'Población · panel '+str(y),link(35),city,'personas')
for k in list(p)[8:82]:
    if any(k in r for r in B.values()) or any(k in r for r in D.values()):
        field(k,k.replace('_',' ')+' · panel 2025',link(35),[l for l in city if any(k in r for r in data[l].values())],'valor de origen')
for r in [*M.values(),*B.values(),*D.values()]:
    if r.get('poblacion'):r['densidad']=round(r['poblacion']/r['area'],1)
field('densidad','Densidad de población',bounds,levels,'hab/km²')
trees=[]
for a in data.values():
    ids=list(a)
    trees.append((ids,sh.STRtree([areas[c] for c in ids])))
def locate(x,y):
    if not x or not y or not (-4.65<x<-3 and 39.8<y<41.25):return
    pt=Point(x,y)
    for ids,tr in trees:
        hit=tr.query(pt,predicate='intersects')
        if len(hit):yield ids[min(hit)]
allrows={**M,**D,**B}
def count(key,title,src,points,scopes=levels):
    field(key,title,src,scopes,rate=True)
    for l in scopes:
        for r in data[l].values():r[key]=0
    for x,y in points:
        for c in locate(x,y):
            if key in allrows[c]:allrows[c][key]+=1
def coords(fs):
    for f in fs:
        g=f.get('geometry') or {}
        if g.get('type')=='Point':yield g['coordinates'][:2]
        elif g.get('type') in ['Polygon','MultiPolygon']:
            pt=shape(g).representative_point()
            yield pt.x,pt.y
for k in 'paradas-autobus ciudad-docencia patrimonio-ign dgt-electrolineras carburantes sanidad-ign ciudad-deportivas ciudad-aparcamientos ciudad-recreo ciudad-comercio ciudad-ciencia ciudad-antenas residencias-ign alojamiento-ign calidad-aire-estaciones estaciones-cercanias nap-metro madrid-semaforos'.split():
    p={'nap-metro':'nap_paradas_metro-madrid'}.get(k,k)
    path=next(v for v in [p+'/madrid',p,p.replace('-','_')] if glob.glob('datos/'+v+'.geojson'))
    fs=read('datos/'+path+'.geojson')['features']
    if k=='nap-metro':fs=[f for f in fs if f['properties']['id'].startswith('acc_')]
    count(k,'Accesos de Metro' if k=='nap-metro' else cat[k]['titulo'],cat[k]['endpoint'],coords(fs),city if k=='madrid-semaforos' else levels)
for i,title in {4:'Bibliotecas y bibliobuses',5:'Centros de servicios sociales',8:'Polideportivos',15:'Oficinas Línea Madrid',24:'Puntos limpios de proximidad',26:'Puntos limpios fijos',29:'Estaciones meteorológicas',40:'Instalaciones deportivas básicas',41:'Centros de mayores',42:'Centros culturales',44:'Centros de día',45:'Atención a menores y familias',46:'Mercadillos',51:'Aparcamientos rotacionales',58:'Escuelas infantiles',59:'Mercados municipales',61:'Aparcamientos disuasorios',69:'Oficinas del contribuyente',95:'Instalaciones fotovoltaicas inventariadas',1:'Contenedores de ropa',9:'Recogida de aceite',2:'Mupis con recogida de pilas',10:'Marquesinas con recogida de pilas',6:'Aparcamientos de movilidad reducida',78:'Terrazas registradas'}.items():
    o=read('tmp/'+str(i))
    assert not o.get('properties',{}).get('exceededTransferLimit')
    count('ayto'+str(i),title,link(i),coords(o['features']),city)
utm=Transformer.from_crs(25830,4326,always_xy=True).transform
def points(p,x,y):
    for r in rows(p+'.csv'):
        if p=='centros_educativos' and r['SITUACIÓN']!='ALTA':continue
        a,b=num(r[x]),num(r[y])
        if a and b:yield utm(a,b) if a>180 else (a,b)
for k,p,t,x,y in [('educacion','centros_educativos','Centros educativos en alta con coordenadas','UTM_X','UTM_Y'),('sanitarios','centros_servicios_establecimientos_sanitarios','Establecimientos sanitarios autorizados con coordenadas','localizacion_coordenada_x','localizacion_coordenada_y'),('dea','desfibriladores_externos_fuera_ambito_sanitario','Desfibriladores externos registrados','direccion_longitud','direccion_latitud')]:
    count(k,t,cam+p,points(p,x,y))
names={}
for v in rows('farmacias.csv'):
    if v['Tipo territorio']!='Municipios' or v['Medida']!='Total':continue
    c='28'+v['Código territorio'][:3]
    names[norm(v['Territorio'])]=c
    k='farmacias'+v['Año']
    field(k,'Farmacias '+v['Año'],cam+'farmacias',mun,rate=v['Año']=='2025')
    M[c][k]=num(v['Valor'])
for path in ['transacciones_vivienda_nueva_usada_municipio','afiliados_seg_social_ultimo_dia_mes_municipio']:
    for v in rows(path+'.csv'):
        c=names.get(norm(v['Territorio']))
        if not c or v['Indicador']!='Serie':continue
        y=v['Año']
        if y<'2020' or y>'2025':continue
        if 'Tipo' in v:
            k=('nueva' if v['Tipo']=='Vivienda nueva' else 'usada')+y
            field(k,'Transacciones · '+v['Tipo']+' '+y,cam+path,mun)
            M[c].setdefault(k,[]).append(num(v['Valor']))
        elif v['Periodo']=='M12':
            field('afiliados'+y,'Afiliados a la Seguridad Social · dic '+y,cam+path,mun,'personas')
            M[c]['afiliados'+y]=num(v['Valor'])
for r in M.values():
    for k,v in r.items():
        if isinstance(v,list):r[k]=sum(v) if len(v)==4 and None not in v else None
for y in ['2023','2024']:
    table=openpyxl.load_workbook(y+'.xlsx',read_only=True,data_only=True).active.values
    header=next(table)
    url='https://www.dgt.es/export/sites/web-DGT/.galleries/downloads/dgt-en-cifras/informacion_municipal/Datos-municipales-siniestralidad/DatosMunicipalesSiniestralidad_'+y+'.xlsx'
    for i,title in enumerate(header[4:],4):
        field('dgt'+y+'_'+str(i),'DGT '+y+' · '+title,url,mun,'siniestros' if i==len(header)-4 else 'personas')
    for row in table:
        if row[0] in M:
            for i,v in enumerate(row[4:],4):M[row[0]]['dgt'+y+'_'+str(i)]=v
police='https://datos.madrid.es/dataset/300228-0-accidentes-trafico-detalle/downloads'
audit={}
grid=collections.Counter()
for y in [2023,2024,2025]:
    groups=collections.defaultdict(list)
    for v in rows('acc'+str(2027-y)+'.csv'):
        assert v['fecha'].endswith(str(y)) and v['num_expediente']
        groups[v['num_expediente']].append(v)
    titles=['Siniestros registrados','Personas implicadas · filas','Fallecidos a 24 h','Ingresos de más de 24 h','Siniestros con peatón','Siniestros con bicicleta','Siniestros con VMU','Siniestros con motocicleta','Siniestros con positivo en alcohol','Siniestros de 22 a 6 h','Siniestros con lesividad 1 a 7']
    keys=['pol'+str(y)+'_'+str(j) for j in range(len(titles))]
    for j,k in enumerate(keys):
        field(k,'Policía '+str(y)+' · '+titles[j],police,city,'personas' if j in [1,2,3] else 'siniestros')
        for r in [*B.values(),*D.values()]:r[k]=0
    for group in groups.values():
        a=group[0]
        modes=' '.join(v['tipo_vehiculo'].lower() for v in group)
        codes=[v['cod_lesividad'] for v in group]
        vals=[1,len(group),codes.count('4'),codes.count('3'),any(v['tipo_persona'].lower().startswith('peat') for v in group),'bicicleta' in modes,'vmu' in modes,'motocicleta' in modes,any(v['positiva_alcohol']=='S' for v in group),int(a['hora'].split(':')[0]) not in range(6,22),any(s in '1234567' and len(s)==1 for s in codes)]
        d=a['cod_distrito'].zfill(2)
        x,z=num(a['coordenada_x_utm']),num(a['coordenada_y_utm'])
        b=next((c for c in locate(*utm(x,z)) if c in B and c[:2]==d),None) if x and z else None
        if y==2025 and b:grid[int(x//250),int(z//250)]+=1
        for c in (d,b):
            if c in D or c in B:
                for k,v in zip(keys,vals):allrows[c][k]+=v
    audit[y]=[len(groups),sum(r[keys[0]] for r in D.values()),sum(r[keys[0]] for r in B.values())]
    print(y,audit[y])
for k in list(meta):
    if not any(r.get(k)!=None for r in allrows.values()):del meta[k]
    elif not any(r.get(k) for r in allrows.values()):print('solo ceros',k)
for k in ['dgt2024_34','farmacias2025','afiliados2025','nueva2025','educacion','sanitarios','dea','nap-metro']:
    print(k,sum(r.get(k)!=None for r in M.values()),sum(r.get(k) or 0 for r in M.values()))
print(len(meta))
save('datos/atlas_madrid.json',dict(meta=meta,datos=data,control=audit,limites=bounds,paneles=[link(23),link(35)],fecha='2026-12-13'))
save('datos/atlas_limites.json',fig)
save('datos/atlas_trafico.json',[[round(a,5),round(b,5),n] for (x,y),n in grid.items() for a,b in [utm(x*250+125,y*250+125)]])

from madrid_series import actualizar
actualizar()
