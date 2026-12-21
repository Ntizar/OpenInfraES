"""Contratos del publicador. S3 simulado aquí; no acredita despliegue R2."""
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import publicar_r2 as r2


class S3Simulado:
    def __init__(self):
        self.objetos = {}
        self.corromper = False

    def put_object(self, **args):
        body = args.pop("Body")
        self.objetos[args["Key"]] = (body.read() if hasattr(body, "read") else body, args)

    def get_object(self, **args):
        contenido, meta = self.objetos[args["Key"]]
        return {**meta, "Body": io.BytesIO(b"roto" if self.corromper else contenido)}


class PublicacionR2(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        (self.raiz / "datos").mkdir()
        self.dato = self.raiz / "datos/a.geojson"
        self.dato.write_text('{"type":"FeatureCollection","features":[]}')
        self.catalogo = {"a": {"licencia": {"estado": "si", "nombre": "CC BY 4.0", "url_terminos": "https://example.org/licencia"}}}
        self.capas = [{"id": "a", "fichero": "datos/a.geojson"}]
        subprocess.run(["git", "init", "-q", str(self.raiz)], check=True)
        self.guardar()
        self.s3 = S3Simulado()

    def guardar(self):
        (self.raiz / "datos/catalogo.json").write_text(json.dumps({"capas": self.catalogo}))
        (self.raiz / "datos/capas.json").write_text(json.dumps({"capas": self.capas}))
        subprocess.run(["git", "add", "datos"], cwd=self.raiz, check=True)

    def test_manifiesto_determinista_y_fecha_desconocida(self):
        m = r2.preparar(self.raiz)
        self.assertEqual(m, r2.preparar(self.raiz))
        self.assertIsNone(m["archivos"][0]["capas"][0]["fecha_dato"])
        self.assertEqual(m["total_bytes"], self.dato.stat().st_size)

    def test_archivo_compartido_licencia_restrictiva(self):
        for estado in ["no", "pendiente"]:
            with self.subTest(estado=estado):
                self.catalogo["b"] = {"licencia": {"estado": estado}}
                self.capas = [{"id": cid, "fichero": "datos/a.geojson"} for cid in ["a", "b"]]
                self.guardar()
                with self.assertRaisesRegex(ValueError, "No hay datos"):
                    r2.preparar(self.raiz)

    def test_desconocido_no_sale(self):
        self.catalogo = {}
        self.guardar()
        with self.assertRaisesRegex(ValueError, "No hay datos"):
            r2.preparar(self.raiz)

    def test_no_publica_secretos_ni_caches(self):
        (self.raiz / "datos/nan.key").write_text("secreto de prueba")
        (self.raiz / "datos/cache.json").write_text("{}")
        self.guardar()
        self.assertEqual([a["ruta"] for a in r2.preparar(self.raiz)["archivos"]], ["datos/a.geojson"])

    def test_json_roto_no_se_firma(self):
        self.dato.write_text('{"type":')
        with self.assertRaises(json.JSONDecodeError):
            r2.preparar(self.raiz)

    def test_traversal_y_symlink(self):
        for nombre in ["datos/../secret", "/datos/a", "datos\\a"]:
            with self.assertRaises(ValueError):
                r2.segura(self.raiz, nombre)
        (self.raiz / "datos/link.json").symlink_to(self.dato)
        with self.assertRaises(ValueError):
            r2.segura(self.raiz, "datos/link.json")

    def test_modificado_tras_manifiesto_no_sube(self):
        m = r2.preparar(self.raiz)
        self.dato.write_text("{}")
        with self.assertRaisesRegex(ValueError, "Integridad"):
            r2.publicar(self.s3, "prueba", m, self.raiz)
        self.assertEqual(self.s3.objetos, {})

    def test_remoto_roto_no_activa(self):
        m = r2.preparar(self.raiz)
        self.s3.corromper = True
        with self.assertRaisesRegex(ValueError, "Integridad"):
            r2.publicar(self.s3, "prueba", m, self.raiz)
        self.assertNotIn("latest/manifest.json", self.s3.objetos)

    def test_publicar_y_activar_separados(self):
        m = r2.preparar(self.raiz)
        key = r2.publicar(self.s3, "prueba", m, self.raiz)
        self.assertEqual(self.s3.objetos[key][0], r2.serializar(m))
        self.assertNotIn("latest/manifest.json", self.s3.objetos)
        r2.activar(self.s3, "prueba", m)
        p = json.loads(self.s3.objetos["latest/manifest.json"][0])
        self.assertEqual(p["revision"], m["revision"])
        self.assertEqual(p["manifest"], key)

    def test_r2_dev_y_http_no_son_produccion(self):
        for url in ["https://pub-test.r2.dev", "http://datos.example.org", "https://user:pass@datos.example.org"]:
            with self.assertRaisesRegex(ValueError, "dominio"):
                r2.comprobar_cdn(url, {})


if __name__ == "__main__":
    unittest.main()
