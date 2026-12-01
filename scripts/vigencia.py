#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Qué medición de cada concepto está vigente. La regla es una: gana la de fecha más nueva.

El problema que resuelve: el mismo hecho medido dos veces por fuentes distintas. En el visor hay
«población» del padrón 2025 y «población 2023» del retodemográfico del MITECO; «paro por mil» de
MITECO 2023 y «parados registrados» del SEPE de octubre de 2026. Si se sirve el viejo porque su
campo llegó antes al diccionario, el usuario recibe un dato de hace tres años sin saberlo.

Aquí no se adivina por nombre de campo ni por orden de inserción: **se declara la fecha de cada
medición** y se ordena. Lo que no tenga fecha no entra, y si dos fuentes del mismo concepto empatan,
el script falla: un empate es una decisión que tiene que tomar una persona, no el orden de un dict.

Salida: datos/vigencia.json
    {concepto: {vigente: {fuente, fecha, campos}, historico: [{fuente, fecha, campos}], ...}}

Consumidores:
    scripts/mcp_openinfra.py  → es.geo.municipio sirve el vigente y, aparte, el histórico etiquetado
    chat_openinfra.py         → los patrones de _INDICADORES apuntan al campo vigente
    scripts/validar.py        → comprueba que el vigente es de verdad el de fecha máxima
"""
import json
import os
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")

# La fecha es la DEL DATO, no la de descarga: el padrón de 2025 se publica en 2026 y sigue siendo
# el dato de 2025. Se usa el último día del periodo para que el orden sea total y sin ambigüedad.
MEDICIONES = [
    {
        "concepto": "poblacion",
        "etiqueta": "Población del municipio",
        "fuentes": [
            {"fuente": "INE · cifras oficiales del padrón", "fecha": "2025-12-31",
             "campos": ["poblacion"],
             "nota": "población del padrón municipal continuo"},
            {"fuente": "MITECO · retodemográfico", "fecha": "2023-12-31",
             "campos": ["poblacion_2023"]},
        ],
    },
    {
        "concepto": "paro",
        "etiqueta": "Paro registrado",
        "fuentes": [
            # El SEPE es mensual: la fecha se regenera con el fichero, así que aquí va la que
            # publica el propio generador en datos/sepe/paro_municipal.json.
            {"fuente": "SEPE · paro registrado", "fecha": "__DESDE_SEPE__",
             "campos": ["paro_total", "paro_por_1000_hab", "paro_h_joven", "paro_m_joven",
                        "paro_agricultura", "paro_industria", "paro_construccion",
                        "paro_servicios"]},
            {"fuente": "MITECO · retodemográfico", "fecha": "2023-12-31",
             "campos": ["paro_por_mil"]},
        ],
    },
    {
        "concepto": "afiliados",
        "etiqueta": "Afiliados a la Seguridad Social",
        "fuentes": [
            {"fuente": "MITECO · retodemográfico", "fecha": "2023-12-31",
             "campos": ["afiliados_por_mil"]},
        ],
    },
    {
        "concepto": "renta",
        "etiqueta": "Renta neta media",
        "fuentes": [
            {"fuente": "MITECO · retodemográfico (ADRH)", "fecha": "2023-12-31",
             "campos": ["renta_neta_media"]},
        ],
    },
    {
        "concepto": "edad",
        "etiqueta": "Edad media",
        "fuentes": [
            {"fuente": "MITECO · retodemográfico", "fecha": "2023-12-31",
             "campos": ["edad_media", "porc_mayores_65"]},
        ],
    },
    {
        "concepto": "ocupados",
        "etiqueta": "Ocupados por rama de actividad",
        "fuentes": [
            {"fuente": "INE · Censo de Población", "fecha": "2024-12-31",
             "campos": ["ocupados", "pct_agrario", "pct_industria", "pct_construccion",
                        "pct_servicios"]},
        ],
    },
    {
        "concepto": "vivienda_turistica",
        "etiqueta": "Viviendas con fines turísticos",
        "fuentes": [
            {"fuente": "INE · viviendas turísticas", "fecha": "2026-12-31",
             "campos": ["viv_turisticas", "plazas_turisticas", "pct_viv_turisticas",
                        "plazas_por_vivienda"]},
        ],
    },
]


def fecha_sepe():
    """La fecha real del último mes del SEPE, leída de su propio agregado."""
    ruta = os.path.join(DATOS, "sepe", "paro_municipal.json")
    if not os.path.exists(ruta):
        return None
    with open(ruta, encoding="utf-8") as f:
        mes = (json.load(f) or {}).get("mes") or ""
    if len(mes) != 6 or not mes.isdigit():
        return None
    anyo, m = int(mes[:4]), int(mes[4:])
    # Último día del mes (sin librerías de calendario para no depender de nada).
    dias = [31, 29 if (anyo % 4 == 0 and (anyo % 100 != 0 or anyo % 400 == 0)) else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return f"{anyo}-{m:02d}-{dias[m-1]:02d}"


def main():
    fallos = []
    conceptos = {}
    for med in MEDICIONES:
        fuentes = []
        for f in med["fuentes"]:
            fecha = f["fecha"]
            if fecha == "__DESDE_SEPE__":
                fecha = fecha_sepe()
                if not fecha:
                    fallos.append(f"{med['concepto']}: no hay dato del SEPE para fechar la medición "
                                  f"(lanza scripts/sepe_paro.py antes)")
                    continue
            fuentes.append({"fuente": f["fuente"], "fecha": fecha, "campos": list(f["campos"]),
                            "nota": f.get("nota") or ""})
        if not fuentes:
            continue
        fuentes.sort(key=lambda x: x["fecha"], reverse=True)
        if len(fuentes) > 1 and fuentes[0]["fecha"] == fuentes[1]["fecha"]:
            fallos.append(f"{med['concepto']}: dos fuentes con la misma fecha "
                          f"({fuentes[0]['fuente']} y {fuentes[1]['fuente']}); hay que decidir cuál manda")
        conceptos[med["concepto"]] = {
            "etiqueta": med["etiqueta"],
            "vigente": fuentes[0],
            "historico": fuentes[1:],
        }

    salida = {
        "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "regla": ("En un concepto medido por varias fuentes, la vigente es SIEMPRE la de fecha de "
                  "dato más reciente. El histórico no se sirve por defecto: solo si se pide por su "
                  "año, y entonces se dice de qué fuente es. Un dato viejo servido como actual es "
                  "peor que no tener dato."),
        "conceptos": conceptos,
    }
    destino = os.path.join(DATOS, "vigencia.json")
    with open(destino + ".tmp", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)
    os.replace(destino + ".tmp", destino)

    print(f"escrito {destino}: {len(conceptos)} conceptos")
    for k, v in conceptos.items():
        h = v["historico"]
        print(f"  {k:<20} vigente {v['vigente']['fecha']} · {v['vigente']['fuente']}"
              + (f"   (histórico: {', '.join(x['fecha'] for x in h)})" if h else ""))
    if fallos:
        print(f"\nFALLO: {len(fallos)} concepto(s) sin fecha o con empate:")
        for f in fallos:
            print("  -", f)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
