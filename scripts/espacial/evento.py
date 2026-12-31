"""Contraste descriptivo alrededor de la primera demanda H08 de SE833."""
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import mean,median
import csv,math,json,zipfile,hashlib
folder=Path(__file__).resolve().parents[2]/'historico/espacial'
stops=sum(json.loads((folder/'833.json').read_bytes())['paradas'],[])
days=[i for i in range(2,16) if date(2024,10,i).weekday()<5]
sample=days+[i+14 for i in days]
sites={}
with open('loc.csv',encoding='latin1') as f:
    for r in csv.DictReader(f,delimiter=';'):
        if r['tipo_elem']!='URB' or not r['latitud'] or not r['longitud']:continue
        lat,lon=float(r['latitud']),float(r['longitud'])
        dist=min(math.hypot((lat-y)*111050,(lon-x)*84800) for _,y,x in stops)
        if dist<=250 or 1500<=dist<=5000:
            sites[r['id']]=dict(id=r['id'],nombre=r['nombre'],metros=round(dist),lat=lat,lon=lon)
data=defaultdict(dict)
with zipfile.ZipFile('16.zip') as z,z.open('10-2024.csv') as f:
    for line in f:
        if b' 08:' not in line:continue
        r=line.replace(b'"',b'').decode('latin1').split(';')
        key=r[0]
        if key not in sites or r[7]!='N' or not r[3].isdigit() or r[2]!='URB':continue
        day=int(r[1][8:10])
        if day in sample:data[key][day,r[1][14:16]]=int(r[3])
series={}
for key,rows in data.items():
    if not all((day,t) in rows for day in sample for t in ('00','15','30','45')):continue
    values=[mean(rows[day,t] for t in ('00','15','30','45')) for day in sample]
    if min(values)>0:series[key]=values
near=[k for k in series if sites[k]['metros']<=250]
far=[k for k in series if sites[k]['metros']>=1500]
print(len(near),len(far))
assert near and len(far)>=10
def change(values):
    return mean(values[10:])/mean(values[:10])
result=[]
for k in near:
    v=series[k]
    controls=sorted(far,key=lambda j:sum((math.log(series[j][i]/v[i]))**2 for i in range(10)))[:10]
    ratio=median(change(series[j]) for j in controls)
    adjusted=mean(v[10:])-mean(v[:10])*ratio
    previous=sorted(far,key=lambda j:sum(math.log(series[j][i]/v[i])**2 for i in range(5)))[:10]
    prior=median(mean(series[j][5:10])/mean(series[j][:5]) for j in previous)
    reference=mean(v[:5])*prior
    placebo=round(100*(mean(v[5:10])/reference-1),2)
    result.append(dict(**sites[k],placebo_pct=placebo,antes=round(mean(v[:10]),1),despues=round(mean(v[10:]),1),
        control_pct=round(100*(ratio-1),2),diferencia=round(adjusted,1),controles=controls,
        diferencia_pct=round(100*(change(v)/ratio-1),2)))
result.sort(key=lambda r:r['metros'])
out=dict(puntos=result,ruido_pct=median(abs(r['placebo_pct']) for r in result),
    aviso='SE833, octubre de 2024. Diferencia relativa frente a puntos de control, no efecto causal ni error de coches retirados.',
    dias=sample,controles=len(far),mediana_pct=median(r['diferencia_pct'] for r in result),
    fuentes=[{'url':Path(k+'.url').read_text().strip(),'sha256':hashlib.sha256(Path(p).read_bytes()).hexdigest()} for k,p in [('16','16.zip'),('loc','loc.csv')]])
print(result[:1],out['mediana_pct'])
(folder/'evento833.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))
