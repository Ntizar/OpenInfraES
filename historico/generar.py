#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regenera el histórico de aforos en un solo paso: extraer + normalizar.

    python3 historico/generar.py                 # extrae lo pendiente y regenera datos/
    python3 historico/generar.py --solo <id>     # un documento concreto y regenera
    python3 historico/generar.py --resumen       # qué fuentes hay y en qué estado, sin red

Es idempotente: si la caché de `historico/crudo/` está al día no descarga nada y
la salida de `historico/datos/` es la misma byte a byte.
"""
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def corre(script, *args):
    print(f'\n== {script} {" ".join(args)}'.rstrip(), flush=True)
    r = subprocess.run([PY, os.path.join(AQUI, script), *args])
    if r.returncode not in (0,):
        return r.returncode
    return 0


def main(argv):
    extraer = [a for a in argv if a != '--no-normalizar']
    if '--resumen' in argv:
        return corre('extraer.py', '--resumen')
    rc = corre('extraer.py', *extraer) if extraer else corre('extraer.py')
    if rc:
        return rc
    if '--no-normalizar' in argv:
        return 0
    return corre('normalizar.py')


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
