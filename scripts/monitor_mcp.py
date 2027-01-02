"""Comprobación de disponibilidad y contenido. Solo lecturas públicas, sin llamar al modelo."""
import argparse
import json
import sys
import time
import urllib.request

BASE = "https://openinfraes-ntizar-ntizar.apps.nan.builders"


def comprobar(base, version=None):
    inicio = time.monotonic()
    def pedir(metodo=None, **params):
        datos = None if not metodo else json.dumps(
            dict(jsonrpc="2.0", id=1, method=metodo, params=params)).encode()
        req = urllib.request.Request(base + ("/mcp" if metodo else "/api/salud"), data=datos,
                                     headers={"User-Agent": "OpenInfraES-monitor/1.0 (+https://github.com/Ntizar/OpenInfraES)",
                                              "Accept": "application/json, text/event-stream",
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as respuesta:
            obj = json.load(respuesta)
        if not metodo:
            if not isinstance(obj, dict) or obj.get("estado") != "ok" or obj.get("datos") is not True:
                raise ValueError("Salud incorrecta")
            return obj
        if obj.get("id") != 1 or obj.get("jsonrpc") != "2.0" or "result" not in obj:
            raise ValueError(f"{metodo}: respuesta JSON-RPC incorrecta")
        return obj["result"]

    salud = pedir()
    canal = salud.get("publicacion", {})
    if canal.get("error"):
        print("::warning::Sincronización de datos interrumpida")
    if canal.get("fecha") and time.time() - canal["fecha"] > 3 * 3600:
        raise ValueError("No se ha incorporado una publicación en tres horas")
    if canal.get("origen") == "imagen":
        print("::warning::Servicio con datos de la imagen, aún sin actualización en caliente")
    info = pedir("initialize", protocolVersion="2025-06-18", capabilities={},
                 clientInfo={"name": "OpenInfraES-monitor", "version": "1"})
    actual = info["serverInfo"]["version"]
    if version and version != actual:
        raise ValueError(f"Se esperaba {version}, responde {actual}")
    if info["protocolVersion"] != "2025-06-18":
        raise ValueError("Negociación MCP incorrecta")
    herramientas = [h["name"] for h in pedir("tools/list")["tools"]]
    if len(set(herramientas)) != len(herramientas) or len(herramientas) < 40:
        raise ValueError("Registro incompleto o duplicado")
    def llamar(nombre, **args):
        r = pedir("tools/call", name=nombre, arguments=args)
        if r.get("isError") or r["meta"]["toolName"] != nombre:
            raise ValueError(f"{nombre}: error de herramienta")
        return r["structuredContent"], r["content"][0]["text"], r["meta"]
    vistas, _, _ = llamar("es.capa.lista", limit=1, campos=False)
    with urllib.request.urlopen(base.rstrip("/") + "/api/mcp", timeout=15) as respuesta:
        api = json.load(respuesta)
    if vistas["totalCapas"] != api.get("vistas_visor") or api.get("herramientas") != len(herramientas):
        raise ValueError("El inventario HTTP y las herramientas MCP no coinciden")
    for escala, valor in [("municipio",5418.4),("ccaa",4089.6),("pais",2355.0)]:
        ficha, _, _ = llamar("es.gis.ficha", escala=escala, zona="España" if escala=="pais" else "Madrid", periodo="2026T2")
        if ficha["escala"] != escala or ficha["tasacion"]["eur_m2"] != valor:
            raise ValueError(f"Tasación incorrecta para {escala}")
    for nombre, zona, esperado in [("ciudad-cementerios", "Burgos", 1050),
                                    ("ciudad-cementerios", "municipio de Burgos", 8),
                                    ("nucleos", "provincia de Burgos", 1274)]:
        d, texto, _ = llamar("es.capa.agregado", id=nombre, zona=zona)
        if d["valor"] != esperado or d["parcial"] or " municipios " in texto:
            raise ValueError(f"{nombre} {zona}: se esperaba {esperado}, llegó {d['valor']}")
    d, _, _ = llamar("es.capa.consulta", id="municipios", filtros={"provincia": "Burgos"}, limit=1)
    if d["coincidencias"] != 371:
        raise ValueError("Provincia INE 09 incorrecta")
    a, _, _ = llamar("es.capa.agregado", id="carburantes", zona="Toledo")
    b, _, _ = llamar("es.capa.agregado", id="carburantes", filtros={"provincia": "Toledo"})
    if not a["valor"] or a["valor"] != b["valor"] or a["parcial"] or b["parcial"]:
        raise ValueError("Recuentos incompatibles de carburantes")
    advertencias = []
    for nombre in ["es.clima.avisos", "es.agua.embalses", "es.transporte.vivo"]:
        d, texto, meta = llamar(nombre)
        if "None" in texto:
            raise ValueError(f"{nombre}: valor nulo en el texto")
        if any(f.get("caducado") for f in meta["frescura"]):
            if "CADUCADO" not in texto.splitlines()[0] or (nombre == "es.clima.avisos" and "vigentes" in d):
                raise ValueError(f"{nombre}: el usuario no recibe la advertencia correcta")
            advertencias.append(nombre)
    return dict(version=actual, publicacion=canal, herramientas=len(herramientas), caducadas=advertencias,
                segundos=round(time.monotonic()-inicio, 2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=BASE)
    parser.add_argument("--version")
    parser.add_argument("--intentos", type=int, default=1)
    args = parser.parse_args()
    for i in range(args.intentos):
        try:
            r = comprobar(args.url.rstrip("/"), args.version)
            print(json.dumps(r, ensure_ascii=False))
            for nombre in r["caducadas"]:
                print(f"::warning::{nombre} devuelve una copia caducada")
            return 0
        except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
            print(f"::warning::Intento {i+1}: {exc}", flush=True)
            if i+1 < args.intentos:
                time.sleep(30)
    return 1


if __name__ == "__main__":
    sys.exit(main())
