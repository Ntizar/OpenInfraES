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

    def test_descubrimiento_y_reparto_sin_seleccion(self):
        def datos(capa):
            cantidad = {"puentes-rce": 30, "edar": 1}.get(capa, 0)
            return [
                ((-3, 40.5, -3, 40.5), None, (("nombre", str(i)),))
                for i in range(cantidad)
            ] + [((-5, 40, -5, 40), None, (("nombre", "fuera"),))]

        with patch.object(zona, "cargar", datos):
            resultado = zona.consultar(dict(poligono=self.vertices), detalle=True)
            self.assertEqual(resultado["total"], 31)
            self.assertEqual(resultado["recuento"]["edar"], 1)
            self.assertEqual(resultado["resultados"][1]["capa"], "edar")
            self.assertEqual(len(resultado["resultados"]), 25)
            solo = zona.consultar(dict(poligono=self.vertices, capa="edar"))
            self.assertEqual(solo["total"], 1)
            self.assertNotIn("geometria", solo["resultados"][0])

    def test_pregunta_cobertura_no_delega_la_suma(self):
        def datos(capa):
            if capa in {"edar", "puentes-rce"}:
                return [((-3, 40.5, -3, 40.5), None, (("nombre", "uno"),))]
            return []

        with patch.object(zona, "cargar", datos):
            args = dict(poligono=self.vertices, pregunta="¿Qué capas tienen datos aquí?")
            r = zona.preguntar(args, object())
            self.assertEqual(r["modo"], "cobertura")
            self.assertIn(f"2 de {len(zona.CAPAS)} capas", r["texto"])
            self.assertIn("Depuradoras EDAR · 1", r["texto"])
