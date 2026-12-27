"""Madrid. Ejecutar desde la raíz con openpyxl y shapely. Publica solo agregados."""
import collections
import csv
import hashlib
import io
import json
import pathlib
import urllib.request

from openpyxl import load_workbook
from shapely.geometry import shape, Point

BASE = pathlib.Path('historico/movilidad-madrid.json')
URLS = {
    'viajes': 'https://www.arcgis.com/sharing/rest/content/items/6afd4db8175d4902ada0803f08ccf50e/data',
    'zonas': 'https://services5.arcgis.com/UxADft6QPcvFyDU1/arcgis/rest/services/ZonificacionZT1259/FeatureServer/0/query?where=1%3D1&outFields=ZT1259&outSR=4326&geometryPrecision=5&f=geojson',
    'padron': 'https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/2881.csv'
}


def features(path):
    return json.loads(pathlib.Path(path).read_bytes())['features']


def generar(raw):
    geo = {f['properties']['zt84']: shape(f['geometry']).buffer(0)
           for f in features('datos/crtm-esm24.geojson')}
    def zona(p):
        matches = [k for k, g in geo.items() if g.contains(p)]
        return matches[0] if len(matches) == 1 else None
    ids = {}
    for f in json.loads(raw['zonas'])['features']:
        g = shape(f['geometry']).buffer(0)
        k = zona(g.representative_point())
        assert k and g.intersection(geo[k]).area >= .95 * g.area
        ids[f['properties']['ZT1259']] = k
    assert len(ids) == 1259 and len(geo) == 84 and set(ids.values()) == set(geo)
    data = {k:dict(n=0, viajes=0, tp=0, internos=0, destinos={}, estaciones=[]) for k in geo}
    od = collections.defaultdict(collections.Counter)
    muestra = collections.Counter()
    total = 0
    rows = load_workbook(io.BytesIO(raw['viajes']), read_only=True).active.values
    header = next(rows)
    assert header[11:13] == ('VORIZT1259','VDESZT1259') and header[17:19] == ('MODO_PRIORITARIO','ELE_G_POND_ESC2')
    for row in rows:
        a, b = [ids.get(i) for i in row[11:13]]
        modo, peso = row[17:19]
        assert peso > 0
        total += peso
        if not a:
            continue
        d = data[a]
        d['n'] += 1
        d['viajes'] += peso
        if modo in (1,2,3,4,5,6):
            d['tp'] += peso
        if a == b:
            d['internos'] += peso
        elif b:
            od[a][b] += peso
            muestra[a,b] += 1
    assert 15_840_000 < total < 15_850_000
    for k,d in data.items():
        d['destinos'] = {b:round(n) for b,n in od[k].most_common() if muestra[k,b]>=10}
        for key in ('viajes','tp','internos'):
            d[key] = round(d[key])
    for name, sex, year, value in csv.reader(io.StringIO(raw['padron'].decode('utf-8-sig')), delimiter=';'):
        k = name[:5]
        if sex == 'Total' and year in ('2018','2024') and k in data and k.startswith('28'):
            data[k]['p'+year] = int(value.replace('.',''))
    assert sum('p2018' in d and 'p2024' in d for d in data.values()) == 50
    years = list(range(2018,2025))
    series = collections.defaultdict(dict)
    for y in years:
        for f in features(f'datos/trafico-madrid-estaciones-anual/{y}.geojson'):
            p = f['properties']
            ident = (p['carretera'],p['estacion'],p['km'])
            assert y not in series[ident]
            series[ident][y] = (p['imd'],Point(f['geometry']['coordinates']))
    for ident, values in sorted(series.items()):
        if not all(y in values and values[y][0] and values[y][0]>0 for y in years):
            continue
        pts = [values[y][1] for y in years]
        k = zona(pts[-1])
        if k and all(geo[k].contains(p) and p.distance(pts[-1])<.001 for p in pts):
            data[k]['estaciones'].append([*ident,[values[y][0] for y in years]])
    assert sum(len(d['estaciones']) for d in data.values())>300
    out = dict(fuentes=URLS, sha256={k:hashlib.sha256(v).hexdigest() for k,v in raw.items()},
               anios=years, zonas=data)
    tmp = BASE.with_suffix('.tmp')
    tmp.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    tmp.replace(BASE)


if __name__ == '__main__':
    generar({k:urllib.request.urlopen(v, timeout=120).read() for k,v in URLS.items()})
