"""Lectura de PDF cuyo texto usa fuentes Identity-H sin tabla ToUnicode.

Algunos informes oficiales (anejos de estudios informativos) incrustan subconjuntos de
Arial con los glifos renombrados y sin `ToUnicode`: la extracción normal devuelve
caracteres de control. Aquí se reconstruye la correspondencia glifo → carácter comparando
el contorno vectorial de cada glifo con el de un PDF de la misma familia que sí trae
`ToUnicode` (los boletines de la DGC los traen). Es determinista y no usa OCR.

Requiere `fonttools`. Si falta, el módulo lo dice y quien lo use debe saltarse el documento.
"""
import hashlib
import logging
import io
import re

from pypdf import PdfReader, _configuration

LECTORES = {}
logging.getLogger('fontTools').setLevel(logging.ERROR)


def lector(ruta):
    """PdfReader con el límite de profundidad del árbol de páginas levantado."""
    if ruta not in LECTORES:
        try:
            _configuration.overwrite_configuration(page_tree_maximum_depth=500000)
        except AttributeError:  # pypdf sin este ajuste
            pass
        LECTORES[ruta] = PdfReader(ruta)
    return LECTORES[ruta]


def _fuentes_info(font_obj):
    """(base, bytes FontFile2, ToUnicode|None) o None si no es TrueType incrustado."""
    f = font_obj.get_object()
    if '/DescendantFonts' in f:
        df = f['/DescendantFonts'][0].get_object()
    else:
        df = f
    base = str(df.get('/BaseFont', f.get('/BaseFont', ''))).split('+')[-1]
    fd = df.get('/FontDescriptor')
    if not fd:
        return None
    fd = fd.get_object()
    claves = [k for k in fd if k.startswith('/FontFile2')]
    if not claves:
        return None
    tu = f.get('/ToUnicode')
    return base, fd[claves[0]].get_object().get_data(), (tu.get_object().get_data() if tu else None)


def _tounicode(datos):
    salida = {}
    texto = datos.decode('latin1')
    for a, b, u in re.findall(r'<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>', texto):
        if int(a, 16) == int(b, 16):
            salida[int(a, 16)] = chr(int(u, 16))
    return salida


def _huella(conjunto_glifos, nombre, upem):
    from fontTools.pens.recordingPen import RecordingPen
    lapiz = RecordingPen()
    conjunto_glifos[nombre].draw(lapiz)
    puntos = []
    for _, args in lapiz.value:
        for p in args:
            if isinstance(p, tuple):
                puntos.append((round(p[0] * 1000 / upem), round(p[1] * 1000 / upem)))
    if not puntos:
        return None
    xs = [p[0] for p in puntos]
    ys = [p[1] for p in puntos]
    return (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)), tuple(puntos)


def mapa_referencia(ruta_pdf, paginas=60):
    """familia -> {(caja, contorno): carácter} usando fuentes con ToUnicode."""
    from fontTools.ttLib import TTFont
    lector_pdf = lector(ruta_pdf)
    refs = {}
    for i in range(min(paginas, len(lector_pdf.pages))):
        fuentes = lector_pdf.pages[i].get('/Resources', {}).get('/Font', {})
        for _, obj in fuentes.items():
            info = _fuentes_info(obj)
            if not info or not info[2]:
                continue
            base, datos, tu = info
            tt = TTFont(io.BytesIO(datos))
            upem = tt['head'].unitsPerEm
            gs = tt.getGlyphSet()
            cmap = _tounicode(tu)
            tabla = refs.setdefault(base, {})
            for nombre in tt.getGlyphOrder():
                m = re.fullmatch(r'uni([0-9A-F]{4})', nombre)
                if not m:
                    continue
                codigo = int(m.group(1), 16) - 0xF000
                caracter = cmap.get(codigo) or (chr(int(m.group(1), 16)) if int(m.group(1), 16) < 0xF000 else None)
                if caracter is None:
                    continue
                h = _huella(gs, nombre, upem)
                if h:
                    tabla.setdefault(h[0], []).append((h[1], caracter))
    return refs


def tablas_pagina(lector_pdf, indice, refs):
    """{familia: {gid: carácter}} para las fuentes sin ToUnicode de una página."""
    from fontTools.ttLib import TTFont
    fuentes = lector_pdf.pages[indice].get('/Resources', {}).get('/Font', {})
    salida = {}
    for _, obj in fuentes.items():
        info = _fuentes_info(obj)
        if not info or info[2]:
            continue
        base, datos, _ = info
        tt = TTFont(io.BytesIO(datos))
        upem = tt['head'].unitsPerEm
        gs = tt.getGlyphSet()
        candidatos = refs.get(base, {})
        tabla = {}
        for gid, nombre in enumerate(tt.getGlyphOrder()):
            h = _huella(gs, nombre, upem)
            if not h:
                continue
            for contorno, caracter in candidatos.get(h[0], []):
                if contorno == h[1]:
                    tabla[gid] = caracter
                    break
        salida[base] = tabla
    return salida


def texto_decodificado(ruta_pdf, paginas=None, refs=None, cache=None):
    """Reconstruye el texto por líneas de un PDF con fuentes sin ToUnicode.

    Devuelve {pagina(1-based): [líneas]}. Cada fragmento de texto del content stream se
    toma como una celda; los fragmentos de la misma línea (misma coordenada) se unen.
    `cache` es un dict opcional para no recalcular las tablas de glifos entre pasadas.
    """
    lector_pdf = lector(ruta_pdf)
    total = len(lector_pdf.pages)
    indices = range(total) if paginas is None else [p - 1 for p in paginas if 0 < p <= total]
    salida = {}
    for i in indices:
        firma = []
        for f in lector_pdf.pages[i].get('/Resources', {}).get('/Font', {}).values():
            info = _fuentes_info(f)
            if info:
                firma.append((info[0] + str(len(info[1])) + hashlib.sha1(info[1]).hexdigest()).encode())
        claves = hashlib.sha1(b'|'.join(sorted(firma))).hexdigest()
        if cache is not None and claves in cache:
            tablas = cache[claves]
        else:
            tablas = tablas_pagina(lector_pdf, i, refs or {})
            if cache is not None:
                cache[claves] = tablas
        piezas = []

        def visitante(texto, cm, tm, fuente, tam):
            if not texto.strip():
                return
            base = str(fuente.get('/BaseFont', '')).split('+')[-1] if fuente else None
            tabla = tablas.get(base, {})
            dec = ''.join(tabla.get(ord(c), c) for c in texto)
            piezas.append((round(tm[4], 1), round(tm[5], 1), dec))

        lector_pdf.pages[i].extract_text(visitor_text=visitante)
        # En estos informes la página va girada: cada fila de la tabla es un fragmento con
        # su propia coordenada x y el texto avanza en y. Se agrupa por x (la «fila»).
        lineas = {}
        for x, y, dec in piezas:
            lineas.setdefault(round(x), []).append((y, dec))
        texto_pagina = []
        for x in sorted(lineas, reverse=True):
            partes = sorted(lineas[x], key=lambda p: -p[0])
            texto_pagina.append(''.join(p[1] for p in partes))
        salida[i + 1] = texto_pagina
    return salida
