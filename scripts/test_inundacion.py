import unittest
from unittest.mock import patch
from scripts import inundacion as i


class Inundacion(unittest.TestCase):
    def test_validacion(self):
        for args in [{}, {"cp": "00000"}, {"lat": "nan", "lon": 0},
                     {"cp": "28015", "lat": 40, "lon": -3}]:
            with self.assertRaises(ValueError):
                i.consultar(args)

    def test_parcial(self):
        def fuente(url):
            if "Codpost" in url:
                return dict(postalCode="01001", lat=42.85, lng=-2.68)
            if "q50/" in url:
                raise TimeoutError
            return dict(type="FeatureCollection", features=[{}] if "q500/" in url else [])
        with patch.object(i, "leer", fuente):
            d = i.consultar({"cp": "01001"})
        self.assertEqual(d["cp_referencia"], "01001")
        self.assertEqual([x["estado"] for x in d["escenarios"]],
                         ["sin coincidencia", "no disponible", "sin coincidencia",
                          "coincidencia", "sin coincidencia", "coincidencia"])
