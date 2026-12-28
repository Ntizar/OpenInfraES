"""Pruebas de consistencia. Ejecutar tras evaluar.py."""
import pandas as pd,numpy as np,json
p=json.load(open('params.json'))
m,a,c=[pd.read_csv(x+'.csv') for x in ('accesos','aperturas','cierres')]
assert len(m)==len(a) and m.ine.is_unique and c.id.is_unique
assert (m.altmin.dropna()+1e-4>=m.basemin.dropna()).all()
for t in (a,c):
    assert (t.cruce<=t.res).all() and (t.diez<=t.res).all()
    assert t.loc[~t.evaluado,'VAN'].isna().all()
assert a.horas.min()>=-.01 and c.horas.max()<=.01
F=m[m.anual.notna()]
cap=sum(F[label]*size for label,size,*_ in p['flota'])
assert ((1-p['reserva'])*cap/F.ciclo_h+1e-6>=F.punta_dimension).all()
assert (F.anual<=F.anual_bus+.05).all()
assert np.isclose(c.cruce.sum(),m.loc[m.apta&(m.altenlace<=3)&(m.basemin<=30)&(m.altmin>30),'poblacion'].sum())
print('OK',len(m),len(c),len(F))
