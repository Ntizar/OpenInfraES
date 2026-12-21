"""python territorio/paneles.py Paneles_Solares_2026.zip (GDAL 3)."""
import collections
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

URL = 'https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_PANELES_SOLARES_2026'
ZIP = 'https://geoportal.madrid.es/fsdescargas/IDEAM_WBGEOPORTAL/SATELITE/PANELES_SOLARES/PR_2026/Paneles_Solares_2026.zip'
EXPECTED = {'Solar sin distinguir':22035,'Térmica':6,'Fotovoltaica':290}


def split(items, depth=4):
    if not depth:
        yield items
        return
    axis = depth % 2
    items.sort(key=lambda f:f['bbox'][axis])
    mid = len(items)//2
    yield from split(items[:mid],depth-1)
    yield from split(items[mid:],depth-1)


def generate(src):
    folder = Path(__file__).parent/'28079-solar-2026'
    cmd = ['ogr2ogr','-f','GeoJSONSeq','-t_srs','EPSG:4326','/vsistdout/','/vsizip/'+str(src.resolve())]
    features = []
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for line in proc.stdout:
            f = json.loads(line)
            g = f['geometry']
            if g['type'] not in ('Polygon','MultiPolygon'):
                raise ValueError(g['type'])
            polygons = [g['coordinates']] if g['type']=='Polygon' else g['coordinates']
            x,y = zip(*(pt for poly in polygons for ring in poly for pt in ring))
            f['bbox'] = [min(x),min(y),max(x),max(y)]
            features.append(f)
        if proc.wait():
            raise RuntimeError('Error GDAL')
    counts = collections.Counter(f['properties']['TIPOLOGIA'] for f in features)
    if counts != EXPECTED or len({f['properties']['ID'] for f in features}) != len(features):
        raise ValueError('Revisar edición o duplicados')
    folder.mkdir(exist_ok=True)
    index = dict(total=len(features),tipologias=counts,fuente='Ayuntamiento de Madrid · Geoportal',
                 licencia='CC BY 4.0',fecha='2026-03-30',url=URL,descarga=ZIP,
                 sha256=hashlib.sha256(src.read_bytes()).hexdigest(),partes=[])
    for i,group in enumerate(split(features)):
        name = f'{i:02}.geojson.gz'
        bbox = [(min if k<2 else max)(f['bbox'][k] for f in group) for k in range(4)]
        for f in group:
            del f['bbox']
        data = json.dumps(dict(type='FeatureCollection',features=group),ensure_ascii=False,separators=(',',':'))
        blob = gzip.compress(data.encode(),compresslevel=6,mtime=0)
        (folder/name).write_bytes(blob)
        index['partes'].append(dict(slug=str(i),fichero=name,n=len(group),bbox=bbox,
                                    sha256=hashlib.sha256(blob).hexdigest()))
    (folder/'index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n')


if __name__ == '__main__':
    generate(Path(sys.argv[1]))
