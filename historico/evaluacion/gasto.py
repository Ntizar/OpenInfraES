"""Ejecutar tras evaluar.py desde historico/evaluacion. Requiere mdbtools y unzip.
Liquidación consolidada 2023 de Hacienda. El informe se genera localmente.
"""
import subprocess
from pathlib import Path
src=Path('conprel2023')
src.mkdir(exist_ok=True)
db=src/'Liquidaciones2023.accdb'
if not db.exists():
    url='https://serviciostelematicosext.hacienda.gob.es/SGFAL/CONPREL/Consulta/DescargaFichero?CCAA=&TipoDato=Liquidaciones&Ejercicio=2023&TipoPublicacion=Access'
    subprocess.run(['curl','-fsSL',url,'-o',str(src/'datos.zip')],check=True)
    subprocess.run(['unzip','-o',str(src/'datos.zip'),db.name,'-d',str(src)],check=True)
for t in ('tb_inventario','tb_funcional_cons'):
    with open(src/t,'wb') as out:
        subprocess.run(['mdb-export',str(db),t],stdout=out,check=True)
import pandas as pd,numpy as np, json
from pathlib import Path

a=pd.read_csv(src/'tb_inventario')
a=a[(a.id==a.idente)&a.codbdgel.str.endswith('AA000')].copy()
a['ine']=a.codbdgel.str[:5]
d=pd.read_csv(src/'tb_funcional_cons',dtype={'cdfgr':str,'cdcta':str})
d.cdfgr=d.cdfgr.str.strip();d.cdcta=d.cdcta.str.strip()

d=d[d.cdcta.isin(list('123456789'))]
z=d[d.cdfgr.isin(['44','441','4411','4412'])].pivot_table(index=['id','cdcta'],columns='cdfgr',values='importe',aggfunc='sum')

b=z.groupby(level=0).sum(min_count=1)
a=a[a.id.isin(d.id)][['ine','id','nombreppal','poblacion']].join(b,on='id')
g=pd.DataFrame([[*x['geometry']['coordinates'][:2],*[x['properties'][k] for k in ['cod_ine','municipio','provincia','ccaa','poblacion_2023']]] for x in json.load(open('../../datos/perfil_municipal.geojson'))['features']],columns=['lon','lat','ine','municipio','provincia','ccaa','padron'])

m=g.merge(a,on='ine',how='left',validate='one_to_one')




for ine,prov,cc in [('46066','Valencia','Comunitat Valenciana'),('46152','Valencia','Comunitat Valenciana'),('50156','Zaragoza','Aragón')]:
 if ine not in set(m.ine):
  row=a[a.ine==ine].copy()
  row['municipio']=row.nombreppal.str.strip();row['provincia']=g[g.ine.str[:2]==ine[:2]].provincia.iloc[0];row['ccaa']=cc
  m=pd.concat([m,row],ignore_index=True)
m['tramo']=pd.cut(m.poblacion,[0,1000,5000,20000,100000,10000000],labels=['Hasta 1.000','1.001–5.000','5.001–20.000','20.001–100.000','Más de 100.000'])
m['e441']=m['441']/m.poblacion
m['e44']=m['44']/m.poblacion
f=pd.read_csv('accesos.csv',dtype={'ine':str})
f=f[(f.E4==f.ciclo_h)&(f.E8+f.E16+f.Bus==0)&(f.Q<=24)&(f.poblacion<=5000)].copy()
f['variable']=f.OPEX-f.E4*10000
f['evitable']=f.variable*(8/12)*0.5
f['flex']=f.anual-f.evitable
f['flexCO2']=f.CO2/3
f['basehab']=f.anual/f.poblacion;f['flexhab']=f.flex/f.poblacion
m=m.merge(f[['ine','anual','Q','evitable','flex','flexCO2','basehab','flexhab','eur_viaje']],how='left',on='ine')
def summary(keys):
 x=m[m.id.notna()].groupby(keys,observed=True).agg(mun=('id','count'),hab=('poblacion','sum'),detalle=('441','count'),gasto=('441','sum'),total=('44','sum'))
 x['porhab']=x.gasto/x.hab;x['porhab44']=x.total/x.hab
 return x




assert m.id.count()==6735 and m.ine.is_unique and (m['441'].fillna(0)<=m['44'].fillna(0)+.01).all()
assert np.isclose(m['441'].sum(),1682924519.72) and len(f)==5463
cols=['municipio','provincia','ccaa','poblacion','441','44','padron','anual','evitable','ine']
data=m[cols].sort_values('municipio')
from paquetes import escribir
municipios=data.to_json(orient='values',double_precision=2)
escribir('municipios-gasto.json',municipios.encode())
html=Path('gasto.html').read_text().replace('/*DATOS*/',municipios)
escribir('OpenInfraES-Gasto.html',html.encode())
