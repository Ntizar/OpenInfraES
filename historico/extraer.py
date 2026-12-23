#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Descarga y extrae los informes oficiales de aforo (boletines, anejos y estudios).

Determinista: no gasta tokens, no interpreta, solo extrae texto y filas con `parsear.py`.
Incremental e idempotente: cada documento se identifica por su sha256 y su resultado queda
en `historico/crudo/<id>.json`; una segunda pasada no vuelve a descargar ni a escribir.
El PDF se borra en cuanto se extrae: en el disco solo queda el JSON de filas.

Uso:
  python3 historico/extraer.py                    # procesa lo que falte del manifiesto
  python3 historico/extraer.py --solo boletin-primarias-2024
  python3 historico/extraer.py --lote 2           # como mucho 2 documentos por pasada
  python3 historico/extraer.py --descubrir        # busca ediciones nuevas en el CDN
  python3 historico/extraer.py --refrescar <id>   # fuerza redescarga de un documento
  python3 historico/extraer.py --resumen          # estado de lo ya extraído

Códigos de salida: 0 bien, 2 falta dependencia, 3 hay ediciones nuevas sin registrar.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
CRUDO = os.path.join(RAIZ, 'crudo')
MANIFIESTO = os.path.join(RAIZ, 'fuentes.json')
UA = 'Mozilla/5.0 (OpenInfraES aforos; https://ntizar.github.io/OpenInfraES/)'
# Presupuesto de disco: nunca empezar una descarga si no quedan 250 MB libres.
MINIMO_LIBRE = 120 * 1024 * 1024

sys.path.insert(0, RAIZ)


def leer_json(ruta, defecto=None):
    try:
        with open(ruta, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto if defecto is not None else {}


def escribir_json(ruta, datos):
    tmp = ruta + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(datos, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, ruta)


def manifiesto():
    return leer_json(MANIFIESTO, {'ediciones': [], 'cartoteca': []})


def documentos(m):
    """Todos los documentos descargables del manifiesto, en orden de dependencia."""
    docs = []
    if m.get('catalogo_estaciones'):
        docs.append(dict(m['catalogo_estaciones'], tipo='catalogo'))
    docs.extend(m.get('ediciones', []))
    docs.extend(m.get('otros', []))
    return docs


def libre():
    return shutil.disk_usage(RAIZ).free


def descargar(url, destino):
    """Descarga a `destino` y devuelve (sha256, bytes)."""
    peticion = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
    parcial = destino + '.part'
    h = hashlib.sha256()
    bytes_ = 0
    with urllib.request.urlopen(peticion, timeout=300) as r, open(parcial, 'wb') as f:
        longitud = int(r.headers.get('Content-Length') or 0)
        if longitud == 0:
            f.close()
            os.remove(parcial)
            raise RuntimeError('el servidor sirve un archivo vacio (0 bytes)')
        if longitud and libre() - longitud < MINIMO_LIBRE:
            os.remove(parcial) if os.path.exists(parcial) else None
            raise RuntimeError('sin espacio: %d MB libres, faltan %d MB' %
                               (libre() // 1048576, longitud // 1048576))
        while True:
            trozo = r.read(1 << 20)
            if not trozo:
                break
            f.write(trozo)
            h.update(trozo)
            bytes_ += len(trozo)
    os.replace(parcial, destino)
    return h.hexdigest(), bytes_


def fecha_documento(textos):
    """Última fecha dd/mm/aaaa que aparece en el pie de un informe (su edición impresa)."""
    for texto in reversed(textos):
        for m in re.finditer(r'\b(\d{2}/\d{2}/\d{4})\b', texto):
            return m.group(1)
    return None


def extraer_textos(pdf, fuente, refs=None):
    """Devuelve uno de: [textos por página], o {pagina: [líneas]} para informes girados."""
    import parsear
    import glifos
    lector_pdf = glifos.lector(pdf)
    total = len(lector_pdf.pages)
    if fuente.get('girado'):
        return glifos.texto_decodificado(pdf, refs=refs)
    return [lector_pdf.pages[i].extract_text(extraction_mode='layout') for i in range(total)]


def procesar_pdf(ruta, fuente, refs):
    """Extrae estaciones del PDF según el formato declarado en el manifiesto."""
    import parsear
    textos = extraer_textos(ruta, fuente, refs)
    estaciones = []
    avisos = []
    if fuente.get('girado'):
        for pagina in sorted(textos):
            cab, filas, descartadas = parsear.parsear_pagina_girada(textos[pagina], pagina)
            if cab.get('codigo') and len(filas) >= fuente.get('minimo_filas', 3):
                estaciones.append({'codigo': cab['codigo'], 'cabecera': cab,
                                   'paginas': [pagina], 'filas': filas})
            if descartadas:
                avisos.append({'pagina': pagina, 'filas_descartadas': len(descartadas)})
        paginas_texto = []
    else:
        paginas_texto = textos
        for bloque in parsear.parsear_documento(textos):
            estaciones.append(bloque)
    publicacion = None
    if not fuente.get('girado'):
        pies = [t for t in textos if t.strip()]
        publicacion = fecha_documento(pies[-1:])
    return estaciones, {'paginas': len(textos), 'publicacion': publicacion, 'avisos': avisos}


def procesar_catalogo(estado, doc, m):
    ruta = os.path.join(CRUDO, doc['id'] + '.json')
    if os.path.exists(ruta):
        datos = leer_json(ruta)
        if datos.get('url') == doc['url']:
            return False
    if libre() < MINIMO_LIBRE:
        raise RuntimeError('sin espacio')
    os.makedirs(CRUDO, exist_ok=True)
    tmp = os.path.join(CRUDO, '_catalogo.js')
    sha, bytes_ = descargar(doc['url'], tmp)
    crudo = open(tmp, encoding='utf-8').read()
    os.remove(tmp)
    cuerpo = crudo.split('=', 1)[1].strip().rstrip(';')
    datos = json.loads(cuerpo)
    salida = {'url': doc['url'], 'edicion': doc.get('edicion'), 'tipo': 'catalogo',
              'id': doc['id'], 'sha256': sha, 'bytes': bytes_,
              'estaciones': [dict(f['properties'], lon=f['geometry']['coordinates'][0],
                                  lat=f['geometry']['coordinates'][1])
                             for f in datos['features']]}
    escribir_json(ruta, salida)
    estado[doc['id']] = {'url': doc['url'], 'sha256': sha, 'bytes': bytes_,
                         'estaciones': len(salida['estaciones']), 'fecha': ahora()}
    return True


def ahora():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def procesar_documento(doc, refs, refrescar=False):
    """Devuelve (hecho, estado_doc)."""
    os.makedirs(CRUDO, exist_ok=True)
    ruta_json = os.path.join(CRUDO, doc['id'] + '.json')
    previo = leer_json(ruta_json)
    if previo.get('url') == doc['url'] and not refrescar:
        return False, {'url': doc['url'], 'sha256': previo.get('sha256'), 'reutilizado': True,
                       'estaciones': len(previo.get('estaciones', [])),
                       'filas': sum(len(e['filas']) for e in previo.get('estaciones', []))}
    pdf = os.path.join(CRUDO, doc['id'] + '.pdf')
    sha, bytes_ = descargar(doc['url'], pdf)
    try:
        estaciones, info = procesar_pdf(pdf, doc, refs)
    finally:
        if os.path.exists(pdf):
            os.remove(pdf)
    salida = {'id': doc['id'], 'url': doc['url'], 'edicion': doc.get('edicion'),
              'clase': doc.get('clase'), 'tipo': doc.get('tipo'), 'titulo': doc.get('titulo'),
              'sha256': sha, 'bytes': bytes_, 'paginas': info['paginas'],
              'publicacion': info.get('publicacion'), 'estaciones': estaciones,
              'avisos': info.get('avisos', [])}
    escribir_json(ruta_json, salida)
    return True, {'url': doc['url'], 'sha256': sha, 'bytes': bytes_, 'paginas': info['paginas'],
                  'publicacion': info.get('publicacion'), 'estaciones': len(estaciones),
                  'filas': sum(len(e['filas']) for e in estaciones), 'fecha': ahora(),
                  'avisos': len(info.get('avisos', []))}


def refs_glifos():
    """Mapa de glifos de referencia (se guarda en crudo/glifos.json para no recalcularlo)."""
    import glifos
    ruta = os.path.join(CRUDO, 'glifos.json')
    guardado = leer_json(ruta, {})
    if guardado.get('familias'):
        # las claves de caja/contorno no caben en JSON: se reconstruye desde el PDF fuente
        pass
    return None


def construir_refs(doc_ref, ruta_pdf):
    import glifos
    return glifos.mapa_referencia(ruta_pdf)


def descubrir(m):
    """Prueba (HEAD) los patrones conocidos del CDN y devuelve ediciones no registradas."""
    conocidos = {d['url'] for d in documentos(m)}
    nuevas = []
    base = m.get('patrones', {})
    for nombre, patron in (base.get('boletines') or {}).items():
        for anio in range(2019, 2028):
            url = patron.replace('{anio}', str(anio))
            if url in conocidos:
                continue
            if existe(url):
                nuevas.append({'id': '%s-%d' % (nombre.replace('_', '-'), anio), 'url': url,
                               'edicion': anio, 'tipo': 'boletin', 'pendiente': True})
    for anio in range(2019, 2028):
        url = (base.get('visor') or '').replace('{anio}', str(anio))
        if url and url not in conocidos and existe(url):
            nuevas.append({'id': 'visor-%d' % anio, 'url': url, 'edicion': anio,
                           'tipo': 'catalogo', 'pendiente': True})
    return nuevas


def existe(url):
    peticion = urllib.request.Request(url, method='HEAD', headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(peticion, timeout=30) as r:
            return r.status == 200 and int(r.headers.get('Content-Length') or 0) > 1000
    except (urllib.error.URLError, urllib.error.HTTPError, OSError):
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--solo', default='')
    ap.add_argument('--lote', type=int, default=0)
    ap.add_argument('--refrescar', action='append', default=[])
    ap.add_argument('--descubrir', action='store_true')
    ap.add_argument('--registrar', action='store_true',
                    help='añade al manifiesto la edición nueva descubierta')
    ap.add_argument('--resumen', action='store_true')
    args = ap.parse_args()
    m = manifiesto()
    os.makedirs(CRUDO, exist_ok=True)
    estado = leer_json(os.path.join(CRUDO, 'estado.json'))

    if args.descubrir:
        nuevas = descubrir(m)
        if nuevas:
            escribir_json(os.path.join(CRUDO, 'nuevas_ediciones.json'), nuevas)
            for n in nuevas:
                print('NUEVA %s %s' % (n['id'], n['url']))
            if args.registrar:
                for n in nuevas:
                    m['ediciones'].append({'id': n['id'], 'url': n['url'], 'edicion': n['edicion'],
                                           'tipo': 'boletin', 'clase': n['id'].split('-')[0],
                                           'formato': 'pdf-estaciones'})
                escribir_json(MANIFIESTO, m)
            else:
                return 3
        else:
            print('sin ediciones nuevas')
        return 0

    if args.resumen:
        for doc in documentos(m):
            previo = leer_json(os.path.join(CRUDO, doc['id'] + '.json'))
            if previo:
                filas = sum(len(e.get('filas') or []) for e in previo.get('estaciones', [])
                            if isinstance(e, dict))
                print('%-32s %5d est %6d filas  %s' % (doc['id'], len(previo.get('estaciones', [])),
                                                       filas, previo.get('publicacion') or ''))
            else:
                estado = doc.get('estado')
                print('%-32s %s' % (doc['id'], ('pendiente · ' + estado) if estado and estado != 'ok'
                                    else 'pendiente (se extrae en el próximo lote)'))
        return 0

    try:
        import parsear  # noqa: F401
        import glifos
    except ImportError as e:
        print('falta dependencia: %s (pip install pypdf fonttools)' % e)
        return 2

    docs = documentos(m)
    if args.solo:
        filtro = {x.strip() for x in args.solo.split(',') if x.strip()}
        docs = [d for d in docs if d['id'] in filtro]
    hechos = 0
    refs = None
    for doc in docs:
        if args.lote and hechos >= args.lote:
            print('lote agotado: %d documento(s); quedan para otra pasada' % args.lote)
            break
        if doc.get('estado') == 'vacio_en_origen':
            print('vacio %-32s (0 bytes en origen; se salta)' % doc['id'])
            continue
        if doc.get('tipo') == 'catalogo' or doc.get('formato') == 'json':
            if procesar_catalogo(estado, doc, m):
                hechos += 1
                print('OK   %-32s catalogo' % doc['id'])
            continue
        try:
            if doc.get('girado') and refs is None:
                refs = obtener_refs(m, estado)
            hecho, info = procesar_documento(doc, refs, refrescar=doc['id'] in args.refrescar)
        except Exception as e:  # noqa: BLE001 (el lote sigue con el siguiente documento)
            print('FALLO %-31s %s: %s' % (doc['id'], type(e).__name__, e))
            continue
        if hecho:
            hechos += 1
        estado[doc['id']] = dict(info, fecha=ahora())
        print('%s %-32s %5s est %6s filas %s' % ('OK  ' if hecho else 'ya  ', doc['id'],
                                                 info.get('estaciones'), info.get('filas', ''),
                                                 info.get('sha256', '')[:12]))
    escribir_json(os.path.join(CRUDO, 'estado.json'), estado)
    return 0


def obtener_refs(m, estado):
    """Reconstruye el mapa de glifos desde el PDF de referencia (boletín con ToUnicode)."""
    import glifos
    ref_doc = next((d for d in documentos(m) if d.get('referencia_glifos')), None)
    if not ref_doc:
        return {}
    ruta = os.path.join(CRUDO, ref_doc['id'] + '.ref.pdf')
    if not os.path.exists(ruta):
        if libre() < MINIMO_LIBRE:
            raise RuntimeError('sin espacio para la referencia de glifos')
        descargar(ref_doc['url'], ruta)
    try:
        return glifos.mapa_referencia(ruta)
    finally:
        os.remove(ruta)


if __name__ == '__main__':
    sys.exit(main())
