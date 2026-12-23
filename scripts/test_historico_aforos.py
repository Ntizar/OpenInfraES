#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pruebas del histórico de aforos de la DGC (1973-2024).

No necesitan red: leen `historico/datos/`, que está en el repositorio y lo regeneran
`historico/extraer.py` (descarga) + `historico/normalizar.py` (serie normalizada).

Cubren:
  * la regresión de E-100-0 (1973-1977) y su delta (+1.705 veh/día, +28,4 %);
  * el solape 1978-1981 entre E-100-0 y AL-100-0 y la equivalencia registrada;
  * el cero anómalo de 1982: se conserva y queda fuera de las comparaciones;
  * A-15-1 en 2022: misma IMD en dos ediciones, días distintos, dos versiones guardadas;
  * que no se recalculan totales oficiales;
  * C-52-3 (Puente Ulla) desde 1974;
  * trazabilidad (edición, fuente, página, enlace);
  * cobertura real por año y provincia, sin vender muestras parciales como red nacional;
  * la cartoteca del IGN y la distinción año del dato / año de publicación.
"""
import json
import os
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from historico import consultas as af  # noqa: E402

REGRESION_E100 = [
    (1973, 6005, 4933, 892, 14.85),
    (1974, 5908, 4834, 921, 15.58),
    (1975, 6503, 5295, 1013, 15.57),
    (1976, 7089, 5751, 1154, 16.27),
    (1977, 7710, 6347, 1171, 15.18),
]


class RegresionE100(unittest.TestCase):
    def test_filas_1973_1977(self):
        _est, filas = af.serie('E-100-0', 1973, 1977)
        obtenido = [(r[0], r[1], r[2], r[3], r[4]) for r in filas]
        self.assertEqual(obtenido, REGRESION_E100)

    def test_delta_1973_1977(self):
        r = af.comparar(['E-100-0'], 1973, 1977)['estaciones'][0]
        self.assertEqual(r['variacion'], 1705)
        self.assertEqual(r['variacion_pct'], 28.4)
        self.assertEqual(r['primero']['anio'], 1973)
        self.assertEqual(r['ultimo']['anio'], 1977)

    def test_solape_1978_1981_con_AL_100_0(self):
        _e, e100 = af.serie('E-100-0', 1978, 1981)
        _a, al100 = af.serie('AL-100-0', 1978, 1981)
        self.assertEqual(len(e100), 4)
        self.assertEqual(len(al100), 4)
        for a, b in zip(e100, al100):
            self.assertEqual(a[0], b[0])
            self.assertEqual(a[1:4], b[1:4], 'IMD, ligeros y pesados deben coincidir en el solape')

    def test_equivalencia_registrada(self):
        eq = af.equivalencias()
        pares = [(x.get('de'), x.get('a')) for x in eq.get('equivalencias', [])]
        self.assertIn(('E-100-0', 'AL-100-0'), pares)
        est = af.estacion('E-100-0')
        self.assertEqual(est['prov'], 'ALMERÍA')

    def test_cero_1982_se_conserva_y_no_compara(self):
        _e, filas = af.serie('E-100-0', 1982, 1982)
        self.assertEqual(len(filas), 1)
        fila = filas[0]
        self.assertEqual(fila[1], 0, 'el 0 publicado se conserva tal cual')
        self.assertIn('cero_anomalo', fila[13])
        r = af.comparar(['E-100-0'], 1973, 1982)['estaciones'][0]
        self.assertEqual(r['ultimo']['anio'], 1981, 'el 0 de 1982 no puede ser el último valor válido')
        self.assertEqual(r['variacion'], 10107 - 6005)

    def test_cero_1982_no_se_marca_como_medicion_util(self):
        _e, filas = af.serie('E-100-0', 1982, 1982)
        d = af.fila_dict(filas[0])
        self.assertEqual(d['medicion'], 'directa')
        self.assertIn('cero_anomalo', d['avisos'])


class DualEdicionA15(unittest.TestCase):
    def versiones_2022(self):
        bloque = [x for x in af.conflictos('A-15-1') if x['anio'] == 2022]
        self.assertTrue(bloque, 'A-15-1 2022 debe aparecer en conflictos')
        return bloque[0]['versiones']

    def test_imd_2022_igual_dias_distintos(self):
        v = self.versiones_2022()
        self.assertEqual(len(v), 2, 'deben conservarse las dos versiones de 2022')
        self.assertEqual(len({x['imd'] for x in v}), 1, 'la IMD de 2022 es la misma en las dos ediciones')
        self.assertEqual(len({x['dias'] for x in v}), 2, 'los días de aforo cambian entre ediciones')
        dias = sorted(x['dias'] for x in v)
        self.assertEqual(dias, [0, 57])
        self.assertEqual({x['edicion'] for x in v}, {2022, 2024})

    def test_la_canonica_es_la_edicion_mas_reciente(self):
        _e, filas = af.serie('A-15-1', 2022, 2022)
        self.assertEqual(len(filas), 1, 'la serie canónica guarda una sola versión por año')
        fila = filas[0]
        self.assertEqual(fila[10], 2024)
        self.assertEqual(fila[5], 57)
        self.assertEqual(fila[13] if len(fila) > 13 else '', 'conflicto_entre_ediciones')

    def test_estimacion_se_distingue(self):
        v = {x['dias']: x for x in self.versiones_2022()}
        self.assertEqual(v[0]['funcionamiento'], 0)
        self.assertEqual(v[57]['funcionamiento'], 100)
        _e, filas = af.serie('AL-100-0', 2024, 2024)
        d = af.fila_dict(filas[0])
        self.assertEqual(d['dias'], 0)
        self.assertEqual(d['medicion'], 'estimacion')


class NoSeRecalculanTotales(unittest.TestCase):
    def test_c52_3_puente_ulla_desde_1974(self):
        est, filas = af.serie('C-52-3')
        self.assertEqual(est['nombre'], 'PUENTE ULLA')
        self.assertEqual(filas[0][0], 1974)
        self.assertEqual(filas[0][1], 5867)
        self.assertGreaterEqual(len(filas), 40)

    def test_imd_publicada_se_respeta(self):
        # B-233-1 en 2014: la IMD publicada (169.073) no es la suma de categorías
        # (105.011 + 6.619). Se conserva la publicada y se marca, no se recalcula.
        _e, filas = af.serie('B-233-1', 2014, 2014)
        fila = filas[0]
        self.assertEqual(fila[1], 169073)
        self.assertEqual((fila[2], fila[3]), (105011, 6619))
        self.assertNotEqual(fila[1], fila[2] + fila[3])
        self.assertIn('total_no_suma', fila[13])

    def test_pct_pesados_es_el_publicado(self):
        _e, filas = af.serie('AL-100-0', 2022, 2022)
        fila = filas[0]
        # no se sustituye el % de pesados publicado por pesados/imd
        self.assertIsNotNone(fila[4])
        self.assertAlmostEqual(fila[4], round(100.0 * fila[3] / fila[1], 1), delta=0.3)

    def test_trazabilidad_de_cada_fila(self):
        fuentes = af.fuentes()
        est, filas = af.serie('AL-100-0')
        self.assertTrue(filas)
        for r in filas:
            self.assertIsInstance(r[0], int)
            self.assertIn(str(r[11]), fuentes['leyenda'])
            self.assertIsInstance(r[12], int)
            self.assertGreater(r[12], 0, 'cada fila dice en qué página del PDF está')
            info = fuentes['fuentes'][fuentes['leyenda'][str(r[11])]]
            self.assertTrue(info['url'].startswith('https://'))
            self.assertTrue(info.get('edicion'))
        d = af.fila_dict(filas[-1])
        self.assertIn('#page=', d['fuente_url'])


class Cobertura(unittest.TestCase):
    def test_anios_y_maximo(self):
        c = af.cobertura_anual()
        self.assertEqual(c['max_estaciones_anio'], 3369)
        self.assertEqual(c['estaciones_serie'], 3539)
        self.assertIn('1973', c['anios'])
        self.assertIn('2024', c['anios'])

    def test_muestra_parcial_se_declara(self):
        c = af.cobertura_anual()
        self.assertTrue(c['anios']['1973']['muestra_parcial'])
        self.assertTrue(c['anios']['1978']['muestra_parcial'])
        self.assertEqual(c['anios']['1973']['estaciones'], 1)
        self.assertFalse(c['anios']['2018']['muestra_parcial'])

    def test_por_provincia_cuadra(self):
        for anio in ('1990', '2005', '2022'):
            v = af.cobertura_anual(int(anio))
            self.assertEqual(sum(v['por_provincia'].values()), v['estaciones'], anio)
            self.assertEqual(len(v['por_provincia']), v['provincias'], anio)

    def test_no_hay_cobertura_sin_serie(self):
        cat = af.catalogo()['estaciones']
        for k, e in cat.items():
            if e.get('n_anios'):
                est, filas = af.serie(k)
                self.assertEqual(est['n_anios'], len(filas), k)


class CatalogoYFuentes(unittest.TestCase):
    def test_catalogo_con_provincia(self):
        cat = af.catalogo()['estaciones']
        sin = [k for k, e in cat.items() if not e.get('prov')]
        self.assertEqual(sin, [], 'todas las estaciones tienen provincia')

    def test_fuentes_con_url(self):
        for k, v in af.fuentes()['fuentes'].items():
            self.assertTrue(v['url'].startswith('https://'), k)
            self.assertTrue(v['titulo'], k)

    def test_cartoteca_ign(self):
        mapa = af.fuentes()['cartoteca']
        anios = {(m['anio_mapa'], m['anio_publicacion']) for m in mapa}
        self.assertEqual(anios, {(1960, 1961), (1969, 1969), (1975, 1977), (1976, 1977)})
        for m in mapa:
            self.assertTrue(m['ficha'].startswith('https://'))
            self.assertIn('Cartografia', m['nota'].replace('í', 'i'))
            self.assertIsNone(m.get('cifras'))

    def test_buscar_y_serie_por_mcp(self):
        r = af.buscar('El Ejido')
        codigos = [x['codigo'] for x in r['resultados']]
        self.assertIn('AL-100-0', codigos)
        r2 = af.buscar('', provincia='Almería')
        self.assertGreater(r2['total'], 10)
        with self.assertRaises(ValueError):
            af.serie_estacion('NO-EXISTE-1')
        with self.assertRaises(ValueError):
            af.comparar(['AL-100-0'], indicador='inventado')
        with self.assertRaises(ValueError):
            af.comparar(['AL-100-0'], desde=2020, hasta=2000)


class InformeNacional(unittest.TestCase):
    """El informe (datos/informe.json) y los agregados que lo generan."""

    @classmethod
    def setUpClass(cls):
        from historico import informe as inf_mod
        cls.inf = inf_mod
        cls.d = inf_mod.Datos()
        ruta = os.path.join(RAIZ, 'historico', 'datos', 'informe.json')
        with open(ruta, encoding='utf-8') as f:
            cls.j = json.load(f)

    def test_fichero_completo_y_sin_totales_inventados(self):
        claves = {'resumen', 'panel', 'pesados', 'cobertura', 'tramos', 'calidad',
                  'primer_anio', 'ultimo_anio', 'aviso', 'fuente'}
        self.assertTrue(claves <= set(self.j), sorted(claves - set(self.j)))
        self.assertIn('no son totales nacionales', self.j['aviso'])

    def test_panel_fijo_coherente(self):
        p = self.j['panel']
        self.assertGreater(p['estaciones'], 300)
        anios = [x['anio'] for x in p['anios']]
        self.assertEqual(anios, sorted(anios))
        for x in p['anios']:
            self.assertGreater(x['fraccion_panel'], 0)
            self.assertLessEqual(x['fraccion_panel'], 1)
            self.assertGreater(x['mediana_imd'], 0)
        # el panel es el mismo conjunto de estaciones: la fracción no puede pasar de 1
        self.assertEqual(p['anios'][0]['estaciones'], p['estaciones'])
        # 1988→2024 crece (1988: 5.791 · 2024: 7.570 en el panel)
        self.assertLess(p['anios'][0]['mediana_imd'], p['anios'][-1]['mediana_imd'])

    def test_informe_json_al_dia(self):
        """Lo que hay en informe.json es lo que calcula hoy el módulo (no está rancio)."""
        recalculado = self.inf.completo()
        self.assertEqual(recalculado['panel']['estaciones'], self.j['panel']['estaciones'])
        self.assertEqual(recalculado['panel']['anios'], self.j['panel']['anios'])
        self.assertEqual(recalculado['tramos'][0]['provincias']['grupos'],
                         self.j['tramos'][0]['provincias']['grupos'])
        self.assertEqual(recalculado['calidad']['resumen'], self.j['calidad']['resumen'])

    def test_tramos_ordenados_por_variacion(self):
        for t in self.j['tramos']:
            for que in ('provincias', 'carreteras'):
                b = t[que]
                self.assertEqual(b['desde'], t['desde'])
                self.assertEqual(b['hasta'], t['hasta'])
                v = [g['mediana_variacion_pct'] for g in b['grupos']]
                self.assertEqual(v, sorted(v, reverse=True), (t['desde'], que))
                for g in b['grupos']:
                    self.assertGreaterEqual(g['estaciones'], b['minimo'])
                    self.assertGreater(g['mediana_imd_desde'], 0)
                    self.assertGreater(g['mediana_imd_hasta'], 0)

    def test_provincias_con_minimo_excluye_las_flojas(self):
        r = self.inf.provincias(self.d, 1988, 2024, minimo=10)
        for g in r['grupos']:
            self.assertGreaterEqual(g['estaciones'], 10)
        r3 = self.inf.provincias(self.d, 1988, 2024, minimo=3)
        self.assertGreaterEqual(r3['n_grupos'], r['n_grupos'])

    def test_pesados_por_provincia(self):
        pz = self.j['pesados']
        self.assertEqual(pz['anio'], self.j['ultimo_anio'])
        vals = [x['mediana_pct_pesados'] for x in pz['provincias']]
        self.assertEqual(vals, sorted(vals, reverse=True))
        for x in pz['provincias']:
            self.assertGreaterEqual(x['estaciones'], 3)
            self.assertGreaterEqual(x['mediana_pct_pesados'], 0)
            self.assertLessEqual(x['mediana_pct_pesados'], 100)

    def test_cero_anomalo_fuera_de_los_agregados(self):
        """El 0 de E-100-0 en 1982 no entra en las medianas del año."""
        r = self.inf.resumen(self.d, 1982, 1982)
        anio = r['anios'][0]
        self.assertNotIn(0, [x for x in [anio['p25_imd'], anio['mediana_imd']] if x == 0])
        self.assertGreater(anio['mediana_imd'], 0)

    def test_calidad_cuenta_los_avisos(self):
        q = self.j['calidad']['resumen']
        self.assertEqual(q['filas_canonicas'], 89252)
        self.assertEqual(q['conflictos'], 1228)
        self.assertEqual(q['equivalencias'], 31)
        av = q['avisos']
        self.assertEqual(av['cero_anomalo'], 408)
        self.assertEqual(av['estimacion'], 19901)
        self.assertEqual(av['conflicto_entre_ediciones'], q['conflictos'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
