# -*- coding: utf-8 -*-
"""Batería de pruebas del chat: preguntas reales con lo que debe salir.

No comprueba que la respuesta sea «bonita»: comprueba que el asistente **entiende** y que la cifra
o el verbo son los que toca. Sirve para que un cambio en el chat no rompa lo que ya funcionaba sin
que nadie se entere.

    python scripts/probar_chat.py
    python scripts/probar_chat.py -v        # enseña la respuesta de cada caso
"""
from __future__ import annotations
import os
os.environ.setdefault("SIN_VISION", "1")   # los tests no pagan visión

import json
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (pregunta, verbo esperado, trozo que debe aparecer en el texto)
CASOS = [
    # contar por municipio, por comunidad y en toda España
    # Tráfico: la DGT no publica cámaras de Cataluña (transferidas al SCT) y hay que decirlo con
    # la causa, no con «no tengo». Donde sí hay, se encienden y se lleva al sitio.
    ("¿hay atascos en Barcelona?", "responder", "Cataluña · SCT"),
    ("¿hay atascos en Barcelona el día hábil?", "responder", "Cataluña · SCT"),
    ("cámaras de Barcelona", "responder", "Cataluña · SCT"),
    ("atascos en Bilbao", "responder", "País Vasco"),
    ("tráfico en Vitoria", "responder", "País Vasco"),
    # «tanques» es lo que escribe el dictado del móvil cuando dice «atascos»; y una calle sin ciudad
    # no se adivina (hay diagonales en media España).
    ("¿hay tanques en la diagonal?", "responder", "ciudad"),
    ("atascos en la Diagonal de Barcelona", "responder", "Diagonal"),
    ("cuántos tanques de agua hay en Madrid", "responder", "Embalses"),
    ("atascos en Madrid", "responder", "cámaras"),
    ("tráfico en Zaragoza", "responder", "cámaras"),
    # El fallo que reportó el usuario en el móvil: «Gasolineras Cataluña más baratas» contestaba
    # «no te he entendido». Es un ranking por precio dentro de una zona, no un recuento.
    ("Gasolineras Cataluña más baratas", "responder", "Cataluña"),
    ("gasolina más barata en Madrid", "responder", "Madrid"),
    ("precio de la gasolina en Santander", "responder", "Santander"),
    ("gasolineras de Santander", "capa", "Carburantes"),
    ("cuántas paradas de autobús hay en Santander", "responder", "606"),
    ("cuántas paradas de autobús hay en España", "responder", "207.881"),
    ("cuántas paradas de autobús hay en Cantabria", "responder", "Cantabria"),
    ("cuántos puntos de nitratos hay en España", "responder", "5.005"),
    ("cuántos vertidos hay en Madrid", "responder", "Madrid"),
    # El dato sale de OSM y cambia con el mundo: se exige la cifra (±2 %), no el dígito de un día.
    ("cuántos km de autopista de peaje hay en España", "responder", "~3.271,2 km"),
    ("cuántos km de autopista de peaje hay en Cataluña", "responder", "km"),
    ("cuántos embalses hay en Galicia", "responder", "Galicia"),
    ("cuántos humedales hay en Andalucía", "responder", "Andalucía"),
    # el aire: estaba la capa y el asistente decía que no la tenía
    ("cómo está el aire en Madrid", "responder", "estaciones"),
    ("cómo está el aire", "responder", "España"),
    # tráfico y cámaras
    ("cómo está el tráfico en la A-6", "foto", "cámara"),
    ("cámaras de la A-2", "foto", "A-2"),
    ("enséñame las cámaras de la M-30", "foto", "red del Estado"),
    ("enséñame las cámaras", "capa", "Cámaras"),
    # informes
    # El informe resume en tabla («606 paradas · solo autobús»): la redacción cambia con el dato,
    # lo que no puede faltar es la palabra «paradas» y la cifra del municipio.
    ("hazme un informe de Santander", "informe", "paradas"),
    ("informe de la A-2", "informe", "cámaras"),
    ("informe de Cantabria", "informe", "paradas"),
    # navegación y direcciones
    ("llévame a Santander", "volar", "Santander"),
    ("llévame a Calle Mayor 1, Madrid", "volar", "CALLE MAYOR"),
    # datos puntuales
    ("qué ríos pasan por Zaragoza", "responder", "Ebro"),
    ("cuántos habitantes tiene Santander", "responder", "175.425"),
    ("incendios activos ahora", "capa", "Focos"),
    # ruido (isófonas del MITECO)
    ("cuánto ruido hay en Madrid", "responder", "isófonas"),
    # perfil municipal (MITECO): preguntas que antes eran «no tengo»
    ("cuántas farmacias hay en Santander", "responder", "92 farmacias"),
    ("cuántos colegios de primaria hay en Sevilla", "responder", "colegios de primaria"),
    ("cuál es el paro en Madrid", "responder", "parados registrados"),
    ("densidad de Barcelona", "responder", "habitantes por km"),
    ("renta media de Madrid", "responder", "renta neta media"),
    ("cuánta gente mayor de 65 hay en Santander", "responder", "mayores de 65"),
    # tejido productivo y vivienda turística del INE (perfil municipal, Censo 2024)
    ("de qué vive Guissona", "responder", "54,4"),
    ("cuántos ocupados en industria hay en Guissona", "responder", "54,4 %"),
    ("cuántas viviendas turísticas hay en Yaiza", "responder", "2.243"),
    ("cuánta presión turística tiene Yaiza", "responder", "21,6 %"),
    # lo que no se tiene se dice, no se inventa
    ("cuántas gasolineras hay en Santander", "responder", "Santander"),
    ("llévame a Avenida de Europa 8, Santander", "volar", "Santander"),
]


def pregunta(q: str) -> dict:
    r = subprocess.run([sys.executable, os.path.join(RAIZ, "chat_openinfra.py"), q],
                       capture_output=True, text=True, timeout=180, cwd=RAIZ)
    try:
        return json.loads(r.stdout or "{}")
    except json.JSONDecodeError:
        return {"verbo": "error", "texto": (r.stdout or r.stderr or "")[:200]}


def _numeros(texto):
    """Todos los números en formato español («3.270,9») que aparecen en un texto."""
    salida = []
    for m in re.finditer(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?", texto):
        try:
            salida.append(float(m.group(0).replace(".", "").replace(",", ".")))
        except ValueError:
            pass
    return salida


def cerca(texto, esperado, tolerancia=0.02):
    """¿Algún número del texto cae a menos del `tolerancia` del esperado?

    Por qué: «3.271,2 km de autopista» sale de OSM, y OSM cambia de una semana a otra (medido:
    3.270,9 el 14-dic). Un test que exige el dígito exacto convierte cada refresco de datos en un
    rojo del semanal. Lo que importa es que conteste la cifra correcta, no que no cambie nunca.
    """
    objetivo = _numeros(esperado)
    if not objetivo:
        return False
    objetivo = objetivo[0]
    return any(abs(n - objetivo) <= abs(objetivo) * tolerancia for n in _numeros(texto))


def main() -> int:
    verbose = "-v" in sys.argv
    fallos = []
    for q, verbo, trozo in CASOS:
        d = pregunta(q)
        texto = d.get("texto") or ""
        if trozo.startswith("~"):
            acierta = cerca(texto, trozo[1:])
        else:
            acierta = trozo.lower() in texto.lower()
        ok = d.get("verbo") == verbo and acierta
        if not ok:
            fallos.append((q, verbo, d.get("verbo"), trozo, texto[:160]))
        if verbose:
            print(("  OK  " if ok else "  FALLA ") + q)
            print("        [" + str(d.get("verbo")) + "] " + texto[:170])
    print(f"\n{len(CASOS) - len(fallos)}/{len(CASOS)} correctas")
    for q, verbo, got, trozo, texto in fallos:
        print(f"  FALLA  {q}\n         esperaba {verbo} con «{trozo}», salió {got}: {texto}")
    return 0 if not fallos else 1


if __name__ == "__main__":
    sys.exit(main())
