#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_pdf.py — Compila el plan renovable 2035 (W5 + W6) en un PDF único.

Cadena: ReportLab (platypus) + matplotlib + DejaVu. Sin pandoc, sin weasyprint,
sin Chrome. Pensado para la VM NaN (3,9 GB, sin swap, sin sudo).

Uso:
    /home/nan/.hermes/cache/scratch/pdfenv/bin/python build_pdf.py

Salida:
    plan-renovable-2035.pdf  (en esta misma carpeta)
    graficos/*.png           (regenerables; se borran y rehacen en cada pasada)

Fuentes (mismo directorio): plan-renovable-2035.md, resumen-ejecutivo.md,
fuentes.md, mercado-y-pagos.md, fuentes-mercado-y-pagos.md, datos-w5-para-w6.md.
Si existen variantes-nucleares.md y/o datos-nuclear-para-w6.md, se incorporan
automáticamente a la Parte III; si no, la Parte III deja el hueco marcado.

No inventa contenido: todo sale de los .md. Las tablas y figuras se numeran solas.
"""
import os
import re
import sys
import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, PageBreak, NextPageTemplate, Table,
                                TableStyle, Image, KeepTogether, CondPageBreak)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.platypus.flowables import HRFlowable

# --------------------------------------------------------------------------
# Rutas
# --------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PDF = os.path.join(HERE, "plan-renovable-2035.pdf")
FIG_DIR = os.path.join(HERE, "graficos")
FECHA = datetime.date(2026, 12, 6)
FECHA_TXT = "6 de diciembre de 2026"

SRC = {
    "plan": "plan-renovable-2035.md",
    "resumen": "resumen-ejecutivo.md",
    "fuentes": "fuentes.md",
    "mercado": "mercado-y-pagos.md",
    "fuentes_mercado": "fuentes-mercado-y-pagos.md",
    "pliego": "datos-w5-para-w6.md",
    "nuclear": "variantes-nucleares.md",
    "nuclear_datos": "datos-nuclear-para-w6.md",
}

# --------------------------------------------------------------------------
# Paleta y estilos: capa Aurora común (aurora_pdf.py)
# --------------------------------------------------------------------------
import aurora_pdf as AP

AP.register_aurora_fonts()
EST = AP.estilos()
BARRIDO = AP.barrido_prohibido

# Paleta — reexportada desde aurora_pdf (compatibilidad con builds que la importen)
AZUL      = AP.AZUL_600   # --nz-marca-600 (primario)
AZUL_MED  = AP.AZUL_700   # --nz-marca-700
AZUL_SUAVE= AP.AZUL_50    # --nz-marca-50
AZUL_TINT = AP.AZUL_100   # --nz-marca-100
TEAL      = AP.AZUL_500   # --nz-marca-500
NEGRO     = AP.GRIS_900   # --nz-gray-900 (texto)
GRIS_800  = AP.GRIS_800   # --nz-gray-800
GRIS_700  = AP.GRIS_700   # --nz-gray-700
GRIS_600  = AP.GRIS_600   # --nz-gray-600 (texto suave)
GRIS      = AP.GRIS_600   # alias
GRIS_500  = AP.GRIS_500   # --nz-gray-500
GRIS_CLARO= AP.GRIS_400   # --nz-gray-400 (faint)
GRIS_200  = AP.GRIS_200   # --nz-gray-200 (borde)
LINEA     = AP.GRIS_200   # --nz-gray-200 (borde)
FONDO_TABLA = AP.AZUL_50  # cabecera de tabla
FONDO_ALT = AP.GRIS_50    # fila alterna
ROJO      = AP.ROJO       # --nz-red-600 (danger)
ACENTO    = AP.NARANJA_500 # --nz-acento-500
ACENTO_OSC= AP.NARANJA_700 # --nz-acento-700 (texto de acento)
WARNING   = AP.AMBAR_600  # --nz-amber-600
WARNING_SUAVE = AP.AMBAR_50   # --nz-amber-50
WARNING_TINT  = AP.AMBAR_100  # --nz-amber-100
WARNING_OSC   = AP.AMBAR_700  # --nz-amber-700
SUCCESS   = AP.VERDE      # --nz-green-600
SUCCESS_SUAVE = colors.HexColor("#f0fdf4")  # --nz-green-50

# Hex para matplotlib (compatibilidad)
M_AZUL    = "#2563eb"   # marca-600
M_TEAL    = "#417eff"   # marca-500
M_NARANJA = "#f97316"   # acento-500
M_VERDE   = "#16a34a"   # success-600
M_GRIS    = "#6b7280"   # gray-500
M_ROJO    = "#dc2626"   # danger-600
M_AMBAR   = "#d97706"   # warning-600

# --------------------------------------------------------------------------
# Fuentes (delegado en aurora_pdf.register_aurora_fonts)
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# Estilos: definidos en aurora_pdf.estilos() (importados como EST)
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# Texto: LaTeX → plano, entidades, superíndices
# --------------------------------------------------------------------------
SUP = {"⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5",
       "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9", "⁻": "-", "⁺": "+"}

LATEX = [
    (r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)"),
    (r"\\text\{([^{}]*)\}", r"\1"),
    (r"\\mathrm\{([^{}]*)\}", r"\1"),
    (r"\\times", "×"), (r"\\cdot", "·"), (r"\\approx", "≈"),
    (r"\\leq?", "≤"), (r"\\geq?", "≥"), (r"\\neq", "≠"),
    (r"\\Rightarrow", "⇒"), (r"\\rightarrow", "→"), (r"\\to\b", "→"),
    (r"\\sum", "Σ"), (r"\\Delta", "Δ"), (r"\\alpha", "α"), (r"\\beta", "β"),
    (r"\\eta", "η"), (r"\\lambda", "λ"), (r"\\mu", "μ"), (r"\\sigma", "σ"),
    (r"\\max_t", "max_t"), (r"\\max\b", "max"), (r"\\min\b", "min"),
    (r"\\left", ""), (r"\\right", ""), (r"\\,", " "), (r"\\;", " "),
    (r"\\!", ""), (r"\\\%", "%"), (r"\\_", "_"),
    (r"\\mathbb\{R\}", "R"),
]


def latex_a_texto(s: str) -> str:
    for pat, rep in LATEX:
        s = re.sub(pat, rep, s)
    s = s.replace("$$", "").replace("$", "")
    s = re.sub(r"_\{([^{}]*)\}", r"_\1", s)
    s = re.sub(r"\^\{([^{}]*)\}", r"^\1", s)
    s = s.replace("\\", "")
    return s


GLIFOS = {
    "✅": "[OK]", "✔": "[OK]", "☑": "[OK]", "❌": "[NO]", "✖": "[NO]",
    "⚠": "(!)", "⚠️": "(!)", "🔴": "(!)", "➖": "-", "▸": ">", "→": "→",
}


def limpiar_glifos(s: str) -> str:
    for k, v in GLIFOS.items():
        s = s.replace(k, v)
    return s


def norm_sup(s: str) -> str:
    out = []
    i = 0
    while i < len(s):
        if s[i] in SUP:
            j = i
            run = ""
            while j < len(s) and s[j] in SUP:
                run += SUP[s[j]]
                j += 1
            out.append("^" + run)
            i = j
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _equilibrar(s: str) -> str:
    """Si los tags <b>/<i>/<font> no están bien anidados, los quita. Nunca rompe el build."""
    pila = []
    ok = True
    for m in re.finditer(r"<(/?)(b|i|font|link)\b[^>]*>", s):
        cierre, tag = m.group(1), m.group(2)
        if not cierre:
            pila.append(tag)
        else:
            if not pila or pila[-1] != tag:
                ok = False
                break
            pila.pop()
    if pila:
        ok = False
    if ok:
        return s
    s = re.sub(r"</?(b|i)>", "", s)
    s = re.sub(r"</?font[^>]*>", "", s)
    return s


def inline(s: str) -> str:
    """Markdown inline → markup de ReportLab. Escapa primero, aplica después."""
    s = limpiar_glifos(s)
    s = norm_sup(latex_a_texto(s))
    s = esc(s)
    # enlaces y código primero (su contenido no se re-escanea)
    s = re.sub(r"`([^`]+?)`", r'<font face="DejaVuMono" size="8.4">\1</font>', s)
    s = re.sub(r"\[([^\]]+?)\]\((https?://[^)\s]+)\)",
               r'<link href="\2" color="#1350d7">\1</link>', s)
    s = re.sub(r"<(https?://[^>\s]+)>", r'<link href="\1" color="#1350d7">\1</link>', s)
    # énfasis: triple, doble, simple - en ese orden
    s = re.sub(r"\*\*\*(.+?)\*\*\*", r"<b><i>\1</i></b>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<!\*)\*(?!\s)([^*]+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", s)
    s = s.replace("*", "")
    return _equilibrar(s)


# --------------------------------------------------------------------------
# Parser markdown → bloques
# --------------------------------------------------------------------------
def leer_md(nombre):
    p = os.path.join(HERE, nombre)
    if not os.path.exists(p):
        return None
    with open(p, "r", encoding="utf-8") as f:
        return f.read()


RE_TABLA_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$")


def fila_tabla(linea):
    l = linea.strip()
    if l.startswith("|"):
        l = l[1:]
    if l.endswith("|"):
        l = l[:-1]
    return [c.strip() for c in l.split("|")]


def parse_md(texto):
    """Devuelve lista de bloques: ('h', nivel, txt), ('p', txt), ('ul', nivel, txt),
    ('ol', nivel, num, txt), ('quote', txt), ('tabla', filas, alineaciones), ('hr',),
    ('code', txt)."""
    lineas = texto.split("\n")
    bloques = []
    i = 0
    n = len(lineas)
    parrafo = []

    def cerrar_parrafo():
        nonlocal parrafo
        if parrafo:
            bloques.append(("p", " ".join(x.strip() for x in parrafo).strip()))
            parrafo = []

    while i < n:
        ln = lineas[i]
        s = ln.strip()

        # bloque de código
        if s.startswith("```"):
            cerrar_parrafo()
            i += 1
            buf = []
            while i < n and not lineas[i].strip().startswith("```"):
                buf.append(lineas[i])
                i += 1
            bloques.append(("code", "\n".join(buf)))
            i += 1
            continue

        # heading
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            cerrar_parrafo()
            bloques.append(("h", len(m.group(1)), m.group(2).strip()))
            i += 1
            continue

        # hr
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", s):
            cerrar_parrafo()
            bloques.append(("hr",))
            i += 1
            continue

        # tabla
        if s.startswith("|") and i + 1 < n and RE_TABLA_SEP.match(lineas[i + 1]):
            cerrar_parrafo()
            cab = fila_tabla(ln)
            sep = fila_tabla(lineas[i + 1])
            aline = []
            for c in sep:
                if c.startswith(":") and c.endswith(":"):
                    aline.append("center")
                elif c.endswith(":"):
                    aline.append("right")
                else:
                    aline.append("left")
            filas = [cab]
            i += 2
            while i < n and lineas[i].strip().startswith("|"):
                filas.append(fila_tabla(lineas[i]))
                i += 1
            bloques.append(("tabla", filas, aline))
            continue

        # cita
        if s.startswith(">"):
            cerrar_parrafo()
            buf = []
            while i < n and lineas[i].strip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lineas[i]))
                i += 1
            bloques.append(("quote", " ".join(x.strip() for x in buf).strip()))
            continue

        # listas
        m = re.match(r"^(\s*)([-*+])\s+(.*)$", ln)
        if m:
            cerrar_parrafo()
            nivel = 0 if len(m.group(1)) < 2 else (1 if len(m.group(1)) < 4 else 2)
            txt = m.group(3).strip()
            i += 1
            # continuación indentada
            while i < n and lineas[i].strip() and not re.match(r"^\s*([-*+]|\d+\.)\s+", lineas[i]) \
                    and not lineas[i].strip().startswith(("|", "#", ">")) \
                    and not RE_TABLA_SEP.match(lineas[i]) and re.match(r"^\s{2,}", lineas[i]):
                txt += " " + lineas[i].strip()
                i += 1
            bloques.append(("ul", nivel, txt))
            continue

        m = re.match(r"^(\s*)(\d+)[.)]\s+(.*)$", ln)
        if m:
            cerrar_parrafo()
            nivel = 0 if len(m.group(1)) < 2 else 1
            txt = m.group(3).strip()
            num = int(m.group(2))
            i += 1
            while i < n and lineas[i].strip() and not re.match(r"^\s*([-*+]|\d+[.)])\s+", lineas[i]) \
                    and not lineas[i].strip().startswith(("|", "#", ">")) \
                    and re.match(r"^\s{2,}", lineas[i]):
                txt += " " + lineas[i].strip()
                i += 1
            bloques.append(("ol", nivel, num, txt))
            continue

        if not s:
            cerrar_parrafo()
            i += 1
            continue

        parrafo.append(ln)
        i += 1

    cerrar_parrafo()
    return bloques


# --------------------------------------------------------------------------
# Tablas
# --------------------------------------------------------------------------
RE_NUM = re.compile(r"^[-+−–]?[\d.,]+(\s*[%€£$])?(\s*(GWh|TWh|MWh|kWh|GW|MW|kW|G€|M€|km|h|t|kg|c€/kWh|€/MWh|€/kW|€/MWh·año))?$")


def es_num_col(filas, col):
    vals = [f[col] for f in filas[1:] if col < len(f) and f[col].strip()]
    if not vals:
        return False
    ok = sum(1 for v in vals if RE_NUM.match(v.replace("*", "").strip()))
    return ok >= max(1, int(0.6 * len(vals)))


def trocear_tabla(filas, aline, max_datos=3):
    """Una tabla de más de 8 columnas no cabe legible en A4: se parte en subtablas
    que repiten la primera columna (clave). No se pierde ninguna celda."""
    ncol = max(len(f) for f in filas)
    if ncol <= 8:
        return [(filas, aline)]
    partes = []
    for ini in range(1, ncol, max_datos):
        cols = [0] + list(range(ini, min(ini + max_datos, ncol)))
        f2 = [[f[c] if c < len(f) else "" for c in cols] for f in filas]
        a2 = [aline[c] if c < len(aline) else "left" for c in cols]
        partes.append((f2, a2))
    return partes


def construir_tabla(filas, aline, ancho_disponible):
    ncol = max(len(f) for f in filas)
    filas = [f + [""] * (ncol - len(f)) for f in filas]

    # tamaño de fuente ANCHO de ancho: el mínimo por palabra depende de él
    fs, lead = (7.2, 9.4) if ncol >= 6 else (8.0, 10.4)

    # padding horizontal real de la celda: el mínimo por palabra debe cubrirlo
    pad_h = 2.4 if ncol >= 6 else 3.8

    # pesos de columna: mediana + 22 % del máximo, con suelo por palabra más larga.
    # El suelo se mide con DejaVu-BOLD (la cabecera va en negrita) y suma el padding:
    # si no, ReportLab corta la palabra de la cabecera a mitad («GW nu / evos»).
    pesos, minimos = [], []
    for c in range(ncol):
        lens = sorted(len(re.sub(r"\*\*|`", "", f[c])) for f in filas)
        med = lens[len(lens) // 2]
        mx = lens[-1]
        pesos.append(max(4.0, med + 0.22 * mx))
        toks = []
        for f in filas:
            for tok in re.split(r"\s+", re.sub(r"[*`]", "", f[c])):
                if tok:
                    toks.append(tok)
        ancho_pal = max([pdfmetrics.stringWidth(t, "DejaVu-Bold", fs) for t in toks] or [8])
        # mínimo = palabra más larga en negrita + padding izquierdo y derecho + 2 pt de aire
        minimos.append(min(ancho_pal + 2 * pad_h + 2, ancho_disponible * 0.34))

    # reparto por agua: los mínimos son suelo DURO. Se recorta solo lo que está por
    # encima del mínimo, para que ReportLab nunca corte una palabra a mitad.
    anchos = [ancho_disponible * w / sum(pesos) for w in pesos]
    for _ in range(8):
        bajo = [c for c in range(ncol) if anchos[c] < minimos[c] - 0.01]
        if not bajo:
            break
        falta = sum(minimos[c] - anchos[c] for c in bajo)
        for c in bajo:
            anchos[c] = minimos[c]
        libre = [c for c in range(ncol) if c not in bajo and anchos[c] > minimos[c] + 0.01]
        sobra = sum(anchos[c] - minimos[c] for c in libre)
        if sobra <= 0.01:
            break
        for c in libre:
            anchos[c] -= (anchos[c] - minimos[c]) / sobra * falta

    total_a = sum(anchos)
    if total_a > ancho_disponible + 0.01:
        # todos en mínimo y aún no cabe: repartir el exceso solo entre los que tienen holgura
        ex = total_a - ancho_disponible
        libre = [c for c in range(ncol) if anchos[c] > minimos[c] + 0.01]
        if libre:
            sobra = sum(anchos[c] - minimos[c] for c in libre)
            for c in libre:
                anchos[c] -= (anchos[c] - minimos[c]) / sobra * ex
        else:
            f = ancho_disponible / total_a
            anchos = [a * f for a in anchos]
    elif total_a < ancho_disponible - 0.01:
        sobra = ancho_disponible - total_a
        holg = [max(0.05, anchos[c] - minimos[c]) for c in range(ncol)]
        sh = sum(holg)
        anchos = [anchos[c] + sobra * holg[c] / sh for c in range(ncol)]

    numcols = [es_num_col(filas, c) for c in range(ncol)]

    est_l = ParagraphStyle("cl", parent=EST["cell"], fontSize=fs, leading=lead)
    est_r = ParagraphStyle("cr", parent=EST["cell_r"], fontSize=fs, leading=lead)
    est_hl = ParagraphStyle("chl", parent=EST["cell_h"], fontSize=fs, leading=lead)
    est_hr = ParagraphStyle("chr", parent=EST["cell_h_r"], fontSize=fs, leading=lead)

    datos = []
    for r, f in enumerate(filas):
        fila = []
        for c, celda in enumerate(f):
            txt = inline(celda)
            if r == 0:
                st = est_hr if numcols[c] else est_hl
            else:
                st = est_r if (numcols[c] or aline[c] == "right") else est_l
            fila.append(Paragraph(txt, st))
        datos.append(fila)

    t = Table(datos, colWidths=anchos, repeatRows=1, hAlign="LEFT")
    pad = 2.6 if ncol >= 6 else 3.2
    st = [
        ("BACKGROUND", (0, 0), (-1, 0), FONDO_TABLA),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, AZUL_MED),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, LINEA),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, LINEA),
        ("BOX", (0, 0), (-1, -1), 0.5, AZUL_MED),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LEFTPADDING", (0, 0), (-1, -1), 2.4 if ncol >= 6 else 3.8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2.4 if ncol >= 6 else 3.8),
    ]
    for r in range(1, len(datos)):
        if r % 2 == 0:
            st.append(("BACKGROUND", (0, r), (-1, r), FONDO_ALT))
    t.setStyle(TableStyle(st))
    return t


# --------------------------------------------------------------------------
# Documento con outline + TOC
# --------------------------------------------------------------------------
ALTO_CAB = 16 * mm


class PlanDoc(BaseDocTemplate):
    def __init__(self, filename, final=False, **kw):
        if final:
            meta = dict(title="Sistema eléctrico español 100 % renovable en 2035 — informe final",
                        author="OpenInfraES",
                        subject="Plan físico, mercado y pagos, variantes nucleares y conclusiones")
        else:
            meta = dict(title="Plan renovable 2035 — física, mercado y nuclear",
                        author="OpenInfraES",
                        subject="Sistema eléctrico español 100 % renovable en 2035")
        super().__init__(filename, pagesize=A4,
                         leftMargin=AP.MARGEN_IZQ, rightMargin=AP.MARGEN_DER,
                         topMargin=AP.MARGEN_ARR, bottomMargin=AP.MARGEN_ABA,
                         creator="build_pdf.py (ReportLab)", **meta, **kw)
        self._ultimo_nivel = -1

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            nombre = flowable.style.name
            if nombre in ("H1", "H2", "H3"):
                nivel = {"H1": 0, "H2": 1, "H3": 2}[nombre]
                texto = re.sub(r"<[^>]+>", "", flowable.getPlainText())
                clave = "toc-%s" % self.seq.nextf("toc")
                self.canv.bookmarkPage(clave)
                # el outline no admite saltos de nivel
                nivel_out = min(nivel, self._ultimo_nivel + 1)
                self.canv.addOutlineEntry(texto, clave, level=nivel_out, closed=(nivel_out > 0))
                self._ultimo_nivel = nivel_out
                if nivel <= 1 and texto != "Índice":          # el índice impreso va a dos niveles; el outline, a tres. Se excluye el encabezado «Índice» para no autoreferenciarse.
                    self.notify("TOCEntry", (nivel, texto, self.page, clave))


# --------------------------------------------------------------------------
# Página: portada y cuerpo
# --------------------------------------------------------------------------
def on_cover(canv, doc):
    canv.saveState()
    W, H = A4
    canv.setFillColor(AZUL)
    canv.rect(0, H - 130 * mm, W, 130 * mm, stroke=0, fill=1)
    canv.setFillColor(colors.HexColor("#417eff"))
    canv.rect(0, H - 132 * mm, W, 2.2 * mm, stroke=0, fill=1)

    canv.setFillColor(colors.white)
    canv.setFont("DejaVu-Bold", 10)
    canv.drawString(20 * mm, H - 34 * mm, "OPENINFRAES · PLAN RENOVABLE 2035")
    canv.setFont("DejaVu", 8.5)
    canv.setFillColor(colors.HexColor("#CFE3EE"))
    canv.drawRightString(W - 20 * mm, H - 34 * mm, "Documento de trabajo · sin commitear")

    canv.setFillColor(colors.white)
    canv.setFont("DejaVu-Bold", 34)
    canv.drawString(20 * mm, H - 66 * mm, "Plan renovable 2035")
    canv.setFont("DejaVu", 15.5)
    canv.drawString(20 * mm, H - 80 * mm,
                    "Sistema eléctrico español 100 % renovable:")
    canv.drawString(20 * mm, H - 89 * mm, "física, mercado y nuclear")

    canv.setFillColor(colors.HexColor("#CFE3EE"))
    canv.setFont("DejaVu", 10)
    canv.drawString(20 * mm, H - 104 * mm,
                    "Diseño físico (W5) · Mercado y pagos (W6) · Variantes nucleares")
    canv.drawString(20 * mm, H - 111 * mm, "Edición compilada · " + FECHA_TXT)

    # bloque de metadatos
    y = H - 158 * mm
    canv.setFillColor(NEGRO)
    canv.setFont("DejaVu-Bold", 9)
    canv.drawString(20 * mm, y, "Contenido")
    canv.setFont("DejaVu", 9)
    canv.setFillColor(GRIS)
    filas = [
        "Resumen ejecutivo · 13 secciones del plan físico (mix, almacenamiento, red, presupuesto)",
        "Mercado y pagos: diagnóstico OMIE, mecanismos comparados, diseño de tres capas y factura",
        "Nuclear: escenario sin nuclear, puente nuclear y variantes nuevas (SMR / nuevas centrales)",
        "Apéndices: fuentes W5, fuentes W6, pliego de datos W5→W6 y glosario",
    ]
    for k, f in enumerate(filas):
        canv.drawString(20 * mm, y - 7 * mm - k * 5.6 * mm, "· " + f)

    canv.setStrokeColor(LINEA)
    canv.setLineWidth(0.6)
    canv.line(20 * mm, 46 * mm, W - 20 * mm, 46 * mm)

    canv.setFillColor(GRIS)
    canv.setFont("DejaVu", 8)
    canv.drawString(20 * mm, 40 * mm, "Coordinación: Leo (W5) · Mercado y pagos: W6 · Repo: Ntizar/OpenInfraES")
    canv.drawString(20 * mm, 35 * mm,
                    "Todas las cifras llevan fuente o etiqueta [MEDIDO] / [MODELO]. Nada es «oficial».")
    canv.setFillColor(ROJO)
    canv.setFont("DejaVu-Bold", 8)
    canv.drawString(20 * mm, 28 * mm,
                    "BORRADOR — pendiente del visto bueno de David. No usar para decisiones de inversión sin validación.")
    canv.restoreState()


def on_body(canv, doc):
    canv.saveState()
    W, H = A4
    # Cabecera: obra + fecha, línea fina
    canv.setFont("DejaVu", 7.2)
    canv.setFillColor(AP.GRIS_500)
    canv.drawString(AP.MARGEN_IZQ, H - AP.MARGEN_ARR + 6 * mm,
                    "Sistema eléctrico español 100 % renovable · 2035 · OpenInfraES")
    canv.drawRightString(W - AP.MARGEN_DER, H - AP.MARGEN_ARR + 6 * mm, FECHA_TXT)
    canv.setStrokeColor(AP.GRIS_200)
    canv.setLineWidth(0.4)
    canv.line(AP.MARGEN_IZQ, H - AP.MARGEN_ARR + 3 * mm, W - AP.MARGEN_DER, H - AP.MARGEN_ARR + 3 * mm)

    # Pie: número de página centrado
    canv.setFont("DejaVu", 8)
    canv.setFillColor(AP.GRIS_600)
    canv.drawCentredString(W / 2, AP.MARGEN_ABA - 8 * mm, "— %d —" % doc.page)
    canv.restoreState()


# --------------------------------------------------------------------------
# Figuras (matplotlib)
# --------------------------------------------------------------------------
def _estilo_ejes(ax):
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_color("#e5e7eb")
    ax.spines["bottom"].set_color("#e5e7eb")
    ax.tick_params(colors="#4b5563", labelsize=8)
    ax.grid(axis="x", color="#e5e7eb", linewidth=0.7)
    ax.set_axisbelow(True)


def _guardar(fig, nombre):
    os.makedirs(FIG_DIR, exist_ok=True)
    ruta = os.path.join(FIG_DIR, nombre)
    fig.savefig(ruta, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return ruta


def fig_mix():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.5))
    tec = ["Eólica terrestre", "Solar FV utility", "Nuclear (puente)", "Hidráulica", "CSP"]
    twh = [237, 186, 52, 39, 4]
    gw = [130, 110, 7.1, 16.8, 5]
    colores = [M_AZUL, M_TEAL, "#9ca3af", "#6b7280", M_NARANJA]

    for ax, vals, titulo, unidad in ((ax1, twh, "Generación anual", "TWh"),
                                     (ax2, gw, "Potencia instalada", "GW")):
        y = range(len(tec))[::-1]
        barras = ax.barh(list(y), vals, color=colores, height=0.62)
        ax.set_yticks(list(y))
        ax.set_yticklabels(tec if ax is ax1 else [""] * len(tec), fontsize=8.5)
        ax.set_title(titulo + " 2035 (" + unidad + ")", fontsize=10, color=M_AZUL,
                     fontweight="bold", loc="left")
        _estilo_ejes(ax)
        for b, v in zip(barras, vals):
            et = ("%.1f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v)
            ax.text(b.get_width() + max(vals) * 0.012, b.get_y() + b.get_height() / 2,
                    et, va="center", fontsize=8, color="#111827")
        ax.set_xlim(0, max(vals) * 1.16)
    fig.suptitle("Mix del escenario B recomendado — 430 TWh de demanda",
                 fontsize=10.5, color=M_AZUL, fontweight="bold", x=0.02, ha="left")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    return _guardar(fig, "fig1_mix_2035.png")


def fig_almacenamiento():
    fig, ax = plt.subplots(figsize=(10.2, 3.4))
    tec = ["H₂ estacional", "Baterías (BESS)", "Bombeo reversible", "CSP con almacén"]
    gwh = [2500, 180, 150, 50]
    nota = ["25 GW elect / 45 GW turbina · ≈100 h", "35 GW · 5,1 h",
            "15 GW · 10 h", "5 GW · 10 h"]
    colores = [M_NARANJA, M_AZUL, M_TEAL, "#9ca3af"]
    y = range(len(tec))[::-1]
    barras = ax.barh(list(y), gwh, color=colores, height=0.6)
    ax.set_yticks(list(y))
    ax.set_yticklabels(tec, fontsize=9)
    ax.set_xscale("log")
    ax.set_xlim(10, 6000)
    ax.set_xlabel("Energía almacenada (GWh, escala logarítmica)", fontsize=8.5, color="#4b5563")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: ("%d" % v)))
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(colors="#4b5563", labelsize=8)
    ax.grid(axis="x", color="#e5e7eb", linewidth=0.7)
    ax.set_axisbelow(True)
    for b, v, nt in zip(barras, gwh, nota):
        ax.text(b.get_width() * 1.08, b.get_y() + b.get_height() / 2,
                "{:,} GWh".format(v).replace(",", ".") + "  ·  " + nt,
                va="center", fontsize=8, color="#111827")
    ax.set_title("Almacenamiento del plan: potencia, energía y horas de autonomía (firmeza completa)",
                 fontsize=10, color=M_AZUL, fontweight="bold", loc="left")
    fig.tight_layout()
    return _guardar(fig, "fig2_almacenamiento.png")


def fig_nuclear():
    import numpy as np
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 3.9),
                                   gridspec_kw={"width_ratios": [1.15, 1]})

    # --- CAPEX total 2026-2035, tres variantes con rango ---
    ops = ["Sin nuclear (A2)", "Mantener actuales\n(calendario oficial)", "Puente nuclear (B)"]
    cmin = [301, 271, 241]
    cmax = [527, 487, 417]
    colores = [M_ROJO, M_NARANJA, M_AZUL]
    y = np.arange(len(ops))[::-1]
    ax1.barh(y, [b - a for a, b in zip(cmin, cmax)], left=cmin, color=colores, height=0.5)
    ax1.set_yticks(y)
    ax1.set_yticklabels(ops, fontsize=8.5)
    ax1.set_xlim(0, 620)
    ax1.set_xlabel("CAPEX total 2026-2035 (G€, rango)", fontsize=8.5, color="#4b5563")
    for yy, a, b in zip(y, cmin, cmax):
        ax1.text(b + 10, yy, "%d–%d" % (a, b), va="center", fontsize=8, color="#111827")
    _estilo_ejes(ax1)
    ax1.grid(axis="y", visible=False)
    ax1.set_title("Lo que cuesta el CAPEX de cada variante", fontsize=9.6,
                  color=M_AZUL, fontweight="bold", loc="left")

    # --- NS y delta €/MWh de las cinco opciones ---
    ops2 = ["Sin\nnuclear\n(A2)", "Mantener\nactuales", "Puente\n(B)", "SMR", "Grandes\nnuevas"]
    ns = [0.30, 0.42, 0.25, 0.25, 0.25]
    err = [0.0, 0.13, 0.0, 0.0, 0.0]
    delta = ["+12–22", "+5–15", "0", "0 en\n2035", "0 en\n2035"]
    cols = [M_ROJO, M_NARANJA, M_AZUL, M_GRIS, M_GRIS]
    x = np.arange(len(ops2))
    b = ax2.bar(x, ns, yerr=err, capsize=4, color=cols, width=0.55,
                error_kw={"ecolor": "#374151", "lw": 1})
    ax2.set_xticks(x)
    ax2.set_xticklabels(ops2, fontsize=8)
    ax2.set_ylabel("Energía no servida (%)", fontsize=8.5, color="#4b5563")
    ax2.set_ylim(0, 0.72)
    _estilo_ejes(ax2)
    ax2.grid(axis="y", color="#e5e7eb", linewidth=0.7)
    ax2.grid(axis="x", visible=False)
    for bb, v, e, d in zip(b, ns, err, delta):
        ax2.text(bb.get_x() + bb.get_width() / 2, v + e + 0.025,
                 "%.2f %%\n%s €/MWh" % (v, d), ha="center", fontsize=7.4, color="#111827")
    ax2.set_title("Fiabilidad y sobrecoste frente al puente", fontsize=9.6,
                  color=M_AZUL, fontweight="bold", loc="left")
    fig.suptitle("Variantes nucleares: ninguna nueva llega a 2035; prescindir de la existente se paga",
                 fontsize=10.5, color=M_AZUL, fontweight="bold", x=0.02, ha="left")
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    return _guardar(fig, "fig3_nuclear_escenarios.png")


def fig_almacenamiento_nuclear():
    import numpy as np
    fig, ax = plt.subplots(figsize=(10.2, 3.3))
    grupos = ["Baterías", "Bombeo", "CSP", "H₂ estacional"]
    puente = [180, 150, 50, 2500]
    sinnuc = [300, 150, 50, 3500]
    x = np.arange(len(grupos))
    w = 0.36
    ax.bar(x - w/2, puente, w, label="Puente nuclear (B) · 2.880 GWh", color=M_AZUL)
    ax.bar(x + w/2, sinnuc, w, label="Sin nuclear (A2) · 4.000 GWh", color=M_NARANJA)
    ax.set_xticks(x)
    ax.set_xticklabels(grupos, fontsize=9)
    ax.set_ylabel("Energía almacenada (GWh)", fontsize=8.5, color="#4b5563")
    ax.set_ylim(0, 3900)
    ax.legend(fontsize=8, frameon=False)
    _estilo_ejes(ax)
    ax.grid(axis="y", color="#e5e7eb", linewidth=0.7)
    ax.grid(axis="x", visible=False)
    for xi, (a, b_) in enumerate(zip(puente, sinnuc)):
        ax.text(xi - w/2, a + 60, "{:,}".format(a).replace(",", "."), ha="center", fontsize=7.6)
        ax.text(xi + w/2, b_ + 60, "{:,}".format(b_).replace(",", "."), ha="center", fontsize=7.6)
    ax.set_title("El almacenamiento que ahorra el puente nuclear: +1.120 GWh si se cierra",
                 fontsize=10, color=M_AZUL, fontweight="bold", loc="left")
    fig.tight_layout()
    return _guardar(fig, "fig8_almacenamiento_b_vs_a2.png")


def fig_omie():
    dias = ["19-nov", "22-nov", "25-nov", "29-nov", "2-dic", "4-dic", "5-dic"]
    precio = [29.59, 53.87, 102.87, 209.29, 226.36, 242.40, 220.66]
    barato = [87.4, 84.8, 81.4, 69.4, 73.2, 72.9, 75.6]
    fig, ax1 = plt.subplots(figsize=(10.2, 3.6))
    b = ax1.bar(dias, precio, color=M_AZUL, width=0.55, label="Precio medio marginal")
    ax1.set_ylabel("Precio medio marginal (€/MWh)", fontsize=8.5, color="#4b5563")
    ax1.set_ylim(0, 285)
    ax1.tick_params(labelsize=8.5, colors="#4b5563")
    ax1.grid(axis="y", color="#e5e7eb", linewidth=0.7)
    ax1.set_axisbelow(True)
    for sp in ("top",):
        ax1.spines[sp].set_visible(False)
    for bb, v in zip(b, precio):
        ax1.text(bb.get_x() + bb.get_width() / 2, v + 5, "%.2f" % v,
                 ha="center", fontsize=7.8, color="#111827")
    ax2 = ax1.twinx()
    ax2.plot(dias, barato, color=M_NARANJA, marker="o", linewidth=1.8, markersize=4.5,
             label="Energía ofertada ≤ 0 €/MWh")
    ax2.set_ylabel("% de la energía casada ofertada a ≤ 0 €/MWh", fontsize=8.5, color=M_NARANJA)
    ax2.set_ylim(50, 100)
    ax2.tick_params(colors=M_NARANJA, labelsize=8)
    for sp in ("top",):
        ax2.spines[sp].set_visible(False)
    ax2.spines["right"].set_color(M_NARANJA)
    for x, v in zip(dias, barato):
        ax2.text(x, v + 1.2, "%.1f %%" % v, ha="center", fontsize=7.2, color=M_NARANJA)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, fontsize=8, frameon=False, loc="upper left")
    ax1.set_title("Curvas de casación OMIE: el precio sube cuando la franja barata de la pila se estrecha",
                  fontsize=10, color=M_AZUL, fontweight="bold", loc="left")
    fig.tight_layout()
    return _guardar(fig, "fig4_omie_7dias.png")


def fig_mecanismos():
    fig, ax = plt.subplots(figsize=(10.2, 3.4))
    mec = ["Spot puro", "PVPC 45/55", "Collar 30/90", "CfD al forward", "CfD al coste"]
    media = [178.34, 115.13, 82.27, 63.41, 60.00]
    sigma = [59.86, 26.94, 12.23, 0.0, 0.0]
    colores = [M_ROJO, M_NARANJA, "#B7791F", M_TEAL, M_AZUL]
    x = range(len(mec))
    b = ax.bar(x, media, yerr=sigma, capsize=5, color=colores, width=0.55,
               error_kw={"ecolor": "#374151", "lw": 1.2})
    ax.set_xticks(list(x))
    ax.set_xticklabels(mec, fontsize=8.8)
    ax.set_ylabel("Precio medio pagado (€/MWh)", fontsize=8.5, color="#4b5563")
    ax.set_ylim(0, 265)
    _estilo_ejes(ax)
    ax.grid(axis="y", color="#e5e7eb", linewidth=0.7)
    ax.grid(axis="x", visible=False)
    for bb, m, s in zip(b, media, sigma):
        et = "%.2f" % m if s == 0 else "%.2f ± %.2f" % (m, s)
        ax.text(bb.get_x() + bb.get_width() / 2, m + s + 6, et,
                ha="center", fontsize=8, color="#111827")
    ax.set_title("Mismo mercado, distinto mecanismo: precio medio y desviación diaria (35 días reales)",
                 fontsize=10, color=M_AZUL, fontweight="bold", loc="left")
    fig.tight_layout()
    return _guardar(fig, "fig5_mecanismos.png")


def fig_factura():
    fig, ax = plt.subplots(figsize=(10.4, 3.7))
    comps = ["Energía", "Red T&D", "Cargos", "Firmeza + almacén", "Ajustes", "Margen", "Otros"]
    filas = [
        ("2026 · CNMC (Abr-25/Mar-26)", [8.05, 3.22, 1.98, 0.02, 0.0, 0.0, 0.08], "13,34"),
        ("2035 · B, puente nuclear", [3.80, 3.30, 0.70, 3.80, 0.30, 1.00, 0.0], "12,90"),
        ("2035 · A, sin nuclear", [3.90, 3.45, 0.70, 5.50, 0.30, 1.00, 0.0], "14,1-15,1"),
    ]
    colores = [M_AZUL, M_TEAL, "#6b7280", M_NARANJA, "#B7791F", M_GRIS, "#9ca3af"]
    etiquetas = [f[0] for f in filas]
    base = [0.0, 0.0, 0.0]
    for k in range(len(comps)):
        vals = [f[1][k] for f in filas]
        ax.barh(etiquetas, vals, left=base, color=colores[k], height=0.5, label=comps[k])
        for i, v in enumerate(vals):
            if v >= 0.3:
                ax.text(base[i] + v / 2, i, ("%.2f" % v).replace(".", ","),
                        ha="center", va="center", fontsize=7.2, color="white")
        base = [b + v for b, v in zip(base, vals)]
    ax.invert_yaxis()
    ax.set_xlabel("c€/kWh sin impuestos", fontsize=8.5, color="#4b5563")
    ax.set_xlim(0, 16.4)
    ax.tick_params(labelsize=8.4, colors="#4b5563")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis="x", color="#e5e7eb", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.legend(fontsize=7.2, frameon=False, ncol=7, loc="upper center",
              bbox_to_anchor=(0.5, -0.28))
    for i, f in enumerate(filas):
        ax.text(sum(f[1]) + 0.2, i, f[2], va="center", fontsize=8.6,
                fontweight="bold", color="#111827")
    ax.set_title("Factura por componente: hoy y las dos variantes nucleares de 2035 "
                 "(la firmeza del H₂ es lo que paga el puente)",
                 fontsize=9.4, color=M_AZUL, fontweight="bold", loc="left")
    fig.tight_layout()
    return _guardar(fig, "fig6_factura.png")


def fig_sensibilidad():
    fig, ax = plt.subplots(figsize=(10.2, 3.1))
    dem = ["400 TWh\n(bajo)", "430 TWh\n(central)", "480 TWh\n(alto)"]
    ns = [0.22, 0.47, 1.20]
    horas = [113, 220, 533]
    b = ax.bar(dem, ns, color=[M_TEAL, M_AZUL, M_ROJO], width=0.42)
    ax.set_ylabel("% de energía no servida", fontsize=8.5, color="#4b5563")
    ax.set_ylim(0, 1.45)
    _estilo_ejes(ax)
    ax.grid(axis="y", color="#e5e7eb", linewidth=0.7)
    ax.grid(axis="x", visible=False)
    ax.tick_params(labelsize=8.5)
    for bb, v, h in zip(b, ns, horas):
        ax.text(bb.get_x() + bb.get_width() / 2, v + 0.04,
                "%.2f %% (%d h)" % (v, h), ha="center", fontsize=8.5, color="#111827")
    ax.set_title("Sensibilidad a la demanda con firmeza moderada: el escenario alto rompe el sistema",
                 fontsize=10, color=M_AZUL, fontweight="bold", loc="left")
    fig.tight_layout()
    return _guardar(fig, "fig7_sensibilidad.png")



def fig_obra_nueva():
    fig, ax = plt.subplots(figsize=(9.6, 3.2))
    etiquetas = ["Brecha caso B\n(1.744 GWh)", "Brecha caso A\n(~2.250 GWh)", "Obra nueva\n(1.600-2.900 GWh)"]
    # dos primeras: barras sólidas; la tercera: rango
    ax.barh([2], [1744], color=M_AZUL, height=0.52, label="Brecha a cubrir")
    ax.barh([1], [2250], color=M_ROJO, height=0.52)
    ax.barh([0], [1600], color=M_VERDE, height=0.52)
    ax.barh([0], [1300], left=1600, color=M_VERDE, height=0.52, alpha=0.35,
            hatch="//", edgecolor=M_VERDE)
    ax.set_yticks([2, 1, 0]); ax.set_yticklabels(etiquetas, fontsize=8, color="#4b5563")
    for y, v in ((2, 1744), (1, 2250)):
        ax.text(v + 40, y, f"{v:,}".replace(",", "."), va="center", fontsize=8, color="#111827", fontweight="bold")
    ax.text(1600 + 650, 0, "1.600-2.900", va="center", ha="center", fontsize=8,
            color="#111827", fontweight="bold")
    ax.set_xlim(0, 3300); ax.set_xlabel("GWh de almacenamiento estacional", fontsize=8, color="#4b5563")
    ax.set_title("La obra nueva cubre la brecha en los dos casos", fontsize=10, color="#111827",
                 loc="left", fontweight="bold")
    _estilo_ejes(ax)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    return _guardar(fig, "fig_obra_nueva.png")


def construir_figuras():
    figs = {
        "mix": fig_mix(),
        "almacenamiento": fig_almacenamiento(),
        "nuclear": fig_nuclear(),
        "omie": fig_omie(),
        "mecanismos": fig_mecanismos(),
        "factura": fig_factura(),
        "sensibilidad": fig_sensibilidad(),
        "alm_nuc": fig_almacenamiento_nuclear(),
        "obra_nueva": fig_obra_nueva(),
    }
    # Figuras nuevas (W10): reutiliza si ya existen en graficos/
    import figuras_nuevas as FN

    def _fig(fk, fn, default=None):
        """Llama a fn(); si falla y el archivo ya existe en graficos/, reusa el existente."""
        out = os.path.join(FIG_DIR, f"fig{k_figuración()+1}_{fk}.png")
        try:
            return fn()
        except Exception:
            # Reutilizar si ya existe
            for f in os.listdir(FIG_DIR):
                if f.endswith(f"_{fk}.png"):
                    print(f"  ! {fk}: reutilizando {f}")
                    return os.path.join(FIG_DIR, f)
            if default:
                return os.path.join(FIG_DIR, default)
            raise

    figs.update({
        "demanda": _fig("demanda", FN.fig_demanda_waterfall, "fig09_waterfall_demanda.png"),
        "despacho": _fig("despacho", FN.fig_despacho, "fig16_despacho_semanal.png"),
        "soc": _fig("soc", FN.fig_soc, "fig17_soc_h2.png"),
        "sistema": _fig("sistema", FN.mapa_sistema),
        "h2mapa": _fig("h2mapa", FN.mapa_h2),
        "interconexiones": _fig("interconexiones", FN.mapa_interconexiones),
        "corredores": _fig("corredores", FN.mapa_corredores),
        "capex": _fig("capex", FN.fig_capex_rutas, "fig10_capex_rutas.png"),
        "omie_duracion": _fig("omie_duracion", FN.fig_omie_duracion, "fig12_omie_duracion.png"),
        "pniec": _fig("pniec", FN.fig_pniec_hueco, "fig11_pniec_hueco.png"),
        "lole": _fig("lole", FN.fig_lole_anual, "fig15_lole_eens.png"),
        "dr": _fig("dr", FN.fig_dr, "fig14_dr.png"),
        "h2barrido": _fig("h2barrido", FN.fig_h2_barrido, "fig13_h2_barrido.png"),
    })
    return figs

_k_fig = 0
def k_figuración():
    global _k_fig
    _k_fig += 1
    return _k_fig


# --------------------------------------------------------------------------
# Render de bloques
# --------------------------------------------------------------------------
class Render:
    def __init__(self, ancho):
        self.story = []
        self.ancho = ancho
        self.fig_n = 0
        self.figuras = {}

    def h(self, nivel, texto):
        txt = inline(texto)
        if nivel == 1:
            self.story.append(Paragraph(txt, EST["h1"]))
            self.story.append(HRFlowable(width="100%", thickness=1.1, color=AZUL,
                                         spaceBefore=1, spaceAfter=9))
        elif nivel == 2:
            self.story.append(Paragraph(txt, EST["h2"]))
        elif nivel == 3:
            self.story.append(Paragraph(txt, EST["h3"]))
        else:
            self.story.append(Paragraph(txt, EST["h4"]))

    def p(self, texto):
        self.story.append(Paragraph(inline(texto), EST["body"]))

    def ul(self, nivel, texto):
        st = EST["bullet"] if nivel == 0 else EST["bullet2"]
        self.story.append(Paragraph(inline(texto), st, bulletText="•"))

    def ol(self, nivel, num, texto):
        st = EST["bullet"] if nivel == 0 else EST["bullet2"]
        self.story.append(Paragraph(inline(texto), st, bulletText="%d." % num))

    def quote(self, texto):
        self.story.append(Paragraph(inline(texto), EST["quote"]))

    def tabla(self, filas, aline):
        partes = trocear_tabla(filas, aline)
        self.story.append(Spacer(1, 3))
        ncol = max(len(f) for f in filas)
        for k, (f2, a2) in enumerate(partes):
            bloque = [construir_tabla(f2, a2, self.ancho)]
            if len(partes) > 1:
                bloque.insert(0, Paragraph(
                    "Tabla partida (%d/%d) · la columna «Opción» se repite; "
                    "columnas %d-%d de %d" % (k + 1, len(partes), 2 + k * 3,
                                              min(ncol, 4 + k * 3), ncol), EST["caption"]))
            self.story.append(KeepTogether(bloque))
            self.story.append(Spacer(1, 6))
        self.story.append(Spacer(1, 2))

    def hr(self):
        self.story.append(HRFlowable(width="100%", thickness=0.5, color=LINEA,
                                     spaceBefore=4, spaceAfter=6))

    def code(self, texto):
        st = ParagraphStyle("code", fontName="DejaVuMono", fontSize=7.6, leading=10,
                            backColor=colors.HexColor("#F5F7F9"), borderPadding=5,
                            leftIndent=4, textColor=NEGRO)
        self.story.append(Paragraph(esc(texto).replace("\n", "<br/>"), st))
        self.story.append(Spacer(1, 6))

    def figura(self, clave, pie):
        self.fig_n += 1
        ruta = self.figuras[clave]
        from PIL import Image as PILImage
        iw, ih = PILImage.open(ruta).size
        alto = self.ancho * ih / iw
        max_alto = 118 * mm
        ancho = self.ancho
        if alto > max_alto:
            ancho = max_alto * iw / ih
            alto = max_alto
        img = Image(ruta, width=ancho, height=alto)
        cap = Paragraph("<b>Figura %d.</b> %s" % (self.fig_n, inline(pie)), EST["caption"])
        self.story.append(KeepTogether([Spacer(1, 4), img, cap]))

    def bloques(self, bloques, salta_h1=False, offset=0, limite_nivel=None):
        for b in bloques:
            tipo = b[0]
            if tipo == "h":
                niv = b[1] + offset
                if b[1] == 1 and salta_h1:
                    continue
                if limite_nivel and niv > limite_nivel:
                    niv = limite_nivel
                self.h(niv, b[2])
            elif tipo == "p":
                self.p(b[1])
            elif tipo == "ul":
                self.ul(min(b[1], 1), b[2])
            elif tipo == "ol":
                self.ol(min(b[1], 1), b[2], b[3])
            elif tipo == "quote":
                self.quote(b[1])
            elif tipo == "tabla":
                self.tabla(b[1], b[2])
            elif tipo == "hr":
                self.hr()
            elif tipo == "code":
                self.code(b[1])


# --------------------------------------------------------------------------
# Parte III (nuclear) — contenido solo de lo que ya está en las fuentes
# --------------------------------------------------------------------------
NUCLEAR_MD = """
## Qué se pregunta y qué se responde aquí

David pidió tres cosas además del plan base: **cómo afecta no tener nuclear**, **qué pasa si se
mantienen las centrales actuales** y **qué pasaría con SMR o centrales nuevas**. Las tres están
respondidas con simulación hora a hora (8.760 h, CF medidos) y con los plazos y costes reales de la
industria. El capítulo completo, con todos los números, es el documento de W5
`variantes-nucleares.md`, que se reproduce a continuación; el delta de €/MWh para el diseño de pagos
está en `datos-nuclear-para-w6.md`, al final de esta parte.

## El hallazgo que cambia la conversación

El calendario oficial **no deja el parque nuclear en pie en 2035**. Según las órdenes vigentes
(TED/864/2026 y TED/1269/2024), Almaraz I y II, Ascó I y Cofrentes cesan en **2030**; Ascó II en
2031-2032; Vandellós II y Trillo en **2035**. Es decir, el «puente nuclear de 7,1 GW durante todo
2035» que usa el plan principal **exige prorrogar los siete reactores más allá del calendario**: no
es una decisión de mantener lo que hay, es una extensión de vida con nuevas autorizaciones del CSN
y ≈1.445 M€ de inversión (protocolo 2019). Quien diga «mantener las actuales» sin más está pidiendo,
de facto, una prórroga.

## Las cinco opciones, en una tabla

| Opción | NS 2035 | Almacén necesario | Δ CAPEX vs puente | Δ €/MWh vs puente | ¿Llega a 2035? |
|---|---|---|---|---|---|
| **Sin nuclear (A2)** | 0,30 % (150 h) | ≈4.000 GWh | +60-110 G€ | **+12-22 €/MWh** | sí, pero más caro |
| **Mantener actuales (calendario oficial)** | 0,30-0,55 % | ≈3.500-4.000 GWh | +30-70 G€ | +5-15 €/MWh | parcial: el parque se apaga en 2030-2035 |
| **Puente nuclear prorrogado (B, plan)** | 0,25 % (136 h) | ≈2.880 GWh | referencia | **0** | exige prórroga de los 7 reactores |
| **SMR** | = B | = B | 0 en 2035 | 0 en 2035 | **no**: 2035-2045, sin licencia española |
| **Centrales grandes nuevas** | = B | = B | 0 en 2035 | 0 en 2035 | **no**: 2036-2045, FOAK de 11-18 años |

La lectura corta: **sin nuclear se puede cerrar el sistema, pero cuesta +12-22 €/MWh, +20 GW de
renovables, +1.120 GWh de almacenamiento y 13-21 km² de suelo**. Y **ni los SMR ni las centrales
nuevas llegan a tiempo**: lo más avanzado del mundo (BWRX-300 en Canadá) no da energía a red antes de
2028-2030, y en España no hay ni programa ni licencia. Para 2035, la firmeza sale del almacenamiento
y del parque existente prorrogado, no de reactores nuevos.
"""

# --------------------------------------------------------------------------
# Barrido de cadenas prohibidas (informe final)
# --------------------------------------------------------------------------
CADENAS_PROHIBIDAS = [
    "W5", "W6", "W7", "W8", "W9", "W10",
    "Leo", "Virgo", "Tauro", "Escorpio", "Acuario", "Sagitario",
    "pliego", "pendiente de", "Parte I de", "Parte II de", "Parte III de",
    "W6 §", "W5 §", "W5→W6", "W6→W7",
]

def barrido_prohibido(texto):
    """Devuelve lista de (palabra, nº ocurrencias). CERO es requisito."""
    import re
    encontrados = []
    for c in CADENAS_PROHIBIDAS:
        n = len(re.findall(r'(?<!\w)' + re.escape(c) + r'(?!\w)', texto))
        if n:
            encontrados.append((c, n))
    return encontrados



# --------------------------------------------------------------------------
# Informe final: UN documento maestro, una sola voz, sin workers
# --------------------------------------------------------------------------
def on_cover_final(canv, doc):
    """Portada Aurora v10.10.0: plano de marca, filete, sin radios ni sombras."""
    canv.saveState()
    W, H = A4
    
    # Banda superior en marca-600 (más alta, más impacto)
    canv.setFillColor(AZUL)
    canv.rect(0, H - 160 * mm, W, 160 * mm, stroke=0, fill=1)
    # Filete de acento
    canv.setFillColor(ACENTO)
    canv.rect(0, H - 162 * mm, W, 3.5 * mm, stroke=0, fill=1)

    # Marca + etiqueta
    canv.setFillColor(colors.white)
    canv.setFont("DejaVu-Bold", 10)
    canv.drawString(22 * mm, H - 35 * mm, "OPENINFRAES · INFORME FINAL")
    canv.setFont("DejaVu", 8.5)
    canv.setFillColor(AZUL_TINT)
    canv.drawRightString(W - 22 * mm, H - 35 * mm, FECHA_TXT)

    # Título grande (24pt → 36pt, más aire)
    canv.setFillColor(colors.white)
    canv.setFont("DejaVu-Bold", 36)
    canv.drawString(22 * mm, H - 70 * mm, "Sistema eléctrico español")
    canv.setFont("DejaVu-Bold", 36)
    canv.drawString(22 * mm, H - 86 * mm, "100 % renovable en 2035")
    
    # Subtítulo
    canv.setFont("DejaVu", 14)
    canv.setFillColor(colors.HexColor("#dfeaff"))
    canv.drawString(22 * mm, H - 100 * mm,
                    "Física, mercado y pagos, variantes nucleares y conclusiones")

    # Descripción
    canv.setFillColor(colors.HexColor("#dfeaff"))
    canv.setFont("DejaVu", 10)
    canv.drawString(22 * mm, H - 115 * mm,
                    "Informe total y final · 14 secciones · un único apéndice de fuentes")
    canv.drawString(22 * mm, H - 123 * mm,
                    "Todas las cifras con fuente o etiqueta [MEDIDO] / [MODELO]")

    # bloque de metadatos (plano + filete, estilo Aurora)
    y = H - 165 * mm
    canv.setStrokeColor(AP.GRIS_200)
    canv.setLineWidth(0.5)
    canv.line(22 * mm, y, W - 22 * mm, y)
    y -= 8 * mm
    
    canv.setFillColor(NEGRO)
    canv.setFont("DejaVu-Bold", 9)
    canv.drawString(22 * mm, y, "Qué contiene")
    canv.setFont("DejaVu", 9)
    canv.setFillColor(GRIS)
    filas = [
        "Resumen ejecutivo y metodología de trazabilidad (§1-§2)",
        "Línea base, demanda, sistema físico, red, presupuesto y calendario (§3-§7)",
        "Variantes nucleares y diseño de mercado y pagos (§8-§9)",
        "Balance de la simulación, crítica al PNIEC, riesgos y conclusiones (§10-§13)",
        "Apéndice único de fuentes consolidadas, con URL, fecha y licencia (§14)",
    ]
    for k, f in enumerate(filas):
        canv.drawString(22 * mm, y - 8 * mm - k * 5.8 * mm, "· " + f)

    # Notas al pie (sin "borrador" — no es borrador en el PDF final)
    canv.setFillColor(GRIS)
    canv.setFont("DejaVu", 8)
    canv.drawString(22 * mm, 38 * mm, "OpenInfraES · Repo: Ntizar/OpenInfraES")
    canv.setFillColor(ACENTO_OSC)
    canv.setFont("DejaVu-Bold", 8)
    canv.drawString(22 * mm, 28 * mm,
                    "Antes de comprometer dinero: validar con datos horarios reales y estudio de red de REE.")
    canv.restoreState()


# figuras: se insertan al final de la sección que las introduce.
# Prefijos largos y exactos: el informe puede tener dos secciones con el mismo número
# (p. ej. §9.4 aparece dos veces tras una fusión) y el prefijo corto las confundiría.
FIGURAS_POR_SECCION = {
    "4. ":  [("demanda", "De 256 a 430 TWh: los cinco impulsores de la demanda. "
                         "Base 2025 de REE (MEDIDO); desglose por impulsor EY/IIT (MODELO, hipótesis del §4).")],
    "5.1 ": [("despacho", "Despacho horario de una semana de calma invernal y otra estival (2024): el déficit "
                          "se concentra en las horas sin viento ni sol. Fuente: motor v2, configuración B, ERA5 (MODELO)."),
             ("mix", "Mix de generación 2035 por escenario y potencia instalada. "
                     "Fuente: simulación propia (ERA5 + despacho 8.760 h) · 6-dic-2026.")],
    "5.2 ": [("soc", "SOC del almacén estacional de H₂ en los cinco años ERA5: se llena en primavera y se agota "
                     "en la calma de enero. Fuente: motor v2, configuración B (MODELO)."),
             ("almacenamiento", "Almacenamiento y firmeza por tecnología: GW, GWh y horas de autonomía. "
                                "Fuente: simulación propia · 6-dic-2026.")],
    "5.3 ": [("sistema", "El sistema 2035 sobre la red existente: bloques municipales eólicos y solares del §5.3, "
                         "bombeo IDAE y hubs de H₂, sobre líneas y subestaciones de 220/400 kV. "
                         "Red: IGN/OSM y REE (MEDIDO); bloques y nueva red: §5.3/§5.5 (MODELO-geo); "
                         "las líneas nuevas son trazado esquemático.")],
    "5.4 ": [("h2mapa", "Hubs de H₂ en puertos y zonas de excedente solar, con la distancia al nodo de alta tensión "
                        "más próximo. Potencial geológico (escala log): los diapiros del IGME (756 GWh) no llegan al plan "
                        "(2.000-2.500 GWh), pero las formaciones salinas admiten 1.200 TWh técnicos: el techo es el plazo, "
                        "no la geología. Fuente: UPM/IGME 2025 y Hystories/Caglayan 2020 (MEDIDO); red y puertos de "
                        "OpenInfraES (MEDIDO). Los diapiros del inventario no están georreferenciados en las fuentes disponibles.")],
    "5.5 ": [("interconexiones", "Las cinco fronteras eléctricas y su capacidad: 7,7 GW reales frente a los 15 GW de "
                                 "exportación que asumía el modelo v1; el modelo corregido exporta 4 GW. "
                                 "Fuente: capa oficial de REE (MEDIDO) y simulación v2 (MODELO).")],
    "5.6 ": [("corredores", "Corredores de bombeo en circuito cerrado sobre embalses existentes y Red Natura 2000: el desnivel "
                            "disponible (200-800 m) fija el potencial. Fuente: Boletín Hidrológico y MITECO (MEDIDO); "
                            "ubicación esquemática de los corredores del §5.6.2 (MODELO).")],
    "5.7 ": [("obra_nueva", "Cobertura de la brecha estacional con obra nueva (bombeo + desalación). "
                            "Fuente: §5.6-§5.7, modelo propio · 6-dic-2026.")],
    "6. ":  [("capex", "CAPEX por partida (255-454 G€) y las tres rutas a ~13-18 GW de firmeza: nuclear "
                       "(144-270 G€, 11-18 años), reserva CCGT (9-18 G€, 3-5 años) y almacén masivo "
                       "(540-1.150 G€, 6-15 años). Fuente: §6 y §13.8 (MODELO sobre IRENA/BNEF/IDAE/Enagás/CNMC)."),
             ("sensibilidad", "Sensibilidad del sistema a la demanda (bajo, central y alto): la energía no servida "
                              "pasa de 0,22 % (113 h) a 1,20 % (533 h). Fuente: modelo propio · 6-dic-2026.")],
    "8. ":  [("nuclear", "Variantes nucleares: CAPEX total 2026-2035 y energía no servida. "
                         "Fuente: simulación propia · 6-dic-2026.")],
    "9.2 Datos OMIE": [("omie_duracion", "Curva de duración de los 3.360 cuartos OMIE y oferta ≤0 en las siete subastas "
                                         "con curva de casación: el 69-87 % de la energía se oferta a ≤0 €/MWh y el precio "
                                         "lo fija el 0,1-1,6 % superior. Fuente: OMIE (MEDIDO)."),
                       ("omie", "Pila de ofertas OMIE: el 70-87 % de la energía se oferta a ≤0 €/MWh. "
                                "Fuente: OMIE curva_pbc, medición propia · 6-dic-2026.")],
    "9.9 La cuenta": [("factura", "Factura 2035 por componente (c€/kWh, moneda 2026). "
                                  "Fuente: CNMC 2026 + modelo propio · 6-dic-2026.")],
    "9.7 Alternativas": [("mecanismos", "Comparación de mecanismos de remuneración de la firmeza. "
                                        "Fuente: análisis propio · 6-dic-2026.")],
    "11. ": [("pniec", "PNIEC vigente (RD 986/2024) frente a lo que exige la simulación: el hueco real no está en la "
                       "FV ni en la eólica, sino en la firmeza y el almacén estacional. "
                       "Fuente: RD 986/2024 (MEDIDO) y simulación v2 (MODELO).")],
    "12.1 ": [("lole", "LOLE y energía no servida por año climático (2021-2025): 236-714 h/año frente al estándar "
                       "español de 1,5 h y la banda ERAA de 3-9 h. Fuente: simulación v2 (MODELO)."),
              ("dr", "Sensibilidad a la demanda gestionable: ni con 20 GW (el supuesto viejo, sin fuente) baja de 285 h. "
                     "Fuente: simulación v2 (MODELO)."),
              ("h2barrido", "Barrido de almacenamiento de H₂: multiplicar por 20 el plan (50.000 GWh) solo baja el peor "
                            "año de 706 a 103 h, todavía 70× el estándar. Fuente: simulación v2, ERA5 (MODELO).")],
}

# avisos que no pueden quedar enterrados (texto construido con las cifras del propio informe)
AVISOS_POR_SECCION = {
    "1. ": ("El veredicto: los dos casos cierran, con coste distinto",
            "El **caso B** (puente nuclear) cierra con **NS <0,2 %** y no necesita obra nueva. El "
            "**caso A** (sin nuclear) **sí es ejecutable** con bombeo nuevo (marino y circuito "
            "cerrado) y desalación flexible: **NS 0,2-0,3 %**, pero con **200-404 G€ adicionales** "
            "y plazos de 5-12 años. La obra nueva es más cara que el H₂ estacional pero más realista."),
    "5.4 ": ("Brecha geológica del H₂ y riesgo de plazo",
             "Las cavernas salinas españolas ofrecen **~756 GWh** reales de almacenamiento de H₂ "
             "(UPM/IGME, 2025) frente a los **2.000-2.500 GWh** que pide el plan: **brecha de 3-4×**. "
             "El pipeline de subastas de H₂ es **~0,9 GW**, 20× menor que los 22-25 GW del plan. "
             "La brecha **se cubre con obra nueva** (§5.6-§5.7): bombeo marino, circuito cerrado y "
             "desalación flexible."),
    "13.1 ": ("La conclusión central: el caso A también cierra, con obra nueva y 200-404 G€ más",
              "El **caso B** (puente nuclear) cierra con **NS <0,2 %** sin obra nueva. El **caso A** "
              "(sin nuclear) **sí es ejecutable** con bombeo marino (300-600 GWh), circuito cerrado "
              "(500-1.000 GWh) y desalación flexible (500-1.000 GWh): cubre la brecha de ~2.250 GWh, "
              "baja la NS a **0,2-0,3 %** y cuesta **200-404 G€** adicionales, con plazos de 5-12 años."),
}

TABLA_RED = [
    ["Elemento", "Cantidad", "€/km", "Total"],
    ["Líneas 400 kV (simple circuito)", "2.500 km", "339.622", "0,85 G€"],
    ["Líneas 220 kV", "2.000 km", "238.803", "0,48 G€"],
    ["**Subtotal líneas (simple)**", "", "", "**≈1,3 G€**"],
    ["Líneas 400 kV (doble circuito)", "2.500 km", "574.744", "1,44 G€"],
    ["**Subtotal líneas (doble 400 kV)**", "", "", "**≈1,9 G€**"],
    ["Subestaciones 400 kV (≈15 nuevas)", "15 × 80-120 M€", "", "1,2-1,8 G€"],
    ["Interconexiones (Francia, Marruecos)", "", "", "0,5-1,5 G€"],
    ["**Total red corregido**", "", "", "**3,0-5,2 G€**"],
]


INDICE_ESTATICO = None   # [(nivel_0based, texto, pagina)]; None -> TOC notificado (legado)


class TOCEstatico(TableOfContents):
    """Índice impreso con entradas estáticas. El TableOfContents de ReportLab no
    converge en multiBuild cuando la clave de cada entrada cambia por pasada (el
    índice impreso se queda obsoleto). Con entradas cargadas vía addEntries y
    isSatisfied() siempre True, multiBuild las renderiza en una pasada."""
    def isSatisfied(self):
        return True


def _ensamblar_informe_final(R, ancho, figs, doc):
    """Ensambla el PDF desde un único informe-final.md: sin Partes, sin workers,
    numeración continua y un solo apéndice de fuentes (el §14 del propio informe)."""
    s = R.story

    # ---- Portada (dibujada en on_cover_final) ----
    portada(s)

    # ---- Índice ----
    s.append(Paragraph("Índice", EST["h1"]))
    s.append(HRFlowable(width="100%", thickness=1.1, color=AZUL, spaceBefore=1, spaceAfter=9))
    if INDICE_ESTATICO:
        toc = TOCEstatico()
        toc.levelStyles = [EST["toc0"], EST["toc1"], EST["toc2"]]
        toc.dotsMinLevel = 0
        toc.addEntries([(nivel, texto, pag, None)
                        for nivel, texto, pag in INDICE_ESTATICO])
    else:
        toc = TableOfContents()
        toc.levelStyles = [EST["toc0"], EST["toc1"]]
        toc.dotsMinLevel = 0
    s.append(toc)
    s.append(PageBreak())

    # ---- Contenido ----
    txt = leer_md(os.path.join(HERE, "informe-final.md"))
    # el estado editorial del borrador no entra en el informe final
    txt = txt.replace("(pendiente de aprobación)", "· aprobación final")
    bloques = parse_md(txt)

    for b in bloques:
        if b[0] == "h":
            lvl = b[1]
            titulo = b[2].strip()
            if lvl == 1:
                continue                      # el título va en la portada
            if titulo.lower() == "informe total y final":
                continue
            R.h(lvl - 1, titulo)
            # figura/aviso que introduce esta sección
            for pref, items in FIGURAS_POR_SECCION.items():
                if titulo.startswith(pref):
                    for clave, pie in items:
                        R.figura(clave, pie)
            for pref, (tit, cuerpo) in AVISOS_POR_SECCION.items():
                if titulo.startswith(pref):
                    s.append(Spacer(1, 4))
                    s.append(aviso(tit, cuerpo, ancho))
                    s.append(Spacer(1, 8))
        else:
            # tabla explícita de la cuenta de red, tras el párrafo que la introduce
            if b[0] == "p" and "Cálculo con valores CNMC" in b[1]:
                R.p(b[1])
                s.append(Spacer(1, 3))
                s.append(construir_tabla(TABLA_RED, ["left", "right", "right", "right"], ancho))
                s.append(Spacer(1, 6))
            else:
                R.bloques([b], salta_h1=True, offset=0)

    # ---- Cierre ----
    s.append(Spacer(1, 10))
    s.append(HRFlowable(width="100%", thickness=0.6, color=LINEA, spaceBefore=8, spaceAfter=8))
    s.append(Paragraph(inline(
        "Documento compuesto el %s. Reproducible con un comando. Las etiquetas [MEDIDO] y [MODELO] "
        "se conservan en todo el texto." % FECHA_TXT), EST["nota"]))
    s.append(Paragraph(inline(
        "Ninguna cifra de este informe es «oficial»: es ingeniería propia con datos medidos y modelo. "
        "Antes de comprometer dinero, validar con datos horarios reales (ESIOS/ENTSO-E) y estudio de "
        "red de REE."), EST["nota"]))


# --------------------------------------------------------------------------
# Construcción del documento
# --------------------------------------------------------------------------
def aviso(titulo, cuerpo, ancho):
    """Caja de aviso destacada con lenguaje visual Aurora (warning).
    Aurora: planos + filete, sin radios, sin sombras; el warning marca lo crítico."""
    est_t = ParagraphStyle("avt", fontName="DejaVu-Bold", fontSize=9.6, leading=12.6,
                           textColor=WARNING_OSC, spaceAfter=3)
    est_c = ParagraphStyle("avc", fontName="DejaVu", fontSize=8.8, leading=12.2,
                           alignment=TA_JUSTIFY, textColor=NEGRO)
    caja = Table([[Paragraph(esc(titulo), est_t)], [Paragraph(inline(cuerpo), est_c)]],
                 colWidths=[ancho])
    caja.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), WARNING_SUAVE),   # --nz-amber-50
        ("LINEBEFORE", (0, 0), (0, -1), 3, WARNING),       # --nz-amber-600
        ("BOX", (0, 0), (-1, -1), 0.4, WARNING_TINT),      # --nz-amber-100
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 0),
        ("TOPPADDING", (0, 1), (-1, 1), 2),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 9),
    ]))
    return caja


def portada(story):
    story.append(NextPageTemplate("body"))
    story.append(PageBreak())


def parte(story, titulo, subtitulo=None):
    story.append(PageBreak())
    story.append(Spacer(1, 26 * mm))
    story.append(Paragraph(esc(titulo), ParagraphStyle(
        "H1", fontName="DejaVu-Bold", fontSize=26, leading=31, textColor=AZUL)))
    story.append(Spacer(1, 4 * mm))
    if subtitulo:
        story.append(Paragraph(esc(subtitulo), ParagraphStyle(
            "partesub", fontName="DejaVu", fontSize=11.5, leading=16, textColor=GRIS)))
    story.append(HRFlowable(width="55%", thickness=1.6, color=TEAL,
                            spaceBefore=6 * mm, spaceAfter=10 * mm, hAlign="LEFT"))


def main():
    global INDICE_ESTATICO
    faltan = [k for k in ("plan", "resumen", "mercado") if not os.path.exists(os.path.join(HERE, SRC[k]))]

    # ---- Informe final (W8): si existe, es la ÚNICA fuente ----
    if os.path.exists(os.path.join(HERE, "informe-final.md")):
        print("· Generando gráficos…")
        figs = construir_figuras()
        ancho = A4[0] - 40 * mm

        def compilar():
            """Ensambla y compila una vez con el INDICE_ESTATICO vigente."""
            doc = PlanDoc(OUT_PDF, final=True)
            doc.addPageTemplates([
                PageTemplate(id="cover", frames=[Frame(AP.MARGEN_IZQ, AP.MARGEN_ABA, A4[0] - AP.MARGEN_IZQ - AP.MARGEN_DER,
                                                       A4[1] - AP.MARGEN_ARR - AP.MARGEN_ABA, id="cf",
                                                       leftPadding=0, rightPadding=0,
                                                       topPadding=0, bottomPadding=0)],
                             onPage=on_cover_final),
                PageTemplate(id="body", frames=[Frame(AP.MARGEN_IZQ, AP.MARGEN_ABA, A4[0] - AP.MARGEN_IZQ - AP.MARGEN_DER,
                                                      A4[1] - AP.MARGEN_ARR - AP.MARGEN_ABA, id="bf",
                                                      leftPadding=0, rightPadding=0,
                                                      topPadding=0, bottomPadding=0)],
                             onPage=on_body),
            ])
            R = Render(ancho)
            R.figuras = figs
            _ensamblar_informe_final(R, ancho, figs, doc)
            doc.multiBuild(R.story)

        import pymupdf as _pm

        def _outline():
            """(nivel, titulo, pagina) del outline del PDF ya compilado."""
            d = _pm.open(OUT_PDF)
            entradas = [(l, t, p) for l, t, p in d.get_toc()]
            d.close()
            return entradas

        if not os.path.exists(OUT_PDF):
            INDICE_ESTATICO = None
            compilar()                       # bootstrap con TOC legado

        # Índice impreso estático en dos pasadas: las páginas reales salen del
        # outline (correcto). Se itera hasta que índice impreso == outline.
        paginas = [(l - 1, t, 0) for l, t, p in _outline()]   # páginas dummy
        convergio = False
        for intento in range(1, 5):
            INDICE_ESTATICO = paginas
            print("· Compilando informe final (índice estático, intento %d, %d entradas)…"
                  % (intento, len(paginas)))
            compilar()
            outline = _outline()
            nuevas = [(l - 1, t, p) for l, t, p in outline]
            if nuevas == paginas:
                convergio = True
                print("· ✅ Índice estable: %d entradas coinciden con el outline."
                      % len(outline))
                break
            paginas = nuevas
        if not convergio:
            print("· ⚠️ El índice no convergió en 4 intentos.")
        print("· Hecho:", OUT_PDF)
        print("· Tamaño: %.1f KB" % (os.path.getsize(OUT_PDF) / 1024))

        # Post-build: barrido de cadenas prohibidas sobre el PDF
        try:
            import pymupdf as pymupdf_mod
            d = pymupdf_mod.open(OUT_PDF)
            txt = " ".join(p.get_text() for p in d)
            mal = barrido_prohibido(txt)
            if mal:
                print("  ⚠️ BARRIDO: cadenas prohibidas encontradas:")
                for c, n in mal:
                    print("     %-30s %d" % (c, n))
            else:
                print("  ✅ BARRIDO: 0 cadenas prohibidas")
        except ImportError:
            print("  (pymupdf no disponible — barrido saltado)")
        return

    if faltan:
        sys.exit("Faltan fuentes obligatorias: %s" % faltan)

    print("· Generando gráficos…")
    figs = construir_figuras()

    doc = PlanDoc(OUT_PDF)
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[Frame(20 * mm, 18 * mm, A4[0] - 40 * mm,
                                               A4[1] - 42 * mm, id="cf",
                                               leftPadding=0, rightPadding=0,
                                               topPadding=0, bottomPadding=0)],
                     onPage=on_cover),
        PageTemplate(id="body", frames=[Frame(20 * mm, 18 * mm, A4[0] - 40 * mm,
                                              A4[1] - 42 * mm, id="bf",
                                              leftPadding=0, rightPadding=0,
                                              topPadding=0, bottomPadding=0)],
                     onPage=on_body),
    ])
    ancho = A4[0] - 40 * mm
    R = Render(ancho)
    R.figuras = figs
    s = R.story

    # ---- Portada (dibujada en on_cover) ----
    portada(s)

    # ---- Índice ----
    s.append(Paragraph("Índice", EST["h1"]))
    s.append(HRFlowable(width="100%", thickness=1.1, color=AZUL, spaceBefore=1, spaceAfter=9))
    toc = TableOfContents()
    toc.levelStyles = [EST["toc0"], EST["toc1"]]
    toc.dotsMinLevel = 0
    s.append(toc)

    # ---- Nota de edición ----
    s.append(PageBreak())
    s.append(Paragraph("Nota de esta edición", EST["h1"]))
    s.append(HRFlowable(width="100%", thickness=1.1, color=AZUL, spaceBefore=1, spaceAfter=9))
    s.append(Paragraph(inline(
        "Este PDF compila **en un solo documento** el plan físico del sistema eléctrico español a "
        "2035 (13 secciones, W5), el diseño de mercado y pagos (W6) y el capítulo nuclear. Está "
        "compuesto con la cadena propia de la VM (ReportLab + matplotlib, sin pandoc ni Chrome): el "
        "índice es navegable como marcadores del PDF y las tablas se ajustan al ancho de página. "
        "Todas las cifras conservan su etiqueta **[MEDIDO]** o **[MODELO]** y su fuente; los "
        "apéndices reproducen la trazabilidad completa (fuentes W5, fuentes W6 y pliego de datos)."), EST["body"]))
    s.append(Paragraph(inline(
        "**Estado del contenido:** completo. La Parte III incluye las cinco variantes nucleares "
        "—sin nuclear, mantener las actuales, puente prorrogado, SMR y centrales grandes nuevas— con "
        "su tabla comparativa y el delta de €/MWh que cierra el diseño de pagos. Lo único que sigue "
        "abierto es lo que ninguna fuente pública permite hoy: ofertas individuales de OMIE y demanda "
        "horaria real de la ventana de simulación para auditar un pay-as-bid con rigor (W6 §4.5). "
        "Ninguna cifra es «oficial»: es ingeniería propia con dato medido más modelo."), EST["body"]))
    s.append(Paragraph(inline(
        "**Limitaciones que este informe declara y no esconde** (las tres que más pesan): (1) el CAPEX "
        "del hidrógeno —almacén en caverna y turbinas— no tiene fuente verificada y mueve 44-148 G€, "
        "la mayor incertidumbre del presupuesto; (2) los kilómetros de red son una geo-estimación "
        "sobre corredores, no proyectos trazados uno a uno; (3) el balance de la simulación cierra en "
        "±3 %, no exacto, por las pérdidas de round-trip del H₂ al 42 %. Donde una cifra no tiene "
        "fuente, el documento lo dice («no disponible») en vez de rellenarla."), EST["body"]))
    s.append(Paragraph(inline(
        "**Estado:** borrador sin commitear, pendiente del visto bueno de David. Fecha de corte: %s." % FECHA_TXT),
        EST["nota"]))

    # ---- Resumen ejecutivo ----
    s.append(PageBreak())
    txt = leer_md(SRC["resumen"])
    bl = parse_md(txt)
    s.append(Paragraph("Resumen ejecutivo", EST["h1"]))
    s.append(HRFlowable(width="100%", thickness=1.1, color=AZUL, spaceBefore=1, spaceAfter=9))
    s.append(aviso(
        "Antes de nada: el calendario oficial deja el parque nuclear vacío en 2035",
        "Según la Orden TED/864/2026 y el calendario CSN/BOE, **Almaraz I+II, Ascó I y Cofrentes "
        "cesan en 2030**, Ascó II en 2031-2032 y **Vandellós II y Trillo en 2035**. En 2035 no queda "
        "ningún reactor operativo por calendario: el «puente nuclear» del escenario B —la opción que "
        "este plan recomienda— **depende de prorrogar los siete reactores** (nuevas licencias del CSN "
        "y ≈1.445 M€ de extensión de vida, protocolo 2019), algo que hoy no está autorizado. Y las "
        "alternativas nuevas no llegan: **los SMR no estarán operativos antes de 2035-2045 y las "
        "centrales grandes nuevas, antes de 2036-2045** (11-18 años de obra, FOAK, sin licencia "
        "española; LCOE nuclear nueva 141-220 $/MWh frente a 37-70 del renovable). Cerrar sin nuclear "
        "es posible, pero cuesta **+12-22 €/MWh, +20 GW de renovables y +1.120 GWh de almacenamiento**. "
        "Referencia legal: Orden TED/864/2026, BOE-A-2026-17756 (14-ago-2026). Fuente: "
        "`variantes-nucleares.md` (W5), plan §14 y W6 §3.3bis.",
        ancho))
    s.append(Spacer(1, 7))
    esc = [["Escenario nuclear en 2035", "€/MWh sin impuestos", "c€/kWh con IEE + IVA", "Qué implica"],
           ["**B — Puente prorrogado** (plan)", "**129**", "**16,4**", "prórroga de los 7 reactores, no autorizada hoy"],
           ["**B oficial** — calendario vigente", "**134-144**", "**17,0-18,3**", "solo Vandellós II y Trillo hasta may-2035"],
           ["**A — Sin nuclear** (caso probable)", "**141-151**", "**17,9-19,2**", "firmeza 38→50-60; red 33→34-35; energía 38→40"]]
    s.append(construir_tabla(esc, ["left", "right", "right", "left"], ancho))
    s.append(Paragraph(inline(
        "El sobrecoste de A se reparte en firmeza +12-22 €/MWh (más baterías, H₂ y demanda gestionable: "
        "+15 GW de baterías, +10 GW de electrolizador, +1.000 GWh de almacén de H₂, +10 GW de turbina y "
        "+5 GW de DR; Δ CAPEX de firmeza 45-89 G€), red +1-2 €/MWh y energía ~38-40 €/MWh. Fuente: "
        "W6 §3.3bis y `datos-nuclear-para-w6.md`."), EST["caption"]))
    s.append(Spacer(1, 8))
    R.bloques(bl, salta_h1=True, offset=0)
    R.figura("mix", "Generación y potencia del escenario B recomendado. Fuente: plan §4 y pliego "
                    "W5→W6 (modelo, CF medidos 2025) · 6-dic-2026.")

    # ---- Parte I: sistema físico ----
    parte(s, "Parte I · El sistema físico",
          "Plan de ingeniería verificado — 13 secciones: balance, demanda, mix, almacenamiento, "
          "ubicaciones, red, presupuesto, calendario, crítica al PNIEC y límites del modelo.")
    txt = leer_md(SRC["plan"])
    R.bloques(parse_md(txt), salta_h1=True, offset=0)
    # figuras intercaladas no es trivial sin marcar anclas: van al final de la parte
    R.figura("almacenamiento", "Almacenamiento por tecnología: potencia, energía y autonomía. "
                               "Fuente: plan §5 (modelo) · 6-dic-2026.")
    R.figura("sensibilidad", "Sensibilidad de la energía no servida a la demanda. Fuente: plan §4 "
                             "(modelo) · 6-dic-2026.")
    R.figura("nuclear", "Variantes nucleares: CAPEX total y energía no servida de cada opción. "
                        "Fuente: plan §14 y `variantes-nucleares.md` (W5) · 6-dic-2026.")

    # ---- Parte II: mercado y pagos ----
    parte(s, "Parte II · Mercado y pagos",
          "Cómo se forma el precio hoy, qué mecanismos existen, qué se propone para 2035 y cuánto "
          "llega a la factura. Documento W6, versión 1.0.")
    txt = leer_md(SRC["mercado"])
    R.bloques(parse_md(txt), salta_h1=True, offset=0)
    R.figura("omie", "Curvas de casación de OMIE, 7 días representativos: precio medio marginal y "
                     "fracción de energía ofertada a ≤0 €/MWh. Fuente: OMIE `curva_pbc`, medición W6 "
                     "· 6-dic-2026.")
    R.figura("mecanismos", "Comparación de mecanismos sobre los mismos 35 días de OMIE: media y "
                           "desviación diaria. Fuente: W6 §4.2 (medición propia) · 6-dic-2026.")
    R.figura("factura", "Factura doméstica por componente, sin impuestos: CNMC (2026) frente al diseño "
                        "2035 con puente nuclear y sin nuclear (punto medio del rango de W6). "
                        "Fuente: CNMC (jul-2026), W6 §3.3 y §3.3bis · 6-dic-2026.")

    # ---- Parte III: nuclear ----
    parte(s, "Parte III · La nuclear",
          "Sin nuclear, con nuclear como puente y las variantes nuevas. Lo publicado, lo que se "
          "recomienda y lo que aún falta.")
    R.bloques(parse_md(NUCLEAR_MD), salta_h1=True, offset=0)
    R.figura("nuclear", "CAPEX total y energía no servida de las variantes nucleares. Fuente: "
                        "`variantes-nucleares.md` §E y `datos-nuclear-para-w6.md` (W5, modelo + "
                        "medido) · 6-dic-2026.")
    if os.path.exists(os.path.join(HERE, SRC["nuclear"])):
        s.append(PageBreak())
        s.append(Paragraph("Variantes nucleares — documento completo (W5)", EST["h1"]))
        s.append(HRFlowable(width="100%", thickness=1.1, color=AZUL, spaceBefore=1, spaceAfter=9))
        R.bloques(parse_md(leer_md(SRC["nuclear"])), salta_h1=True, offset=0)
        R.figura("alm_nuc", "Energía almacenada por tecnología: puente nuclear frente a sin nuclear. "
                            "Fuente: `variantes-nucleares.md` §A y §B (W5, modelo) · 6-dic-2026.")
    if os.path.exists(os.path.join(HERE, SRC["nuclear_datos"])) and \
            os.path.exists(os.path.join(HERE, SRC["nuclear"])):
        s.append(PageBreak())
        s.append(Paragraph("Delta de €/MWh para el diseño de pagos (W5 → W6)", EST["h1"]))
        s.append(HRFlowable(width="100%", thickness=1.1, color=AZUL, spaceBefore=1, spaceAfter=9))
        R.bloques(parse_md(leer_md(SRC["nuclear_datos"])), salta_h1=True, offset=0)

    # ---- Apéndices ----
    parte(s, "Apéndices", "Trazabilidad completa: fuentes, metodología y glosario.")
    s.append(Paragraph("Apéndice A · Fuentes del plan físico (W5)", EST["h1"]))
    s.append(HRFlowable(width="100%", thickness=1.1, color=AZUL, spaceBefore=1, spaceAfter=9))
    R.bloques(parse_md(leer_md(SRC["fuentes"])), salta_h1=True, offset=0)

    s.append(PageBreak())
    s.append(Paragraph("Apéndice B · Fuentes del mercado y pagos (W6)", EST["h1"]))
    s.append(HRFlowable(width="100%", thickness=1.1, color=AZUL, spaceBefore=1, spaceAfter=9))
    R.bloques(parse_md(leer_md(SRC["fuentes_mercado"])), salta_h1=True, offset=0)

    s.append(PageBreak())
    s.append(Paragraph("Apéndice C · Pliego de datos W5 → W6", EST["h1"]))
    s.append(HRFlowable(width="100%", thickness=1.1, color=AZUL, spaceBefore=1, spaceAfter=9))
    R.bloques(parse_md(leer_md(SRC["pliego"])), salta_h1=True, offset=0)

    s.append(PageBreak())
    s.append(Paragraph("Apéndice D · Glosario", EST["h1"]))
    s.append(HRFlowable(width="100%", thickness=1.1, color=AZUL, spaceBefore=1, spaceAfter=9))
    gloss = """
- **OMIE:** operador del mercado ibérico (mercado diario e intradiario).
- **Casación marginal / pay-as-clear:** todos los casados cobran el precio de la última oferta aceptada.
- **Pay-as-bid:** cada oferta casada cobra su propio precio.
- **CfD:** contrato por diferencias; fija un precio (strike) y liquida la diferencia con el mercado.
- **PPA:** contrato bilateral de compraventa de energía a plazo.
- **LMP:** precio marginal local (nodal).
- **Firmeza:** capacidad disponible en horas de estrés.
- **Grid-forming:** inversor que sostiene tensión y frecuencia como una máquina síncrona.
- **FSE:** facturación media de peajes, cargos y energía (CNMC).
- **NS (energía no servida):** demanda que no se puede cubrir con los recursos disponibles, en % y horas.
- **Vertido:** energía renovable que se produce y no se puede absorber ni almacenar.
- **IEE:** impuesto especial sobre la electricidad (5,11269632 % en dic-2026).
- **SMR:** reactor modular pequeño (small modular reactor).
- **PBC:** ofertas de compra y venta de OMIE (`curva_pbc`) con precio, potencia y marca de casada.
"""
    R.bloques(parse_md(gloss), offset=0)

    s.append(Spacer(1, 10))
    s.append(HRFlowable(width="100%", thickness=0.6, color=LINEA, spaceBefore=8, spaceAfter=8))
    s.append(Paragraph(inline(
        "Documento compuesto el %s con `build_pdf.py` (ReportLab + matplotlib) sobre los documentos "
        "W5 y W6 de OpenInfraES. Sin commitear. Reproducible con un comando." % FECHA_TXT), EST["nota"]))
    s.append(Paragraph(inline(
        "Ninguna cifra de este informe es «oficial»: es ingeniería propia con datos medidos y modelo. "
        "Antes de comprometer dinero, validar con datos horarios reales (ESIOS/ENTSO-E) y estudio de "
        "red de REE."), EST["nota"]))

    print("· Componiendo PDF (%d flujos)…" % len(s))
    doc.multiBuild(s)
    print("· Hecho:", OUT_PDF)
    print("· Tamaño: %.1f KB" % (os.path.getsize(OUT_PDF) / 1024))


if __name__ == "__main__":
    main()
