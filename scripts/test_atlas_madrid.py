import unittest
import mcp_openinfra as m


class Madrid(unittest.TestCase):
    def test_atlas(self):
        atlas = m._atlas_madrid()
        geom = m.cargar_json('atlas_limites.json')
        for level, n in [('municipio',179),('distrito',21),('barrio',131)]:
            rows = atlas['datos'][level]
            self.assertEqual(len(rows), n)
            self.assertTrue(all(geom[c] for c in rows))
        for year, (total, dist, bar) in atlas['control'].items():
            for level,n in [('distrito',dist),('barrio',bar)]:
                self.assertEqual(sum(r['pol'+year+'_0'] for r in atlas['datos'][level].values()),n)
            self.assertGreaterEqual(total,dist)
            self.assertGreaterEqual(dist,bar)
        self.assertEqual(sum(r[2] for r in m.cargar_json('atlas_trafico.json')),atlas['control']['2025'][2])

    def test_mcp(self):
        for name in ['es.madrid.comparar','es.madrid.indicadores','es.madrid.trafico']:
            h=m.POR_NOMBRE[name]
            r=m.manejar({'method':'tools/call','id':1,'params':{'name':name,'arguments':h['ejemplo']}})['result']
            self.assertFalse(r['isError'])
            self.assertTrue(r['structuredContent'])
            self.assertTrue(r['meta']['fuentes'][0]['url'])
        r=m.t_madrid_comparar({'indicadores':['pol2025_0'],'escala':'municipio'})
        self.assertTrue(r['isError'])


if __name__ == '__main__':
    unittest.main()
