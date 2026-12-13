"""Prueba de dos revisiones, peticiones simultáneas, reinicio y paquete defectuoso."""
import io
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile

import canal_datos as canal
import chat_openinfra
from scripts import mcp_openinfra as mcp


class Canal(unittest.TestCase):
    def test_publicacion(self):
        with tempfile.TemporaryDirectory() as carpeta, patch.object(canal, "_actual", None), \
                patch.object(canal, "_estado", {"revision": None}):
            root = Path(carpeta)
            origen = root / "origen"
            for nombre in canal.ARCHIVOS:
                p = origen / nombre
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes((canal.BASE / nombre).read_bytes())
            zip_path = root / "test.zip"
            def version(valor):
                p = origen / "ree_vivo.json"
                d = json.loads(p.read_bytes())
                d["estado"]["demanda"] = valor
                p.write_text(json.dumps(d), encoding="utf-8")
                canal.empaquetar(zip_path, origen, int(time.time()) - 3 + valor)
                return zip_path.read_bytes()
            uno, dos = version(1), version(2)
            self.assertTrue(canal.activar(uno, root))
            token = canal.fijar()
            try:
                self.assertTrue(canal.activar(dos, root))
                self.assertEqual(mcp.t_energia_estado({})["structuredData"]["demandaMW"], 1)
                self.assertEqual(chat_openinfra._carga("ree_vivo.json")["estado"]["demanda"], 1)
            finally:
                canal.liberar(token)
            self.assertEqual(mcp.t_energia_estado({})["structuredData"]["demandaMW"], 2)
            self.assertEqual(chat_openinfra._carga("ree_vivo.json")["estado"]["demanda"], 2)
            self.assertFalse(canal.activar(uno, root))
            with self.assertRaises(zipfile.BadZipFile):
                canal.activar(dos[:120], root)
            b = io.BytesIO(dos)
            with zipfile.ZipFile(b, "a") as z:
                z.writestr("../fuera", "x")
            with self.assertRaises(ValueError):
                canal.activar(b.getvalue(), root)
            self.assertEqual((root / "vivo.zip").read_bytes(), dos)
            with patch.object(canal, "_actual", None), patch.object(canal, "_estado", {"revision":None}):
                canal.activar((root / "vivo.zip").read_bytes(), root, False)
                self.assertEqual(mcp.t_energia_estado({})["structuredData"]["demandaMW"], 2)
