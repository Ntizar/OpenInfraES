#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compila `gantt-y-costes.md` a PDF (ReportLab, paleta Aurora v10.10.0).

Reusa el motor de `build_pdf.py`: fuentes DejaVu, estilos, parser markdown,
`PlanDoc` (índice + outline) y `Render`. Índice estático en dos pasadas:
las páginas impresas salen del outline, y se itera hasta que coincide.

Uso:  ~/.hermes/cache/scratch/pdfenv/bin/python build_gantt.py
"""
import importlib.util
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bp", HERE / "build_pdf.py")
BP = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BP)

from reportlab.platypus import (PageTemplate, Frame, Spacer, Paragraph, PageBreak,
                                NextPageTemplate, HRFlowable, KeepTogether, Image)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle

OUT = HERE / "gantt-y-costes.pdf"
SRC = HERE / "gantt-y-costes.md"
ANCHO = A4[0] - BP.AP.MARGEN_IZQ - BP.AP.MARGEN_DER
FECHA = "6 de diciembre de 2026"
TITULO = "Plan Renovable 2035"
SUBTITULO = "qué hay que hacer, cuándo y cuánto cuesta"

# Imágenes de la figura-gantt
FIG_GANTT_DIR = HERE / "figuras-gantt-costes"

# --------------------------------------------------------------------------
# Páginas
# --------------------------------------------------------------------------
def cover_draw(canv, doc):
    # Usar la portada del build principal (ya tiene Aurora)
    cover_draw_simple(canv, doc)


def cover_draw_simple(canv, doc):
    """Portada Aurora para el gantt."""
    canv.saveState()
    W, H = A4

    # Banda azul más alta para el gantt
    canv.setFillColor(BP.AZUL)
    canv.rect(0, H - 155 * mm, W, 155 * mm, stroke=0, fill=1)

    # Filete naranja
    canv.setFillColor(BP.ACENTO)
    canv.rect(0, H - 157 * mm, W, 3 * mm, stroke=0, fill=1)

    # Marca
    canv.setFillColor(colors.white)
    canv.setFont("DejaVu-Bold", 10)
    canv.drawString(22 * mm, H - 36 * mm, "OPENINFRAES · PLAN RENOVABLE 2035")
    canv.setFillColor(BP.AZUL_TINT)
    canv.setFont("DejaVu", 8.5)
    canv.drawRightString(W - 22 * mm, H - 36 * mm, FECHA)

    # Título principal
    canv.setFillColor(colors.white)
    canv.setFont("DejaVu-Bold", 32)
    canv.drawString(22 * mm, H - 72 * mm, TITULO)

    # Subtítulo
    canv.setFont("DejaVu", 14)
    canv.drawString(22 * mm, H - 86 * mm, SUBTITULO)

    # Descripción
    canv.setFillColor(BP.AZUL_TINT)
    canv.setFont("DejaVu", 10.5)
    canv.drawString(22 * mm, H - 102 * mm,
                    "Gantt 2026-2040 · costes para empresas y personas · coste de no hacer nada")
    canv.drawString(22 * mm, H - 111 * mm,
                    "Documento sencillo para quien decide · cifras etiquetadas [MEDIDO] / [MODELO]")

    # Fecha
    canv.setFillColor(colors.white)
    canv.setFont("DejaVu", 12)
    canv.drawString(22 * mm, H - 128 * mm, FECHA)

    # Separador
    y = H - 170 * mm
    canv.setStrokeColor(BP.LINEA)
    canv.setLineWidth(0.5)
    canv.line(22 * mm, y, W - 22 * mm, y)

    # Notas al pie (sin "borrador")
    canv.setFillColor(colors.HexColor("#4b5563"))
    canv.setFont("DejaVu", 8)
    canv.drawString(22 * mm, 38 * mm,
                    "Todas las cifras llevan fuente o etiqueta [MEDIDO] / [MODELO]. Nada es «oficial».")
    canv.setFillColor(BP.ACENTO_OSC)
    canv.setFont("DejaVu-Bold", 8)
    canv.drawString(22 * mm, 33 * mm,
                    "Antes de comprometer dinero: validar con datos horarios reales y estudio de red de REE.")

    canv.restoreState()


def body_draw(canv, doc):
    """Pie/cabecera: estilo del build principal."""
    BP.on_body(canv, doc)


class GanttDoc(BP.PlanDoc):
    def __init__(self, filename, **kw):
        super().__init__(filename, final=False, **kw)
        try:
            self.title = f"{TITULO} — {SUBTITULO}"
            self.author = "OpenInfraES"
            self.subject = "Plan renovable 2035: Gantt, plazos y costes"
        except Exception:
            pass


# --------------------------------------------------------------------------
# Contenido
# --------------------------------------------------------------------------
IMG_RE = re.compile(r"^!\[(.*?)\]\((.*?)\)\s*$")


def preparar_imagenes(texto):
    """Convierte las líneas ![alt](ruta) en marcadores de párrafo."""
    out = []
    for ln in texto.split("\n"):
        m = IMG_RE.match(ln.strip())
        if m:
            out.append(f"@@IMG|{m.group(2)}|{m.group(1)}@@")
        else:
            out.append(ln)
    return "\n".join(out)


def ensamblar(R, indice):
    s = R.story
    # portada (dibujada por cover_draw)
    s.append(NextPageTemplate("body"))
    s.append(PageBreak())

    # índice
    s.append(Paragraph("Índice", BP.EST["h1"]))
    s.append(HRFlowable(width="100%", thickness=1.1, color=BP.AZUL,
                        spaceBefore=1, spaceAfter=9))
    if indice:
        toc = TableOfContents()
        toc.levelStyles = [BP.EST["toc0"], BP.EST["toc1"], BP.EST["toc2"]]
        toc.dotsMinLevel = 0
        toc.addEntries([(n, t, p, None) for n, t, p in indice])
    else:
        toc = TableOfContents()
        toc.levelStyles = [BP.EST["toc0"], BP.EST["toc1"]]
        toc.dotsMinLevel = 0
    s.append(toc)
    s.append(PageBreak())

    # cuerpo
    texto = SRC.read_text(encoding="utf-8")
    texto = preparar_imagenes(texto)
    for b in BP.parse_md(texto):
        if b[0] == "h":
            if b[1] == 1:
                continue  # el título va en la portada
            R.h(b[1] - 1, b[2])
        elif b[0] == "p":
            txt = b[1]
            if txt.startswith("@@IMG|"):
                _, ruta, pie = txt.split("|", 2)
                pie = pie.rstrip("@")  # Eliminar los @@ finales del marcador
                ruta = (HERE / ruta).resolve()
                if ruta.exists():
                    # Insertar la imagen como flowable
                    from PIL import Image as PILImage
                    iw, ih = PILImage.open(str(ruta)).size
                    alto = ANCHO * ih / iw
                    max_alto = 118 * mm
                    ancho = ANCHO
                    if alto > max_alto:
                        ancho = max_alto * iw / ih
                        alto = max_alto
                    img = Image(str(ruta), width=ancho, height=alto)
                    cap = BP.Paragraph(
                        f"<b>Figura {R.fig_n+1}.</b> {BP.inline(pie)}",
                        BP.EST["caption"])
                    R.story.append(KeepTogether([Spacer(1, 4), img, cap]))
                    R.fig_n += 1
                else:
                    print(f"  ! figura no encontrada: {ruta}")
            else:
                R.p(txt)
        else:
            R.bloques([b], offset=0)


def compilar(indice):
    doc = GanttDoc(str(OUT))
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[Frame(BP.AP.MARGEN_IZQ, BP.AP.MARGEN_ABA,
                                               A4[0] - BP.AP.MARGEN_IZQ - BP.AP.MARGEN_DER,
                                               A4[1] - BP.AP.MARGEN_ARR - BP.AP.MARGEN_ABA,
                                               id="cf", leftPadding=0, rightPadding=0,
                                               topPadding=0, bottomPadding=0)],
                     onPage=cover_draw),
        PageTemplate(id="body", frames=[Frame(BP.AP.MARGEN_IZQ, BP.AP.MARGEN_ABA,
                                              A4[0] - BP.AP.MARGEN_IZQ - BP.AP.MARGEN_DER,
                                              A4[1] - BP.AP.MARGEN_ARR - BP.AP.MARGEN_ABA,
                                              id="bf", leftPadding=0, rightPadding=0,
                                              topPadding=0, bottomPadding=0)],
                     onPage=body_draw),
    ])

    R = BP.Render(ANCHO)
    R.figuras = {}
    ensamblar(R, indice)

    doc.multiBuild(R.story)
    return len(R.story)


def _outline():
    """(nivel, titulo, pagina) del outline del PDF ya compilado."""
    import pymupdf as pymupdf_mod
    d = pymupdf_mod.open(str(OUT))
    entradas = [(l, t, p) for l, t, p in d.get_toc()]
    d.close()
    return entradas


def main():
    import pymupdf as _pm

    if not os.path.exists(OUT):
        compilar(None)

    paginas = [(l - 1, t, 0) for l, t, p in _outline()]  # páginas dummy
    convergio = False
    for intento in range(1, 5):
        print(f"· Compilando gantt (índice estático, intento {intento}, {len(paginas)} entradas)…")
        compilar(paginas)
        outline = _outline()
        nuevas = [(l - 1, t, p) for l, t, p in outline]
        if nuevas == paginas:
            convergio = True
            print(f"· ✅ Índice estable: {len(outline)} entradas coinciden con el outline.")
            break
        paginas = nuevas

    if not convergio:
        print("· ⚠️ El índice no convergió en 4 intentos.")

    print(f"· Hecho: {OUT}")
    print(f"· Tamaño: {os.path.getsize(OUT) / 1024:.1f} KB")

    # Post-build: barrido de cadenas prohibidas
    try:
        d = _pm.open(str(OUT))
        txt = " ".join(p.get_text() for p in d)
        mal = BP.BARRIDO(txt)
        if mal:
            print("  ⚠️ BARRIDO: cadenas prohibidas encontradas:")
            for c, n in mal:
                print(f"     {c:30s} {n}")
        else:
            print("  ✅ BARRIDO: 0 cadenas prohibidas")
    except ImportError:
        print("  (pymupdf no disponible — barrido saltado)")


if __name__ == "__main__":
    main()