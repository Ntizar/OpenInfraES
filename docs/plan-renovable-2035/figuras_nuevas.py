#!/usr/bin/env python3
"""Figuras nuevas del informe 2035 (W10): 4 mapas + 9 gráficos.

REGLA: cada figura sale de datos reales —
  · capas de OpenInfraES (datos/*.geojson, repo Ntizar/OpenInfraES),
  · salidas del barrido plan2035 (resultados_v2.json, sens_out.txt,
    sweep_f1.json, serie_horaria.npz generada por exportar_horario.py,
    que reproduce resultados_v2.json al decimal),
  · datos OMIE del workstream W6 (omie_hist.json: 35 días, 3.360 cuartos)
    y la tabla de casación de §9.4 del propio informe,
  · cifras del informe-final.md con su fuente citada en el pie.

Estilo: paleta Aurora v10.10.0 (tokens --nz-*, tag v10.10.0 del repo Aurora):
  marca-500 #417eff · marca-600 #2563eb · marca-700 #1350d7 · marca-800 #1041b0
  marca-300 #a0c0ff · acento-500 #f97316 · acento-600 #cb5a00 · acento-700 #a84900
  gray-400 #9ca3af · gray-500 #6b7280 · gray-600 #4b5563 · gray-900 #111827
  red-600 #dc2626 · amber-600 #d97706 · green-600 #16a34a
200 dpi no: 300 dpi de impresión. Tipografía DejaVu Sans (la del PDF).

Uso:  python figuras_nuevas.py            # todas
      python figuras_nuevas.py disp soc  # por nombre
"""
import json, os, re, sys, unicodedata, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import rcParams
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.patches import Polygon as MplPolygon, FancyArrowPatch
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))          # .../OpenInfraES
DATOS = os.path.join(REPO, "datos")
GRAF = os.path.join(HERE, "graficos")
SCRATCH = "/home/nan/.hermes/cache/scratch/plan2035"
SCRATCH_W6 = "/home/nan/.hermes/cache/scratch/w6"

# ---------- Aurora v10.10.0 ----------
AZUL = "#2563eb"; AZUL_MED = "#1350d7"; AZUL_OSC = "#1041b0"; AZUL_CLARO = "#a0c0ff"
TEAL = "#417eff"; NARANJA = "#f97316"; NARANJA_OSC = "#cb5a00"; MARRON = "#a84900"
VERDE = "#16a34a"; AMBAR = "#d97706"; ROJO = "#dc2626"
GRIS = "#6b7280"; GRIS_MED = "#4b5563"; GRIS_CLARO = "#9ca3af"
NEGRO = "#111827"; LINEA = "#e5e7eb"; FONDO_EJE = "#f2f7fb"; TIERRA = "#fbfcfd"

rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8.4,
    "axes.edgecolor": "#d7dce2", "axes.linewidth": 0.7,
    "axes.titlesize": 10.2, "axes.titleweight": "bold",
    "axes.titlecolor": NEGRO, "axes.labelcolor": GRIS_MED,
    "xtick.color": GRIS, "ytick.color": GRIS,
    "xtick.labelsize": 7.6, "ytick.labelsize": 7.6,
    "legend.fontsize": 7.2, "legend.frameon": False,
    "figure.facecolor": "white", "savefig.facecolor": "white",
})


def _eje(ax, grid="y"):
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis=grid, color=LINEA, lw=0.7, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=2.5, width=0.6)


def _fuente(fig, texto, x=0.99):
    fig.text(x, -0.02, texto, ha="right", va="top", fontsize=6.3, color=GRIS)


def _guardar(fig, nombre):
    ruta = os.path.join(GRAF, nombre)
    fig.savefig(ruta, dpi=300, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print("  ·", nombre)
    return ruta


# =====================================================================
# 1. Gráfico 12 — waterfall de la demanda 2025→2035 (§4)
# =====================================================================
def fig_demanda_waterfall():
    pasos = [("2025\nREE", 256, None), ("Industria", 55, "industria <400 °C"),
             ("Transporte", 40, "VE"), ("Calor", 30, "bombas de calor"),
             ("Data centers", 25, "DCs"), ("Otros vectores", 24, "H₂/puertos/desal.")]
    total = 430
    fig, ax = plt.subplots(figsize=(7.0, 3.25))
    x = np.arange(len(pasos) + 1)
    base = 0
    for i, (lab, v, _) in enumerate(pasos):
        ax.bar(i, v, bottom=base, width=0.62,
               color=GRIS_CLARO if i == 0 else AZUL, edgecolor="white", lw=0.8, zorder=3)
        ax.text(i, base + v + 6, f"{v:+d}" if i else f"{v}", ha="center", fontsize=8.2,
                color=NEGRO, fontweight="bold")
        if i:
            ax.plot([i - 0.31, i + 0.31], [base, base], color=GRIS, lw=0.7, zorder=2)
        base += v
    ax.bar(len(pasos), total, width=0.62, color=AZUL_OSC, edgecolor="white", lw=0.8, zorder=3)
    ax.text(len(pasos), total + 6, f"{total}", ha="center", fontsize=8.6,
            color=NEGRO, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([p[0] for p in pasos] + ["2035\ncentral"], fontsize=7.4)
    ax.set_ylim(0, 500); ax.set_ylabel("TWh/año")
    ax.set_title("De 256 a 430 TWh: cinco impulsores de la demanda", loc="left", pad=10)
    _eje(ax)
    _fuente(fig, "Base 2025: REE (MEDIDO) · desglose por impulsor: EY/IIT (MODELO, hipótesis §4)")
    return _guardar(fig, "fig09_waterfall_demanda.png")


# =====================================================================
# 2. Gráfico 13 — CAPEX por partida y las tres rutas de firmeza (§6, §13.8)
# =====================================================================
def fig_capex_rutas():
    partidas = [
        ("Eólica nueva (53 GW)", 51, 64, "bien"),
        ("Solar FV (67 GW)", 43, 57, "bien"),
        ("Baterías (180 GWh)", 23, 32, "bien"),
        ("Bombeo potencia (12 GW)", 4.4, 13.2, "bien"),
        ("Bombeo energía (150 GWh)", 5.4, 22.5, "bien"),
        ("CSP (2,7 GW)", 9.2, 9.2, "bien"),
        ("Electrolizadores (25 GW)", 40, 40, "bien"),
        ("Red (4.500 km)", 3.0, 5.2, "bien"),
        ("Repowering eólico (43 GW)", 24, 32, "est"),
        ("Almacén H₂ (2.500 GWh)", 25, 125, "est"),
        ("Turbinas H₂ (45 GW)", 27, 54, "est"),
    ]
    fig = plt.figure(figsize=(7.2, 3.75))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 1.0], wspace=0.42,
                          left=0.015, right=0.985, top=0.86, bottom=0.12)
    ax = fig.add_subplot(gs[0])
    y = np.arange(len(partidas))[::-1]
    for yi, (lab, lo, hi, kind) in zip(y, partidas):
        col = AZUL if kind == "bien" else AMBAR
        ax.barh(yi, hi - lo if hi > lo else 1.6, left=lo if hi > lo else lo - 0.8,
                height=0.62, color=col, alpha=0.85 if kind == "bien" else 0.6,
                hatch=None if kind == "bien" else "///", edgecolor="white", lw=0.6, zorder=3)
        txt = f"{lo:g}" if hi == lo else f"{lo:g}–{hi:g}"
        ax.text(hi + 3, yi, txt, va="center", fontsize=7.2, color=NEGRO)
    ax.set_yticks(y); ax.set_yticklabels([p[0] for p in partidas], fontsize=7.3)
    ax.set_xlim(0, 150); ax.set_xlabel("G€ (2026-2035)")
    ax.set_title("CAPEX por partida · total 255–454 G€", loc="left", pad=8)
    _eje(ax, grid="x")
    h = [Line2D([], [], color=AZUL, lw=6, label="núcleo bien fuente (179–243 G€)"),
         Line2D([], [], color=AMBAR, lw=6, alpha=0.6, label="estimación sin fuente (76–211 G€)")]
    ax.legend(handles=h, loc="lower right", fontsize=6.6)

    ax2 = fig.add_subplot(gs[1])
    rutas = [("Nuclear nueva\n+18 GW", 144, 270, "11–18 años · no llega a 2035", AZUL),
             ("Reserva CCGT\nH₂-ready +13-18 GW", 9, 18, "3–5 años · rompe el 100 % ren.", AMBAR),
             ("Almacén masivo\n+renovables", 540, 1150, "6–15 años · no llega a 2035", NARANJA)]
    yy = np.arange(len(rutas))[::-1]
    for yi, (lab, lo, hi, nota, col) in zip(yy, rutas):
        ax2.barh(yi, hi - lo, left=lo, height=0.5, color=col, alpha=0.85, zorder=3)
        ax2.text(lo * 1.12, yi + 0.36, f"{lo:g}–{hi:g} G€ · {nota}", fontsize=6.8, color=GRIS_MED)
    ax2.set_xscale("log"); ax2.set_xlim(5, 3000)
    ax2.set_yticks(yy); ax2.set_yticklabels([r[0] for r in rutas], fontsize=7.2)
    ax2.set_xlabel("G€ (escala log)")
    ax2.set_title("Tres rutas a ~13-18 GW de firmeza", loc="left", pad=8)
    _eje(ax2, grid="x")
    _fuente(fig, "Fuente: §6 (IRENA/BNEF/IDAE/Enagás/CNMC) y §13.8 (MODELO) · moneda 2026")
    return _guardar(fig, "fig10_capex_rutas.png")


# =====================================================================
# 3. Gráfico 14 — PNIEC vigente vs lo que pide la simulación (§11)
# =====================================================================
def fig_pniec_hueco():
    filas = [
        ("Solar FV", 76, 110, 110),
        ("Eólica", 62, 130, 130),
        ("Almacenamiento (GW)", 22.5, 55, 80),
        ("Electrolizadores", 12, 25, 25),
    ]
    fig, ax = plt.subplots(figsize=(6.9, 3.2))
    y = np.arange(len(filas))[::-1]
    for yi, (lab, p, lo, hi) in zip(y, filas):
        ax.plot([p, lo], [yi, yi], color=GRIS_CLARO, lw=1.6, zorder=2)
        if hi > lo:
            ax.plot([lo, hi], [yi, yi], color=AZUL, lw=6, alpha=0.25, solid_capstyle="butt", zorder=3)
        ax.scatter([p], [yi], s=90, color=GRIS_CLARO, edgecolor="white", lw=1.1, zorder=4)
        ax.scatter([hi], [yi], s=110, color=AZUL, edgecolor="white", lw=1.1, zorder=5)
        ax.text(p - 3, yi, f"{p:g}", ha="right", va="center", fontsize=7.6, color=GRIS_MED)
        ax.text(hi + 3, yi, f"{lo:g}–{hi:g}" if hi > lo else f"{hi:g}", va="center",
                fontsize=7.6, color=AZUL_MED, fontweight="bold")
    ax.set_yticks(y); ax.set_yticklabels([f[0] for f in filas], fontsize=7.8)
    ax.set_xlim(0, 145); ax.set_xlabel("GW en 2030 (PNIEC) / 2035 (simulación)")
    ax.set_title("PNIEC vigente (gris) frente a lo que exige la simulación (azul)", loc="left", pad=8)
    _eje(ax, grid="x")
    ax.text(0.985, 0.04, "Almacén estacional: el PNIEC fija 10 GW (sin GWh);\n"
            "el plan pide 2.000–2.500 GWh (§11)",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=6.8, color=GRIS_MED)
    _fuente(fig, "PNIEC: RD 986/2024, tabla §11 (MEDIDO) · necesidades: simulación v2 (MODELO)")
    return _guardar(fig, "fig11_pniec_hueco.png")


# =====================================================================
# 4. Gráfico 11 — curva de duración OMIE 35 días + oferta ≤0 (§9.2-9.4)
# =====================================================================
def fig_omie_duracion():
    h = json.load(open(os.path.join(SCRATCH_W6, "omie_hist.json")))
    precios = []
    for d in h["dias"]:
        precios += [q["es"] for q in d["horas"] if q.get("es") is not None]
    p = np.sort(np.array(precios))[::-1]
    n = len(p); x = np.arange(n) / n * 100.0
    fig = plt.figure(figsize=(7.2, 3.3))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.55, 1.0], wspace=0.32,
                          left=0.015, right=0.985, top=0.86, bottom=0.13)
    ax = fig.add_subplot(gs[0])
    ax.fill_between(x, p, 0, color=AZUL, alpha=0.14, lw=0)
    neg = p <= 0
    if neg.any():
        ax.fill_between(x[neg], p[neg], 0, color=ROJO, alpha=0.45, lw=0)
    ax.plot(x, p, color=AZUL_MED, lw=1.6, zorder=4)
    ax.axhline(0, color=GRIS_MED, lw=0.7)
    ax.set_xlim(0, 100); ax.set_ylim(-20, 400)
    ax.set_xlabel("% de cuartos (ordenados de mayor a menor precio)")
    ax.set_ylabel("€/MWh")
    share_neg = (p < 0).mean() * 100
    share_le0 = (p <= 0).mean() * 100
    share_bajo20 = (p < 20).mean() * 100
    ax.annotate(f"{share_neg:.1f} % de cuartos con precio negativo\n"
                f"{share_le0:.1f} % ≤0 €/MWh · {share_bajo20:.1f} % <20 €/MWh",
                xy=(max(share_le0 + 1, 2), 8), xytext=(18, 120), fontsize=7.2, color=NEGRO,
                arrowprops=dict(arrowstyle="-", color=GRIS, lw=0.7))
    ax.text(2, 355, f"mediana {np.median(p):.0f} €/MWh · media {p.mean():.0f} €/MWh",
            fontsize=7.2, color=GRIS_MED)
    ax.set_title("Curva de duración · %s cuartos (1-nov a 5-dic-2026)" % f"{n:,}".replace(",", "."),
                 loc="left", pad=8)
    _eje(ax)

    ax2 = fig.add_subplot(gs[1])
    dias = ["19-nov", "22-nov", "25-nov", "29-nov", "2-dic", "4-dic", "5-dic"]
    le0 = [87.4, 84.8, 81.4, 69.4, 73.2, 72.9, 75.6]
    fringe = [1.4, 1.6, 0.6, 0.2, 0.1, 0.1, 0.1]
    xs = np.arange(len(dias))
    ax2.bar(xs, le0, width=0.62, color=AZUL, alpha=0.8, zorder=3)
    for xi, v in zip(xs, le0):
        ax2.text(xi, v + 1.6, f"{v:.0f}", ha="center", fontsize=6.6, color=NEGRO)
    ax2.set_ylim(0, 105); ax2.set_xticks(xs); ax2.set_xticklabels(dias, rotation=38, fontsize=6.4)
    ax2.set_ylabel("% de energía casada ≤0 €/MWh", color=AZUL_MED)
    ax2b = ax2.twinx()
    ax2b.plot(xs, fringe, color=ROJO, marker="o", ms=3.4, lw=1.3, zorder=5)
    ax2b.set_ylim(0, 2.2); ax2b.set_ylabel("% que fija el precio", color=ROJO, fontsize=7.2)
    ax2b.tick_params(colors=ROJO, labelsize=6.6)
    for sp in ("top",):
        ax2b.spines[sp].set_visible(False)
    ax2.set_title("Oferta ≤0 y franja que fija el precio", loc="left", pad=8)
    _eje(ax2)
    _fuente(fig, "OMIE MARGINALPDBC 35 días (MEDIDO, W6) · curvas de casación 7 días (MEDIDO, §9.4)")
    return _guardar(fig, "fig12_omie_duracion.png")


# =====================================================================
# 5. Gráfico 10 — barrido H₂: LOLE del peor año vs GWh (§13.8)
# =====================================================================
def fig_h2_barrido():
    d = json.load(open(os.path.join(SCRATCH, "sweep_f1.json")))
    g = np.array([r["h2_gwh"] for r in d], float)
    lole = np.array([r["lole_max"] for r in d], float)
    fig, ax = plt.subplots(figsize=(6.8, 3.3))
    ax.axhspan(3, 9, color=AMBAR, alpha=0.14, lw=0)
    ax.axhline(1.5, color=ROJO, lw=1.3, ls="--")
    ax.text(50000, 1.55, "estándar español 1,5 h/año (BOE-A-2025-14438)", fontsize=6.8,
            color=ROJO, va="bottom", ha="right",
            bbox=dict(facecolor="white", edgecolor="none", pad=1.2), zorder=6)
    ax.text(2050, 4.2, "banda ERAA 3-9 h", fontsize=6.6, color=MARRON)
    ax.plot(g, lole, color=AZUL, lw=1.8, marker="o", ms=4.2, zorder=4)
    for xi, yi in zip(g, lole):
        if xi in (2000, 10000, 50000):
            ax.annotate(f"{yi:.0f} h", (xi, yi), textcoords="offset points", xytext=(4, 7),
                        fontsize=7, color=NEGRO)
    ax.annotate("plan B: 2.000 GWh", xy=(2000, 706), xytext=(2400, 300),
                fontsize=7, color=GRIS_MED, arrowprops=dict(arrowstyle="->", color=GRIS, lw=0.7))
    ax.annotate("20× el plan (50.000 GWh): 103 h", xy=(50000, 103), xytext=(9000, 60),
                fontsize=7, color=GRIS_MED, arrowprops=dict(arrowstyle="->", color=GRIS, lw=0.7))
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(1800, 70000); ax.set_ylim(1, 1200)
    ax.set_xlabel("almacenamiento H₂ (GWh, escala log)")
    ax.set_ylabel("LOLE peor año (h/año, log)")
    ax.set_title("Ni 20× el H₂ del plan baja del estándar", loc="left", pad=8)
    _eje(ax, grid="both")
    _fuente(fig, "Barrido propio, motor v2, ERA5 2021-2025 (sweep_f1.json; MODELO)")
    return _guardar(fig, "fig13_h2_barrido.png")


# =====================================================================
# 6. Gráfico 9 — sensibilidad DR: LOLE vs GW gestionables (§12.1)
# =====================================================================
def fig_dr():
    dr = np.array([0, 3, 6, 10, 20], float)
    b = np.array([693, 641, 590, 520, 328], float)  # v3: estacional + aportación real
    a = np.array([507, 475, 443, 387, 268], float)  # v3: estacional + aportación real
    fig, ax = plt.subplots(figsize=(6.8, 3.3))
    ax.axhspan(3, 9, color=AMBAR, alpha=0.14, lw=0)
    ax.axhline(1.5, color=ROJO, lw=1.3, ls="--")
    ax.text(0.3, 1.65, "estándar 1,5 h (BOE-A-2025-14438)", fontsize=6.8, color=ROJO)
    ax.text(0.3, 4.0, "banda ERAA 3-9 h", fontsize=6.6, color=MARRON)
    ax.plot(dr, b, color=AZUL, marker="o", ms=4.5, lw=1.8, label="B · puente nuclear")
    ax.plot(dr, a, color=NARANJA, marker="s", ms=4.5, lw=1.8, label="A · sin nuclear")
    for xi, yi in zip(dr, b):
        ax.annotate(f"{yi:.0f}", (xi, yi), textcoords="offset points", xytext=(0, 7),
                    ha="center", fontsize=7, color=AZUL_MED)
    for xi, yi in zip(dr, a):
        ax.annotate(f"{yi:.0f}", (xi, yi), textcoords="offset points", xytext=(0, -12),
                    ha="center", fontsize=7, color=NARANJA_OSC)
    ax.set_yscale("log"); ax.set_ylim(1, 1300); ax.set_xlim(-0.8, 20.8)
    ax.set_xticks(dr)
    ax.set_xlabel("demanda gestionable (DR, GW)")
    ax.set_ylabel("LOLE (h/año, log)")
    ax.set_title("Incluso con DR 20 GW (supuesto viejo, sin fuente) no se llega", loc="left", pad=8)
    ax.legend(loc="upper right")
    _eje(ax, grid="both")
    _fuente(fig, "Motor v3 (hidro estacional por año), año 2025, cierre de SOC, interconexión 5/4 GW (§12.1; MODELO)")
    return _guardar(fig, "fig14_dr.png")


# =====================================================================
# 7. Gráfico 8 — LOLE y EENS por año 2021-2025 vs estándar (§12.1)
# =====================================================================
def fig_lole_anual():
    r = json.load(open(os.path.join(SCRATCH, "reejecucion_completa_v3.json")))
    years = [2021, 2022, 2023, 2024, 2025]
    b_l = [int(r["B_puente_nuclear"]["lole_v3"][i]) for i in range(5)]
    a_l = [int(r["A_sin_nuclear"]["lole_v3"][i]) for i in range(5)]
    b_e = [round(r["B_puente_nuclear"]["eens_v3"][i]/1000, 1) for i in range(5)]
    a_e = [round(r["A_sin_nuclear"]["eens_v3"][i]/1000, 1) for i in range(5)]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.25), gridspec_kw=dict(wspace=0.3))
    x = np.arange(5); w = 0.38
    ax1.axhspan(3, 9, color=AMBAR, alpha=0.14, lw=0)
    ax1.axhline(1.5, color=ROJO, lw=1.2, ls="--")
    ax1.bar(x - w / 2, b_l, w, bottom=1, color=AZUL, label="B · puente nuclear", zorder=3)
    ax1.bar(x + w / 2, a_l, w, bottom=1, color=NARANJA, label="A · sin nuclear", zorder=3)
    for xi, yi in zip(x, b_l):
        ax1.text(xi - w / 2, yi * 1.08, f"{yi:.0f}", ha="center", fontsize=6.6, color=AZUL_MED)
    for xi, yi in zip(x, a_l):
        ax1.text(xi + w / 2, yi * 1.08, f"{yi:.0f}", ha="center", fontsize=6.6, color=NARANJA_OSC)
    ax1.set_yscale("log"); ax1.set_ylim(1, 5000)
    ax1.set_xticks(x); ax1.set_xticklabels([str(y) for y in years])
    ax1.set_ylabel("LOLE (h/año, log)")
    ax1.set_title("LOLE por año climático", loc="left", pad=8)
    ax1.text(0.03, 0.95, "1,5 h → estándar español\nERAA 3-9 h", transform=ax1.transAxes,
             fontsize=6.5, color=GRIS_MED, va="top")
    ax1.legend(loc="upper right", fontsize=6.4)
    _eje(ax1)
    ax2.bar(x - w / 2, b_e, w, color=AZUL, label="B", zorder=3)
    ax2.bar(x + w / 2, a_e, w, color=NARANJA, label="A", zorder=3)
    for xi, yi in zip(x, b_e):
        ax2.text(xi - w / 2, yi + 0.3, f"{yi:.1f}", ha="center", fontsize=6.6, color=AZUL_MED)
    for xi, yi in zip(x, a_e):
        ax2.text(xi + w / 2, yi + 0.3, f"{yi:.1f}", ha="center", fontsize=6.6, color=NARANJA_OSC)
    ax2.set_xticks(x); ax2.set_xticklabels([str(y) for y in years])
    ax2.set_ylabel("EENS (TWh/año)")
    ax2.set_title("Energía no servida", loc="left", pad=8)
    _eje(ax2)
    _fuente(fig, "Simulación v3 (hidro estacional por año), ERA5 2021-2025, 8.760 h/año, cierre de SOC (§12.1; MODELO)")
    return _guardar(fig, "fig15_lole_eens.png")


# =====================================================================
# 8. Gráfico 6 — despacho semanal apilado (calma invernal vs verano)
# =====================================================================
def _semana(datos, y, clave, criterio):
    s = datos[f"{y}_{clave}"].astype(float)
    if criterio == "deficit":
        best, bi = -1, 0
        for i in range(0, len(s) - 168):
            v = s[i:i + 168].sum()
            if v > best:
                best, bi = v, i
        return bi
    # verano: ventana en junio-septiembre con máximo solar
    lo, hi = int(0.42 * len(s)), int(0.72 * len(s)) - 168
    best, bi = -1, lo
    for i in range(lo, hi):
        v = s[i:i + 168].sum()
        if v > best:
            best, bi = v, i
    return bi


def fig_despacho():
    d = np.load(os.path.join(SCRATCH, "serie_horaria.npz"))
    y = 2024
    iw = _semana(d, y, "ns", "deficit")
    iv = _semana(d, y, "solar", "solar")
    series = [("eólica", "wind", TEAL), ("solar FV", "solar", NARANJA),
              ("nuclear", "nuclear", GRIS_MED), ("hidráulica", "hydro", AZUL_OSC),
              ("CSP", "csp", NARANJA_OSC), ("baterías", "batt", VERDE),
              ("bombeo", "pump", "#0f766e"), ("H₂ turbina", "h2", AZUL_CLARO),
              ("importación", "imp", GRIS_CLARO), ("DR", "dr", MARRON)]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 4.0), gridspec_kw=dict(wspace=0.22))
    titulos = ["Calma invernal · peor semana de 2024", "Semana de verano (máx. solar) · 2024"]
    for ax, i0, tit in zip(axes, (iw, iv), titulos):
        x = np.arange(168)
        base = np.zeros(168)
        for lab, key, col in series:
            v = d[f"{y}_{key}"][i0:i0 + 168].astype(float) / 1000.0
            ax.fill_between(x, base, base + v, color=col, lw=0, label=lab, alpha=0.93)
            base = base + v
        ns = d[f"{y}_ns"][i0:i0 + 168].astype(float) / 1000.0
        dem = d[f"{y}_dem"][i0:i0 + 168].astype(float) / 1000.0
        if ns.max() > 1:
            ax.fill_between(x, base, base + ns, color=ROJO, alpha=0.85, lw=0, label="no servida")
        ax.plot(x, dem, color=NEGRO, lw=1.0, label="demanda")
        ax.set_xlim(0, 167)
        ax.set_xticks([0, 24, 48, 72, 96, 120, 144])
        ax.set_xticklabels(["L", "M", "X", "J", "V", "S", "D"])
        ax.set_ylim(0, max(dem) * 1.08)
        ax.set_ylabel("GW" if ax is axes[0] else "")
        ax.set_title(tit, loc="left", pad=8)
        _eje(ax)
        if ns.max() > 0.01:
            kmax = int(np.argmax(ns))
            ax.annotate(f"máx. {ns.max():.1f} GW no servidos",
                        xy=(kmax, base[kmax] + ns[kmax]), xytext=(kmax + 6, base[kmax] + ns[kmax] + dem.max() * 0.06),
                        fontsize=6.8, color=ROJO,
                        arrowprops=dict(arrowstyle="->", color=ROJO, lw=0.8))
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=6, bbox_to_anchor=(0.5, 0.0),
               borderaxespad=0.0, fontsize=6.5)
    fig.subplots_adjust(bottom=0.30)
    _fuente(fig, "Motor v2, configuración B, año 2024 (serie_horaria.npz; MODELO)")
    return _guardar(fig, "fig16_despacho_semanal.png")


# =====================================================================
# 9. Gráfico 7 — SOC del almacén estacional de H₂ (5 años ERA5)
# =====================================================================
def fig_soc():
    d = np.load(os.path.join(SCRATCH, "serie_horaria.npz"))
    fig, ax = plt.subplots(figsize=(7.0, 3.25))
    cols = {2021: "#a0c0ff", 2022: "#6b9dff", 2023: "#417eff", 2024: "#1350d7", 2025: "#193c88"}
    x = np.arange(8760) / 24.0
    for y in (2021, 2022, 2023, 2024, 2025):
        s = d[f"{y}_soc_h"].astype(float)
        ax.plot(np.arange(len(s)) / 24.0, s, color=cols[y], lw=2.0 if y == 2024 else 1.2,
                label=str(y) + (" · peor año" if y == 2024 else ""), zorder=3 if y == 2024 else 2)
    ax.set_xlim(0, 365)
    ax.set_ylim(0, 2100)
    ax.set_xticks([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334])
    ax.set_xticklabels(["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"])
    ax.set_ylabel("SOC del H₂ (GWh de 2.000)")
    ax.axvspan(0, 60, color=AZUL, alpha=0.05, lw=0)
    ax.annotate("la calma invernal agota el almacén:\nla autonomía (~50 h) no llega a las 422-737 h",
                xy=(45, 240), xytext=(95, 1290), fontsize=7, color=GRIS_MED,
                arrowprops=dict(arrowstyle="->", color=GRIS, lw=0.7))
    ax.set_title("SOC del almacén estacional de H₂ a lo largo del año", loc="left", pad=8)
    ax.legend(loc="upper right", ncol=2, fontsize=6.8)
    _eje(ax)
    _fuente(fig, "Motor v2, configuración B, 8.760 h por año ERA5 2021-2025 (MODELO)")
    return _guardar(fig, "fig17_soc_h2.png")


# =====================================================================
# MAPAS
# =====================================================================
_geo = {}


def _norm(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.lower().replace("·", " ").split())


def _features(nombre):
    if nombre not in _geo:
        _geo[nombre] = json.load(open(os.path.join(DATOS, nombre)))["features"]
    return _geo[nombre]


def _anillos(geom, maxpts=500, minlado=0.02):
    """Devuelve listas de (xs, ys) de polígonos/líneas, decimadas."""
    t = geom["type"]; c = geom["coordinates"]
    out = []
    def ring(coords):
        xs = [p[0] for p in coords]; ys = [p[1] for p in coords]
        if minlado > 0 and max(xs) - min(xs) < minlado and max(ys) - min(ys) < minlado:
            return None
        k = max(1, len(coords) // maxpts)
        xs = xs[::k] + [xs[-1]]; ys = ys[::k] + [ys[-1]]
        return list(zip(xs, ys))
    if t == "Polygon":
        r = ring(c[0])
        if r: out.append(r)
    elif t == "MultiPolygon":
        for poly in c:
            r = ring(poly[0])
            if r: out.append(r)
    elif t == "LineString":
        k = max(1, len(c) // maxpts)
        out.append([(p[0], p[1]) for p in c[::k]])
    elif t == "MultiLineString":
        for ln in c:
            k = max(1, len(ln) // maxpts)
            out.append([(p[0], p[1]) for p in ln[::k]])
    return out


def _centroide(nombre):
    """Centroide del polígono mayor del municipio (cache JSON)."""
    cache = os.path.join(SCRATCH, "centroides_municipios.json")
    if os.path.exists(cache):
        cen = json.load(open(cache))
    else:
        cen = {}
        for f in _features("municipios.geojson"):
            key = _norm(f["properties"].get("nombre", ""))
            rings = _anillos(f["geometry"], maxpts=10**9, minlado=0)
            best = max(rings, key=len) if rings else None
            if best:
                lon = sum(p[0] for p in best) / len(best)
                lat = sum(p[1] for p in best) / len(best)
                cen[key] = [round(lon, 5), round(lat, 5)]
        json.dump(cen, open(cache, "w"))
    k = _norm(nombre)
    formas = [k]
    if "," in nombre:                      # «Fatarella, La» → «la fatarella»
        a, r = nombre.split(",", 1)
        formas.append(_norm(r.strip() + " " + a.strip()))
    else:                                  # «La Muela» → «muela, la»
        partes = k.split()
        if partes and partes[0] in ("la", "el", "los", "las"):
            formas.append(_norm(" ".join(partes[1:]) + ", " + partes[0]))
    alias = {"jerez": "jerez de la frontera", "velez-el pinar": "guajares, los"}
    formas += [alias[f] for f in formas if f in alias]
    for f in formas:
        if f in cen:
            return cen[f]
    return None


def _base_mapa(ax, xlim=(-9.9, 4.6), ylim=(35.6, 44.15), provincias=True, ccaa=None):
    ax.set_facecolor(FONDO_EJE)
    ax.set_xlim(*xlim); ax.set_ylim(*ylim)
    ax.set_aspect(1 / math.cos(math.radians(40)))
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#d7dce2"); sp.set_linewidth(0.6)
    if provincias:
        polys = []
        for f in _features("nuts3_es.geojson"):
            polys += [rp for rp in _anillos(f["geometry"], maxpts=700, minlado=0.015)]
        ax.add_collection(PolyCollection(polys, facecolors=TIERRA, edgecolors="#dde2e7",
                                         linewidths=0.45, zorder=1))
    if ccaa:
        polys = []
        for f in _features("nuts2_es.geojson"):
            if f["properties"].get("nombre") in ccaa:
                polys += _anillos(f["geometry"], maxpts=500, minlado=0.02)
        ax.add_collection(PolyCollection(polys, facecolors="#fff4e6", edgecolors="#f3d9b8",
                                         linewidths=0.6, zorder=1.5, alpha=0.9))


def _norte_escala(ax, x=-9.45, y=43.35, km=200):
    ax.annotate("", xy=(x, y + 0.42), xytext=(x, y), fontsize=6,
                arrowprops=dict(arrowstyle="-|>", color=NEGRO, lw=1.0))
    ax.text(x, y - 0.08, "N", ha="center", va="top", fontsize=7.5, color=NEGRO, fontweight="bold")
    # escala 200 km horizontales a 40°N
    deg = km / 85.4
    x0, y0 = -9.55, 36.05
    ax.plot([x0, x0 + deg], [y0, y0], color=NEGRO, lw=2.4, solid_capstyle="butt")
    ax.plot([x0, x0], [y0 - 0.06, y0 + 0.06], color=NEGRO, lw=0.9)
    ax.plot([x0 + deg, x0 + deg], [y0 - 0.06, y0 + 0.06], color=NEGRO, lw=0.9)
    ax.text(x0 + deg / 2, y0 + 0.08, f"{km} km", ha="center", fontsize=6.4, color=NEGRO)


def _etiqueta(ax, x, y, txt, color=NEGRO, size=6.6, weight="normal", dx=0.0, dy=0.0, ha="left"):
    ax.text(x + dx, y + dy, txt, fontsize=size, color=color, ha=ha, va="center",
            weight=weight, zorder=8,
            path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])


def mapa_sistema():
    fig = plt.figure(figsize=(7.2, 5.05))
    ax = fig.add_axes([0.005, 0.115, 0.99, 0.865])
    _base_mapa(ax)

    # red existente
    segs400, segs220 = [], []
    for f in _features("simplificado/lineas_hv.geojson"):
        v = f["properties"].get("voltage") or 0
        for rp in _anillos(f["geometry"], maxpts=250, minlado=0):
            (segs400 if v >= 399000 else segs220).append(rp)
    ax.add_collection(LineCollection(segs220, colors="#c3cad2", linewidths=0.35, zorder=2.2))
    ax.add_collection(LineCollection(segs400, colors="#8d99a6", linewidths=0.7, zorder=2.3))
    subs = []
    for f in _features("simplificado/red-electrica.geojson"):
        if f["properties"].get("categoria") != "subestacion":
            continue
        rp = _anillos(f["geometry"], maxpts=60, minlado=0)
        if rp:
            pts = rp[0]
            subs.append((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
    ax.scatter([s[0] for s in subs], [s[1] for s in subs], s=3.2, color="#6b7280",
               alpha=0.8, lw=0, zorder=2.6)

    # demanda
    hubs = {"Madrid": (-3.70, 40.42), "Barcelona": (2.17, 41.39), "Valencia": (-0.38, 39.47),
            "Sevilla": (-5.98, 37.39), "Bilbao": (-2.93, 43.26)}
    for nom, (x, y) in hubs.items():
        ax.scatter([x], [y], marker="s", s=22, color=NEGRO, zorder=7)
        _etiqueta(ax, x, y, nom, size=6.4, dx=0.08, dy=0.12)

    # bloques §5.3
    eol = [("Aragón", ["Azuara", "Aguilón", "Luna", "Borja", "Rueda de Jalón", "María de Huerva", "Zaragoza"], 18),
           ("Cádiz", ["Tarifa", "Jerez"], 10), ("Galicia", ["Muras", "Abadín"], 12),
           ("Castilla y León", ["Lubián", "Ampudia", "Castromonte"], 14),
           ("Cuenca", ["Tébar", "Campillo de Altobuey"], 8),
           ("Albacete-Murcia", ["El Bonillo", "Jumilla"], 8),
           ("Almería-Málaga", ["Serón", "Campillos"], 8)]
    fv = [("Extremadura", ["Torrecillas de la Tiesa", "Usagre", "Alcántara", "Talayuela", "Badajoz", "Cedillo"], 18),
          ("La Mancha", ["Manzanares", "Alcázar de San Juan", "Puertollano", "Bonete"], 15),
          ("Andalucía", ["Alcalá de Guadaíra", "Guillena", "Carmona"], 15),
          ("Murcia", ["Mula"], 8), ("Aragón", ["Escatrón"], 8), ("Cádiz", ["Jerez"], 6)]
    cent = {}
    for nombre, munis, gw in eol + fv:
        pts = [p for p in (_centroide(m) for m in munis) if p]
        c = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        cent[(nombre, "e" if (nombre, munis, gw) in eol else "s")] = (c, gw)
    for (nombre, kind), ((x, y), gw) in cent.items():
        col = TEAL if kind == "e" else NARANJA
        ax.scatter([x], [y], s=34 + gw * 21, color=col, alpha=0.82, edgecolor="white",
                   lw=1.3, zorder=5)
        dx, dy, ha = 0.05, (0.22 if kind == "e" else -0.28), "left"
        if nombre == "Cádiz":          # dos bloques casi en el mismo punto
            dy = 0.34 if kind == "e" else -0.42
        if nombre == "Aragón":         # solape con el cluster del valle del Ebro
            dy = -0.35 if kind == "s" else 0.22
        if nombre == "Murcia":
            dy = -0.30
        _etiqueta(ax, x, y, f"{nombre} +{gw}", size=6.3, weight="bold", dx=dx, dy=dy, ha=ha)

    # bombeo IDAE (§5.3)
    bombeo = [("Meirama", "Cerceda", 440), ("Alcántara II", "Alcántara", 440),
              ("EcoEbre", "La Fatarella", None), ("Grandas", "Grandas de Salime", 247),
              ("La Barca", "Tineo", 354), ("Los Guájares", "Los Guájares", 357),
              ("Baells", "Cercs", 545), ("Navaleo", "Torre del Bierzo", None),
              ("Dehesa Ganaderos", "La Muela", 95), ("Torreal", "Toril", 33)]
    for nom, mun, mw in bombeo:
        p = _centroide(mun)
        if not p:
            print("  ! sin centroide:", mun); continue
        s = 30 if mw is None else 30 + mw * 0.10
        ax.scatter([p[0]], [p[1]], marker="^", s=s, color=VERDE, edgecolor="white", lw=0.8, zorder=6)
        _etiqueta(ax, p[0], p[1], nom, size=5.9, dx=0.07, dy=-0.20, color="#14532d")

    # H2 puertos
    for nom, (x, y) in {"Huelva": (-6.95, 37.20), "Barcelona": (2.17, 41.37),
                        "Bilbao": (-3.02, 43.35), "Cartagena": (-0.99, 37.59)}.items():
        ax.scatter([x], [y], marker="D", s=46, color=AZUL_OSC, edgecolor="white", lw=0.9, zorder=7)
        _etiqueta(ax, x, y, "H₂ " + nom, size=6.0, dx=0.07, dy=0.17, color=AZUL_OSC)

    # líneas nuevas (esquemáticas §5.5)
    def c(nombre, kind):
        return cent[(nombre, kind)][0]
    corr = [(c("Galicia", "e"), hubs["Madrid"]), (c("Castilla y León", "e"), hubs["Madrid"]),
            (c("Aragón", "e"), hubs["Madrid"]), (c("Aragón", "e"), hubs["Barcelona"]),
            (c("Extremadura", "s"), hubs["Madrid"]), (c("La Mancha", "s"), hubs["Madrid"]),
            (c("La Mancha", "s"), hubs["Valencia"]), (c("Andalucía", "s"), hubs["Sevilla"]),
            (c("Andalucía", "s"), hubs["Madrid"]), (c("Murcia", "s"), hubs["Valencia"]),
            (c("Cádiz", "s"), hubs["Sevilla"])]
    for a, b in corr:
        ax.plot([a[0], b[0]], [a[1], b[1]], color=NEGRO, lw=1.35, ls=(0, (5, 2.2)),
                alpha=0.55, zorder=4)

    _norte_escala(ax)
    h = [Line2D([], [], marker="o", ls="", color=TEAL, ms=7, label="bloque eólico nuevo (+GW)"),
         Line2D([], [], marker="o", ls="", color=NARANJA, ms=7, label="bloque solar nuevo (+GW)"),
         Line2D([], [], marker="^", ls="", color=VERDE, ms=6, label="bombeo IDAE (MW)"),
         Line2D([], [], marker="D", ls="", color=AZUL_OSC, ms=5.5, label="hub H₂ (puerto)"),
         Line2D([], [], color="#8d99a6", lw=1.4, label="línea 400 kV existente"),
         Line2D([], [], color="#c3cad2", lw=1.0, label="línea 220 kV existente"),
         Line2D([], [], color=NEGRO, lw=1.3, ls=(0, (5, 2.2)), label="nueva 400/220 kV (esquemática)")]
    fig.legend(handles=h, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.004), fontsize=6.5)
    _fuente(fig, "Red: IGN/OSM y REE vía OpenInfraES (MEDIDO) · bloques y bombeo: §5.3/§5.5 (MODELO-geo)")
    return _guardar(fig, "fig18_mapa_sistema.png")


def mapa_corredores():
    fig = plt.figure(figsize=(7.2, 5.05))
    ax = fig.add_axes([0.005, 0.115, 0.99, 0.865])
    _base_mapa(ax)
    # Red Natura
    polys = []
    for f in _features("red_natura.geojson"):
        polys += _anillos(f["geometry"], maxpts=70, minlado=0.055)
    ax.add_collection(PolyCollection(polys, facecolors="#b7e4c7", edgecolors="none",
                                     alpha=0.55, zorder=1.8))
    # embalses
    xs, ys, ss = [], [], []
    for f in _features("simplificado/agua-embalsada.geojson"):
        d = f["properties"].get("descripcion", "")
        mm = re.search(r"Capacidad de ([\d.,]+) hm", d)
        cap = float(mm.group(1).replace(".", "").replace(",", ".")) if mm else 0
        p = f["geometry"]["coordinates"]
        if p and len(p) >= 2:
            xs.append(p[0]); ys.append(p[1]); ss.append(2.0 + math.sqrt(cap) * 0.55)
    ax.scatter(xs, ys, s=ss, color=AZUL, alpha=0.45, lw=0, zorder=2.5)

    # corredores (esquemáticos §5.6.2)
    corr = [((-3.95, 40.78), (-5.62, 39.92), "Sistema Central\n300-600 m · 200-400 GWh"),
            ((-6.40, 38.22), (-4.20, 38.28), "Sierra Morena\n200-400 m · 150-300 GWh"),
            ((-5.80, 42.92), (-3.92, 43.10), "Cordillera Cantábrica\n400-800 m · 300-500 GWh"),
            ((-1.62, 40.42), (-0.18, 39.62), "Sistema Ibérico\n300-600 m · 200-400 GWh"),
            ((-3.05, 38.46), (-2.02, 36.95), "Meseta-costa\n200-500 m · 150-300 GWh")]
    for a, b, lab in corr:
        ax.plot([a[0], b[0]], [a[1], b[1]], color=NARANJA, lw=7.5, alpha=0.55,
                solid_capstyle="round", zorder=4)
        ax.plot([a[0], b[0]], [a[1], b[1]], color=NARANJA, lw=1.2, zorder=4.1)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        ax.text(mx, my + 0.20, lab, fontsize=6.2, ha="center", va="bottom", color="#7c2d12",
                zorder=8, bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#fdba74", lw=0.5, alpha=0.92))
    # marino
    marino = [("Cantábrico · 100-300 m", -4.6, 44.55), ("Galicia · 50-150 m", -8.9, 43.4),
              ("Mediterráneo · 50-200 m", 1.9, 39.2)]
    for txt, x, y in marino:
        ax.text(x, y, txt, fontsize=6.2, color="#0e7490", ha="center", style="italic", zorder=8)
    # ejemplo Alcántara II
    ax.scatter([-6.88], [39.72], marker="*", s=180, color=ROJO, edgecolor="white", lw=0.8, zorder=9)
    _etiqueta(ax, -6.88, 39.72, "Alcántara II · 440 MW · 108 m (EIA 2024)", size=6.2,
              dx=0.10, dy=0.22, color=ROJO)
    _norte_escala(ax, x=-9.45, y=36.55, km=200)
    h = [Line2D([], [], marker="o", ls="", color=AZUL, ms=4, alpha=0.6, label="embalse (tamaño = capacidad)"),
         Line2D([], [], color="#b7e4c7", lw=7, alpha=0.8, label="Red Natura 2000 (excluida)"),
         Line2D([], [], color=NARANJA, lw=6, alpha=0.6, label="corredor cerrado (desnivel)"),
         Line2D([], [], marker="*", ls="", color=ROJO, ms=9, label="ejemplo operado (Alcántara II)")]
    fig.legend(handles=h, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.004), fontsize=6.5)
    _fuente(fig, "Embalses: Boletín Hidrológico; Red Natura: MITECO, vía OpenInfraES (MEDIDO) · corredores: esquema §5.6.2 (MODELO)")
    return _guardar(fig, "fig19_mapa_corredores.png")


def mapa_interconexiones():
    fig = plt.figure(figsize=(7.2, 5.05))
    ax = fig.add_axes([0.005, 0.115, 0.99, 0.865])
    _base_mapa(ax, xlim=(-9.9, 4.6), ylim=(35.2, 44.15))
    subs = []
    for f in _features("simplificado/red-electrica.geojson"):
        if f["properties"].get("categoria") != "subestacion":
            continue
        rp = _anillos(f["geometry"], maxpts=60, minlado=0)
        if rp:
            pts = rp[0]
            subs.append((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
    ax.scatter([s[0] for s in subs], [s[1] for s in subs], s=2.6, color="#6b7280", alpha=0.55, lw=0, zorder=2)
    ejes = [("Portugal · 400 kV · 4 GW", "en servicio", TEAL),
            ("Francia Pirineo · HVDC VSC · 2,8 GW", "proyectada", AZUL),
            ("Francia Golfo · Inelfe · ~2028", "en construcción", AZUL_MED),
            ("Andorra · 220 kV doble circuito", "proyectada", GRIS_MED),
            ("Marruecos · 400 kV · 0,9 GW", "proyectada", NARANJA)]
    feats = [f for f in _features("oficial/electricidad-interconexiones.geojson")]
    for f, (lab, est, col) in zip(feats, ejes):
        lon, lat = f["geometry"]["coordinates"]
        # subestación española más próxima (ancla esquemática)
        best = min(subs, key=lambda s: (s[0] - lon) ** 2 + (s[1] - lat) ** 2)
        d = math.hypot(best[0] - lon, (best[1] - lat) * 1.3)
        if d < 6.5:
            ax.plot([best[0], lon], [best[1], lat], color=col, lw=2.4, alpha=0.9, zorder=5,
                    solid_capstyle="round")
            ax.scatter([best[0]], [best[1]], s=16, color=col, edgecolor="white", lw=0.6, zorder=6)
        ax.scatter([lon], [lat], marker="o", s=38, color=col, edgecolor="white", lw=1.0, zorder=7)
        _etiqueta(ax, lon, lat, lab, size=6.3, dx=0.10, dy=0.0, color=col)
        _etiqueta(ax, lon, lat, est, size=5.9, dx=0.10, dy=-0.22, color=GRIS_MED)
    # inset barras capacidad/export
    axi = fig.add_axes([0.055, 0.185, 0.20, 0.19])
    vals = [7.7, 15.0, 4.0]
    labs = ["real\n2026", "modelo\nv1", "modelo\nv2"]
    cols = [AZUL, GRIS_CLARO, AZUL_OSC]
    axi.bar(labs, vals, color=cols, width=0.6, zorder=3)
    for i, v in enumerate(vals):
        axi.text(i, v + 0.4, f"{v:g}", ha="center", fontsize=6.4, color=NEGRO)
    axi.set_ylim(0, 18); axi.set_title("GW de exportación", fontsize=6.6, loc="left", pad=3)
    axi.tick_params(labelsize=6, length=2)
    axi.set_facecolor("white")
    for sp in ("top", "right"):
        axi.spines[sp].set_visible(False)
    axi.grid(axis="y", color=LINEA, lw=0.5); axi.set_axisbelow(True)
    _norte_escala(ax, x=-9.45, y=36.6, km=200)
    _fuente(fig, "Interconexiones: capa oficial REE vía OpenInfraES (MEDIDO) · export: simulación v2 vs modelo v1 (§5.5, §9)")
    return _guardar(fig, "fig20_mapa_interconexiones.png")


def mapa_h2():
    fig = plt.figure(figsize=(7.2, 5.05))
    ax = fig.add_axes([0.005, 0.115, 0.99, 0.865])
    _base_mapa(ax, ccaa={"Extremadura", "Castilla-La Mancha", "Andalucía"})
    segs400 = []
    for f in _features("simplificado/lineas_hv.geojson"):
        if (f["properties"].get("voltage") or 0) >= 399000:
            for rp in _anillos(f["geometry"], maxpts=250, minlado=0):
                segs400.append(rp)
    ax.add_collection(LineCollection(segs400, colors="#9aa5b1", linewidths=0.6, zorder=2.3))
    subs = []
    for f in _features("simplificado/red-electrica.geojson"):
        if f["properties"].get("categoria") != "subestacion":
            continue
        rp = _anillos(f["geometry"], maxpts=60, minlado=0)
        if rp:
            pts = rp[0]
            subs.append((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
    ax.scatter([s[0] for s in subs], [s[1] for s in subs], s=2.6, color="#6b7280", alpha=0.6, lw=0, zorder=2.6)
    hubs = {"Madrid": (-3.70, 40.42), "Barcelona": (2.17, 41.39), "Valencia": (-0.38, 39.47),
            "Sevilla": (-5.98, 37.39), "Bilbao": (-2.93, 43.26)}
    for nom, (x, y) in hubs.items():
        ax.scatter([x], [y], marker="s", s=24, color=NEGRO, zorder=7)
        _etiqueta(ax, x, y, nom, size=6.3, dx=0.08, dy=0.12)
    puertos = {"Huelva": (-6.95, 37.20), "Barcelona": (2.17, 41.37),
               "Bilbao": (-3.02, 43.35), "Cartagena": (-0.99, 37.59)}
    for nom, (x, y) in puertos.items():
        dmin = min(math.hypot((s[0] - x) * 85.4, (s[1] - y) * 111.1) for s in subs)
        ax.scatter([x], [y], marker="D", s=48, color=AZUL_OSC, edgecolor="white", lw=0.9, zorder=7)
        dx, dy = 0.08, 0.18
        if nom == "Barcelona":
            dy = -0.30
        if nom == "Huelva":
            dx, dy = -0.08, -0.34
        _etiqueta(ax, x, y, f"H₂ {nom} · nodo HV a {dmin:.0f} km", size=6.1,
                  dx=dx, dy=dy, color=AZUL_OSC, ha="right" if nom == "Huelva" else "left")
    ax.text(-4.9, 38.9, "excedente solar → electrólisis\n(hubs de H₂)", fontsize=6.3, color=MARRON,
            ha="center", style="italic", zorder=8)
    ax.text(-2.3, 39.6, "La Mancha", fontsize=6.2, color=MARRON, ha="center", style="italic", zorder=8)
    # inset potencial geológico
    axi = fig.add_axes([0.045, 0.545, 0.235, 0.225])
    vals = [756, 2250, 2.865e6, 1.2e6]
    labs = ["diapiros\nIGME", "plan\n2035", "UHS total\nUPM/IGME", "salinas\ntécnicas"]
    cols = [GRIS_CLARO, AZUL, AZUL_MED, AZUL_OSC]
    axi.barh(range(4), vals, color=cols, height=0.62, zorder=3)
    axi.set_xscale("log"); axi.set_xlim(300, 1.2e7)
    for i, v in enumerate(vals):
        txt = f"{v/1000:,.0f} TWh".replace(",", ".") if v >= 1e5 else f"{v:.0f} GWh"
        axi.text(v * 1.5, i, txt, va="center", fontsize=5.9, color=NEGRO)
    axi.set_yticks(range(4)); axi.set_yticklabels(labs, fontsize=5.9)
    axi.set_xticks([]); axi.set_title("Potencial H₂ (log)", fontsize=6.4, loc="left", pad=3)
    axi.set_facecolor("white")
    for sp in ("top", "right"):
        axi.spines[sp].set_visible(False)
    _norte_escala(ax, x=-9.45, y=36.5, km=200)
    _fuente(fig, "Geología: UPM/IGME 2025 y Hystories/Caglayan 2020 (§5.4; MEDIDO) · hubs: §5.3 y capa de puertos (MEDIDO) · diapiros sin georreferenciar")
    return _guardar(fig, "fig21_mapa_h2.png")


TODAS = {
    "demanda": fig_demanda_waterfall, "capex": fig_capex_rutas, "pniec": fig_pniec_hueco,
    "omie": fig_omie_duracion, "h2barrido": fig_h2_barrido, "dr": fig_dr,
    "lole": fig_lole_anual, "despacho": fig_despacho, "soc": fig_soc,
    "sistema": mapa_sistema, "corredores": mapa_corredores,
    "interconexiones": mapa_interconexiones, "h2mapa": mapa_h2,
}

if __name__ == "__main__":
    claves = sys.argv[1:] or list(TODAS)
    for k in claves:
        if k not in TODAS:
            print("desconocido:", k); continue
        TODAS[k]()
