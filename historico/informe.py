#!/usr/bin/env python3
"""Informe nacional de aforos (estudios agregados sobre historico/datos).

Calcula lo que se puede decir con la serie sin inventar nada:

  resumen      por año: estaciones con dato, provincias, mediana de IMD, cuartiles,
               mediana del % de pesados y si el año es muestra parcial.
  provincias   variación entre dos años por provincia (mediana de la variación de cada
               estación que tenga dato válido en los dos años).
  carreteras   lo mismo agrupando por carretera.
  pesados      serie por año y reparto provincial del % de pesados en el último año.
  cobertura    estaciones y provincias por año, años parciales.
  calidad      recuento de avisos (conflictos, ceros, estimaciones, totales que no suman).

Reglas:
  * Las medianas se calculan sobre estaciones con IMD > 0 (un cero anómalo no es un dato
    de tráfico y se queda fuera). El nº de estaciones cambia por año: esto describe la
    muestra, no es una media nacional ni un total.
  * No se recalcula ningún total publicado: % de pesados y avisos son los del boletín.
  * Todo es reproducible: los mismos ficheros dan el mismo número.

Uso:
    python3 historico/informe.py --datos historico/datos --json > /tmp/informe.json
"""
import argparse
import datetime
import glob
import json
import os
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(RAIZ, 'datos')

# Fila de series/<prov>.json
ANIO, IMD, LIGEROS, PESADOS, PCT_PESADOS, DIAS, FUNCIONAMIENTO = 0, 1, 2, 3, 4, 5, 6
AVISOS = 13

EXCLUIR = ('cero_anomalo',)


def _aviso(r, nombre):
    return nombre in (r[AVISOS] or '')


def _valida(r):
    """Fila utilizable en un agregado: IMD numérica, distinta de cero y sin cero anómalo."""
    v = r[IMD]
    if v is None or v == 0:
        return False
    return not any(_aviso(r, a) for a in EXCLUIR)


def mediana(vals):
    v = sorted(x for x in vals if x is not None)
    if not v:
        return None
    m = len(v) // 2
    if len(v) % 2:
        return float(v[m])
    return (v[m - 1] + v[m]) / 2.0


def cuantil(vals, q):
    v = sorted(x for x in vals if x is not None)
    if not v:
        return None
    pos = (len(v) - 1) * q
    lo, hi = int(pos), min(int(pos) + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def _r1(x):
    return None if x is None else round(float(x), 1)


def _entero(x):
    """Redondea a entero cuando aporta: medianas de IMD en veh/día."""
    return None if x is None else int(round(float(x)))


class Datos:
    """Índice en memoria de la serie: filas por estación y catálogo de estaciones."""

    def __init__(self, directorio=DATOS):
        self.directorio = directorio
        self.catalogo = self._catalogo()
        self.series = self._series()
        self.filas = []          # (codigo, fila) de todas las estaciones
        for cod, s in self.series.items():
            for r in s.get('filas', []):
                self.filas.append((cod, r))
        self.cobertura = self._json('cobertura.json') or {}
        self.resumen = self._json('resumen.json') or {}

    def _json(self, nombre):
        p = os.path.join(self.directorio, nombre)
        if not os.path.exists(p):
            return None
        with open(p, encoding='utf-8') as f:
            return json.load(f)

    def _catalogo(self):
        d = self._json('estaciones.json') or {}
        return d.get('estaciones') or {}

    def _series(self):
        salida = {}
        for p in sorted(glob.glob(os.path.join(self.directorio, 'series', '*.json'))):
            with open(p, encoding='utf-8') as f:
                shard = json.load(f)
            for cod, s in (shard.get('estaciones') or {}).items():
                salida[cod] = s
        return salida

    # --- atributos ------------------------------------------------------------------
    def prov(self, codigo):
        e = self.catalogo.get(codigo) or {}
        return e.get('prov') or ''

    def carretera(self, codigo):
        e = self.catalogo.get(codigo) or {}
        return (e.get('carretera') or '').strip()

    def anios(self):
        return sorted({r[ANIO] for _, r in self.filas})

    def anio_umbral(self, minimo):
        cob = self.cobertura.get('anios') or {}
        for a in sorted(int(k) for k in cob):
            if (cob[str(a)].get('estaciones') or 0) >= minimo:
                return a
        return None


# --- estudios -------------------------------------------------------------------------

def resumen(d, desde=None, hasta=None):
    """Serie anual: mediana de IMD, cuartiles, mediana del % de pesados y cobertura."""
    por_anio = {}
    for cod, r in d.filas:
        a = r[ANIO]
        if desde and a < desde:
            continue
        if hasta and a > hasta:
            continue
        if not _valida(r):
            continue
        g = por_anio.setdefault(a, {'imd': [], 'pct': [], 'prov': set()})
        g['imd'].append(r[IMD])
        if r[PCT_PESADOS] is not None:
            g['pct'].append(r[PCT_PESADOS])
        p = d.prov(cod)
        if p:
            g['prov'].add(p)
    cob = d.cobertura.get('anios') or {}
    salida = []
    for a in sorted(por_anio):
        g = por_anio[a]
        c = cob.get(str(a)) or {}
        salida.append({
            'anio': a,
            'estaciones': len(g['imd']),
            'provincias': len(g['prov']),
            'mediana_imd': _entero(mediana(g['imd'])),
            'p25_imd': _entero(cuantil(g['imd'], 0.25)),
            'p75_imd': _entero(cuantil(g['imd'], 0.75)),
            'mediana_pct_pesados': _r1(mediana(g['pct'])),
            'cobertura_estaciones': c.get('estaciones'),
            'muestra_parcial': bool(c.get('muestra_parcial')),
        })
    return {
        'definicion': ('Mediana, p25 y p75 de la IMD de las estaciones con dato válido (IMD > 0 y sin '
                       'cero anómalo) y mediana del % de pesados publicado. El número de estaciones '
                       'cambia por año: describe la muestra, no es una media nacional.'),
        'anios': salida,
    }


def panel(d, base=None, hasta=None, minimo_cobertura=0.8):
    """Serie con panel fijo: mismas estaciones en todos los años (la única forma honesta de
    leer una tendencia cuando el número de estaciones cambia cada año).

    El panel son las estaciones con dato válido en `base` y en `hasta`. Un año entra en la
    lectura si al menos `minimo_cobertura` del panel tiene dato ese año.
    """
    hasta = hasta or (max(d.anios()) if d.anios() else None)
    if base is None:
        base = d.anio_umbral(500) or (min(d.anios()) if d.anios() else None)
    if not base or not hasta:
        return None
    validos = {}
    for cod, r in d.filas:
        if r[ANIO] in (base, hasta) and _valida(r):
            validos.setdefault(cod, set()).add(r[ANIO])
    codigos = {c for c, vs in validos.items() if base in vs and hasta in vs}
    por_anio = {}
    for cod, r in d.filas:
        if cod not in codigos or r[ANIO] < base or r[ANIO] > hasta or not _valida(r):
            continue
        g = por_anio.setdefault(r[ANIO], {'imd': [], 'pct': []})
        g['imd'].append(r[IMD])
        if r[PCT_PESADOS] is not None:
            g['pct'].append(r[PCT_PESADOS])
    serie = []
    for a in sorted(por_anio):
        g = por_anio[a]
        frac = len(g['imd']) / float(len(codigos)) if codigos else 0
        serie.append({'anio': a, 'estaciones': len(g['imd']),
                      'fraccion_panel': round(frac, 3),
                      'cubre_panel': frac >= minimo_cobertura,
                      'mediana_imd': _entero(mediana(g['imd'])),
                      'mediana_pct_pesados': _r1(mediana(g['pct']))})
    return {
        'definicion': ('Panel fijo: estaciones con dato válido en %d y en %d (%d estaciones). '
                       'Mediana de su IMD y de su %% de pesados en cada año; un año se lee si al '
                       'menos el %d %% del panel tiene dato ese año. Así la serie no cambia de '
                       'muestra por el camino.' % (base, hasta, len(codigos), int(minimo_cobertura * 100))),
        'base': base, 'hasta': hasta, 'estaciones': len(codigos),
        'minimo_cobertura': minimo_cobertura,
        'anios': serie,
    }


def _crecimiento(d, campo, desde, hasta, minimo=3, limite=25):
    """Variación por grupo entre dos años: mediana de la variación de cada estación.

    Solo entran estaciones con dato válido en los dos años (no se emparejan ceros ni
    valores estimados con 0 días: son dato de la DGC, pero la variación se hace con lo que
    hay en ambos extremos).
    """
    val = {}
    for cod, r in d.filas:
        a = r[ANIO]
        if a not in (desde, hasta) or not _valida(r):
            continue
        val.setdefault(cod, {})[a] = r[IMD]
    grupos = {}
    for cod, vs in val.items():
        if desde not in vs or hasta not in vs:
            continue
        clave = (d.prov(cod) if campo == 'prov' else d.carretera(cod)) or ''
        if not clave:
            continue
        g = grupos.setdefault(clave, {'vars': [], 'a': [], 'b': [], 'est': []})
        g['vars'].append(100.0 * (vs[hasta] - vs[desde]) / vs[desde])
        g['a'].append(vs[desde])
        g['b'].append(vs[hasta])
        g['est'].append(cod)
    filas = []
    nombre = 'provincia' if campo == 'prov' else 'carretera'
    for clave, g in grupos.items():
        if len(g['est']) < minimo:
            continue
        filas.append({
            nombre: clave,
            'estaciones': len(g['est']),
            'mediana_imd_desde': _entero(mediana(g['a'])),
            'mediana_imd_hasta': _entero(mediana(g['b'])),
            'mediana_variacion_pct': _r1(mediana(g['vars'])),
            'p25_variacion_pct': _r1(cuantil(g['vars'], 0.25)),
            'p75_variacion_pct': _r1(cuantil(g['vars'], 0.75)),
            'ejemplos': sorted(g['est'])[:3],
        })
    filas.sort(key=lambda x: (x['mediana_variacion_pct'] is None, -(x['mediana_variacion_pct'] or 0)))
    return {
        'definicion': ('Mediana de la variación porcentual de cada estación presente en los dos años '
                       'con dato válido; se agrupan por %s. Solo grupos con %d estaciones o más.' % (
                           'provincia' if campo == 'prov' else 'carretera', minimo)),
        'desde': desde, 'hasta': hasta, 'minimo': minimo,
        'n_grupos': len(filas),
        'grupos': filas[:limite],
    }


def provincias(d, desde, hasta, minimo=3, limite=25):
    return _crecimiento(d, 'prov', desde, hasta, minimo, limite)


def carreteras(d, desde, hasta, minimo=3, limite=25):
    return _crecimiento(d, 'carretera', desde, hasta, minimo, limite)


def pesados(d, hasta, limite=10):
    """Reparto provincial del % de pesados en un año (mediana por provincia)."""
    por_prov = {}
    for cod, r in d.filas:
        if r[ANIO] != hasta or r[PCT_PESADOS] is None or not _valida(r):
            continue
        p = d.prov(cod)
        if not p:
            continue
        por_prov.setdefault(p, []).append(r[PCT_PESADOS])
    filas = [{'provincia': p, 'estaciones': len(v), 'mediana_pct_pesados': _r1(mediana(v)),
              'p25_pct_pesados': _r1(cuantil(v, 0.25)), 'p75_pct_pesados': _r1(cuantil(v, 0.75))}
             for p, v in por_prov.items() if len(v) >= 3]
    filas.sort(key=lambda x: -(x['mediana_pct_pesados'] or 0))
    return {
        'definicion': ('Mediana del %% de pesados publicado en cada provincia en %d; solo provincias '
                       'con 3 estaciones o más con dato.' % hasta),
        'anio': hasta,
        'provincias': filas[:limite] if limite else filas,
        'cortes': {'pesados': filas[:5], 'ligeros': sorted(filas, key=lambda x: x['mediana_pct_pesados'] or 0)[:5]},
    }


def cobertura(d):
    cob = d.cobertura.get('anios') or {}
    anios = []
    for a in sorted(int(k) for k in cob):
        v = cob[str(a)]
        anios.append({'anio': a, 'estaciones': v.get('estaciones'), 'provincias': v.get('provincias'),
                      'porcentaje_del_maximo': v.get('porcentaje_del_maximo'),
                      'muestra_parcial': bool(v.get('muestra_parcial'))})
    parciales = [x['anio'] for x in anios if x['muestra_parcial']]
    return {
        'definicion': ('Estaciones y provincias que publica cada año; un año es muestra parcial si tiene '
                       'menos de la mitad de las estaciones del año con más (regla en cobertura.json).'),
        'max_estaciones_anio': d.cobertura.get('max_estaciones_anio'),
        'anios': anios,
        'anios_parciales': parciales,
        'ultimo_anio_completo': max([x['anio'] for x in anios if not x['muestra_parcial']], default=None),
    }


def calidad(d):
    r = dict(d.resumen or {})
    r.pop('huerfanas', None)
    return {
        'definicion': ('Recuento de avisos de la serie canónica (historico/datos/resumen.json): '
                       'conflictos entre ediciones, ceros anómalos, estimaciones con 0 días de aforo, '
                       'totales que no suman el 5 % y equivalencias de estaciones.'),
        'resumen': r,
    }


# --- paquete para el visor ------------------------------------------------------------

def _tramos(d):
    """Tramos de crecimiento que se publican en el informe del visor."""
    ultimo = max(d.anios()) if d.anios() else None
    if not ultimo:
        return []
    candidatos = []
    u = d.anio_umbral(500)
    if u:
        candidatos.append(u)
    candidatos += [2000, 2010]
    tramos = []
    for a in sorted(set(x for x in candidatos if x < ultimo)):
        if tramos and tramos[-1]['desde'] == a:
            continue
        tramos.append({'desde': a, 'hasta': ultimo,
                       'provincias': provincias(d, a, ultimo, 3),
                       'carreteras': carreteras(d, a, ultimo, 3)})
    return tramos


def completo(directorio=DATOS):
    """Paquete que consume el visor: `historico/datos/informe.json`."""
    d = Datos(directorio)
    ultimo = max(d.anios()) if d.anios() else None
    base = {}
    if ultimo:
        base = {
            'resumen': resumen(d),
            'panel': panel(d),
            'pesados': pesados(d, ultimo, limite=12),
            'cobertura': cobertura(d),
            'tramos': [{'desde': t['desde'], 'hasta': t['hasta'],
                        'provincias': {k: t['provincias'][k] for k in
                                       ('definicion', 'desde', 'hasta', 'minimo', 'n_grupos', 'grupos')},
                        'carreteras': {k: t['carreteras'][k] for k in
                                       ('definicion', 'desde', 'hasta', 'minimo', 'n_grupos', 'grupos')}}
                       for t in _tramos(d)],
        }
    return {
        'generado': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'fuente': 'DGC · Ministerio de Transportes · histórico de aforos 1973–2024 (historico/datos)',
        'aviso': ('Los agregados describen la muestra publicada cada año, que cambia de tamaño; '
                  'no son totales nacionales ni medias oficiales.'),
        'ultimo_anio': ultimo,
        'primer_anio': min(d.anios()) if d.anios() else None,
        'calidad': calidad(d),
        **base,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description='Informe nacional de aforos (agregados reproducibles)')
    ap.add_argument('--datos', default=DATOS)
    ap.add_argument('--tema', default=None,
                    help='resumen|provincias|carreteras|pesados|cobertura|calidad (por defecto: todo)')
    ap.add_argument('--desde', type=int, default=None)
    ap.add_argument('--hasta', type=int, default=None)
    ap.add_argument('--minimo', type=int, default=3)
    ap.add_argument('--limite', type=int, default=25)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    d = Datos(a.datos)
    ultimo = max(d.anios())
    hasta = a.hasta or ultimo
    tema = a.tema
    if tema is None:
        salida = completo(a.datos)
    elif tema == 'resumen':
        salida = resumen(d, a.desde, hasta)
    elif tema == 'panel':
        salida = panel(d, a.desde, hasta)
    elif tema == 'provincias':
        salida = provincias(d, a.desde or d.anio_umbral(500) or hasta, hasta, a.minimo, a.limite)
    elif tema == 'carreteras':
        salida = carreteras(d, a.desde or d.anio_umbral(500) or hasta, hasta, a.minimo, a.limite)
    elif tema == 'pesados':
        salida = pesados(d, hasta, a.limite)
    elif tema == 'cobertura':
        salida = cobertura(d)
    elif tema == 'calidad':
        salida = calidad(d)
    else:
        print('tema desconocido: %s' % tema, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(salida, ensure_ascii=False, indent=1))
        return 0
    print(json.dumps(salida, ensure_ascii=False, indent=1)[:4000])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
