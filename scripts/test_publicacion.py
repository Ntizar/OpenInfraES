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

    def test_ine(self):
        from scripts import ine_indicadores as ine
        from http.client import RemoteDisconnected
        datos = [{"Nombre": "Canarias. General. Variación anual", "COD": "IPC1"},
                 {"Nombre": "Canarias. General. Variación mensual", "COD": "IPC2"}]
        with patch("urllib.request.urlopen", side_effect=[
                RemoteDisconnected(), io.BytesIO(b'{"error":"temporal"}'),
                io.BytesIO(json.dumps(datos).encode())]), patch("time.sleep"):
            self.assertEqual(ine.resuelve_familia(ine.FAMILIAS[-1]), {"Canarias": "IPC1"})
        with tempfile.TemporaryDirectory() as tmp, patch.object(ine, "DATOS", tmp), \
                patch.object(ine, "SALIDA", str(Path(tmp)/"series.json")), \
                patch.object(ine, "RECIBO", str(Path(tmp)/"recibo.json")), patch("sys.argv", ["ine"]):
            anterior = json.dumps({"indicadores": {}, "territorial": {"ipc-ccaa": {"territorios": {"Canarias": {}}}}})
            Path(ine.SALIDA).write_text(anterior)
            with patch.object(ine, "construye", return_value=(
                    {"indicadores": {}, "territorial": {}}, {"errores": [], "n_errores": 0})):
                self.assertEqual(ine.main(), 0)
                self.assertEqual(Path(ine.SALIDA).read_text(), anterior)
                self.assertFalse(Path(ine.RECIBO).exists())

    def test_restaurar_ine(self):
        import canal_datos as canal
        with tempfile.TemporaryDirectory() as tmp, patch.object(canal, "BASE", Path(tmp)):
            base = Path(tmp)
            (base/"ine").mkdir()
            (base/"vivo.zip").touch()
            datos, recibo = "ine/indicadores.json", "ine/_recibo_indicadores.json"
            (base/recibo).write_text('{"estado":"ok","n_errores":0}')
            (base/datos).write_bytes(b"completo")
            paquete = {recibo: b'{"estado":"parcial"}', datos: b"parcial", "otro": b"nuevo"}
            with patch.object(canal, "leer", return_value=({}, paquete)):
                canal.restaurar(base/"vivo.zip")
            self.assertEqual((base/datos).read_bytes(), b"completo")
            self.assertEqual(json.loads((base/recibo).read_bytes())["estado"], "ok")
            self.assertEqual((base/"otro").read_bytes(), b"nuevo")
