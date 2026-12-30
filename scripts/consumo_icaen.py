"""Ejecutar desde la raíz. CSV opcional para reproducir un corte local."""
import csv
import datetime
import hashlib
import io
import json
import sys
import urllib.request
from pathlib import Path

BASE = 'https://analisi.transparenciacatalunya.cat/'
URL = BASE + 'resource/8idm-becu.csv?$limit=400000'
D = Path('datos')
ID = 'electricidad-municipal-icaen'
SECTORES = dict(zip('134567', 'primario industria construccion transporte servicios hogares'.split()))


def generar(raw):
    filas = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    if not 59359 <= len(filas) < 400000:
        raise ValueError('Revisar cobertura o límite de descarga')
    geo = {}
    for prov in ['08', '17', '25', '43']:
        for f in json.loads((D / 'municipios' / (prov+'.geojson')).read_text())['features']:
            geo[f['properties']['cod_ine']] = f['geometry']
    serie = {}
    nombres = {}
    for r in filas:
        ine, year, sector = r['cdmun'], int(r['any']), r['codi_sector']
        k = ine, year, SECTORES[sector]
        if k in serie or ine not in geo:
            raise ValueError(k)
        nota = r['observacions']
        v = int(r['consum_kwh']) if r['consum_kwh'] else None
        if (v is None) != ('secret estadístic' in nota) or (v is not None and v < 0):
            raise ValueError(k)
        serie[k] = (v, nota)
        nombres[ine, year] = r['municipi']
    year = max(y for _, y, _ in serie)
    if any((i,y,s) not in serie for i in geo for y in range(2013,year+1)
           for s in ('servicios','hogares')):
        raise ValueError('Corte incompleto')
    features = []
    for ine in sorted(geo):
        p = dict(cod_ine=ine, municipio=nombres[ine, year], anio=year)
        for s in SECTORES.values():
            v, nota = serie.get((ine,year,s), (None,''))
            p[s] = 'Confidencial' if nota and v is None else 'Sin registro' if v is None else v
            if 'energètic' in nota:
                p[s] = str(p[s]) + ' (incluye sector energético)'
        features.append(dict(type='Feature', geometry=geo[ine], properties=p))
    recibo = dict(fuente='ICAEN',editor="Institut Català d’Energia",url=BASE+'d/8idm-becu',
        licencia='https://administraciodigital.gencat.cat/ca/dades/dades-obertes/informacio-practica/llicencies/',
        metodo='CSV municipal por sector, kWh anuales. Unión por código INE con límites de OpenInfraES.',
        descargado=datetime.date.today().isoformat(),features=len(features),desde=2013,hasta=year,
        sha256_origen=hashlib.sha256(raw).hexdigest(),registros=len(serie),sectores=SECTORES,
        confidenciales=sum(v is None for v,_ in serie.values()), descarga=URL)
    for ext, data in [('.geojson',dict(type='FeatureCollection',features=features)),
                      ('_recibo.json',recibo)]:
        path = D/(ID+ext)
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(',',':'))+'\n')
        tmp.replace(path)
    path = D/(ID+'.csv')
    tmp = path.with_suffix('.tmp')
    with tmp.open('w', newline='') as out:
        w = csv.writer(out, lineterminator='\n')
        w.writerow(['ine','anio','sector_icaen','kwh','confidencial','incluye_energia'])
        for code, s in SECTORES.items():
            for (i,y,sector), (v,nota) in sorted(serie.items()):
                if s == sector:
                    w.writerow([i,y,code,v,int(v is None),int('energètic' in nota)])
    tmp.replace(path)
    recibo['huellas']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (path,D/(ID+'.geojson'))}
    (D/(ID+'_recibo.json')).write_text(json.dumps(recibo,ensure_ascii=False,indent=2)+'\n')
    print(recibo)


if __name__ == '__main__':
    generar(Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else urllib.request.urlopen(URL,timeout=120).read())
