from pathlib import Path
import pandas as pd,json,base64,gzip,csv,subprocess
from obtener import urls
def load(f):return json.loads(Path(f).read_text())
D={}
def finance(y):
 db=f'Liquidaciones{y}.accdb'
 if not Path(db).exists():
  subprocess.run(['curl','-fsSL',f'https://serviciostelematicosext.hacienda.gob.es/SGFAL/CONPREL/Consulta/DescargaFichero?CCAA=&TipoDato=Liquidaciones&Ejercicio={y}&TipoPublicacion=Access','-o',db+'.zip'],check=True)
  subprocess.run(['unzip','-o',db+'.zip',db],check=True)
 def table(t):
  path=Path(f'{y}{t}')
  if not path.exists():
   with path.open('wb') as out:subprocess.run(['mdb-export',db,t],stdout=out,check=True)
  return pd.read_csv(path,dtype={'cdfgr':str})
 a=table('tb_inventario');d=table('tb_funcional_cons')
 a=a[(a.id==a.idente)&a.codbdgel.str.endswith('AA000')&a.id.isin(d.id)].copy()
 a['ine']=a.codbdgel.str[:5]
 d.cdfgr=d.cdfgr.str.strip()
 z=d[d.cdfgr.isin(['44','441'])].pivot_table(index='id',columns='cdfgr',values='importe',aggfunc='sum')
 a=a.join(z,on='id').set_index('ine')
 assert a.index.is_unique and a.poblacion.min()>0
 print(y,len(a),a['441'].count(),a['441'].sum(),a.poblacion.sum(),a['441'].sum()/a.poblacion.sum())
 return a
F=[finance(y) for y in range(2022,2025)]
assert abs(F[1]['441'].sum()-1682924519.72)<.1
names={x[9]:x[:3] for x in json.loads(Path('OpenInfraES-Gasto.html').read_text().split('const data=')[1].split(',el=id=>')[0])}
provs={k[:2]:v[1:] for k,v in names.items()}
D['g']=[]
for i in sorted(set().union(*(set(f.index) for f in F))):
 name=next(f.loc[i,'nombreppal'].strip() for f in F[::-1] if i in f.index)
 D['g'].append([i,name,*provs.get(i[:2],['—','—']),*[v for f in F for v in ([int(f.loc[i,'poblacion']),*[None if pd.isna(f.loc[i,j]) else round(f.loc[i,j],2) for j in ('441','44')]] if i in f.index else [None]*3)]])
p=F[2].index.intersection(F[1].index);p=[i for i in p if all(pd.notna(f.loc[i,'441']) for f in F[1:])]
print('panel',len(p),[f.loc[p,'441'].sum() for f in F[1:]])
D['ine']=[]
for table in ['49359','49360','49361']:
 rows={}
 for r in list(csv.reader(open(table+'.csv',encoding='utf-8-sig'),delimiter=';'))[1:]:
  if r[-3]!='Viajeros transportados' or r[-2]<'2022M01':continue
  label=next(x for x in r[:-3][::-1] if x) if table!='49361' else ' · '.join(r[:2])
  v=r[-1].replace('.','')
  if v.isdigit():rows.setdefault(label,{})[r[-2]]=int(v)*1000
 for label,x in rows.items():
  def total(y,n):
   a=[x.get(f'{y}M{j:02}') for j in range(1,n+1)]
   return sum(a) if None not in a else None
  D['ine'].append([table,label,*[total(y,12) for y in (2022,2023,2024,2025)],total(2025,10),total(2026,10)])
print('ine',D['ine'][0],next(r for r in D['ine'] if r[1]=='Transporte especial escolar'))
D['routes']=[];D['stops']=[]
for i,z in enumerate(['crtm','renfe']):
 label=['Bus Madrid','Cercanías'][i]
 D['routes']+=[[label,*x] for x in load('oferta.json')[i]]
 D['stops']+=[[label,*x] for x in load(z+'.zip.json')]
e=pd.read_csv('estaciones.csv',sep=';');e.columns=['code','name','area','hour','up','down']
D['train']=[]
for (code,name,area),g in e.groupby(['code','name','area']):
 D['train'].append([str(code).zfill(5),name,area,int(g.up.sum()),int(g.down.sum()),g.loc[g.up.idxmax(),'hour'],int(g.up.max())])
Z=pd.read_csv('zonas.csv',sep='|',dtype=str)
zones={k:', '.join(sorted({names[x][0] for x in v if x in names})) for k,v in Z.groupby('municipio_mitma').municipio_ine}
flows=load('flujos.json')
maps=[{x[0]:x[1:] for x in l} for l in flows.values()]
D['od']=[[i,zones.get(i,'—'),*[d.get(i,[None])[0] for d in maps],*maps[-1].get(i,[None]*4)[1:]] for i in sorted(set().union(*maps))]
D['contracts']=[]
seen=set()
for x in load('cat.json'):
 key=(x['codi_organ'],x['codi_expedient'],x.get('numero_lot',''))
 if key in seen:continue
 seen.add(key)
 if not x['import_adjudicacio_sense'].replace('.','',1).isdigit():continue
 val=float(x['import_adjudicacio_sense'])
 if val<=0:continue
 D['contracts'].append([x['data_formalitzacio_contracte'][:10],x['nom_organ'],key[1],key[2],x['denominacio'],val,x['enllac_publicacio']['url']])
print({k:len(v) for k,v in D.items()})
Path('series.json').write_text(json.dumps(D,separators=(',',':'),ensure_ascii=False,allow_nan=False))
block=base64.b64encode(gzip.compress(Path('series.json').read_bytes(),mtime=0)).decode()
Path('series.html').write_text(Path('plantilla-series.html').read_text().replace('DATA_HERE',block))
