#!/usr/bin/env python3
"""Regenera figuras del Gantt para legibilidad en móvil.

Divide el Gantt en fases (2026-2028, 2029-2032, 2033-2035, post-2035)
y genera gráficos verticales con fuentes grandes, paleta Aurora v10.10.0.
"""
import os
import re
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle
import numpy as np

# Paleta Aurora v10.10.0 (del repo)
AZUL = "#2563eb"        # marca-600 (primario)
AZUL_MED = "#6b9dff"    # marca-400
AZUL_CLARO = "#a0c0ff"  # marca-300
NARANJA = "#f97316"     # acento-500
ROJO = "#dc2626"
GRIS_900 = "#111827"
GRIS_700 = "#374151"
GRIS_600 = "#4b5563"
GRIS_500 = "#6b7280"
GRIS_300 = "#d1d5db"

# Configuración matplotlib para fuentes grandes (legibles a 100 dpi en móvil)
plt.rcParams.update({
    'font.size': 13,
    'font.family': 'DejaVu Sans',
    'axes.titlesize': 15,
    'axes.labelsize': 13,
    'xtick.labelsize': 12,
    'ytick.labelsize': 12,
    'legend.fontsize': 12,
    'figure.dpi': 150,
    'savefig.dpi': 150,
})

# Datos del Gantt extraídos del HTML (estructura simplificada)
# Formato: (nombre, año_inicio, año_fin, capex, es_critico, no_llega_2035)
GANTT_DATA = [
    ("Prórroga nuclear (7,1 GW)", 2026, 2028, "1,4 G€", True, False),
    ("Reserva CCGT/H₂-ready (13-18 GW)", 2027, 2030, "9-18 G€", True, False),
    ("Permisos corredores 400 kV", 2026, 2031, "6-10 años", True, False),
    ("Construcción red 4.500 km", 2029, 2034, "3,0-5,2 G€", False, False),
    ("Interconexiones Francia/Marruecos", 2026, 2030, "0,5-1,5 G€", False, False),
    ("Eólica + FV nueva (150+150 GW)", 2027, 2035, "120-200 G€", False, False),
    ("Baterías (180 GWh)", 2028, 2032, "15-25 G€", False, False),
    ("Bombeo nuevo (150 GWh)", 2029, 2035, "20-35 G€", False, False),
    ("Electrolizadores H₂ (25 GW)", 2028, 2035, "35-60 G€", False, True),
    ("Almacén H₂ (2.500 GWh)", 2030, 2040, "60-120 G€", False, True),
    ("Nuclear nueva (25 GW)", 2035, 2050, "144-270 G€", False, True),
    ("Termosolar CSP", 2029, 2035, "8-15 G€", False, False),
]

def crear_gantt_fase(fase_nombre, año_inicio, año_fin, datos, output_path):
    """Crea un gráfico Gantt vertical para una fase específica."""
    # Filtrar datos que caen en esta fase
    datos_fase = [(n, i, f, c, crit, late) for n, i, f, c, crit, late in datos 
                  if not (f < año_inicio or i > año_fin)]
    
    if not datos_fase:
        print(f"  ⚠️ Fase {fase_nombre} sin datos")
        return
    
    n_barras = len(datos_fase)
    altura = max(5.5, n_barras * 1.25)  # Más aire por barra
    ancho = 8.2  # Estrecha: al caber en página, las fuentes relativas crecen

    fig, ax = plt.subplots(figsize=(ancho, altura))

    # Colores por tipo (contraste alto para móvil)
    colores = []
    etiquetas = []
    for i, (nombre, inicio, fin, capex, critico, no_llega) in enumerate(datos_fase):
        if no_llega:
            color = "#fbcfe8"  # Rosa con más saturación (mejor contraste que #fde8e8)
            edgecolor = "#be123c"  # Rojo oscuro
        elif critico:
            color = NARANJA
            edgecolor = "#9a3412"  # Naranja oscuro para borde
        else:
            color = AZUL
            edgecolor = "#1e40af"  # Azul oscuro para borde
        colores.append(color)
        etiquetas.append((nombre, inicio, fin, capex, critico, no_llega))

    # Dibujar barras
    for i, (nombre, inicio, fin, capex, critico, no_llega) in enumerate(etiquetas):
        duracion = fin - inicio + 1
        y_pos = n_barras - i - 1

        rect = Rectangle((inicio, y_pos), duracion, 0.6,
                        facecolor=colores[i],
                        edgecolor=edgecolor,
                        linewidth=2.0 if critico else 1.2,
                        alpha=1.0)
        ax.add_patch(rect)

        # Etiqueta del nombre (a la izquierda) — fuente grande para móvil
        ax.text(inicio - 0.5, y_pos + 0.3, nombre,
               ha='right', va='center', fontsize=16, color=GRIS_900, fontweight='bold')

        # Etiqueta del CAPEX (a la derecha) — fuente legible
        ax.text(fin + 0.3, y_pos + 0.3, capex,
               ha='left', va='center', fontsize=14, color=GRIS_700, style='italic',
               fontweight='bold')

    # Configurar ejes — rango ajustado a la fase (evita compresión del eje X)
    x_min = año_inicio - 1
    x_max = año_fin + 2
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(-0.5, n_barras - 0.5)
    
    # Ticks cada año si el rango es pequeño, cada 2 si es grande
    rango = x_max - x_min
    tick_step = 1 if rango <= 6 else 2
    ax.set_xticks(range(x_min, x_max + 1, tick_step))
    ax.set_yticks([])
    ax.tick_params(axis='x', labelsize=14)
    ax.set_xlabel("Año", fontsize=15, fontweight='bold')
    ax.set_title(f"Gantt {año_inicio}-{año_fin}: {fase_nombre}",
                fontsize=17, fontweight='bold', pad=15)

    # Línea vertical en 2035 (solo si está en el rango)
    if año_inicio <= 2035 <= año_fin:
        ax.axvline(x=2035, color="#be123c", linestyle='--', linewidth=2.5, alpha=0.9)
        ax.text(2035.2, n_barras - 0.3, "2035\nobjetivo", fontsize=13,
               color="#be123c", fontweight='bold')

    # Cuadrícula
    ax.grid(axis='x', alpha=0.4, linestyle=':')
    ax.set_axisbelow(True)

    # Leyenda (fuente grande)
    legend_elements = [
        mpatches.Patch(facecolor=AZUL, edgecolor="#1e40af", label='Partida normal'),
        mpatches.Patch(facecolor=NARANJA, edgecolor="#9a3412", label='Ruta crítica'),
        mpatches.Patch(facecolor="#fbcfe8", edgecolor="#be123c", label='No llega a 2035'),
    ]
    ax.legend(handles=legend_elements, loc='upper right', framealpha=0.95,
             edgecolor=GRIS_300, prop={'size': 14})

    # Pie de fuente (legible)
    fig.text(0.5, 0.01,
            'Fuente: presupuesto_v2.json, sweep_f5.json · Informe §6, §13 · [MEDIDO] / [MODELO]',
            ha='center', fontsize=12, color=GRIS_600, style='italic')
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight', 
               facecolor='white', edgecolor='none')
    plt.close()
    
    print(f"  ✅ {os.path.basename(output_path)}: {n_barras} barras")

def main():
    """Genera las figuras del Gantt divididas por fases."""
    output_dir = "figuras-gantt-costes"
    os.makedirs(output_dir, exist_ok=True)
    
    # Fases (partidas para evitar densidad excesiva)
    fases = [
        ("Fase inicial: permisos y prórrogas", 2026, 2028),
        ("Despliegue I: red e interconexiones", 2029, 2030),
        ("Despliegue II: renovables y almacenamiento", 2031, 2032),
        ("Cierre: almacén e H₂", 2033, 2035),
        ("Post-2035: nuclear y almacén a escala", 2036, 2040),
    ]
    
    print("🎨 Regenerando figuras del Gantt (paleta Aurora v10.10.0)...")
    print(f"   Directorio: {output_dir}/")
    print()
    
    for fase_nombre, año_ini, año_fin in fases:
        output_path = os.path.join(output_dir, f"gantt_{año_ini}_{año_fin}_movil.png")
        crear_gantt_fase(fase_nombre, año_ini, año_fin, GANTT_DATA, output_path)
    
    print()
    print("✅ Figuras del Gantt regeneradas para legibilidad en móvil")

if __name__ == "__main__":
    main()