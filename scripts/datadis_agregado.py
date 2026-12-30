"""Descarga de prevalidación fuera del repositorio. Solo API agregada."""
import argparse
import calendar
import datetime
import getpass
import json
import os
from pathlib import Path
import tempfile
import urllib.parse
import urllib.request

BASE = 'https://datadis.es/'
SECTOR = {'1':'residencial','2':'industrial','3':'servicios','4':'no_especificado'}


class SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def paginas(consulta, limite=2000):
    vistos = set()
    for n in range(100000):
        respuesta = consulta(n, limite)
        filas = respuesta.get('content') if isinstance(respuesta, dict) else respuesta
        if not isinstance(filas,list) or len(filas)>limite:
            raise ValueError('Revisar esquema Datadis')
        if isinstance(respuesta,dict) and respuesta.get('number',n)!=n:
            raise ValueError('Página incorrecta')
        for fila in filas:
            if not isinstance(fila,dict) or not fila:
                raise ValueError('Fila inválida')
            clave = json.dumps(fila,sort_keys=True)
            if clave in vistos:
                raise ValueError('Registro duplicado entre páginas')
            vistos.add(clave)
            yield fila
        if len(filas)<limite or isinstance(respuesta,dict) and respuesta.get('last') is True:
            if not vistos or isinstance(respuesta,dict) and respuesta.get('totalElements',len(vistos))!=len(vistos):
                raise ValueError('Cobertura incompleta')
            return
    raise ValueError('Límite de páginas')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('ccaa',choices=[f'{i:02}' for i in range(1,20)])
    parser.add_argument('mes',help='AAAA-MM')
    parser.add_argument('destino',type=Path)
    args = parser.parse_args()
    destino = args.destino.resolve()
    if destino.is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error('Guardar la muestra fuera del repositorio')
    fecha = datetime.date.fromisoformat(args.mes+'-01')
    fin = fecha.replace(day=calendar.monthrange(fecha.year,fecha.month)[1])
    op = urllib.request.build_opener(SinRedireccion())
    login = urllib.parse.urlencode(dict(username=os.getenv('DATADIS_USER') or getpass.getpass('Usuario: '),
                                        password=os.getenv('DATADIS_PASSWORD') or getpass.getpass('Clave: ')))
    with op.open(BASE+'nikola-auth/tokens/login',login.encode(),timeout=45) as r:
        token = r.read().decode().strip()
    if token.count('.')!=2:
        raise ValueError('Respuesta de autenticación inesperada')
    params = dict(startDate=fecha.strftime('%Y/%m/%d'),endDate=fin.strftime('%Y/%m/%d'),community=args.ccaa)
    url = BASE+'api-public/api-search'

    def consulta(n, limite):
        q = urllib.parse.urlencode(dict(params,page=n,pageSize=limite))
        req = urllib.request.Request(url+'?'+q,headers={'Authorization':'Bearer '+token})
        with op.open(req,timeout=90) as r:
            return json.load(r)

    with tempfile.TemporaryDirectory(dir=destino.parent) as tmp:
        path = Path(tmp)/'agregado.json'
        datos = dict(fuente=url,filtros=params,sectores=SECTOR,licencia='pendiente',
                     filas=list(paginas(consulta)))
        path.write_text(json.dumps(datos,ensure_ascii=False))
        path.chmod(0o600)
        path.replace(destino)


if __name__ == '__main__':
    main()
