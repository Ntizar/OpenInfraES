"""Pruebas del conjunto de referencia. Revisar cortes al actualizar las fuentes."""
from pathlib import Path
import json,base64,gzip
D=json.loads(Path('series.json').read_text())
assert len(D['g'])==len({r[0] for r in D['g']})
for y in [4,7,10]:
 assert all((r[y+1] or 0)<=(r[y+2] or 0)+.01 for r in D['g'])
assert sum(r[10]!=None for r in D['g'])==6853
assert abs(sum(r[11] or 0 for r in D['g'])-1795144302.06)<.01
assert sum(r[8]!=None and r[11]!=None for r in D['g'])==819
def series(label):return next(r[2:] for r in D['ine'] if r[1]==label)
assert series('Transporte urbano regular por autobús')==series('Total Nacional')
assert sum(r[3] for r in D['train'])==sum(r[4] for r in D['train'])
for net,wd,we in [('Bus Madrid',26234,20084),('Cercanías',4677,3675)]:
 rows=[r for r in D['routes'] if r[0]==net]
 assert sum(x[4] for x in rows)==wd and sum(x[5] for x in rows)==we
assert all(x[5]>0 and x[6].startswith('https://contractaciopublica.cat/') for x in D['contracts'])
assert len(D['od'])==len(set(r[0] for r in D['od']))
assert json.loads(gzip.decompress(base64.b64decode(Path('series.html').read_text().split("atob('")[1].split("'")[0])))==D
print('OK')
