#!/usr/bin/env python3
"""verificar_compilado.py — Verificación FINAL sobre el PDF compilado (no el markdown).

Uso:  python verificar_compilado.py <pdf> [<pdf2> ...]

Comprueba (criterio de entrega):
  1. Cero cadenas de proceso — con LÍMITES DE PALABRA (para no dar falsos positivos
     como «independiente del clima» ⊃ «pendiente de»): nombre del lector, jerga de
     herramienta (skill, workstream, MCP), estado del trabajo («pendiente de»,
     «se está evaluando»), marcadores de plantilla (@@, {{}}, TODO), IDs de worker.
  2. Índice impreso == outline, entrada por entrada (por coordenadas: la página de
     cada entrada es el número más a la derecha de su renglón visual).
  3. Figuras presentes (imágenes raster + drawings vectoriales).

Sale 0 si todo OK, 1 si hay fallos.
"""
import sys, re
try:
    import pymupdf as fitz
except ImportError:
    import fitz  # pymupdf

# (patrón, etiqueta). Límites de palabra \b para evitar falsos positivos.
PROHIBIDAS = [
    (r'(?i)\bDavid\b',         'nombre del lector (David)'),
    (r'(?i)\bLeo\b',           'nombre del coordinador (Leo)'),
    (r'(?i)\bskill\b',         'jerga "skill"'),
    (r'(?i)\bworkstream\b',    'jerga "workstream"'),
    (r'(?i)\bMCP\b',           'jerga "MCP"'),
    (r'(?i)\bpendiente de\b',  'estado de trabajo "pendiente de"'),
    (r'(?i)\ben revisión\b',   'estado "en revisión"'),
    (r'(?i)\bsin commitear\b', 'estado "sin commitear"'),
    (r'(?i)\bpliego\b',        'jerga "pliego"'),
    (r'\bW\d{2}\b',            'ID de worker (W##)'),         # mayúsculas: los IDs son W18…
    (r'(?i)\bscratch\b',       'ruta scratch'),
    (r'@@',                    'marcador de plantilla @@'),
    (r'\bTODO\b',              'marcador TODO'),              # MAYÚSCULAS: «todo» es palabra española
    (r'\{\{[^}]*\}\}',         'plantilla {{}}'),
    (r'%s\b',                  'placeholder %s'),
]

def lineas_pagina(page):
    """Renglones visuales como texto (vía dict: blocks>lines>spans)."""
    out = []
    for block in page.get_text("dict").get("blocks", []):
        for line in block.get("lines", []):
            txt = "".join(s["text"] for s in line.get("spans", []))
            if txt.strip():
                out.append(txt)
    return out

def norm(s):
    s = re.sub(r'^[\d]+(?:\.[\d]+)*\.?\s*', '', s)   # quita numeración inicial "1.2.3 "
    s = re.sub(r'\s+', ' ', s).strip()
    return s.lower()

def verificar(pdf):
    doc = fitz.open(pdf)
    fallos = []
    print(f"\n{'='*66}\nPDF: {pdf}\nPáginas: {doc.page_count}\n{'='*66}")

    # --- 1. Cadenas de proceso ---
    full = "\n".join(ln for p in doc for ln in lineas_pagina(p))
    print("\n[1] Cadenas de proceso (deben ser CERO):")
    for pat, name in PROHIBIDAS:
        hits = re.findall(pat, full)
        if hits:
            fallos.append(f"cadena de proceso {name}: {len(hits)}x")
            print(f"   ❌ {name} /{pat}/: {len(hits)}x  ej={hits[:3]}")
        else:
            print(f"   ✅ {name}: 0")

    # --- 2. Outline ---
    toc = doc.get_toc()
    print(f"\n[2] Outline: {len(toc)} entradas")

    # --- 3. Figuras ---
    imgs = sum(len(p.get_images(full=True)) for p in doc)
    draw = sum(len(p.get_drawings()) for p in doc)
    print(f"\n[3] Figuras: {imgs} imágenes raster · {draw} drawings vectoriales")
    if imgs == 0 and draw == 0:
        fallos.append("sin figuras")

    # --- 4. Índice impreso == outline (por coordenadas) ---
    # Recolecta todos los renglones visuales con su página.
    renglones = []
    for pi, p in enumerate(doc):
        for ln in lineas_pagina(p):
            renglones.append((pi + 1, ln))
    print(f"\n[4] Índice impreso == outline:")
    matched, mism = 0, []
    for level, title, apage in toc:
        nt = norm(title)
        if not nt:
            matched += 1
            continue
        found = False
        for pno, ln in renglones:
            m = re.search(r'(\d{1,4})\s*$', ln)
            if not m or int(m.group(1)) != apage:
                continue
            # quita el número final y los puntos de relleno → cuerpo del título
            body = re.sub(r'[.\s]*\d{1,4}\s*$', '', ln)
            body = re.sub(r'\.{2,}', ' ', body)
            nb = norm(body)
            if nt[:24] in nb or nb[:24] in nt:
                found = True
                break
        if found:
            matched += 1
        else:
            mism.append((level, title, apage))
    print(f"   Entradas casadas en el índice impreso: {matched}/{len(toc)}")
    if mism:
        fallos.append(f"índice≠outline en {len(mism)} entradas")
        print(f"   ❌ Sin casar ({len(mism)}):")
        for level, title, apage in mism[:12]:
            print(f"      [{'H'*level}] {title} → p{apage}")
    else:
        print(f"   ✅ Índice impreso == outline (todas las {len(toc)} entradas)")

    # --- Veredicto ---
    print(f"\n{'-'*66}")
    if fallos:
        print(f"❌ FALLOS ({len(fallos)}): " + " · ".join(fallos))
        return 1
    print("✅ PDF verificado: cero cadenas de proceso · índice==outline · figuras presentes.")
    return 0

if __name__ == "__main__":
    pdfs = sys.argv[1:] or ["test_2050.pdf"]
    rc = 0
    for pdf in pdfs:
        rc |= verificar(pdf)
    sys.exit(rc)