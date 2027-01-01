"""Contrato compartido y conservación de la última publicación, sin red."""

import os
import tempfile
import unittest
from contextlib import closing
from datetime import date
from unittest.mock import patch

from scripts import consulta_proyectos as indice, actualizar_proyectos as diario


class Proyectos(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        env = patch.dict(os.environ, DATOS=carpeta.name)
        env.start()
        self.addCleanup(env.stop)

    def test_pagina_e_historial(self):
        datos, estado = indice.api("fuente=boe&periodo=todo&buscar=14-S-6050")
        self.assertEqual(estado, 200)
        self.assertEqual(datos["total"], 1)
        self.assertEqual(datos["resultados"][0]["versiones"], 2)
        self.assertEqual(indice.api("inicio=-1")[1], 400)
        pagina, _ = indice.api("periodo=todo&nuts=ES300&limite=2")
        self.assertEqual(pagina["total"], indice.consultar({"nuts": "ES300","periodo":"todo"})["total"])
        self.assertEqual(len(pagina["resultados"]), 2)

    def test_repeticion_orden_y_rollback(self):
        nuevo = dict(
            id="prueba",
            fecha="2026-01-02",
            sector="Agua",
            hito="Actual",
            titulo="Nueva",
        )
        anterior = dict(nuevo, fecha="2026-01-01", titulo="Depuración de ejemplo")
        with closing(indice.conectar()) as db:
            with db:
                indice.guardar(db, "placsp", [nuevo, anterior, nuevo])
            with self.assertRaises(KeyError), db:
                indice.guardar(db, "placsp", [dict(nuevo, fecha="2026-01-03"), {}])
        datos = indice.consultar({"periodo":"todo","buscar": "depuracion de ejemplo", "clave": "prueba"})
        self.assertEqual(datos["resultados"][0]["titulo"], "Nueva")
        historial, _ = indice.api("historial=prueba")
        self.assertEqual(historial["resultados"], [nuevo, anterior])

    def test_zonas_y_palabras(self):
        filtros = dict(periodo="todo", nuts="ES300, ES130,ES300")
        r = indice.consultar(filtros, visor=True)
        self.assertEqual(r["total"], r["mapa"]["ES300"] + r["mapa"]["ES130"])
        self.assertEqual(r["total"], indice.consultar(filtros)["total"])
        for buscar in ("Madrid M-500", "M-500 Madrid"):
            datos = indice.consultar(dict(filtros, buscar=buscar, hito="Resuelta"))
            self.assertTrue(any("M-500" in x["titulo"] for x in datos["resultados"]))

    def test_periodo(self):
        with patch.object(indice, "datetime") as reloj:
            reloj.now.return_value.date.return_value = date(2027, 1, 1)
            self.assertEqual(indice.corte("24"), "2025-01-01")
            self.assertEqual(indice.consultar({"fuente":"boe","buscar":"14-S-6050"})["total"], 0)
            self.assertEqual(indice.consultar({"fuente":"boe","periodo":"60","buscar":"14-S-6050"})["total"], 1)
            self.assertEqual(indice.api("periodo=0")[1], 400)

    def test_reintento_por_canal(self):
        hoy = date(2027, 1, 1)
        with patch.object(
            diario.placsp, "importar", side_effect=[OSError(), None]
        ) as importar:
            with self.assertRaises(OSError):
                diario.actualizar("643", hoy)
            diario.actualizar("643", hoy)
            diario.actualizar("643", hoy)
            self.assertEqual(importar.call_count, 2)
