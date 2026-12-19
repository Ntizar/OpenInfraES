"""Procedencia y extensión de cada vista tecnológica, a partir de sus propios puntos."""
import json
from pathlib import Path
from catalogo_ia import _parsea_visor


def vistas():
    plantas = json.loads((Path(__file__).resolve().parents[1] / 'datos/plantas.geojson').read_text(encoding='utf-8'))['features']
    for cid, v in _parsea_visor().items():
        tec = v.get('tecnologia')
        if not tec or v.get('fichero') != 'datos/plantas.geojson':
            continue
        filas = [f for f in plantas if f['properties'].get('technology_normalized') == tec]
        if not filas:
            raise ValueError(f'{cid}: filtro sin coincidencias')
        yield cid, v['etiqueta'], tec, filas


def completar_fuentes(fuentes):
    for cid, nombre, tec, filas in vistas():
        fuentes[cid] = dict(fuentes['plantas'], capa=cid, titulo=nombre, features=len(filas),
                            capa_base='plantas', filtro={'technology_normalized': tec})


def cobertura(filas, ccaa, umbral, margen):
    puntos = [f['geometry']['coordinates'] for f in filas if f.get('geometry')]
    xs, ys = zip(*(p[:2] for p in puntos))
    provincias = sorted({str(f['properties'].get('cod_ine_municipio') or '').zfill(5)[:2]
                         for f in filas} & set(ccaa))
    regiones = sorted({ccaa[p] for p in provincias})
    nacional = len(provincias) >= umbral or (max(xs)-min(xs)>9.5*margen and max(ys)-min(ys)>7.5*margen)
    return dict(ambito='nacional' if nacional else 'ccaa' if len(regiones)==1 else 'parcial',
                etiqueta='España' if nacional else ' / '.join(regiones)[:60],
                provincias=provincias, ccaa=regiones, features=len(filas),
                bbox=[round(v,4) for v in (min(xs),min(ys),max(xs),max(ys))])
