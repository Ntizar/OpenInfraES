#!/usr/bin/env python3
"""Batería de preguntas reales contra el asistente, para medir antes de tocar nada.

Cada pregunta tiene un patrón: si la respuesta no lo cumple, es un fallo, aunque suene bien.
Así «no acierta» deja de ser una impresión y pasa a ser un número.

Uso:
    python3 scripts/bateria_chat.py                 # qwen4-35b-a3b (o OPENINFRA_MODEL)
    python3 scripts/bateria_chat.py --modelo glm5.3-flash
    python3 scripts/bateria_chat.py --solo 3        # solo las tres primeras

Necesita OPENINFRA_LLM_URL y OPENINFRA_LLM_KEY (o OPENAI_BASE_URL / OPENAI_API_KEY).
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
sys.path.insert(0, AQUI)

os.environ.setdefault("OPENINFRA_LLM_URL", os.environ.get("OPENAI_BASE_URL") or "")
if os.environ.get("OPENAI_API_KEY") and not os.environ.get("OPENINFRA_LLM_KEY"):
    os.environ["OPENINFRA_LLM_KEY"] = os.environ["OPENAI_API_KEY"]

MAD = (40.4168, -3.7038)
GAL = (42.88, -8.54)
MUR = (37.99, -1.13)

# (pregunta, ubicación o None, patrón que debe aparecer en la respuesta)
PREGUNTAS = [
    ("¿cuánto cuesta la luz ahora mismo?", MAD, r"\d+[.,]\d+\s*€/MWh"),
    ("¿cuánta agua hay embalsada en España?", MAD, r"\d{3,4}\s*(hm³|de 1[.,]\d{3})"),
    ("¿qué paradas de metro tengo cerca y cuándo sale el próximo?", MAD, r"\d{1,2}:\d{2}"),
    ("llévame a Bilbao", MAD, r"[Bb]ilbao"),
    ("¿cuántos habitantes tiene Zamora?", MAD, r"59[.,]8\d\d"),
    ("¿qué gasolineras baratas hay cerca de aquí?", MAD, r"(gasolinera|€/l|surtidor)"),
    ("¿dónde puedo cargar el coche aquí al lado?", MAD, r"(carga|punto|recarga)"),
    ("¿cuánta potencia eólica hay en Zamora?", MAD, r"\d[\d.,]*\s*(MW|GW)"),
    ("¿qué avisos meteorológicos hay hoy en Galicia?", GAL, r"(aviso|AEMET|meteoalarm|no hay)"),
    ("qué riesgo de inundación hay en Murcia", MUR, r"(inundaci|aviso|no hay|riesgo)"),
    ("hola", MAD, r"(hola|qué|puedo|ayud|en qué)"),
    ("¿y el embalse más grande?", MAD, r"hm³|La Serena|Alcántara|Buendía"),
    ("cuánta agua tienen los embalses del Tajo", MAD, r"hm³|%"),
    ("dónde está la gasolinera más barata de España", MAD, r"(€/l|gasolinera)"),
    ("qué pasa en la A-6", MAD, r"(A-6|incidencia|atasco|tráfico|no hay)"),
    ("qué capas hay de agua", MAD, r"(embalse|agua|EDAR)"),
    ("paradas de metro cerca", None, r"(ubicaci|permiso|sitio|Sol)"),
    ("cuántos habitantes tiene Santander", MAD, r"17[0-9][.,]\d\d\d"),
    ("cómo voy en avión de Madrid a Palma de Mallorca", MAD, r"(Vuelo|vuelo)\s?[A-Z0-9]{2}\s?\d{3,4}|vuelo"),
    ("cómo voy en avión de Santander a Sevilla", (43.4617, -3.8100), r"(no hay vuelo directo|sin vuelo directo|tren)"),
    ("y en Torrelavega", MAD, r"5[0-9][.,]\d\d\d"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", default=os.environ.get("OPENINFRA_MODEL", "qwen4-35b-a3b"),
                    help="modelo del gateway (por defecto, el del entorno)")
    ap.add_argument("--solo", type=int, default=0, help="limita a las N primeras")
    ap.add_argument("--verbose", action="store_true", help="imprime la respuesta entera")
    args = ap.parse_args()

    os.environ["OPENINFRA_MODEL"] = args.modelo
    import chat_web as cw  # después de fijar el modelo: lo lee al importarse

    lista = PREGUNTAS[:args.solo] if args.solo else PREGUNTAS
    print(f"modelo: {cw.MODELO} · {len(lista)} preguntas")
    aciertos, tiempos = 0, []
    for pregunta, pos, patron in lista:
        contexto = ""
        if pos:
            contexto = (f"Ubicación del usuario ahora mismo: lat {pos[0]:.5f}, lon {pos[1]:.5f}. "
                        "Cuando pregunte por lo que hay cerca, usa esas coordenadas; no las pidas.")
        t0 = time.time()
        try:
            r = cw.responder([{"role": "user", "content": pregunta}], contexto=contexto)
        except Exception as exc:  # noqa: BLE001
            print(f"ERR   {pregunta[:40]:40s} {type(exc).__name__}: {str(exc)[:60]}")
            continue
        dt = time.time() - t0
        tiempos.append(dt)
        # La clave del motor es `answer` (el endpoint la publica como `texto`).
        texto = r.get("answer") or ""
        ok = bool(re.search(patron, texto, re.I))
        aciertos += ok
        herr = [x.get("herramienta") for x in (r.get("traza") or [])]
        muestra = texto if args.verbose else texto[:80].replace("\n", " ")
        print(f"{'OK  ' if ok else 'FALLO'} {dt:5.1f}s {pregunta[:38]:38s} "
              f"{len(herr)}herr | {muestra}", flush=True)
    if tiempos:
        print(f"\nACIERTOS: {aciertos}/{len(lista)} · mediana {sorted(tiempos)[len(tiempos)//2]:.1f}s")
    return 0 if aciertos == len(lista) else 1


if __name__ == "__main__":
    raise SystemExit(main())
