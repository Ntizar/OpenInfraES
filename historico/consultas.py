#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Consultas sobre la serie histórica de aforos de la DGC (sin red, sin dependencias).

Lo usan el servidor MCP del histórico (`historico/servidor.py`), las herramientas
`es.aforos.*` del MCP federado y los tests. Los datos viven en `historico/datos/` y los
generan `historico/extraer.py` + `historico/normalizar.py`.

Esquema de una fila de serie (lista, para que quepa):
  0 anio · 1 imd · 2 ligeros · 3 pesados · 4 pct_pesados · 5 dias · 6 funcionamiento
  7 crec_total · 8 crec_ligeros · 9 crec_pesados · 10 edicion · 11 fuente (índice de la
  leyenda de `datos/fuentes.json`) · 12 pagina · 13 avisos (texto, opcional)
"""
import json
import os
import re
import unicodedata
from functools import lru_cache

RAIZ = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(RAIZ, 'datos')
CAMPOS_FILA = ['anio', 'imd', 'ligeros', 'pesados', 'pct_pesados', 'dias', 'funcionamiento',
               'crec_total', 'crec_ligeros', 'crec_pesados', 'edicion', 'fuente', 'pagina',
               'avisos']
INDICADORES = ('imd', 'ligeros', 'pesados', 'pct_pesados', 'dias', 'funcionamiento')
MAX_SERIE = 80


def _leer(*partes):
    with open(os.path.join(DATOS, *partes), encoding='utf-8') as f:
        return json.load(f)


@lru_cache(maxsize=1)
def fuentes():
    d = _leer('fuentes.json')
    d['fuentes'] = {k: v for k, v in d['fuentes'].items()}
    return d


@lru_cache(maxsize=1)
def catalogo():
    return _leer('estaciones.json')


@lru_cache(maxsize=1)
def cobertura():
    return _leer('cobertura.json')


@lru_cache(maxsize=1)
def equivalencias():
    return _leer('equivalencias.json')


@lru_cache(maxsize=64)
def _shard(prov):
    return _leer('series', prov + '.json')


@lru_cache(maxsize=64)
def _anual(anio):
    return _leer('anual', '%d.json' % anio)


def slug(texto):
    t = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')


def fuente_de(fila):
    """Ficha de la fuente de una fila (título, organismo, url y enlace a la página)."""
    f = fuentes()
    fid = f['leyenda'].get(str(fila[11]))
    info = f['fuentes'].get(fid, {})
    url = info.get('url')
    pagina = fila[12]
    enlace = url + ('#page=%d' % pagina if url and pagina else '') if url else None
    return {'id': fid, 'titulo': info.get('titulo'), 'organismo': info.get('organismo'),
            'edicion': info.get('edicion'), 'publicado': info.get('publicado'),
            'clase': info.get('clase'), 'url': url, 'pagina': pagina, 'enlace': enlace,
            'licencia': info.get('licencia')}


def fila_dict(fila):
    d = dict(zip(CAMPOS_FILA, fila))
    f = fuente_de(fila)
    d['fuente'] = f['id']
    d['fuente_titulo'] = f['titulo']
    d['fuente_url'] = f['enlace']
    d['medicion'] = 'estimacion' if (fila[5] == 0) else ('directa' if fila[5] else 'sin_dato')
    avisos = (fila[13] if len(fila) > 13 else '') or ''
    d['avisos'] = [a for a in avisos.split(';') if a]
    return d


def estacion(codigo):
    cat = catalogo()['estaciones']
    return cat.get((codigo or '').strip().upper())


def serie(codigo, desde=1960, hasta=2100):
    """Devuelve (estacion, filas) con las filas del intervalo, o (None, []) si no existe."""
    codigo = (codigo or '').strip().upper()
    est = estacion(codigo)
    if not est:
        return None, []
    shard = _shard(slug(est['prov']))
    bloque = shard['estaciones'].get(codigo) or {}
    filas = [r for r in bloque.get('filas', []) if desde <= r[0] <= hasta]
    return est, filas


def conflictos(codigo):
    codigo = (codigo or '').strip().upper()
    est = estacion(codigo)
    if not est:
        return []
    bloque = _shard(slug(est['prov']))['estaciones'].get(codigo) or {}
    return bloque.get('conflictos', [])


def buscar(texto='', provincia=None, clase=None, solo_con_serie=True, desde=None, hasta=None,
           pagina=1, por_pagina=25):
    """Busca estaciones por código, vía, localidad, provincia o carretera."""
    if pagina < 1 or not 1 <= por_pagina <= 100:
        raise ValueError('Paginación inválida')
    t = (texto or '').strip().casefold()
    prov = slug(provincia) if provincia else None
    hits = []
    for codigo, e in sorted(catalogo()['estaciones'].items()):
        if solo_con_serie and not e.get('n_anios'):
            continue
        if prov and slug(e.get('prov') or '') != prov:
            continue
        if clase and clase not in (e.get('clases') or []):
            continue
        if desde and (e.get('anio_max') or 0) < desde:
            continue
        if hasta and (e.get('anio_min') or 9999) > hasta:
            continue
        if t and t not in ' '.join(str(x) for x in (codigo, e.get('nombre'), e.get('prov'),
                                                    e.get('carretera'), e.get('tipo'))).casefold():
            continue
        hits.append({'codigo': codigo, 'provincia': e.get('prov'), 'carretera': e.get('carretera'),
                     'pk': e.get('pk'), 'localidad': e.get('nombre'), 'tipo': e.get('tipo'),
                     'anios': [e.get('anio_min'), e.get('anio_max')], 'n_anios': e.get('n_anios'),
                     'lat': e.get('lat'), 'lon': e.get('lon'), 'clases': e.get('clases')})
    total = len(hits)
    return {'total': total, 'pagina': pagina, 'por_pagina': por_pagina,
            'paginas': max(1, -(-total // por_pagina)),
            'resultados': hits[(pagina - 1) * por_pagina:pagina * por_pagina]}


def serie_estacion(codigo, desde=1960, hasta=2100):
    est, filas = serie(codigo, desde, hasta)
    if not est:
        raise ValueError('Código desconocido: %r' % codigo)
    return {'codigo': est['id'], 'provincia': est.get('prov'), 'carretera': est.get('carretera'),
            'pk': est.get('pk'), 'localidad': est.get('nombre'), 'tipo': est.get('tipo'),
            'ubicacion': [est.get('lon'), est.get('lat')] if est.get('lat') is not None else None,
            'codigos_historicos': est.get('codigos_historicos') or [],
            'avisos': est.get('notas') or [],
            'desde': desde, 'hasta': hasta, 'n': len(filas),
            'serie': [fila_dict(r) for r in filas],
            'conflictos': conflictos(codigo)}


def comparar(codigos, desde=1960, hasta=2100, indicador='imd'):
    """Compara una o varias estaciones en un periodo. No calcula nada que no esté publicado
    salvo la variación entre el primer y el último año válidos, y dice qué año usó."""
    if indicador not in INDICADORES:
        raise ValueError('Indicador desconocido: %s' % indicador)
    if desde > hasta:
        raise ValueError('Intervalo inválido')
    if isinstance(codigos, str):
        codigos = [codigos]
    if not 1 <= len(codigos) <= 6:
        raise ValueError('De 1 a 6 estaciones')
    salida = []
    for codigo in codigos:
        est, filas = serie(codigo, desde, hasta)
        if not est:
            raise ValueError('Código desconocido: %r' % codigo)
        idx = CAMPOS_FILA.index(indicador)
        validos = [r for r in filas if r[idx] is not None and 'cero_anomalo' not in (r[13] if len(r) > 13 else '')]
        tramo = [r for r in validos if r[idx] not in (None, 0)]
        primero, ultimo = (tramo[0], tramo[-1]) if tramo else (None, None)
        salida.append({
            'codigo': est['id'], 'provincia': est.get('prov'), 'localidad': est.get('nombre'),
            'carretera': est.get('carretera'), 'pk': est.get('pk'),
            'n_anios': len(filas), 'n_validos': len(validos),
            'primero': {'anio': primero[0], indicador: first_val(primero, indicador)}
            if primero else None,
            'ultimo': {'anio': ultimo[0], indicador: ultimo[idx]} if ultimo else None,
            'variacion': (ultimo[idx] - primero[idx]) if primero and ultimo else None,
            'variacion_pct': (round(100.0 * (ultimo[idx] - primero[idx]) / primero[idx], 1)
                              if primero and ultimo and primero[idx] else None),
            'serie': [{'anio': r[0], indicador: r[idx], 'dias': r[5], 'edicion': r[10]}
                      for r in filas[:MAX_SERIE]],
            'avisos': est.get('notas') or [],
        })
    return {'indicador': indicador, 'desde': desde, 'hasta': hasta, 'estaciones': salida}


def first_val(fila, indicador):
    return fila[CAMPOS_FILA.index(indicador)]


def cobertura_anual(anio=None):
    c = cobertura()
    if anio is None:
        return {'regla_parcial': c['regla_parcial'], 'estaciones_serie': c['estaciones_serie'],
                'max_estaciones_anio': c['max_estaciones_anio'],
                'anios': {k: {kk: vv for kk, vv in v.items() if kk != 'por_provincia'}
                          for k, v in c['anios'].items()}}
    v = c['anios'].get(str(anio))
    if not v:
        raise ValueError('Año sin datos: %r' % anio)
    return dict(v, anio=anio)
