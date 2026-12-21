#!/usr/bin/env python3
"""costes_distribuido.py — Sobrecoste de distribuir el almacén (perímetro común).

Compara tres formas de desplegar los mismos 2.500 GWh de bombeo + 600 GWh de baterías:
  CONCENTRADA: megaobras en pocos sitios, precio bajo del rango (IDAE/JRC low).
  AGREGADA:    candidata A entregada, precio medio del modelo (1.500-2.500 / 1.100-1.800).
  DISTRIBUIDA: 28 nodos (tabla de nodos_2050.json), precio alto (IDAE 800-1.500 cerrado,
               JRC 1.500-2.500 marino → extremo alto para unidades pequeñas dispersas).

Perímetro común (idéntico en las tres): renovables 286+242 GW, baterías 600 GWh,
desalación 14 TWh, red base REE 13,6 G€ + refuerzo. Solo cambia: precio del bombeo
según escala/sitios + delta de red (refuerzo entre nodos vs líneas largas evitadas).

Fuentes: IDAE 2024 (bombeo cerrado 800-1.500 €/kW), JRC 2024 (marino 1.500-2.500 €/kW),
modelo de coste del plan (costes_2050.py, WACC 6%, CRF por vida útil).

Salida: costes_distribuido.json
"""
import json

OUT = '/home/nan/.hermes/cache/scratch/plan2035'

with open(f'{OUT}/nodos_2050.json') as f:
    nodos = json.load(f)

# Potencia real por tipo desde la tabla de nodos
marino_gwh = sum(c['gwh'] for c in nodos['nodos'] if c['tipo'] == 'marino')
cerrado_gwh = sum(c['gwh'] for c in nodos['nodos'] if c['tipo'] == 'cerrado')
batt_gwh = sum(c['gwh'] for c in nodos['nodos'] if c['tipo'] == 'bateria')
n_marino = sum(1 for c in nodos['nodos'] if c['tipo'] == 'marino')
n_cerrado = sum(1 for c in nodos['nodos'] if c['tipo'] == 'cerrado')
n_batt = sum(1 for c in nodos['nodos'] if c['tipo'] == 'bateria')
n_nodos = len(nodos['nodos'])

PUMP_GW = (marino_gwh + cerrado_gwh) / 15.0  # potencia bombeo (15 h)
MARINO_GW = marino_gwh / 15.0
CERRADO_GW = cerrado_gwh / 15.0

def crf(w, n): return w * (1+w)**n / ((1+w)**n - 1)
WACC = 0.06
CRF_PUMP = crf(WACC, 40)   # 0,0665
CRF_GRID = crf(WACC, 40)
CRF_BATT = crf(WACC, 12)   # 0,1193

# ---------- Perímetro común (idéntico en las 3 formas) ----------
# Del modelo candidata A (costes_2050.py): renovables, baterías, desal, red base
WIND_NEW_GW = 286 - 31.3   # 254,7
SOLAR_NEW_GW = 242 - 27.2  # 214,8
REN_LO = WIND_NEW_GW*781/1000 + SOLAR_NEW_GW*642/1000
REN_HI = WIND_NEW_GW*1000/1000 + SOLAR_NEW_GW*851/1000
REN_MID = (REN_LO + REN_HI)/2
BATT_LO = batt_gwh*128/1000; BATT_HI = batt_gwh*178/1000
BATT_MID = (BATT_LO + BATT_HI)/2
DESAL_MID = (8 + 15)/2          # G€
GRID_BASE_MID = (18 + 24)/2     # G€ (REE 13,6 + refuerzo)

# ---------- Tres formas del bombeo ----------
# Precios €/kW. Fuentes: IDAE 2024 (cerrado 800-1.500), JRC 2024 (marino 1.500-2.500).
# Concentrada = extremo bajo (megaobras, economías de escala).
# Agregada   = media del modelo entregado (marino 1.500-2.500 → 2.000; cerrado 1.100-1.800 → 1.450).
# Distribuida = extremo alto (unidades pequeñas dispersas: más obra civil por GW,
#               más conexiones, más permisos; IDAE/JRC high).
FORMAS = {
    'concentrada': {'marino': 1500, 'cerrado': 800,  'nodos': '5-10 megaobras'},
    'agregada':    {'marino': 2000, 'cerrado': 1450, 'nodos': '10-20 sitios grandes'},
    'distribuida': {'marino': 2500, 'cerrado': 1500, 'nodos': f'{n_nodos} nodos (tabla)'},
}

# Delta de red por forma (MODELO declarado):
#  - refuerzo entre nodos: más nodos → más conexión al backbone 400 kV
#  - líneas largas evitadas: generación/almacén cercano a demanda → menos evacuación
#  - desarrollo y permisos: más sitios → más estudios/permisos (aunque menores por sitio)
GRID_DELTA = {
    'concentrada': {'nodos_ref': -3, 'lineas_evitadas': 0, 'permisos': 0},
    'agregada':    {'nodos_ref': 0,  'lineas_evitadas': 0, 'permisos': 0},
    'distribuida': {'nodos_ref': 8,  'lineas_evitadas': -8, 'permisos': 3},
}
# rangos MODELO: nodos_ref +5..+10 (mid 8); lineas_evitadas −5..−15 (mid −8); permisos +2..+5 (mid 3)

resultados = {}
for forma, params in FORMAS.items():
    pump_capex = MARINO_GW*params['marino']/1000 + CERRADO_GW*params['cerrado']/1000
    gd = GRID_DELTA[forma]
    grid_delta = gd['nodos_ref'] + gd['lineas_evitadas'] + gd['permisos']
    grid_total = GRID_BASE_MID + grid_delta
    
    capex_total = REN_MID + pump_capex + BATT_MID + DESAL_MID + grid_total
    
    # Anualizado (CRF por vida útil; bombeo y red 40 años)
    ann_capex = (WIND_NEW_GW*(781+1000)/2/1000*crf(WACC,25)
                 + SOLAR_NEW_GW*(642+851)/2/1000*crf(WACC,25)
                 + pump_capex*CRF_PUMP
                 + BATT_MID*CRF_BATT
                 + DESAL_MID*crf(WACC,25)
                 + grid_total*CRF_GRID)
    
    # OPEX (G€/año): GW × €/kW-año / 1000. Eólica 25 (nueva+existente = 286 GW),
    # FV 12 (nueva+existente = 242 GW), bombeo 45 (marino ×1,25), red 1,5 % CAPEX,
    # baterías 2 % CAPEX, hidro existente 15 €/kW-año (16,8 GW).
    opex_wind_solar = (286*25 + 242*12) / 1000
    opex_pump = (MARINO_GW*45*1.25 + CERRADO_GW*45) / 1000
    opex_grid = grid_total * 0.015
    opex_hidro = 16.8 * 15 / 1000
    opex_batt = BATT_MID * 0.02
    opex_total = opex_wind_solar + opex_pump + opex_grid + opex_hidro + opex_batt
    
    total_anual = ann_capex + opex_total
    lcoe = total_anual * 1e9 / (480000 * 1000)  # €/MWh
    
    # LCOE con el modelo ENTREGADO (costes_2050.py): su OPEX mete grid×0,015 y
    # batt×0,02 (en G€) dentro de una suma que se divide por 1000 → subestimados
    # ×1000. Bug de unidades detectado 07-dic-2026; NO invierte conclusiones
    # (delta distribuido-vs-agregada idéntico). Se reportan ambas para comparabilidad.
    opex_entregado = ((254.7*25 + 214.8*12 + 31.3*25 + 27.2*12)
                      + (MARINO_GW+CERRADO_GW)*45*(1 + 0.25*0.35)   # fórmula exacta del modelo entregado
                      + grid_total*0.015 + 16.8*15 + BATT_MID*0.02) / 1000
    lcoe_entregado = (ann_capex + opex_entregado) * 1e9 / (480000 * 1000)
    
    resultados[forma] = {
        'precio_marino_eur_kw': params['marino'],
        'precio_cerrado_eur_kw': params['cerrado'],
        'nodos': params['nodos'],
        'pump_capex_g': round(pump_capex, 1),
        'grid_delta_g': grid_delta,
        'grid_total_g': round(grid_total, 1),
        'capex_total_g': round(capex_total, 1),
        'capex_anual_g': round(ann_capex, 2),
        'opex_g': round(opex_total, 2),
        'opex_modelo_entregado_g': round(opex_entregado, 2),
        'total_anual_g': round(total_anual, 2),
        'lcoe_eur_mwh': round(lcoe, 1),
        'lcoe_modelo_entregado_eur_mwh': round(lcoe_entregado, 1),
    }

# ---------- Delta explícito distribuida vs agregada ----------
d = resultados['distribuida']; a = resultados['agregada']; c = resultados['concentrada']
delta_capex = d['capex_total_g'] - a['capex_total_g']
delta_pct = delta_capex / a['capex_total_g'] * 100
delta_lcoe = d['lcoe_eur_mwh'] - a['lcoe_eur_mwh']

# ---------- Autonomía por nodo (desde nodos_2050.json) ----------
autonomia = [{'nodo': f"{n['nombre']} ({n['tipo']})", 'zona': n['zona'],
              'gwh': n['gwh'], 'gw': n['gw'], 'autonomia_h_solo': n['autonomia_h_solo']}
             for n in sorted(nodos['nodos'], key=lambda x: -x['gwh'])]

output = {
    'metadata': {
        'fecha': '2026-12-07',
        'perimetro_comun': 'renovables 286+242 GW + baterías 600 GWh + desalación 14 TWh + red base (18-24 G€). Solo cambia el bombeo: precio según escala/sitios + delta red.',
        'fuentes_precios': 'IDAE 2024 (cerrado 800-1.500 €/kW), JRC 2024 (marino 1.500-2.500 €/kW), modelo plan (costes_2050.py)',
        'wacc': '6 %', 'crf_pump_40a': round(CRF_PUMP, 4), 'crf_batt_12a': round(CRF_BATT, 4),
        'supuestos_red': 'MODELO: refuerzo entre nodos +5..+10 G€ (mid 8); líneas largas evitadas −5..−15 G€ (mid −8); permisos/desarrollo +2..+5 G€ (mid 3)',
    },
    'potencia_bombeo_gw': {'marino': round(MARINO_GW, 1), 'cerrado': round(CERRADO_GW, 1),
                           'total': round(PUMP_GW, 1)},
    'formas': resultados,
    'delta_distribuida_vs_agregada': {
        'capex_g': round(delta_capex, 1),
        'capex_pct': round(delta_pct, 1),
        'lcoe_eur_mwh': round(delta_lcoe, 1),
        'desglose': {
            'precio_bombeo': round(d['pump_capex_g'] - a['pump_capex_g'], 1),
            'red_neta': d['grid_delta_g'] - a['grid_delta_g'],
        },
    },
    'autonomia_nodos': autonomia,
}

with open(f'{OUT}/costes_distribuido.json', 'w') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print("=== SOBRECOSTE DE DISTRIBUIR (perímetro común) ===")
print(f"Bombeo: marino {MARINO_GW:.1f} GW + cerrado {CERRADO_GW:.1f} GW = {PUMP_GW:.1f} GW | {n_nodos} nodos")
print(f"{'Forma':<14}{'€/kW mar':>9}{'€/kW cier':>10}{'Pump G€':>9}{'Red Δ G€':>9}{'CAPEX G€':>10}{'LCOE':>7}")
for forma, r in resultados.items():
    print(f"{forma:<14}{r['precio_marino_eur_kw']:>9}{r['precio_cerrado_eur_kw']:>10}"
          f"{r['pump_capex_g']:>9.1f}{r['grid_delta_g']:>9}{r['capex_total_g']:>10.1f}{r['lcoe_eur_mwh']:>7.1f}")
print(f"\nΔ distribuida vs agregada: {delta_capex:+.1f} G€ ({delta_pct:+.1f} %), LCOE {delta_lcoe:+.1f} €/MWh")
print(f"Desglose: precio bombeo {d['pump_capex_g']-a['pump_capex_g']:+.1f} G€, red neta {d['grid_delta_g']-a['grid_delta_g']:+d} G€")
print(f"\nGuardado: {OUT}/costes_distribuido.json")