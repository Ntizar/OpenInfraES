"""Registro MCP de reparto con el contrato común de respuesta."""
import time


def registrar(herramientas, responder, error):
    def t_reparto(args):
        t0 = time.time()
        nombre = "es.movilidad.reparto"
        try:
            datos = reparto_ortools.resolver(args)
        except ValueError as exc:
            return error(nombre, str(exc))
        texto = (f"{datos['entregas']} entregas, {datos['vehiculos_usados']} vehículos utilizados, "
                 f"{datos['metros_totales']} m. {datos['base']}. Solución factible sin garantía de óptimo.")
        for r in datos["rutas"]:
            texto += (f"\nVehículo {r['vehiculo']} · carga {r['carga']}/{r['capacidad']} · "
                      f"{r['metros']} m · " + " → ".join(map(str, r['orden'])))
        return responder(nombre, texto, datos, [], t0=t0, vivos=[{
            "id": "ortools", "organismo": "Google OR-Tools", "producto": "Cálculo sobre datos del usuario",
            "url": "https://github.com/google/or-tools", "licencia": "Apache-2.0"}])


    from importlib.util import find_spec as _spec_reparto
    if _spec_reparto("ortools") is not None:
        from scripts import reparto_ortools
        herramientas.append({
            "name": "es.movilidad.reparto", "fn": t_reparto, "ejemplo": reparto_ortools.EJEMPLO,
            "description": "Reparte hasta 100 entregas entre 20 vehículos con Google OR-Tools. "
                           "Minimiza metros totales con salida y regreso al depósito 0. Entregas numeradas desde 1. "
                           "Usa metros si existe matriz viaria, o puntos para aproximar en línea recta. "
                           "Sin horarios ni tráfico. Recalcula cambiando capacidades.",
            "inputSchema": {"type": "object", "required": ["cargas", "capacidades"], "properties": {
                "cargas": {"type":"array", "items":{"type":"integer","minimum":1}, "maxItems":100,
                           "description":"Una cantidad por entrega, sin depósito."},
                "capacidades": {"type":"array","items":{"type":"integer","minimum":1},"maxItems":20,
                                "description":"Una por vehículo, en la misma unidad que las cargas."},
                "puntos": {"type":"array","items":{"type":"array","items":{"type":"number"}},
                           "description":"Pares [latitud,longitud], depósito primero."},
                "metros": {"type":"array","items":{"type":"array","items":{"type":"integer"}},
                           "description":"Matriz dirigida de metros enteros, depósito primero. Prevalece sobre puntos."}
            }}
        })
    return t_reparto
