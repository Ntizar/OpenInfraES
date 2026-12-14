import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from scripts.publicar_geojson import publicar
from scripts import huellas

class Publicacion(unittest.TestCase):
    def test_huella_inmediata_y_corrupcion_detectada(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos = Path(tmp)/"datos"
            datos.mkdir()
            ruta, rec = datos/"aire.geojson", datos/"aire_recibo.json"
            meta = dict(features=0, url="https://example.org", licencia="CC BY", descargado="2026-01-01")
            publicar(ruta, rec, [], meta)
            r = json.loads(rec.read_bytes())
            self.assertEqual(r["sha256"], hashlib.sha256(ruta.read_bytes()).hexdigest())
            self.assertEqual(r["bytes"], ruta.stat().st_size)
            cfg = dict(huellas.DEFECTOS)
            self.assertFalse(huellas.revisar(tmp,[str(ruta)],cfg,{},True,45)["errores"])
            ruta.write_text('{"type":"FeatureCollection","features":[{}]}')
            self.assertTrue(huellas.revisar(tmp,[str(ruta)],cfg,{},True,45)["errores"])
    def test_recuento_incorrecto_no_sobrescribe(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta, rec = Path(tmp)/"x.geojson", Path(tmp)/"x_recibo.json"
            ruta.write_text("anterior")
            with self.assertRaises(ValueError):
                publicar(ruta, rec, [], {"features":1})
            self.assertEqual(ruta.read_text(),"anterior")
