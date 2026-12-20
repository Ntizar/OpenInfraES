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

    def test_barrera_y_rodeo(self):
        self.assertEqual(i.umbral([[1, 9, 2], [2, 4, 3]], (0,0), (0,2)), 4)
        with self.assertRaises(ValueError):
            i.umbral([[1, -9999, 2]], (0,0), (0,2))
        with self.assertRaises(ValueError):
            i.subida(41, -1, 42, -1)

    def test_subida(self):
        from io import BytesIO
        # Dos puntos separados una celda norte-sur. Cresta a 102,53 m.
        bloque = ("100 " * 101 + "\n") * 50 + ("102.53 " * 101 + "\n") + ("100 " * 101 + "\n") * 51
        with patch.object(i, "urlopen", return_value=BytesIO(bloque.encode())):
            self.assertEqual(i.subida(41, -1, 41.000045, -1, 100)["subida_cm"], 253)
