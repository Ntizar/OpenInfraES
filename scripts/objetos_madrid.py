"""Proyección compacta del atlas. El código de barrio empieza por el distrito."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRUPOS = {
    'Población y vivienda': ['poblacion','densidad','turisticas','tasacion_eur_m2'],
    'Movilidad': ['paradas-autobus','nap-metro','dgt-electrolineras','dgt2024_34','pol2025_0'],
    'Servicios': ['educacion','sanidad-ign','farmacias2025','agua_hab'],
}


def vinculos(nivel, codigo, datos):
    def ref(n,c):
        return dict(id=f'ES:28:{n}:{c}', nombre=datos[n][c]['nombre'])
    padre = None
    hijos = []
    if nivel=='barrio':
        padre = ref('distrito',codigo[:2])
    if nivel=='distrito':
        padre = ref('municipio','28079')
        hijos = [ref('barrio',c) for c in datos['barrio'] if c[:2]==codigo]
    if nivel=='municipio' and codigo=='28079':
        hijos = [ref('distrito',c) for c in datos['distrito']]
    return dict(**ref(nivel,codigo), pertenece_a=padre, contiene=hijos)


def compacto(atlas):
    salida = dict(fecha=atlas['fecha'], grupos=GRUPOS, niveles={})
    for nivel,rows in atlas['datos'].items():
        campos = {}
        for grupo in GRUPOS.values():
            for k in grupo:
                m = atlas['meta'][k]
                if nivel not in m['escalas']:
                    continue
                url = m['url']
                if k in ('poblacion','densidad') and nivel!='municipio':
                    url = atlas['paneles'][int(nivel=='barrio')]
                elif k=='densidad':
                    url = 'https://github.com/Ntizar/OpenInfraES/blob/main/datos/municipios/28.geojson'
                campos[k]=[m['nombre'],m['unidad'],url]
        salida['niveles'][nivel]=dict(campos=campos, filas={
            c:[r['nombre'],r.get('ref2025'),*[r.get(k) for k in campos]] for c,r in rows.items()})
    return salida


def escribir(atlas):
    path = ROOT/'indice'/'territorios.json'
    path.write_text(json.dumps(compacto(atlas),ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')


if __name__=='__main__':
    escribir(json.loads((ROOT/'datos/atlas_madrid.json').read_text()))
