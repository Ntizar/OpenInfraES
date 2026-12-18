"""Indicadores municipales. El cuarto dígito regional es de control."""
import csv, io, json, urllib.request
from pathlib import Path

datos = Path(__file__).resolve().parents[1] / 'datos'
destino = datos / 'consumos_locales.json'
base = 'https://datos.comunidad.madrid/'
series = {'agua':'volumen_agua_facturado','luz':'energia_electrica_facturada'}

def leer(url):
    with urllib.request.urlopen(url,timeout=45) as r:
        return r.read().decode('utf-8-sig')

from datetime import datetime, timezone
from urllib.error import HTTPError
from math import isfinite

if __package__:
    from .publicar_geojson import atomico
else:
    from publicar_geojson import atomico


def descargar(clave, nombre, filas, anterior):
    salida = {"fuentes": {}, "consumos": {}}
    paquete=json.loads(leer(base+'api/3/action/package_show?id='+nombre))['result']
    url=next(r['url'] for r in paquete['resources'] if r['format']=='CSV')
    tabla={}
    for row in csv.reader(io.StringIO(leer(url)),delimiter=';'):
        if len(row)!=8 or row[1]!='Municipios': continue
        year,_,codigo,_,medida,valor,unidad,estado=row
        if len(codigo)!=4 or not codigo.isdigit(): raise ValueError(codigo)
        cod='28'+codigo[:3]
        if cod not in filas: raise ValueError(cod)
        campo=medida.split(' (')[0]
        if campo not in ('Total','Per cápita'): continue
        v = float(valor.replace(',', '.')) if valor not in ('', '-', '..') else None
        if v is not None and not isfinite(v):
            raise ValueError("Valor no finito")
        row_year = tabla.setdefault(cod, {}).setdefault(int(year), {})
        if campo in row_year and row_year[campo] != v:
            raise ValueError("Observaciones contradictorias")
        row_year[campo] = v
    if len(tabla)<175: raise ValueError(nombre)
    for cod,years in tabla.items():
        year=max(years)
        v=years[year]
        if year<anterior.get('consumos',{}).get(cod,{}).get(clave,[0])[0]: raise ValueError(year)
        # Un cero del Canal puede indicar ausencia de servicio.
        if (v.get('Per cápita') or 0)<=0 or (v.get('Total') or 0)<=0: continue
        previo=years.get(year-1,{}).get('Per cápita')
        salida['consumos'].setdefault(cod,{})[clave]=[year,v['Per cápita'],v['Total'],previo if previo and previo>0 else None]
    n=sum(clave in x for x in salida['consumos'].values())
    print(clave,n,salida['consumos']['28079'][clave])
    if n<150: raise ValueError(n)
    return {cod: x[clave] for cod, x in salida['consumos'].items()}, url


def generar():
    filas = {}
    for f in json.loads((datos/'municipios.geojson').read_text())['features']:
        p=f['properties']
        filas[p['cod_ine']]=[p['nombre'],p['provincia_nombre'],int(p['poblacion']),p['anio_poblacion']]
    salida={'municipios':filas,'fuentes':{},'consumos':{}}
    anterior=json.loads(destino.read_text()) if destino.exists() else {}
    salida["estado_fuentes"] = {}
    for clave, nombre in series.items():
        previos = {cod: x[clave] for cod, x in anterior.get("consumos", {}).items() if clave in x}
        estado = {"comprobado": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            valores, recurso = descargar(clave, nombre, filas, anterior)
            if not valores.keys() >= previos.keys():
                raise ValueError("Pérdida de cobertura municipal")
            estado.update(estado="actualizado", recurso=recurso, ultima_descarga=estado["comprobado"])
        except (OSError, ValueError, KeyError, TypeError, StopIteration, csv.Error) as exc:
            if not previos:
                raise
            motivo = f"HTTP {exc.code}" if isinstance(exc, HTTPError) else type(exc).__name__
            valores = previos
            previo = anterior.get("estado_fuentes", {}).get(clave, {})
            estado.update(estado="último dato válido", motivo=motivo,
                          ultima_descarga=previo.get("ultima_descarga"), recurso=previo.get("recurso"))
            print(f"::warning::{nombre} · {motivo}. Se mantiene la última serie válida.")
        estado["municipios"] = len(valores)
        salida["estado_fuentes"][clave] = estado
        salida["fuentes"][clave] = base + "dataset/" + nombre
        for cod, v in valores.items():
            salida["consumos"].setdefault(cod, {})[clave] = v
    atomico(destino, (json.dumps(salida, ensure_ascii=False, allow_nan=False, separators=(",", ":"))+"\n").encode())


if __name__ == "__main__":
    generar()
