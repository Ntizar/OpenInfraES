"""Empaquetado de indicadores. Ejecutar desde raíz tras model.py y em.py."""
import json,openpyxl,collections,hashlib,datetime,pathlib
def read(n):return json.load(open(n))
d=read('result.json')
for j,r in enumerate(d['secciones']):
    lanes=list(map(int,r['osm']))
    assert all(n>0 for n in lanes)
    tests=[[t['load'][j] for t in s['pruebas']] for s in d['ambitos']]
    assert all(len(t)==3 for t in tests)
    r['hora']=[round(sum(sum(a[l] for a in t)/3 for t in tests)) for l in [0,1]]
    def ratio(k,c,m,op):
        return round(max(r['imd'][-1]*k/sum(lanes)/c+sum(op([a[l] for a in t]) for t in tests)*m/lanes[l]/c for l in [0,1]),3)
    r['indices']=[ratio(.07,1800,f,lambda a:sum(a)/3) for f in [0,.25,.5,.75,1]]
    r['rango']=[ratio(.06,2000,(.34/1.35)/(.46/1.25),min),ratio(.085,1600,(.58/1.18)/(.46/1.25),max)]
for s in d['ambitos']:
    for a in s['pruebas']:
        assert a['coverage']>.90
        del a['load']
hours=collections.defaultdict(dict)
for line,m,h,n in read('em.json'):
    hours['E5' if line=='405' else line.lstrip('0'),m][h]=n
d['emt']={}
for (line,m),values in hours.items():
    d['emt'].setdefault(line,{})[m]=sum(values.values())
d['emtH08']={line:{m:values['H08'] for (l,m),values in hours.items() if l==line and 'H08' in values} for line in d['emt']}
def rows(p):return list(openpyxl.load_workbook(open(p,'rb'),read_only=True,data_only=True).active.values)
d['renfe']={}
for _,name,_,period,up,down in rows('ren.csv')[1:]:
    if name in ['VICALVARO','VALLECAS','COSLADA','SANTA EUGENIA','ASAMBLEA DE MADRID-ENTREVIAS','EL POZO','SAN FERNANDO DE HENARES']:
        d['renfe'].setdefault(name,{})[period]=[up,down]
d['metro']={r[1].date().isoformat():r[2] for r in rows('evo') if isinstance(r[1],datetime.datetime) and r[2] is not None}
d['fuentes']={
 'MITMA · datos explotados, 18–20 marzo 2025':'https://movilidad-opendata.mitma.es/',
 'EMT Madrid · línea y franja':'https://datos.madrid.es/dataset/900028-0-emt-demanda-autobus',
 'CRTM · demanda provisional de red':'https://www.arcgis.com/home/item.html?id=a7210254c4514a19a51b1617cfd61f75',
 'Renfe · Madrid 2018 CC BY 4.0':'https://data.renfe.com/dataset/57249df2-b1af-485f-bc1c-7436b0622477',
 '© OpenStreetMap · ODbL 26/12/2026':'https://download.geofabrik.de/europe/spain/madrid.html',
 'DGC estatal':'https://mapadetrafico.transportes.gob.es/',
 'DGC Madrid':'https://www.comunidad.madrid/servicios/transportes/estudio-intensidad-media-diaria-imd'}
d['sha256']={f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest() for f in ['od.gz','od19.gz','od20.gz','madrid.pbf','emt.zip','emt.csv','evo','ren.csv','emtgt.zip','zonificacion_distritos.shp']}
d['aviso']='Escenario 08–09 h, sin calibrar. Giros simulados, sin conteos de giro. IMD 2024 × 7 % repartida por carril + viajes asignados por sentido. Capacidad supuesta de 1.800 veh/h/carril. Índices al 0, 25, 50, 75 y 100 % del saldo. Sin fecha de saturación.'
assert len(d['secciones'])==10 and len(d['emt'])==13
out=pathlib.Path('historico/sureste.json')
out.with_suffix('.tmp').write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')))
out.with_suffix('.tmp').replace(out)
