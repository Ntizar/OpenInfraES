"""Tras gasto.py, ejecutar python observatorio.py en historico/evaluacion."""
import json,csv,gzip,base64
from pathlib import Path
def read(n):
    with open(n+'.csv',encoding='utf8') as f:return {r['ine']:r for r in csv.DictReader(f)}
a,b=read('accesos'),read('aperturas')
g=json.loads(Path('OpenInfraES-Gasto.html').read_text().split('const data=',1)[1].split(',el=id=>',1)[0])
for row in g:
    i=row[9];x=a.get(i,{});p=b.get(i,{})
    def num(k,d=x):return round(float(d[k]),5) if d.get(k) else None
    row.extend([num('lon'),num('lat'),num('basemin') if x.get('apta')=='True' else None,num('anual'),num('Q'),num('basekm'),num('CO2'),num('horas',p) if p.get('evaluado')=='True' else None,x.get('basenombre','')])
assert len(set(x[9] for x in g))==len(g)
data=base64.b64encode(gzip.compress(json.dumps(g,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode(),mtime=0)).decode()
Path('observatorio.html').write_text(Path('plantilla-observatorio.html').read_text().replace('DATOS_GZIP',data))
