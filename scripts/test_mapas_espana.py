import unittest
from scripts.mapas_espana import buscar, mapas


class Mapas(unittest.TestCase):
    def test_ediciones(self):
        for nombre, fechas in (("CORINE",[1990,2000,2006,2012,2018]), ("SIOSE",[2005,2009,2011,2014])):
            for fecha in fechas:
                self.assertEqual(buscar(f"Ver {nombre} {fecha}")[0],f"{nombre.lower()}-{fecha}")
            self.assertIsNone(buscar(f"{nombre} 2025"))

    def test_capa(self):
        for nombre,cid in (("GEODE","geode-50"),("SIGPAC cultivo declarado","sigpac-cultivo-declarado"),
                           ("flujo preferente","zona-flujo-preferente"),("LiDAR","lidar")):
            self.assertEqual(buscar(nombre)[0],cid)
            self.assertTrue(mapas()[cid][1].startswith("https://"))
        self.assertIsNone(buscar("inundaciones en Zaragoza"))
        self.assertIsNone(buscar("¿Puedo consolidar estos datos?"))
