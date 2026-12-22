import json
import unittest
from unittest.mock import patch, MagicMock

from scripts import geo_federada as geo, chat_web, mcp_openinfra as mcp


class Geo(unittest.TestCase):
    def setUp(self):
        geo.CACHE.clear()
        self.addCleanup(geo.CACHE.clear)

    def test_sin_red(self):
        with patch.object(geo, "leer", side_effect=AssertionError):
            r = geo.consultar({"buscar": "SIGPAC", "limite": 2})
            self.assertEqual((r["total"], r["siguiente"]), (5, 2))
            self.assertIn("es.geo.federada", chat_web.nombres_para("pendiente de mi finca"))
            for extra in [dict(lon=200), dict(lat=float("nan")), dict(offset=-1), dict(limite=25),
                          dict(capas=["https://example.org"]), dict(url="otra"), dict(radio_m=501)]:
                with self.assertRaises(ValueError):
                    geo.consultar(dict({"capas": ["mdt"], "lat": 38, "lon": -1}, **extra))

    def test_huecos(self):
        exterior = [[0, 0], [3, 0], [3, 3], [0, 3], [0, 0]]
        interior = [[1, 1], [2, 1], [2, 2], [1, 2], [1, 1]]
        g = dict(type="MultiPolygon", coordinates=[[exterior, interior]])
        self.assertTrue(geo.contiene(g, .5, .5))
        self.assertFalse(geo.contiene(g, 1.5, 1.5))

    def test_capabilities(self):
        xml = b'<WMS_Capabilities xmlns="urn:ogc"><Layer><Name>g</Name><Title>Roca</Title></Layer></WMS_Capabilities>'
        with patch.object(geo, "leer", return_value=(xml, "hoy")):
            d = geo.consultar(dict(capas=["magna-50"], descubrir=True, buscar="roca"))
            self.assertEqual(d["fuentes"][0]["capas"], [("g", "Roca")])

    def test_parcial_y_mapa(self):
        def descargar(url):
            if "sigpac" not in url:
                raise TimeoutError()
            d = dict(features=[dict(properties={"parcela": 123})], numberMatched=4)
            return json.dumps(d).encode(), "hoy"
        with patch.object(geo, "leer", side_effect=descargar):
            r = mcp.t_geo_federada(dict(capas=["sigpac-recintos", "mdt"], lat=38, lon=-1,
                                         dibujar=True, limite=1, offset=1))
        d = r["structuredData"]
        self.assertTrue(d["parcial"])
        self.assertEqual(d["fuentes"][0]["siguiente"], 2)
        self.assertIn("offset=1", d["fuentes"][0]["descarga"])
        self.assertEqual([x.get("id") for x in d["acciones"]], [None, "sigpac-recintos"])
        self.assertIn('"parcela": 123', chat_web.texto_para_el_modelo(r))

    def test_mdt(self):
        z = geo.terreno(b"10 11 12 13 14\n" * 5, 40)
        self.assertEqual(z["elevacion_m"], 12)
        self.assertAlmostEqual(z["pendiente_local_estimada_pct"], 23.5, places=1)
        with self.assertRaises(ValueError):
            geo.terreno(b"-9999 1 1 1 1\n" * 5, 40)

    def test_wfs(self):
        raw = b'<FeatureCollection numberMatched="1"><CadastralParcel><nationalCadastralReference>ABC</nationalCadastralReference></CadastralParcel></FeatureCollection>'
        with patch.object(geo, "leer", return_value=(raw, "hoy")):
            f = geo.consultar(dict(capas=["catastro-parcelas"], lat=38, lon=-1))["fuentes"][0]
            self.assertEqual(f["resultados"][0]["nationalCadastralReference"], "ABC")

    def test_caducidad(self):
        opener = MagicMock()
        opener.open.return_value.__enter__.return_value.read.return_value = b"{}"
        with patch.object(geo, "build_opener", return_value=opener), \
                patch.object(geo.time, "monotonic", side_effect=[0, 1, 902, 902]):
            for _ in range(3):
                geo.leer(geo.IGN)
            self.assertEqual(opener.open.call_count, 2)

    def test_aemet_antiguo(self):
        with patch.object(mcp, "cargar_json", return_value={"descargado": "2000-01-01T00:00:00Z"}):
            d = geo.consultar(dict(capas=["aemet-zonas"], lat=38, lon=-1))
            self.assertTrue(d["parcial"])
            self.assertNotIn("resultados", d["fuentes"][0])

    def test_perfil_norte_sur(self):
        raw = b"\n".join((" ".join([str(z)] * 5)).encode() for z in range(9))
        with patch.object(geo, "leer", return_value=(raw, "hoy")):
            d = geo.consultar(dict(capas=["mdt"], lat=38, lon=-1, fin=[37.9998, -1]))
            puntos = d["fuentes"][0]["perfil_distancia_cota_m"]
            self.assertEqual(puntos[0], [0, 2])
            self.assertEqual(puntos[-1], [22.3, 6])

    def test_miteco_sin_geometria(self):
        raw = b"Results for FeatureType 'agua':\n----------\nrio = Segura\n----------\n"
        with patch.object(geo, "leer", return_value=(raw, "hoy")):
            d = geo.consultar(dict(capas=["inundacion-t100"], lat=38, lon=-1))
            self.assertEqual(d["fuentes"][0]["resultados"], [{"rio": "Segura"}])
