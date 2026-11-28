#!/usr/bin/env python3
"""metricas.py — las métricas de OpenInfraES, con nombre, definición y prueba.

Una métrica no es un `sum()`: es la respuesta a una pregunta con una definición
escrita. Sin definición, dos consultas correctas dan dos cifras distintas —sumar
`installed_capacity_mw` de todas las plantas da 154.651 MW, contando centrales
registradas y desmanteladas— y ninguna de las dos se puede defender.

Reglas:
  * Se calcula sobre LO QUE SE SIRVE (`datos/*.geojson`), no sobre un derivado:
    lo que se mide es lo que el visitante ve.
  * Cada métrica declara su capa del catálogo, su definición en castellano, su
    unidad y su cobertura (cuántas entidades tienen el dato de verdad).
  * `--probar` comprueba propiedades que se rompen si alguien cambia el cálculo:
    el desglose suma el total, el filtro de estado sigue puesto, el denominador
    coincide con la capa publicada.
  * Solo stdlib: el MCP la importa sin dependencias.

Uso:
    python scripts/metricas.py --lista
    python scripts/metricas.py --json
    python scripts/metricas.py --probar
    python scripts/metricas.py potencia_instalada
"""

from __future__ import annotations

import json
import os
import statistics
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")

_cache: dict[str, list] = {}


def features(fichero: str) -> list:
    if fichero not in _cache:
        with open(os.path.join(DATOS, fichero), encoding="utf-8") as fh:
            _cache[fichero] = json.load(fh)["features"]
    return _cache[fichero]


def catalogo() -> dict:
    with open(os.path.join(DATOS, "catalogo.json"), encoding="utf-8") as fh:
        return json.load(fh)["capas"]


def num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def _cobertura(n_con: int, n_total: int) -> dict:
    return {
        "entidades": n_total,
        "con_dato": n_con,
        "pct": round(100.0 * n_con / n_total, 1) if n_total else 0.0,
    }


# --------------------------------------------------------------------------
# Métricas
# --------------------------------------------------------------------------


def _acumula(d: dict, clave: str, valor: float) -> None:
    """Acumula sin redondear: redondear en cada suma desplaza el total varios MW."""
    d[clave] = d.get(clave, 0.0) + valor


def potencia_instalada() -> dict:
    """Potencia instalada = todo lo que la fuente declara MENOS lo desmantelado.

    Ojo con la tentación de filtrar por `status='in_service'`: en esta fuente
    3.307 de 5.797 plantas (57 %) tienen `status='unknown'`, así que ese filtro
    deja la cifra en 44.524 MW cuando el parque español ronda los 124.000. El
    estado no sirve para recortar el total; sirve para desglosarlo."""
    feats = features("plantas.geojson")
    por_estado: dict[str, float] = {}
    por_tec: dict[str, float] = {}
    total, n = 0.0, 0
    for f in feats:
        p = f["properties"]
        mw = num(p.get("installed_capacity_mw")) or 0.0
        estado = p.get("status") or "sin_estado"
        _acumula(por_estado, estado, mw)
        if estado == "decommissioned":
            continue          # desmantelada: no está instalada hoy
        total += mw
        n += 1
        tec = p.get("technology_normalized") or p.get("technology_ree") or "sin_clasificar"
        _acumula(por_tec, tec, mw)
    valor = round(total, 1)
    solo_servicio = round(sum(v for k, v in por_estado.items() if k == "in_service"), 1)
    sin_estado = round(sum(v for k, v in por_estado.items() if k in ("unknown", "sin_estado")), 1)
    return {
        "clave": "potencia_instalada",
        "titulo": "Potencia eléctrica instalada (excluye desmanteladas)",
        "definicion": (
            "Suma de `installed_capacity_mw` de todas las plantas de la capa `plantas` MENOS "
            "las que la fuente marca como `decommissioned` (desmanteladas). Se incluyen "
            "`unknown` y `registered` porque la fuente no distingue si están operando: "
            f"{sin_estado} MW no tienen estado declarado. NO es la potencia «en servicio»: "
            "filtrar por `in_service` da una cifra parcial que no debe citarse como el parque."
        ),
        "unidad": "MW",
        "capa": "plantas",
        "valor": valor,
        "desglose": dict(sorted(((k, round(v, 1)) for k, v in por_estado.items()),
                                key=lambda x: -x[1])),
        "desglose_suma_al_valor": False,   # incluye `decommissioned`, que no suma
        "desglose_tecnologia": dict(sorted(((k, round(v, 1)) for k, v in por_tec.items()),
                                           key=lambda x: -x[1])),
        "cobertura": _cobertura(n, len(feats)),
        "nota": (
            f"Solo `in_service`: {solo_servicio} MW (no usar como total). "
            f"Sin estado declarado: {sin_estado} MW. Desmanteladas: "
            f"{round(sum(v for k, v in por_estado.items() if k == 'decommissioned'), 1)} MW."
        ),
    }


def potencia_por_provincia() -> dict:
    feats = features("plantas.geojson")
    por_prov: dict[str, float] = {}
    n = 0
    for f in feats:
        p = f["properties"]
        if (p.get("status") or "") == "decommissioned":
            continue
        mw = num(p.get("installed_capacity_mw")) or 0.0
        _acumula(por_prov, p.get("province") or "sin_provincia", mw)
        n += 1
    return {
        "clave": "potencia_por_provincia",
        "titulo": "Potencia instalada por provincia",
        "definicion": (
            "La misma potencia de `potencia_instalada` (excluye desmanteladas) agrupada por la "
            "provincia que declara la fuente en la capa `plantas`. El reparto geográfico es el "
            "de la fuente, no un punto-en-polígono recalculado."
        ),
        "unidad": "MW",
        "capa": "plantas",
        "valor": round(sum(por_prov.values()), 1),
        "desglose": dict(sorted(((k, round(v, 1)) for k, v in por_prov.items()),
                                key=lambda x: -x[1])),
        "desglose_suma_al_valor": True,
        "cobertura": _cobertura(n, len(feats)),
        "nota": "Coincide exactamente con `potencia_instalada`: si no, una de las dos miente.",
    }


def edar_capacidad() -> dict:
    feats = features("edar_unificado.geojson")
    valores = [v for v in (num(f["properties"].get("capacidad")) for f in feats) if v]
    por_prov: dict[str, float] = {}
    for f in feats:
        p = f["properties"]
        v = num(p.get("capacidad"))
        if not v:
            continue
        prov = p.get("provincia") or "sin_provincia"
        por_prov[prov] = round(por_prov.get(prov, 0.0) + v, 0)
    mediana = round(statistics.median(valores), 0) if valores else None
    return {
        "clave": "edar_capacidad",
        "titulo": "Capacidad declarada de las EDAR",
        "definicion": (
            "Sobre las depuradoras de la capa `edar` (IGN + I-ReWater + OSM unificadas): "
            "mediana y media de `capacidad` en habitantes-equivalentes, contando SOLO las "
            "que declaran capacidad. La media NO se extrapola al total de plantas: la "
            "cobertura es parcial y las que declaran son las grandes."
        ),
        "unidad": "hab-eq",
        "capa": "edar",
        "valor": mediana,
        "desglose": dict(sorted(por_prov.items(), key=lambda x: -x[1])),
        "desglose_suma_al_valor": False,   # el desglose es el TOTAL declarado, no la mediana
        "cobertura": _cobertura(len(valores), len(feats)),
        "nota": f"Media {round(statistics.mean(valores), 0) if valores else None} hab-eq; "
                "la mediana manda cuando la distribución es tan asimétrica.",
    }


METRICAS = {
    "potencia_instalada": potencia_instalada,
    "potencia_por_provincia": potencia_por_provincia,
    "edar_capacidad": edar_capacidad,
}


def evaluar(clave: str) -> dict:
    if clave not in METRICAS:
        raise KeyError(f"métrica desconocida: {clave} (hay: {', '.join(METRICAS)})")
    m = METRICAS[clave]()
    capa = catalogo().get(m["capa"]) or {}
    m["fuente"] = {
        "capa": m["capa"],
        "titulo": capa.get("titulo"),
        "organismo": capa.get("organismo"),
        "endpoint": capa.get("endpoint"),
        "licencia": (capa.get("licencia") or {}).get("nombre"),
        "licencia_url": (capa.get("licencia") or {}).get("url_terminos"),
        "fecha_dato": capa.get("fecha_dato"),
        "edad_dias": capa.get("edad_dias"),
        "caducado": capa.get("caducado"),
    }
    return m


def todas() -> list[dict]:
    return [evaluar(k) for k in METRICAS]


# --------------------------------------------------------------------------
# Prueba: propiedades que se rompen si alguien cambia el cálculo
# --------------------------------------------------------------------------


def probar() -> int:
    fallos = 0

    def check(nombre, ok, detalle=""):
        nonlocal fallos
        print(f"  {'OK  ' if ok else 'FALLO'} {nombre}" + (f" — {detalle}" if detalle else ""))
        if not ok:
            fallos += 1

    print("prueba de métricas")
    for clave in METRICAS:
        m = evaluar(clave)
        check(f"{clave}: devuelve un valor", m["valor"] is not None, str(m["valor"]))

        # El desglose tiene que sumar el total: si no, hay dos verdades.
        # Se comprueban TODOS los desgloses que declaran sumar (no solo el primero).
        for campo in ("desglose", "desglose_tecnologia"):
            d = m.get(campo) or {}
            if not d:
                continue
            suma = round(sum(d.values()), 1)
            if m.get("desglose_suma_al_valor", True):
                ok = abs(suma - m["valor"]) <= max(0.5, abs(m["valor"]) * 1e-3)
                check(f"{clave}: {campo} suma el total", ok, f"{suma} vs {m['valor']}")
            else:
                # No suma por definición (un desglose por estado incluye lo excluido):
                # lo que sí se exige es que el valor esté DENTRO del desglose.
                check(f"{clave}: {campo} acota el total", suma >= m["valor"] - 0.5,
                      f"desglose {suma} >= valor {m['valor']}")

        # El denominador es la capa publicada: si el catálogo dice otro número,
        # la métrica se está calculando sobre un fichero que ya no se sirve.
        capa = catalogo().get(m["capa"]) or {}
        publicado = capa.get("features")
        check(f"{clave}: el denominador es la capa servida",
              not publicado or publicado == m["cobertura"]["entidades"],
              f"catálogo {publicado} vs leído {m['cobertura']['entidades']}")

        check(f"{clave}: la cobertura tiene cifras",
              m["cobertura"]["con_dato"] <= m["cobertura"]["entidades"],
              f"{m['cobertura']['con_dato']}/{m['cobertura']['entidades']}")

    # Regresión del fallo real: la cifra que se citaba (154.651 MW) sumaba también
    # las plantas desmanteladas. Lo que tiene que cumplirse es que el total sea
    # EXACTAMENTE todo menos decommissioned, no «menos que el crudo».
    m = evaluar("potencia_instalada")
    feats = features("plantas.geojson")
    crudo = sum(num(f["properties"].get("installed_capacity_mw")) or 0 for f in feats)
    muertas = sum(num(f["properties"].get("installed_capacity_mw")) or 0 for f in feats
                  if (f["properties"].get("status") or "") == "decommissioned")
    esperado = round(crudo - muertas, 1)
    check("potencia_instalada: descuenta exactamente las desmanteladas",
          abs(m["valor"] - esperado) <= 0.5, f"{m['valor']} vs {esperado} (crudo {round(crudo, 1)})")
    check("potencia_instalada: el crudo sin filtrar NO es la métrica",
          abs(m["valor"] - crudo) > 1,
          f"crudo {round(crudo, 1)} != métrica {m['valor']}")

    # Las dos métricas de potencia comparten definición: tienen que cuadrar.
    a = evaluar("potencia_instalada")["valor"]
    b = evaluar("potencia_por_provincia")["valor"]
    check("las dos métricas de potencia cuadran", abs(a - b) <= 0.5, f"{a} vs {b}")

    print("prueba:", "VERDE" if not fallos else f"{fallos} fallos")
    return 0 if not fallos else 1


def main(argv: list[str]) -> int:
    if "--probar" in argv:
        return probar()
    if "--json" in argv:
        print(json.dumps(todas(), ensure_ascii=False, indent=1))
        return 0
    claves = [a for a in argv if not a.startswith("-")]
    if claves:
        for k in claves:
            print(json.dumps(evaluar(k), ensure_ascii=False, indent=1))
        return 0
    # --lista (por defecto): tabla legible
    for m in todas():
        f = m["fuente"]
        print(f"\n{m['clave']}  ·  {m['titulo']}")
        print(f"  valor      {m['valor']} {m['unidad']}  (cobertura "
              f"{m['cobertura']['con_dato']}/{m['cobertura']['entidades']} = "
              f"{m['cobertura']['pct']} %)")
        print(f"  definicion {m['definicion']}")
        print(f"  fuente     {f['organismo']} · {f['titulo']} — {f['endpoint']}")
        print(f"  licencia   {f['licencia']} — {f['licencia_url']}")
        print(f"  dato de    {f['fecha_dato']} ({f['edad_dias']} días"
              f"{', CADUCADO' if f['caducado'] else ''})")
        print(f"  nota       {m['nota']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
