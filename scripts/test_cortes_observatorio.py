import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import canal_datos as canal
from scripts import cortes_observatorio as obs


def csv(tabla):
    filas = ["Nivel;Ciudad;Viajeros y tasas;Periodo;Total"]
    for t, etiqueta in obs.archivo()[2]:
        if t == tabla:
            nombre = etiqueta.replace(" · ", ";", 1) if t == "49361" else etiqueta + ";"
            for mes in ("2025M10", "2026M10"):
                filas.append(f"{nombre};Viajeros transportados;{mes};1.321")
    return "\n".join(filas).encode()


class Cortes(unittest.TestCase):
    def test_refresco(self):
        d = obs.publicar(None, csv)
        self.assertEqual(len(d["filas"]), 53)
        self.assertEqual(d["filas"][0][2], 1321000)
        self.assertIs(obs.publicar(d, lambda _: self.fail("Descarga duplicada")), d)
        d["comprobado"] -= 90000
        self.assertIs(obs.publicar(d, lambda t: b"" if t == "49360" else csv(t)), d)
        self.assertIs(obs.publicar(d, lambda t: csv(t).replace(b"1.321", b"..")), d)
        d["filas"].pop()
        self.assertRaises(ValueError, obs.validar, d)

    def test_canal(self):
        with tempfile.TemporaryDirectory() as carpeta, patch.object(canal, "_actual", None), \
                patch.object(canal, "_estado", {"revision": None}):
            root = Path(carpeta)
            archivo = root / "test.zip"
            canal.empaquetar(archivo, base=canal.BASE, observatorio=(obs.archivo()[0], obs.publicar(None, csv)))
            canal.activar(archivo.read_bytes(), root)
            estado = json.loads(canal.ruta("observatorio/estado.json").read_bytes())
            self.assertTrue(estado["coincide"])
            self.assertEqual(estado, canal.estado()["observatorio"])
            for nombre in obs.paquetes.MARCAS:
                obs.paquetes.validar(nombre, canal.ruta(f"observatorio/{nombre}.json").read_bytes())
            self.assertEqual(estado["ine"]["mes"], "2026M10")
            self.assertFalse(obs.activar({})[0]["coincide"])
