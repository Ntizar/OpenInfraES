from datetime import date
import unittest
from scripts.laboratorio import run,DIAS
from scripts import chat_web

class Laboratorio(unittest.TestCase):
    def test_historia(self):
        for line in ['BR1','SE833','159','E5']:
            r=run({'linea':line})
            self.assertEqual(len(r['semana']),7)
            self.assertAlmostEqual(r['marzo'][0],sum(r['semana'][str(i)][0] for i in [18,19,20])/3,places=2)
            if r['evento']:
                e=r['evento']
                for a,b in e['dias']:
                    self.assertEqual((date.fromisoformat(b)-date.fromisoformat(a)).days,28)
                self.assertAlmostEqual(e['cambio'],e['despues'][0]-e['antes'][0]*e['controlDespues'][0]/e['controlAntes'][0],places=1)
        self.assertIsNone(run({'linea':'SE833'})['semana']['23'])

    def test_escenarios(self):
        for p in DIAS:
            r=run(dict(perfil=p,max_buses=8))
            self.assertLessEqual(r['evaluados'],210)
            b=r['seleccion']
            for row,load in zip(b['sentidos'],b['captacion']):
                self.assertTrue(all(v>=0 for v in row['modos'].values()))
                self.assertAlmostEqual(row['viajes'],sum(row['modos'].values()))
                self.assertLessEqual(sum(load.values()),70*60/b['intervalo']+1e-8)
            self.assertLessEqual(b['flota'],8)
            self.assertEqual(b['coches'],max(x['coches'] for x in b['opciones']))
        r=run(dict(sin_directo=True))
        self.assertFalse(any(x['emt'] for x in r['seleccion']['sentidos']))
        self.assertEqual(run(dict(cobertura=0))['seleccion']['viajeros'],0)
        self.assertFalse(run(dict(hora=18))['cadenas'])

    def test_parametros(self):
        for args in [dict(hora=True),dict(hora=24),dict(linea='BR1',perfil='lunes'),dict(cobertura=110),
                     dict(origen='7901',destino='7901'),dict(max_buses=-2),dict(linea='../'),dict(sin_directo=1)]:
            with self.assertRaises(ValueError):run(args)
        self.assertIn('es.movilidad.laboratorio',chat_web.nombres_para('Busca corredores sin EMT directa'))
