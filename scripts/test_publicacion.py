import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from scripts import validar, horarios_frecuencia as metro


class Publicacion(unittest.TestCase):
    def test_fichas(self):
        html = (Path(validar.RAIZ) / "index.html").read_text(encoding="utf-8")
        with patch.object(validar, "errores", []) as errores:
            self.assertTrue(validar.valores_visor(html))
            self.assertFalse(errores)
            self.assertFalse(validar.valores_visor(""))
            self.assertTrue(errores)

    def test_metro(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(metro, "CACHE", Path(tmp)/"m.zip"), \
                patch.object(metro, "SALIDA", Path(tmp)/"m.json"), \
                patch("urllib.request.urlopen") as abrir, patch("sys.argv", ["metro"]):
            abrir.side_effect = OSError("403 simulado")
            with self.assertRaises(SystemExit):
                metro.main()
            anterior = json.dumps({"paradas": {"SOL": {}}, "_meta": {"franjas": 1, "generado": "ayer"}})
            metro.SALIDA.write_text(anterior)
            self.assertEqual(metro.main(), 0)
            self.assertEqual(metro.SALIDA.read_text(), anterior)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                for nombre in ("stops", "routes", "calendar", "trips", "stop_times", "frequencies"):
                    z.writestr(nombre+".txt", "test")
            buf.seek(0)
            abrir.side_effect = [io.BytesIO(b"<html>error</html>"), io.BytesIO(buf.getvalue())]
            self.assertEqual(metro.descarga().read_bytes(), buf.getvalue())
