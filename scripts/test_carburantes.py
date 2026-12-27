import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import carburantes as c


class Precios(unittest.TestCase):
    def test_respaldo_y_cobertura(self):
        with tempfile.TemporaryDirectory() as carpeta:
            destino = Path(carpeta) / "carburantes.geojson"
            destino.write_text("anterior")
            rec = destino.with_name("carburantes_recibo.json")
            rec.write_text(json.dumps(dict(features=1, n_gasoleo_a=1, n_gasolina95=1,
                                           fecha_dato="02/12/2026 7:20:30")))
            fila = {"Longitud (WGS84)": "-3,121", "Latitud": 40.2,
                    "Precio Gasolina 95 E5": 1.599, "Precio Gasoleo A": "1,699"}
            with patch.object(c, "DEST", str(destino)), patch.object(c, "descargar", return_value=(None,"503")), \
                    patch.object(c, "excel", return_value={"Fecha":"21/12/2026 15:00","ListaEESSPrecio":[]}) as x:
                self.assertEqual(c.main(), 0)
                self.assertEqual(destino.read_text(), "anterior")
                self.assertEqual(json.loads(rec.read_bytes())["estado"], "heredado")
                x.return_value["ListaEESSPrecio"] = [fila]
                self.assertEqual(c.main(), 0)
                info = json.loads(rec.read_bytes())
                self.assertEqual(info["gasolina95_mediana"], 1.599)
                self.assertEqual(info["gasoleo_a_mediana"], 1.699)
                self.assertEqual(info["url"], c.EXCEL)
                self.assertNotIn("estado", info)
                self.assertTrue(c.publicar({"Fecha":"01/12/2026 12:00", "ListaEESSPrecio":[fila]}, c.URL))
                self.assertEqual(info, json.loads(rec.read_bytes()))
