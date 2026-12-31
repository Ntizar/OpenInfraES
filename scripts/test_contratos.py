"""Contratos MCP sin llamadas externas. Ejecutar desde la raíz con python -m unittest scripts.test_contratos."""
import json
import tempfile
import threading
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import servidor_nan as web
from scripts import mcp_openinfra as m
from scripts.catalogo import vigencia
from scripts.horarios_frecuencia import guardar


def rpc(nombre, **args):
    return m.manejar({"jsonrpc": "2.0", "id": 13, "method": "tools/call",
                      "params": {"name": nombre, "arguments": args}})["result"]


def texto(r):
    return r["content"][0]["text"]


class Contratos(unittest.TestCase):
    def dato(self, nombre, **args):
        r = rpc(nombre, **args)
        self.assertFalse(r["isError"], texto(r))
        self.assertEqual(r["structuredContent"], r["structuredData"])
        self.assertEqual(r["meta"]["toolName"], nombre)
        json.dumps(r, allow_nan=False)
        return r["structuredContent"]

    def test_protocolo(self):
        def llamada(metodo):
            return m.manejar(dict(jsonrpc="2.0", id=1, method=metodo,
                                  params={"protocolVersion": "2025-06-18"}))["result"]
        self.assertEqual(llamada("initialize")["protocolVersion"], "2025-06-18")
        nombres = [x["name"] for x in llamada("tools/list")["tools"]]
        self.assertEqual(len(nombres), len(set(nombres)))
        self.assertEqual(set(nombres), set(m.POR_NOMBRE))
        self.assertTrue(rpc("es.no.existe")["isError"])

    def test_provincias(self):
        provincias, regiones = m._tablas_geo()
        self.assertEqual(len(provincias), 52)
        for cod, (nom, _) in provincias.items():
            for z in [nom, "prov. " + nom, "provincia de " + nom, cod]:
                with self.subTest(zona=z):
                    campo, alias, etiqueta = m._filtro_zona(z)
                    self.assertEqual(campo, "provincia")
                    self.assertIn(cod, alias)
                    self.assertIn("(provincia)", etiqueta)
                    self.assertTrue(m._pasa({"provincia": cod}, {"provincia": nom}))
                    self.assertTrue(m._pasa({"provincia_nombre": nom}, {"provincia": cod}))
        for cod, (nom, _) in regiones.items():
            self.assertIn(cod, m._filtro_zona("C.A. de " + nom)[1])
            self.assertEqual(m._filtro_zona("comunidad de " + nom)[0], "ccaa")

    def test_recuentos(self):
        for cid, z, n, unidad in [
                ("ciudad-cementerios", "Burgos", 1050, "cementerios"),
                ("ciudad-cementerios", "provincia de Burgos", 1050, "cementerios"),
                ("ciudad-cementerios", "municipio de Burgos", 8, "cementerios"),
                ("nucleos", "Burgos", 1274, "núcleos")]:
            with self.subTest(capa=cid, zona=z):
                r = rpc("es.capa.agregado", id=cid, zona=z)
                self.assertEqual(r["structuredContent"]["valor"], n)
                self.assertFalse(r["structuredContent"]["parcial"])
                self.assertIn(f"{n} {unidad}", texto(r))
                self.assertIn("(municipio)" if z.startswith("municipio") else "(provincia)", texto(r))
        self.assertEqual(self.dato("es.capa.consulta", id="municipios",
                                   filtros={"provincia": "Burgos"})["coincidencias"], 371)

    def test_toledo_contra_geojson(self):
        # La red de estaciones cambia. El control es el fichero sin el motor de filtros.
        with (m.DATOS / "carburantes.geojson").open(encoding="utf-8") as f:
            n = sum(p["properties"]["provincia"].casefold() == "toledo" for p in json.load(f)["features"])
        self.assertGreater(n, 0)
        self.assertEqual(self.dato("es.capa.agregado", id="carburantes", zona="Toledo")["valor"], n)

    def test_medianoche(self):
        ahora = datetime.fromisoformat("2026-12-13T00:01:00Z")
        for instante, cad in [("2026-12-12T23:59:30Z", False), ("2026-12-13T00:59:00+01:00", False),
                              ("2026-12-12T23:58:59Z", True)]:
            self.assertIs(vigencia(instante, None, 120, ahora)[1], cad)
        self.assertEqual(m._duracion(120), "2 min")
        self.assertEqual(m._duracion(3600), "1 h")

    def test_intervalos_cap(self):
        from scripts.aemet import activo
        ahora = datetime.fromisoformat("2026-12-13T00:00:00Z")
        a = dict(nivel="amarillo", desde="2026-12-13T01:00:00+01:00", hasta="2026-12-13T03:00:00+01:00")
        self.assertTrue(activo(a, ahora))
        self.assertFalse(activo(dict(a, nivel="verde"), ahora))
        self.assertFalse(activo(dict(a, desde="2026-12-13T01:01:00+01:00"), ahora))
        self.assertFalse(activo(dict(a, hasta="2026-12-13T01:00:00+01:00"), ahora))

    def test_confianza_chat(self):
        respuesta = dict(answer="Texto de un boletín histórico", avisos=["CADUCADO"], traza=[{"error": False}])
        with patch.object(web, "cerebro") as cerebro:
            cerebro.return_value.MODELO = "test"
            cerebro.return_value.responder.return_value = respuesta
            r = web.pensar("prueba de vigencia", [])
            self.assertEqual(r["confianza"], "baja")
            self.assertTrue(r["texto"].startswith("AVISO: CADUCADO"))

    def test_energia_antigua(self):
        ree = dict(m.cargar_json("ree_vivo.json"), actualizado="2000-01-01T00:00:00Z", edad_min=0)
        with patch.dict(m._cache, {"ree_vivo.json": ree}):
            r = rpc("es.energia.estado_ahora")
            self.assertIn("CADUCADO", texto(r).splitlines()[0])
            self.assertGreater(r["structuredContent"]["cobertura"]["edad_min"], 90)

    def test_historico(self):
        with patch.dict(m._cache, {"aemet_avisos.json": {"descargado": "2000-01-01T12:00:00Z",
                                                        "vigentes": 177, "total": 351, "avisos": []}}):
            r = rpc("es.clima.avisos")
            self.assertIn("CADUCADO", texto(r).splitlines()[0])
            self.assertNotIn("avisos vigentes", texto(r))
            self.assertNotIn("vigentes", r["structuredContent"])
        with patch.object(m, "avisos_de", return_value=["CADUCADO"]):
            self.assertTrue(texto(rpc("es.agua.embalses")).startswith("AVISO: CADUCADO"))

    def test_mcp_v1(self):
        def lista(params):
            return m.manejar({"jsonrpc":"2.0","id":1,"method":"tools/list","params":params})
        primera=lista({"limit":2})["result"]
        segunda=lista({"cursor":primera["nextCursor"],"limit":2})["result"]
        self.assertEqual(primera["tools"]+segunda["tools"],lista({})["result"]["tools"][:4])
        self.assertEqual(lista({"limit":0})["error"]["code"],-32602)
        self.assertEqual(m.manejar(None)["error"]["code"],-32600)
        self.assertEqual(rpc("es.movilidad.simular",cerros=0)["meta"]["contractVersion"],1)

    def test_bloques_visor(self):
        from scripts.preparar_imagen import dividir
        filas=[{"geometry":{"coordinates":[i%8,i//8]},"id":i} for i in range(65)]
        cajas=list(dividir(filas,8))
        self.assertEqual(sorted(f["id"] for _,grupo in cajas for f in grupo),list(range(65)))
        for (o,s,e,n),grupo in cajas:
            self.assertLessEqual(len(grupo),8)
            for f in grupo:
                x,y=f["geometry"]["coordinates"]
                self.assertTrue(o<=x<=e and s<=y<=n)

    def test_estado_catalogo(self):
        from scripts.estado_catalogo import resumen
        base = Path(__file__).resolve().parents[1] / "datos"
        cat = json.loads((base/"catalogo.json").read_bytes())
        status = json.loads((base/"status.json").read_bytes())
        self.assertEqual(status, resumen(cat))
        self.assertEqual(status["entradas"], len(cat["capas"]))
        self.assertEqual(sum(status["licencias"].values()), status["entradas"])
        for campo, clave in (("si","si"), ("no","vetada"), ("pendiente","pendiente")):
            self.assertEqual(status["licencias"][campo],cat["resumen"]["licencia_"+clave])
        with self.assertRaises(ValueError):
            resumen(dict(cat,total=-1))

    def test_aviso_restringido(self):
        with patch.object(m,"frescura",return_value={"licencia_estado":"no"}):
            self.assertIn("SOLO INFORMATIVO",m.avisos_de(["prueba"])[0])

    def test_licencias(self):
        salud = self.dato("es.datos.salud")
        cat = self.dato("es.datos.catalogo", licencia_pendiente=True, limit=500)
        self.assertEqual(set(salud["sinLicencia"]), {c["id"] for c in cat["capas"]})
        self.assertEqual(len(cat["capas"]), cat["resumen"]["licencia_pendiente"])

    def test_errores(self):
        for nombre, args, marca in [
                ("es.capa.consulta", dict(id="municipios", filtros="{}"), "filtros"),
                ("es.capa.agregado", dict(id="patrimonio"), "patrimonio-ign"),
                ("es.estudio.cobertura", dict(origen="carburantes", destino="red-electrica"), "destino")]:
            r = rpc(nombre, **args)
            self.assertTrue(r["isError"])
            self.assertIn(marca, texto(r))
            self.assertNotIn("Fallo interno", texto(r))

    def test_feed_vacio(self):
        with patch.dict(m._cache, {"gtfsrt_vehiculos.geojson": {"features": []}}):
            r = rpc("es.transporte.vivo")
            self.assertIn("Feed vacío", texto(r))
            self.assertNotIn("None", texto(r))
            self.assertEqual(r["structuredContent"]["estado"], "feed_vacio")

    def test_mix(self):
        original = m.cargar_json("entsoe_mix.json")
        with patch.dict(m._cache, {"entsoe_mix.json": dict(original, hora_ultimo=None, cuartos_cubiertos=0)}):
            for nombre in ("es.energia.estado_ahora", "es.energia.mix_tecnologia"):
                r = rpc(nombre)
                self.assertFalse(r["isError"], texto(r))
                self.assertNotIn("None", texto(r))
            self.assertEqual(r["structuredContent"]["estado"], "sin_publicar")
        with patch.dict(m._cache, {"entsoe_mix.json": dict(original, hora_ultimo="00:15", cuartos_cubiertos=1,
                                                           total_mwh=100, consumo_total_mwh=0)}):
            self.assertIn("1 cuarto,", texto(rpc("es.energia.mix_tecnologia")))

    def test_esquema(self):
        def campos(n):
            d = self.dato("es.capa.esquema", id="carburantes", muestra=n)
            self.assertTrue(d["inventario_completo"])
            return {x["campo"] for x in d["campos"]}
        self.assertEqual(campos(5), campos(5000))

    def test_proveedor_caido(self):
        with patch("viaje_barato.busca", return_value={"error": "Proveedor sin respuesta", "proveedor": True}):
            r = rpc("es.viaje.barato", origen="Madrid", destino="Sevilla")
            self.assertTrue(r["meta"]["aviso"])
            self.assertEqual(r["structuredContent"]["opciones"], [])

    def test_trabajo_compartido(self):
        listo = threading.Event()
        llamadas = []
        def trabajo(args):
            llamadas.append(args)
            listo.wait(3)
            return {"ok": True}
        for nombre in web._motores:
            try:
                self.assertEqual(web.atender_viaje(nombre, {}, trabajo, 0)["structuredData"]["estado"], "pendiente")
            finally:
                listo.set()
            self.assertTrue(web.atender_viaje(nombre, {}, trabajo, 2)["ok"])
            listo.clear()
        self.assertEqual(len(llamadas), 2)

    def test_crtm(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "metro.json"
            datos = {"_meta": {"generado": "ayer", "franjas": 1}, "paradas": {"Sol": [5]}}
            self.assertTrue(guardar(ruta, datos))
            original = ruta.read_bytes()
            datos["_meta"]["generado"] = "hoy"
            self.assertFalse(guardar(ruta, datos))
            with self.assertRaises(ValueError):
                guardar(ruta, dict(datos, paradas={}))
            self.assertEqual(ruta.read_bytes(), original)
            datos["paradas"]["Sol"] = [6]
            self.assertTrue(guardar(ruta, datos))
