import unittest
from scripts import gis, auditar_riqueza, mcp_openinfra as m


class Gis(unittest.TestCase):
    def ficha(self, escala, zona, periodo='2026T2'):
        r=m.manejar(dict(jsonrpc="2.0",id=3,method="tools/call",params=dict(name="es.gis.ficha",
                    arguments=dict(escala=escala,zona=zona,periodo=periodo))))["result"]
        self.assertFalse(r.get('isError'),r['content'])
        return r["structuredContent"]

    def test_fuentes(self):
        series=gis.precios()
        self.assertEqual(series,gis.read('gis-series.json'))
        self.assertEqual(len(series),14)
        registros=gis.read('madrid-tasacion.geojson')['features']
        self.assertEqual(len(registros),179)
        self.assertEqual(sum(f['properties']['eur_m2'] is not None for f in registros),28)
        for f in registros:
            p=f['properties']
            self.assertEqual(p['eur_m2'],series[gis.T].get(p['cod_ine'],{}).get('eur_m2'))

    def test_escalas(self):
        ciudad=self.ficha('municipio','28079')
        self.assertEqual(ciudad['tasacion']['eur_m2'],5418.4)
        self.assertEqual(ciudad['poblacion_2014'],3165235)
        self.assertEqual(ciudad['codigos']['ccaa_ine'],'13')
        for escala in ('provincia','ccaa'):
            r=self.ficha(escala,'Madrid')
            self.assertEqual(r['tasacion']['eur_m2'],4089.6)
            self.assertEqual(r['ambito_fuente'],'ccaa')
        self.assertEqual(self.ficha('pais','España')['tasacion']['eur_m2'],2355)
        for nivel,z in [('distrito','Tetuán'),('barrio','Berruguete'),('municipio','Santander'),('provincia','Burgos')]:
            self.assertIsNone(self.ficha(nivel,z)['tasacion'])
        for args in [{},{'zona':'Madrid','escala':'municipio','periodo':'2099T1'}]:
            self.assertTrue(m.t_gis_ficha(args)['isError'])
        for op in ('suma','media'):
            self.assertTrue(m.t_capa_agregado(dict(id='madrid-tasacion',campo='eur_m2',operacion=op))['isError'])

    def test_cruces(self):
        perfil=gis.read('perfil_municipal.geojson')['features']
        indices=gis.read('gis-codigos.json')
        codigos={f['properties']['cod_ine'] for f in perfil}
        self.assertEqual(len(codigos),8128)
        self.assertEqual(set(indices)-codigos,{'46066','50156','46152'})
        for nivel,i,n in [('provincia',3,52),('ccaa',2,19)]:
            zonas=gis.read('gis-'+nivel+'.geojson')['features']
            self.assertEqual(len(zonas),n)
            for f in zonas:
                p=f['properties']
                filas=[r['properties'] for r in perfil if indices[r['properties']['cod_ine']][i]==p['codigo']]
                self.assertEqual(len(filas),p['municipios'])
                for k in ('poblacion_2023','farmacias','colegios_primaria'):
                    self.assertEqual(p[k],sum(r[k] for r in filas))
                self.assertEqual(p['farmacias_10000'],round(10000*p['farmacias']/p['poblacion_2023'],2))

    def test_deriva(self):
        with self.assertRaises(ValueError):
            gis.validar('municipios',['nuevo'])
        actual=auditar_riqueza.resumen()
        self.assertIn('eur_m2',actual['madrid-tasacion']['campos'])
        self.assertTrue(list(auditar_riqueza.diferencias(actual,{})))
