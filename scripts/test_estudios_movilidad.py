import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class EstudiosMovilidad(unittest.TestCase):
    def test_madrid(self):
        pack = json.loads((ROOT / "historico/movilidad-madrid.json").read_bytes())
        geo = json.loads((ROOT / "datos/crtm-esm24.geojson").read_bytes())
        zonas = pack["zonas"]
        self.assertEqual(set(zonas), {f["properties"]["zt84"] for f in geo["features"]})
        self.assertEqual(len(zonas), 84)
        self.assertEqual(sum(d["n"] for d in zonas.values()), 221653)
        self.assertEqual(sum("p2018" in d and "padron" not in d for d in zonas.values()), 50)
        self.assertEqual({k for k,d in zonas.items() if "padron" in d}, {str(7900+i) for i in range(1,22)})

        for k, d in zonas.items():
            self.assertEqual("p2018" in d, "p2024" in d)
            self.assertTrue(0 < d["viajes"] and 0 <= d["tp"] <= d["viajes"])
            self.assertTrue(set(d["destinos"]) <= set(zonas) - {k})
            self.assertLessEqual(sum(d["destinos"].values()) + d["internos"],
                                 d["viajes"] + len(d["destinos"]) + 1)
            self.assertNotIn("estaciones", d)

"""Verifica en validar.yml los paquetes publicados sin red, pandas ni regeneración."""
import importlib.util
import tempfile
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1] / "historico" / "evaluacion"
spec = importlib.util.spec_from_file_location("paquetes_movilidad", BASE / "paquetes.py")
paquetes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paquetes)


class Estudios(unittest.TestCase):
    def test_fuentes_y_plantillas(self):
        for nombre in paquetes.MARCAS:
            with self.subTest(nombre=nombre):
                html = (BASE / (nombre + ".html")).read_text(encoding="utf-8")
                paquetes.verificar(nombre, html)
                self.assertIn('src="../estudios.js"', html)
                with self.assertRaises(ValueError):
                    paquetes.verificar(nombre, html + "alterado")

    def test_rechazar_incompletos_antes_de_escribir(self):
        with patch.object(paquetes, "escribir") as guardar:
            for nombre in paquetes.MARCAS:
                with self.assertRaises(ValueError):
                    paquetes.publicar(nombre, [])
            guardar.assert_not_called()

    def test_conservar_ultimo_valido(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'publicado.html'
            paquetes.escribir(out, b'valido')
            with patch.object(Path, 'replace', side_effect=OSError):
                with self.assertRaises(OSError):
                    paquetes.escribir(out, b'fallo')
            self.assertEqual(out.read_bytes(), b'valido')
            self.assertEqual(list(out.parent.iterdir()), [out])
