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
