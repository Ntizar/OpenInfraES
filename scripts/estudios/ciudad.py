from base import *
from collections import Counter,defaultdict
import openpyxl
def num(s):
    try:return float(s.strip().replace('%','').replace(',','.'))
    except ValueError:return None

parks=[]
files=['300346_'+i for i in ['1','9','11']]+['dump300346_'+i for i in ['3','5','8','13','15']]
for f in files:
    for r in rows(f,',' if f.startswith('dump') else ';'):
        if f.startswith('dump'):r=r[1:]
        if len(r)<12 or not r[0].isdigit() or not r[1].isdigit():continue
        parks.append([f'{r[0]}-{int(r[1]):02}',r[2].strip(),r[3],r[7].strip(),*map(num,[r[5],r[8],r[9],r[10],r[11]])])
for row in parks:
    row.append('Revisar porcentaje' if any(n is not None and not 0<=n<=100 for n in row[-2:]) else '')
publish('parking','Ocupación mensual de aparcamientos',['Mes','Aparcamiento','Código PAR','Distrito','Plazas','Días','Vehículos/día','Ocupación %','9–21 h %','Control'],sorted(parks,reverse=True,key=lambda x:x[:3]),'Ayuntamiento de Madrid. Rotación en públicos y mixtos. Enero de 2019 a noviembre de 2026. La cobertura por recinto varía. No aplicar a los disuasorios.',files)
f='900043_0'
publish('bici','BiciMAD · viajes diarios',['Día','Viajes'],sorted([[r[0],int(r[1])] for r in rows(f) if len(r)==2 and r[1].isdigit()],reverse=True),'EMT Madrid · total diario del sistema, sin asignación a estaciones.',[f])
flota=[]
f='300241_0'
for year in range(2015,2027):
    day=f'{year}-01-01'
    c=Counter((r[3].strip(),r[4].strip(),r[7].strip(),r[9].strip()) for r in rows(f,',') if len(r)==11 and r[1][:10]<=day<r[2][:10])
    flota.extend([year,*k,n] for k,n in c.items())
publish('flota','EMT · capacidad de flota por modelo',['1 de enero','Marca','Modelo','Energía (código)','Capacidad declarada','Vehículos'],sorted(flota,reverse=True),'EMT Madrid. Registros con alta vigente al corte y baja posterior. No presupone la asignación de vehículos a líneas.',[f])
def book(f):return openpyxl.load_workbook((I/f).open('rb'),read_only=True,data_only=True)
f='300342_6'
v=[list(r[:4]) for r in book(f).worksheets[0].values if len(r)>3 and isinstance(r[3],(int,float)) and str(r[2]).isdigit()]
publish('velocidad','EMT · velocidad en línea 2014–2018',['Línea','Denominación','Año','Velocidad (km/h)'],v,'EMT Madrid. Hoja histórica de velocidad en línea. Media anual, sin resolución horaria.',[f])
files=['300342_'+str(i) for i in range(6)]
q=[]
for f in files:
    sheet=book(f).active
    for r in sheet.iter_rows(min_row=6,values_only=True):
        if not r[2] or r[0] is None:continue
        values=[round(x,3) if isinstance(x,(int,float)) else None for x in r[3:15]]
        if any(x!=None for x in values):q.append([sheet.title[-4:],str(r[0]),str(r[1]),r[2],*values])
for row in q:
    for j in range(4,16):
        if not any(r[j] for r in q if r[0]==row[0]):row[j]=None
publish('calidad','EMT · cumplimiento del criterio de ocupación',['Año','Código','Línea','Nombre']+[str(i) for i in range(1,13)],sorted(q,reverse=True),'EMT Madrid. Porcentaje mensual de viajes que cumplen el máximo de asientos más 3,75 viajeros por m² libre. No equivale al porcentaje de plazas ocupadas. Se omiten meses completos sin valores positivos.',files)
files=['300596_47']+sorted(p.name for p in I.glob('emt*_*') if p.stat().st_size>10000)
d=defaultdict(lambda:defaultdict(lambda:[0,0]))
years=defaultdict(set)
for f in files:
    with (I/f).open('rb') as stream:
        sample=stream.read()
    try:sample.decode('utf-8-sig');enc='utf-8-sig'
    except UnicodeDecodeError:enc='cp1252'
    for r in csv.reader((I/f).open(encoding=enc),delimiter=';'):
        if len(r)==1 and len(r[0].split())==6:
            a,b,_,c,e,g=r[0].split()
            r=[a,b,c,e,g]
        if len(r)==7 and r[6].isdigit():
            r=[r[0],r[3],'Todos',r[4],r[6]]
        if len(r)!=5 or not r[4].isdigit():continue
        r[0]=r[0].zfill(3)
        day=r[1][:10]
        if day[4]!='-':
            from datetime import datetime
            day=datetime.strptime(day,'%d/%m/%Y').date().isoformat()
        years[f].add(day[:4])
        pair=d[r[0],r[2],r[3].zfill(2)][day[:7]]
        pair[0]+=int(r[4])
        pair[1]+=1
months=sorted(set(k for m in d.values() for k in m))
print(months)
for y in sorted(set(m[:4] for m in months)):
    subset=[m for m in months if m.startswith(y)]
    publish('dotacion'+y,'EMT · dotación por franja '+y,['Línea','Día tipo','Franja']+subset,
        ([*k,*[round(v[t][0]/v[t][1],2) if t in v else None for t in subset]]
         for k,v in sorted(d.items()) if any(t in v for t in subset)),
        'EMT Madrid. Media de autobuses por línea, tipo de día y franja en las fechas con registro. LA laborable, SA sábado, FE festivo. Todos indica que el fichero no distingue tipo de día. No sumar franjas. Solo se muestran meses disponibles.',
        [f for f in files if y in years[f]])
