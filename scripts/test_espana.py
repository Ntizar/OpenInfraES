"""¿Cómo va España? federado: contratos sin red. Ejecutar con python -m unittest scripts.test_espana."""
import json
import unittest
from unittest.mock import patch

from scripts import comovaespana as c
from scripts import mcp_openinfra as m


def rpc(nombre, **args):
    return m.manejar({"jsonrpc": "2.0", "id": 7, "method": "tools/call",
                      "params": {"name": nombre, "arguments": args}})["result"]


def texto(r):
    return r["content"][0]["text"]


FALSAS = [
    {"name": "consultar_indicador", "title": "Serie y último dato",
     "description": "Da un indicador para el conjunto de España: último dato, serie y fuente.",
     "inputSchema": {"type": "object", "required": ["indicador"],
                     "properties": {"indicador": {"type": "string",
                                                  "description": "Identificador o nombre del indicador"},
                                    "max_puntos": {"type": "integer",
                                                   "description": "Puntos de la serie"}}}},
    {"name": "buscar_leyes", "title": "Buscar leyes",
     "description": "Busca leyes y normas en el BOE.",
     "inputSchema": {"type": "object", "required": ["consulta"],
                     "properties": {"consulta": {"type": "string", "description": "Texto a buscar"}}}},
    {"name": "encuestas_electorales", "title": "Encuestas y CIS",
     "description": "Encuestas electorales publicadas.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "parametros_oficiales", "title": "Parámetros oficiales",
     "description": "SMI, IPREM, tipos y cuantías oficiales vigentes.",
     "inputSchema": {"type": "object", "properties": {"parametro": {"type": "string"}}}},
]

RESPUESTA_INDICADOR = {
    "indicador": {"id": "tasa-paro", "nombre": "Tasa de paro", "unidad": "%"},
    "ultimo_dato": {"periodo": "2026-Q3", "valor": 10.18, "texto": "10,18 %"},
    "fuente": {"nombre": "INE, Encuesta de Población Activa",
               "url": "https://www.ine.es/jaxiT3/Tabla.htm?t=65334"},
    "enlace": "https://comovaespana.es/indicador/tasa-paro/",
    "como_citar": "Tasa de paro: 10,18 %. Fuente: INE, vía ¿Cómo va España?",
    "licencia": "CC BY 4.0: se puede usar citando la fuente original y a ¿Cómo va España?.",
}


class Cliente(unittest.TestCase):
    def test_cuerpo_sse(self):
        crudo = b'event: message\ndata: {"jsonrpc":"2.0","id":1,"result":{"ok":true}}\n\n'
        self.assertEqual(c._cuerpo_json("text/event-stream", crudo)["result"], {"ok": True})

    def test_cuerpo_json(self):
        self.assertEqual(c._cuerpo_json("application/json", b'{"result":{"x":1}}')["result"], {"x": 1})

    def test_cuerpo_vacio_o_roto(self):
        with self.assertRaises(c.Fallo):
            c._cuerpo_json("application/json", b"")
        with self.assertRaises(c.Fallo):
            c._cuerpo_json("application/json", b"<html>error</html>")

    def test_buscar_por_nombre(self):
        resultado = c.buscar("consultar indicador", 3, FALSAS)
        self.assertEqual(resultado[0]["name"], "consultar_indicador")

    def test_pistas_de_la_calle(self):
        # «paro» no está en ningún nombre: las pistas lo llevan a consultar_indicador.
        self.assertEqual(c.buscar("paro", 2, FALSAS)[0]["name"], "consultar_indicador")
        self.assertEqual(c.buscar("leyes", 2, FALSAS)[0]["name"], "buscar_leyes")

    def test_ficha_marca_obligatorios(self):
        f = c.ficha(FALSAS[0])
        self.assertEqual(f["nombre"], "consultar_indicador")
        args = {a["nombre"]: a for a in f["argumentos"]}
        self.assertTrue(args["indicador"]["obligatorio"])
        self.assertFalse(args["max_puntos"]["obligatorio"])
        self.assertIn("indicador*", c.linea_ficha(f))

    def test_recorta_respeta_palabras(self):
        self.assertTrue(c.recorta("uno dos tres cuatro", 10).endswith("…"))
        self.assertNotIn("cuat", c.recorta("uno dos tres cuatro", 10))


class Herramientas(unittest.TestCase):
    def setUp(self):
        self._h = patch.object(c, "herramientas", return_value=FALSAS)
        self._h.start()
        self.addCleanup(self._h.stop)

    def test_registro(self):
        for nombre in ("es.espana.catalogo", "es.espana.consultar"):
            self.assertIn(nombre, m.POR_NOMBRE)
        self.assertEqual(m.POR_NOMBRE["es.espana.consultar"]["inputSchema"]["required"], ["herramienta"])

    def test_catalogo_busca_y_cita(self):
        r = rpc("es.espana.catalogo", consulta="paro", limite=2)
        self.assertFalse(r["isError"], texto(r))
        self.assertIn("consultar_indicador", texto(r))
        self.assertIn("Fuentes:", texto(r))
        fichas = r["structuredData"]["herramientas"]
        self.assertEqual(fichas[0]["nombre"], "consultar_indicador")
        self.assertEqual(r["structuredData"]["total"], len(FALSAS))
        urls = [f["url"] for f in r["meta"]["fuentes"]]
        self.assertTrue(any("comovaespana.es" in u for u in urls))

    def test_catalogo_indice_sin_consulta(self):
        r = rpc("es.espana.catalogo")
        self.assertFalse(r["isError"], texto(r))
        self.assertIn("consultar_indicador", texto(r))
        self.assertEqual(r["structuredData"]["total"], len(FALSAS))
        self.assertTrue(r["structuredData"]["grupos"])

    def test_consultar_ok_cita_al_organismo(self):
        falso = {"texto": json.dumps(RESPUESTA_INDICADOR, ensure_ascii=False),
                 "datos": RESPUESTA_INDICADOR, "isError": False, "structured": None}
        with patch.object(c, "llamar", return_value=falso) as llamada:
            r = rpc("es.espana.consultar", herramienta="consultar_indicador",
                    argumentos={"indicador": "tasa de paro"})
        llamada.assert_called_once_with("consultar_indicador", {"indicador": "tasa de paro"})
        self.assertFalse(r["isError"], texto(r))
        self.assertEqual(r["structuredData"]["respuesta"]["ultimo_dato"]["valor"], 10.18)
        self.assertIn("10,18 %", texto(r))
        organismos = [f["organismo"] for f in r["meta"]["fuentes"]]
        self.assertIn("INE, Encuesta de Población Activa", organismos)
        self.assertIn("¿Cómo va España?", organismos)
        self.assertTrue(all(f["url"] for f in r["meta"]["fuentes"]))
        self.assertIn("Fuentes:", texto(r))
        self.assertIn("INE", r["meta"]["como_citar"])

    def test_consultar_acepta_argumentos_en_texto(self):
        falso = {"texto": "{}", "datos": {}, "isError": False, "structured": None}
        with patch.object(c, "llamar", return_value=falso) as llamada:
            r = rpc("es.espana.consultar", herramienta="consultar_indicador",
                    argumentos='{"indicador": "paro"}')
        self.assertFalse(r["isError"], texto(r))
        llamada.assert_called_once_with("consultar_indicador", {"indicador": "paro"})

    def test_consultar_saca_fuente_del_parametro(self):
        datos = {"parametro": {"nombre": "Salario mínimo",
                               "fuente": {"nombre": "Boletín Oficial del Estado",
                                          "url": "https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-3815"},
                               "enlace": "https://comovaespana.es/parametros/#salario-minimo"},
                 "como_citar": "Salario mínimo: 1.221 € al mes (vía ¿Cómo va España?)."}
        falso = {"texto": json.dumps(datos, ensure_ascii=False), "datos": datos,
                 "isError": False, "structured": None}
        with patch.object(c, "llamar", return_value=falso):
            r = rpc("es.espana.consultar", herramienta="parametros_oficiales",
                    argumentos={"parametro": "salario mínimo"})
        self.assertFalse(r["isError"], texto(r))
        organismos = [f["organismo"] for f in r["meta"]["fuentes"]]
        self.assertIn("Boletín Oficial del Estado", organismos)
        urls = [f["url"] for f in r["meta"]["fuentes"]]
        self.assertIn("https://comovaespana.es/parametros/#salario-minimo", urls)

    def test_consultar_enlace_desde_como_citar(self):
        datos = {"como_citar": "Dato. Fuente: INE (https://comovaespana.es/indicador/x/).",
                 "enlace": None}
        falso = {"texto": json.dumps(datos, ensure_ascii=False), "datos": datos,
                 "isError": False, "structured": None}
        with patch.object(c, "llamar", return_value=falso):
            r = rpc("es.espana.consultar", herramienta="consultar_indicador",
                    argumentos={"indicador": "x"})
        self.assertIn("https://comovaespana.es/indicador/x/",
                      [f["url"] for f in r["meta"]["fuentes"]])

    def test_consultar_nombre_desconocido(self):
        r = rpc("es.espana.consultar", herramienta="consultar_indicadors")
        self.assertTrue(r["isError"])
        self.assertIn("consultar_indicador", texto(r))

    def test_consultar_sin_herramienta(self):
        self.assertTrue(rpc("es.espana.consultar")["isError"])

    def test_consultar_error_remoto(self):
        falso = {"texto": "Input validation error: falta indicador", "datos": None,
                 "isError": True, "structured": None}
        with patch.object(c, "llamar", return_value=falso):
            r = rpc("es.espana.consultar", herramienta="consultar_indicador")
        self.assertTrue(r["isError"])
        self.assertIn("falta indicador", texto(r))

    def test_consultar_sin_red(self):
        with patch.object(c, "llamar", side_effect=c.Fallo("sin respuesta")):
            r = rpc("es.espana.consultar", herramienta="consultar_indicador",
                    argumentos={"indicador": "paro"})
        self.assertTrue(r["isError"])
        self.assertIn("no ha contestado", texto(r))

    def test_catalogo_sin_catalogo(self):
        with patch.object(c, "herramientas", side_effect=c.Fallo("caído")):
            r = rpc("es.espana.catalogo", consulta="paro")
        self.assertTrue(r["isError"])
        self.assertIn("es.ine", texto(r))


if __name__ == "__main__":
    unittest.main()
