import json
import unittest
from scripts.indice_fuentes import buscar, indice, paquetes, CEE


class TestIndice(unittest.TestCase):
    def test_paginas(self):
        a = buscar({'portal':'madrid','formato':'csv','limit':1})
        self.assertEqual(a['siguiente'],1)
        b = buscar({'portal':'madrid','formato':'csv','limit':1,'offset':1})
        self.assertNotEqual(a['resultados'][0]['id'],b['resultados'][0]['id'])
        for args in ({'offset':-1},{'limit':True},{'id':'inventada'},{'portal':'desconocido'}):
            with self.assertRaises(ValueError):
                buscar(args)

    def test_recursos(self):
        fichas = indice('fuentes')['fichas']
        enlaces = indice('recursos')
        self.assertEqual(len(fichas),len(enlaces))
        for f in fichas:
            self.assertEqual(len(enlaces[f['id']]),f['recursos'])
        self.assertIn(CEE,[f['id'] for f in buscar({'filtro':'certificados eficiencia energetica'})['resultados']])
        self.assertIn(indice('cee')['url'], [r['url'] for r in buscar({'id':CEE,'formato':'csv'})['resultados']])

    def test_balance(self):
        g = indice('cee')['grupos']
        self.assertEqual(g['total']['registros'],sum(v['registros'] for k,v in g.items() if k!='total'))
        for v in g.values():
            for campo in ('consumo','emisiones'):
                self.assertEqual(v['registros'],sum(v[campo].values()))

    def test_pagina_repetida(self):
        with self.assertRaises(ValueError):
            list(paquetes('https://example.org',lambda _:json.dumps(
                {'success':True,'result':{'count':2,'results':[{'id':'x'}]}})))

    def test_nacionales(self):
        ofertas = buscar({'portal':'es','filtro':'catastro edificios'})
        self.assertEqual(ofertas['total'],1)
        oficinas = buscar({'id':'es:catastro-edificios','filtro':'Madrid','formato':'ATOM'})
        self.assertEqual(oficinas['total'],1)
        self.assertIn('/28/',oficinas['resultados'][0]['url'])
        self.assertIn('31/12/2026',buscar({'id':'es:ais'})['ficha']['estado'])
        self.assertTrue(all(f['enlace'].startswith('https://') for f in indice('nacionales')))

    def test_catastro(self):
        import mcp_openinfra as m
        a = indice('catastro')['madrid']
        self.assertEqual(set(a),set(m._atlas_madrid()['datos']['municipio']))
        self.assertEqual(len({x['codigo_catastro'] for x in a.values()}),179)
        for ine,f in a.items():
            for k in ('edificios','parcelas','direcciones'):
                self.assertTrue(f[k].endswith('.'+f['codigo_catastro']+'.zip'))
        self.assertEqual(a['28020']['codigo_catastro'],'28021')
        self.assertEqual(a['28021']['codigo_catastro'],'28020')
        obj=m.t_madrid_ficha({'codigo':'28079'})['structuredData']['objeto']
        self.assertEqual(obj['catastro']['codigo_catastro'],'28900')
