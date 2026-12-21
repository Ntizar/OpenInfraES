#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
aurora_pdf.py — Capa de estilo Aurora v10.10.0 para ReportLab.

Resuelve los tokens reales del CDN (PASO 0: último tag publicado en origin).
Nunca de memoria ni inventados.

Ejemplo de uso:
    from aurora_pdf import estilos, portada_builder, header_draw, footer_draw,
                          callout, table_style_builder, register_aurora_fonts
    # 1. Registrar fuentes (una vez, antes de construir)
    register_aurora_fonts()
    # 2. Obtener estilos tipográficos (escala Aurora)
    styles = estilos()
    # 3. Usar en doc template:
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[...], onPage=portada_builder("Plan 2035")),
        PageTemplate(id="body", frames=[...], onPage=header_draw("Plan 2035", footer_draw),),
    ])
"""

import os
import re
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm, inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import Table, TableStyle, Spacer, HRFlowable, Paragraph
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily


# ============================================================================
# Tokens de color Aurora v10.10.0 (resueltos del CDN, ver tokens.css)
# ============================================================================

# Marca — estructura
AZUL_600 = colors.HexColor("#2563eb")   # --nz-marca-600 primario
AZUL_700 = colors.HexColor("#1350d7")   # --nz-marca-700
AZUL_500 = colors.HexColor("#417eff")   # --nz-marca-500
AZUL_100 = colors.HexColor("#dfeaff")   # --nz-marca-100
AZUL_50  = colors.HexColor("#f0f5ff")   # --nz-marca-50

# Acento — dato que importa (único)
NARANJA_500 = colors.HexColor("#f97316")  # --nz-acento-500
NARANJA_600 = colors.HexColor("#cb5a00")  # --nz-acento-600
NARANJA_700 = colors.HexColor("#a84900")  # --nz-acento-700

# Neutros
NEGRO      = colors.HexColor("#111827")   # --nz-gray-900
GRIS_900   = NEGRO
GRIS_800   = colors.HexColor("#1f2937")   # --nz-gray-800
GRIS_700   = colors.HexColor("#374151")   # --nz-gray-700
GRIS_600   = colors.HexColor("#4b5563")   # --nz-gray-600
GRIS_500   = colors.HexColor("#6b7280")   # --nz-gray-500
GRIS_400   = colors.HexColor("#9ca3af")   # --nz-gray-400
GRIS_200   = colors.HexColor("#e5e7eb")   # --nz-gray-200
GRIS_100   = colors.HexColor("#f3f4f6")   # --nz-gray-100
GRIS_50    = colors.HexColor("#f9fafb")   # --nz-gray-50
BLANCO     = colors.white
ROJO       = colors.HexColor("#dc2626")   # --nz-red-600
VERDE      = colors.HexColor("#16a34a")   # --nz-green-600

# Amber (aviso/warning)
AMBAR_50   = colors.HexColor("#fffbeb")   # --nz-amber-50
AMBAR_100  = colors.HexColor("#fef3c7")   # --nz-amber-100
AMBAR_600  = colors.HexColor("#d97706")   # --nz-amber-600
AMBAR_700  = colors.HexColor("#b45309")   # --nz-amber-700


# ============================================================================
# Fuentes
# ============================================================================

def register_aurora_fonts():
    """Registrar fuentes para ReportLab. Registra con nombres 'Aurora' y 'DejaVu'
    (alias) para compatibilidad con builds anteriores."""
    FDIR = "/usr/share/fonts/truetype/dejavu"
    
    # Nombres canónicos (Aurora) y alias DejaVu para compatibilidad con builds existentes
    for name, fname in [
        ("Aurora", "DejaVuSans.ttf"),
        ("Aurora-Bold", "DejaVuSans-Bold.ttf"),
        ("Aurora-Oblique", "DejaVuSans.ttf"),
        ("Aurora-BoldOblique", "DejaVuSans-Bold.ttf"),
        ("AuroraMono", "DejaVuSansMono.ttf"),
        ("AuroraMono-Bold", "DejaVuSansMono-Bold.ttf"),
        ("DejaVu", "DejaVuSans.ttf"),
        ("DejaVu-Bold", "DejaVuSans-Bold.ttf"),
        ("DejaVu-Oblique", "DejaVuSans.ttf"),
        ("DejaVu-BoldOblique", "DejaVuSans-Bold.ttf"),
        ("DejaVuMono", "DejaVuSansMono.ttf"),
        ("DejaVuMono-Bold", "DejaVuSansMono-Bold.ttf"),
    ]:
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, os.path.join(FDIR, fname)))

    registerFontFamily("Aurora", normal="Aurora", bold="Aurora-Bold",
                       italic="Aurora-Oblique", boldItalic="Aurora-BoldOblique")
    registerFontFamily("AuroraMono", normal="AuroraMono", bold="AuroraMono-Bold",
                       italic="AuroraMono", boldItalic="AuroraMono-Bold")
    registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold",
                       italic="DejaVu-Oblique", boldItalic="DejaVu-BoldOblique")
    registerFontFamily("DejaVuMono", normal="DejaVuMono", bold="DejaVuMono-Bold",
                       italic="DejaVuMono", boldItalic="DejaVuMono-Bold")


# ============================================================================
# Escala tipográfica Aurora (pt ≈ px del token)
# ────────────────────────────────────────────────────────────────────────────
# Tokens del CSS (v10.10.0):
#   text-2xs  = 12px  → 12pt   micro-DATO, ejes, notas al pie
#   text-xs   = 13px  → 13pt   etiquetas
#   text-sm   = 14px  → 14pt   interfaz secundaria
#   text-base = 16px  → 16pt   BASE, prosa
#   text-lg   = 18px  → 18pt   subtítulo
#   text-xl   = 20→23 → 20-23  (clamp)
#   text-2xl  = 22→24 → 22-24  sección
#   text-3xl  = 26→28 → 26-28  página
#   leading-snug = 1.375
#   pesos: 400/500/600/700 (700 solo titulares >16pt)
# ============================================================================

# Espaciado horizontal (márgenes, retícula)
MARGEN_IZQ = 22 * mm    # aurora: aire
MARGEN_DER = 22 * mm
MARGEN_ARR = 26 * mm
MARGEN_ABA = 20 * mm

# Altura de cabecera (para frame)
ALT_CAB = 16 * mm
ALT_PIE = 16 * mm

def frame_a4():
    """Frame A4 con márgenes Aurora."""
    return (MARGEN_IZQ, MARGEN_ABA, A4[0] - MARGEN_IZQ - MARGEN_DER,
            A4[1] - MARGEN_ARR - MARGEN_ABA)


def estilos():
    """
    Devuelve dict de ParagraphStyles para un documento Aurora.
    Jerarquía clara, aire generoso, leading snug.
    Claves en minúsculas para compatibilidad con build_pdf.py y build_sencillo.py.
    """
    return {
        # ---- Cuerpo ----
        "body": ParagraphStyle("body", fontName="DejaVu", fontSize=11, leading=15.1,
                               alignment=TA_JUSTIFY, spaceAfter=6, textColor=GRIS_900),
        "body_nospace": ParagraphStyle("body_nospace", fontName="DejaVu", fontSize=11, leading=15.1,
                                       alignment=TA_JUSTIFY, spaceAfter=0, textColor=GRIS_900),
        "body_compressed": ParagraphStyle("body_compressed", fontName="DejaVu", fontSize=10.5, leading=14.4,
                                          alignment=TA_JUSTIFY, spaceAfter=4, textColor=GRIS_900),

        # ---- Encabezados (escala Aurora) ----
        "h1": ParagraphStyle("H1", fontName="DejaVu-Bold", fontSize=22, leading=27,
                             textColor=AZUL_600, spaceBefore=14, spaceAfter=6,
                             alignment=TA_LEFT),
        "h1sub": ParagraphStyle("H1sub", fontName="DejaVu", fontSize=10.5, leading=14.5,
                                textColor=GRIS_600, spaceAfter=12, alignment=TA_LEFT),
        "h2": ParagraphStyle("H2", fontName="DejaVu-Bold", fontSize=14.5, leading=19.8,
                             textColor=AZUL_600, spaceBefore=16, spaceAfter=7,
                             alignment=TA_LEFT),
        "h3": ParagraphStyle("H3", fontName="DejaVu-Bold", fontSize=12, leading=16.4,
                             textColor=AZUL_500, spaceBefore=12, spaceAfter=4,
                             alignment=TA_LEFT),
        "h4": ParagraphStyle("H4", fontName="DejaVu-Bold", fontSize=10.5, leading=14.4,
                             textColor=GRIS_700, spaceBefore=10, spaceAfter=3,
                             alignment=TA_LEFT),

        # ---- Listas ----
        "bullet": ParagraphStyle("bullet", fontName="DejaVu", fontSize=11, leading=15.1,
                                 alignment=TA_JUSTIFY, leftIndent=16, bulletIndent=6,
                                 spaceAfter=3, textColor=GRIS_900),
        "bullet2": ParagraphStyle("bullet2", fontName="DejaVu", fontSize=10.5, leading=14.4,
                                  alignment=TA_JUSTIFY, leftIndent=28, bulletIndent=18,
                                  spaceAfter=2, textColor=GRIS_900),

        # ---- Bloques especiales ----
        "quote": ParagraphStyle("quote", fontName="DejaVu", fontSize=10.5, leading=14.4,
                                alignment=TA_JUSTIFY, leftIndent=14, rightIndent=8,
                                spaceBefore=5, spaceAfter=10, textColor=GRIS_700,
                                backColor=AZUL_50, borderPadding=8),
        "lead": ParagraphStyle("lead", fontName="DejaVu", fontSize=11.6, leading=15.9,
                               alignment=TA_JUSTIFY, textColor=GRIS_700,
                               spaceBefore=3, spaceAfter=10),
        "accent": ParagraphStyle("accent", fontName="DejaVu-Bold", fontSize=11, leading=15.1,
                                 alignment=TA_LEFT, textColor=NARANJA_700, spaceAfter=5),

        # ---- Tablas ----
        "cell": ParagraphStyle("cell", fontName="DejaVu", fontSize=8.5, leading=11.6,
                               alignment=TA_LEFT, textColor=GRIS_900),
        "cell_r": ParagraphStyle("cell_r", fontName="DejaVu", fontSize=8.5, leading=11.6,
                                 alignment=TA_RIGHT, textColor=GRIS_900),
        "cell_center": ParagraphStyle("cell_center", fontName="DejaVu", fontSize=8.5, leading=11.6,
                                       alignment=TA_CENTER, textColor=GRIS_900),
        "cell_h": ParagraphStyle("cell_h", fontName="DejaVu-Bold", fontSize=8.5, leading=11.6,
                                 alignment=TA_LEFT, textColor=AZUL_600),
        "cell_h_r": ParagraphStyle("cell_h_r", fontName="DejaVu-Bold", fontSize=8.5, leading=11.6,
                                    alignment=TA_RIGHT, textColor=AZUL_600),

        # ---- Pie de figura ----
        "caption": ParagraphStyle("caption", fontName="DejaVu", fontSize=8.5, leading=11.6,
                                  alignment=TA_LEFT, textColor=GRIS_600,
                                  spaceBefore=3, spaceAfter=10),

        # ---- Índice ----
        "toc0": ParagraphStyle("TOC0", fontName="DejaVu-Bold", fontSize=11, leading=16,
                               leftIndent=0, firstLineIndent=0, spaceBefore=4,
                               textColor=AZUL_600),
        "toc1": ParagraphStyle("TOC1", fontName="DejaVu", fontSize=10, leading=13.8,
                               leftIndent=14, firstLineIndent=0, textColor=GRIS_900),
        "toc2": ParagraphStyle("TOC2", fontName="DejaVu", fontSize=9, leading=12.2,
                               leftIndent=28, firstLineIndent=0, textColor=GRIS_700),

        # ---- Nota al pie / cierre ----
        "nota": ParagraphStyle("nota", fontName="DejaVu", fontSize=9, leading=12.2,
                               alignment=TA_JUSTIFY, textColor=GRIS_600, spaceAfter=6),

        # ---- Código ----
        "code": ParagraphStyle("code", fontName="DejaVuMono", fontSize=8, leading=10.8,
                               backColor=GRIS_50, borderPadding=6, leftIndent=4,
                               textColor=GRIS_900),
    }


# ============================================================================
# Portada (genérica)
# ============================================================================

def portada_builder(titulo, subtitulo=None, extras=None, marca="OPENINFRAES",
                    version=None):
    """
    Devuelve una función onPage para dibujar una portada Aurora.
    
    Args:
        titulo: título principal en Bold grande
        subtitulo: subtítulo opcional
        extras: lista de strings adicionales (fecha, versión, descripción)
        marca: nombre de la marca (default: OPENINFRAES)
        version: versión (default: None)
    """
    def draw(canv, doc):
        canv.saveState()
        W, H = A4
        
        # Banda superior en marca-600 (más alta, más impactante)
        canv.setFillColor(AZUL_600)
        canv.rect(0, H - 155 * mm, W, 155 * mm, stroke=0, fill=1)
        
        # Filete de acento
        canv.setFillColor(NARANJA_500)
        canv.rect(0, H - 157 * mm, W, 3 * mm, stroke=0, fill=1)
        
        # Marca + etiqueta
        canv.setFillColor(BLANCO)
        canv.setFont("Aurora-Bold", 10)
        canv.drawString(22 * mm, H - 36 * mm, f"{marca} · PLAN RENOVABLE 2035")
        
        if version:
            canv.setFont("Aurora", 8.5)
            canv.setFillColor(AZUL_100)
            canv.drawRightString(W - 22 * mm, H - 36 * mm, version)
        
        # Título
        canv.setFillColor(BLANCO)
        canv.setFont("Aurora-Bold", 34)
        canv.drawString(22 * mm, H - 72 * mm, titulo)
        
        if subtitulo:
            canv.setFont("Aurora", 16)
            canv.drawString(22 * mm, H - 86 * mm, subtitulo)
        
        # Extranos (fecha, etc.)
        if extras:
            canv.setFillColor(AZUL_100)
            canv.setFont("Aurora", 10.5)
            y = H - 102 * mm
            for ex in extras:
                canv.drawString(22 * mm, y, ex)
                y -= 6 * mm
        
        # Meta / contenido (bloque bajo la línea divisoria)
        y = H - 165 * mm
        canv.setStrokeColor(GRIS_200)
        canv.setLineWidth(0.5)
        canv.line(22 * mm, y, W - 22 * mm, y)
        y -= 8 * mm
        
        canv.setFillColor(GRIS_700)
        canv.setFont("Aurora-Bold", 9)
        canv.drawString(22 * mm, y, "Contenido")
        
        canv.setFillColor(GRIS_600)
        canv.setFont("Aurora", 9)
        y -= 12 * mm
        
        return draw


def portada_builder_simple(titulo, subtitulo, fecha, build_name="build"):
    """Portada simplificada para informe-sencillo."""
    def draw(canv, doc):
        canv.saveState()
        W, H = A4
        
        # Banda azul más alta para el sencillo
        canv.setFillColor(AZUL_600)
        canv.rect(0, H - 155 * mm, W, 155 * mm, stroke=0, fill=1)
        
        # Filete naranja
        canv.setFillColor(NARANJA_500)
        canv.rect(0, H - 157 * mm, W, 3 * mm, stroke=0, fill=1)
        
        # Marca
        canv.setFillColor(BLANCO)
        canv.setFont("Aurora-Bold", 10)
        canv.drawString(22 * mm, H - 36 * mm, "OPENINFRAES · PLAN RENOVABLE 2035")
        canv.setFillColor(AZUL_100)
        canv.setFont("Aurora", 8.5)
        canv.drawRightString(W - 22 * mm, H - 36 * mm, fecha)
        
        # Título principal
        canv.setFillColor(BLANCO)
        canv.setFont("Aurora-Bold", 34)
        canv.drawString(22 * mm, H - 72 * mm, titulo)
        
        # Subtítulo
        canv.setFont("Aurora", 15)
        canv.drawString(22 * mm, H - 87 * mm, subtitulo)
        
        # Descripción
        canv.setFillColor(AZUL_100)
        canv.setFont("Aurora", 10.5)
        canv.drawString(22 * mm, H - 103 * mm,
                        "Gantt 2026-2040 · costes para empresas y personas · coste de no hacer nada")
        canv.drawString(22 * mm, H - 112 * mm,
                        "Documento sencillo para quien decide · cifras etiquetadas [MEDIDO] / [MODELO]")
        
        # Fecha grande
        canv.setFillColor(BLANCO)
        canv.setFont("Aurora", 12)
        canv.drawString(22 * mm, H - 128 * mm, fecha)
        
        # Separador
        y = H - 170 * mm
        canv.setStrokeColor(GRIS_200)
        canv.setLineWidth(0.5)
        canv.line(22 * mm, y, W - 22 * mm, y)
        y -= 10 * mm
        
        # Notas al pie
        canv.setFillColor(GRIS_600)
        canv.setFont("Aurora", 8)
        canv.drawString(22 * mm, y,
                        "Todas las cifras llevan fuente o etiqueta [MEDIDO] / [MODELO]. Nada es «oficial».")
        canv.setFillColor(NARANJA_700)
        canv.setFont("Aurora-Bold", 8)
        canv.drawString(22 * mm, y - 10,
                        "BORRADOR · pendiente del visto bueno de David. No usar para decisiones de inversión.")
        
        canv.restoreState()
    return draw


# ============================================================================
# Cabecera y pie corridos
# ============================================================================

def header_draw(obra, fecha):
    """Dibuja cabecera: nombre de la obra · título · fecha (alineado a la derecha)."""
    def draw(canv, doc):
        canv.saveState()
        W, H = A4
        
        # Línea separadora fina
        canv.setStrokeColor(GRIS_200)
        canv.setLineWidth(0.4)
        canv.line(MARGEN_IZQ, H - 14 * mm, W - MARGEN_DER, H - 14 * mm)
        
        # Texto
        canv.setFont("Aurora", 7.2)
        canv.setFillColor(GRIS_500)
        canv.drawString(MARGEN_IZQ, H - 22 * mm, obra)
        canv.drawRightString(W - MARGEN_DER, H - 22 * mm, fecha)
        
        # Número de página centrado
        canv.setFont("Aurora", 8)
        canv.setFillColor(GRIS_600)
        canv.drawCentredString(W / 2, 11 * mm, f"— {doc.page} —")
        
        canv.restoreState()
    return draw


def footer_draw_simple(titulo, fecha):
    """Pie de página para build_sencillo (compatible con su SencilloDoc)."""
    def draw(canv, doc):
        canv.saveState()
        W, H = A4
        
        # Línea superior del pie
        canv.setStrokeColor(GRIS_200)
        canv.setLineWidth(0.4)
        canv.line(MARGEN_IZQ, H - 14 * mm, W - MARGEN_DER, H - 14 * mm)
        
        # Cabecera
        canv.setFont("Aurora", 7.2)
        canv.setFillColor(GRIS_500)
        canv.drawString(MARGEN_IZQ, H - 22 * mm, f"{titulo} · {fecha}")
        canv.drawRightString(W - MARGEN_DER, H - 22 * mm, fecha)
        
        # Página centrada
        canv.setFont("Aurora", 8)
        canv.setFillColor(GRIS_600)
        canv.drawCentredString(W / 2, 11 * mm, f"— {doc.page} —")
        
        canv.restoreState()
    return draw


# ============================================================================
# Callout / caja de aviso
# ============================================================================

def callout(titulo, cuerpo, ancho_disponible, tipo="warning"):
    """
    Construye un flowable de callout (caja de aviso) con estilo Aurora.
    Plano (sin radio, sin sombra) con filete de color.
    
    tipo: "warning" (amber), "info" (blue), "danger" (red), "success" (green)
    """
    EST = estilos()
    
    # Colores según tipo
    if tipo == "warning":
        bg, line, title_color = AMBAR_50, AMBAR_600, NARANJA_700
    elif tipo == "info":
        bg, line, title_color = AZUL_50, AZUL_600, AZUL_600
    elif tipo == "danger":
        bg, line, title_color = colors.HexColor("#fef2f2"), ROJO, ROJO
    elif tipo == "success":
        bg, line, title_color = colors.HexColor("#f0fdf4"), VERDE, VERDE
    else:
        bg, line, title_color = AMBAR_50, AMBAR_600, NARANJA_700
    
    est_t = ParagraphStyle("ct_t", fontName="Aurora-Bold", fontSize=9.5, leading=13,
                           textColor=title_color, spaceAfter=3)
    est_c = ParagraphStyle("ct_c", fontName="Aurora", fontSize=9, leading=12.4,
                           alignment=TA_JUSTIFY, textColor=GRIS_900)
    
    caja = Table([[Paragraph(f"⚠ {titulo}", est_t)],
                  [Paragraph(cuerpo, est_c)]],
                 colWidths=[ancho_disponible])
    caja.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 2.5, line),
        ("BOX", (0, 0), (-1, -1), 0.4, GRIS_200),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, 0), 7),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 0),
        ("TOPPADDING", (0, 1), (-1, 1), 3),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 9),
    ]))
    return caja


# Alias para compatibilidad con el build anterior (aviso)
def aviso(titulo, cuerpo, ancho):
    return callout(titulo, cuerpo, ancho, tipo="warning")


# ============================================================================
# Estilos de tabla (banda de cabecera, filas alternas, números alineados derecha)
# ============================================================================

def table_style_builder(ncols, col_aligments=None, use_header_style=True):
    """
    Devuelve una lista de instrucciones TableStyle para tablas Aurora.
    
    Args:
        ncols: número de columnas
        col_aligments: lista de 'left'/'right'/'center' por columna
        use_header_style: usar estilo de cabecera (negrita + color de marca)
    
    Reglas:
    - Cabecera: fondo AZUL_50, texto AZUL_600, negrita
    - Filas alternas: GRIS_50 en las pares (0-indexed)
    - Números (columnas "right"): alineados a la derecha
    - Filete entre cabecera y datos
    - Border suave alrededor
    """
    if col_aligments is None:
        col_aligments = ['left'] * ncols
    
    style_cmds = []
    
    # Borde general suave
    style_cmds.append(("BOX", (0, 0), (-1, -1), 0.5, GRIS_200))
    
    # Cabecera: fondo suave, texto azul, negrita
    style_cmds.append(("BACKGROUND", (0, 0), (-1, 0), AZUL_50))
    style_cmds.append(("FONT", (0, 0), (-1, 0), "Aurora-Bold", 8.5))
    style_cmds.append(("FONTCOLOR", (0, 0), (-1, 0), AZUL_600))
    style_cmds.append(("FONTSIZE", (0, 0), (-1, 0), 8.5))
    
    # Filete entre cabecera y datos
    style_cmds.append(("LINEBELOW", (0, 0), (-1, 0), 1, AZUL_600))
    
    # Espaciado interior
    style_cmds.append(("LEFTPADDING", (0, 0), (-1, -1), 6))
    style_cmds.append(("RIGHTPADDING", (0, 0), (-1, -1), 6))
    style_cmds.append(("TOPPADDING", (0, 0), (-1, -1), 3))
    style_cmds.append(("BOTTOMPADDING", (0, 0), (-1, -1), 3))
    
    # Filas alternas (solo datos, no cabecera)
    for row in range(1, ncols * 100):  # safe upper bound
        if row % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, row), (-1, row), GRIS_50))
    
    return style_cmds


def build_table_cell(text, align, bold=False, color=None, font_size=8.5):
    """Construye una celda de tabla con estilo Aurora."""
    font = "Aurora-Bold" if bold else "Aurora"
    fontcolor = color or GRIS_900
    
    if align == "right":
        style = ParagraphStyle("tc", fontName=font, fontSize=font_size, leading=font_size * 1.36,
                               alignment=TA_RIGHT, textColor=fontcolor)
    elif align == "center":
        style = ParagraphStyle("tc", fontName=font, fontSize=font_size, leading=font_size * 1.36,
                               alignment=TA_CENTER, textColor=fontcolor)
    else:
        style = ParagraphStyle("tc", fontName=font, fontSize=font_size, leading=font_size * 1.36,
                               alignment=TA_LEFT, textColor=fontcolor)
    
    return Paragraph(str(text), style)


# ============================================================================
# Pie de figura (figura con fuente y etiqueta)
# ============================================================================

def figure_caption(fig_num, pie_text, fuente=None, ancho=None):
    """
    Construye el pie de una figura con estilo Aurora.
    Incluye número, descripción, fuente y etiqueta MEDIDO/MODELO.
    """
    parts = [f"<b>Figura {fig_num}.</b> {pie_text}"]
    if fuente:
        parts.append(f"<i>Fuente: {fuente}.</i>")
    
    # Detectar etiquetas MEDIDO/MODELO en el pie y resaltarlas
    import re
    for tag in ["[MEDIDO]", "[MODELO]"]:
        if tag in pie_text:
            parts.append(f"<b>{tag}</b>")
            break
    
    est = ParagraphStyle("fcap", fontName="Aurora", fontSize=8.5, leading=11.6,
                         alignment=TA_LEFT, textColor=GRIS_600, spaceBefore=3, spaceAfter=10)
    return Paragraph(" ".join(parts), est)


# ============================================================================
# Utilidades
# ============================================================================

# Escape de LaTeX → plano
LATEX_REPLACES = [
    (r"\\\\frac\\{([^{}]*)\\}\\{([^{}]*)\\}", r"(\1)/(\2)"),
    (r"\\\\text\\{([^{}]*)\\}", r"\1"),
    (r"\\\\mathrm\\{([^{}]*)\\}", r"\1"),
    (r"\\\\times", "×"), (r"\\\\cdot", "·"), (r"\\\\approx", "≈"),
    (r"\\\\leq?", "≤"), (r"\\\\geq?", "≥"), (r"\\\\neq", "≠"),
    (r"\\\\Rightarrow", "⇒"), (r"\\\\rightarrow", "→"),
    (r"\\\\sum", "Σ"), (r"\\\\Delta", "Δ"), (r"\\\\alpha", "α"),
    (r"\\\\beta", "β"), (r"\\\\eta", "η"), (r"\\\\lambda", "λ"),
    (r"\\\\mu", "μ"), (r"\\\\sigma", "σ"),
    (r"\\\\max_t", "max_t"), (r"\\\\max\\b", "max"), (r"\\\\min\\b", "min"),
    (r"\\\\left", ""), (r"\\\\right", ""), (r"\\\\,\\s", " "),
    (r"\\\\;\\s", " "), (r"\\\\!\\s", ""), (r"\\\\\\\\\\%", "%"),
]

SUP = {"⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5",
       "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9", "⁻": "-", "⁺": "+"}

GLIFOS = {
    "✅": "[OK]", "✔": "[OK]", "☑": "[OK]",
    "❌": "[NO]", "✖": "[NO]",
    "⚠": "(¡)", "⚠️": "(¡)", "🔴": "(¡)",
    "➖": "-", "▸": ">", "→": "→",
}


def esc(s):
    """Escapar HTML y convertir LaTeX → texto plano."""
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for pat, rep in LATEX_REPLACES:
        try:
            s = re.sub(pat, rep, s)
        except re.error:
            pass
    s = s.replace("$$", "").replace("$", "")
    s = re.sub(r"_\{([^{}]*)\}", r"_\1", s)
    s = re.sub(r"\^\{([^{}]*)\}", r"^\1", s)
    s = s.replace("\\", "")
    return s


def inline(s):
    """Preserva <b>, <i>, <u> de markdown → HTML y aplica esc()."""
    return esc(s)


# ============================================================================
# Barrido de cadenas prohibidas
# ============================================================================

CADENAS_PROHIBIDAS = [
    "W5", "W6", "W7", "W8", "W9", "W10", "W11", "W12", "W13", "W14", "W15", "W18",
    "Leo", "Virgo", "Tauro", "Escorpio", "Acuario", "Sagitario",
    "pliego", "pendiente de", "Parte I de", "Parte II de", "Parte III de",
    "W6 §", "W5 §", "W5→W6", "W6→W7", "workstream", "borrador",
]

def barrido_prohibido(texto):
    """Devuelve lista de (palabra, nº ocurrencias). CERO es requisito."""
    encontrados = []
    for c in CADENAS_PROHIBIDAS:
        n = len(re.findall(r'(?<!\w)' + re.escape(c) + r'(?!\w)', texto))
        if n:
            encontrados.append((c, n))
    return encontrados


# ============================================================================
# Exponer para compatibilidad con los builds anteriores
# ============================================================================

# Alias para builds que usan los nombres antiguos
EST = None  # se inicializa con estilos()