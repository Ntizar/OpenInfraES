#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lee las fichas de la Cartoteca del IGN y deja el catálogo de mapas de tráfico en
`historico/cartoteca.json`.

Estos mapas nacionales de aforos son cartografía escaneada: no traen cifras por estación
dentro del fichero, así que se catalogan como fuente cartográfica (año del mapa, fecha de
publicación, escala, signatura y dónde se descargan). Si un día hay cifras, se incorporan
en crudo a `historico/crudo`, no aquí.

Uso: python3 historico/cartoteca.py [--refrescar fichas]
"""
import argparse
import html
import json
import os
import re
import time
import urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
FICHAS = os.path.join(RAIZ, 'cartoteca')
FICHEROS = os.path.join(RAIZ, 'cartoteca.json')
IDS = [
    ('003766', 'https://www.ign.es/web/catalogo-cartoteca/resources/html/003766.html'),
    ('003687', 'https://www.ign.es/web/catalogo-cartoteca/resources/html/003687.html'),
    ('003688', 'https://www.ign.es/web/catalogo-cartoteca/resources/html/003688.html'),
    ('003689', 'https://contenido.ign.es/web/catalogo-cartoteca/resources/html/003689.html'),
]
CAMPOS = {'Ámbito geográfico': 'ambito', 'Materia': 'materia', 'Fecha': 'fecha_publicacion',
          'Autor(es)': 'autor', 'Lugar de publicación': 'lugar_publicacion', 'Escala': 'escala',
          'Lengua': 'lengua', 'Descripción física': 'descripcion_fisica',
          'Datos de publicación': 'publicacion', 'Datos de impresión': 'impresion',
          'Signatura': 'signatura', 'Notas': 'notas'}
EMOJI = '🗺️🏷️⏳✍️🇪🇸🔍🌐🖼️✒️🖨️🗄️📓📏'


def limpio(texto):
    x = re.sub(r'<script.*?</script>|<style.*?</style>', '', texto, flags=re.S)
    x = re.sub(r'<[^>]+>', ' ', x)
    return html.unescape(re.sub(r'\s+', ' ', x)).strip()


def descargar(fid, url, destino):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    pet = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 OpenInfraES/1.0'})
    with urllib.request.urlopen(pet, timeout=120) as r:
        datos = r.read()
    with open(destino, 'wb') as f:
        f.write(datos)
    return len(datos)


ROTULOS = ['Título', 'Subtítulo', 'Responsable', 'Material', 'Escala', 'Proyección',
           'Coordenadas', 'Zona', 'Lugar publicación', 'Nombre editor', 'Fecha publicación',
           'Lugar impresión', 'Nombre impresor', 'Fecha impresión', 'Extensión obra',
           'Detalles físicos', 'Dimensiones', 'Organismo', 'Lugar físico', 'Signatura',
           'URL', 'Descripción']


def _marc(texto, etiqueta):
    """Subcampos de un campo MARC de la ficha (p. ej. T245 -> {'a': título, 'c': autor})."""
    corte = texto.find('Campo Valor')
    if corte > 0:
        texto = texto[corte:]
    m = re.search(etiqueta + r'\s*[^$]{0,200}?(.*?)(?=T\d{3} |Punto de acceso|$)', texto, flags=re.S)
    if not m:
        return {}
    salida = {}
    for trozo in m.group(1).split('$')[1:]:
        trozo = trozo.strip()
        trozo = re.sub(r'^([a-z0-9]) - (?:' + '|'.join(re.escape(r) for r in ROTULOS) + r')\s+',
                       r'\1=', trozo)
        if '=' in trozo[:4]:
            cod, valor = trozo.split('=', 1)
            salida[cod.strip()] = valor.strip()
    return salida


def parsear(fid, url, ruta):
    with open(ruta, encoding='utf-8', errors='replace') as f:
        crudo = f.read()
    texto = limpio(crudo)
    t245 = _marc(texto, 'T245')
    t255 = _marc(texto, 'T255')
    t260 = _marc(texto, 'T260')
    t300 = _marc(texto, 'T300')
    t852 = _marc(texto, 'T852')
    titulo = t245.get('a')
    anio_mapa = None
    mm = re.search(r'(?:a[ñn]o|en)\s+(\d{4})', titulo or '')
    if mm:
        anio_mapa = int(mm.group(1))
    fecha = t260.get('c') or ''
    anio_pub = int(re.search(r'(\d{4})', fecha).group(1)) if re.search(r'(\d{4})', fecha) else None
    escala = (t255.get('a') or '').rstrip(' .')
    if t255.get('b') and t255['b'] not in escala:
        escala += ' · 1:%s' % t255['b']
    imagenes = sorted({u for u in re.findall(r'https?://[^"\'\s<>]+?\.(?:jpg|jpeg|tif|tiff|jp2)',
                                             crudo, flags=re.I)
                       if 'Miniatura' not in u and 'miniatura' not in u and 'icon-' not in u},
                      key=lambda u: (not u.startswith('https'), u))
    fichas = sorted(set(imagenes))
    return {
        'id': 'ign-cartoteca-' + fid,
        'titulo': titulo,
        'ficha': url,
        'anio_mapa': anio_mapa,
        'anio_publicacion': anio_pub,
        'autor': t245.get('c'),
        'escala': escala or None,
        'coordenadas': t255.get('c'),
        'publicacion': ' '.join(x for x in (t260.get('a'), t260.get('b'), t260.get('c')) if x) or None,
        'descripcion_fisica': ' '.join(x for x in (t300.get('a'), t300.get('b'), t300.get('c')) if x) or None,
        'signatura': t852.get('j'),
        'imagenes': fichas,
        'pdf_ficha': 'https://www.ign.es/web/catalogo-cartoteca/resources/pdfcards/card%s.pdf' % fid,
        'licencia': 'Condiciones de uso del IGN · https://www.ign.es/resources/licencia/Condiciones_licenciaUso_IGN.pdf',
        'cifras': None,
        'nota': 'Cartografía escaneada: se cataloga el mapa (año, escala, signatura, descarga). '
                'No se transcriben cifras por estación.',
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--refrescar', action='store_true', help='vuelve a descargar las fichas')
    args = ap.parse_args()
    os.makedirs(FICHAS, exist_ok=True)
    mapas = []
    for fid, url in IDS:
        ruta = os.path.join(FICHAS, 'ign_%s.html' % fid)
        if args.refrescar or not os.path.exists(ruta) or os.path.getsize(ruta) < 2000:
            descargar(fid, url, ruta)
        mapas.append(parsear(fid, url, ruta))
    salida = {'generado': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
              'fuente': 'Cartoteca del IGN · catálogo de la cartoteca',
              'organismo': 'IGN · Ministerio de Obras Públicas / Dirección General de Carreteras (mapas)',
              'mapas': mapas}
    with open(FICHEROS, 'w', encoding='utf-8') as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)
    for m in mapas:
        print(m['id'], '|', m['titulo'], '| mapa', m['anio_mapa'], '| pub', m['anio_publicacion'],
              '|', m['escala'], '|', m['signatura'], '|', len(m['imagenes']), 'imagen(es)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
