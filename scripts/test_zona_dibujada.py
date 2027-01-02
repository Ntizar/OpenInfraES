"""Casos geométricos mínimos y aislamiento del contexto de conversación."""

import json
import unittest
from unittest.mock import patch

from scripts import zona_dibujada as zona


class Zona(unittest.TestCase):
    vertices = [[-4, 40], [-2, 40], [-2, 42], [-3, 41], [-4, 42]]

    def test_interior_limite_concavidad_y_cruce_sin_vertices(self):
        bordes = zona.anillo(self.vertices)
        self.assertTrue(zona.dentro([-3, 40.5], bordes))
        self.assertTrue(zona.dentro([-3, 41], bordes))
        self.assertFalse(zona.dentro([-3, 41.5], bordes))
        self.assertTrue(zona.intersecta([[-5, 40.4], [-1, 40.4]], bordes))
        self.assertFalse(zona.intersecta([[-5, 42.1], [-1, 42.1]], bordes))

    def test_rechazar_invalido(self):
        for puntos in (
            [],
            [[-4, 40], [-2, 42], [-2, 40], [-4, 42]],
            [[0, 0]] * 3,
            self.vertices * 30,
        ):
            with self.assertRaises(ValueError):
                zona.anillo(puntos)

    def test_chat_no_incluye_puntos_exteriores(self):
        def datos(capa):
            return [
                (
                    (x, 40.5, x, 40.5),
                    [[[x, 40.5]]],
                    dict(nombre=n, capa=capa, geometria={"coordinates": [x, 40.5]}),
                )
                for x, n in [(-3, "dentro"), (-5, "fuera")]
            ]

        class Modelo:
            CLAVE = True

            def llamar_modelo(self, mensajes, **opciones):
                self.contexto = json.loads(mensajes[-1]["content"])
                return {"choices": [{"message": {"content": "OK"}}]}

        modelo = Modelo()
        with patch.object(zona, "cargar", datos):
            r = zona.preguntar(
                dict(poligono=self.vertices, capa="sanidad-ign", pregunta="¿Cuántos?"),
                modelo,
            )
        self.assertEqual(r["modo"], "chat")
        self.assertEqual(
            modelo.contexto["inventario"]["resultados"],
            [dict(nombre="dentro", capa="sanidad-ign")],
        )
        activas = [dict(nombre="Ortofoto", estado="Imagen", total=None)]
        with patch.object(zona, "cargar", lambda capa: []):
            args = dict(poligono=self.vertices, capa="sanidad-ign", activas=activas)
            self.assertEqual(zona.preguntar(args, modelo)["modo"], "chat")
            self.assertEqual(
                modelo.contexto["inventario"]["capas_activas_del_visor"], activas
            )
            self.assertIn("sin recuento", zona.preguntar(args, None)["texto"])
