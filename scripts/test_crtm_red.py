import json
import unittest
from scripts.mcp_openinfra import RAIZ, t_movilidad_zona, t_crtm_demanda, t_capa_consulta


class RedCRTM(unittest.TestCase):
    def test_inventario(self):
        inv=json.loads((RAIZ/'datos/crtm-zonas.json').read_bytes())
        self.assertEqual(len(inv['zonas']),84)
        for k in inv['capas']:
            cid='crtm-'+k
            fs=json.loads((RAIZ/('datos/'+cid+'.geojson')).read_bytes())['features']
            self.assertEqual(sum('zt84' in f['properties'] for f in fs),
                             sum(z['oferta'].get(k,0) for z in inv['zonas'].values()))
            self.assertEqual(t_capa_consulta(dict(id=cid,limite=1))['structuredData']['coincidencias'],len(fs))
        self.assertEqual(sum(inv['programa'].values()),5519)
        poz=t_movilidad_zona(dict(zona='28115'))['structuredData']['crtm']
        self.assertIn('Antiguo Matadero',poz['programa_sin_punto'])

    def test_demanda(self):
        self.assertTrue(t_crtm_demanda(dict(periodo='2030-01'))['isError'])
        for periodo in ('2026-11','2026-12-06'):
            v=t_crtm_demanda(dict(periodo=periodo))['structuredData']['valores']
            self.assertEqual(v['Total_4_Modos']['Viajeros'],sum(v[k]['Viajeros'] for k in v if k!='Total_4_Modos'))
