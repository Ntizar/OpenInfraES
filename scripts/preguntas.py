#!/usr/bin/env python3
"""Manual de preguntas del visor: qué se le puede pedir y cómo, comprobado contra el propio chat.

La gracia no es escribir una lista bonita: es que **solo entre lo que hoy se resuelve**. Cada
pregunta se pasa por `chat_openinfra.intencion_local()`, que es el camino determinista (sin
modelo, sin red, milisegundos). Si una frase curada deja de resolverse, este script falla y el
manual no se publica: un ejemplo que no funciona envenena más que la falta de ejemplo.

Salida: datos/preguntas.json (lo lee el panel «Cómo preguntar» del visor).
"""
import json
import os
import sys
from datetime import datetime

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import chat_openinfra as CI  # noqa: E402

# Una pregunta de tu ubicación: las que necesitan saber dónde estás. Se prueban con Madrid centro.
UBIC = (40.4168, -3.7038)

# grupo, pregunta, verbo esperado, palabra que debe salir en el texto, ¿necesita ubicación?
CUESTIONARIO = [
    ("Moverse y mirar", [
        ("llévame a Bilbao", "volar", "Bilbao", False),
        ("ir a Zamora", "volar", "Zamora", False),
        ("qué tengo cerca", "cerca", None, True),
        ("cámara más cercana", "capa", None, True),
    ]),
    ("Encender y filtrar capas", [
        ("enséñame los embalses", "capa", "embalses", False),
        ("enciende los espacios protegidos", "capa", "espacios", False),
        ("enséñame los aeropuertos", "capa", "Aeropuertos", False),
        ("filtra las gasolineras de Madrid", "capa", None, False),
        ("qué capas tienes", "responder", None, False),
    ]),
    ("Contar por zona", [
        ("cuántas gasolineras hay en Madrid", "responder", "Carburantes", False),
        ("cuántos km de vía verde hay en Andalucía", "responder", "km", False),
        ("cuántas depuradoras hay en la Comunidad de Madrid", "responder", "depuradora", False),
        ("cuántos habitantes tiene Zamora", "responder", "Zamora", False),
    ]),
    ("De qué vive y cuánta presión tiene (INE)", [
        ("de qué vive Guissona", "responder", "industria", False),
        ("cuántos ocupados tiene Madrid", "responder", "ocupados", False),
        ("cuántas viviendas turísticas hay en Yaiza", "responder", "turístic", False),
        ("cuánta presión turística tiene Yaiza", "responder", "%", False),
        ("cuántas plazas turísticas hay en Calvià", "responder", "plaza", False),
        ("cuántas farmacias hay en Santander", "responder", "farmacia", False),
        ("renta media de Madrid", "responder", "renta", False),
        ("densidad de Barcelona", "responder", "habitantes", False),
        ("cuánta gente mayor de 65 hay en Santander", "responder", "65", False),
    ]),
    ("Paro y empleo (SEPE, mensual)", [
        ("cuántos parados hay en Madrid", "responder", "parados", False),
        ("paro por mil en Zamora", "responder", "1.000", False),
    ]),
    ("Vehículos y conductores (DGT, anual)", [
        ("cuántos coches hay en Madrid", "responder", "turismos", False),
        ("cuántos vehículos tiene Cuenca", "responder", "parque", False),
        ("cuántos conductores hay en Zamora", "responder", "conductores", False),
        ("coches eléctricos en Barcelona", "responder", "electrificado", False),
        ("antigüedad media del parque de coches de Toledo", "responder", "antigüedad", False),
        ("cuánto diésel hay en el parque de Zamora", "responder", "diésel", False),
    ]),
    ("Contratos registrados (SEPE, anual)", [
        ("cuántos contratos se firmaron en Madrid", "responder", "contratos", False),
        ("contratos por mil habitantes en Cuenca", "responder", "1.000", False),
    ]),
    ("Deuda de los ayuntamientos (Hacienda, anual)", [
        ("cuánto debe Madrid", "responder", "deuda", False),
        ("deuda por habitante en Cuenca", "responder", "€", False),
        ("cómo ha evolucionado la deuda de Madrid", "responder", "%", False),
    ]),
    ("Cruzar dos capas", [
        ("mezcla renta con hidráulica", "mezclar", None, False),
        ("dónde está la eólica más potente de España", "responder", None, False),
    ]),
    ("Precios, tráfico, aire y ruido", [
        ("gasolinera más barata de Madrid", "responder", "€", False),
        ("atascos en Barcelona", "responder", None, False),
        ("calidad del aire en Madrid", "responder", None, False),
    ]),
]

# Estas NO se intentan por reglas: las resuelve el modelo con las herramientas del MCP. Se listan
# aparte y marcadas, porque si el modelo no está, no responden.
CON_MODELO = [
    ("¿por qué es mala idea poner una planta solar en ese monte?", "razonamiento libre con los datos del mapa"),
    ("compárame Torrejón y Alcalá para un data center", "pide razonamiento, no un dato"),
    ("dame un informe del municipio de Toledo", "informe redactado"),
]


def main() -> int:
    grupos, fallos = [], []
    n = 0
    for titulo, casos in CUESTIONARIO:
        salida = []
        for pregunta, verbo, palabra, ubic in casos:
            try:
                r = (CI.intencion_local(pregunta, *UBIC) if ubic else CI.intencion_local(pregunta)) or {}
            except Exception as e:  # una excepción aquí es un fallo, no un dato
                fallos.append(f"«{pregunta}» lanzó {type(e).__name__}: {e}")
                continue
            v = r.get("verbo")
            texto = r.get("texto") or ""
            if v != verbo:
                fallos.append(f"«{pregunta}»: verbo {v!r}, esperaba {verbo!r}")
                continue
            if palabra and palabra.lower() not in texto.lower():
                fallos.append(f"«{pregunta}»: el texto no menciona «{palabra}» ({texto[:80]})")
                continue
            salida.append({"q": pregunta, "verbo": v, "ubicacion": bool(ubic)})
            n += 1
        if salida:
            grupos.append({"titulo": titulo, "preguntas": salida})
    datos = {
        "generado": datetime.now().strftime("%Y-%m-%d"),
        "regla": ("Solo entran las frases que el visor resuelve sin modelo, comprobadas una a una con "
                  "chat_openinfra.intencion_local(). Si una deja de resolverse, datos/preguntas.json "
                  "no se regenera: un ejemplo que no funciona es peor que no tener ejemplo."),
        "verificadas": n,
        "grupos": grupos,
        "con_modelo": [{"q": q, "nota": nota} for q, nota in CON_MODELO],
    }
    destino = os.path.join(RAIZ, "datos", "preguntas.json")
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    print(f"escrito {destino}: {n} preguntas en {len(grupos)} grupos")
    for g in grupos:
        print(f"  {g['titulo']:<45} {len(g['preguntas'])}")
    if fallos:
        print(f"\nFALLO: {len(fallos)} pregunta(s) curadas ya no se resuelven:")
        for f in fallos:
            print("  -", f)
        return 1
    print("\nOK: todas las preguntas del manual se resuelven sin modelo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
