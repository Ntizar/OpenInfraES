"""Publica tablas agregadas sin identificadores personales. Solo entradas comprobadas."""
from pathlib import Path
import csv, json, hashlib, os
I=Path(os.environ['INSUMOS'])
OUT=Path('historico/estudios')
OUT.mkdir(exist_ok=True,parents=True)
def rows(name,sep=';'):
    with (I/name).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.reader(f,delimiter=sep)

def publish(key,title,columns,data,note,files):
    data=list(data)
    assert data and all(len(r)==len(columns) for r in data)
    sources=json.loads((I/'manifest.json').read_text())
    refs=[]
    for f in files:
        with (I/f).open('rb') as stream:
            refs.append(dict(url=sources[f],sha256=hashlib.file_digest(stream,'sha256').hexdigest()))
    obj=dict(id=key,titulo=title,campos=columns,nota=note,fuentes=refs,filas=data)
    raw=json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    print(key,len(data),len(raw))
    (OUT/(key+'.json')).write_text(raw,encoding='utf8')
