import json
import unittest
from scripts.mcp_openinfra import RAIZ, t_movilidad_tablas


class Estudios(unittest.TestCase):
    def tabla(self,key):
        return json.loads((RAIZ/'historico/estudios'/f'{key}.json').read_bytes())

    def test_indice(self):
        index=self.tabla('indice')
        self.assertEqual(len(index),28)
        for t in index:
            d=self.tabla(t['id'])
            self.assertEqual(len(d['filas']),t['registros'])
            self.assertTrue(d['fuentes'] and d['nota'])
            self.assertTrue(all(len(r)==len(t['campos']) for r in d['filas']))

    def test_muestras(self):
        for year in ('2004','2018'):
            for table in ('od','etapas','enlaces'):
                t=self.tabla(table+year)
                self.assertGreaterEqual(min(r[t['campos'].index('Muestra')] for r in t['filas']),10)
        self.assertTrue(all(r[6]>=10 for r in self.tabla('tiques')['filas']))
        self.assertEqual(len(set(r[0] for r in self.tabla('parking')['filas'])),95)
        self.assertTrue(all(r[6]==sum(r[7:]) for r in self.tabla('gtfs')['filas']))

    def test_consulta(self):
        q=dict(tabla='od2018',filtros={'ZT84':'7906'},limite=2)
        d=t_movilidad_tablas(q)['structuredData']
        self.assertEqual(len(d['filas']),2)
        self.assertTrue(all(r[0]=='7906' for r in d['filas']))
        self.assertNotEqual(d['filas'],t_movilidad_tablas(dict(q,inicio=2))['structuredData']['filas'])
        for bad in [dict(tabla='../sureste'),dict(q,inicio=-1),dict(q,filtros={'prueba':1})]:
            self.assertTrue(t_movilidad_tablas(bad)['isError'])
