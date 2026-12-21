"""Reconstruye el corte comparable del visor desde los CSV oficiales MIVAU (CC BY 4.0).
Uso: python scripts/series_provinciales.py [carpeta con VDP00N_01.csv].
"""
import csv, hashlib, io, json, sys, urllib.request
from pathlib import Path
BASE = Path(__file__).resolve().parents[1]
def generar(carpeta=None):
    salida = {}
    for n, capa, periodo, campo in [
        (2,'parque-viviendas','2025 · Total','viviendas'),
        (4,'precio-suelo','2026 T2 · General','precio_suelo_eur_m2'),
        (6,'valor-tasado','2026 T2 · Libre','valor'),
        (7,'vivienda-protegida','Junio 2026 · Calificaciones definitivas','viviendas')]:
        fichero=f'VDP00{n}_01.csv'
        url='https://cdn.mivau.gob.es/portal-web-mivau/Datos_MIVAU/CSV/'+fichero
        raw=(Path(carpeta)/fichero).read_bytes() if carpeta else urllib.request.urlopen(url,timeout=60).read()
        filas=csv.reader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';')
        next(filas)
        valores={}
        for r in filas:
            if not r: continue
            codigo=r[2]
            if n==2 and r[4:6]==['2025','Totales']: v=r[6]
            elif n==4 and r[4:7]==['2026','2','PMS General'] and r[8]=='PROVINCIA': v=r[7]
            elif n==7 and r[4:9]==['2026','6','Protegida','Calificación','Definitiva']: v=r[9]
            elif n==6 and r[:2]==['2026','2'] and r[3]=='Libre':
                codigo,v=r[4],r[2]
                # Totales autonómicos solo si coinciden exactamente con una provincia.
                if not codigo and r[5]=='Total CCAA':
                    codigo={'Madrid, Comunidad de':'28','Navarra, Comunidad Foral de':'31',
                            'Asturias, Principado de':'33','Murcia, Region de':'30'}.get(r[6],'')
            else: continue
            if not codigo.isdigit() or not 1<=int(codigo)<=52: continue
            key=codigo.zfill(2)
            valor=None if v.strip() in ('','n.s.','..','-') else float(v.replace(',','.'))
            if key in valores and valores[key]!=valor: raise ValueError((capa,key))
            valores[key]=valor
        if len(valores)<50: raise ValueError(capa)
        salida[capa]=dict(url=url,sha256=hashlib.sha256(raw).hexdigest(),periodo=periodo,campo=campo,valores=valores)
    return salida
if __name__=='__main__':
    data=generar(*sys.argv[1:])
    (BASE/'datos/series_provinciales.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
