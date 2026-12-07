#!/usr/bin/env python3
"""Pruebas de viaje_barato: lógica offline (siempre) y proveedores en vivo (--live).

    python3 scripts/probar_viaje_barato.py            # offline, <1 s
    python3 scripts/probar_viaje_barato.py --live     # + Ryanair y Renfe reales (~1 min)

La parte offline no toca la red: parser DWR, estaciones, resolución de sitios,
combinación de patrones, colchón, poda de agotados, caché y presentación.
"""
import json
import os
import sys
import tempfile
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import viaje_barato as VB  # noqa: E402

MADRID = ZoneInfo("Europe/Madrid")
FALLOS = []


def comprueba(nombre, cond, detalle=""):
    if cond:
        print("  ✓", nombre)
    else:
        print("  ✗", nombre, detalle)
        FALLOS.append(nombre)


def iso(h, m=0, dia=21):
    return datetime(2026, 12, dia, h, m, tzinfo=MADRID).isoformat()


def tren(de="Madrid", a="Santiago", servicio="04295", tipo="AVLO", sale=(6, 20),
         llega=(10, 4), precio=39.0, disponible=True, dia=21):
    return {"de": de, "a": a, "servicio": servicio, "tipo": tipo,
            "salida": iso(*sale, dia=dia), "llegada": iso(*llega, dia=dia), "min": 224, "cambios": 0,
            "disponible": disponible, "precio": precio, "url": "https://venta.renfe.com/x"}


def vuelo(de="MAD", a="PMI", vuelo="FR1234", sale=(12, 0), llega=(13, 25), precio=32.45):
    return {"de": de, "a": a, "aerolinea": "Ryanair", "salida": iso(*sale),
            "llegada": iso(*llega), "salida_local": iso(*sale), "llegada_local": iso(*llega),
            "min": 85, "vuelo": vuelo, "precio": precio, "url": "https://ryanair.com/x"}


def offline():
    print("OFFLINE")
    # --- parser de literales DWR (el de renfe-cli, MIT)
    muestra = ('{listadoTrenes:[{hayError:false,listviajeViewEnlaceBean:'
               '[{trayectos:[{cdgoTren:"04295",horaSalida:"06.20"}],'
               'tarifasDisponibles:[{titulo:"B\\u00e1sico",precioTarifa:"39,00"}]}]}],otro:null}')
    doc, fin = VB._read_literal(muestra)
    comprueba("literal DWR: objeto anidado", doc["listadoTrenes"][0]["hayError"] is False)
    comprueba("literal DWR: string con escape",
              doc["listadoTrenes"][0]["listviajeViewEnlaceBean"][0]["tarifasDisponibles"][0]["titulo"] == "Básico")
    comprueba("literal DWR: null y fin", doc["otro"] is None and fin == len(muestra))
    try:
        VB._read_literal("{a:alert(1)}")
        comprueba("literal DWR: rechaza lo raro", False)
    except VB.ViajeError:
        comprueba("literal DWR: rechaza lo raro", True)

    # --- estaciones y sitios
    e = VB.estacion("Madrid")
    comprueba("estacion Madrid → grupo MADRI", e and e["code"] == "MADRI" and e["group"], str(e))
    e = VB.estacion("Santiago de Compostela")
    comprueba("estacion Santiago → 31400", e and e["code"] == "31400", str(e))
    e = VB.estacion("Barcelona")
    comprueba("estacion Barcelona → grupo", e and e["group"], str(e))
    r = VB.resolver("Tenerife")
    comprueba("Tenerife → TFN+TFS sin tren", r and set(r["aeropuertos"]) == {"TFN", "TFS"}
              and r["estacion"] is None, str(r))
    r = VB.resolver("Palma")
    comprueba("Palma → PMI (alias Mallorca)", r and r["aeropuertos"] == ["PMI"], str(r))
    r = VB.resolver("Alicante")
    comprueba("Alicante → ALC con tren", r and r["aeropuertos"] == ["ALC"] and r["estacion"], str(r))
    r = VB.resolver("Toledo")
    comprueba("Toledo → sin aeropuerto, con tren", r and r["aeropuertos"] == [] and r["estacion"], str(r))
    r = VB.resolver("aquí", 38.35, -0.49)
    comprueba("aquí (coords Alicante) → ALC", r and "ALC" in r["aeropuertos"], str(r))
    r = VB.resolver("Santiago", 42.88, -8.54)
    comprueba("Santiago + coords → SCQ", r and r["aeropuertos"] == ["SCQ"], str(r))

    # --- combinación
    info = {"iata": "SCQ", "tren": "Santiago de Compostela", "traslado_min": 30, "traslado_eur": 3.0}
    cand = {"SCQ": info}
    # directo
    ops = VB.combina_forward({"MAD"}, {}, {}, [vuelo()], 150)
    comprueba("directo: total = vuelo", len(ops) == 1 and ops[0]["total"] == 32.45
              and ops[0]["patron"] == "directo")
    # tren→vuelo: colchón 150 + traslado 30 = 180 min
    v = vuelo(de="SCQ", sale=(12, 0))
    ops = VB.combina_forward(set(), cand, {"Santiago de Compostela": [tren(a="Santiago", llega=(9, 0))]}, [v], 150)
    comprueba("tren→vuelo: 180 min justos entran", len(ops) == 1 and ops[0]["total"] == 39 + 32.45 + 3)
    ops = VB.combina_forward(set(), cand, {"Santiago de Compostela": [tren(a="Santiago", llega=(9, 1))]}, [v], 150)
    comprueba("tren→vuelo: 179 min NO entran", ops == [])
    ops = VB.combina_forward(set(), cand, {"Santiago de Compostela": [tren(a="Santiago", llega=(9, 0), disponible=False)]}, [v], 150)
    comprueba("tren agotado fuera", ops == [])
    # vuelo→tren
    v = vuelo(a="SCQ", llega=(10, 0))
    ops = VB.combina_reverse(cand, {"Santiago de Compostela": [tren(de="Santiago", sale=(13, 0))]}, [v], 150)
    comprueba("vuelo→tren: 180 min entran", len(ops) == 1 and ops[0]["patron"] == "vuelo_tren")
    ops = VB.combina_reverse(cand, {"Santiago de Compostela": [tren(de="Santiago", sale=(12, 59))]}, [v], 150)
    comprueba("vuelo→tren: 179 min NO entran", ops == [])
    ops = VB.combina_reverse(cand, {"Santiago de Compostela": [tren(de="Santiago", sale=(10, 1), dia=22)]}, [v], 150)
    comprueba("vuelo→tren: espera >24 h NO entra", ops == [])
    # triple
    io = {"iata": "SVQ", "tren": "Sevilla", "traslado_min": 30, "traslado_eur": 4.0}
    v = vuelo(de="SVQ", a="SCQ", sale=(14, 0), llega=(15, 30))
    ops = VB.combina_triple({"SVQ": io}, cand,
                            {"Sevilla": [tren(a="Sevilla", llega=(10, 0))]},
                            {"Santiago de Compostela": [tren(de="Santiago", sale=(18, 30))]}, [v], 150)
    comprueba("tren→vuelo→tren: total suma las 5 piezas",
              len(ops) == 1 and ops[0]["total"] == round(39 + 4 + 32.45 + 3 + 39, 2), str(ops))
    # llegada el mismo día
    op = ops[0]
    comprueba("llega_el_dia: sí", VB.llega_el_dia(op, date(2026, 12, 21)))
    op2 = json.loads(json.dumps(op))
    op2["tren2"]["llegada"] = iso(1, 0, dia=22)
    comprueba("llega_el_dia: no al día siguiente", not VB.llega_el_dia(op2, date(2026, 12, 21)))

    # --- tren legacy sintético
    fila = {"trayectos": [{"cdgoTren": "04295", "tipoTren": "AVLO", "fecha": "2026-12-21",
                           "cdgoEstacionOrigenTrayecto": "60000", "cdgoEstacionDestinoTrayecto": "31400",
                           "horaSalida": "23.30", "horaLlegada": "06.10"}],
            "tarifasDisponibles": [{"titulo": "Básico", "precioTarifa": "39,00"},
                                   {"titulo": "Prémium", "precioTarifa": "64,50"}],
            "razonNoDisponible": "", "completo": False, "soloPlazaH": False,
            "duracionViajeTotalEnMinutos": 400}
    t = VB._legacy_tren(fila)
    comprueba("legacy: tarifa mínima 39,00 → 39.0", t["precio"] == 39.0 and t["disponible"])
    comprueba("legacy: llegada 06.10 < salida 23.30 → día siguiente",
              t["llegada"].date() == date(2026, 12, 22))
    fila["razonNoDisponible"] = "9"
    comprueba("legacy: razonNoDisponible=9 → no disponible", not VB._legacy_tren(fila)["disponible"])

    # --- caché
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["OPENINFRAES_VIAJES_CACHE"] = os.path.join(tmp, "c.json")
        VB.cache_store("prueba", ("a", "b"), [1, 2, 3])
        comprueba("caché: roundtrip", VB.cache_lookup("prueba", ("a", "b")) == [1, 2, 3])
        comprueba("caché: clave distinta no casa", VB.cache_lookup("prueba", ("a", "c")) is None)
        comprueba("caché: TTL caduca", VB.cache_lookup("prueba", ("a", "b"), ttl=-1) is None)
        del os.environ["OPENINFRAES_VIAJES_CACHE"]

    # --- presentación
    r = {"opciones": [
        {"total": 32.45, "patron": "directo", "tren": None, "traslado": None,
         "vuelo": vuelo(), "tren2": None, "traslado2": None, "espera": None, "espera2": None},
        {"total": 74.45, "patron": "tren_vuelo", "tren": tren(a="Sevilla", llega=(9, 0)),
         "traslado": {"min": 30, "eur": 4.0, "aeropuerto": "SVQ"},
         "vuelo": vuelo(de="SVQ", sale=(12, 0)), "tren2": None, "traslado2": None,
         "espera": 180, "espera2": None}],
        "avisos": [], "meta": {"fecha": "2026-12-21",
                               "origen": VB.resolver("Madrid"), "destino": VB.resolver("Palma")}}
    p = VB.presenta(r, "Madrid", "Palma")
    comprueba("presenta: verbo ruta y 2 acciones", p["verbo"] == "ruta" and len(p["acciones"]) == 2)
    a0, a1 = p["acciones"]
    comprueba("presenta: precio y enlaces", a0["precio_eur"] == 32.45 and a0["enlaces"][0]["url"])
    comprueba("presenta: vuelo con arco y avion", a0["tramos"][0]["avion"] and len(a0["tramos"][0]["geom"]) > 2)
    comprueba("presenta: tren→vuelo con 2 tramos y geom", len(a1["tramos"]) == 2 and len(a1["geom"]) >= 4)
    comprueba("presenta: aviso self-transfer", "SEPARADOS" in p["texto"])
    comprueba("presenta: dato viaje_barato", p["dato"]["viaje_barato"] and len(p["dato"]["opciones"]) == 2)
    # sin opciones: honesto
    p = VB.presenta({"opciones": [], "avisos": ["Ryanair no vuela esa ruta."],
                     "meta": {"fecha": "2026-12-21", "origen": VB.resolver("Alicante"),
                              "destino": VB.resolver("Tenerife")}}, "Alicante", "Tenerife")
    comprueba("presenta: sin opciones dice por qué", "No hay" in p["texto"] and "Ryanair" in p["texto"]
              and p["acciones"] == [])


def live():
    print("LIVE (Ryanair + Renfe reales)")
    dia = date(2026, 12, 21)
    legs = VB._ryanair_origen("MAD", dia.isoformat())
    comprueba("farfnd MAD: hay tarifas", len(legs) > 20, str(len(legs)))
    ace = [v for v in legs if v["a"] == "ACE"]
    comprueba("farfnd MAD→ACE existe", bool(ace))
    if ace:
        v = ace[0]
        # 22:00 MAD → 23:45 local canaria = 00:45 peninsular del día siguiente
        comprueba("Canarias: llegada local 23:45 → peninsular +1 h",
                  VB._dt(v["llegada"]).hour == (datetime.fromisoformat(v["llegada_local"]).hour + 1) % 24,
                  v["llegada"] + " vs " + v["llegada_local"])
    ts = VB.trenes("Madrid", "Santiago de Compostela", dia)
    con_precio = [t for t in ts if t["precio"] is not None]
    comprueba("Renfe legacy Madrid→Santiago: trenes con tarifa", len(con_precio) >= 5,
              "%d trenes, %d con precio" % (len(ts), len(con_precio)))
    if con_precio:
        print("    mínimo:", min(t["precio"] for t in con_precio), "€")
    ts2 = VB.trenes("Madrid", "Barcelona", date(2027, 2, 1))
    comprueba("Renfe nuevo sistema 2027-02-01 Madrid→Barcelona", len(ts2) >= 10, str(len(ts2)))
    comprueba("nuevo sistema: con tarifas", sum(1 for t in ts2 if t["precio"] is not None) >= 5)
    r = VB.busca("Madrid", "Palma", dia.isoformat(), tope=3)
    comprueba("busca Madrid→Palma: opciones", bool(r.get("opciones")), str(r.get("error") or r.get("avisos")))
    if r.get("opciones"):
        print("    mejor:", r["opciones"][0]["total"], "€", r["opciones"][0]["patron"],
              "en", r["meta"]["t_s"], "s")
        p = VB.presenta(r, "Madrid", "Palma")
        comprueba("busca Madrid→Palma: presentación con acciones", bool(p["acciones"]))
    r = VB.busca("Alicante", "Tenerife", dia.isoformat(), tope=3)
    comprueba("busca Alicante→Tenerife: sin Ryanair, honesto",
              not r.get("opciones") and any("Vueling" in a for a in r.get("avisos", [])),
              str(r.get("avisos")))
    r = VB.busca("Madrid", "Santiago de Compostela", dia.isoformat(), tope=3)
    comprueba("busca Madrid→Santiago: tren solo con precio",
              any(o["patron"] == "solo_tren" for o in r.get("opciones", [])),
              str([o["patron"] for o in r.get("opciones", [])]))


if __name__ == "__main__":
    offline()
    if "--live" in sys.argv:
        live()
    print("\n%s" % ("TODO OK" if not FALLOS else "FALLOS: %s" % FALLOS))
    sys.exit(1 if FALLOS else 0)