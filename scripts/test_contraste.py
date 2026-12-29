import unittest
from scripts.contraste import calidad,error_pct,horario
from scripts.laboratorio import run
from scripts.chat_web import nombres_para

class Contraste(unittest.TestCase):
    def test_calendar(self):
        for line in ['159','E5']:
            def day(d):return horario(dict(linea=line,fecha=d))
            holiday=day('2023-05-01')
            self.assertEqual(holiday['salidas'],day('2023-04-30')['salidas'])
            work=day('2023-11-14')
            self.assertEqual(work['salidas'][0],work['primera'][0][2])
            self.assertGreater(len(work['traza']),10)
            self.assertNotEqual(work['salidas'],holiday['salidas'])
        for args in [dict(fecha='2025-03-18'),dict(linea='BR1'),dict(sentido=True),dict(hora=-1)]:
            with self.assertRaises(ValueError):horario(args)
        self.assertIn('es.movilidad.contraste',nombres_para('horario histórico de E5'))

    def test_station(self):
        d=calidad()
        self.assertGreater(len(d['estaciones']),0)
        for e in d['estaciones']:
            self.assertEqual(len(e['real']),4)
            self.assertAlmostEqual(e['wape'],100*sum(abs(x-y) for x,y in zip(e['real'],e['modelo']))/sum(e['real']),delta=.1)
        self.assertIsNone(error_pct(0,20))
        self.assertEqual(error_pct(20,25),25)

    def test_modal(self):
        base=dict(origen='7912',destino='7913',max_buses=8)
        x=run(base)
        y=run(dict(**base,calibrar=True))
        self.assertIsNone(y['error_captacion'])
        for a,b in zip(x['seleccion']['sentidos'],y['seleccion']['sentidos']):
            self.assertAlmostEqual(sum(b['modos'].values()),a['viajes'])
            self.assertAlmostEqual(b['modos']['Otros'],a['modos']['Otros'])
            self.assertTrue(all(0<t<=180 for t in b['minutos_edm']))
        self.assertGreater(run(dict(linea='BR1'))['error_mixto_pct']['marzo'],0)

    def test_control(self):
        from statistics import median
        d=horario(dict(evento='SE833'))
        self.assertEqual(len(d['dias']),20)
        self.assertEqual(d['dias'][10:],[i+14 for i in d['dias'][:10]])
        self.assertEqual(d['ruido_pct'],median(abs(x['placebo_pct']) for x in d['puntos']))
        for x in d['puntos']:
            self.assertLessEqual(x['metros'],250)
            self.assertEqual(len(set(x['controles'])),10)
            self.assertNotIn(x['id'],x['controles'])
