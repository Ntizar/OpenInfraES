"""Regresiones del chat multimodal sin depender del proveedor del modelo ni de OSRM."""
import unittest
from unittest.mock import patch, Mock

import chat_openinfra as ci
from scripts import chat_web as chat


class Viajes(unittest.TestCase):
    def test_pendiente_se_recoge_en_el_turno(self):
        herramienta = "es.transporte.ruta"
        fn = dict(name=chat.nombre_api(herramienta),
                  arguments='{"origen":"Orihuela","destino":"Laredo"}')
        llamada = dict(choices=[dict(message=dict(tool_calls=[dict(id="1", function=fn)]))])
        cierre = dict(choices=[dict(message=dict(content="Viaje completo en coche."))])
        espera = dict(structuredData=dict(estado="pendiente"))
        final = dict(content=[dict(text="Viaje completo en coche.")],
                     structuredData=dict(acciones=[dict(tipo="ruta")]))
        with patch.object(chat, "llamar_modelo", side_effect=[llamada, cierre]), \
                patch.object(chat, "ejecutar_herramienta", side_effect=[
                    (espera, 8000, herramienta), (final, 1000, herramienta)]) as ejecutar:
            r = chat.responder([dict(role="user", content="como ir d orihuela a laredo hoy? varias opciones")])
        self.assertEqual(len(r["traza"]), 1)
        self.assertEqual(r["traza"][0]["ms"], 9000)
        self.assertTrue(ejecutar.call_args.args[1]["comparar"])
        self.assertEqual(r["acciones"], [dict(tipo="ruta")])

    def test_alquiler_solo_con_carretera_y_cache_separada(self):
        p = Mock()
        p.red.return_value.pm = {"a": ["A"], "b": ["B"]}
        p.red.return_value.nombre.return_value = "Avión"
        p.red.return_value.vuelo_de.return_value = None
        tramo = ("1", ("red", "a"), ("red", "b"), 500, 600, -1, 0, [])
        p.plan.return_value = [dict(cadena=[tramo], total=180, llega=600, caminata=0,
                                    destino="B", aeropuerto=(43, -3))]
        origen = dict(lat=38, lon=-1)
        destino = dict(lat=43, lon=-4, nombre="Laredo")
        with patch.object(ci, "_PLANES", {}), patch.object(ci, "planificador_tp", return_value=p), \
                patch.object(ci, "_pide_ruta", side_effect=[None, dict(min=30, geom=[])]):
            self.assertFalse(ci.rutas_tp(origen, destino, hora="07:00", comparar=True))
            r = ci.rutas_tp(origen, destino, hora="07:00", comparar=True, tope=5)[0]
        self.assertEqual(r["min"], 255)
        self.assertEqual(r["llega"], "11:15")
        self.assertEqual(r["tramos"][-1]["a"], "Laredo")

    def test_vuelo_antiguo_no_se_repite_hoy(self):
        from tp.planifica import RedVuelos
        datos = {"aeropuertos": {"ALC": dict(lat=38, lon=-1), "BIO": dict(lat=43, lon=-3)},
                 "vuelos": [dict(de="ALC", a="BIO", vuelo="XX123", salida="01/01/2020 10:00",
                                 llega="01/01/2020 11:15")]}
        self.assertFalse(RedVuelos(datos).lineas_de("ALC"))

    def test_nucleos_con_homonimos(self):
        for nombre, codigo, lon in [("Orihuela", "03099", -0.9502), ("Laredo", "39035", -3.4143)]:
            sitio = ci.lugar_tp(nombre)
            self.assertEqual(sitio["cod_ine"], codigo)
            self.assertAlmostEqual(sitio["lon"], lon, places=2)

    def test_capas_varios_modos(self):
        m = chat.mcp
        capas = [dict(id=k) for k in ("gtfs", "carreteras", "aeropuertos", "ferrocarril", "presas")]
        with patch.object(m, "_capas_visor", return_value=capas), \
                patch.object(m, "_esquema_de", return_value={}), \
                patch.object(m, "catalogo", return_value={"capas": {}}), \
                patch.object(m, "responder", side_effect=lambda n, t, d, *a, **kw: d):
            d = m.t_capa_lista(dict(filtro="NAP, carreteras, AVE y vuelos"))
        self.assertEqual({c["id"] for c in d["capas"]}, {c["id"] for c in capas[:-1]})


if __name__ == "__main__":
    unittest.main()
