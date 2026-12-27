"""Ejecutar desde raíz con python -m scripts.test_movilidad_zona."""
import json
import unittest
from scripts.mcp_openinfra import RAIZ, t_movilidad_zona


def test_movilidad_zona():
    zonas = json.loads((RAIZ / "historico/movilidad-madrid.json").read_text(encoding="utf8"))["zonas"]
    assert len(zonas) == 84
    for zona, d in zonas.items():
        r = t_movilidad_zona(dict(zona=zona, viviendas=1000, ocupacion=2.6, tasa=2.7))
        assert not r["isError"]
        datos = r["structuredData"]
        assert datos["escenario"]["viajes_dia"] == 7020
        assert sum(d["modos"].values()) <= d["tp"] + 3
        if zona.startswith("79"):
            assert set(datos["padron_distrito"]) == set(map(str,range(2018,2027)))
            assert datos["ine_municipal"] is None
            for year,n in d["padron"].items():
                assert sum(b["serie"][year] for b in datos["barrios"].values()) == n
            assert sum(datos["hogares_2025"]["por_tamano"]) == datos["hogares_2025"]["total"]
        if zona == "7919":
            assert datos["barrios"]["194"]["serie"]["2026"] == 24945
            assert datos["hogares_2025"]["media"] == 2.7
            assert datos["destinos_conductor_2018"]["7920"] == 2049
        if zona == "7906":
            assert d["padron"]["2026"] == 167776 and d["modos"]["Metro"] == 84956
            assert datos["escenario"]["tp_dia"] == 2885
            assert "imd_via_codigo_pk_serie" not in datos
    for args in [dict(zona="0"),dict(zona="7906",viviendas=1),
                 dict(zona="7906",viviendas=-1,ocupacion=2,tasa=3)]:
        assert t_movilidad_zona(args)["isError"]


class TestZonas(unittest.TestCase):
    def test_serie_y_escenario(self):
        test_movilidad_zona()


if __name__ == "__main__":
    test_movilidad_zona()
