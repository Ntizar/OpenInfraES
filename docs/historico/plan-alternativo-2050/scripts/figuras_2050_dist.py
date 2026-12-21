#!/usr/bin/env python3
"""figuras_2050_dist.py — Figuras Aurora del plan distribuido (300 dpi, pie y fuente).

Paleta Aurora v10.10.0 (tokens.css del repo, referencia verificada):
  marca-600 #2563eb (bombeo marino) · marca-800 #1041b0 (navy)
  acento-500 #f97316 (baterías) · green-600 #16a34a · gray-900 #111827 (texto)

Figuras generadas en graficos/ (300 dpi PNG):
  1. mapa_nodos_2050.png      — mapa de nodos (tipo, GWh, coords reales de capas)
  2. reparto_zonas_2050.png   — GWh bombeo+baterías por zona
  3. autonomia_nodos_2050.png — autonomía por nodo (horas)
  4. comparativa_costes.png   — CAPEX+LCOE concentrada/agregada/distribuida
  5. loe_zonal_2050.png       — LOLE/EENS por zona (modo demand + revealed)

Cada figura lleva pie con fuente y fecha. MEDIDO vs MODELO marcado donde aplica.
"""
import json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
import numpy as np

OUT = '/home/nan/.hermes/cache/scratch/plan2035'
GRAF = os.path.join(OUT, 'graficos')
os.makedirs(GRAF, exist_ok=True)

# ---- Paleta Aurora v10.10.0 ----
AURORA = {
    'marca600': '#2563eb', 'marca700': '#1350d7', 'marca800': '#1041b0', 'marca900': '#193c88',
    'acento500': '#f97316', 'acento600': '#cb5a00',
    'green500': '#22c55e', 'green600': '#16a34a',
    'red500': '#ef4444', 'amber500': '#f59e0b',
    'gray50': '#f9fafb', 'gray100': '#f3f4f6', 'gray200': '#e5e7eb', 'gray400': '#9ca3af',
    'gray500': '#6b7280', 'gray700': '#374151', 'gray800': '#1f2937', 'gray900': '#111827',
    'bg': '#ffffff',
}
TIPO_COLOR = {'marino': AURORA['marca600'], 'cerrado': AURORA['green600'], 'bateria': AURORA['acento500']}
TIPO_LABEL = {'marino': 'Bombeo marino', 'cerrado': 'Bombeo circuito cerrado', 'bateria': 'Baterías'}

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 9,
    'axes.edgecolor': AURORA['gray200'], 'axes.labelcolor': AURORA['gray700'],
    'text.color': AURORA['gray800'], 'xtick.color': AURORA['gray500'], 'ytick.color': AURORA['gray500'],
    'figure.facecolor': AURORA['bg'], 'axes.facecolor': AURORA['bg'],
    'savefig.facecolor': AURORA['bg'], 'savefig.dpi': 300,
})

def footer(fig, fuente, medido_modelo=''):
    """Pie de figura: fuente + MEDIDO/MODELO + fecha."""
    txt = f"Fuente: {fuente}"
    if medido_modelo:
        txt += f" · {medido_modelo}"
    txt += " · Plan Alternativo 2050 · 07-dic-2026"
    fig.text(0.01, 0.01, txt, fontsize=6.5, color=AURORA['gray500'], ha='left')

# ---- Cargar datos ----
with open(f'{OUT}/nodos_2050.json') as f: nodos = json.load(f)
with open(f'{OUT}/costes_distribuido.json') as f: costes = json.load(f)
nodos_list = nodos['nodos']
zonas = nodos['zonas']

# Municipios (fondo del mapa): centroides desde municipio.geojson
REPO = '/home/nan/Projects/OpenInfraES'
muni_pts = []
with open(f'{REPO}/datos/store/municipio.geojson') as f:
    md = json.load(f)
for ft in md['features']:
    g = ft.get('geometry')
    if not g: continue
    if g['type'] == 'Polygon': c = g['coordinates'][0]
    elif g['type'] == 'MultiPolygon': c = max(g['coordinates'], key=lambda r: len(r[0]))[0]
    else: continue
    if len(c) >= 3:
        muni_pts.append((sum(x[0] for x in c)/len(c), sum(x[1] for x in c)/len(c)))
muni_arr = np.array(muni_pts)

# ============================================================
# FIG 1: Mapa de nodos
# ============================================================
fig, ax = plt.subplots(figsize=(11, 8.5))
# Fondo: centroides de municipios (silueta de España)
ax.scatter(muni_arr[:,0], muni_arr[:,1], s=0.5, c=AURORA['gray200'], linewidths=0, zorder=1)
# Nodos
for n in nodos_list:
    color = TIPO_COLOR[n['tipo']]
    size = max(30, n['gwh'] * 1.8)  # escala por GWh
    ax.scatter(n['lon'], n['lat'], s=size, c=color, edgecolors=AURORA['gray900'],
               linewidths=0.6, zorder=3, alpha=0.9)
# Etiquetas: solo los nodos ≥200 GWh (bien separados), con desplazamiento vertical
# escalonado para evitar solapes. El resto de nodos van en la tabla del documento.
placed = []
for n in sorted(nodos_list, key=lambda x: -x['gwh']):
    if n['gwh'] < 200: continue
    for dy in (8, -14, 18, -24):
        cand = (n['lon'], n['lat'] + dy * 0.055)
        if all(abs(cand[0]-p[0]) > 0.75 or abs(cand[1]-p[1]) > 0.40 for p in placed):
            placed.append(cand)
            ax.annotate(f"{n['nombre'][:18]} ({n['gwh']:.0f} GWh)", (n['lon'], n['lat']), fontsize=6.5,
                        xytext=(6, dy), textcoords='offset points', color=AURORA['gray700'],
                        ha='left', va='center', zorder=5)
            break
# Leyenda
legend_elements = [
    Line2D([0],[0], marker='o', color='w', markerfacecolor=TIPO_COLOR['marino'],
           markersize=9, markeredgecolor=AURORA['gray900'], label=f"Bombeo marino ({sum(1 for n in nodos_list if n['tipo']=='marino')} nodos, {sum(n['gwh'] for n in nodos_list if n['tipo']=='marino'):.0f} GWh)"),
    Line2D([0],[0], marker='o', color='w', markerfacecolor=TIPO_COLOR['cerrado'],
           markersize=9, markeredgecolor=AURORA['gray900'], label=f"Bombeo cerrado ({sum(1 for n in nodos_list if n['tipo']=='cerrado')} nodos, {sum(n['gwh'] for n in nodos_list if n['tipo']=='cerrado'):.0f} GWh)"),
    Line2D([0],[0], marker='o', color='w', markerfacecolor=TIPO_COLOR['bateria'],
           markersize=9, markeredgecolor=AURORA['gray900'], label=f"Baterías ({sum(1 for n in nodos_list if n['tipo']=='bateria')} nodos, {sum(n['gwh'] for n in nodos_list if n['tipo']=='bateria'):.0f} GWh)"),
    Line2D([0],[0], marker='.', color='w', markerfacecolor=AURORA['gray200'],
           markersize=3, label='Municipios (fondo, INE)'),
] 
# Tamaños de referencia (50/150/300 GWh)
size_handles = [Line2D([0],[0], marker='o', color='w', markerfacecolor=AURORA['gray400'],
                       markeredgecolor=AURORA['gray900'], markersize=np.sqrt(max(30, g*1.8))*0.7,
                       label=f'{g} GWh') for g in (50, 150, 300)]
ax.legend(handles=legend_elements + size_handles, loc='upper left', fontsize=7.2, frameon=True,
          edgecolor=AURORA['gray200'], facecolor=AURORA['bg'], ncol=1)
ax.set_xlim(-18.6, 5.4); ax.set_ylim(27.2, 44.6)
ax.set_aspect(1.15)
ax.set_xlabel('Longitud (°)'); ax.set_ylabel('Latitud (°)')
ax.set_title('Nodos clave del almacén distribuido 2050 — 28 nodos, 2.500 GWh bombeo + 600 GWh baterías',
             fontsize=11, color=AURORA['gray900'], pad=12)
ax.grid(True, alpha=0.15, color=AURORA['gray400'])
footer(fig, 'OpenInfraES: INE (población), RAIPEE/electra (recurso), Overpass (red 220/400 kV), '
            'IGN cimas, puertos+desaladoras (costa), embalses MITECO, brownfield plan 2035, Red Natura 2000 (exclusión). '
            'nodos_2050.py v2.',
       'Nodos: MEDIDO (coordenadas de capas) + MODELO (candidatura por scoring; estudio geológico pendiente en marino/cerrado)')
fig.tight_layout(rect=[0, 0.03, 1, 1])
fig.savefig(f'{GRAF}/mapa_nodos_2050.png', dpi=300, bbox_inches='tight')
plt.close(fig)
print("✓ mapa_nodos_2050.png")

# ============================================================
# FIG 2: Reparto por zona (barras apiladas bombeo + baterías)
# ============================================================
fig, ax = plt.subplots(figsize=(11, 6))
zona_names = list(zonas.keys())
pump = [zonas[z]['bombeo_gwh'] for z in zona_names]
batt = [zonas[z]['batt_gwh'] for z in zona_names]
x = np.arange(len(zona_names))
ax.bar(x, pump, label='Bombeo (GWh)', color=AURORA['marca600'], edgecolor=AURORA['gray900'], linewidth=0.5)
ax.bar(x, batt, bottom=pump, label='Baterías (GWh)', color=AURORA['acento500'], edgecolor=AURORA['gray900'], linewidth=0.5)
# Autonomía como línea
aut = [zonas[z]['autonomia_h_almacen'] for z in zona_names]
ax2 = ax.twinx()
ax2.plot(x, aut, 'o--', color=AURORA['gray700'], linewidth=1.5, markersize=5, label='Autonomía (h)')
ax2.set_ylabel('Autonomía del almacén (h)', color=AURORA['gray700'])
ax2.set_ylim(0, max(aut)*1.2)
ax.set_xticks(x); ax.set_xticklabels([z.replace('–','-').replace(' (Atlántico)','').replace(' (Med)','') for z in zona_names],
                                       rotation=30, ha='right', fontsize=8)
ax.set_ylabel('Almacén asignado (GWh)')
ax.set_title('Reparto del almacén por zona — 2.500 GWh bombeo + 600 GWh baterías, cobertura 11/11 zonas',
             fontsize=11, color=AURORA['gray900'], pad=12)
ax.legend(loc='upper left', fontsize=8); ax2.legend(loc='upper right', fontsize=8)
ax.grid(True, axis='y', alpha=0.15, color=AURORA['gray400'])
footer(fig, 'nodos_2050.json (tabla de nodos por capas OpenInfraES). Autonomía = almacén zonal / demanda pico 2050 '
            '(2 kW/hab, MODELO).', 'Asignación: MEDIDO (demanda INE, recurso RAIPEE) + MODELO (scoring geología)')
fig.tight_layout(rect=[0, 0.04, 1, 1])
fig.savefig(f'{GRAF}/reparto_zonas_2050.png', dpi=300, bbox_inches='tight')
plt.close(fig)
print("✓ reparto_zonas_2050.png")

# ============================================================
# FIG 3: Autonomía por nodo (barras horizontales)
# ============================================================
fig, ax = plt.subplots(figsize=(10, 9))
nodos_sorted = sorted(nodos_list, key=lambda n: n['autonomia_h_solo'])
y = np.arange(len(nodos_sorted))
colors = [TIPO_COLOR[n['tipo']] for n in nodos_sorted]
ax.barh(y, [n['autonomia_h_solo'] for n in nodos_sorted], color=colors, edgecolor=AURORA['gray900'], linewidth=0.4)
ax.set_yticks(y)
ax.set_yticklabels([f"{n['nombre'][:22]} ({n['tipo'][:4]})" for n in nodos_sorted], fontsize=7)
ax.set_xlabel('Autonomía del nodo (h) — GWh del nodo / demanda pico de su zona (2 kW/hab)')
ax.set_title('Autonomía por nodo — horas que cada nodo cubriría la demanda pico de su zona',
             fontsize=11, color=AURORA['gray900'], pad=12)
ax.grid(True, axis='x', alpha=0.15, color=AURORA['gray400'])
# Leyenda tipo
leg = [mpatches.Patch(color=TIPO_COLOR[t], label=TIPO_LABEL[t]) for t in ['marino','cerrado','bateria']]
ax.legend(handles=leg, loc='lower right', fontsize=8)
footer(fig, 'nodos_2050.json. Autonomía = GWh del nodo × 1000 / demanda pico MW de la zona (MODELO: 2 kW/hab pico).',
       'Coordenadas y GWh: MEDIDO (capas) + MODELO (scoring)')
fig.tight_layout(rect=[0, 0.03, 1, 1])
fig.savefig(f'{GRAF}/autonomia_nodos_2050.png', dpi=300, bbox_inches='tight')
plt.close(fig)
print("✓ autonomia_nodos_2050.png")

# ============================================================
# FIG 4: Comparativa de costes (concentrada / agregada / distribuida)
# ============================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.5))
formas = ['concentrada', 'agregada', 'distribuida']
labels = ['Concentrada\n(megaobras)', 'Agregada\n(candidata A)', 'Distribuida\n(28 nodos)']
capex = [costes['formas'][f]['capex_total_g'] for f in formas]
lcoe = [costes['formas'][f]['lcoe_eur_mwh'] for f in formas]
lcoe_ent = [costes['formas'][f]['lcoe_modelo_entregado_eur_mwh'] for f in formas]
colors_form = [AURORA['gray400'], AURORA['marca600'], AURORA['acento500']]

b1 = ax1.bar(labels, capex, color=colors_form, edgecolor=AURORA['gray900'], linewidth=0.5)
ax1.set_ylabel('CAPEX sistema (G€)')
ax1.set_title('CAPEX total (perímetro común)', fontsize=10, color=AURORA['gray900'])
for b, v in zip(b1, capex):
    ax1.text(b.get_x()+b.get_width()/2, v+8, f'{v:.0f}', ha='center', fontsize=9, color=AURORA['gray800'])
ax1.set_ylim(0, max(capex)*1.15)
ax1.grid(True, axis='y', alpha=0.15, color=AURORA['gray400'])

x = np.arange(len(formas)); w = 0.35
b2 = ax2.bar(x-w/2, lcoe, w, label='LCOE corregido', color=colors_form, edgecolor=AURORA['gray900'], linewidth=0.5)
b3 = ax2.bar(x+w/2, lcoe_ent, w, label='LCOE modelo entregado', color=colors_form, alpha=0.5,
             edgecolor=AURORA['gray900'], linewidth=0.5, hatch='//')
ax2.set_xticks(x); ax2.set_xticklabels(labels, fontsize=8)
ax2.set_ylabel('LCOE sistema (€/MWh)')
ax2.set_title('LCOE — corregido vs modelo entregado', fontsize=10, color=AURORA['gray900'])
ax2.legend(fontsize=7.5)
for b, v in zip(b2, lcoe):
    ax2.text(b.get_x()+b.get_width()/2, v+1, f'{v:.0f}', ha='center', fontsize=8, color=AURORA['gray800'])
ax2.set_ylim(0, max(lcoe)*1.18)
ax2.grid(True, axis='y', alpha=0.15, color=AURORA['gray400'])

fig.suptitle('Sobrecoste de distribuir el almacén — perímetro común (286+242 GW ren, 600 GWh batt, 14 TWh desal)',
             fontsize=11, color=AURORA['gray900'], y=1.02)
delta = costes['delta_distribuida_vs_agregada']
footer(fig, f"costes_distribuido.py. Precios: IDAE 2024 (cerrado 800-1.500 €/kW), JRC 2024 (marino 1.500-2.500 €/kW). "
            f"Δ distribuida vs agregada: {delta['capex_g']:+} G€ ({delta['capex_pct']:+} %), LCOE {delta['lcoe_eur_mwh']:+} €/MWh.",
       'CAPEX: MEDIDO (modelo plan) + MODELO (precio por escala). Bug OPEX red/baterías del modelo entregado corregido en columna "corregido".')
fig.tight_layout(rect=[0, 0.04, 1, 0.98])
fig.savefig(f'{GRAF}/comparativa_costes.png', dpi=300, bbox_inches='tight')
plt.close(fig)
print("✓ comparativa_costes.png")

# ============================================================
# FIG 5: LOLE zonal (3 paneles: demand, revealed, EENS) — PEOR AÑO de cada modo
# ============================================================
try:
    with open(f'{OUT}/zonal_results_demand.json') as f: zd = json.load(f)
    with open(f'{OUT}/zonal_results_revealed.json') as f: zr = json.load(f)
    fig, axes = plt.subplots(1, 3, figsize=(16, 6))
    zona_names = list(zd['zonas'].keys())
    x = np.arange(len(zona_names))
    short = [z.replace('–','-').replace(' (Atlántico)','').replace(' (Med)','') for z in zona_names]
    
    # Peor año de cada modo (máximo EENS total) — dato coherente, no mezcla de años
    def worst_year(res):
        return max(res['por_año'], key=lambda a: sum(res['por_año'][a]['ns_gwh'].values()))
    wy_d = worst_year(zd); wy_r = worst_year(zr)
    lole_d = [zd['por_año'][wy_d]['ns_hours'][z] for z in zona_names]
    lole_r = [zr['por_año'][wy_r]['ns_hours'][z] for z in zona_names]
    eens_d = [zd['por_año'][wy_d]['ns_gwh'][z] for z in zona_names]
    
    def bars(ax, vals, color, title, ylab):
        b = ax.bar(x, vals, color=color, edgecolor=AURORA['gray900'], linewidth=0.4)
        ax.set_xticks(x); ax.set_xticklabels(short, rotation=40, ha='right', fontsize=7)
        ax.set_ylabel(ylab); ax.set_title(title, fontsize=9.5, color=AURORA['gray900'])
        ax.grid(True, axis='y', alpha=0.15, color=AURORA['gray400'])
        top = max(vals) if max(vals) > 0 else 1
        for xi, v in zip(x, vals):
            ax.text(xi, v + top*0.02, f'{v:.0f}', ha='center', fontsize=6.5, color=AURORA['gray800'])
        ax.set_ylim(0, top*1.15)
        return b
    
    bars(axes[0], lole_d, AURORA['marca600'], f'LOLE — demanda-proporcional (peor año {wy_d})', 'LOLE (h)')
    axes[0].axhline(0, color=AURORA['red500'], linewidth=1, linestyle=':')
    axes[0].text(0.02, 0.95, 'LOLE nacional (sim_v4) = 0 h', transform=axes[0].transAxes,
                 fontsize=6.5, color=AURORA['red500'], va='top')
    bars(axes[1], lole_r, AURORA['gray400'], f'LOLE — capacidad-hoy (peor año {wy_r})', 'LOLE (h)')
    bars(axes[2], eens_d, AURORA['acento500'], f'EENS — demanda-proporcional (peor año {wy_d})', 'EENS (GWh)')
    
    fig.suptitle('Modelo zonal simplificado — LOLE/EENS por zona en el peor año, con almacén distribuido y corredores 4 GW (MODELO)',
                 fontsize=10.5, color=AURORA['gray900'], y=1.02)
    footer(fig, 'sim_zonal.py (11 zonas, dispatch horario + transferencias greedy 4 GW, ERA5 provincial calibrado). '
                'LOLE zonal ≠ LOLE nacional: la suma de horas por zona no es el LOLE nacional (sim_v4 = 0 h). '
                'Demand: peor año 2023 (EENS 2.001 GWh, 8/11 zonas con déficit). Revealed: peor año 2025, contaminado por el dato de Extremadura.',
           'MODELO: demanda zonal = perfil nacional × share población; corredores 4 GW supuestos; Canarias proxy Almería; '
           'asignación VRE = bracket demand-proporcional vs capacidad-hoy')
    fig.tight_layout(rect=[0, 0.05, 1, 0.97])
    fig.savefig(f'{GRAF}/lole_zonal_2050.png', dpi=300, bbox_inches='tight')
    plt.close(fig)
    print(f"✓ lole_zonal_2050.png (demand peor año {wy_d}, revealed peor año {wy_r})")
except FileNotFoundError as e:
    print(f"⚠ FIG 5 omitida (falta zonal_results_*.json): {e}")

print(f"\nFiguras en {GRAF}/")
for f in sorted(os.listdir(GRAF)):
    print(f"  {f}  ({os.path.getsize(os.path.join(GRAF,f))/1024:.0f} KB)")