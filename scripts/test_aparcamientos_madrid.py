"""Ejecutar desde raíz con python -m scripts.test_aparcamientos_madrid."""
import json
from scripts.mcp_openinfra import RAIZ, t_capa_consulta, t_movilidad_zona


def test_aparcamientos():
    ids = set()
    for tipo in ('pr', 'par', 'pub'):
        cid = 'madrid-aparcamientos-' + tipo
        fs = json.loads((RAIZ / ('datos/'+cid+'.geojson')).read_text(encoding='utf8'))['features']
        page = t_capa_consulta(dict(id=cid, limite=2))['structuredData']
        assert page['coincidencias'] == len(fs) and page['devueltos'] == 2
        for f in fs:
            p = f['properties']
            assert p['pk'] not in ids
            ids.add(p['pk'])
            if tipo == 'pr':
                assert p['publicas'] and p['zona']
    fichas = []
    for i in range(1,22):
        a = t_movilidad_zona(dict(zona=f'79{i:02}'))['structuredData']['aparcamientos']
        fichas.extend(a['fichas'])
        assert (a['disuasorias'] or 0) <= (a['publicas_incluye_pr'] or 0)
    assert len(fichas) == len({p['pk'] for p in fichas})
    assert ids - {p['pk'] for p in fichas} == {'24122'}  # Manuel Noya, sin distrito
    assert sum(p['publicas'] for p in fichas if p['tipo']=='pr') == 4349


if __name__ == '__main__':
    test_aparcamientos()
