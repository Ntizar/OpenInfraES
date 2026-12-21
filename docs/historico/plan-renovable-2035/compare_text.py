#!/usr/bin/env python3
"""Compara extracción de texto de PDFs antes/después (solo maquetación debe cambiar)."""
import sys
import re
import pymupdf

def extract_text(path):
    d = pymupdf.open(path)
    return " ".join(p.get_text() for p in d)

def normalize(t):
    """Normaliza whitespace y compara solo palabras."""
    t = re.sub(r'\s+', ' ', t)
    # Ignorar números de página y cabeceras/pies
    return t

def diff_words(a, b):
    wa = set(normalize(a).split())
    wb = set(normalize(b).split())
    solo_a = wa - wb
    solo_b = wb - wa
    return solo_a, solo_b

pairs = [
    ("backup-antes-aurora/plan-renovable-2035.pdf", "plan-renovable-2035.pdf"),
    ("backup-antes-aurora/informe-sencillo.pdf", "informe-sencillo.pdf"),
    ("backup-antes-aurora/gantt-y-costes.pdf", "gantt-y-costes.pdf"),
]

for old, new in pairs:
    try:
        t_old = extract_text(old)
        t_new = extract_text(new)
        solo_a, solo_b = diff_words(t_old, t_new)
        print(f"=== {old.split('/')[-1]} ===")
        print(f"  Palabras solo en ANTES: {len(solo_a)}")
        if solo_a:
            print(f"    Ejemplos: {list(solo_a)[:10]}")
        print(f"  Palabras solo en AHORA: {len(solo_b)}")
        if solo_b:
            print(f"    Ejemplos: {list(solo_b)[:10]}")
        print()
    except Exception as e:
        print(f"=== {old} === ERROR: {e}")