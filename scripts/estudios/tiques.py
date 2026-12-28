from base import *
from collections import defaultdict
import io,zipfile
counts=defaultdict(lambda:[0,0])
with zipfile.ZipFile(I/'tickets') as z:
    f=io.TextIOWrapper(z.open(z.namelist()[0]),encoding='utf-8-sig')
    rows_=csv.reader(f,delimiter=';')
    header=next(rows_)
    assert header[2]=='fecha_inicio' and header[10]=='minutos_tique'
    for r in rows_:
        if len(r)!=12 or not r[10].isdigit():continue
        k=(r[2][:7],'79'+r[4].zfill(2),r[5],r[7],r[8],r[2][11:13])
        a=counts[k]
        a[0]+=1
        a[1]+=int(r[10])
publish('tiques','SER · tiques por barrio y hora',['Mes','ZT84','Distrito','Barrio','Tipo','Hora inicio','Tiques','Minutos medios'],
    ([*k,n,round(m/n,1)] for k,(n,m) in sorted(counts.items()) if n>=10),
    'Ayuntamiento de Madrid. Fichero del tercer trimestre de 2026. Hora de inicio. Celdas con al menos diez tiques. El tiempo autorizado no acredita presencia ni incluye todos los residentes.',['tickets'])
