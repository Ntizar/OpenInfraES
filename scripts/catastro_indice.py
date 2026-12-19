"""Descubre los ATOM de Catastro y enlaza Madrid por topónimo comprobado."""
import json
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
if __package__:
    from .indice_fuentes import ROOT, OUT, leer, normal
else:
    from indice_fuentes import ROOT, OUT, leer, normal

BASE = 'https://www.catastro.hacienda.gob.es/INSPIRE/'
FEEDS = {'edificios':'buildings/ES.SDGC.BU.atom.xml',
         'parcelas':'CadastralParcels/ES.SDGC.CP.atom.xml',
         'direcciones':'Addresses/ES.SDGC.AD.atom.xml'}


def entradas(raw):
    for entry in ET.fromstring(raw).findall('{*}entry'):
        titulo = entry.findtext('{*}title').strip()
        url = entry.find('{*}link').get('href').replace('http://','https://',1)
        if urlsplit(url).netloc not in ('www.catastro.hacienda.gob.es','geo.araba.eus','apli.bizkaia.eus','b5m.gipuzkoa.eus','filescartografia.navarra.es') or not url.startswith('https://'):
            raise ValueError(url)
        yield titulo, url


def generar(descargar=leer):
    municipios = json.loads((ROOT/'datos/atlas_madrid.json').read_text())['datos']['municipio']
    claves = {normal(' '.join(reversed(v['nombre'].split(', ')))):k for k,v in municipios.items()}
    if len(claves)!=179:
        raise ValueError('Atlas incompleto o nombres ambiguos')
    claves['gargantilla del lozoya y pinil'] = '28063'  # topónimo truncado del ATOM
    madrid, oficinas = {}, {}
    for tipo,ruta in FEEDS.items():
        oficinas[tipo] = [[nombre.replace('Territorial office','Gerencia'),url]
                          for nombre,url in entradas(descargar(BASE+ruta)) if url.lower().endswith(('.xml','.atom'))]
        if len(oficinas[tipo])<50:
            raise ValueError('Directorio incompleto')
        [feed] = [url for nombre,url in oficinas[tipo] if nombre.endswith('28 Madrid')]
        for titulo,url in entradas(descargar(feed)):
            cod, nombre = re.sub(r' (buildings|Cadastral Parcels|addresses)$','',titulo,flags=re.I).split('-',1)
            ine = claves[normal(nombre)]
            if not re.fullmatch('28[0-9]{3}',cod) or not url.lower().endswith('.'+cod+'.zip'):
                raise ValueError(titulo)
            fila = madrid.setdefault(ine,dict(codigo_catastro=cod, nombre=municipios[ine]['nombre']))
            if tipo in fila or fila['codigo_catastro']!=cod:
                raise ValueError(titulo)
            fila[tipo]=url
    if set(madrid)!=set(municipios) or len({v['codigo_catastro'] for v in madrid.values()})!=179:
        raise ValueError('Cruce municipal incompleto')
    if not all(FEEDS.keys() <= v.keys() for v in madrid.values()):
        raise ValueError('Faltan descargas municipales')
    out = OUT/'catastro.json'
    tmp = out.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(madrid=madrid, oficinas=oficinas),ensure_ascii=False,separators=(',',':'))+'\n')
    tmp.replace(out)


if __name__=='__main__':
    generar()
