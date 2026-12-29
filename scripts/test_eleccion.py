from unittest import TestCase
from scripts.eleccion import analizar
from scripts.chat_web import nombres_para

class Eleccion(TestCase):
    def test_muestra(self):
        r=analizar({})
        self.assertEqual(len(r['mapa']),21)
        for k in ['con','sin']:
            self.assertEqual(sum(analizar({'zona':z})['datos'][k]['n'] for z in r['mapa']),r['datos'][k]['n'])
            for z in r['mapa']:
                group=analizar({'zona':z})['datos'][k]
                self.assertTrue(0<group['tp']<100 and group['margen']>0)
        self.assertIn('es.movilidad.eleccion',nombres_para('¿Cómo afecta el coche autónomo?'))

    def test_escenario(self):
        for z in analizar({})['mapa']:
            def calc(**args):return analizar(dict(zona=z,**args))['datos']['escenario']
            self.assertAlmostEqual(calc(aparcamiento=0,ocupacion=1,vacio=0)['cambio'],0)
            self.assertEqual(calc(aparcamiento=0,sustitucion=0)['cambio'],0)
            self.assertGreater(calc(sustitucion=0)['cambio'],0)
            self.assertLess(calc(ocupacion=2)['cambio'],calc(ocupacion=1)['cambio'])
            self.assertAlmostEqual(calc(ocupacion=calc()['equilibrio'])['cambio'],0)
    def test_validacion(self):
        for args in [dict(zona='fuera'),dict(ocupacion=0),dict(vacio=-1),dict(sustitucion=101),dict(aparcamiento=True)]:
            with self.assertRaises(ValueError):analizar(args)
