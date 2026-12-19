"""Incorpora series municipales al atlas sin recalcular la geometría."""
import json
from pathlib import Path

D = Path(__file__).resolve().parents[1] / 'datos'


def actualizar():
    path = D / 'atlas_madrid.json'
    atlas = json.loads(path.read_text())
    rows = atlas['datos']['municipio']
    local = json.loads((D / 'consumos_locales.json').read_text())
    tas = json.loads((D / 'madrid-tasacion_recibo.json').read_text())
    precios = json.loads((D / 'madrid-tasacion.geojson').read_text())
    assert len(rows) == 179

    def serie(key, titulo, unidad, url, valores):
        atlas['meta'][key] = dict(nombre=titulo, unidad=unidad, url=url,
                                  escalas=['municipio'], tasa=False)
        for cod, row in rows.items():
            row[key] = valores.get(cod)

    for k, titulo, u, total in [('agua','Agua facturada por el Canal','m³','m³'),
                                ('luz','Electricidad facturada','kWh','MWh')]:
        values = {c:r[k] for c,r in local['consumos'].items() if k in r}
        year, = {v[0] for v in values.values()}
        for campo, label, unit, fn in [
            ('hab','por habitante',u+'/hab.',lambda v:v[1]),
            ('total','total',total,lambda v:v[2]),
            ('variacion','variación anual por habitante','%',lambda v:round(100*(v[1]/v[3]-1),2) if v[3] else None)]:
            serie(k+'_'+campo, f'{titulo} · {label} · {year}', unit, local['fuentes'][k],
                  {c:fn(v) for c,v in values.items()})
    for key,label in [('eur_m2','vivienda libre'),('hasta_5','hasta 5 años'),('mas_5','más de 5 años'),
                      ('trimestral_pct','variación trimestral'),('anual_pct','variación anual')]:
        serie('tasacion_'+key, f"Tasación · {label} · {tas['fecha_dato']}",
              '%' if key.endswith('pct') else '€/m²', tas['url'],
              {f['properties']['cod_ine']:f['properties'][key] for f in precios['features']})
    if __package__:
        from .objetos_madrid import escribir
    else:
        from objetos_madrid import escribir
    escribir(atlas)
    path.write_text(json.dumps(atlas,ensure_ascii=False,separators=(',',':'),allow_nan=False))


if __name__ == '__main__':
    actualizar()
