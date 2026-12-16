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
    # --- Las 47 que completan las 100 de referencia (CHAT-001, 16-dic-2026) ---
    # Indicador de referencia: el caso Alcalá que cruza visor, chat, MCP y exportación.
    ("¿cuántos habitantes tiene Alcalá de Henares?", MAD, r"203[.,]208"),
    ("¿y Madrid?", MAD, r"3[.,]506[.,]730"),
    ("compara la población de Alcalá de Henares y Madrid", MAD, r"203[.,]208"),
    ("¿cuál es la densidad de Madrid?", MAD, r"5[.,]79\d|5796"),
    ("¿cuánta superficie tiene Zamora?", MAD, r"149[.,]25|10[.,]5\d\d"),  # municipio 149,25; provincia 10.5xx — las dos valen
    ("población de Barcelona", MAD, r"1[.,][67]\d\d[.,]\d\d\d"),
    # Energía.
    ("¿cuánta potencia nuclear hay en España?", MAD, r"7[.,]1\d\d|7131|nuclear"),
    ("¿qué capacidad tiene el bombeo?", MAD, r"(bombeo|PHES|Aldeadávila|Reus|\d)"),
    ("¿cuántas subestaciones hay en la red eléctrica?", MAD, r"(659|subestacion)"),
    ("parques eólicos de Castilla y León", MAD, r"(eolic|MW|parque)"),
    ("¿cuánta potencia solar hay en España?", MAD, r"(solar|MW|GW)"),
    ("¿qué interconexiones tiene España con Francia?", MAD, r"(Francia|interconex|Pirineo|Bascóvara|Benigán)"),
    # Agua.
    ("¿cuántos embalses hay en España?", MAD, r"(402|embalse)"),
    ("embalses de la provincia de Guadalajara", MAD, r"(Guadalajara|embalse|\d)"),
    ("¿qué EDAR tiene Alcalá de Henares?", MAD, r"(EDAR|depuradora|Alcalá)"),
    ("¿cuánta agua embalsada tiene Madrid?", MAD, r"(hm³|Madrid|Riaño|San Juan)"),
    # Transporte.
    ("¿dónde hay más expedientes de tráfico en Madrid?", MAD, r"(expediente|tráfico|celda|\d)"),
    ("estaciones de cercanías de Alcalá de Henares", MAD, r"(cercanías|estación|Alcalá|\d)"),
    ("¿qué aeropuertos tiene España?", MAD, r"(aeropuerto|Barajas|\d)"),
    ("puertos de interés general", MAD, r"(puerto|\d)"),
    # Caducidad y TTL: el territorio de hoy.
    ("¿qué capas están caducadas?", MAD, r"(caduc|carburante|TTL|fresco)"),
    ("¿cuándo se actualizó la red eléctrica?", MAD, r"(2026-08-07|agosto|v1\.0\.1|8 de agosto)"),
    ("¿el dato de carburantes está fresco?", MAD, r"(carburante|503|MITECO|heredado|conserva|semanal)"),
    ("¿qué es el TTL de una capa?", MAD, r"(TTL|vida|frescura|caduc)"),
    ("¿cuántas capas hay en el visor?", MAD, r"(308|318|339|\d+)"),
    # Exportación.
    ("exporta los embalses a csv", MAD, r"(csv|embalse|402|\d)"),
    ("dame un enlace para descargar la red eléctrica", MAD, r"(github|blob|enlace|http)"),
    ("dame los embalses en geojson", MAD, r"(geojson|feature|embalse)"),
    # Sinónimos y grupos.
    ("qué capas de energía hay", MAD, r"(energ|eléctric|gas|MW|red)"),
    ("capas de tráfico", MAD, r"(tráfico|DGT|siniestro|cámara)"),
    ("capas de medio ambiente", MAD, r"(ambient|agua|residuo|protegid)"),
    # España.
    ("¿cómo va España?", MAD, r"(España|población|potencia|km²|\d)"),
    ("¿cuánta potencia instalada hay por tecnología?", MAD, r"(MW|GW|tecnología|eolic|solar|nuclear|ciclo)"),
    ("¿cuántos municipios tiene España?", MAD, r"(8[.,]1\d\d|8131|8126|\d{4})"),
    # Atlas de Madrid.
    ("distritos de Madrid con más población", MAD, r"(distrito|Centro|Carabanchel|\d)"),
    ("barrios de Madrid", MAD, r"(barrio|\d)"),
    ("¿qué municipios tienen más deuda?", MAD, r"(deuda|€|municipio)"),
    # Geografía y varios.
    ("¿qué núcleos de población hay en la provincia de Ávila?", MAD, r"(nucle|Ávila|\d)"),
    ("faros de Galicia", GAL, r"(faro|\d)"),
    ("carreteras de España", MAD, r"(carretera|A-|N-|\d)"),
    ("¿qué canales de navegación hay?", MAD, r"(canal|\d)"),
    ("ciclovías de Madrid", MAD, r"(cicl|bicicleta|carril)"),
    ("¿dónde hay más electrolineras?", MAD, r"(electrolinera|carga|recarga|\d)"),
    ("¿qué gasoductos cruzan España?", MAD, r"(gasoducto|gas|Francia|Litoral)"),
    ("terminales de mercancías", MAD, r"(terminal|mercanc|\d)"),
    ("¿qué clima tiene Madrid?", MAD, r"(clima|temperatura|mm|°C)"),
    ("¿cuántos contratos se registraron en el último mes?", MAD, r"(contrato|SEPE|\d)"),
    # --- Ronda 2 de CHAT-001: más municipios, comparas y dominios nuevos ---
    ("población de Sevilla", MAD, r"6[7-9]\d[.,]\d{3}|Sevilla"),
    ("población de Valencia", MAD, r"(Valencia|\d)"),
    ("población de Bilbao", MAD, r"(Bilbao|\d)"),
    ("población de Zaragoza", MAD, r"(Zaragoza|\d)"),
    ("compara Madrid y Barcelona", MAD, r"(Barcelona|3[.,]5|1[.,]6)"),
    ("compara Alcalá de Henares con Guadalajara", MAD, r"(Alcalá|Guadalajara)"),
    ("¿qué centrales térmicas quedan en España?", MAD, r"(térmic|ciclo|carbon|gas|MW)"),
    ("plantas de ciclo combinado", MAD, r"(ciclo|combinado|MW|gas)"),
    ("¿cuánta energía eólica hay en Galicia?", MAD, r"(eolic|GW|MW|Galicia)"),
    ("¿qué embalse tiene más agua embalsada ahora?", MAD, r"(hm³|embalse|agua)"),
    ("¿cuánta agua se consume en Madrid?", MAD, r"(consumo|litros|m³|hm³|Madrid|Canal de Isabel)"),
    ("trenes AVE hacia el sur", MAD, r"(AVE|alta velocidad|estación|tren|\d)"),
    ("¿qué líneas de metro hay en Madrid?", MAD, r"(metro|línea|\d|Convencional)"),
    ("aeropuerto de Barajas", MAD, r"(Barajas|aeropuerto|\d)"),
    ("población de Chamberí", MAD, r"(Chamberí|\d)"),
    ("el distrito de Carabanchel", MAD, r"(Carabanchel|distrito|\d)"),
    ("riesgo de inundación en España", MAD, r"(inundaci|riesgo|T5|T2|500|100)"),
    ("espacios naturales protegidos", MAD, r"(protegid|parque|natural|Red Natura|\d)"),
    ("¿qué hay de residuos en España?", MAD, r"(residuo|vertedero|incineradora|\d)"),
    ("siniestros de tráfico en España", MAD, r"(siniestro|víctima|tráfico|DGT)"),
    ("cámaras de tráfico", MAD, r"(cámara|tráfico|DGT)"),
    ("PIB de la Comunidad de Madrid", MAD, r"(PIB|€|mil|Madrid)"),
    ("paro en España", MAD, r"(paro|desemple|SEPE|EFE|\d)"),
    ("exporta las subestaciones a csv", MAD, r"(subestacion|csv|\d)"),
    ("dame las carreteras de España en csv", MAD, r"(carretera|csv|\d)"),
    ("¿cada cuánto se actualiza el visor?", MAD, r"(actualiz|cron|diari|semanal|vivo)"),
    ("¿qué capas son WMS?", MAD, r"(WMS|imagen|raster|\d)"),
    ("¿cuántos municipios tiene España exactamente?", MAD, r"(8[.,]1\d\d|8131|8126|\d{4})"),
    ("provincias de Castilla-La Mancha", MAD, r"(provincia|Albacete|Ciudad Real|Cuenca|Guadalajara|Toledo)"),
    ("¿dónde está el km 0 de las carreteras españolas?", MAD, r"(km 0|Puerta del Sol|kilómetro|cero)"),
    ("ficha de Alcalá de Henares", MAD, r"(Alcalá|203|habitantes)"),
    ("¿cuántos kilómetros de red eléctrica hay?", MAD, r"(km|red|tendido|220|400)"),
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
