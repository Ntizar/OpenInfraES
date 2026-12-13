"""Inventario del esquema publicado y comparación con fuentes que tienen adaptador."""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
if __package__:
    from . import gis, perfil_municipal
else:
    import gis, perfil_municipal

def resumen():
    capas=gis.read('esquema.json')['capas']
    return {c['id']:dict(campos=sorted(c['campos']),claves=[x['campo'] for x in c['claves']],
                         muestra=c['muestra'],objetos=c['features']) for c in capas}

def diferencias(actual,base):
    for k in sorted(actual.keys() | base.keys()):
        if k not in actual or k not in base:
            yield f"{k}: capa {'nueva' if k in actual else 'retirada'}"
            continue
        for campo in ('campos','claves'):
            a,b=set(actual[k][campo]),set(base[k][campo])
            if a!=b:
                yield f'{k} {campo}: añadidos {sorted(a-b)}, ausentes {sorted(b-a)}'

def wfs():
    url=perfil_municipal.URL.split('&outputFormat')[0].replace('GetFeature','DescribeFeatureType')
    with urllib.request.urlopen(url,timeout=150) as res:
        root=ET.parse(res)
    return {e.attrib['name'] for e in root.findall('.//{*}sequence/{*}element')}

def original():
    usados=set(perfil_municipal.CAMPOS)|{'codmun_ine','nombre','provincia','ccaa'}
    pendientes={'natcode','cod_nut1','cod_nut2','cod_nut3','cod_ccaa','cod_pro','pob_14','pob_npmun','rat_mascul'}
    tecnicos={'shape','gdb_geomattr_data'}
    real=wfs()
    print('MITECO · no importados por perfil_municipal:', sorted(real-usados-tecnicos))
    if real!=usados|pendientes|tecnicos:
        raise ValueError(f'Cambio en el WFS: {sorted(real^(usados|pendientes|tecnicos))}')

def main():
    actuales=resumen()
    print(len(actuales),'capas del esquema local,',sum(bool(v['claves']) for v in actuales.values()),'con claves territoriales')
    ruta=Path(__file__).with_name('campos_gis.json')
    if '--guardar' in sys.argv:
        ruta.write_text(json.dumps(actuales,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
        return
    cambios=list(diferencias(actuales,json.loads(ruta.read_bytes())))
    if '--online' in sys.argv:
        for fn in (original,lambda:gis.precios(True)):
            try:
                fn()
            except Exception as e:
                cambios.append(str(e))
    if cambios:
        raise SystemExit('\n'.join(cambios))

if __name__=='__main__':
    main()
