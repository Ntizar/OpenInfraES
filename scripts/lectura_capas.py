"""Lector del literal CAPAS compartido por los publicadores. No ejecuta JavaScript.

Admite objetos con claves simples, cadenas, comentarios y expresiones anidadas.
El formato no admite literales de expresión regular ni plantillas anidadas.
"""
import json
import re
from dataclasses import dataclass

_TOKEN = re.compile(
    r'''//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|'''
    + r'`(?:\\.|[^`\\])*`'
    + r'|[a-zA-Z_$][\w$]*|[^\s]'
)
_PARES = {"{": "}", "[": "]", "(": ")"}


@dataclass
class Inventario:
    filas: list[dict]
    intervalos: list[tuple[int, int]]
    cierre: int
    coma_final: bool


def leer_inventario(html):
    """Devuelve propiedades del primer nivel y la posición segura para insertar."""
    inicio = html.index("const CAPAS = [") + len("const CAPAS = [")
    filas, intervalos, pila = [], [], []
    espera_fila = True
    for m in _TOKEN.finditer(html, inicio):
        t = m.group()
        if t.startswith(("//", "/*")):
            continue
        if not pila:
            if t == "]":
                return Inventario(filas, intervalos, m.start(), bool(filas) and espera_fila)
            if t == "," and not espera_fila:
                espera_fila = True
                continue
            if t != "{" or not espera_fila:
                raise ValueError(f"Se esperaba una capa o separador en posición {m.start()}")
            comienzo = m.start()
            fila = {}
            clave = None
            fase = "clave"
            espera_fila = False
        elif len(pila) == 1 and t in (",", "}"):
            clave = None
            fase = "clave"
        elif len(pila) == 1:
            if fase == "clave":
                clave = t.strip('"')
                fase = "dos_puntos"
            elif fase == "dos_puntos" and t == ":":
                fase = "valor"
            elif fase == "valor":
                if clave in ("id", "grupo", "tipo", "label", "fichero", "carpeta", "subgrupo", "busqueda") and t.startswith('"'):
                    fila[clave] = json.loads(t)
                elif clave in ("on", "colorPorEscala"):
                    fila[clave] = t == "true"
                elif clave in ("servicioArcgis", "filtro", "colorCampo"):
                    fila[clave] = True
                fase = "expresion"
        if t in _PARES:
            pila.append(_PARES[t])
        elif t in ("}", "]", ")"):
            if not pila or pila.pop() != t:
                raise ValueError(f"Cierre inesperado en posición {m.start()}")
            if not pila:
                if not isinstance(fila.get("id"), str) or not fila["id"]:
                    raise ValueError(f"Capa sin id en posición {m.start()}")
                filas.append(fila)
                intervalos.append((comienzo, m.end()))
    raise ValueError("CAPAS sin cierre")


def insertar(html, inventario, objetos):
    """Conservar el resto del HTML y comprobar las altas antes de escribir."""
    if not objetos:
        return html
    pos = inventario.cierre
    separador = "," if inventario.filas and not inventario.coma_final else ""
    nuevo = html[:pos] + separador + "\n" + ",\n".join(objetos) + "\n" + html[pos:]
    filas = leer_inventario(nuevo).filas
    if (filas[:len(inventario.filas)] != inventario.filas
            or len(filas) != len(inventario.filas) + len(objetos)
            or len({c["id"] for c in filas}) != len(filas)):
        raise ValueError("La inserción altera capas anteriores o duplica identificadores")
    return nuevo
