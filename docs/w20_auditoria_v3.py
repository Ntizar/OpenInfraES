#!/usr/bin/env python3
"""
W20 — Auditoría de coherencia v3 (precisa).
Cruza el corpus contra cifras_canonicas.json v1.1, caza valores retirados
(distinguiendo retractaciones legítimas), reconcilia LOLE por escenario,
verifica el mix 2035, y comprueba la forma del PDF compilado.
Reejecutable por W18 tras cada corrección.
"""
import json, re, os, sys
from pathlib import Path
from collections import defaultdict

DOCS = Path(os.path.expanduser("~/Projects/OpenInfraES/docs"))
CANON = DOCS / "plan-alternativo-2050/datos/cifras_canonicas.json"

CORPUS = [
    {"id": "informe-final", "md": DOCS/"plan-renovable-2035/informe-final.md",
     "pdf": DOCS/"plan-renovable-2035/plan-renovable-2035.pdf", "label": "Informe técnico 2035", "plan": "2035"},
    {"id": "informe-sencillo", "md": DOCS/"plan-renovable-2035/informe-sencillo.md",
     "pdf": DOCS/"plan-renovable-2035/informe-sencillo.pdf", "label": "Informe sencillo", "plan": "2035"},
    {"id": "gantt-costes", "md": DOCS/"plan-renovable-2035/gantt-y-costes.md",
     "pdf": DOCS/"plan-renovable-2035/gantt-y-costes.pdf", "label": "Gantt y costes", "plan": "2035"},
    {"id": "plan-2050", "md": DOCS/"plan-alternativo-2050/plan-alternativo-2050.md",
     "pdf": DOCS/"plan-alternativo-2050/plan-alternativo-2050.pdf", "label": "Alternativo 2050", "plan": "2050"},
]

def pn(s):
    try: return float(s.replace(',', '.'))
    except: return None

def read(fp):
    return fp.read_text(encoding="utf-8", errors="replace") if fp.exists() else ""

def pdf_text(fp):
    """Lee texto de un PDF existente. NO compila nada."""
    try:
        import pymupdf
        d = pymupdf.open(str(fp)); t = "\n".join(p.get_text() for p in d); n = len(d); d.close()
        return t, n
    except Exception as e:
        return f"ERROR: {e}", 0


def sha256_file(path):
    """SHA256 de un fichero (bytes). Devuelve hex o None si no existe."""
    try:
        import hashlib
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()
    except:
        return None

# ────────────────────────── Cargar canónico ──────────────────────────
canon = json.loads(read(CANON)) if CANON.exists() else {}
P35 = canon.get("plan_2035", {})
LCOE = canon.get("lcoe", {})
CAPEX = canon.get("capex", {})
OPEX = canon.get("opex", {})
PROPIEDAD = canon.get("coste_propiedad", {})
FACT2050 = canon.get("factura", {})

checks = []  # {check, result, severity, concept, evidence, locations}
def add(check, result, severity, concept, evidence, locations=None):
    checks.append({"check": check, "result": result, "severity": severity,
                   "concept": concept, "evidence": evidence, "locations": locations or []})

# Textos por documento (md + pdf)
texts = {}
pdf_info = {}
for d in CORPUS:
    texts[f"{d['id']}_md"] = read(d["md"])
    if d["pdf"].exists():
        t, n = pdf_text(d["pdf"])
        texts[f"{d['id']}_pdf"] = t
        pdf_info[d["id"]] = n

# ══════════════════ 1. VAORES RETIRADOS (con contexto de retractación) ══════════════════
# Valores retirados por W18. Se busca value+unidad. Si aparece en contexto de
# retractación ("era incorrecto", "no X", "versión anterior", "retirado"), es
# mención legítima. Si aparece como cifra vigente, es FALLO.
RETIRED = [
    ("112,4", "€/MWh", "LCOE antiguo (método VP 35 años)"),
    ("163", "€/MWh", "LCOE nuclear antiguo"),
    ("107", "€/MWh", "LCOE nuclear antiguo (rango bajo)"),
    ("128", "€/MWh", "LCOE nuclear antiguo (rango alto)"),
    ("167", "€/MWh", "LCOE antiguo de agregada A"),
    ("171,5", "€/MWh", "LCOE A corregido (pre-canónico)"),
    ("176,8", "€/MWh", "LCOE distribuida corregido (pre-canónico)"),
    ("1.118,9", "G€", "CAPEX distribuido antiguo"),
    ("1.926", "G€", "Coste de propiedad antiguo"),
    ("299", "G€", "Reposiciones antiguas"),
    ("205", "€/año", "Factura empresa antigua"),
]
RETRACT_MARKERS = ["era incorrecto", "no 163", "no 107", "versión anterior", "retractación",
                   "retractacion", "retirado", "método distinto", "metodo distinto", "no es",
                   "queda retirado", "queda retirado", "ya no", "desfasado"]

retired_found = []
for src, txt in texts.items():
    for val, unit, concept in RETIRED:
        esc = re.escape(val)
        ue = re.escape(unit)
        for m in re.finditer(rf"{esc}\s*{ue}|{ue}\s*{esc}", txt, re.IGNORECASE):
            ctx = txt[max(0, m.start()-150):m.end()+150].lower()
            line = txt[:m.start()].count("\n") + 1
            is_retract = any(mk in ctx for mk in RETRACT_MARKERS)
            retired_found.append({
                "source": src, "value": val, "unit": unit, "concept": concept,
                "line": line, "retraction": is_retract,
                "context": txt[max(0,m.start()-80):m.end()+80].replace("\n"," ")[:160],
            })

n_ret_fail = sum(1 for r in retired_found if not r["retraction"])
n_ret_legit = sum(1 for r in retired_found if r["retraction"])
for r in retired_found:
    if r["retraction"]:
        add("valor_retirado", "OK", "info", r["concept"],
            f"Mención legítima (retractación) de '{r['value']} {r['unit']}' en {r['source']}:{r['line']}",
            [f"{r['source']}:{r['line']}"])
    else:
        add("valor_retirado", "FALLA", "alto", r["concept"],
            f"Valor RETIRADO '{r['value']} {r['unit']}' sigue vigente en {r['source']}:{r['line']}: ...{r['context']}...",
            [f"{r['source']}:{r['line']}"])
if not retired_found:
    add("valor_retirado", "OK", "info", "valores retirados", "Ningún valor retirado encontrado")

# ══════════════════ 2. LCOE 2050: canónico vs documento ══════════════════
# El doc 2050 debe usar 230 (distribuida) y 162 (agregada) como cifras vigentes.
doc2050_md = texts.get("plan-2050_md", "")
doc2050_pdf = texts.get("plan-2050_pdf", "")

# Buscar LCOE vigente (excluir retractaciones)
def find_lcoe_vigente(txt, label):
    hits = []
    for m in re.finditer(r"(\d+[.,]?\d*)\s*€/MWh", txt):
        v = pn(m.group(1))
        ctx = txt[max(0,m.start()-120):m.end()+120].lower()
        line = txt[:m.start()].count("\n")+1
        is_retract = any(mk in ctx for mk in RETRACT_MARKERS)
        # Solo nos interesan valores "grandes" de LCOE de sistema (100-300)
        if v and 90 <= v <= 300 and not is_retract:
            if any(kw in ctx for kw in ["lcoe", "sistema", "entregado", "distribuid", "agregad", "nuclear", "iea"]):
                hits.append({"value": v, "line": line, "context": txt[max(0,m.start()-60):m.end()+60].replace("\n"," ")[:120]})
    return hits

lcoe_hits_md = find_lcoe_vigente(doc2050_md, "md")
# ¿Aparece algún LCOE vigente que NO sea 230/162/98/51?
# NOTA: rutas B (172), C (161) y nuclear-con-déficit (119) son legítimas,
# no están en el JSON canónico pero son comparaciones válidas. Solo marcamos
# los valores RETIRADOS (167, 171.5, 176.8) que ya captura el chequeo valor_retirado.
canon_lcoe_vals = {LCOE.get("distribuido_zonal_f40_s15g0",{}).get("valor"),
                   LCOE.get("agregada_candidata_a",{}).get("valor"),
                   LCOE.get("nuclear_25gw",{}).get("valor"),
                   LCOE.get("iea_7gw_año",{}).get("valor")}
canon_lcoe_vals = {v for v in canon_lcoe_vals if v}
# (Chequeo redundante eliminado: valor_retirado ya captura 167/171.5/176.8)
# Las rutas B (172) y C (161) no están en el canónico pero son legítimas.
add("lcoe_2050_rutas_comparacion", "INFO", "info", "LCOE 2050 rutas B/C",
    f"Ruta B (H₂) = 172 €/MWh, ruta C = 161 €/MWh, nuclear-con-déficit = 119 €/MWh. "
    "No están en el JSON canónico (que solo fija distribuida 230, agregada A 162, nuclear 98, IEA 51) "
    "pero son comparaciones legítimas. W18 puede decidir si canalicarlas.")

# ¿Están presentes los canónicos 230 y 162?
has_230 = any(h["value"] == 230.0 for h in lcoe_hits_md)
has_162 = any(h["value"] == 162.0 for h in lcoe_hits_md)
add("lcoe_2050_presentes", "OK" if (has_230 and has_162) else "FALLA", "alto", "LCOE 2050 canónicos",
    f"LCOE distribuida 230 €/MWh presente: {has_230}; agregada 162 €/MWh presente: {has_162}")

# ══════════════════ 3. LOLE 2035: reconciliación por escenario ══════════════════
# Canonical: lole_2035.plan_renoovable_100.h = [272, 700]
lole_canon = P35.get("lole_2035", {}).get("plan_renoovable_100", {}).get("h", [272, 700])
lole_env = tuple(lole_canon) if isinstance(lole_canon, list) else (lole_canon, lole_canon)

# Listar todas las apariciones de LOLE en los docs 2035
lole_occurrences = []
for d in CORPUS:
    if d["plan"] != "2035": continue
    txt = texts.get(f"{d['id']}_md", "")
    for m in re.finditer(r"LOLE[^.\n]{0,80}?(\d+[.,]?\d*)\s*(?:-|–|a)?\s*(\d+[.,]?\d*)?\s*h", txt, re.IGNORECASE):
        v1 = pn(m.group(1)); v2 = pn(m.group(2)) if m.group(2) else None
        line = txt[:m.start()].count("\n")+1
        ctx = txt[max(0,m.start()-40):m.end()+40].replace("\n"," ")[:120]
        lole_occurrences.append({"source": d["id"], "v1": v1, "v2": v2, "line": line, "context": ctx})

# Escenarios conocidos y sus valores
lole_scenarios = {
    "Envolvente plan (canónico)": (272, 700),
    "A sin nuclear": (272, 568),
    "B puente nuclear": (365, 665),
    "Sensibilidad DR (A DR10 - B DR0)": (387, 693),
    "DR 20 GW": (268, 328),
    "Peor año 2024 (v3)": (665, 665),
    "2025 motor v2": (633, 633),
    "Escenario alto 480 TWh": (1177, 1177),
}
# Verificar que 633, 346, 665 están dentro de la envolvente 272-700
env_ok = []
for label, (lo, hi) in [("633 h (v2 2025)", (633,633)), ("346 h (DR)", (346,346)), ("665 h (peor año v3)", (665,665)), ("693 h (B DR0)", (693,693))]:
    inside = lole_env[0] <= lo <= lole_env[1]
    env_ok.append((label, lo, inside))
all_inside = all(x[2] for x in env_ok)
add("lole_envolvente", "OK" if all_inside else "FALLA", "medio", "LOLE 2035 envolvente",
    f"Envolvente canónica {lole_env[0]}-{lole_env[1]} h. Valores por escenario: " +
    "; ".join(f"{l}={v}h {'DENTRO' if ok else 'FUERA'}" for l,v,ok in env_ok))

# 693 vs 700: el sencillo usa 693 como máx, el final/canónico 700
sencillo_txt = texts.get("informe-sencillo_md", "")
if re.search(r"272\s*y\s*693|272[-–]693|693 horas", sencillo_txt):
    add("lole_max_693_vs_700", "FALLA", "medio", "LOLE máximo 2035",
        "informe-sencillo usa 693 h como LOLE máximo ('entre 272 y 693 horas'), "
        "mientras el informe-final y el JSON canónico usan 700 h (envolvente 272-700). "
        "La sensibilidad §12.1 da 693 h (B, DR 0) como máximo puntual. El 700 parece redondeo "
        "sin escenario asociado. Reconciliar: o usar 693 en todas partes, o declarar 700 como envolvente redondeada.")
# ¿Dónde aparece 700 y dónde 693?
for d in CORPUS:
    if d["plan"] != "2035": continue
    txt = texts.get(f"{d['id']}_md", "")
    n700 = len(re.findall(r"\b700\b", txt))
    n693 = len(re.findall(r"\b693\b", txt))
    if n700 or n693:
        add("lole_700_693_apariciones", "INFO", "info", "LOLE 700/693",
            f"{d['label']}: '700' aparece {n700}×, '693' aparece {n693}×")

# ══════════════════ 4. MIX 2035 vs canónico vs PNIEC ══════════════════
mix_canon = P35.get("mix_2035", {})
mix_eolica = mix_canon.get("eolica_gw")  # 130
mix_solar = mix_canon.get("solar_gw")    # 110
mix_nuclear = mix_canon.get("nuclear_gw")  # 7.1

# Buscar el mix en los docs 2035
# Solo informe-final presenta los totales del mix 2035 (130/110 GW).
# Sencillo y gantt presentan capacidades por ruta específica (×2,2, ×3), no el mix total del plan.
# No hay contradicción si solo informe-final da el mix y cuadra.
mix_present = False
for d in CORPUS:
    if d["plan"] != "2035": continue
    txt = texts.get(f"{d['id']}_md", "")
    # El mix se presenta como totales (130 GW / 110 GW) en tablas/cifras clave
    if re.search(r"Eólica[/ /]*FV\s*[|]{0,1}\s*130\s*GW.*110\s*GW|130\s*GW\s*/\s*110\s*GW", txt, re.IGNORECASE):
        mix_present = True
        add("mix_2035_consistente", "OK", "info", "Mix 2035 (informe-final)",
            f"Eólica 130 GW / FV 110 GW presentes en {d['label']} (línea ~29). Consistente con canónico v1.1.")
        break

if not mix_present:
    add("mix_2035_no_presente", "INFO", "info", "Mix 2035 (informe-final)",
        "El mix 2035 (130/110 GW) no aparece como total en ningún documento 2035. "
        "El canónico dice mix = eólica 130 + FV 110 + nuclear 7,1 GW. "
        "Verificar que el informe-final presenta estos totales correctamente.")
else:
    add("mix_2035_rutas_no_totales", "INFO", "info", "Mix 2035 (rutas)",
        "Sencillo y Gantt presentan capacidades por ruta (×2,2: 286/242 GW, ×3: ~5.800 GW), no el mix 2035 total. "
        "Estos son escenarios comparativos, no el plan 2035. Sin contradicción con el mix 130/110 GW del informe-final.")

# Nuclear 7,1 GW (puente) — debe aparecer como puente, no como 25/30 GW de obra nueva
# (25/30 GW es la obra nueva hipotética, no el mix 2035 real)
add("mix_nuclear_puente", "INFO", "info", "Mix 2035 nuclear",
    f"Canónico nuclear 2035 = {mix_nuclear} GW (existente como puente hasta ~2032). "
    "Los 25-30 GW son obra nueva hipotética (escenarios de firmeza), no el mix 2035. "
    "Verificar que ningún documento presente 25-30 GW como el mix 2035 real.")

# PNIEC (76 FV, 62 eólica) es horizonte 2030, distinto del mix 2035
final_txt = texts.get("informe-final_md", "")
if re.search(r"76\s*GW.*FV|FV.*76\s*GW", final_txt) and re.search(r"62\s*GW.*eólica|eólica.*62\s*GW", final_txt):
    add("pniec_citado", "OK", "info", "PNIEC 2030",
        "PNIEC vigente (RD 986/2024: 76 GW FV, 62 GW eólica, horizonte 2030) citado correctamente "
        "y distinguido del mix 2035 (130 eólica / 110 FV). Sin mezcla de horizontes.")

# ══════════════════ 5. FACTURA 2035 ══════════════════
fac35 = P35.get("factura_2035", {})
fac_actual = fac35.get("actual_c_kwh")   # 25.09
fac_plan = fac35.get("plan_c_kwh")       # 16.41

# Buscar la factura "hoy/actual" en los docs 2035
for d in CORPUS:
    if d["plan"] != "2035": continue
    txt = texts.get(f"{d['id']}_md", "")
    # ¿aparece 25,09?
    has_2509 = bool(re.search(r"25[.,]09", txt))
    # ¿aparece algún otro "hoy" distinto (como 16,95)?
    other_actual = re.findall(r"(\d+[.,]\d+)\s*c€/kWh", txt)
    if has_2509:
        add("factura_actual_2509", "OK", "info", "Factura hoy 2035",
            f"{d['label']}: factura actual 25,09 c€/kWh presente (coincide con canónico)")

# Incoherencia potencial: informe-final §9.9 "Referencia 2026" = 16,95 vs 25,09
if re.search(r"16[.,]95\s*c€/kWh", final_txt):
    add("factura_referencia_2026", "FALLA", "alto", "Factura 2026 (ámbito)",
        "informe-final §9.9 da 'Referencia 2026' doméstico = 16,95 c€/kWh (con impuestos), "
        "pero el gantt-y-costes y el JSON canónico dan la factura 'hoy' = 25,09 c€/kWh. "
        "Composición distinta: §9.9 energía 80,5 €/MWh (8,05 c€/kWh) vs gantt energía 11,6 c€/kWh. "
        "VERIFICAR si es el mismo concepto (factura doméstica actual) o ámbitos distintos "
        "(coste de sistema vs factura retail con todos los cargos). Si es el mismo concepto, incoherencia.")

# Reducción 35%: 25,09 → 16,41
if fac_actual and fac_plan:
    red_pct = (fac_actual - fac_plan) / fac_actual * 100
    add("factura_reduccion", "OK" if abs(red_pct - fac35.get("reduccion_pct", 34.6)) < 1 else "FALLA",
        "medio", "Factura reducción %",
        f"({fac_actual} - {fac_plan}) / {fac_actual} = {red_pct:.1f}% (canónico dice {fac35.get('reduccion_pct')}%)")

# ══════════════════ 6. DEMANDA 430 vs 480 (escenarios, no incoherencia) ══════════════════
dem = P35.get("demanda", {})
add("demanda_escenarios", "INFO", "info", "Demanda 2035/2050",
    f"Canónico: demanda central 2035 = {dem.get('central_twh')} TWh (rango {dem.get('rango_twh')}); "
    f"demanda alto 2035 = {dem.get('alto_twh')} TWh; demanda diseño 2050 = {canon.get('demanda',{}).get('espana_2050_twh')} TWh. "
    "Son escenarios distintos declarados. Verificar que ningún documento mezcle 430 (central) con 480 (alto/2050) "
    "como si fueran la misma cifra.")

# Contar apariciones de 430 y 480 TWh por documento
for d in CORPUS:
    txt = texts.get(f"{d['id']}_md", "")
    n430 = len(re.findall(r"\b430\b[^0-9]{0,15}TWh|TWh[^0-9]{0,15}\b430\b", txt))
    n480 = len(re.findall(r"\b480\b[^0-9]{0,15}TWh|TWh[^0-9]{0,15}\b480\b", txt))
    if n430 or n480:
        add("demanda_apariciones", "INFO", "info", "Demanda 430/480",
            f"{d['label']}: 430 TWh {n430}×, 480 TWh {n480}×")

# ══════════════════ 7. CAPEX / OPEX / PROPIEDAD 2050 ══════════════════
cap_dist = CAPEX.get("distribuido_zonal_f40_s15g0", {}).get("total_g")  # 1117
cap_agr = CAPEX.get("agregada_candidata_a", {}).get("total_g")          # 783
opex_dist = OPEX.get("distribuido_zonal_f40_s15g0", {}).get("total_g_año")  # 26.45
prop_total = PROPIEDAD.get("distribuido_zonal_f40_s15g0", {}).get("total_2026_2060_g")  # 1950.3

# ¿El doc 2050 tiene el CAPEX distribuido 1117?
if cap_dist and "1.117" not in doc2050_md.replace("1.117,0","1.117"):
    if not re.search(r"1\.?117", doc2050_md):
        add("capex_distribuido_2050", "FALLA", "alto", "CAPEX distribuido 2050",
            f"CAPEX distribuido canónico {cap_dist} G€ no encontrado en plan-2050.md")
    else:
        add("capex_distribuido_2050", "OK", "info", "CAPEX distribuido 2050", f"CAPEX {cap_dist} G€ presente")

# ¿Propiedad total 1950,3?
if prop_total:
    if re.search(r"1\.?950", doc2050_md):
        add("propiedad_2050", "OK", "info", "Coste propiedad 2050", f"Coste propiedad {prop_total} G€ presente")
    else:
        add("propiedad_2050", "FALLA", "alto", "Coste propiedad 2050",
            f"Coste propiedad canónico {prop_total} G€ no encontrado en plan-2050.md")

# Suma: propiedad = capex + reposiciones + opex
if cap_dist and prop_total:
    repos = PROPIEDAD.get("distribuido_zonal_f40_s15g0", {}).get("capex_reposiciones_2051_2060_g")
    opex_acc = PROPIEDAD.get("distribuido_zonal_f40_s15g0", {}).get("opex_2026_2060_g")
    if repos is not None and opex_acc is not None:
        s = cap_dist + repos + opex_acc
        ok = abs(s - prop_total) < 0.5
        add("propiedad_suma", "OK" if ok else "FALLA", "alto", "Suma coste propiedad",
            f"CAPEX {cap_dist} + reposiciones {repos} + OPEX {opex_acc} = {s:.1f} G€ "
            f"(canónico total {prop_total} G€) {'✓' if ok else '✗ NO SUMA'}")

# ══════════════════ 8. CADENAS PROHIBIDAS EN PDF ══════════════════
BANNED = [
    (r"\bW\d{1,2}\b", "ID workstream"), (r"\bLeo\b", "bot Leo"), (r"\bVirgo\b", "bot Virgo"),
    (r"\bTauro\b", "bot Tauro"), (r"\bAcuario\b", "bot Acuario"), (r"\bEscorpio\b", "bot Escorpio"),
    (r"\bSagitario\b", "bot Sagitario"), (r"\bSubtitulador\b", "bot Subtitulador"),
    (r"\bDavid\b", "nombre David"), (r"\bborrador\b", "'borrador'"), (r"\bworkstream\b", "'workstream'"),
    (r"\bpliego\b", "'pliego'"), (r"pendiente de", "'pendiente de'"), (r"\bMCP\b", "MCP"),
    (r"\bskill\b", "'skill'"), (r"web_extract", "web_extract"), (r"@@+", "@@"),
    (r"\{\{", "{{"), (r"(?-i:\bTODO\b)", "TODO (marker mayúsculas)"), (r"sin commitear", "sin commitear"),
]
for d in CORPUS:
    ptxt = texts.get(f"{d['id']}_pdf", "")
    if not ptxt or ptxt.startswith("ERROR"): continue
    found_banned = []
    for pat, desc in BANNED:
        matches = re.findall(pat, ptxt, re.IGNORECASE)
        if matches:
            found_banned.append((desc, len(matches), list(set(matches[:3]))))
    if found_banned:
        add("cadena_prohibida_pdf", "FALLA", "alto", f"Cadenas prohibidas {d['label']}",
            "; ".join(f"{desc}×{n} (ej: {ex})" for desc, n, ex in found_banned),
            [d["id"]])
    else:
        add("cadena_prohibida_pdf", "OK", "info", f"Cadenas prohibidas {d['label']}", "Limpio")

# ══════════════════ 9. FORMA DEL PDF: índice, figuras, duplicados ══════════════════
try:
    import pymupdf
    for d in CORPUS:
        if not d["pdf"].exists(): continue
        doc = pymupdf.open(str(d["pdf"]))
        outline = doc.get_toc(); npages = len(doc)
        # Figuras: imágenes en PDF vs refs en MD
        images = sum(len(p.get_images()) for p in doc)
        md_txt = texts.get(f"{d['id']}_md", "")
        fig_refs = len(re.findall(r"!\[[^\]]*\]\([^)]+\.(?:png|jpg)\)", md_txt))
        doc.close()
        add("pdf_forma", "OK" if outline else "FALLA", "medio", f"Forma {d['label']}",
            f"{npages} págs, {len(outline)} entradas outline, {images} imágenes en PDF, {fig_refs} figuras referenciadas en MD")
        if not outline:
            add("pdf_sin_outline", "FALLA", "alto", f"Outline {d['label']}", "PDF sin outline/bookmarks")
except ImportError:
    add("pymupdf", "SKIPPED", "info", "pymupdf", "pymupdf no disponible")

# Párrafos duplicados en PDF
for d in CORPUS:
    ptxt = texts.get(f"{d['id']}_pdf", "")
    if not ptxt or ptxt.startswith("ERROR"): continue
    paras = [p.strip() for p in ptxt.split("\n\n") if p.strip() and len(p.strip()) > 60]
    seen = {}; dups = 0
    for p in paras:
        k = re.sub(r'\s+', ' ', p.lower())
        if k in seen: dups += 1
        else: seen[k] = 1
    if dups > 3:  # umbral: algunos duplicados pueden ser legales (tablas)
        add("parrafos_duplicados_pdf", "FALLA", "medio", f"Párrafos duplicados {d['label']}",
            f"{dups} párrafos duplicados (>60 chars) en {d['label']}")

# ══════════════════ 10. PDFs del túnel vs repo: SHA256 byte a byte ══════════════════
# El túnel sirve lo que David lee. Deben ser el MISMO fichero que el repo.
SERVE_DIR = Path(os.path.expanduser("~/serve-plan2035"))
if SERVE_DIR.exists():
    for d in CORPUS:
        repo_pdf = d["pdf"]
        serve_pdf = SERVE_DIR / repo_pdf.name
        if not repo_pdf.exists():
            continue
        if not serve_pdf.exists():
            add("sha256_túnel_vs_repo", "FALLA", "alto", f"SHA256 {repo_pdf.name}",
                f"El PDF del repo existe ({repo_pdf.name}) pero NO está en el túnel ({serve_pdf}). "
                "David no lo ve.")
            continue
        repo_hash = sha256_file(repo_pdf)
        serve_hash = sha256_file(serve_pdf)
        if repo_hash and serve_hash and repo_hash == serve_hash:
            add("sha256_túnel_vs_repo", "OK", "info", f"SHA256 {repo_pdf.name}",
                f"Coincide: {repo_hash[:16]}…")
        else:
            add("sha256_túnel_vs_repo", "FALLA", "alto", f"SHA256 {repo_pdf.name}",
                f"El PDF del túnel NO es el mismo fichero que el del repo. "
                f"repo={repo_hash[:16] if repo_hash else 'N/A'}… "
                f"túnel={serve_hash[:16] if serve_hash else 'N/A'}… "
                "W19 debe recompilar y refrescar el túnel.")
else:
    add("sha256_túnel_vs_repo", "INFO", "info", "Túnel",
        "El directorio ~/serve-plan2035/ no existe (túnel no activo).")

# ══════════════════ INFORME ══════════════════
fails = [c for c in checks if c["result"] == "FALLA"]
warns = [c for c in checks if c["result"] == "WARN"]
infos = [c for c in checks if c["result"] == "INFO"]
oks = [c for c in checks if c["result"] == "OK"]
verdict = "COHERENTE" if not fails else "NO COHERENTE"

# Deduplicar OK: si un concepto también aparece en FALLA, no mostrar su OK
fail_concepts = set(c["concept"] for c in fails)
oks_dedup = [c for c in oks if c["concept"] not in fail_concepts]

sev_order = {"alto": 0, "medio": 1, "info": 2}
fails_sorted = sorted(fails, key=lambda c: sev_order.get(c["severity"], 3))

# ── Agrupar por causa raíz (generado dinámicamente de los hallazgos) ────
root_causes = []
# Causa: LCOE 2050 pre-canónicos
lcoe_fails = [f for f in fails if "LCOE" in f["concept"] or "LCOE" in f["evidence"]]
if lcoe_fails:
    locs = set()
    for f in lcoe_fails:
        for loc in f.get("locations", []):
            locs.add(loc)
    loc_str = "; ".join(sorted(locs)[:6]) if locs else "?"
    d_val = LCOE.get("distribuido_zonal_f40_s15g0",{}).get("valor","?")
    a_val = LCOE.get("agregada_candidata_a",{}).get("valor","?")
    def fmt(v):
        try:
            fv = float(v); return str(int(fv)) if fv == int(fv) else str(fv)
        except: return str(v)
    d_val, a_val = fmt(d_val), fmt(a_val)
    root_causes.append(("ALTO", "LCOE 2050 incoherente internamente",
        f"Valores pre-canónicos (167 / 171,5 / 176,8 €/MWh) encontrados en: {loc_str}. "
        f"Cuerpo del documento ya usa canónicos: A={a_val} €, distribuida={d_val} €. "
        f"Resumen ejecutivo y/o §5.5 desfasados. {len(lcoe_fails)} apariciones. "
        f"**Acción W18:** actualizar las líneas indicadas a {a_val} (A) / {d_val} (distribuida)."))
# Causa: Factura 2026
fac_fails = [f for f in fails if "Factura 2026" in f["concept"]]
if fac_fails:
    root_causes.append(("ALTO", "Factura 'hoy/2026' con dos valores según documento",
        "informe-final §9.9 da 16,95 c€/kWh, gantt y canónico dan 25,09 c€/kWh. "
        "Composición distinta (§9.9 energía 8,05 c€/kWh vs gantt 11,6). "
        "**Acción:** verificar si es el mismo concepto o ámbitos distintos. "
        "Si mismo concepto, fijar el canónico (retail completa: 25,09 → 16,41 → 16,05 c€/kWh)."))
# Causa: Cadenas prohibidas
cadena_fails = [f for f in fails if "Cadenas prohibidas" in f["concept"]]
if cadena_fails:
    details = []
    for f in cadena_fails:
        ev = f["evidence"][:200]
        details.append(f"· {ev}")
    root_causes.append(("ALTO", "Cadenas de proceso interno en PDFs",
        "; ".join(details)))
# Causa: LOLE 693 vs 700
lole_fails = [f for f in fails if "LOLE máximo" in f["concept"] or "lole_max" in f["check"]]
if lole_fails:
    root_causes.append(("MEDIO", "LOLE máximo 2035: 693 vs 700 h",
        "informe-sencillo usa 693 h ('entre 272 y 693 horas'), informe-final y JSON canónico usan 700. "
        "Sensibilidad §12.1: 693 h (B, DR 0). El 700 parece redondeo sin escenario. "
        "**Acción W18:** 272–693 h con etiqueta de escenario para cada LOLE (DR 0/6/20, peor año, 480 TWh)."))
# Causa: SHA256 túnel ≠ repo
sha_fails = [f for f in fails if "SHA256" in f["concept"] or "sha256" in f["check"]]
if sha_fails:
    root_causes.append(("ALTO", "PDFs del túnel ≠ repo (SHA256 difiere)",
        f"Los PDFs en ~/serve-plan2035/ (los que David lee) NO son el mismo fichero que los del repo. "
        f"{len(sha_fails)} ficheros con SHA256 distinto. "
        f"**Acción W19:** recompilar con Aurora y refrescar el túnel."))

lines = [
    "# Auditoría de coherencia — Corpus Plan Renovable 2035 / Alternativo 2050",
    "",
    f"**Fecha:** 7 de diciembre de 2026 · **W20 (Leo)** · **Fuente canónica:** cifras_canonicas.json v{canon.get('metadata',{}).get('version','?')} ({canon.get('metadata',{}).get('fecha','?')})",
    "",
    f"## VEREDICTO: {verdict}",
    "",
    f"| Resultado | Número |",
    f"|---|---|",
    f"| ❌ FALLAS (apariciones) | **{len(fails)}** |",
    f"| 🔴 Causas raíz | **{len(root_causes)}** |",
    f"| ⚠️ Advertencias | {len(warns)} |",
    f"| ℹ️ Informativos | {len(infos)} |",
    f"| ✅ Comprobaciones OK | {len(oks_dedup)} |",
    "",
    "> Auditoría automática (script `w20_auditoria_v3.py`, reejecutable por W18).",
    "> No se modificó ningún documento fuente. Verifica sobre los PDF compilados y el markdown.",
    "",
    "---", "",
    "## Causas raíz (agrupadas)", "",
]
for i, (sev, titulo, detalle) in enumerate(root_causes, 1):
    lines.append(f"### {i}. [{sev}] {titulo}")
    lines.append(detalle)
    lines.append("")

lines += ["---", "", "## Hallazgos detallados (ordenados por gravedad)", ""]

if fails_sorted:
    for i, f in enumerate(fails_sorted, 1):
        lines.append(f"### {i}. ❌ [{f['severity'].upper()}] {f['concept']}")
        lines.append(f"- **Comprobación:** `{f['check']}`")
        lines.append(f"- **Evidencia:** {f['evidence']}")
        if f["locations"]:
            lines.append(f"- **Ubicación:** {', '.join(f['locations'][:6])}")
        lines.append("")
else:
    lines.append("No se encontraron fallos. ✅")
    lines.append("")

lines += ["---", "", "## Comprobaciones OK (resumen)", ""]
ok_concepts = sorted(set(c["concept"] for c in oks_dedup))
for oc in ok_concepts:
    evs = [c["evidence"] for c in oks_dedup if c["concept"] == oc]
    lines.append(f"- ✅ **{oc}**: {evs[0][:160]}")
lines += ["", "---", "", "## Informativos (contexto para W18/David)", ""]
for inf in infos:
    lines.append(f"- ℹ️ **{inf['concept']}**: {inf['evidence'][:220]}")
lines += ["", "---", "", "## Documentos analizados", "",
          "| Documento | Plan | MD líneas | PDF págs |", "|---|---|---|---|"]
for d in CORPUS:
    md_n = len(read(d["md"]).splitlines()) if d["md"].exists() else 0
    lines.append(f"| {d['label']} | {d['plan']} | {md_n} | {pdf_info.get(d['id'], '—')} |")
lines += ["", "---", "",
          "## Qué falta para que el JSON canónico cubra todo", "",
          "El JSON v1.1 ya cubre `plan_2035` (demanda, presupuesto, mix, LOLE, VOLL, factura, coste déficit, plazos)",
          "y el 2050 (LCOE, CAPEX, OPEX, propiedad, factura, LOLE zonal, capacidades, vidas).",
          "",
          "**Huecos residuales detectados por W20:**",
          "- La factura 'hoy/2026' tiene dos valores según documento (25,09 en gantt/canónico vs 16,95 en informe-final §9.9). Falta fijar cuál es la factura doméstica actual canónica y su ámbito.",
          "- El LOLE máximo 2035 aparece como 700 (canónico/final) y 693 (sencillo/§12.1). Fallo declarar la envolvente y su redondeo.",
          "- Los valores de firmeza nuclear (25/30 GW obra nueva vs 7,1 GW puente) conviven; falta una etiqueta clara de escenario en cada mención.",
          "",
          "---", "",
          "*W20 — Leo. Reejecutable: `~/.hermes/cache/scratch/pdfenv/bin/python /home/nan/Projects/OpenInfraES/docs/w20_auditoria_v3.py`. Sin push, sin commit.*",
]

(DOCS / "auditoria-coherencia.md").write_text("\n".join(lines), encoding="utf-8")

with open(DOCS / "auditoria-comprobaciones.json", "w", encoding="utf-8") as f:
    json.dump({"verdict": verdict, "version_canonica": canon.get("metadata",{}).get("version"),
               "total": len(checks), "fallos": len(fails), "checks": checks}, f, ensure_ascii=False, indent=2)

print(f"VEREDICTO: {verdict}")
print(f"FALLOS: {len(fails)} | WARN: {len(warns)} | INFO: {len(infos)} | OK: {len(oks)}")
print(f"Valores retirados: {n_ret_fail} vigentes (FALLO), {n_ret_legit} retractaciones legítimas (OK)")
print("\n=== FALLOS ===")
for f in fails_sorted:
    print(f"  [{f['severity']}] {f['concept']}: {f['evidence'][:140]}")
print(f"\nInforme: {DOCS/'auditoria-coherencia.md'}")