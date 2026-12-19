"""Índice CKAN. Ejecutar python scripts/indice_fuentes.py para refrescar ambos portales."""
import csv
import hashlib
import io
import json
import re
import unicodedata
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'indice'
PORTALES = {'cam': 'https://datos.comunidad.madrid', 'madrid': 'https://datos.madrid.es'}
CEE = 'cam:registro_certificados_eficiencia_energetica'


def normal(s):
    return ' '.join(re.findall('[a-z0-9]+', unicodedata.normalize('NFKD', s.lower()).encode('ascii','ignore').decode()))


def leer(url):
    with urllib.request.urlopen(url, timeout=150) as resp:
        return resp.read()


def paquetes(base, descargar):
    vistos = set()
    total = None
    while total is None or len(vistos) < total:
        url = base + '/api/3/action/package_search?rows=1000'
        if vistos:
            url += '&start=' + str(len(vistos))
        respuesta = json.loads(descargar(url))
        r = respuesta['result']
        if not respuesta['success'] or not r['results'] or total not in (None, r['count']):
            raise ValueError('Página incompleta o recuento inestable')
        total = r['count']
        for p in r['results']:
            if p['id'] in vistos or len(vistos) >= total:
                raise ValueError('Página duplicada o inconsistente')
            vistos.add(p['id'])
            yield p


def certificados(raw, url, fecha):
    municipios = json.loads((ROOT/'datos/atlas_madrid.json').read_text())['datos']['municipio']
    nombres = {}
    for ine, m in municipios.items():
        nombre = m['nombre']
        nombres[normal(nombre)] = nombres[normal(' '.join(reversed(nombre.split(', '))))] = ine
    grupos = {}
    def agregar(codigo, consumo, emisiones):
        g = grupos.setdefault(codigo, {'nombre': municipios[codigo]['nombre'] if codigo in municipios else codigo,
                                       'registros':0, 'consumo': Counter(), 'emisiones': Counter()})
        g['registros'] += 1
        for campo, valor in [('consumo', consumo), ('emisiones', emisiones)]:
            v = valor.strip().upper()
            g[campo][v if v in list('ABCDEFG') else 'sin_dato'] += 1
    filas = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), delimiter=';')
    for r in filas:
        if None in r or None in r.values():
            raise ValueError('CSV incompleto')
        for codigo in ('total', nombres.get(normal(r['edif_muni']), 'sin_asignar')):
            agregar(codigo, r['cal_norenovglobal'], r['cal_co2global'])
    if len(grupos) < 3:
        raise ValueError('Registro vacío')
    return dict(url=url, fecha_recurso=fecha, sha256=hashlib.sha256(raw).hexdigest(),
                fuente=PORTALES['cam']+'/dataset/'+CEE.split(':')[1], grupos=grupos,
                aviso='Filas del fichero CEEE 2026, sin deduplicar. No equivalen a edificios ni a certificados emitidos en 2026. Sin letra no significa G. Asignación por nombre municipal exacto normalizado.')


def generar(descargar=leer):
    fichas, recursos = {}, {}
    cee = None
    for portal, base in PORTALES.items():
        for p in paquetes(base, descargar):
            key = portal + ':' + p['name']
            if key in fichas:
                raise ValueError(key)
            enlaces = []
            for r in p['resources']:
                url = r['url'].strip()
                u = urlsplit(url)
                if u.scheme not in ('http','https') or not u.hostname or u.username:
                    continue
                enlaces.append([r.get('format','').upper(), r.get('name') or '', url])
                if key == CEE and u.hostname == 'datos.comunidad.madrid' and u.path.endswith('_2026.csv'):
                    cee = certificados(descargar(url), url, r.get('last_modified'))
            recursos[key] = enlaces
            fichas[key] = dict(id=key, titulo=p['title'].strip(), organismo=p['organization']['title'],
                enlace=base+'/dataset/'+p['name'], licencia=p.get('license_title'), licencia_url=p.get('license_url'),
                fecha_ficha=p['metadata_modified'][:10], etiquetas=sorted(set(t['name'] for t in p['tags']), key=lambda t:(len(t),t))[:8],
                formatos=sorted(set(x[0] for x in enlaces if x[0])), recursos=len(enlaces),
                estado='agregado municipal 2026' if key == CEE else 'referencia externa')
    if not cee:
        raise ValueError('Falta el recurso CEEE 2026')
    catalogo = dict(fecha=datetime.now(timezone.utc).date().isoformat(), portales=PORTALES,
                    fichas=sorted(fichas.values(),key=lambda x:x['id']))
    OUT.mkdir(exist_ok=True)
    for nombre, obj in [('recursos',recursos), ('cee',cee), ('fuentes',catalogo)]:
        path = OUT/(nombre+'.json')
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(',',':'),sort_keys=True)+'\n')
        tmp.replace(path)


@lru_cache(maxsize=6)
def indice(nombre):
    datos = json.loads((OUT/(nombre+'.json')).read_text())
    if nombre in ('fuentes','recursos'):
        for original in indice('nacionales'):
            f = original.copy()
            enlaces = f.pop('enlaces')
            if nombre=='fuentes':
                datos['fichas'].append(dict(f,formatos=sorted({x[0] for x in enlaces}), recursos=len(enlaces)))
            else:
                datos[f['id']] = enlaces
    return datos


def buscar(args):
    inicio, limite = args.get('offset',0), args.get('limit',10)
    if type(inicio)!=int or inicio<0 or type(limite)!=int or not 1<=limite<=30:
        raise ValueError('offset ≥ 0 y limit de 1 a 30, enteros')
    if any(not isinstance(args.get(k,''),str) for k in ('portal','filtro','formato','id')):
        raise ValueError('Filtros de texto obligatorios si se indican')
    portal = args.get('portal','')
    if portal and portal!='es' and portal not in PORTALES:
        raise ValueError('Portal desconocido')
    cat = indice('fuentes')
    fmt = args.get('formato','').upper()
    if args.get('id'):
        ficha = next((f for f in cat['fichas'] if f['id']==args['id']),None)
        if not ficha or (portal and not ficha['id'].startswith(portal+':')):
            raise ValueError('Ficha desconocida para ese portal')
        enlaces = indice('recursos')[ficha['id']]
        if ficha['id'].startswith('es:catastro-'):
            tema = ficha['id'].split('-')[-1]
            enlaces = enlaces + [['ATOM',n,u] for n,u in indice('catastro')['oficinas'][tema]]
        tokens = normal(args.get('filtro','')).split()
        rows = [dict(formato=t,nombre=n,url=u) for t,n,u in enlaces
                if (not fmt or fmt==t) and all(p in normal(n) for p in tokens)]
    else:
        ficha = None
        palabras = normal(args.get('filtro','')).split()
        rows = []
        for f in cat['fichas']:
            if portal and not f['id'].startswith(portal+':') or fmt and fmt not in f['formatos']:
                continue
            texto = normal(' '.join([f['titulo'],f['organismo'],f['id'],*f['etiquetas']]))
            if all(p in texto for p in palabras):
                rows.append(f)
    return dict(fecha_indice=cat['fecha'], ficha=ficha, total=len(rows), resultados=rows[inicio:inicio+limite],
                siguiente=inicio+limite if inicio+limite<len(rows) else None,
                aviso='España incluye servicios internacionales con cobertura variable. Las gerencias catastrales se desglosan al consultar su ficha. Verifica territorio, periodo y licencia en origen. El número de fichas o recursos no cuenta objetos del mapa.')


if __name__ == '__main__':
    generar()
