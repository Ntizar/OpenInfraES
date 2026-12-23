#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Construye los ficheros que consume el visor a partir de lo extraído en `historico/crudo`.

Todo es determinista y se puede repetir: mismo `crudo` → mismo `datos` (salvo la fecha de
generación). Reglas que aplica, y que están explicadas en `historico/README.md`:

- El año del dato manda. La edición que lo publica se guarda aparte, y no se mezclan.
- Cada año de cada estación puede tener varias versiones (una por edición). Se conserva
  la de la edición más reciente como canónica y TODAS las demás si difieren en algo.
- No se recalcula ningún total oficial. Si el publicado no suma, se anota el aviso.
- Un año con días de aforo = 0 es una estimación, no una medición directa: se marca.
- Los ceros anómalos (0 vehículos con días de aforo > 0) se conservan y se marcan; quedan
  fuera de las comparaciones de crecimiento, no de la serie.

Uso: python3 historico/normalizar.py [--destino historico/datos]
"""
import argparse
import json
import os
import re
import time
from collections import defaultdict

RAIZ = os.path.dirname(os.path.abspath(__file__))
CRUDO = os.path.join(RAIZ, 'crudo')

# Códigos provinciales de los identificadores de estación → provincia (INE/ministerio).
PROVINCIAS = {
    'A': 'ALICANTE', 'AB': 'ALBACETE', 'AL': 'ALMERÍA', 'AV': 'ÁVILA', 'B': 'BARCELONA',
    'BA': 'BADAJOZ', 'BI': 'VIZCAYA', 'BU': 'BURGOS', 'C': 'A CORUÑA', 'CA': 'CÁDIZ',
    'CC': 'CÁCERES', 'CE': 'CEUTA', 'CO': 'CÓRDOBA', 'CR': 'CIUDAD REAL', 'CS': 'CASTELLÓN',
    'CU': 'CUENCA', 'GC': 'LAS PALMAS', 'GE': 'GIRONA', 'GI': 'GIRONA', 'GR': 'GRANADA',
    'GU': 'GUADALAJARA', 'H': 'HUELVA', 'HU': 'HUESCA', 'J': 'JAÉN', 'L': 'LLEIDA',
    'LE': 'LEÓN', 'LO': 'LA RIOJA', 'LU': 'LUGO', 'M': 'MADRID', 'MA': 'MÁLAGA',
    'ML': 'MELILLA', 'MU': 'MURCIA', 'NA': 'NAVARRA', 'O': 'ASTURIAS', 'OU': 'OURENSE',
    'P': 'PALENCIA', 'PM': 'BALEARES', 'PO': 'PONTEVEDRA', 'OR': 'OURENSE',
    'S': 'CANTABRIA', 'SA': 'SALAMANCA', 'SE': 'SEVILLA', 'SG': 'SEGOVIA', 'SO': 'SORIA',
    'SS': 'GIPUZKOA', 'T': 'TARRAGONA', 'TE': 'TERUEL', 'TF': 'SANTA CRUZ DE TENERIFE',
    'TO': 'TOLEDO', 'V': 'VALENCIA', 'VA': 'VALLADOLID', 'VI': 'ÁLAVA', 'Z': 'ZARAGOZA',
    'ZA': 'ZAMORA',
}

# El catálogo del visor escribe las provincias sin tildes y con algún nombre antiguo
# (ORENSE, RIOJA). Aquí se pasa todo a una grafía única para que no se parta en dos.
PROVINCIA_CANONICA = {
    'A CORUNA': 'A CORUÑA', 'CORUNA': 'A CORUÑA', 'ALAVA': 'ÁLAVA', 'ALBACETE': 'ALBACETE',
    'ALICANTE': 'ALICANTE', 'ALMERIA': 'ALMERÍA', 'ASTURIAS': 'ASTURIAS', 'AVILA': 'ÁVILA',
    'BADAJOZ': 'BADAJOZ', 'BALEARES': 'BALEARES', 'BARCELONA': 'BARCELONA', 'BIZKAIA': 'VIZCAYA',
    'BURGOS': 'BURGOS', 'CACERES': 'CÁCERES', 'CADIZ': 'CÁDIZ', 'CANTABRIA': 'CANTABRIA',
    'CASTELLON': 'CASTELLÓN', 'CEUTA': 'CEUTA', 'CIUDAD REAL': 'CIUDAD REAL',
    'CORDOBA': 'CÓRDOBA', 'CUENCA': 'CUENCA', 'GIPUZKOA': 'GIPUZKOA', 'GIRONA': 'GIRONA',
    'GRANADA': 'GRANADA', 'GUADALAJARA': 'GUADALAJARA', 'GUIPUZCOA': 'GIPUZKOA',
    'HUELVA': 'HUELVA', 'HUESCA': 'HUESCA', 'JAEN': 'JAÉN', 'LA RIOJA': 'LA RIOJA',
    'LAS PALMAS': 'LAS PALMAS', 'LEON': 'LEÓN', 'LLEIDA': 'LLEIDA', 'LUGO': 'LUGO',
    'MADRID': 'MADRID', 'MALAGA': 'MÁLAGA', 'MELILLA': 'MELILLA', 'MURCIA': 'MURCIA',
    'NAVARRA': 'NAVARRA', 'ORENSE': 'OURENSE', 'OURENSE': 'OURENSE', 'PALENCIA': 'PALENCIA',
    'PONTEVEDRA': 'PONTEVEDRA', 'RIOJA': 'LA RIOJA', 'SALAMANCA': 'SALAMANCA',
    'SANTA CRUZ DE TENERIFE': 'SANTA CRUZ DE TENERIFE', 'SEGOVIA': 'SEGOVIA',
    'SEVILLA': 'SEVILLA', 'SORIA': 'SORIA', 'TARRAGONA': 'TARRAGONA', 'TERUEL': 'TERUEL',
    'TOLEDO': 'TOLEDO', 'VALENCIA': 'VALENCIA', 'VALLADOLID': 'VALLADOLID',
    'VIZCAYA': 'VIZCAYA', 'ZAMORA': 'ZAMORA', 'ZARAGOZA': 'ZARAGOZA',
}


def sin_acentos(texto):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD', texto)
                   if unicodedata.category(c) != 'Mn')


def normalizar_provincia(nombre):
    if not nombre:
        return None
    clave = ' '.join(sin_acentos(str(nombre)).upper().split())
    if not clave:
        return None
    return PROVINCIA_CANONICA.get(clave, clave)

CAMPOS_FILA = ['anio', 'imd', 'ligeros', 'pesados', 'pct_pesados', 'dias', 'funcionamiento',
               'crec_total', 'crec_ligeros', 'crec_pesados', 'edicion', 'fuente', 'pagina']


def leer(ruta, defecto=None):
    try:
        with open(ruta, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto if defecto is not None else {}


def escribir(ruta, datos):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    tmp = ruta + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(datos, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, ruta)


def heredar_de_equivalencia(codigo, cat, campo):
    """Datos que la estación antigua no trae y sí su equivalente (provincia, localidad...)."""
    manual = leer(os.path.join(RAIZ, 'equivalencias_manual.json'), {})
    for eq in manual.get('equivalencias', []):
        if eq.get('de') != codigo:
            continue
        if campo in (eq.get('hereda') or {}):
            return eq['hereda'][campo]
        otro = cat.get(eq.get('a'), {})
        if campo == 'provincia':
            prov = normalizar_provincia(otro.get('provincia'))
            if prov:
                return prov
        if campo == 'nombre':
            return otro.get('población')
    return None


def heredar_provincia(codigo, cat):
    return heredar_de_equivalencia(codigo, cat, 'provincia')


def provincia_de(codigo):
    m = re.match(r'^([A-Z]{1,2})-\d+-\d$', codigo or '')
    if not m:
        return None
    return PROVINCIAS.get(m.group(1))


def cargar_crudo():
    docs = {}
    for nombre in sorted(os.listdir(CRUDO)):
        if not nombre.endswith('.json'):
            continue
        datos = leer(os.path.join(CRUDO, nombre))
        if 'estaciones' in datos and datos.get('url'):
            docs[datos.get('id') or nombre[:-5]] = datos
    return docs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--destino', default=os.path.join(RAIZ, 'datos'))
    args = ap.parse_args()
    destino = args.destino
    manifiesto = leer(os.path.join(RAIZ, 'fuentes.json'))
    catalogo = leer(os.path.join(CRUDO, 'catalogo-visor-2022.json'), {'estaciones': []})
    cat = {e['estación']: e for e in catalogo.get('estaciones', [])}
    docs = cargar_crudo()

    # --- fuentes: leyenda numérica para las filas -------------------------------------
    fuentes = {}
    for doc in manifold_docs(manifiesto):
        if doc.get('formato') == 'json' or doc.get('estado') == 'vacio_en_origen':
            continue
        fuentes[doc['id']] = {k: doc.get(k) for k in
                              ('titulo', 'organismo', 'url', 'edicion', 'clase', 'tipo',
                               'licencia', 'estado', 'nota') if doc.get(k) is not None}
    for doc in docs.values():
        fid = doc.get('id')
        if fid and doc.get('tipo') != 'catalogo':
            info = fuentes.setdefault(fid, {})
            info.setdefault('id', fid)
            if doc.get('publicacion'):
                info['publicado'] = doc['publicacion']
            if doc.get('paginas'):
                info['paginas'] = doc['paginas']
    leyenda = {str(i + 1): fid for i, fid in enumerate(sorted(fuentes))}
    idx_fuente = {fid: int(i) for i, fid in leyenda.items()}

    # --- estaciones: cabeceras, versiones y conflictos -------------------------------
    estaciones = {}
    filas_por_anio = defaultdict(list)

    for fid, doc in sorted(docs.items()):
        if doc.get('tipo') == 'catalogo':
            continue
        for bloque in doc.get('estaciones', []):
            codigo = bloque['codigo']
            reg = estaciones.setdefault(codigo, {'codigo': codigo, 'fuentes': [],
                                                 'versiones': defaultdict(list),
                                                 'codigos_historicos': set(),
                                                 'notas': set()})
            idx = idx_fuente[fid]
            if idx not in reg['fuentes']:
                reg['fuentes'].append(idx)
            cab = bloque.get('cabecera') or {}
            reg.setdefault('cabeceras', []).append(cab)
            for fila in bloque['filas']:
                anio = fila[0]
                nota = (fila[10] or '').strip()
                if nota:
                    reg['notas'].add(nota)
                    for cod in re.findall(r'[A-Z]{1,2}\d?-\d{1,4}-\d', nota):
                        if cod != codigo:
                            reg['codigos_historicos'].add(cod)
                reg['versiones'][anio].append({
                    'imd': fila[1], 'ligeros': fila[2], 'pesados': fila[3],
                    'pct_pesados': fila[4], 'dias': fila[5], 'funcionamiento': fila[6],
                    'crec_total': fila[7], 'crec_ligeros': fila[8], 'crec_pesados': fila[9],
                    'edicion': doc.get('edicion'), 'fuente': idx_fuente[fid],
                    'pagina': fila[11], 'notas': nota,
                })

    # --- serie final por estación -----------------------------------------------------
    series = {}
    cobertura_anual = defaultdict(lambda: {'estaciones': 0, 'provincias': set(),
                                           'fuentes': set(), 'clases': defaultdict(int)})
    cobertura_prov_anual = defaultdict(lambda: defaultdict(int))
    equivalencias = []

    for codigo, reg in estaciones.items():
        canonicas, conflictos = [], []
        for anio in sorted(reg['versiones']):
            versiones = sorted(reg['versiones'][anio], key=lambda v: (v['edicion'] or 0))
            canon = versiones[-1]
            firma = lambda v: (v['imd'], v['ligeros'], v['pesados'], v['pct_pesados'],
                               v['dias'], v['funcionamiento'])
            if len({firma(v) for v in versiones}) > 1:
                conflictos.append({'anio': anio, 'versiones': versiones})
            fila = [anio, canon['imd'], canon['ligeros'], canon['pesados'],
                    canon['pct_pesados'], canon['dias'], canon['funcionamiento'],
                    canon['crec_total'], canon['crec_ligeros'], canon['crec_pesados'],
                    canon['edicion'], canon['fuente'], canon['pagina']]
            avisos = []
            if canon['imd'] == 0 and (canon['dias'] or 0) > 0:
                avisos.append('cero_anomalo')
            if canon['dias'] == 0:
                avisos.append('estimacion')
            if canon['dias'] is None:
                avisos.append('sin_dias')
            if canon['dias'] and canon['dias'] > 366:
                avisos.append('dias_mayor_que_366')
            # La DGC redondea la IMD aparte de las categorías: el aviso salta cuando la
            # diferencia pasa del 5 %, que ya no es redondeo. Nunca se corrige la cifra.
            if canon['imd'] and abs(canon['imd'] - (canon['ligeros'] + canon['pesados'])) > 0.05 * canon['imd']:
                avisos.append('total_no_suma')
            if conflictos and conflictos[-1]['anio'] == anio:
                avisos.append('conflicto_entre_ediciones')
            fila.append(';'.join(avisos))
            canonicas.append(fila)

        cat_est = cat.get(codigo, {})
        cabeceras = reg.get('cabeceras', [{}])
        cab = next((c for c in cabeceras if c.get('carretera')), cabeceras[0] if cabeceras else {})
        prov = (normalizar_provincia(cat_est.get('provincia')) or provincia_de(codigo)
                or heredar_provincia(codigo, cat))
        est = {
            'id': codigo,
            'nombre': (cat_est.get('población') or cab.get('poblacion')
                       or heredar_de_equivalencia(codigo, cat, 'nombre')),
            'prov': prov,
            'carretera': cat_est.get('carretera') or cab.get('carretera'),
            'pk': cat_est.get('pk', cab.get('pk')),
            'tipo': cat_est.get('tipo'),
            'configurac': cat_est.get('configurac') or cab.get('carriles'),
            'lat': cat_est.get('lat'), 'lon': cat_est.get('lon'),
            'clases': [],
            'anio_min': canonicas[0][0] if canonicas else None,
            'anio_max': canonicas[-1][0] if canonicas else None,
            'n_anios': len(canonicas),
            'notas': sorted(reg['notas'])[:6],
            'codigos_historicos': list(sorted(str(x) for x in reg['codigos_historicos'])),
        }
        est['clases'] = sorted({fuentes[leyenda[str(i)]].get('clase') or 'otro'
                                for i in reg['fuentes']})
        estaciones[codigo] = est
        series[codigo] = {'filas': canonicas, 'conflictos': conflictos}
        for fila in canonicas:
            anio = fila[0]
            cobertura_anual[anio]['estaciones'] += 1
            if prov:
                cobertura_anual[anio]['provincias'].add(prov)
                cobertura_prov_anual[str(anio)][prov] += 1
            cobertura_anual[anio]['fuentes'].add(leyenda[str(fila[11])])
            filas_por_anio[anio].append([codigo, fila[1], fila[2], fila[3], fila[5], fila[6],
                                         fila[10], fila[11]])
        # equivalencias candidatas a partir de los códigos citados en las notas
        for cod in sorted(reg['codigos_historicos']):
            if cod not in estaciones:
                continue
            equivalencias.append({
                'de': cod, 'a': codigo, 'tipo': 'cambio_de_codigo', 'origen': 'notas_del_boletin',
                'verificado': False,
                'evidencia': ['La columna de referencias de la estación %s cita el código %s' % (codigo, cod)],
            })

    # --- equivalencias verificadas a mano (con su evidencia) --------------------------
    verificadas = leer(os.path.join(RAIZ, 'equivalencias_manual.json'),
                       {'equivalencias': [], 'cambios_trazado': []})
    equivalencias.extend(verificadas.get('equivalencias', []))

    # --- cobertura --------------------------------------------------------------------
    max_anual = max(v['estaciones'] for v in cobertura_anual.values()) if cobertura_anual else 0
    cobertura = {
        'generado': ahora(),
        'estaciones_serie': len(estaciones),
        'max_estaciones_anio': max_anual,
        'regla_parcial': 'una anualidad se marca muestra_parcial si reúne menos de la mitad de la cobertura máxima anual',
        'anios': {},
    }
    for anio in sorted(cobertura_anual):
        v = cobertura_anual[anio]
        n = v['estaciones']
        cobertura['anios'][str(anio)] = {
            'estaciones': n,
            'provincias': len(v['provincias']),
            'porcentaje_del_maximo': round(100.0 * n / max_anual, 1) if max_anual else 0.0,
            'muestra_parcial': bool(max_anual and n < 0.5 * max_anual),
            'fuentes': sorted(v['fuentes']),
            'por_provincia': dict(sorted(cobertura_prov_anual[str(anio)].items())),
        }

    # --- escritura ---------------------------------------------------------------------
    cartoteca = leer(os.path.join(RAIZ, 'cartoteca.json'), {}).get('mapas', [])
    escribir(os.path.join(destino, 'fuentes.json'),
             {'generado': ahora(), 'leyenda': leyenda, 'fuentes': fuentes,
              'cartoteca': [{k: m.get(k) for k in ('id', 'titulo', 'anio_mapa',
                                                   'anio_publicacion', 'escala', 'signatura',
                                                   'ficha', 'imagenes', 'nota')}
                            for m in cartoteca]})
    escribir(os.path.join(destino, 'estaciones.json'),
             {'generado': ahora(), 'campos': ['id', 'nombre', 'prov', 'carretera', 'pk', 'tipo',
                                              'configurac', 'lat', 'lon', 'clases', 'anio_min',
                                              'anio_max', 'n_anios', 'notas', 'codigos_historicos'],
              'estaciones': {c: {k: v for k, v in e.items()} for c, e in sorted(estaciones.items())}})
    escribir(os.path.join(destino, 'cobertura.json'), cobertura)
    escribir(os.path.join(destino, 'equivalencias.json'),
             {'generado': ahora(),
              'equivalencias': sorted(equivalencias, key=lambda x: (x['a'], x['de'])),
              'cambios_trazado': verificadas.get('cambios_trazado', [])})

    # series por provincia y anualidades
    por_prov = defaultdict(dict)
    huerfanas = []
    for codigo, serie in series.items():
        est = estaciones[codigo]
        prov = est.get('prov') or provincia_de(codigo)
        if not prov:
            # estación antigua: hereda la provincia de su equivalencia verificada
            prov = heredar_provincia(codigo, cat)
        est['prov'] = prov
        if not prov:
            huerfanas.append(codigo)
            continue
        por_prov[prov][codigo] = serie
    for prov, datos in por_prov.items():
        escribir(os.path.join(destino, 'series', slug(prov) + '.json'),
                 {'prov': prov, 'estaciones': datos})
    escribir(os.path.join(destino, 'estaciones.json'),
             {'generado': ahora(), 'campos': ['id', 'nombre', 'prov', 'carretera', 'pk', 'tipo',
                                              'configurac', 'lat', 'lon', 'clases', 'anio_min',
                                              'anio_max', 'n_anios', 'notas', 'codigos_historicos'],
              'provincias': sorted(por_prov),
              'sin_provincia': sorted(huerfanas),
              'estaciones': {c: e for c, e in sorted(estaciones.items())}})
    for anio, filas in filas_por_anio.items():
        escribir(os.path.join(destino, 'anual', str(anio) + '.json'),
                 {'anio': anio, 'campos': ['id', 'imd', 'ligeros', 'pesados', 'dias',
                                           'funcionamiento', 'edicion', 'fuente'],
                  'filas': filas})

    avisos_contados = defaultdict(int)
    for s in series.values():
        for fila in s['filas']:
            for av in (fila[13] or '').split(';'):
                if av:
                    avisos_contados[av] += 1
    avisos_contados = dict(sorted(avisos_contados.items(), key=lambda kv: -kv[1]))

    resumen = {
        'ok': True,
        'anios': [min(cobertura_anual), max(cobertura_anual)] if cobertura_anual else None,
        'estaciones': len(estaciones),
        'estaciones_con_provincia': len(estaciones) - len(huerfanas),
        'huerfanas': huerfanas[:20],
        'provincias': len(por_prov),
        'filas_canonicas': sum(len(s['filas']) for s in series.values()),
        'conflictos': sum(len(s['conflictos']) for s in series.values()),
        'equivalencias': len(equivalencias),
        'avisos': avisos_contados,
    }
    escribir(os.path.join(destino, 'resumen.json'), resumen)
    # informe nacional (agregados) para el visor y el informe MCP
    try:
        import informe as _informe
        escribir(os.path.join(destino, 'informe.json'), _informe.completo(destino))
    except Exception as e:  # noqa: BLE001 - el informe no debe tumbar la normalización
        resumen['aviso_informe'] = '%s: %s' % (type(e).__name__, e)
    print(json.dumps(resumen, ensure_ascii=False, indent=1))
    return 0


def fuentes_inv(fuentes, i):
    return sorted(fuentes)[i - 1]


def manifold_docs(m):
    docs = []
    if m.get('catalogo_estaciones'):
        docs.append(dict(m['catalogo_estaciones'], tipo='catalogo'))
    docs.extend(m.get('ediciones', []))
    docs.extend(m.get('otros', []))
    return docs


def slug(texto):
    import unicodedata
    t = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')


def ahora():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


if __name__ == '__main__':
    raise SystemExit(main())
