"""Desde la raíz: python scripts/aparcamientos_madrid.py [directorio con pub, pr, par]."""
import csv
import hashlib
import html
import io
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

BASE = 'https://datos.madrid.es/dataset/'
ORIGEN = {'pub': ('202625', 3, 'publicos'), 'pr': ('300531', 5, 'publicos'),
          'par': ('202584', 1, 'residentes')}


def leer(tipo, carpeta):
    codigo, version, nombre = ORIGEN[tipo]
    recurso = f'{codigo}-{version}-aparcamientos-{nombre}-csv'
    url = f'{BASE}{codigo}-0-aparcamientos-{nombre}/resource/{recurso}/download/{recurso}.csv'
    raw = (carpeta / tipo).read_bytes() if carpeta else urllib.request.urlopen(url, timeout=60).read()
    filas = list(csv.DictReader(io.StringIO(raw.decode('cp1252')), delimiter=';'))
    tabla = {r['PK']: r for r in filas}
    if len(tabla) != len(filas) or len(tabla) < {'pub': 60, 'pr': 5, 'par': 270}[tipo]:
        raise ValueError(f'Revisar inventario {tipo} antes de sustituirlo')
    return tabla, dict(url=url, sha256=hashlib.sha256(raw).hexdigest())


def punto(r, tipo):
    def campo(k):
        return ' '.join(html.unescape(r[k]).split()) or None

    x, y = float(re.sub('^--3[.]', '-3.', r['LONGITUD'])), float(r['LATITUD'])
    if not (-3.95 < x < -3.45 and 40.3 < y < 40.65):
        raise ValueError(r['PK'])
    desc = campo('DESCRIPCION') or ''

    def plazas(patron):
        m = re.search(patron, desc, re.I)
        return int(m[1].replace('.', '')) if m else None

    general = plazas(r'plazas\s*:\s*(\d+(?:\.\d{3})?)')
    publicas = plazas(r'(\d+)\s+(?:públicas|rotacionales)')
    residentes = plazas(r'(\d+)\s+(?:para )?(?:residentes|residenciales)')
    if tipo == 'pr':
        publicas = plazas(r'automóviles:\s*(\d+)') or general
    elif tipo == 'pub' and 'mixto' not in r['NOMBRE'].lower():
        publicas = publicas or plazas(r'plazas rotación:\s*(\d+)') or general
    elif tipo == 'par' and publicas is None:
        residentes = residentes or general
    distrito = campo('COD-DISTRITO')
    p = dict(pk=r['PK'], nombre=campo('NOMBRE'), municipio='Madrid', barrio=campo('BARRIO'),
             distrito=campo('DISTRITO'), zona=f'79{int(distrito):02}' if distrito else None,
             publicas=publicas, residentes=residentes, cerrado='actualmente cerrado' in desc.lower(),
             horario=campo('HORARIO'), transporte=campo('TRANSPORTE'), detalle=desc or None,
             url=campo('CONTENT-URL'))
    return dict(type='Feature', geometry=dict(type='Point', coordinates=[x,y]), properties=p)


def guardar(nombre, datos):
    path = Path('datos') / nombre
    path.write_text(json.dumps(datos, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    return path


def generar(carpeta=None):
    tablas, fuentes = {}, {}
    for tipo in ORIGEN:
        tablas[tipo], fuentes[tipo] = leer(tipo, carpeta)
    capas = {k: [] for k in tablas}
    zonas = {f'79{i:02}': [] for i in range(1,22)}
    for pk, r in sorted((tablas['par'] | tablas['pub'] | tablas['pr']).items()):
        tipo = next(k for k in ('pr','pub','par') if pk in tablas[k])
        f = punto(r, tipo)
        capas[tipo].append(f)
        p = f['properties']
        if p['zona']:
            zonas[p['zona']].append(dict(tipo=tipo, **{k:p[k] for k in
                ('pk','nombre','publicas','residentes','cerrado')}))
    fecha = date.today().isoformat()
    for tipo, features in capas.items():
        base = 'madrid-aparcamientos-' + tipo
        path = guardar(base+'.geojson', dict(type='FeatureCollection', features=features))
        codigo, _, nombre = ORIGEN[tipo]
        guardar(base+'_recibo.json', dict(editor='Ayuntamiento de Madrid', licencia='CC BY 4.0',
            fuente='Ayuntamiento de Madrid · Datos abiertos', descargado=fecha,
            url=f'{BASE}{codigo}-0-aparcamientos-{nombre}', originales=fuentes,
            metodo='CSV municipal, longitud con doble signo normalizada en PK 36269. PK único, prioridad disuasorio > público > PAR. Capacidad nominal, sin ocupación.',
            fichero=path.name, features=len(features), bytes=path.stat().st_size,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    guardar('madrid-aparcamientos.json', dict(fecha=fecha, zonas=zonas,
            fuente='Ayuntamiento de Madrid · CC BY 4.0', urls=[v['url'] for v in fuentes.values()]))


if __name__ == '__main__':
    generar(Path(sys.argv[1]) if len(sys.argv)>1 else None)
