"""Ejecutar con python scripts/od_dias.py /tmp/od 2025-03-18 7"""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.request

BASE = 'https://movilidad-opendata.mitma.es/estudios_basicos/por-distritos/viajes/ficheros-diarios/'
IDS = [f'28079{i:02}' for i in range(1,22)]
N = len(IDS)

def daily(day, cache):
    stamp = day.strftime('%Y%m%d')
    url = BASE + f'{day:%Y-%m}/{stamp}_Viajes_distritos.csv.gz'
    path = cache / (stamp+'.gz')
    if not path.exists():
        tmp = path.with_suffix('.part')
        urllib.request.urlretrieve(url, tmp)
        tmp.replace(path)
    with path.open('rb') as f:
        sha = hashlib.file_digest(f,'sha256').hexdigest()
    a = [[0.0]*24 for _ in range(N*N)]
    seen = set()
    with subprocess.Popen(['gzip','-dc',path],stdout=subprocess.PIPE) as z:
        header = z.stdout.readline().strip().split(b'|')
        if [header[i] for i in (0,1,2,3,13)] != [b'fecha',b'periodo',b'origen',b'destino',b'viajes']:
            raise ValueError(header)
        # Keep the buffered reader for the first block and all subsequent rows.
        for line in z.stdout:
            if line[12:17]!=b'28079' or line[20:25]!=b'28079':
                continue
            fields = line.split(b'|')
            i,j = IDS.index(fields[2].decode()), IDS.index(fields[3].decode())
            h = int(fields[1])
            if fields[0].decode()!=stamp or not 0<=h<24:
                raise ValueError(day)
            seen.add((i,h))
            a[i*N+j][h] += float(fields[13])
        if z.wait() or len(seen)!=24*N:
            raise ValueError(f'Fuente incompleta {day}')
    return dict(url=url,sha256=sha,viajes=[[round(x) if x else None for x in row] for row in a])

if __name__=='__main__':
    cache = Path(sys.argv[1])
    cache.mkdir(exist_ok=True,parents=True)
    start = dt.date.fromisoformat(sys.argv[2])
    for n in range(int(sys.argv[3])):
        day = start + dt.timedelta(days=n)
        data = daily(day,cache)
        out = Path(f'historico/od/{day}.json')
        out.parent.mkdir(exist_ok=True)
        tmp = out.with_suffix('.part')
        tmp.write_text(json.dumps(data,separators=(',',':'),allow_nan=False))
        tmp.replace(out)
