"""Python 3.10+ y pdftotext. Solo se leen textos, nunca se ejecuta JS externo."""
import argparse
import json
import re
import subprocess
import time
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

BASE = 'https://mapatrafico.mitma.es/2022/'
ROOT = Path(__file__).parent


def descargar(path):
    with urlopen(BASE + quote(path), timeout=45) as response:
        return response.read()


def extraer(code, text):
    if not re.search(r'Estación:\s*'+re.escape(code)+r'\s+Calzada:\s*Total', text):
        raise ValueError('Estación distinta')
    rows = {}
    for line in text.splitlines():
        if not re.match(r'^\s*(19|20)\d\d\s', line):
            continue
        fields = line.replace(',', '.').split()
        year = int(fields.pop(0))
        if year in rows:
            rows[year] = [year,None,None,None,None,None,None,'Duplicado',None,None,None]
            continue
        if not 1960 <= year <= 2022:
            raise ValueError(line)
        notes = []
        while fields and not re.fullmatch(r'-?\d+(?:\.\d+)?', fields[-1]):
            notes.insert(0, fields.pop())
        if len(fields) not in (2, 6, 9):
            raise ValueError(line)
        days, uptime = map(int, fields[-2:])
        if not 0 <= days <= 999 or not 0 <= uptime <= 100:
            raise ValueError(line)
        values = [None]*4 if len(fields)==2 else [*map(int, fields[:3]),float(fields[3])]
        growth = list(map(float, fields[4:7])) if len(fields)==9 else [None]*3
        rows[year] = [year,*values,days,uptime,' '.join(notes),*growth]
    if not rows:
        raise ValueError('Sin filas')
    return sorted(rows.values())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--catalogo',type=Path)
    parser.add_argument('--descargar',action='store_true')
    parser.add_argument('--parquet',type=Path)
    args = parser.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    raw = args.catalogo.read_text() if args.catalogo else descargar('Visor/datos/GIS/estaciones.js').decode()
    catalog = json.loads(raw.split('=',1)[1].strip().rstrip(';'))
    result = {}
    for f in catalog['features']:
        p = f['properties']
        code = p['estación']
        if not re.fullmatch('[A-Za-z0-9_-]+',code) or code in result:
            raise ValueError(code)
        rows = []
        path = args.cache/code
        try:
            if args.descargar and not path.exists():
                time.sleep(.5)
                pdf = descargar('informes/estaciones/Históricos/'+code+'_Total.pdf')
                text = subprocess.run(['pdftotext','-layout','-','-'],input=pdf,
                                      capture_output=True,check=True,timeout=10).stdout.decode()
                extraer(code,text)
                path.write_text(text)
            if path.exists():
                rows = extraer(code,path.read_text())
        except (ValueError,OSError,subprocess.SubprocessError) as error:
            print(code,error)
        result[code] = [p['provincia'],p['carretera'],p['pk'],p['población'],*f['geometry']['coordinates'],rows]
    dest = ROOT/'series.json'
    if dest.exists():
        for code, old in json.loads(dest.read_text()).items():
            if not {r[0] for r in old[-1]} <= {r[0] for r in result[code][-1]}:
                raise ValueError('Pérdida de histórico en '+code)
    if args.parquet:
        import pyarrow as pa
        import pyarrow.parquet as pq
        names='estacion anio total ligeros pesados pct_pesados dias funcionamiento referencia crec_total crec_ligeros crec_pesados'.split()
        records=[dict(zip(names,[code,*r])) for code,v in result.items() for r in v[-1]]
        pq.write_table(pa.Table.from_pylist(records),args.parquet,compression='zstd')
    tmp = dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'),allow_nan=False))
    tmp.replace(dest)
    years = [r[0] for v in result.values() for r in v[-1] if r[1]]
    print(len(result),sum(bool(v[-1]) for v in result.values()),len(years),min(years),max(years))


if __name__ == '__main__':
    main()
