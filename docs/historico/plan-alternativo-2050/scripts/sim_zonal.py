#!/usr/bin/env python3
"""sim_zonal.py — Modelo zonal del Plan Alternativo 2050 (candidata A distribuida).

11 zonas, perfiles ERA5 por provincia, almacenamiento por nodo, transferencia entre zonas.
Dispatch horario: batería → bombeo → (surplus: desalación/export) / (déficit: import).
Transferencias: greedy entre zonas adyacentes, corredor 4 GW (MODELO, backbone 400 kV).
Imports/exports nacionales (5/4 GW): recurso nacional tras transferencias zonales.
Cierre de SOC: itera fracción inicial por año hasta soc_fin ≈ soc_init.

Supuestos declarados (MODELO):
  - Demanda por zona: perfil nacional × share población (shape horario nacional, sin dato zonal).
  - Perfiles v/s: ERA5 provincial × capacidad instalada, calibración K_W/K_S (sim_v2).
  - Canarias: perfiles v/s Almería (proxy, sin ERA5 islas).
  - CSP 5 GW/50 GWh: asignado a Sureste (Med) (donde está el CSP español).
  - DR 6 GW: repartido proporcional a demanda por zona.
  - Hidro: presupuesto REE variable × frac capacidad hidro zona + nueva 6700 GWh.
  - Transferencias: 4 GW por corredor (MODELO).
  - Desalación 10 GW/14 TWh: zonas costeras proporcional a población.

Salida: zonal_results_demand.json / zonal_results_revealed.json (según modo de asignación).
"""
import json, os, math, datetime, time
import numpy as np

OUT = '/home/nan/.hermes/cache/scratch/plan2035'
ERA5_DIR = os.path.join(OUT, 'era5')

# ============================================================
# ZONAS (códigos INE de provincia, correctos)
# ============================================================
ZONAS = {
    'Nordeste atlántico': ['15','27','32','36','33','39'],
    'País Vasco–Navarra': ['01','20','48','31'],
    'Aragón':             ['50','44','22','26'],
    'Castilla y León':    ['09','24','34','37','40','47','49','42','05'],
    'Madrid–Mancha':      ['28','45','19','13','02','16'],
    'Extremadura':        ['06','10'],
    'Sur (Atlántico)':    ['41','21','11','14'],
    'Sureste (Med)':      ['18','04','23','29'],
    'Levante–Balears':    ['46','03','12','30','07'],
    'Cataluña':           ['08','17','43','25'],
    'Canarias':           ['35','38'],
}
ZONA_LIST = list(ZONAS.keys())
Z_IDX = {z: i for i, z in enumerate(ZONA_LIST)}
NZ = len(ZONA_LIST)

PROV_CODE = {'01':'Araba/Álava','02':'Albacete','03':'Alicante','04':'Almería','05':'Ávila','06':'Badajoz',
    '07':'Illes Balears','08':'Barcelona','09':'Burgos','10':'Cáceres','11':'Cádiz','12':'Castellón',
    '13':'Ciudad Real','14':'Córdoba','15':'A Coruña','16':'Cuenca','17':'Girona','18':'Granada',
    '19':'Guadalajara','20':'Gipuzkoa','21':'Huelva','22':'Huesca','23':'Jaén','24':'León',
    '25':'Lleida','26':'La Rioja','27':'Lugo','28':'Madrid','29':'Málaga','30':'Murcia','31':'Navarra',
    '32':'Ourense','33':'Asturias','34':'Palencia','35':'Las Palmas','36':'Pontevedra','37':'Salamanca',
    '38':'Santa Cruz de Tenerife','39':'Cantabria','40':'Segovia','41':'Sevilla','42':'Soria',
    '43':'Tarragona','44':'Teruel','45':'Toledo','46':'Valencia','47':'Valladolid','48':'Bizkaia',
    '49':'Zamora','50':'Zaragoza','51':'Ceuta','52':'Melilla'}
name2code = {v: k for k, v in PROV_CODE.items()}
code2zona = {c: z for z, cs in ZONAS.items() for c in cs}

# Adjacencia física (red 400 kV real)
ADJACENCIA = {
    'Nordeste atlántico': ['País Vasco–Navarra', 'Castilla y León'],
    'País Vasco–Navarra': ['Nordeste atlántico', 'Aragón', 'Castilla y León'],
    'Aragón':             ['País Vasco–Navarra', 'Castilla y León', 'Madrid–Mancha', 'Cataluña'],
    'Castilla y León':    ['Nordeste atlántico', 'País Vasco–Navarra', 'Aragón', 'Madrid–Mancha'],
    'Madrid–Mancha':      ['Aragón', 'Castilla y León', 'Extremadura', 'Sur (Atlántico)', 'Sureste (Med)', 'Levante–Balears'],
    'Extremadura':        ['Madrid–Mancha', 'Sur (Atlántico)'],
    'Sur (Atlántico)':    ['Madrid–Mancha', 'Extremadura', 'Sureste (Med)'],
    'Sureste (Med)':      ['Madrid–Mancha', 'Sur (Atlántico)', 'Levante–Balears'],
    'Levante–Balears':    ['Madrid–Mancha', 'Sureste (Med)', 'Cataluña'],
    'Cataluña':           ['Aragón', 'Levante–Balears'],
    'Canarias':           [],
}
CORREDOR_GW = 4.0  # MODELO: backbone 400 kV

# PROV2LOC para mapeo provincia → ubicación ERA5
PROV2LOC = {
 "A Coruña":"acoruna","Lugo":"lugo","Ourense":"ourense","Pontevedra":"ourense",
 "Asturias":"oviedo","Oviedo":"oviedo","Gijón":"oviedo","Santander":"santander","Cantabria":"santander",
 "Álava":"vitoria","Alava":"vitoria","Vizcaya":"vitoria","Bizkaia":"vitoria","Guipúzcoa":"vitoria","Gipuzkoa":"vitoria",
 "Navarra":"pamplona","Teruel":"teruel","Zaragoza":"zaragoza","Soria":"teruel","Segovia":"madrid",
 "Burgos":"burgos","Palencia":"burgos","Salamanca":"salamanca","Zamora":"zamora","León":"zamora","Valladolid":"zamora",
 "Ávila":"madrid","Avila":"madrid","Ciudad Real":"ciudad_real","Albacete":"albacete","Cuenca":"albacete",
 "Toledo":"madrid","Guadalajara":"madrid","Madrid":"madrid",
 "Badajoz":"badajoz","Cáceres":"merida","Caceres":"merida",
 "Sevilla":"sevilla","Jaén":"jaen","Jaen":"jaen","Córdoba":"jaen","Cordoba":"jaen","Huelva":"badajoz",
 "Cádiz":"sevilla","Cadiz":"sevilla","Granada":"almeria","Almería":"almeria","Almeria":"almeria",
 "Murcia":"murcia","Alicante":"murcia","Valencia":"murcia","Castellón":"teruel","Castellon":"teruel",
 "Barcelona":"barcelona","Girona":"barcelona","Tarragona":"barcelona","Lleida":"zaragoza",
 "Baleares":"murcia","Balears":"murcia",
 "Las Palmas":"almeria","Santa Cruz de Tenerife":"almeria",  # MODELO proxy
}

# ============================================================
# PARÁMETROS CANDIDATA A
# ============================================================
WIND_2050_GW = 286.0
SOLAR_2050_GW = 242.0
DEMAND_GWH = 480000.0  # 480 TWh
KW_HAB_PICO = 2.0
PUMP_HOURS = 15.0   # bombeo: GWh / 15 = GW
BATT_HOURS = 5.0    # baterías: GWh / 5 = GW
RT_BATT = 0.88      # round-trip baterías
RT_PUMP = 0.78      # round-trip bombeo
CSP_GW = 5.0        # CSP asignado a Sureste
CSP_GWH = 50.0
CSP_RT = 0.85
DR_GW = 6.0         # respuesta demanda, repartida por demanda
IMPORT_GW = 5.0     # interconexiones nacionales
EXPORT_GW = 4.0
DESAL_GW = 10.0     # desalación flexible
DESAL_GWH = 14000.0 # 14 TWh/año
ZONAS_COSTERAS = ['Nordeste atlántico','País Vasco–Navarra','Sur (Atlántico)',
                  'Sureste (Med)','Levante–Balears','Cataluña','Canarias']

# ============================================================
# CARGA DE DATOS
# ============================================================
print("Cargando datos…"); t0 = time.time()

with open(f'{OUT}/nodos_2050.json') as f: nodos = json.load(f)
with open(f'{OUT}/plantas_por_provincia.json') as f: pp = json.load(f)

# Población, capacidad actual, almacenamiento por zona
z_pop = np.array([nodos['zonas'][z]['poblacion'] for z in ZONA_LIST], dtype=float)
z_nacional = z_pop.sum()
z_wind_hoy = np.array([nodos['zonas'][z]['viento_gw_hoy'] for z in ZONA_LIST])
z_solar_hoy = np.array([nodos['zonas'][z]['solar_gw_hoy'] for z in ZONA_LIST])
z_hidro_hoy = np.array([nodos['zonas'][z]['hidro_gw_hoy'] for z in ZONA_LIST])
z_pump_gwh = np.array([nodos['zonas'][z]['bombeo_gwh'] for z in ZONA_LIST])
z_batt_gwh = np.array([nodos['zonas'][z]['batt_gwh'] for z in ZONA_LIST])

# Capacidad 2050 por zona: DOS modos de asignación (sensitivity, ambos MODELO declarados):
#   'revealed': proporcional a capacidad instalada HOY (revealed preference).
#               Sesgo: congela el mapa actual (etapa temprana del despliegue);
#               zonas con poco installed hoy (Cataluña, Canarias, Levante) quedan
#               estructuralmente cortas frente a su demanda 2050.
#   'demand':   proporcional a la demanda de la zona (share poblacional).
#               Neutro: cada zona aloja su share de renovables; no sesga contra
#               zonas resource-poor, pero ignora dónde se construye realmente.
# La asignación óptima requeriría datos de recurso+superficie+permisos por zona
# (no están en el repo) → se reportan los dos extremos como bracket.
import sys
ALLOC_MODE = os.environ.get('ALLOC_MODE', 'demand')  # 'demand' o 'revealed'

tot_wind_hoy = z_wind_hoy.sum()
tot_solar_hoy = z_solar_hoy.sum()
if ALLOC_MODE == 'revealed':
    z_wind_2050 = WIND_2050_GW * z_wind_hoy / tot_wind_hoy if tot_wind_hoy > 0 else np.zeros(NZ)
    z_solar_2050 = SOLAR_2050_GW * z_solar_hoy / tot_solar_hoy if tot_solar_hoy > 0 else np.zeros(NZ)
else:  # demand-proportional (share poblacional = share de demanda)
    dem_share = z_pop / z_nacional
    z_wind_2050 = WIND_2050_GW * dem_share
    z_solar_2050 = SOLAR_2050_GW * dem_share
# Canarias: en modo revealed sin capacidad hoy → proxy; en demand ya tiene share
if ALLOC_MODE == 'revealed':
    z_wind_2050[Z_IDX['Canarias']] = 4.7
    z_solar_2050[Z_IDX['Canarias']] = 1.0

# Potencia de almacenamiento por zona
z_pump_gw = z_pump_gwh / PUMP_HOURS
z_batt_gw = z_batt_gwh / BATT_HOURS

# Demanda pico por zona (MW)
z_pico_mw = z_pop * KW_HAB_PICO / 1000

# DR por zona (proporcional a demanda)
z_dr_mw = DR_GW * 1000 * z_pop / z_nacional

# Desalación por zona costera (proporcional a población)
z_desal_mw = np.zeros(NZ)
z_desal_gwh_budget = np.zeros(NZ)
costera_pop = sum(z_pop[Z_IDX[z]] for z in ZONAS_COSTERAS)
for z in ZONAS_COSTERAS:
    i = Z_IDX[z]
    frac = z_pop[i] / costera_pop
    z_desal_mw[i] = DESAL_GW * 1000 * frac
    z_desal_gwh_budget[i] = DESAL_GWH * frac

# Hidro por zona (frac capacidad hidro actual)
tot_hidro = z_hidro_hoy.sum()
z_hidro_frac = z_hidro_hoy / tot_hidro if tot_hidro > 0 else np.zeros(NZ)

print(f"  zonas: {NZ} | pop total: {z_nacional/1e6:.1f}M | pico total: {z_pico_mw.sum()/1000:.1f} GW")
print(f"  viento 2050: {z_wind_2050.sum():.0f} GW | solar 2050: {z_solar_2050.sum():.0f} GW")
print(f"  bombeo: {z_pump_gwh.sum():.0f} GWh / {z_pump_gw.sum():.1f} GW | batt: {z_batt_gwh.sum():.0f} GWh / {z_batt_gw.sum():.1f} GW")

# ============================================================
# ERA5: carga por año y ubicación
# ============================================================
def wind_cf(v):
    V_IN, V_RATED, V_OUT = 2.5, 10.0, 25.0
    if v < V_IN or v >= V_OUT: return 0.0
    if v >= V_RATED: return 1.0
    return (v**3 - V_IN**3) / (V_RATED**3 - V_IN**3)

def solar_cf(g, t):
    PR_BASE, TRACKER = 0.80, 1.15
    tcell = t + 0.031 * g
    ftemp = 1 - 0.004 * (tcell - 25)
    return max(0.0, (g/1000.0) * PR_BASE * ftemp * TRACKER)

# Calibración desde 2025 (idéntica a sim_v2)
CF_WIND_MED = 58598/32184/8.76
CF_SOL_MED  = 60592/35823/8.76

def load_loc_year(loc, year):
    """Carga un LOC para un año. 2025: fichero suelto; 2021-2024: multi-año."""
    if year == 2025:
        fp = f'{ERA5_DIR}/{loc}.json'
    else:
        fp = f'{ERA5_DIR}/{loc}_2021_2024.json'
    with open(fp) as f: d = json.load(f)
    times = d['hourly']['time']
    if year == 2025:
        idx = list(range(len(times)))
    else:
        idx = [i for i, t in enumerate(times) if t.startswith(str(year))]
    n = len(idx)
    ws = np.array([d['hourly']['wind_speed_100m'][i] for i in idx])
    sw = np.array([d['hourly']['shortwave_radiation'][i] for i in idx])
    tp = np.array([d['hourly']['temperature_2m'][i] for i in idx])
    return ws, sw, tp, n

# Calibración K_W, K_S (promedio nacional sin ponderar, como sim_v2)
all_locs = sorted(set(PROV2LOC.values()))
n25 = None
w_ann = {}; s_ann = {}
for loc in all_locs:
    ws, sw, tp, n = load_loc_year(loc, 2025)
    n25 = n
    w_ann[loc] = np.mean([wind_cf(v/3.6) for v in ws])
    s_ann[loc] = np.mean([solar_cf(g, t) for g, t in zip(sw, tp)])
K_W = CF_WIND_MED / (sum(w_ann.values()) / len(all_locs))
K_S = CF_SOL_MED / (sum(s_ann.values()) / len(all_locs))
# SC_W, SC_S: se aplican sobre el perfil ponderado nacional; para el zonal los
# absorbemos en la calibración por zona (el weighting provincial ya incluye la
# capacidad real; SC se aplica como factor global adicional).
# Calcular SC desde el perfil nacional ponderado 2025:
wind_cap_prov = {}; solar_cap_prov = {}
for prov, tec in pp.items():
    code = name2code.get(prov)
    if not code: continue
    w = tec.get('wind', {}); mw = w.get('mw', 0) if isinstance(w, dict) else 0
    s = tec.get('solar_pv', {}); smw = s.get('mw', 0) if isinstance(s, dict) else 0
    loc = PROV2LOC.get(prov)
    if loc:
        wind_cap_prov[loc] = wind_cap_prov.get(loc, 0) + mw
        solar_cap_prov[loc] = solar_cap_prov.get(loc, 0) + smw
tw = sum(wind_cap_prov.values()); ts = sum(solar_cap_prov.values())
nat_w_cf = sum(w_ann[loc] * wind_cap_prov.get(loc, 0) for loc in all_locs) / tw if tw else 0
nat_s_cf = sum(s_ann[loc] * solar_cap_prov.get(loc, 0) for loc in all_locs) / ts if ts else 0
SC_W = CF_WIND_MED / nat_w_cf if nat_w_cf > 0 else 1.0
SC_S = CF_SOL_MED / nat_s_cf if nat_s_cf > 0 else 1.0
print(f"  Calibración: K_W={K_W:.4f} K_S={K_S:.4f} SC_W={SC_W:.4f} SC_S={SC_S:.4f}")

# Perfil por zona: capacidad ponderada de LOCs, con calibración K y SC
def build_zone_profiles(year):
    """Devuelve wind_cf_zone (NZ × n) y solar_cf_zone (NZ × n), calibrados."""
    # Cargar LOCs del año
    loc_data = {}
    for loc in all_locs:
        ws, sw, tp, n = load_loc_year(loc, year)
        loc_data[loc] = (ws, sw, tp, n)
    n = loc_data[all_locs[0]][3]
    
    # CF por LOC (calibrado con K)
    loc_wind_cf = {}
    loc_solar_cf = {}
    for loc in all_locs:
        ws, sw, tp, _ = loc_data[loc]
        loc_wind_cf[loc] = np.array([K_W * wind_cf(v/3.6) for v in ws])
        loc_solar_cf[loc] = np.array([K_S * solar_cf(g, t) for g, t in zip(sw, tp)])
    
    # Peso por zona: capacidad provincial → LOC → zona
    # Para cada zona, sumar capacidad de provincias que mapean a cada LOC
    w_weights = np.zeros((NZ, len(all_locs)))
    s_weights = np.zeros((NZ, len(all_locs)))
    loc_idx = {loc: i for i, loc in enumerate(all_locs)}
    for prov, tec in pp.items():
        code = name2code.get(prov)
        if not code: continue
        z = code2zona.get(code)
        if not z: continue
        zi = Z_IDX[z]
        loc = PROV2LOC.get(prov)
        if not loc: continue
        li = loc_idx[loc]
        w = tec.get('wind', {}); wm = w.get('mw', 0) if isinstance(w, dict) else 0
        s = tec.get('solar_pv', {}); sm = s.get('mw', 0) if isinstance(s, dict) else 0
        w_weights[zi, li] += wm
        s_weights[zi, li] += sm
    
    # Normalizar pesos por zona
    w_sum = w_weights.sum(axis=1, keepdims=True)
    s_sum = s_weights.sum(axis=1, keepdims=True)
    w_weights_n = np.divide(w_weights, w_sum, where=w_sum > 0, out=np.zeros_like(w_weights))
    s_weights_n = np.divide(s_weights, s_sum, where=s_sum > 0, out=np.zeros_like(s_weights))
    
    # CF por zona = Σ peso_loc × CF_loc, luego × SC
    wind_mat = np.array([loc_wind_cf[loc] for loc in all_locs])  # (n_locs, n)
    solar_mat = np.array([loc_solar_cf[loc] for loc in all_locs])
    
    wind_zone = (w_weights_n @ wind_mat) * SC_W  # (NZ, n)
    solar_zone = (s_weights_n @ solar_mat) * SC_S
    
    # Canarias: forzar proxy Almería si no tiene pesos
    can_idx = Z_IDX['Canarias']
    almeria_idx = loc_idx.get('almeria')
    if almeria_idx is not None and w_weights[can_idx].sum() == 0:
        wind_zone[can_idx] = loc_wind_cf['almeria'] * SC_W
        solar_zone[can_idx] = loc_solar_cf['almeria'] * SC_S
    
    return wind_zone, solar_zone, n

print(f"  Capas en {time.time()-t0:.1f}s")

# ============================================================
# DEMANDA POR ZONA (perfil nacional × share población)
# ============================================================
HOUR_SHAPE = [0.80,0.77,0.75,0.74,0.75,0.78, 0.88,1.02,1.08,1.06,1.04,1.03,
              1.02,1.00,0.99,1.00,1.03,1.08, 1.14,1.22,1.26,1.20,1.02,0.90]
MONTH_SEASON = {1:1.09,2:1.04,3:1.00,4:0.97,5:0.95,6:0.98, 7:1.04,8:1.03,9:0.97,10:0.98,11:1.02,12:1.07}

def demand_profile_zonal(annual_gwh, year, n):
    """Perfil horario de demanda por zona (MW). Shape nacional × share población."""
    d0 = datetime.date(year, 1, 1)
    raw = []
    for i in range((n+23)//24):
        dt = d0 + datetime.timedelta(days=i)
        season = MONTH_SEASON[dt.month]
        wknd = 0.92 if dt.weekday() >= 5 else 1.0
        for h in range(24):
            raw.append(HOUR_SHAPE[h] * season * wknd)
    raw = np.array(raw[:n])
    mean_t = annual_gwh * 1000 / n
    scale = mean_t / np.mean(raw)
    return raw * scale

# ============================================================
# HIDRO POR ZONA (presupuesto REE variable × frac capacidad + nueva)
# ============================================================
ANUAL_REE = {2021: 25297, 2022: 17841, 2023: 27529, 2024: 34865, 2025: 24200}
MEDIA5 = sum(ANUAL_REE.values()) / 5.0
HIDRO_NUEVA_GWH = 6700.0  # nueva 3.3 GW

# Perfil estacional hidro (simplificado: mismo para todas las zonas)
# Usar perfil mes a mes de sim_v4 si disponible, sino plano
try:
    with open(f'{OUT}/hidro_mes_por_anio.json') as f:
        hidro_mes = json.load(f)
    # hidro_mes: {year: {mes: gwh}} o similar
    def hidro_monthly_profile(year, n):
        """Perfil mensual de hidro (GWh por mes, normalizado)."""
        if str(year) in hidro_mes:
            meses = hidro_mes[str(year)]
            if isinstance(meses, dict):
                total = sum(meses.values())
                if total > 0:
                    # Distribuir GWh por mes proporcionalmente
                    profile = np.zeros(n)
                    for m_str, gwh in meses.items():
                        m = int(m_str) if m_str.isdigit() else m_str
                        frac = gwh / total
                        start_h = (m - 1) * 730  # ~730 h por mes
                        end_h = min(start_h + 730, n)
                        profile[start_h:end_h] = frac * annual_gwh * 1000 / (end_h - start_h)
                    return profile
        # Fallback: plano
        return np.ones(n) * annual_gwh * 1000 / n
except:
    def hidro_monthly_profile(year, n):
        return np.ones(n) * annual_gwh * 1000 / n

# Simplificación: hidro plano por zona (frac capacidad × presupuesto)
# La estacionalidad se aplica a nivel nacional; por zona usamos el mismo perfil
# (MODELO declarado: sin dato de estacionalidad por zona)
def hidro_profile_zonal(year, n):
    budget = ANUAL_REE.get(year, MEDIA5) + HIDRO_NUEVA_GWH * ANUAL_REE.get(year, MEDIA5) / MEDIA5
    # Distribuir plano por hora (sin estacionalidad por zona, MODELO)
    hourly_mw = budget * 1000 / n  # GWh → MWh / h
    return np.ones(n) * hourly_mw * z_hidro_frac  # (NZ,) × escalar → (NZ,)

# Hmm, hidro_profile_zonal should return (NZ, n). Let me fix:
def hidro_profile_zonal(year, n):
    budget = ANUAL_REE.get(year, MEDIA5) + HIDRO_NUEVA_GWH * ANUAL_REE.get(year, MEDIA5) / MEDIA5
    hourly_mw_total = budget * 1000 / n  # MWh/h nacional
    # Por zona: fracción de capacidad hidro
    hourly_mw_zonal = hourly_mw_total * z_hidro_frac  # (NZ,)
    # Devolver (NZ, n): mismo valor cada hora (plano, MODELO)
    return np.tile(hourly_mw_zonal.reshape(-1, 1), (1, n))

# ============================================================
# SIMULACIÓN ZONAL HORARIA
# ============================================================
def simulate_year(year, wind_zone, solar_zone, n, soc0_batt=0.5, soc0_pump=0.5):
    """Simula un año. Devuelve métricas por zona."""
    # Demanda por zona
    z_dem = np.zeros((NZ, n))
    for i, z in enumerate(ZONA_LIST):
        z_dem[i] = demand_profile_zonal(DEMAND_GWH * z_pop[i] / z_nacional, year, n)
    
    # Hidro por zona
    z_hidro = hidro_profile_zonal(year, n)  # (NZ, n)
    
    # Generación renovable por zona (MW)
    z_wind_gen = z_wind_2050.reshape(-1, 1) * 1000 * wind_zone  # (NZ, n) GW→MW × CF
    z_solar_gen = z_solar_2050.reshape(-1, 1) * 1000 * solar_zone
    
    # DR por zona (reduce demanda)
    z_dr = np.tile(z_dr_mw.reshape(-1, 1), (1, n))
    
    # CSP en Sureste
    csp_i = Z_IDX['Sureste (Med)']
    csp_gen = np.zeros((NZ, n))
    csp_soc = np.zeros(n)  # SOC CSP (MWh)
    csp_cap_mwh = CSP_GWH * 1000
    csp_p_mw = CSP_GW * 1000
    
    # Inicializar SOC
    soc_batt = z_batt_gwh * 1000 * soc0_batt  # (NZ,) MWh
    soc_pump = z_pump_gwh * 1000 * soc0_pump
    soc_batt_cap = z_batt_gwh * 1000
    soc_pump_cap = z_pump_gwh * 1000
    soc_batt_init = soc_batt.copy()
    soc_pump_init = soc_pump.copy()
    
    # Métricas
    ns_hours = np.zeros(NZ, dtype=int)
    ns_gwh = np.zeros(NZ)
    curtail_gwh = np.zeros(NZ)
    desal_used_gwh = np.zeros(NZ)
    congestion_h = np.zeros(NZ, dtype=int)
    import_gwh = np.zeros(NZ)
    export_gwh = np.zeros(NZ)
    desal_budget = z_desal_gwh_budget * 1000  # MWh restantes por zona
    import_used = 0.0  # MWh importados nacionales
    export_used = 0.0
    
    # Adjacencia como índices
    adj_idx = {Z_IDX[z]: [Z_IDX[nb] for nb in ADJACENCIA[z]] for z in ZONA_LIST}
    
    for h in range(n):
        # Net por zona (MW): demanda - generación - hidro + DR (DR reduce demanda)
        net = z_dem[:, h] - z_wind_gen[:, h] - z_solar_gen[:, h] - z_hidro[:, h] - z_dr[:, h]
        
        # --- FASE 1: Almacenamiento local por zona ---
        # Deficit: batería → bombeo
        deficit = net > 0
        surplus = net < 0
        
        # Batería descarga (deficit)
        batt_discharge = np.zeros(NZ)
        for i in range(NZ):
            if deficit[i]:
                max_dis = min(z_batt_gw[i] * 1000, net[i], soc_batt[i] * RT_BATT)
                batt_discharge[i] = max_dis
                soc_batt[i] -= max_dis / RT_BATT
                net[i] -= max_dis
        
        # Bombeo descarga (deficit)
        pump_discharge = np.zeros(NZ)
        for i in range(NZ):
            if net[i] > 0:
                max_dis = min(z_pump_gw[i] * 1000, net[i], soc_pump[i] * RT_PUMP)
                pump_discharge[i] = max_dis
                soc_pump[i] -= max_dis / RT_PUMP
                net[i] -= max_dis
        
        # Batería carga (surplus)
        for i in range(NZ):
            if surplus[i]:
                max_ch = min(z_batt_gw[i] * 1000, -net[i], soc_batt_cap[i] - soc_batt[i])
                soc_batt[i] += max_ch
                net[i] += max_ch
        
        # Bombeo carga (surplus)
        for i in range(NZ):
            if net[i] < 0:
                max_ch = min(z_pump_gw[i] * 1000, -net[i], soc_pump_cap[i] - soc_pump[i])
                soc_pump[i] += max_ch
                net[i] += max_ch
        
        # Desalación (surplus, zonas costeras)
        for i in range(NZ):
            if net[i] < 0 and z_desal_mw[i] > 0 and desal_budget[i] > 0:
                desal_absorb = min(z_desal_mw[i], -net[i], desal_budget[i])
                net[i] += desal_absorb
                desal_budget[i] -= desal_absorb
                desal_used_gwh[i] += desal_absorb / 1000
        
        # CSP: cargar con surplus, descargar con deficit
        if net[csp_i] < 0:
            csp_ch = min(csp_p_mw, -net[csp_i], csp_cap_mwh - csp_soc[h])
            csp_soc[h] += csp_ch
            net[csp_i] += csp_ch
        elif net[csp_i] > 0:
            csp_dis = min(csp_p_mw, net[csp_i], csp_soc[h] * CSP_RT)
            csp_soc[h] -= csp_dis / CSP_RT
            net[csp_i] -= csp_dis
        
        # --- FASE 2: Transferencias entre zonas (greedy, corredor 4 GW) ---
        # Identificar deficit y surplus post-almacenamiento
        corridor_use = {}  # (i,j) → GW usados
        deficit_idx = [i for i in range(NZ) if net[i] > 1]  # >1 MW threshold
        surplus_idx = [i for i in range(NZ) if net[i] < -1]
        deficit_idx.sort(key=lambda i: -net[i])  # mayor deficit primero
        surplus_idx.sort(key=lambda i: net[i])    # mayor surplus primero (más negativo)
        
        # Transferencias greedy
        transfers = np.zeros(NZ)  # neto transferido (+ = importa, - = exporta)
        congestion_this_hour = set()
        
        for d_i in deficit_idx:
            if net[d_i] <= 0: continue
            need = net[d_i] / 1000  # GW
            for s_i in adj_idx[d_i]:
                if s_i not in surplus_idx: continue
                if net[s_i] >= 0: continue
                avail = -net[s_i] / 1000  # GW disponible
                # Corredor
                pair = (min(d_i, s_i), max(d_i, s_i))
                used = corridor_use.get(pair, 0.0)
                remaining = CORREDOR_GW - used
                if remaining <= 0:
                    congestion_this_hour.add(d_i)
                    congestion_this_hour.add(s_i)
                    continue
                transfer_gw = min(need, avail, remaining)
                if transfer_gw > 0:
                    corridor_use[pair] = used + transfer_gw
                    transfers[d_i] += transfer_gw * 1000  # MW
                    transfers[s_i] -= transfer_gw * 1000
                    net[d_i] -= transfer_gw * 1000
                    net[s_i] += transfer_gw * 1000
                    need -= transfer_gw
                    if need <= 0.001: break
        
        for i in congestion_this_hour:
            congestion_h[i] += 1
        
        # --- FASE 3: Imports/exports nacionales (5 GW / 4 GW DISPONIBLES CADA HORA,
        #     no un pool anual: se reparten por zona cada hora según deficit/surplus) ---
        # Imports: hasta 5 GW/hora a zonas con deficit restante, proporcional al deficit
        remaining_deficit = [(i, net[i]) for i in range(NZ) if net[i] > 1]
        total_deficit = sum(d for _, d in remaining_deficit)
        import_cap_mw = IMPORT_GW * 1000  # 5000 MW disponibles ESTA hora
        if total_deficit > 0:
            for i, d in remaining_deficit:
                share = d / total_deficit
                imp = min(d, import_cap_mw * share)
                net[i] -= imp
                import_gwh[i] += imp / 1000
                import_used += imp  # seguimiento anual (solo informativo)
        
        # Exports: hasta 4 GW/hora desde zonas con surplus, proporcional al surplus
        remaining_surplus = [(i, -net[i]) for i in range(NZ) if net[i] < -1]
        total_surplus = sum(s for _, s in remaining_surplus)
        export_cap_mw = EXPORT_GW * 1000  # 4000 MW disponibles ESTA hora
        if total_surplus > 0:
            for i, s in remaining_surplus:
                share = s / total_surplus
                exp = min(s, export_cap_mw * share)
                net[i] += exp
                export_gwh[i] += exp / 1000
                export_used += exp
        
        # --- FASE 4: Déficit no servido (LOLE/EENS) y vertido ---
        for i in range(NZ):
            if net[i] > 0:
                ns_hours[i] += 1
                ns_gwh[i] += net[i] / 1000  # MWh → GWh
            elif net[i] < 0:
                curtail_gwh[i] += -net[i] / 1000
    
    # Cierre de SOC
    dsoc_batt = (soc_batt_init - soc_batt).sum() / 1000  # GWh
    dsoc_pump = (soc_pump_init - soc_pump).sum() / 1000
    
    return {
        'ns_hours': ns_hours.tolist(),
        'ns_gwh': ns_gwh.tolist(),
        'curtail_gwh': curtail_gwh.tolist(),
        'desal_used_gwh': desal_used_gwh.tolist(),
        'congestion_h': congestion_h.tolist(),
        'import_gwh': import_gwh.tolist(),
        'export_gwh': export_gwh.tolist(),
        'soc_cierre_batt_gwh': round(dsoc_batt, 2),
        'soc_cierre_pump_gwh': round(dsoc_pump, 2),
    }

# ============================================================
# EJECUCIÓN: SOC closure + 5 años
# ============================================================
print("\nSimulando modelo zonal 2021-2025…")

results_all = {}
SOC_TOL = 500  # MWh tolerancia de cierre
for year in range(2021, 2026):
    wind_zone, solar_zone, n = build_zone_profiles(year)
    print(f"\n  Año {year} ({n} h)…", end=' ', flush=True)
    
    # SOC closure: iterar soc0 hasta cierre
    soc0_b, soc0_p = 0.5, 0.5
    for it in range(10):
        r = simulate_year(year, wind_zone, solar_zone, n, soc0_b, soc0_p)
        dsoc_b = abs(r['soc_cierre_batt_gwh']) * 1000
        dsoc_p = abs(r['soc_cierre_pump_gwh']) * 1000
        if dsoc_b < SOC_TOL and dsoc_p < SOC_TOL:
            break
        # Ajustar: si se gastó más de lo que se cargó, subir soc0
        # (signo: dsoc_batt > 0 → se descargó red → subir soc0)
        if r['soc_cierre_batt_gwh'] > 0:
            soc0_b = min(0.95, soc0_b + r['soc_cierre_batt_gwh'] / (z_batt_gwh.sum() * 1000))
        else:
            soc0_b = max(0.05, soc0_b + r['soc_cierre_batt_gwh'] / (z_batt_gwh.sum() * 1000))
        if r['soc_cierre_pump_gwh'] > 0:
            soc0_p = min(0.95, soc0_p + r['soc_cierre_pump_gwh'] / (z_pump_gwh.sum() * 1000))
        else:
            soc0_p = max(0.05, soc0_p + r['soc_cierre_pump_gwh'] / (z_pump_gwh.sum() * 1000))
    
    results_all[str(year)] = r
    worst_lole = max(r['ns_hours'])
    worst_zone = ZONA_LIST[r['ns_hours'].index(worst_lole)]
    print(f"SOC it={it+1}, peor LOLE: {worst_lole} h ({worst_zone}), "
          f"EENS total: {sum(r['ns_gwh']):.1f} GWh, SOC cierre: b={r['soc_cierre_batt_gwh']:.0f} p={r['soc_cierre_pump_gwh']:.0f} MWh")

# ============================================================
# RESUMEN
# ============================================================
print(f"\n=== RESUMEN ZONAL (peor año por zona) ===")
print(f"{'Zona':<22} {'LOLE h':>8} {'EENS GWh':>10} {'Cong h':>8} {'Aut h':>8} {'Pico GW':>8}")
print("-"*72)

zonas_out = {}
for z in ZONA_LIST:
    i = Z_IDX[z]
    loles = [results_all[str(y)]['ns_hours'][i] for y in range(2021, 2026)]
    eenss = [results_all[str(y)]['ns_gwh'][i] for y in range(2021, 2026)]
    congs = [results_all[str(y)]['congestion_h'][i] for y in range(2021, 2026)]
    worst_lole = max(loles)
    worst_eens = max(eenss)
    worst_cong = max(congs)
    pico = z_pico_mw[i] / 1000  # GW
    almac_gwh = z_pump_gwh[i] + z_batt_gwh[i]
    aut = round(almac_gwh * 1000 / z_pico_mw[i], 1) if z_pico_mw[i] > 0 else 0
    
    zonas_out[z] = {
        'worst_lole_h': worst_lole,
        'worst_eens_gwh': round(worst_eens, 2),
        'worst_congestion_h': worst_cong,
        'autonomia_h': aut,
        'demanda_pico_gw': round(pico, 2),
        'bombeo_gwh': round(z_pump_gwh[i], 0),
        'batt_gwh': round(z_batt_gwh[i], 0),
        'viento_gw_2050': round(z_wind_2050[i], 1),
        'solar_gw_2050': round(z_solar_2050[i], 1),
    }
    print(f"{z:<22} {worst_lole:>8} {worst_eens:>10.2f} {worst_cong:>8} {aut:>8.1f} {pico:>8.2f}")

# Total nacional
total_lole = max(sum(results_all[str(y)]['ns_hours']) for y in range(2021, 2026))
total_eens = max(sum(results_all[str(y)]['ns_gwh']) for y in range(2021, 2026))
print(f"\nTotal nacional (peor año): {total_lole} h LOLE suma zonas, {total_eens:.1f} GWh EENS suma zonas")
print(f"(Nota: LOLE zonal ≠ LOLE nacional. La suma de horas por zona no es el LOLE nacional;")
print(f" el LOLE nacional es 0 h (sim_v4). El zonal muestra congestión y déficit por zona.)")

# ============================================================
# SALIDA JSON
# ============================================================
output = {
    'metadata': {
        'modelo': 'zonal simplificado (11 zonas, dispatch horario + transferencias greedy)',
        'alloc_mode': ALLOC_MODE,
        'zonas': NZ,
        'años': '2021-2025',
        'correlores_gw': CORREDOR_GW,
        'soc_tol_mwh': SOC_TOL,
        'supuestos': [
            'Demanda por zona: perfil nacional × share población (MODELO, sin dato zonal de shape)',
            'Perfiles v/s: ERA5 provincial × capacidad instalada, calibración K_W/K_S/SC_W/SC_S (sim_v2)',
            'Canarias: perfiles v/s Almería (MODELO-proxy, sin ERA5 islas)',
            'CSP 5 GW/50 GWh: asignado a Sureste (Med)',
            'DR 6 GW: repartido proporcional a demanda por zona',
            'Hidro: presupuesto REE variable × frac capacidad hidro zona, plano por hora (MODELO)',
            'Transferencias: 4 GW por corredor (MODELO, backbone 400 kV)',
            'Desalación 10 GW/14 TWh: zonas costeras proporcional a población',
            'Imports 5 GW / exports 4 GW: recurso nacional tras transferencias zonales',
            'Capacidad 2050: proporcional a capacidad actual por zona (revealed preference)',
        ],
        'limitaciones': [
            'Sin dato de shape horario de demanda por zona (se usa el nacional)',
            'Sin ERA5 para Canarias (proxy Almería)',
            'Corredores de 4 GW son supuestos (no dados de red real por corredor)',
            'Hidro plano por hora (sin estacionalidad por zona)',
            'LOLE zonal no es comparable con LOLE nacional (suma de horas por zona ≠ horas nacional)',
        ],
    },
    'zonas': zonas_out,
    'por_año': {str(y): {
        'ns_hours': dict(zip(ZONA_LIST, results_all[str(y)]['ns_hours'])),
        'ns_gwh': {z: round(results_all[str(y)]['ns_gwh'][Z_IDX[z]], 2) for z in ZONA_LIST},
        'curtail_gwh': {z: round(results_all[str(y)]['curtail_gwh'][Z_IDX[z]], 2) for z in ZONA_LIST},
        'congestion_h': dict(zip(ZONA_LIST, results_all[str(y)]['congestion_h'])),
    } for y in range(2021, 2026)},
    'adjacencia': ADJACENCIA,
    'correlores_gw': CORREDOR_GW,
}

outfile = f'{OUT}/zonal_results_{ALLOC_MODE}.json'
with open(outfile, 'w') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\nGuardado: {outfile}  ({time.time()-t0:.1f}s)")