"""Genera fichas territoriales y comprueba los contratos de las dos fuentes de tasaciones."""
import csv
import json
import sys
import urllib.request
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'datos'
CAM = 'https://datos.comunidad.madrid/dataset/'
ORIGEN = {'municipios':'valor_tasado_vivienda_municipio_antiguedad','ambitos':'valor_tasado_vivienda_tipo'}
FECHA = '2026-12-13'
T = '2026T2'
# Provincias INE, agrupadas en orden de código autonómico.
GRUPOS = ['04 11 14 18 21 23 29 41','22 44 50','33','07','35 38','39','05 09 24 34 37 40 42 47 49',
          '02 13 16 19 45','08 17 25 43','03 12 46','06 10','15 27 32 36','28','30','31','01 20 48','26','51','52']
REGION = {p:f'{i:02}' for i,grupo in enumerate(GRUPOS,1) for p in grupo.split()}
# Los polígonos nuts2_es de este repositorio identifican Madrid con 12, Valencia con 17, etc.
NUTS = dict(zip([f'{i:02}' for i in range(1,20)],'01 02 03 04 05 06 07 08 09 17 10 11 12 13 14 15 16 18 19'.split()))
def read(name):
    return json.loads((D/name).read_bytes())

def save(name,obj):
    (D/name).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n',encoding='utf8')

def validar(k,campos):
    dim='Antigüedad' if k=='municipios' else 'Tipología'
    esperados=['Año','Periodo','Territorio',dim,'Indicador','Valor','Unidad','Estado dato']
    if sorted(campos)!=sorted(esperados):
        raise ValueError(f'{k}: nuevos {set(campos)-set(esperados)}, ausentes {set(esperados)-set(campos)}')
    return dim

def precios(verificar=False):
    nombres={r['nombre']:c for c,r in read('atlas_madrid.json')['datos']['municipio'].items()}
    nombres['Rozas de Madrid (Las)']=nombres['Rozas de Madrid, Las']
    series=defaultdict(dict)
    for k,slug in ORIGEN.items():
        if verificar:
            with urllib.request.urlopen('https://datos.comunidad.madrid/api/3/action/package_show?id='+slug,timeout=30) as f:
                url=next(r['url'] for r in json.load(f)['result']['resources'] if r['format'].lower()=='csv')
            if not url.startswith(CAM): raise ValueError(url)
            with urllib.request.urlopen(url,timeout=45) as f:
                lineas=f.read().decode('utf-8-sig').splitlines()
        else:
            lineas=(ROOT/'scripts/fuentes_gis'/f'{k}.csv').read_text(encoding='utf-8-sig').splitlines()
        rows=csv.DictReader(lineas,delimiter=';')
        dim=validar(k,rows.fieldnames)
        for r in rows:
            if r['Año']<'2023' or not r['Periodo'] or r['Unidad']=='Sin unidad': continue
            t=r['Año']+r['Periodo']
            if k=='municipios':
                cod=nombres[r['Territorio']]
                campo={'Total':'eur_m2','Hasta 5 años':'hasta_5','Más de 5 años':'mas_5'}[r[dim]]
            else:
                cod={'España':'ES','Comunidad de Madrid':'13'}[r['Territorio']]
                campo={'Vivienda libre':'eur_m2','Vivienda protegida':'protegida'}[r[dim]]
            if r['Indicador']!='Serie':
                if campo!='eur_m2': continue
                campo={'Tasa de variación sobre el periodo anterior':'trimestral_pct',
                       'Tasa de variación sobre igual período del año anterior':'anual_pct'}[r['Indicador']]
            if r['Unidad']!=('Porcentaje' if campo.endswith('_pct') else 'Euros/m2'): raise ValueError(r)
            fila=series[t].setdefault(cod,{})
            if campo in fila: raise ValueError(r)
            fila[campo]=None if r['Valor'] in ('','-','..') else float(r['Valor'])
    if max(series)!=T or len(series)!=14: raise ValueError(f'Revisar periodos {sorted(series)}')
    if verificar and series!=read('gis-series.json'): raise ValueError('Revisión de valores o cobertura de la Comunidad')
    return series

def publicar(cid,fs,entidad,url,periodo,metodo,fecha):
    save(cid+'.geojson',dict(type='FeatureCollection',features=fs))
    save(cid+'_recibo.json',dict(capa=cid,fuente=entidad,editor=entidad,url=url,producto=cid,
        licencia='CC BY 4.0',crs='EPSG:4326',features=len(fs),descargado=fecha,fecha_dato=periodo,metodo=metodo))

def main():
    serie=precios()
    save('gis-series.json',serie)
    fs=read('madrid-vivienda.geojson')['features']
    for f in fs:
        p=f['properties']
        cod=p['codigo']
        q={k:serie[T].get(cod,{}).get(k) for k in ('eur_m2','hasta_5','mas_5','trimestral_pct','anual_pct')}
        v=q['eur_m2']
        q.update(nombre=p['nombre'],municipio=p['nombre'],cod_ine=cod,provincia='Madrid',ccaa='Madrid',periodo=T,
                 tramo='Sin dato' if v is None else ['< 2000','2000–2999','3000–3999','≥ 4000'][sum(v>=a for a in (2000,3000,4000))])
        f['properties']=q
    publicar('madrid-tasacion',fs,'Comunidad de Madrid',CAM+ORIGEN['municipios'],T,
             'Vivienda libre, €/m². Municipios de más de 25.000 habitantes. Sin dato no implica precio cero.',FECHA)
    filas=[f['properties'] for f in read('perfil_municipal.geojson')['features']]
    fuente=read('perfil_municipal_recibo.json')
    for nivel,nuts in [('provincia','3'),('ccaa','2')]:
        fs=read('nuts'+nuts+'_es.geojson')['features']
        for f in fs:
            p=f['properties']
            cod=p['codigo'] if nuts=='3' else next(k for k,v in NUTS.items() if v==p['codigo'])
            grupo=[r for r in filas if (r['cod_ine'][:2] if nuts=='3' else REGION[r['cod_ine'][:2]])==cod]
            q={k:sum(r[k] for r in grupo) for k in ('poblacion_2023','farmacias','colegios_primaria')}
            v=round(10000*q['farmacias']/q['poblacion_2023'],2)
            q.update(nombre=p['nombre'],codigo=cod,municipios=len(grupo),farmacias_10000=v,
                     ccaa=grupo[0]['ccaa'],tramo=['< 4','4 a < 5','5 a < 6','≥ 6'][sum(v>=a for a in (4,5,6))])
            if nuts=='3': q['provincia']=grupo[0]['provincia']
            f['properties']=q
        publicar('gis-'+nivel,fs,'MITECO',fuente['endpoint'],'2023',
                 'Suma municipal por código INE. Tasa por 10.000 sobre la población agregada. Geometría NUTS del visor.',fuente['descargado'])

if __name__=='__main__':
    if '--verificar' in sys.argv: precios(True)
    else: main()
