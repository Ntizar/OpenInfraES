"""Demanda eléctrica mensual. Ejecutar desde raíz con caché opcional."""
import json, csv, hashlib, sys, tempfile, urllib.request, datetime
from pathlib import Path
from decimal import Decimal

# Orden INE 01..19 según actualizarValoresGeo de www.ree.es/themes/custom/ree/js/ree.js
ids = [4,5,11,8743,8742,6,8,7,9,15,16,17,13,21,14,10,20,8744,8745]
url = ('https://apidatos.ree.es/es/datos/demanda/evolucion?start_date=2025-01-01T00:00'
       '&end_date=2025-12-31T23:59&time_trunc=month&geo_trunc=electric_system&geo_limit={limite}&geo_ids=')
D = Path('datos')
id = 'ree-demanda-mensual'
def generar(cache, destino):
    regiones = json.loads((D/'gis-ccaa.geojson').read_text())['features']
    hashes, filas = {}, []
    for f in regiones:
        p = f['properties']
        ine = p['codigo']
        codigo = str(ids[int(ine)-1])
        raw = (cache/codigo).read_bytes() if cache else urllib.request.urlopen(url.format(limite={'8742':'canarias','8743':'baleares','8744':'ceuta','8745':'melilla'}.get(codigo,'ccaa'))+codigo,timeout=90).read()
        hashes[codigo] = hashlib.sha256(raw).hexdigest()
        datos = json.loads(raw,parse_float=Decimal)
        serie, = [s for s in datos['included'] if s['type']=='Demanda']
        meses = serie['attributes']['values']
        if [m['datetime'][:7] for m in meses]!=[f'2025-{n:02}' for n in range(1,13)]:
            raise ValueError('Mes ausente o duplicado en '+ine)
        props = dict(nombre=p['ccaa'],cod_ine=ine,geo_ree=codigo,anio=2025)
        for i,m in enumerate(meses,1):
            if m['value'] is None or m['value']<=0: raise ValueError(ine)
            filas.append([ine,codigo,m['datetime'][:7],m['value']])
            props['m'+str(i)] = float(m['value'])
        props['total_mwh'] = float(sum(m['value'] for m in meses))
        f['properties'] = props
    if len(hashes)!=19 or len(set(hashes.values()))!=19 or len(filas)!=228:
        raise ValueError('Comprobar ámbito territorial REE')
    recibo=dict(capa=id,titulo='Demanda eléctrica mensual por comunidad y ciudad autónoma · 2025',
        fuente='REE',editor='Red Eléctrica',licencia='https://www.ree.es/es/aviso-legal',
        url='https://www.ree.es/es/apidatos',limites={'8742':'canarias','8743':'baleares','8744':'ceuta','8745':'melilla','resto':'ccaa'},descarga=url+'{geo_ree}',sha256_por_id=hashes,
        descargado=datetime.date.today().isoformat(),actualizado='2025',origen='api',origen_txt='API',
        features=19,metodo='REData, demanda mensual en MWh. Total anual calculado como suma de los doce meses.')
    with tempfile.TemporaryDirectory(dir=destino) as tmp:
        base=Path(tmp)
        with (base/(id+'.csv')).open('w') as out:
            w=csv.writer(out)
            w.writerow(['cod_ine','geo_ree','periodo','demanda_mwh'])
            w.writerows(sorted(filas))
        (base/(id+'.geojson')).write_text(json.dumps(dict(type='FeatureCollection',features=regiones),ensure_ascii=False))
        (base/(id+'_recibo.json')).write_text(json.dumps(recibo,ensure_ascii=False,indent=2))
        for p in base.iterdir(): p.replace(destino/p.name)

if __name__=='__main__':
    destino=Path(sys.argv[1]).resolve()
    if destino.is_relative_to(Path(__file__).resolve().parents[1]):
        raise SystemExit('Solo uso privado fuera del repositorio. Consultar condiciones de REE.')
    generar(Path(sys.argv[2]) if len(sys.argv)>2 else None,destino)
