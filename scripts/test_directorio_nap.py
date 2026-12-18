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

    def test_sentido_y_horario(self):
        for a,b in (("Valencia", "Onteniente"), ("Onteniente", "Valencia")):
            d = nap.consultar(dict(vista="directas", origen=a, destino=b, q="716", red=932))
            self.assertEqual(d["total"], 1)
            self.assertEqual(d["resultados"][0]["origen"], a)
        d = nap.consultar(dict(vista="directas", origen="Santander", destino="Madrid", red=897))
        self.assertTrue(any(h.get("pasos") for r in d["resultados"] for h in r["horarios_origen"]))

    def test_homonimos(self):
        import chat_openinfra as ci
        from scripts import mcp_openinfra as m
        filas, _ = m.resumen_directas(dict(origen="Sol", destino="Atocha"))
        a = dict(tipo="parada", lat=41.61, lon=2.29)
        b = dict(tipo="parada", lat=40.41, lon=-3.69)
        o,d = m._anclar_paradas(ci,a,b,"Sol","Atocha",filas)
        self.assertLess(ci._dist_km(o["lat"],o["lon"],d["lat"],d["lon"]), 3)
        self.assertEqual(o["red"], d["red"])

    def test_consulta_linea_chat(self):
        import servidor_nan
        d = servidor_nan.consulta_panel_nap("Viaje. Consulta en el NAP la red 897, ruta 1422317000GL026 y sus horarios.")
        self.assertIn("Santander", d["texto"])
        self.assertIn("Laborable", d["texto"])
        self.assertIn("16:10", d["texto"])

    def test_peticion_incompleta(self):
        with self.assertRaises(ValueError):
            nap.consultar(dict(vista="directas", origen="Sol"))
