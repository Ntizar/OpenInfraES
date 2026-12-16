#!/usr/bin/env python3
"""nodos_2050.py v2 — Nodos clave del almacén distribuido (capas OpenInfraES).

Cruza capas reales del repo:
  DEMANDA   población municipal INE (store/municipio.geojson, 8126)
  RECURSO   MW eólico/FV por municipio (top_municipios.json, RAIPEE/ELECTRA; suma = 31,3 GW viento / 27,2 GW FV ✓)
  RED       vértices de líneas 220/400 kV (simplificado/lineas_hv.geojson, Overpass)
  GEOLOGÍA  cimas IGN (cota_m), embalses (agua-embalsada, MITECO), brownfield plan 2035 (emplazamientos.json)
  COSTA     centroides de puertos (312) + desaladoras (28)
  EXCLUSIÓN Red Natura 2000 (red_natura.geojson, punto-en-polígono)

Criterio de reparto (prioridad explícita, § del informe):
  BOMBEO  → 1º geología: desnivel (marino: costa<20 km + alt≥250 m; cerrado: alt≥400 m
            + embalse>5 hm³ o brownfield documentado). 2º recurso eólico/FV cercano.
            3º red HV. 4º demanda. Brownfields del plan 2035 = ancla MEDIDA (×1,5 score).
            Se pierde: el bombeo va donde hay salto, no donde se consume → exige
            refuerzo de red entre nodos (coste, § comparativa).
  BATERÍAS → 1º demanda (población ≥150 k). 2º recurso de la ZONA (bono, no filtro:
            el recurso municipal <20 MW excluía Madrid/Barcelona/Valencia, donde la
            planta está en municipios del área metropolitana). 3º red HV.
            Se pierde: en zonas densas, suelo caro y congestión de red.
  COBERTURA: toda zona (11) recibe ≥1 nodo (fallback: municipio más poblado como batería).
  DESALACIÓN: donde ya hay planta (costa), carga flexible que absorbe excedente, NO eje.

Asignación: bombeo marino 35 % (875 GWh) + cerrado 65 % (1.625 GWh) = 2.500 GWh;
baterías 600 GWh. Potencia: bombeo GWh/15 h, baterías GWh/5 h (candidata A).

Salida: nodos_2050.json — nodos (coords, GWh, GW, autonomía, MEDIDO/MODELO), zonas.
"""
import json, os, math, time, glob, re
from collections import defaultdict

REPO = '/home/nan/Projects/OpenInfraES'
OUT = '/home/nan/.hermes/cache/scratch/plan2035'
PUMP_TOTAL, BATT_TOTAL, MARINO_FRAC = 2500.0, 600.0, 0.35
KW_HAB_PICO = 2.0  # demanda pico 2050 per cápita (MODELO declarado: 480 TWh/8760 h/LC≈0,55)

# ---------------- utilidades ----------------
def hav(lon1, lat1, lon2, lat2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2-lat1); dl = math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return R*2*math.asin(math.sqrt(min(1, a)))

def centroid(geom):
    if not geom: return None
    if geom['type'] == 'Polygon': c = geom['coordinates'][0]
    elif geom['type'] == 'MultiPolygon': c = max(geom['coordinates'], key=lambda r: len(r[0]))[0]
    elif geom['type'] == 'Point': return tuple(geom['coordinates'])
    else: return None
    if len(c) < 3: return None
    return (sum(x[0] for x in c)/len(c), sum(x[1] for x in c)/len(c))

def pip(lon, lat, geom):
    if not geom: return False
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    for poly in polys:
        ring = poly[0]; inside = False; j = len(ring)-1
        for i in range(len(ring)):
            xi, yi = ring[i]; xj, yj = ring[j]
            if ((yi > lat) != (yj > lat)) and (lon < (xj-xi)*(lat-yi)/(yj-yi+1e-12)+xi):
                inside = not inside
            j = i
        if inside: return True
    return False

class Grid:
    def __init__(self, cell=0.25): self.cell = cell; self.d = defaultdict(list)
    def add(self, lon, lat, obj): self.d[(int(lon//self.cell), int(lat//self.cell))].append((lon, lat, obj))
    def nearest(self, lon, lat, r_km):
        """Distancia mínima a un punto dentro de r_km."""
        rc = r_km/111.0; c = self.cell; best = None
        i0, i1 = int((lon-rc)//c), int((lon+rc)//c)
        j0, j1 = int((lat-rc)//c), int((lat+rc)//c)
        for i in range(i0, i1+1):
            for j in range(j0, j1+1):
                for (plon, plat, obj) in self.d.get((i, j), ()):
                    dd = hav(lon, lat, plon, plat)
                    if dd < r_km and (best is None or dd < best): best = dd
        return best
    def maxval(self, lon, lat, r_km, fn):
        rc = r_km/111.0; c = self.cell; best = None
        i0, i1 = int((lon-rc)//c), int((lon+rc)//c)
        j0, j1 = int((lat-rc)//c), int((lat+rc)//c)
        for i in range(i0, i1+1):
            for j in range(j0, j1+1):
                for (plon, plat, obj) in self.d.get((i, j), ()):
                    if hav(lon, lat, plon, plat) < r_km:
                        v = fn(obj)
                        if v is not None and (best is None or v > best): best = v
        return best

# ---------------- carga de capas ----------------
print("Cargando capas…"); t0 = time.time()

with open(f'{REPO}/datos/store/municipio.geojson') as f: muni_data = json.load(f)
muni = {}
for ft in muni_data['features']:
    p = ft['properties']; inec = str(p.get('cod_ine_municipio','')).zfill(5)
    c = centroid(ft.get('geometry')); pop = float(p.get('ine.poblacion', 0) or 0)
    if c and pop > 0 and inec:
        muni[inec] = {'nombre': p.get('nombre',''), 'pop': pop, 'lon': c[0], 'lat': c[1], 'prov': inec[:2]}

cimas_grid = Grid(0.25); n_cimas = 0
for fp in glob.glob(f'{REPO}/datos/cimas-ign/*.geojson'):
    with open(fp) as f: cd = json.load(f)
    for ft in cd['features']:
        g = ft.get('geometry')
        if g and g['type'] == 'Point':
            cimas_grid.add(g['coordinates'][0], g['coordinates'][1], ft['properties'].get('cota_m', 0) or 0)
            n_cimas += 1

costa_grid = Grid(0.5); n_puertos = 0
with open(f'{REPO}/datos/hermes/terminales-portuarias.geojson') as f: pd = json.load(f)
for ft in pd['features']:
    c = centroid(ft.get('geometry'))
    if c: costa_grid.add(c[0], c[1], 'puerto'); n_puertos += 1
n_desal = 0
with open(f'{REPO}/datos/oficial/desaladoras.geojson') as f: dd = json.load(f)
for ft in dd['features']:
    g = ft.get('geometry')
    if g and g['type'] == 'Point':
        costa_grid.add(g['coordinates'][0], g['coordinates'][1], 'desal'); n_desal += 1

hv_grid = Grid(0.5); n_hv = 0
with open(f'{REPO}/datos/simplificado/lineas_hv.geojson') as f: hd = json.load(f)
for ft in hd['features']:
    v = ft['properties'].get('voltage', 0) or 0; g = ft.get('geometry')
    if v >= 220000 and g and g['type'] == 'LineString':
        for (x, y) in g['coordinates'][::4]: hv_grid.add(x, y, v); n_hv += 1

emb_grid = Grid(0.5); n_emb = 0
with open(f'{REPO}/datos/simplificado/agua-embalsada.geojson') as f: ed = json.load(f)
for ft in ed['features']:
    g = ft.get('geometry')
    if g and g['type'] == 'Point':
        emb_grid.add(g['coordinates'][0], g['coordinates'][1], ft['properties'].get('capacidad_hm3', 0) or 0); n_emb += 1

with open(f'{REPO}/datos/red_natura.geojson') as f: nd = json.load(f)
natura = []
for ft in nd['features']:
    g = ft.get('geometry')
    if not g: continue
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    xs = [pt[0] for poly in polys for ring in poly for pt in ring]
    ys = [pt[1] for poly in polys for ring in poly for pt in ring]
    natura.append((g, min(xs), max(xs), min(ys), max(ys), ft['properties'].get('nombre','')))

with open(f'{OUT}/emplazamientos.json') as f: empl = json.load(f)
brownfield = [b for b in empl.get('candidatos_brownfield', [])
              if b.get('lat') and b.get('lon') and b.get('dhv_km', 999) < 100]

with open(f'{OUT}/top_municipios.json') as f: tm = json.load(f)
def basename(k): return re.sub(r'\s*\([^)]*\)\s*$', '', k).strip()
recurso = defaultdict(lambda: [0.0, 0.0])
for k, v in tm.get('wind', {}).items(): recurso[basename(k)][0] += v
for k, v in tm.get('solar', {}).items(): recurso[basename(k)][1] += v

print(f"  muni {len(muni)} | cimas {n_cimas} | costa {n_puertos}+{n_desal} | hv {n_hv} | emb {n_emb} | natura {len(natura)} | bf {len(brownfield)}  [{time.time()-t0:.1f}s]")

# ---------------- zonas y capacidad renovable ----------------
PROV_CODE = {'01':'Araba/Álava','02':'Albacete','03':'Alicante','04':'Almería','05':'Ávila','06':'Badajoz',
    '07':'Illes Balears','08':'Barcelona','09':'Burgos','10':'Cáceres','11':'Cádiz','12':'Castellón',
    '13':'Ciudad Real','14':'Córdoba','15':'A Coruña','16':'Cuenca','17':'Girona','18':'Granada',
    '19':'Guadalajara','20':'Gipuzkoa','21':'Huelva','22':'Huesca','23':'Jaén','24':'León',
    '25':'Lleida','26':'La Rioja','27':'Lugo','28':'Madrid','29':'Málaga','30':'Murcia','31':'Navarra',
    '32':'Ourense','33':'Asturias','34':'Palencia','35':'Las Palmas','36':'Pontevedra','37':'Salamanca',
    '38':'Santa Cruz de Tenerife','39':'Cantabria','40':'Segovia','41':'Sevilla','42':'Soria',
    '43':'Tarragona','44':'Teruel','45':'Toledo','46':'Valencia','47':'Valladolid','48':'Bizkaia',
    '49':'Zamora','50':'Zaragoza','51':'Ceuta','52':'Melilla'}
ZONAS = {'Nordeste atlántico': ['15','27','32','36','33','39'],
    'País Vasco–Navarra': ['01','20','48','31'], 'Aragón': ['50','44','22','26'],
    'Castilla y León': ['09','24','34','37','40','47','49','42','05'],
    'Madrid–Mancha': ['28','45','19','13','02','16'], 'Extremadura': ['06','10'],
    'Sur (Atlántico)': ['41','21','11','14'], 'Sureste (Med)': ['18','04','23','29'],
    'Levante–Balears': ['46','03','12','30','07'], 'Cataluña': ['08','17','43','25'],
    'Canarias': ['35','38']}
code2zona = {c: z for z, cs in ZONAS.items() for c in cs}
name2code = {v: k for k, v in PROV_CODE.items()}

with open(f'{OUT}/plantas_por_provincia.json') as f: pp = json.load(f)
z_wind_gw = defaultdict(float); z_solar_gw = defaultdict(float); z_pop = defaultdict(float); z_hidro_gw = defaultdict(float)
for inec, m in muni.items():
    z = code2zona.get(m['prov'])
    if z: z_pop[z] += m['pop']
for prov, tec in pp.items():
    code = name2code.get(prov); z = code2zona.get(code) if code else None
    if not z: continue
    for tk, key in [('wind','w'),('solar_pv','s'),('hydro','h')]:
        v = tec.get(tk, {}); mw = v.get('mw', 0) if isinstance(v, dict) else 0
        if key=='w': z_wind_gw[z] += mw
        elif key=='s': z_solar_gw[z] += mw
        else: z_hidro_gw[z] += mw
z_rec_gw = {z: (z_wind_gw[z]+z_solar_gw[z])/1000 for z in ZONAS}

# ---------------- métricas por municipio ----------------
print("Métricas por municipio…")
cands = []
for inec, m in muni.items():
    lon, lat, pop, nombre = m['lon'], m['lat'], m['pop'], m['nombre']
    w_mw, s_mw = recurso.get(nombre, [0, 0])
    alt_r = cimas_grid.maxval(lon, lat, 20, lambda c: c)
    d_coast = costa_grid.nearest(lon, lat, 25)
    d_hv = hv_grid.nearest(lon, lat, 30)
    emb_cap = emb_grid.maxval(lon, lat, 25, lambda c: c)
    bf_best = None
    for b in brownfield:
        db = hav(lon, lat, b['lon'], b['lat'])
        if db < 25 and (bf_best is None or db < bf_best[1]): bf_best = (b, db)
    cands.append({'inec': inec, 'nombre': nombre, 'prov': m['prov'],
                  'zona': code2zona.get(m['prov'], '?'), 'pop': pop, 'lon': lon, 'lat': lat,
                  'wind_mw': w_mw, 'solar_mw': s_mw, 'alt_m': alt_r or 0,
                  'd_coast': round(d_coast,1) if d_coast else 999, 'd_hv': round(d_hv,1) if d_hv else 999,
                  'emb_cap_hm3': emb_cap or 0,
                  'bf': bf_best[0]['nombre'] if bf_best else None,
                  'bf_dist': round(bf_best[1],1) if bf_best else None,
                  'bf_salto': bf_best[0].get('salto_m', 0) if bf_best else 0})

# Natura
n_excl = 0
for c in cands:
    for (geom, x0, x1, y0, y1, nom) in natura:
        if x0 <= c['lon'] <= x1 and y0 <= c['lat'] <= y1 and pip(c['lon'], c['lat'], geom):
            c['natura'] = nom; n_excl += 1; break
    else: c['natura'] = None
cands_ok = [c for c in cands if c['natura'] is None]
print(f"  evaluados {len(cands)} | excluidos Natura {n_excl} | válidos {len(cands_ok)}")

# ---------------- selección de nodos ----------------
def dedup(lst, km=40):
    out = []
    for c in lst:
        if all(hav(c['lon'], c['lat'], o['lon'], o['lat']) > km for o in out): out.append(c)
    return out

# MARINO: costa<20 km + alt≥250. Score = alt/600 × (1−d_coast/20) × (1+rec_mun/500)
marino = []
for c in cands_ok:
    if c['d_coast'] < 20 and c['alt_m'] >= 250:
        rec_bonus = 1 + min(1.0, (c['wind_mw']+c['solar_mw'])/500)
        c['tipo'] = 'marino'; c['score'] = round((c['alt_m']/600)*(1-c['d_coast']/20)*rec_bonus, 3)
        c['medido'] = 'MODELO (candidatura por capas; estudio geológico pendiente)'
        marino.append(c)
# cuota por zona: máx 2 marinos por zona, orden por score
marino_by_z = defaultdict(list)
for c in sorted(marino, key=lambda x: -x['score']): marino_by_z[c['zona']].append(c)
marino_final = []
for z, lst in marino_by_z.items():
    marino_final += dedup(lst[:2])
marino_final = dedup(marino_final)[:8]

# CERRADO: brownfields documentados (ancla MEDIDA) + candidatos por altitud
bf_cands = []
seen_muni = set()
for b in sorted(brownfield, key=lambda x: -x.get('salto_m', 0)):
    best = min(cands_ok, key=lambda c: hav(c['lon'], c['lat'], b['lon'], b['lat']))
    d = hav(best['lon'], best['lat'], b['lon'], b['lat'])
    if d < 25 and best['inec'] not in seen_muni:
        seen_muni.add(best['inec'])
        c = dict(best); c['tipo'] = 'cerrado'; c['bf'] = b['nombre']; c['bf_dist'] = round(d,1)
        c['bf_salto'] = b.get('salto_m', 0); c['score'] = round(1.5 + c['bf_salto']/800, 3)
        c['medido'] = f"MEDIDO brownfield {b['nombre']} (salto {c['bf_salto']:.0f} m, plan 2035)"
        bf_cands.append(c)
alt_cands = []
for c in cands_ok:
    if c['inec'] in seen_muni: continue
    if c['d_coast'] >= 20 or c['alt_m'] < 400: continue
    if c['alt_m'] >= 600 or c['emb_cap_hm3'] > 5 or c['bf']:
        score = c['alt_m']/800
        score *= (1 + min(1.0, c['emb_cap_hm3']/50))
        if c['bf']: score *= 1.3
        if c['d_hv'] < 60: score *= (1 - c['d_hv']/120)
        c = dict(c); c['tipo'] = 'cerrado'; c['score'] = round(score, 3)
        c['medido'] = 'MODELO (candidatura por capas; estudio geológico pendiente)'
        alt_cands.append(c)
# Dos niveles: brownfields documentados (MEDIDO, ancla del plan) y candidatos
# por altitud+embalse (MODELO, complemento pendiente de estudio geológico).
# Reparto: 65 % del cerrado a brownfields (salto documentado), 35 % a candidatos.
bf_pool = dedup(bf_cands)[:8]
alt_pool = dedup(sorted(alt_cands, key=lambda x: -x['score']))
alt_by_z = defaultdict(list)
for c in alt_pool: alt_by_z[c['zona']].append(c)
alt_sel = []
for z, lst in alt_by_z.items(): alt_sel += dedup(lst[:2])
alt_pool = dedup(alt_sel)[:6]
# sin duplicar masa: fuera candidatos a <40 km de un brownfield ancla
alt_pool = [c for c in alt_pool if all(hav(c['lon'], c['lat'], b['lon'], b['lat']) > 40 for b in bf_pool)]
cerrado_final = bf_pool + alt_pool

# BATERÍAS: pop≥150k; score = pop/1M × (1+min(0.5, rec_zona/10 GW)) × grid
batt = []
pump_munis = {c['inec'] for c in marino_final + cerrado_final}
for c in cands_ok:
    if c['pop'] < 150000 or c['inec'] in pump_munis: continue
    grid_f = 1.0 if c['d_hv'] < 30 else 0.3
    rec_bonus = 1 + min(0.5, z_rec_gw.get(c['zona'], 0)/10)
    c = dict(c); c['tipo'] = 'bateria'
    c['score'] = round((c['pop']/1_000_000) * rec_bonus * grid_f, 3)
    c['medido'] = 'MEDIDO demanda (INE) + MODELO asignación'
    batt.append(c)
batt.sort(key=lambda x: -x['score'])
batt_final = dedup(batt)[:10]

# COBERTURA: toda zona con ≥1 nodo; fallback = municipio más poblado de la zona
covered = {c['zona'] for c in marino_final + cerrado_final + batt_final}
for z in ZONAS:
    if z not in covered:
        best = max((c for c in cands_ok if c['zona'] == z), key=lambda c: c['pop'], default=None)
        if best:
            c = dict(best); c['tipo'] = 'bateria'
            c['score'] = round(best['pop']/1_000_000, 3)
            c['medido'] = 'MEDIDO demanda (INE) + MODELO asignación (fallback cobertura)'
            batt_final.append(c); covered.add(z)
            print(f"  fallback {z}: {best['nombre']}")

# ---------------- asignación GWh ----------------
def asignar(nodos, total, paso=5.0):
    if not nodos: return
    s = sum(c['score'] for c in nodos)
    gs = [round(total*c['score']/s/paso)*paso for c in nodos]
    resid = total - sum(gs)
    if abs(resid) > 0.01: gs[0] += resid
    for c, g in zip(nodos, gs):
        c['gwh'] = round(g, 1)
        c['gw'] = round(g/15, 2) if c['tipo'] != 'bateria' else round(g/5, 2)

asignar(marino_final, PUMP_TOTAL*MARINO_FRAC)
# Cerrado en dos niveles: 65 % brownfields documentados (MEDIDO) / 35 % candidatos (MODELO)
asignar(bf_pool, PUMP_TOTAL*(1-MARINO_FRAC)*0.65)
asignar(alt_pool, PUMP_TOTAL*(1-MARINO_FRAC)*0.35)
asignar(batt_final, BATT_TOTAL)

# ---------------- autonomía ----------------
z_pico_mw = {z: z_pop[z]*KW_HAB_PICO/1000 for z in ZONAS}
z_pump_gwh = defaultdict(float); z_batt_gwh = defaultdict(float)
for c in marino_final + cerrado_final + batt_final:
    if c['tipo'] == 'bateria': z_batt_gwh[c['zona']] += c['gwh']
    else: z_pump_gwh[c['zona']] += c['gwh']
    c['autonomia_h_solo'] = round(c['gwh']*1000/z_pico_mw[c['zona']], 1) if z_pico_mw.get(c['zona'],0) > 0 else 0

zonas_out = {}
for z in ZONAS:
    pico = z_pico_mw[z]; almac = z_pump_gwh[z] + z_batt_gwh[z]
    zonas_out[z] = {'poblacion': int(z_pop[z]), 'demanda_pico_mw_2050': round(pico, 0),
        'viento_gw_hoy': round(z_wind_gw[z]/1000, 2), 'solar_gw_hoy': round(z_solar_gw[z]/1000, 2),
        'hidro_gw_hoy': round(z_hidro_gw[z]/1000, 2),
        'bombeo_gwh': round(z_pump_gwh[z], 0), 'batt_gwh': round(z_batt_gwh[z], 0),
        'autonomia_h_almacen': round(almac*1000/pico, 1) if pico > 0 else 0}

# ---------------- salida ----------------
nodos_all = sorted(marino_final + cerrado_final + batt_final, key=lambda c: (c['tipo'], -c['score']))
tot_pump = sum(c['gwh'] for c in nodos_all if c['tipo'] != 'bateria')
tot_batt = sum(c['gwh'] for c in nodos_all if c['tipo'] == 'bateria')

result = {'metadata': {'fecha': '2026-12-07', 'version': 'v2',
    'metodo': 'capas OpenInfraES: INE población, RAIPEE/electra recurso, Overpass red HV 220/400, IGN cimas, puertos+desaladoras costa, embalses MITECO, brownfield plan 2035, Red Natura exclusión',
    'criterio_bombeo': 'geología 1º (desnivel+embalses/brownfield), recurso 2º, red 3º, demanda 4º',
    'criterio_baterias': 'demanda 1º (≥150k hab), recurso de zona 2º (bono), red 3º',
    'cobertura': 'toda zona (11) con ≥1 nodo', 'kw_hab_pico': KW_HAB_PICO,
    'total_bombeo_gwh': PUMP_TOTAL, 'total_batt_gwh': BATT_TOTAL, 'marino_frac': MARINO_FRAC},
    'totales': {'bombeo_asignado_gwh': round(tot_pump,1), 'batt_asignado_gwh': round(tot_batt,1),
                'n_nodos': len(nodos_all), 'n_marino': len(marino_final),
                'n_cerrado': len(cerrado_final), 'n_bateria': len(batt_final)},
    'nodos': nodos_all, 'zonas': zonas_out}

with open(f'{OUT}/nodos_2050.json', 'w') as f: json.dump(result, f, ensure_ascii=False, indent=2)

print(f"\n=== NODOS ({len(nodos_all)}: {len(marino_final)} marino, {len(cerrado_final)} cerrado, {len(batt_final)} batería) ===")
print(f"{'Tipo':<8}{'Municipio':<26}{'Zona':<20}{'Pop':>9}{'Alt':>6}{'GWh':>6}{'GW':>7}{'Aut.h':>7}  {'MEDIDO/MODELO'}")
for c in nodos_all:
    print(f"{c['tipo']:<8}{c['nombre'][:25]:<26}{c['zona'][:19]:<20}{c['pop']:>9,.0f}{c['alt_m']:>6.0f}"
          f"{c['gwh']:>6.0f}{c['gw']:>7.1f}{c['autonomia_h_solo']:>7.1f}  {c['medido'][:40]}")
print(f"\nBombeo {tot_pump:.0f}/{PUMP_TOTAL:.0f} GWh | Baterías {tot_batt:.0f}/{BATT_TOTAL:.0f} GWh")
print(f"Zonas cubiertas: {len({c['zona'] for c in nodos_all})}/{len(ZONAS)}")
print(f"Guardado: {OUT}/nodos_2050.json [{time.time()-t0:.1f}s]")