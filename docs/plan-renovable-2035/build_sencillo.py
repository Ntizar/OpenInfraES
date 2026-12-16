#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compila `informe-sencillo.md` a PDF (ReportLab, paleta Aurora v10.10.0).

Reusa el motor de `build_pdf.py`: fuentes DejaVu, estilos, parser markdown,
`PlanDoc` (índice + outline) y `Render`. Índice estático en dos pasadas:
las páginas impresas salen del outline, y se itera hasta que coincide.

Uso:  ~/.hermes/cache/scratch/pdfenv/bin/python build_sencillo.py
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
                                NextPageTemplate, HRFlowable, KeepTogether)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle

OUT = HERE / "informe-sencillo.pdf"
SRC = HERE / "informe-sencillo.md"
ANCHO = A4[0] - 40 * mm
FECHA = "6 de diciembre de 2026"
TITULO = "Plan Renovable 2035"
SUBTITULO = "El problema, las soluciones y lo que cuesta"


# --------------------------------------------------------------------------
# Páginas
# --------------------------------------------------------------------------
def cover_draw(canv, doc):
    canv.saveState()
    W, H = A4
    canv.setFillColor(BP.AZUL)
    canv.rect(0, H - 150 * mm, W, 150 * mm, stroke=0, fill=1)
    canv.setFillColor(BP.ACENTO)
    canv.rect(0, H - 153 * mm, W, 3 * mm, stroke=0, fill=1)
    canv.setFillColor(colors.white)
    canv.setFont("DejaVu-Bold", 32)
    canv.drawString(22 * mm, H - 72 * mm, TITULO)
    canv.setFont("DejaVu", 15)
    canv.drawString(22 * mm, H - 86 * mm, SUBTITULO)
    canv.setFillColor(BP.AZUL_TINT)
    canv.setFont("DejaVu", 10)
    canv.drawString(22 * mm, H - 102 * mm, "Gantt 2026-2040 · costes para empresas y personas · coste de no hacer nada")
    canv.drawString(22 * mm, H - 111 * mm, "Documento sencillo para quien decide · cifras etiquetadas [MEDIDO] / [MODELO]")
    canv.setFillColor(colors.white)
    canv.setFont("DejaVu", 11)
    canv.drawString(22 * mm, H - 130 * mm, FECHA)
    canv.restoreState()


def body_draw(canv, doc):
    canv.saveState()
    W, H = A4
    canv.setFont("DejaVu", 7.2)
    canv.setFillColor(BP.GRIS_500)
    canv.drawString(BP.AP.MARGEN_IZQ, H - BP.AP.MARGEN_ARR + 6 * mm, "%s · %s" % (TITULO, SUBTITULO))
    canv.drawRightString(W - BP.AP.MARGEN_DER, H - BP.AP.MARGEN_ARR + 6 * mm, FECHA)
    canv.setStrokeColor(BP.LINEA)
    canv.setLineWidth(0.4)
    canv.line(BP.AP.MARGEN_IZQ, H - BP.AP.MARGEN_ARR + 3 * mm, W - BP.AP.MARGEN_DER, H - BP.AP.MARGEN_ARR + 3 * mm)
    canv.setFont("DejaVu", 8)
    canv.setFillColor(BP.GRIS_600)
    canv.drawCentredString(W / 2, BP.AP.MARGEN_ABA - 8 * mm, "— %d —" % doc.page)
    canv.restoreState()


class SencilloDoc(BP.PlanDoc):
    def __init__(self, filename, **kw):
        super().__init__(filename, final=False, **kw)
        try:
            self.title = "%s — %s" % (TITULO, SUBTITULO)
            self.author = "OpenInfraES"
            self.subject = "Plan renovable 2035: problema, soluciones, Gantt y costes"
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
            out.append("@@IMG|%s|%s@@" % (m.group(2), m.group(1)))
        else:
            out.append(ln)
    return "\n".join(out)


def ensamblar(R, doc, indice):
    s = R.story
    # portada (dibujada por cover_draw)
    s.append(Spacer(1, 1))
    s.append(NextPageTemplate("body"))
    s.append(PageBreak())

    # índice
    s.append(Paragraph("Índice", BP.EST["h1"]))
    s.append(HRFlowable(width="100%", thickness=1.1, color=BP.AZUL, spaceBefore=1, spaceAfter=9))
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
                continue                      # el título va en la portada
            R.h(b[1] - 1, b[2])
        elif b[0] == "p":
            txt = b[1]
            if txt.startswith("@@IMG|"):
                _, ruta, pie = txt.split("|", 2)
                pie = pie.rstrip("@")  # Eliminar los @@ finales del marcador
                ruta = (HERE / ruta).resolve()
                if ruta.exists():
                    R.figura_por_ruta(ruta, pie)
                else:
                    print("  ! figura no encontrada:", ruta)
            else:
                R.p(txt)
        else:
            R.bloques([b], offset=0)


def compilar(indice):
    doc = SencilloDoc(str(OUT))
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[Frame(BP.AP.MARGEN_IZQ, BP.AP.MARGEN_ABA, A4[0] - BP.AP.MARGEN_IZQ - BP.AP.MARGEN_DER,
                                               A4[1] - BP.AP.MARGEN_ARR - BP.AP.MARGEN_ABA, id="cf",
                                               leftPadding=0, rightPadding=0,
                                               topPadding=0, bottomPadding=0)],
                     onPage=cover_draw),
        PageTemplate(id="body", frames=[Frame(BP.AP.MARGEN_IZQ, BP.AP.MARGEN_ABA, A4[0] - BP.AP.MARGEN_IZQ - BP.AP.MARGEN_DER,
                                              A4[1] - BP.AP.MARGEN_ARR - BP.AP.MARGEN_ABA, id="bf",
                                              leftPadding=0, rightPadding=0,
                                              topPadding=0, bottomPadding=0)],
                     onPage=body_draw),
    ])
    R = BP.Render(ANCHO)
    ensamblar(R, doc, indice)
    doc.multiBuild(R.story)


def outline():
    import pymupdf as pm
    d = pm.open(OUT)
    entradas = [(l, t, p) for l, t, p in d.get_toc()]
    d.close()
    return entradas


def main():
    # método de figura por ruta (no depende del dict de figuras del motor)
    def figura_por_ruta(self, ruta, pie):
        from PIL import Image as PILImage
        from reportlab.platypus import Image as RLImage
        self.fig_n += 1
        iw, ih = PILImage.open(ruta).size
        alto = ANCHO * ih / iw
        max_alto = 118 * mm
        ancho = ANCHO
        if alto > max_alto:
            ancho = max_alto * iw / ih
            alto = max_alto
        img = RLImage(str(ruta), width=ancho, height=alto)
        cap = Paragraph("<b>Figura %d.</b> %s" % (self.fig_n, BP.inline(pie)), BP.EST["caption"])
        self.story.append(KeepTogether([Spacer(1, 4), img, cap]))
        self.story.append(Spacer(1, 4))
    BP.Render.figura_por_ruta = figura_por_ruta

    texto = SRC.read_text(encoding="utf-8")
    prohib = BP.barrido_prohibido(texto)
    if prohib:
        print("· Cadenas de proceso detectadas:", prohib)
        sys.exit(1)

    if not OUT.exists():
        BP.INDICE_ESTATICO = None
        compilar(None)

    paginas = [(l - 1, t, 0) for l, t, p in outline()]
    convergio = False
    for intento in range(1, 5):
        BP.INDICE_ESTATICO = paginas
        print("· Compilando (índice estático, intento %d, %d entradas)…" % (intento, len(paginas)))
        compilar(paginas)
        nuevas = [(l - 1, t, p) for l, t, p in outline()]
        if nuevas == paginas:
            convergio = True
            print("· Índice converge en el intento %d" % intento)
            break
        paginas = nuevas
    if not convergio:
        print("· AVISO: el índice no convergió en 4 intentos")

    import pymupdf as pm
    d = pm.open(OUT)
    print("· Páginas:", d.page_count)
    print("· Outline:", len(d.get_toc()), "entradas")
    d.close()
    print("· Hecho:", OUT)
    print("· Tamaño: %.1f KB" % (os.path.getsize(OUT) / 1024))


if __name__ == "__main__":
    main()
