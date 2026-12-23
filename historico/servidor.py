#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Servidor MCP de solo lectura para la serie histórica de aforos de la DGC.

Se apoya en `historico/consultas.py` (lo mismo que usa el visor y el MCP federado de
OpenInfraES, que también expone estas consultas como es.aforos.*).

    pip install mcp
    python3 historico/servidor.py          # stdio
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import consultas  # noqa: E402


def buscar_aforos(texto: str = '', provincia: str = '', clase: str = '', pagina: int = 1) -> dict:
    """Busca estaciones de aforo de la DGC por código, carretera, localidad o provincia."""
    return consultas.buscar(texto, provincia=provincia or None, clase=clase or None,
                            pagina=max(1, int(pagina or 1)))


def serie_aforo(codigo: str, desde: int = 1960, hasta: int = 2100) -> dict:
    """Serie de una estación: año, IMD, ligeros, pesados, % pesados, días de aforo, % de
    funcionamiento, edición que lo publica y enlace a la página del PDF oficial."""
    return consultas.serie_estacion(codigo, int(desde), int(hasta))


def comparar_aforos(codigos, desde: int = 1960, hasta: int = 2100, indicador: str = 'imd') -> dict:
    """Compara estaciones en un periodo sin recalcular totales: variación entre el primer y el
    último año con valor válido (excluye ceros anómalos)."""
    if isinstance(codigos, str):
        codigos = [c.strip() for c in codigos.split(',') if c.strip()]
    return consultas.comparar(codigos, int(desde), int(hasta), indicador)


def cobertura_aforos(anio: int | None = None) -> dict:
    """Cobertura real por año (estaciones, provincias, % del máximo y reparto provincial)."""
    return consultas.cobertura_anual(None if anio in (None, '') else int(anio))


def conflictos_aforos(codigo: str) -> dict:
    """Años de una estación con versiones distintas entre ediciones (p. ej. días de aforo)."""
    est = consultas.estacion(codigo)
    if not est:
        raise ValueError('Código desconocido: %r' % codigo)
    return {'codigo': est['id'], 'conflictos': consultas.conflictos(codigo)}


HERRAMIENTAS = [buscar_aforos, serie_aforo, comparar_aforos, cobertura_aforos, conflictos_aforos]


if __name__ == '__main__':
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError:
        print('Falta el SDK de MCP: pip install mcp', file=sys.stderr)
        if '--json' in sys.argv:
            print(json.dumps(serie_aforo('A-15-1', 2000, 2022), ensure_ascii=False)[:400])
            raise SystemExit(0)
        raise SystemExit(2)
    app = FastMCP('OpenInfraES Aforos DGC')
    for fn in HERRAMIENTAS:
        app.tool()(fn)
    app.run(transport='stdio')
