#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compila `plan-alternativo-2050.md` a PDF (ReportLab, capa Aurora v10.10.0).

Reusa el motor de `../plan-renovable-2035/build_pdf.py` (fuentes DejaVu,
parser markdown, `PlanDoc` con índice+outline, `Render`, `construir_tabla`)
y la capa `aurora_pdf.py` (portada, callouts, captions, paleta).

Índice estático en dos pasadas: las páginas impresas salen del outline del
PDF y se itera hasta que coinciden (igual que build_gantt.py).

Fuente autoritativa:  ~/Projects/OpenInfraES/docs/plan-alternativo-2050/
Uso:  ~/.hermes/cache/scratch/pdfenv/bin/python build_pdf_2050.py [salida.pdf]
"""
import importlib.util
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent            # docs/plan-alternativo-2050
ENGINE_DIR = HERE.parent / "plan-renovable-2035"  # motor + capa Aurora

# El motor importa `aurora_pdf` sin ruta: hay que tener la carpeta 2035 en sys.path
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

spec = importlib.util.spec_from_file_location("bp", ENGINE_DIR / "build_pdf.py")
BP = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BP)
AP = BP.AP

from reportlab.platypus import (PageTemplate, Frame, Spacer, Paragraph, PageBreak,
                                NextPageTemplate, HRFlowable, KeepTogether, Image,
                                Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY
from PIL import Image as PILImage

# --------------------------------------------------------------------------
# Configuración del documento
# --------------------------------------------------------------------------
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "plan-alternativo-2050.pdf"
SRC = HERE / "plan-alternativo-2050.md"
ANCHO = A4[0] - AP.MARGEN_IZQ - AP.MARGEN_DER
FECHA = "7 de diciembre de 2026"
TITULO = "Plan Alternativo 2050"
SUBTITULO = "100 % renovable, sin nuclear nueva"
CABECERA = "Sistema eléctrico español · Plan alternativo 2050 · OpenInfraES"
FUENTE_FIG = ("Fuente: sim_zonal.py (motor v4, ERA5 2021-2025) · nodos_2050.json, "
              "zonal_results_demand.json, zonal_results_revealed.json · "
              "capas OpenInfraES [MODELO]")


# --------------------------------------------------------------------------
# Portada y cabecera/pie (propios del 2050)
# --------------------------------------------------------------------------
def cover_draw(canv, doc):
    canv.saveState()
    W, H = A4
    canv.setFillColor(BP.AZUL)
    canv.rect(0, H - 150 * mm, W, 150 * mm, stroke=0, fill=1)
    canv.setFillColor(BP.ACENTO)
    canv.rect(0, H - 152 * mm, W, 3 * mm, stroke=0, fill=1)

    canv.setFillColor(colors.white)
    canv.setFont("DejaVu-Bold", 10)
    canv.drawString(22 * mm, H - 36 * mm, "OPENINFRAES · PLAN ALTERNATIVO 2050")
    canv.setFillColor(BP.AZUL_TINT)
    canv.setFont("DejaVu", 8.5)
    canv.drawRightString(W - 22 * mm, H - 36 * mm, FECHA)

    canv.setFillColor(colors.white)
    canv.setFont("DejaVu-Bold", 30)
    canv.drawString(22 * mm, H - 70 * mm, TITULO)
    canv.setFont("DejaVu", 14)
    canv.drawString(22 * mm, H - 84 * mm, SUBTITULO)

    canv.setFillColor(BP.AZUL_TINT)
    canv.setFont("DejaVu", 10.5)
    canv.drawString(22 * mm, H - 100 * mm,
                    "Almacén distribuido en 28 nodos y 11 zonas · el diseño elegido")
    canv.drawString(22 * mm, H - 109 * mm,
                    "Simulación zonal hora a hora (ERA5 2021-2025) · cifras [MEDIDO] / [MODELO]")

    canv.setFillColor(colors.white)
    canv.setFont("DejaVu", 9)
    canv.drawString(22 * mm, 42 * mm,
                    "OpenInfraES · capa de datos abiertos del sistema eléctrico español")
    canv.setFillColor(BP.ACENTO_OSC)
    canv.setFont("DejaVu-Bold", 8)
    canv.drawString(22 * mm, 36 * mm,
                    "Nuclear nueva: NO. Firmeza: almacén distribuido + renovables + red + desalación.")
    canv.restoreState()


def body_draw(canv, doc):
    """Cabecera/pie Aurora con la obra del 2050 (no la del 2035)."""
    canv.saveState()
    W, H = A4
    canv.setFont("DejaVu", 7.2)
    canv.setFillColor(AP.GRIS_500)
    canv.drawString(AP.MARGEN_IZQ, H - AP.MARGEN_ARR + 6 * mm, CABECERA)
    canv.drawRightString(W - AP.MARGEN_DER, H - AP.MARGEN_ARR + 6 * mm, FECHA)
    canv.setStrokeColor(AP.GRIS_200)
    canv.setLineWidth(0.4)
    canv.line(AP.MARGEN_IZQ, H - AP.MARGEN_ARR + 3 * mm,
              W - AP.MARGEN_DER, H - AP.MARGEN_ARR + 3 * mm)
    canv.setFont("DejaVu", 8)
    canv.setFillColor(AP.GRIS_600)
    canv.drawCentredString(W / 2, AP.MARGEN_ABA - 8 * mm, "— %d —" % doc.page)
    canv.restoreState()


class Doc2050(BP.PlanDoc):
    def __init__(self, filename, **kw):
        super().__init__(filename, final=False, **kw)
        try:
            self.title = f"{TITULO} — {SUBTITULO}"
            self.author = "OpenInfraES"
            self.subject = "Plan alternativo 2050: almacén distribuido en nodos"
        except Exception:
            pass


# --------------------------------------------------------------------------
# Preprocesado: lista de figuras -> marcadores @@IMG, y veredicto -> callout
# --------------------------------------------------------------------------
FIG_ITEM_RE = re.compile(r'^\s*\d+\.\s*\*\*`(graficos/[^`]+)`\*\*\s*[—–-]\s*(.+)$')
VEREDICTO_RE = re.compile(r'(Lectura honesta|zonas tienen d[eé]ficit)', re.IGNORECASE)
ALCANCE_HEAD_RE = re.compile(r'^#{2,4}\s+Alcance y límites', re.IGNORECASE)
RE_MD_IMG = re.compile(r'^!\[(.+?)\]\((.+?)\)$')                            # figura inline ![alt](ruta)
CONCLUSION_35_RE = re.compile(r'^\*\*Conclusión:\*\* con transmisión limitada')  # §3.5 «el cuello es la red»


def preparar(texto):
    """Preprocesa el markdown antes de parse_md:

    - Ítems de figura  ->  marcadores @@IMG|ruta|pie@@ (párrafo propio).
    - Sección «Alcance y límites»  ->  bloque @@ALCANCE_RICO@@ ... @@/ALCANCE_RICO@@
      con el blockquote sin la «>» inicial, para que parse_md lo separe en
      párrafos + tabla y el build lo componga como un callout enriquecido
      (evita que la tabla quede como texto crudo con las barras «|»).
    """
    out = []
    lineas = texto.split("\n")
    i, n = 0, len(lineas)
    while i < n:
        ln = lineas[i]
        s = ln.strip()
        m = FIG_ITEM_RE.match(s)
        if m:
            out.append(f"@@IMG|{m.group(1)}|{m.group(2).strip()}@@")
            out.append("")  # párrafo propio por figura
            i += 1
            continue
        m_img = RE_MD_IMG.match(s)
        if m_img:
            out.append(f"@@IMG|{m_img.group(2)}|{m_img.group(1).strip()}@@")
            out.append("")  # párrafo propio por figura
            i += 1
            continue
        if ALCANCE_HEAD_RE.match(s):
            out.append(ln)                       # el heading se renderiza normal
            i += 1
            while i < n and not lineas[i].strip():
                i += 1                           # salta líneas en blanco
            if i < n and lineas[i].strip().startswith(">"):
                out.append("@@ALCANCE_RICO@@")
                out.append("")                   # línea en blanco: marcador suelto
                while i < n and lineas[i].strip().startswith(">"):
                    out.append(re.sub(r"^\s*>\s?", "", lineas[i]))
                    i += 1
                out.append("")                   # línea en blanco: cierre suelto
                out.append("@@/ALCANCE_RICO@@")
                out.append("")
                continue
        out.append(ln)
        i += 1
    return "\n".join(out)


def callout_alcance(bloques, ancho):
    """Callout Aurora (warning) que integra párrafos y la tabla del alcance.

    `bloques` son los bloques parse_md ( ('p',txt) / ('tabla',filas,aline) )
    capturados entre los marcadores @@ALCANCE_RICO@@ ... @@/ALCANCE_RICO@@.
    """
    est_t = ParagraphStyle("alc_t", fontName="Aurora-Bold", fontSize=9.5, leading=13,
                           textColor=AP.NARANJA_700)
    est_c = ParagraphStyle("alc_c", fontName="Aurora", fontSize=9, leading=12.4,
                           alignment=TA_JUSTIFY, textColor=AP.GRIS_900,
                           spaceBefore=2, spaceAfter=2)
    pad = 10
    ancho_int = ancho - 2 * pad
    caja_filas = [[Paragraph("⚠ Alcance y límites — qué está demostrado y qué no", est_t)]]
    for b in bloques:
        if b[0] == "p":
            caja_filas.append([Paragraph(BP.inline(b[1]), est_c)])
        elif b[0] == "tabla":
            caja_filas.append([BP.construir_tabla(b[1], b[2], ancho_int)])
    caja = Table(caja_filas, colWidths=[ancho])
    caja.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), AP.AMBAR_50),
        ("LINEBEFORE", (0, 0), (0, -1), 2.5, AP.AMBAR_600),
        ("BOX", (0, 0), (-1, -1), 0.4, AP.GRIS_200),
        ("LEFTPADDING", (0, 0), (-1, -1), pad),
        ("RIGHTPADDING", (0, 0), (-1, -1), pad),
        ("TOPPADDING", (0, 0), (-1, 0), 7),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 3),
        ("TOPPADDING", (0, 1), (-1, -1), 2),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return caja


def ensamblar(R, indice):
    s = R.story
    s.append(NextPageTemplate("body"))
    s.append(PageBreak())

    # Índice
    s.append(Paragraph("Índice", BP.EST["h1"]))
    s.append(HRFlowable(width="100%", thickness=1.1, color=BP.AZUL,
                        spaceBefore=1, spaceAfter=9))
    toc = TableOfContents()
    toc.levelStyles = [BP.EST["toc0"], BP.EST["toc1"], BP.EST["toc2"]]
    toc.dotsMinLevel = 0
    if indice:
        toc.addEntries([(n, t, p, None) for n, t, p in indice])
    s.append(toc)
    s.append(PageBreak())

    # Cuerpo
    texto = SRC.read_text(encoding="utf-8")
    texto = preparar(texto)
    alcance_buf = None
    for b in BP.parse_md(texto):
        tipo = b[0]
        if tipo == "p" and b[1].strip() == "@@ALCANCE_RICO@@":
            alcance_buf = []
            continue
        if tipo == "p" and b[1].strip() == "@@/ALCANCE_RICO@@":
            if alcance_buf:
                R.story.append(Spacer(1, 4))
                R.story.append(KeepTogether([callout_alcance(alcance_buf, R.ancho)]))
                R.story.append(Spacer(1, 6))
            alcance_buf = None
            continue
        if alcance_buf is not None:
            alcance_buf.append(b)
            continue
        if tipo == "h":
            if b[1] == 1:
                continue  # el título va en la portada
            R.h(b[1] - 1, b[2])
        elif tipo == "p":
            txt = b[1]
            if txt.startswith("@@IMG|"):
                _, ruta, pie = txt.split("|", 2)
                pie = pie.rstrip("@")
                ruta = (HERE / ruta).resolve()
                if ruta.exists():
                    R.fig_n += 1
                    iw, ih = PILImage.open(str(ruta)).size
                    alto = ANCHO * ih / iw
                    max_alto = 200 * mm  # área útil 251 mm; deja sitio al caption
                    ancho = ANCHO
                    if alto > max_alto:
                        ancho = max_alto * iw / ih
                        alto = max_alto
                    img = Image(str(ruta), width=ancho, height=alto)
                    cap = Paragraph(
                        f"<b>Figura {R.fig_n}.</b> {BP.inline(pie)}"
                        f"<br/><i>{BP.inline(FUENTE_FIG)}</i>",
                        BP.EST["caption"])
                    # figura centrada en la columna; caption a ancho completo debajo
                    tbl = Table([[img], [cap]], colWidths=[ANCHO])
                    tbl.setStyle(TableStyle([
                        ("ALIGN", (0, 0), (0, 0), "CENTER"),
                        ("ALIGN", (0, 1), (0, 1), "LEFT"),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                    ]))
                    R.story.append(KeepTogether([Spacer(1, 4), tbl]))
                else:
                    print(f"  ! figura no encontrada: {ruta}")
            elif VEREDICTO_RE.search(txt):
                # El veredicto zonal se compone como callout (warning)
                m = re.match(r'^\*\*(.+?)\.\*\*\s*(.*)$', txt, re.DOTALL)
                if m:
                    titulo, cuerpo = m.group(1), m.group(2)
                else:
                    titulo = "Veredicto zonal (peor año 2021-2025)"
                    cuerpo = txt
                R.story.append(Spacer(1, 4))
                R.story.append(AP.callout(titulo, BP.inline(cuerpo), R.ancho,
                                          tipo="warning"))
                R.story.append(Spacer(1, 6))
            elif CONCLUSION_35_RE.search(txt):
                # §3.5 «el cuello es la red»: hallazgo central → callout destacado
                m = re.match(r'^\*\*Conclusión:\*\*\s*(.*)$', txt, re.DOTALL)
                cuerpo = m.group(1) if m else txt
                R.story.append(Spacer(1, 4))
                R.story.append(AP.callout("El cuello es la red", BP.inline(cuerpo),
                                          R.ancho, tipo="info"))
                R.story.append(Spacer(1, 6))
            else:
                R.p(txt)
        elif tipo == "quote":
            R.story.append(Spacer(1, 4))
            R.story.append(AP.callout("Nota", BP.inline(b[1]), R.ancho, tipo="info"))
            R.story.append(Spacer(1, 6))
        else:
            R.bloques([b], offset=0)


def compilar(indice):
    doc = Doc2050(str(OUT))
    doc.addPageTemplates([
        PageTemplate(id="cover",
                     frames=[Frame(AP.MARGEN_IZQ, AP.MARGEN_ABA,
                                   A4[0] - AP.MARGEN_IZQ - AP.MARGEN_DER,
                                   A4[1] - AP.MARGEN_ARR - AP.MARGEN_ABA,
                                   id="cf", leftPadding=0, rightPadding=0,
                                   topPadding=0, bottomPadding=0)],
                     onPage=cover_draw),
        PageTemplate(id="body",
                     frames=[Frame(AP.MARGEN_IZQ, AP.MARGEN_ABA,
                                   A4[0] - AP.MARGEN_IZQ - AP.MARGEN_DER,
                                   A4[1] - AP.MARGEN_ARR - AP.MARGEN_ABA,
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
    import pymupdf as pm
    d = pm.open(str(OUT))
    entradas = [(l, t, p) for l, t, p in d.get_toc()]
    d.close()
    return entradas


def main():
    import pymupdf as pm
    if not OUT.exists():
        compilar(None)

    paginas = [(l - 1, t, 0) for l, t, p in _outline()]
    convergio = False
    for intento in range(1, 5):
        print(f"· Compilando 2050 (índice estático, intento {intento}, "
              f"{len(paginas)} entradas)…")
        compilar(paginas)
        outline = _outline()
        nuevas = [(l - 1, t, p) for l, t, p in outline]
        if nuevas == paginas:
            convergio = True
            print(f"· ✅ Índice estable: {len(outline)} entradas == outline.")
            break
        paginas = nuevas
    if not convergio:
        print("· ⚠️ El índice no convergió en 4 intentos.")

    print(f"· Hecho: {OUT}")
    print(f"· Tamaño: {os.path.getsize(OUT) / 1024:.1f} KB")

    # Barrido
    d = pm.open(str(OUT))
    txt = " ".join(p.get_text() for p in d)
    d.close()
    mal = BP.BARRIDO(txt)
    if mal:
        print("  ⚠️ BARRIDO (cadenas del build 2035):")
        for c, n in mal:
            print(f"     {c:30s} {n}")
    else:
        print("  ✅ BARRIDO build 2035: 0")

    # Barrido extendido (criterio de entrega del 2050)
    extras = ["W18", "W19", "Leo", "David", "borrador", "workstream",
              "MCP", "skill", "scratch/", "pliego", "pendiente de", "@@"]
    print("  Barrido extendido (criterio entrega 2050):")
    alguno = False
    for e in extras:
        n = txt.count(e)
        if n:
            print(f"     ⚠️ '{e}': {n}×")
            alguno = True
    if not alguno:
        print("     ✅ 0 cadenas de proceso")


if __name__ == "__main__":
    main()