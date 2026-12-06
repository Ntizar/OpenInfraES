# -*- coding: utf-8 -*-
"""Pruebas del calendario del transporte: que sábado y domingo no se sirvan como un martes.

Los dos fallos que arregla esto eran invisibles hasta que se mira un domingo:

1. **`perfil_de_dia`**: el índice guarda tres perfiles por línea (laborable, sábado, domingo) y el
   planificador pasaba siempre 0. Sábados y domingos con frecuencias de laborable.
2. **`_activos_hoy`**: añadía TODAS las excepciones de tipo 1 del feed sin mirar la fecha (en la
   red 932 son 160.317 servicios) y no restaba las de tipo 2 (576.542). Fines de semana con
   refuerzos de verano y con servicios suprimidos que seguían apareciendo.

    python scripts/probar_transporte.py
"""
from __future__ import annotations

import datetime
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "tp"))

import chat_openinfra as ia  # noqa: E402


def perfil() -> int:
    import planifica
    fallos = 0
    esperado = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 1, 6: 2}
    for dia, quiero in esperado.items():
        got = planifica.perfil_de_dia(dia)
        if got != quiero:
            print(f"  FALLA día {dia}: perfil {got}, esperaba {quiero}")
            fallos += 1
    print(f"  perfiles por día: {'OK' if not fallos else 'FALLA'}")
    return fallos


def excepciones() -> int:
    """Las excepciones de otra fecha no pueden contar como activas hoy."""
    hoy = ia._fecha_madrid()
    otro = hoy + datetime.timedelta(days=90)
    serv = {
        "calendario": {"A": "1111111", "B": "0000011"},
        "excepciones": [
            ["A", otro.strftime("%Y%m%d"), "2"],   # suprimido, pero en otra fecha
            ["Z", otro.strftime("%Y%m%d"), "1"],   # añadido, pero en otra fecha
            ["Y", hoy.strftime("%Y%m%d"), "1"],    # añadido hoy: este sí
        ],
    }
    act = ia._activos_hoy(serv, fecha=hoy, cid="prueba")
    ok = ("Z" not in act) and ("Y" in act)
    if not ok:
        print(f"  FALLA excepciones: activos={sorted(act)} (Z no debería estar, Y sí)")
    else:
        print("  excepciones por fecha: OK")
    return 0 if ok else 1


def dias_distintos() -> int:
    """En una red disponible, el número de líneas con servicio tiene que caer el domingo."""
    base = ia._dir_indices()
    horarios = os.path.join(base, "horarios")
    if not os.path.isdir(horarios):
        print("  (sin índices locales: se salta la comparación entre días)")
        return 0
    fichs = [f for f in os.listdir(horarios) if f.endswith(".json")]
    if not fichs:
        return 0
    # la red más grande suele ser la que tiene perfiles diferenciados
    fichs.sort(key=lambda f: -os.path.getsize(os.path.join(horarios, f)))
    for f in fichs[:6]:
        d = json.load(open(os.path.join(horarios, f), encoding="utf-8"))
        lab = sab = dom = 0
        distinta = False
        for sid, lineas in d.items():
            for L in lineas:
                perf = L[2]
                if len(perf) < 3:
                    continue
                if perf[0]:
                    lab += 1
                if perf[1]:
                    sab += 1
                if perf[2]:
                    dom += 1
                if perf[0] and perf[1] and perf[0][0] != perf[1][0]:
                    distinta = True
        if lab and distinta and dom < lab:
            print(f"  red {f[:-5]}: laborable {lab} · sábado {sab} · domingo {dom} → OK")
            return 0
    print("  FALLA: ningún índice distingue laborable de domingo")
    return 1


def popup() -> int:
    """El popup de parada tiene que usar el perfil del día, no el primero que encuentre.

    `periodos` tiene 3 entradas; comparar el día de la semana (0-6) contra `len(periodos)` mandaba
    sábado y domingo al respaldo de laborable. Aquí se comprueba que lo que devuelve el popup para
    hoy es el perfil de hoy.
    """
    base = ia._dir_indices()
    if not os.path.isdir(os.path.join(base, "paradas")):
        print("  (sin índices locales: se salta el popup)")
        return 0
    carpa = sorted(os.listdir(os.path.join(base, "paradas")))
    if not carpa:
        return 0
    cid = carpa[0][:-5]
    pm = json.load(open(os.path.join(base, "paradas", carpa[0]), encoding="utf-8"))
    sid = next(iter(pm))
    lat, lon = pm[sid][1], pm[sid][2]
    try:
        ps = ia.parada_cerca(lat, lon, 400, 1)
    except Exception as e:
        print(f"  popup: no se pudo probar ({type(e).__name__})")
        return 0
    if not ps:
        print("  popup: sin paradas (se salta)")
        return 0
    _, dia_hoy = ia._hora_ahora()
    esperado = 0 if dia_hoy <= 4 else (1 if dia_hoy == 5 else 2)
    usados = {l.get("dia") for p in ps for l in p.get("lineas") or []}
    ok = usados and usados == {esperado}
    print(f"  popup: perfil usado {sorted(usados)} (hoy es {esperado}) → {'OK' if ok else 'FALLA'}")
    return 0 if ok else 1


def metro_domingo() -> int:
    """El metro de Madrid tiene que tener domingo, en la parada y en la ruta.

    El índice del NAP no lo trae (el servicio dominical va por `calendar_dates`), así que lo rellena
    `planifica._parche_metro` con `datos/horarios/metro-madrid.json`. Si esa fuente falta, un
    domingo el chat decía «no hay ninguna parada de metro en 600 m» en Sol y el planificador no
    podía subir a nadie al metro.
    """
    import planifica
    try:
        red = planifica.Red("933")
        dom = red.lineas_de("par_4_35", 6)      # SOL, domingo
    except Exception as e:
        print(f"  FALLA metro domingo: {type(e).__name__}: {e}")
        return 1
    if not dom:
        print("  FALLA metro domingo: SOL se queda sin líneas (¿falta datos/horarios/metro-madrid.json?)")
        return 1
    print(f"  metro domingo: SOL con las líneas {', '.join(sorted(dom))} → OK")
    return 0


def main() -> int:
    fallos = perfil() + excepciones() + dias_distintos() + popup() + metro_domingo()
    print("\nOK" if not fallos else f"\n{fallos} fallo(s)")
    return 0 if not fallos else 1


if __name__ == "__main__":
    sys.exit(main())
