import json
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import Mock

import chat_openinfra
import servidor_nan
import servicio_chat
from scripts import consulta_zona_ia, contexto_visor, zona_dibujada
from scripts.indice_zona import Indice


class Contrato(unittest.TestCase):
    def test_historial_y_mapa_http(self):
        with servidor_nan.ThreadingHTTPServer(("127.0.0.1",0), servidor_nan.Handler) as http:
            threading.Thread(target=http.serve_forever,daemon=True).start()
            self.addCleanup(http.shutdown)

            def pedir(d, esperado):
                with self.subTest(estado=esperado):
                    c = HTTPConnection(*http.server_address, timeout=10)
                    c.request("POST","/api/chat",json.dumps(d,ensure_ascii=False).encode())
                    r = c.getresponse()
                    self.assertEqual(r.status, esperado)
                    dato = json.loads(r.read())
                    c.close()
                    return dato

            q = "¿Qué capas tengo activas?"
            d = pedir(dict(q=q, mapa=dict(activas=["municipios","inventada"]),
                           historial=[{"role":"assistant","content":"á"*5000}]),200)
            self.assertIn("Municipio", d["texto"])
            self.assertIn("Sin identificar: 1", d["texto"])
            self.assertNotIn("inventada", d["texto"])
            pedir({"q":"x"*33000},413)
            for cuerpo in ([], {"q":1}, {"q":q,"lat":"NaN"}, {"q":q,"lon":200}):
                pedir(cuerpo,400)

    def test_ids_publicados(self):
        capas = chat_openinfra.capas()
        m = servidor_nan.mcp_mod()
        self.assertEqual(set(capas), {v["id"] for v in m._capas_visor()})
        for v in contexto_visor.dinamicas():
            self.assertIn(v["id"], capas)
        self.assertNotEqual(len(capas),0)

    def test_cache_aislada(self):
        mod = Mock(MODELO="prueba-mapa")
        mod.responder.return_value = {"answer":"Respuesta de prueba con evidencia","traza":[{"error":False}]}
        for capa in ["municipios","aforos","aforos"]:
            servicio_chat.pensar(mod, "prueba de selección", [], mapa={"activas":[capa]})
        self.assertEqual(mod.responder.call_count,2)
        self.assertIn("aforos", mod.responder.call_args.kwargs["contexto"])

    def test_indice(self):
        filas = [((x,40,x,40),None,x) for x in range(-10,10)]
        filas += [((-8,40,9,40),None,"línea"), ((-3.1,40,-2.9,40),None,"corta")]
        indice = Indice(filas)
        for limites in [(-3.1,40,-2.9,40), (-10,30,10,50), (-3,40,-3,40)]:
            def filtrar(registros):
                return [f for f in registros if zona_dibujada.solapan(f[0],limites)]
            self.assertEqual(filtrar(filas),filtrar(indice.candidatos(limites)))

    def test_herramienta_acotada(self):
        modelo = Mock()
        seleccion = {"poligono":[[-4,40],[-3,40],[-3,41]], "periodo":"24", "capa":"sanidad-ign"}
        def llamada(args):
            fn = dict(name="es_proyectos_buscar", arguments=json.dumps(args))
            return {"choices":[{"message":{"tool_calls":[dict(id="a",function=fn)]}}]}
        modelo.mcp.t_proyectos.return_value = {"structuredData":dict(total=18,inicio=12,omitidas=[])}
        modelo.llamar_modelo.side_effect = [llamada({"inicio":12}), {"choices":[{"message":{"content":"OK"}}]},
                                            llamada({"poligono":[]}), llamada({"capa":"aforos"})]
        texto, traza = consulta_zona_ia.completar(modelo, [], seleccion, zona_dibujada.CAPAS)
        self.assertEqual(texto,"OK")
        self.assertEqual(traza[0]["inicio"],12)
        for k,v in seleccion.items():
            self.assertEqual(modelo.mcp.t_proyectos.call_args.args[0][k],v)
        for _ in range(2):
            with self.assertRaises(ValueError):
                consulta_zona_ia.completar(modelo, [], seleccion, zona_dibujada.CAPAS)
        modelo.mcp.t_proyectos.assert_called_once()
