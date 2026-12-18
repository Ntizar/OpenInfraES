import unittest
from unittest.mock import patch
from scripts import directorio_nap as nap


class Directorio(unittest.TestCase):
    def test_api(self):
        catalogo = {"conjuntosDatoDto": [{"nombre": "Interurbano", "conjuntoDatoId": 2,
                    "regiones": [{"nombre": "Ávila"}], "operadores": [{"nombre": "Bus"}],
                    "ficherosDto": [{"tipoFicheroNombre": "GTFS RT", "metadatos": "secreto"}]}]}
        d = nap.construye(catalogo, [{"nombre": "Autobús", "conjuntosDatos": [{"conjuntoDatoId": 2}]},
                                     {"nombre": "Sin red"}])
        self.assertNotIn("secreto", str(d))
        with patch.object(nap, "leer", return_value=d):
            self.assertEqual(nap.consultar(dict(q="avila autobus", formato="GTFS RT"))["total"], 1)
            self.assertEqual(nap.consultar(dict(vista="empresas"))["total"], 3)
            self.assertEqual(nap.consultar(dict(vista="empresas", limit=1))["siguiente"], 1)
            self.assertEqual(nap.consultar(dict(formato="SIRI"))["total"], 0)

    def test_errores(self):
        for args in (dict(offset=-1), dict(limit=51), dict(q=[]), dict(vista="otra")):
            with self.assertRaises(ValueError):
                nap.consultar(args)
        with self.assertRaises(ValueError):
            nap.construye({"conjuntosDatoDto": []}, [{"nombre": "Una"}])

    def test_base(self):
        with patch.object(nap, "CACHE", nap.DATOS / "no-existe"):
            d = nap.consultar(dict(q="Cercanias renfe"))
            self.assertIsNone(d["consulta"])
            self.assertIn("horarios", d["resultados"][0]["indices"])

    def test_alsa(self):
        args = dict(vista="lineas", red=932)
        d = nap.consultar(dict(args, q="716 Valencia Onteniente", limit=1))
        self.assertGreaterEqual(d["total"], 2)
        self.assertEqual(d["siguiente"], 1)
        primera = d["resultados"][0]
        self.assertNotIn("secuencia", primera)
        detalle = nap.consultar(dict(args, ruta=primera["ruta"]))["resultados"][0]
        self.assertEqual(len(detalle["secuencia"]), primera["paradas"])
        with self.assertRaises(ValueError):
            nap.consultar(dict(args, red="../932"))
