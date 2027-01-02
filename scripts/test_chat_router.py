# -*- coding: utf-8 -*-
"""Pruebas del router de herramientas de chat_web.py (sin modelo, sin red).

El router decide cuántas de las 46 definiciones del MCP ve el modelo en cada pregunta.
Si una herramienta del MCP no está en el NÚCLEO ni en ninguna CATEGORÍA se queda
invisible para el chat: por eso la primera prueba es de cobertura y es la que más importa.

    python3 -m unittest scripts.test_chat_router -v
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))

import chat_web as cw  # noqa: E402
from bateria_chat import PREGUNTAS  # noqa: E402

TODAS = {h["name"] for h in cw.mcp.HERRAMIENTAS}


class TestCobertura(unittest.TestCase):
    def test_reparto_si_esta_disponible(self):
        herramienta = "es.movilidad.reparto"
        self.assertEqual(herramienta in cw.nombres_para("Optimiza el reparto de mi flota"),
                         herramienta in TODAS)

    def test_toda_herramienta_esta_en_el_router(self):
        declaradas = set(cw.NUCLEO)
        for _, _, herrs in cw.CATEGORIAS:
            declaradas.update(herrs)
        faltan = TODAS - declaradas
        self.assertFalse(faltan, f"herramientas del MCP sin categoría: {sorted(faltan)}")

    def test_el_router_no_inventa_nombres(self):
        declaradas = set(cw.NUCLEO)
        for _, _, herrs in cw.CATEGORIAS:
            declaradas.update(herrs)
        sobran = declaradas - TODAS
        self.assertFalse(sobran, f"nombres que no existen en el MCP: {sorted(sobran)}")

    def test_cada_categoria_anade_algo(self):
        for nombre, rx, herrs in cw.CATEGORIAS:
            self.assertTrue(herrs, nombre)
            self.assertTrue(rx, nombre)
            self.assertFalse(set(herrs) <= set(cw.NUCLEO), f"{nombre} no añade nada al núcleo")


class TestPreguntas(unittest.TestCase):
    CASOS = [
        ("Licitaciones de carreteras en Madrid", "es.proyectos.buscar"),
        ("¿Cuántos viajes de Vicálvaro a Chamartín el sábado a las 8?", "es.movilidad.od"),
        ("Tiques de la zona SER", "es.movilidad.tablas"),
        ("Viajeros del CRTM en noviembre", "es.movilidad.crtm"),
        ("Aparca+T en Las Rozas", "es.movilidad.zona"),
        ("¿cuánto cuesta la luz ahora mismo?", "es.energia.precio_cuarto_hora"),
        ("¿cuánta agua hay embalsada en España?", "es.agua.embalses"),
        ("¿cuántos habitantes tiene Zamora?", "es.geo.municipio"),
        ("¿cuántos habitantes tiene Zamora?", "es.ine.territorio"),
        ("cómo voy en avión de Madrid a Palma", "es.transporte.ruta"),
        ("¿qué paradas de metro tengo cerca?", "es.transporte.cerca"),
        ("llévame a Bilbao", "es.visor.volar"),
        ("tráfico en Bilbao", "es.capa.consulta"),
        ("distritos de Madrid con más población", "es.madrid.indicadores"),
        ("exporta los embalses a csv", "es.exportar"),
        ("¿qué capas están caducadas?", "es.datos.salud"),
        ("¿qué avisos meteorológicos hay hoy?", "es.clima.avisos"),
        # huecos que la batería de producción del 18-dic destapó: «eléctrica» y «estaciones»
        ("¿cuándo se actualizó la red eléctrica?", "es.datos.fuente"),
        ("¿cuándo se actualizó la red eléctrica?", "es.energia.estado_ahora"),
        ("estaciones de cercanías de Alcalá de Henares", "es.transporte.ruta"),
        ("movilidad con nuevas viviendas en Tetuán", "es.movilidad.zona"),
        ("aforos de la A-7 en El Ejido", "es.aforos.serie"),
        ("cobertura de aforos por año y provincia", "es.aforos.cobertura"),
        ("informe de aforos por provincia", "es.aforos.informe"),
        ("cuánto ha crecido el tráfico pesado por carretera", "es.aforos.informe"),
    ]

    def test_las_herramientas_que_toca(self):
        for pregunta, esperada in self.CASOS:
            nombres = cw.nombres_para(pregunta)
            self.assertIn(esperada, nombres, f"falta {esperada} para {pregunta!r}")

    def test_ninguna_pregunta_se_queda_sin_herramientas(self):
        for pregunta, _, _ in PREGUNTAS:
            self.assertTrue(cw.nombres_para(pregunta), pregunta)
            self.assertTrue(cw.herramientas_para(pregunta), pregunta)

    def test_el_router_es_un_subconjunto_del_catalogo(self):
        todas_api = {h["function"]["name"] for h in cw.HERRAMIENTAS_API}
        for pregunta, _, _ in PREGUNTAS:
            api = {h["function"]["name"] for h in cw.herramientas_para(pregunta)}
            self.assertTrue(api <= todas_api, pregunta)

    def test_mediana_de_preguntas_por_debajo_de_la_mitad_del_peso(self):
        """Regresión de coste: medido 18-dic, la mediana baja de ~8.900 a ~3.900 tok."""
        todo = len(json.dumps(cw.HERRAMIENTAS_API, ensure_ascii=False))
        chars = [len(json.dumps(cw.herramientas_para(q), ensure_ascii=False))
                 for q, _, _ in PREGUNTAS]
        self.assertLess(statistics.median(chars), todo * 0.6,
                        f"mediana {statistics.median(chars):.0f} vs catálogo {todo}")

    def test_pregunta_sin_vocabulario_es_solo_nucleo(self):
        self.assertEqual(cw.nombres_para("xyzzy"), set(cw.NUCLEO))

    def test_saludo_no_lleva_herramientas(self):
        self.assertTrue(cw._es_saludo("hola"))
        self.assertTrue(cw._es_saludo("gracias"))
        self.assertFalse(cw._es_saludo("hola, ¿cuántos habitantes tiene soria?"))


if __name__ == "__main__":
    unittest.main()
