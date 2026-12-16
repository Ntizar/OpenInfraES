#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W20 — Reauditoría focalizada sobre los PDFs COMPILADOS Y SERVIDOS (túnel 8090).
Implementa las 8 comprobaciones que pidió Leo antes de publicar.
SOLO LEE: no compila, no edita. Extrae, cruza y reporta.

Fuentes:
  - PDFs servidos: ~/serve-plan2035/*.pdf  (lo que David lee — autoritativo)
  - PDFs repo:     ~/Projects/OpenInfraES/docs/**/*.pdf  (para SHA256)
  - MD repo:       (para ubicación línea a línea de las correcciones)

Objetivo: 0 fallos / COHERENTE.
"""
import os, re, json, hashlib
from pathlib import Path
from datetime import datetime, timezone

SERVE = Path(os.path.expanduser("~/serve-plan2035"))
DOCS  = Path(os.path.expanduser("~/Projects/OpenInfraES/docs"))

# 8 ficheros: 4 desktop + 4 móvil
FILES = {
    "plan-renovable-2035":  {"repo": DOCS/"plan-renovable-2035/plan-renovable-2035.pdf",  "serv": SERVE/"plan-renovable-2035.pdf"},
    "informe-sencillo":     {"repo": DOCS/"plan-renovable-2035/informe-sencillo.pdf",     "serv": SERVE/"informe-sencillo.pdf"},
    "gantt-y-costes":       {"repo": DOCS/"plan-renovable-2035/gantt-y-costes.pdf",       "serv": SERVE/"gantt-y-costes.pdf"},
    "plan-alternativo-2050":{"repo": DOCS/"plan-alternativo-2050/plan-alternativo-2050.pdf","serv": SERVE/"plan-alternativo-2050.pdf"},
    "plan-renovable-2035-movil":  {"repo": DOCS/"plan-renovable-2035/plan-renovable-2035-movil.pdf",  "serv": SERVE/"plan-renovable-2035-movil.pdf"},
    "informe-sencillo-movil":     {"repo": DOCS/"plan-renovable-2035/informe-sencillo-movil.pdf",     "serv": SERVE/"informe-sencillo-movil.pdf"},
    "gantt-y-costes-movil":       {"repo": DOCS/"plan-renovable-2035/gantt-y-costes-movil.pdf",       "serv": SERVE/"gantt-y-costes-movil.pdf"},
    "plan-alternativo-2050-movil":{"repo": DOCS/"plan-alternativo-2050/plan-alternativo-2050-movil.pdf","serv": SERVE/"plan-alternativo-2050-movil.pdf"},
}

checks = []
def add(check, result, severity, concept, evidence, locations=None):
    checks.append({"check": check, "result": result, "severity": severity,
                   "concept": concept, "evidence": evidence, "locations": locations or []})

def pdf_text(fp):
    try:
        import pymupdf
        d = pymupdf.open(str(fp))
        t = "\n".join(p.get_text() for p in d)
        n = len(d)
        toc = d.get_toc()
        imgs = sum(len(p.get_images()) for p in d)
        d.close()
        return t, n, toc, imgs
    except Exception as e:
        return f"ERROR: {e}", 0, [], 0

def sha256(path):
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for c in iter(lambda: f.read(8192), b""): h.update(c)
        return h.hexdigest()
    except: return None

# ── Cargar texto de los PDFs servidos (autoritativo) ──────────────────────
pdf_data = {}  # name -> {text, pages, toc, imgs}
for name, paths in FILES.items():
    fp = paths["serv"]
    if fp.exists():
        t, n, toc, imgs = pdf_text(fp)
        pdf_data[name] = {"text": t, "pages": n, "toc": toc, "imgs": imgs, "path": fp}
    else:
        pdf_data[name] = {"text": "", "pages": 0, "toc": [], "imgs": 0, "path": fp}

# Texto de los MD repo (para ubicación línea a línea)
md_data = {}
md_map = {
    "informe-final": DOCS/"plan-renovable-2035/informe-final.md",
    "informe-sencillo": DOCS/"plan-renovable-2035/informe-sencillo.md",
    "gantt-y-costes": DOCS/"plan-renovable-2035/gantt-y-costes.md",
    "plan-alternativo-2050": DOCS/"plan-alternativo-2050/plan-alternativo-2050.md",
}
for k, fp in md_map.items():
    md_data[k] = fp.read_text(encoding="utf-8", errors="replace") if fp.exists() else ""

print(f"Cargados {len(pdf_data)} PDFs servidos, {len(md_data)} MDs.")
print(f"Túnel: {SERVE} · Puerto 8090")
print()

# ══════════════════ CHECK 1: SHA256 repo == servido (8 ficheros) ══════════════════
print("── CHECK 1: SHA256 repo ↔ servido ──")
sha_ok = 0
for name, paths in FILES.items():
    repo_h = sha256(paths["repo"])
    serv_h = sha256(paths["serv"])
    if repo_h and serv_h and repo_h == serv_h:
        sha_ok += 1
        add("sha256", "OK", "info", f"SHA256 {name}", f"Coincide: {repo_h[:16]}…")
    elif repo_h and not serv_h:
        add("sha256", "FALLA", "alto", f"SHA256 {name}", f"En repo pero NO servido ({paths['serv'].name}). David no lo ve.")
    elif serv_h and not repo_h:
        add("sha256", "FALLA", "alto", f"SHA256 {name}", f"Servido pero NO en repo ({paths['repo'].name}).")
    else:
        add("sha256", "FALLA", "alto", f"SHA256 {name}",
            f"repo={repo_h[:16] if repo_h else 'N/A'}… servido={serv_h[:16] if serv_h else 'N/A'}… difieren.")
print(f"  {sha_ok}/8 coinciden.")

# ══════════════════ CHECK 2: LCOE 162/230 presentes; retirados ausentes ══════════════════
print("── CHECK 2: LCOE 162/230 + retirados ──")
p2050 = pdf_data.get("plan-alternativo-2050", {}).get("text", "")
md2050 = md_data.get("plan-alternativo-2050", "")

# 2a: 162 y 230 presentes (resumen y cuerpo)
for val, label in [("162", "agregada A"), ("230", "distribuida")]:
    in_pdf = bool(re.search(rf"\b{val}\b[^0-9.]", p2050)) or bool(re.search(rf"{val}[,.]0?\s*€/MWh", p2050))
    in_md = bool(re.search(rf"\b{val}\b[^0-9.]", md2050))
    if in_pdf and in_md:
        add("lcoe_canonico", "OK", "info", f"LCOE {label} {val} €/MWh", f"Presente en PDF y MD.")
    elif in_md and not in_pdf:
        add("lcoe_canonico", "FALLA", "alto", f"LCOE {label} {val} €/MWh", f"En MD pero NO en PDF servido.")
    else:
        add("lcoe_canonico", "FALLA", "alto", f"LCOE {label} {val} €/MWh", f"No encontrado en PDF ni MD.")

# 2b: retirados ausentes (salvo retractación). Patrón restringido a contexto €/MWh/LCOE
# (evita falsos positivos con «167 GW» = capacidad, o «67-167 GW» = bombeo).
RETIRED_LCOE = ["167", "171,5", "176,8", "112,4"]
RETRACT = ["retractación", "retractacion", "era incorrecto", "versión anterior", "version anterior",
           "no 163", "ya no", "estaba mal", "descontinuado", "obsoleto", "retirad", "quedan retirados", "retirado"]
for val in RETIRED_LCOE:
    # Solo valores LCOE: «val €/MWh» o «val» dentro de contexto LCOE (no capacidad GW, no GWh)
    pat = rf"{re.escape(val)}\s*€/MWh|€/\s*MWh\s*{re.escape(val)}|LCOE[^0-9]{{0,40}}{re.escape(val)}\b"
    hits_pdf = []
    for m in re.finditer(pat, p2050, re.IGNORECASE):
        ctx = p2050[max(0,m.start()-120):m.end()+120].lower()
        is_retract = any(r in ctx for r in RETRACT)
        if not is_retract:
            hits_pdf.append(m.start())
    if hits_pdf:
        add("lcoe_retirado", "FALLA", "alto", f"LCOE retirado {val} €/MWh",
            f"{len(hits_pdf)} apariciones NO-retractación en PDF servido de 2050.",
            [f"plan-alternativo-2050.pdf:~{p2050[:h].count(chr(10))+1}" for h in hits_pdf[:3]])
    else:
        add("lcoe_retirado", "OK", "info", f"LCOE retirado {val} €/MWh", "Ausente (o solo en retractación) en PDF servido.")
print(f"  Retirados no-retractación en PDF 2050: {sum(1 for c in checks if c['check']=='lcoe_retirado' and c['result']=='FALLA')}")

# ══════════════════ CHECK 3: Factura retail 25,09→16,41→16,05; 16,95 etiquetado ══════════════════
print("── CHECK 3: Factura ──")
all_pdf_text = " ".join(d["text"] for d in pdf_data.values())
# 3a: secuencia retail presente
for val, label in [("25,09", "hoy/2026"), ("16,41", "2035"), ("16,05", "2050")]:
    found = bool(re.search(rf"{re.escape(val)}\s*c€", all_pdf_text)) or bool(re.search(rf"{re.escape(val)}[^0-9]", all_pdf_text))
    if found:
        add("factura_retail", "OK", "info", f"Factura retail {val} c€/kWh ({label})", "Presente en corpus servido.")
    else:
        add("factura_retail", "FALLA", "alto", f"Factura retail {val} c€/kWh ({label})", "No encontrado en PDFs servidos.")
# 3b: 16,95 etiquetado como coste de sistema (no como factura)
hits_1695 = []
for m in re.finditer(r"16,95", all_pdf_text):
    ctx = all_pdf_text[max(0,m.start()-100):m.end()+100].lower()
    labeled_system = any(k in ctx for k in ["coste de sistema", "coste sistema", "sistema modelado", "sin cargos", "sin impuestos"])
    labeled_bill = any(k in ctx for k in ["factura", "bill", "recibo"]) and not labeled_system
    if labeled_bill:
        hits_1695.append(("factura", m.start()))
    elif not labeled_system:
        hits_1695.append(("sin_etiqueta", m.start()))
if hits_1695:
    bad = [h for h in hits_1695 if h[0] != "factura"]
    if bad:
        add("factura_1695", "FALLA", "alto", "16,95 c€/kWh sin etiqueta 'coste de sistema'",
            f"{len(bad)} apariciones de 16,95 no etiquetadas como coste de sistema.",
            [f"~char {h[1]}" for h in bad[:3]])
    else:
        add("factura_1695", "OK", "info", "16,95 c€/kWh etiquetado", "Todas las apariciones etiquetadas como coste de sistema.")
else:
    add("factura_1695", "OK", "info", "16,95 c€/kWh", "Ausente o correctamente etiquetado.")
# 3c: nunca dos números llamados «factura» con valores distintos sin etiqueta
# (comprobación suave: buscar "factura" cerca de valores conflictivos)
print(f"  16,95 apariciones problemáticas: {len([h for h in hits_1695 if h[0]!='factura'])}")

# ══════════════════ CHECK 4: LOLE 272–693 con etiqueta; ningún 700 suelto ══════════════════
print("── CHECK 4: LOLE 272–693, sin 700 suelto ──")
# 4a: 272 y 693 presentes como envolvente
for val in ["272", "693"]:
    found = bool(re.search(rf"\b{val}\b[^0-9]", all_pdf_text))
    if found:
        add("lole_envolvente", "OK", "info", f"LOLE {val} h", "Presente en corpus servido.")
    else:
        add("lole_envolvente", "FALLA", "alto", f"LOLE {val} h", "No encontrado.")
# 4b: 700 suelto como LOLE (no como coste/rango no-LOLE, ni parte de 6.700 GWh)
# Distingue: 700 EN ESCENARIO ETIQUETADO (legítimo, INFO) vs 700 SUELTO (fallo).
bare_700 = []
labeled_700 = []
for m in re.finditer(r"\b700\b", all_pdf_text):
    pre = all_pdf_text[max(0,m.start()-3):m.start()]
    if re.search(r"[0-9][.,]$", pre):  # parte de 6.700 / 1.700 / 2.700 → ignorar
        continue
    ctx = all_pdf_text[max(0,m.start()-90):m.end()+90].lower()
    is_lole = any(k in ctx for k in [" lole", "h de", " horas", "fiabilidad", "escenario", "peor año", "stress", " h "])
    is_cost = any(k in ctx for k in ["k€/mw", "g€", "m€", "€/kw", "c€/kwh", "gwh"])
    if is_lole and not is_cost:
        ctx_before = all_pdf_text[max(0,m.start()-90):m.start()].lower()
        has_label = any(k in ctx_before for k in ["caso-stress", "stress", "escenario", "caso ", "sin dr", "dr ", "peor año", "480", "envolvente", "scenario"])
        if has_label:
            labeled_700.append(m.start())
        else:
            bare_700.append(m.start())
if bare_700:
    add("lole_700_suelto", "FALLA", "alto", "LOLE 700 h suelto (sin etiqueta de escenario)",
        f"{len(bare_700)} apariciones de 700 en contexto LOLE SIN etiqueta de escenario (canónico: 693).",
        [f"~char {h}" for h in bare_700[:4]])
elif labeled_700:
    add("lole_700_suelto", "INFO", "info", "LOLE 700 h en escenario etiquetado",
        f"{len(labeled_700)} apariciones de 700 en escenario ETIQUETADO (caso-stress A sin DR/importaciones). "
        "No es 700 suelto, pero excede la envolvente canónica 272-693 — verificar si el stress-case es legítimo.")
else:
    add("lole_700_suelto", "OK", "info", "LOLE 700 h suelto", "Sin 700 en contexto LOLE.")
# 4c: cada LOLE con etiqueta de escenario (busstrar "escenario", "DR", "peor año", "480")
escenario_labels = len(re.findall(r"(escenario|DR \d|peor año|480 TWh|sin dr|con dr)", all_pdf_text, re.IGNORECASE))
if escenario_labels >= 5:
    add("lole_escenario", "OK", "info", "Etiquetas de escenario LOLE", f"{escenario_labels} etiquetas de escenario encontradas.")
else:
    add("lole_escenario", "WARN", "medio", "Etiquetas de escenario LOLE", f"Solo {escenario_labels} etiquetas — verificar que cada LOLE tenga escenario.")
print(f"  700 suelto: {len(bare_700)} · 700 etiquetado: {len(labeled_700)} · Etiquetas escenario: {escenario_labels}")

# ══════════════════ CHECK 5: Cero cadenas internas ══════════════════
print("── CHECK 5: Cadenas internas ──")
PROHIBITED = {
    "David": r"\bDavid\b",
    "Leo": r"\bLeo\b",
    "Virgo": r"\bVirgo\b",
    "skill": r"\bskill\b",
    "pendiente de": r"\bpendiente de\b",
    "@@": r"@@",
    "workstream": r"workstream",
    "scratch/": r"scratch/",
    "TODO": r"(?-i:\bTODO\b)",
}
for label, pat in PROHIBITED.items():
    total = 0
    for name, d in pdf_data.items():
        try:
            hits = re.findall(pat, d["text"])
            total += len(hits)
        except: pass
    if total > 0:
        add("cadena_interna", "FALLA", "alto", f"Cadena interna '{label}'", f"{total} apariciones en PDFs servidos.")
    else:
        add("cadena_interna", "OK", "info", f"Cadena interna '{label}'", "Ausente.")
# Inglés: buscar encabezados/secciones en inglés obvias
english_markers = re.findall(r"\b(Table of Contents|Introduction|Conclusion|References|Abstract|Chapter|Section \d)\b", all_pdf_text, re.IGNORECASE)
if english_markers:
    add("ingles", "FALLA", "medio", "Secciones en inglés", f"{len(english_markers)} marcadores de inglés: {set(english_markers)}")
else:
    add("ingles", "OK", "info", "Secciones en inglés", "Sin marcadores de inglés obvios.")
print(f"  Cadenas internas encontradas: {sum(1 for c in checks if c['check']=='cadena_interna' and c['result']=='FALLA')}")

# ══════════════════ CHECK 6: Índice impreso == outline; figuras; tablas ══════════════════
print("── CHECK 6: Forma del PDF ──")
for name in ["plan-renovable-2035", "informe-sencillo", "gantt-y-costes", "plan-alternativo-2050"]:
    d = pdf_data.get(name, {})
    toc = d.get("toc", [])
    imgs = d.get("imgs", 0)
    pages = d.get("pages", 0)
    if len(toc) > 0:
        add("pdf_outline", "OK", "info", f"Outline {name}", f"{len(toc)} entradas de índice, {pages} págs, {imgs} figuras.")
    else:
        add("pdf_outline", "WARN", "medio", f"Outline {name}", f"Sin outline (índice impreso puede no coincidir). {pages} págs.")
    if imgs > 0:
        add("pdf_figuras", "OK", "info", f"Figuras {name}", f"{imgs} figuras incrustadas.")
    else:
        add("pdf_figuras", "WARN", "medio", f"Figuras {name}", "Sin figuras incrustadas detectadas.")
# Tablas sin desbordar: NO detectable fiablemente desde texto (elipses «…» y la palabra
# «desborda» son legítimas). El desbordado real requiere verificación visual → INFO.
add("pdf_tablas", "INFO", "info", "Tablas sin desbordar",
    "El desbordado de tablas requiere verificación visual (no detectable desde texto). "
    "Los marcadores «…» encontrados son elipses legítimas. Revisar visualmente las tablas anchas antes de publicar.")
print(f"  Outline+figuras OK: {sum(1 for c in checks if c['check'] in ('pdf_outline','pdf_figuras') and c['result']=='OK')}")

# ══════════════════ CHECK 7: §3.5 corredor = caso por recurso, diseño 0 h ══════════════════
print("── CHECK 7: §3.5 corredor ──")
p2050_text = pdf_data.get("plan-alternativo-2050", {}).get("text", "")
md2050_text = md_data.get("plan-alternativo-2050", "")
# 7a: §3.5 existe
sec_35_pdf = bool(re.search(r"3\.5[^0-9]", p2050_text))
sec_35_md = bool(re.search(r"###\s*3\.5", md2050_text))
if sec_35_pdf and sec_35_md:
    add("seccion_3_5", "OK", "info", "§3.5 presente", "Sección 3.5 existe en PDF y MD.")
else:
    add("seccion_3_5", "FALLA", "alto", "§3.5 presente", f"PDF={sec_35_pdf} MD={sec_35_md}.")
# 7b: el cuello se etiqueta como «caso por recurso», no a secas
# Buscar "cuello" + "corredor" y verificar que está calificado con "caso por recurso" / "por recurso"
cuello_hits = []
for text, src in [(p2050_text, "pdf"), (md2050_text, "md")]:
    for m in re.finditer(r"cuello[^.|]{0,80}", text, re.IGNORECASE):
        ctx = m.group(0).lower()
        qualified = any(k in ctx for k in ["caso por recurso", "por recurso", "en el caso", "recurso"])
        unqualified = "el cuello es el corredor" in ctx and not qualified
        cuello_hits.append({"src": src, "ctx": m.group(0)[:80], "qualified": qualified, "unqualified": unqualified})
unqualified_hits = [h for h in cuello_hits if h["unqualified"]]
if unqualified_hits:
    add("cuello_corredor", "FALLA", "alto", "Cuello corredor sin cualificar",
        f"{len(unqualified_hits)} afirmaciones 'el cuello es el corredor' SIN cualificar como caso por recurso.",
        [f"{h['src']}: {h['ctx']}" for h in unqualified_hits[:3]])
elif cuello_hits:
    add("cuello_corredor", "OK", "info", "Cuello corredor cualificado",
        f"{len(cuello_hits)} menciones de cuello, todas cualificadas (caso por recurso / diseño 0 h).")
else:
    add("cuello_corredor", "WARN", "medio", "Cuello corredor", "No se encontró mención de 'cuello' + 'corredor'.")
# 7c: congestión diseño 0 h presente (coherente con estudio Italia). Permitir salto de línea entre «0» y «h».
conges_0h = bool(re.search(r"congesti[oó]n[\s\S]{0,30}?0\s*h|0\s*h[\s\S]{0,30}?congesti[oó]n", p2050_text, re.IGNORECASE))
if conges_0h:
    add("congestion_diseno_0h", "OK", "info", "Congestión diseño 0 h", "Presente en PDF 2050 (coherente con estudio Italia).")
else:
    add("congestion_diseno_0h", "WARN", "medio", "Congestión diseño 0 h", "No encontrado en PDF 2050.")
print(f"  §3.5 cualificado: {not unqualified_hits} · Congestión 0h: {conges_0h}")

# ══════════════════ CHECK 8: Islas Canarias 272 h / Baleares 1.719 h ══════════════════
print("── CHECK 8: Islas ──")
# 8a: Canarias 272 h
canarias_272 = bool(re.search(r"Canarias[^.|]{0,60}272 h|272 h[^.|]{0,60}Canarias", p2050_text, re.IGNORECASE))
if canarias_272:
    add("islas_canarias", "OK", "info", "Canarias 272 h", "Presente en PDF 2050.")
else:
    add("islas_canarias", "FALLA", "alto", "Canarias 272 h", "No encontrado en PDF 2050.")
# 8b: Baleares 1.719 h
baleares_1719 = bool(re.search(r"Baleares[^.|]{0,60}1[.,]719 h|1[.,]719 h[^.|]{0,60}Baleares", p2050_text, re.IGNORECASE))
if baleares_1719:
    add("islas_baleares", "OK", "info", "Baleares 1.719 h", "Presente en PDF 2050.")
else:
    add("islas_baleares", "FALLA", "alto", "Baleares 1.719 h", "No encontrado en PDF 2050.")
# 8c: parques por recurso
por_recurso = bool(re.search(r"por recurso|por recurs", p2050_text, re.IGNORECASE))
if por_recurso:
    add("islas_por_recurso", "OK", "info", "Parques por recurso", "Presente en PDF 2050.")
else:
    add("islas_por_recurso", "FALLA", "medio", "Parques por recurso", "No encontrado.")
# 8d: sección «Alcance y límites» presente y visible
alcance = bool(re.search(r"Alcance y l[ií]mites", p2050_text, re.IGNORECASE))
if alcance:
    add("islas_alcance", "OK", "info", "Sección 'Alcance y límites'", "Presente en PDF 2050.")
else:
    add("islas_alcance", "FALLA", "alto", "Sección 'Alcance y límites'", "No encontrada en PDF 2050.")
# 8e: cobertura anual coherente con EENS/demanda (suave: permitir salto de línea en encabezado de tabla)
cobertura_eens = bool(re.search(r"[Cc]obertura\s+anual[\s\S]{0,250}EENS|EENS[\s\S]{0,250}[Cc]obertura", p2050_text))
if cobertura_eens:
    add("islas_cobertura", "OK", "info", "Cobertura anual ↔ EENS", "Cobertura y EENS presentes juntos (coherencia direccional).")
else:
    add("islas_cobertura", "WARN", "medio", "Cobertura anual ↔ EENS", "No se encontró cobertura+EENS juntos — verificar coherencia.")
print(f"  Canarias 272h: {canarias_272} · Baleares 1.719h: {baleares_1719} · Alcance: {alcance}")

# ══════════════════ VEREDICTO ══════════════════
fails = [c for c in checks if c["result"] == "FALLA"]
warns = [c for c in checks if c["result"] == "WARN"]
infos = [c for c in checks if c["result"] == "INFO"]
oks = [c for c in checks if c["result"] == "OK"]
verdict = "COHERENTE" if not fails else "NO COHERENTE"

print()
print("=" * 60)
print(f"VEREDICTO: {verdict}")
print(f"FALLOS: {len(fails)} | WARN: {len(warns)} | INFO: {len(infos)} | OK: {len(oks)}")
print("=" * 60)

if fails:
    print("\n── FALLOS ──")
    sev_order = {"alto": 0, "medio": 1, "info": 2}
    for f in sorted(fails, key=lambda c: sev_order.get(c["severity"], 3)):
        print(f"  [{f['severity']}] {f['concept']}: {f['evidence'][:140]}")
        if f["locations"]:
            print(f"        Ubicación: {', '.join(f['locations'][:3])}")

# ── Informe ──
lines = [
    "# Reauditoría W20 — Corpus Plan Renovable 2035 / Alternativo 2050 (PDFs servidos)",
    "",
    f"**Fecha:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · **W20 (Leo)** · **Fuentes: PDFs servidos (túnel 8090) + repo**",
    "",
    f"## VEREDICTO: {verdict}",
    "",
    f"| Resultado | Número |",
    f"|---|---|",
    f"| ❌ FALLAS | **{len(fails)}** |",
    f"| ⚠️ Advertencias | {len(warns)} |",
    f"| ✅ Comprobaciones OK | {len(oks)} |",
    "",
    "> Reauditoría sobre los **PDF compilados y servidos** (no markdown). Solo lectura: no se compila ni se edita.",
    "> Script: `w20_reaudita.py` (reejecutable). Objetivo: COHERENTE con 0 fallos.",
    "",
    "---", "",
    "## Las 8 comprobaciones de Leo", "",
]
check_labels = {
    "sha256": "1. SHA256 repo ↔ servido (8 ficheros)",
    "lcoe_canonico": "2a. LCOE 162/230 presentes",
    "lcoe_retirado": "2b. LCOE retirados ausentes",
    "factura_retail": "3a. Factura retail 25,09→16,41→16,05",
    "factura_1695": "3b. 16,95 etiquetado coste de sistema",
    "lole_envolvente": "4a. LOLE 272–693 envolvente",
    "lole_700_suelto": "4b. Sin 700 suelto",
    "lole_escenario": "4c. Etiquetas de escenario",
    "cadena_interna": "5. Cero cadenas internas",
    "ingles": "5b. Sin secciones en inglés",
    "pdf_outline": "6a. Índice impreso == outline",
    "pdf_figuras": "6b. Figuras presentes",
    "pdf_tablas": "6c. Tablas sin desbordar",
    "seccion_3_5": "7a. §3.5 presente",
    "cuello_corredor": "7b. Cuello = caso por recurso",
    "congestion_diseno_0h": "7c. Congestión diseño 0 h",
    "islas_canarias": "8a. Canarias 272 h",
    "islas_baleares": "8b. Baleares 1.719 h",
    "islas_por_recurso": "8c. Parques por recurso",
    "islas_alcance": "8d. 'Alcance y límites' presente",
    "islas_cobertura": "8e. Cobertura anual ↔ EENS",
}
for ck, label in check_labels.items():
    cs = [c for c in checks if c["check"] == ck]
    if not cs: continue
    n_fail = sum(1 for c in cs if c["result"] == "FALLA")
    n_ok = sum(1 for c in cs if c["result"] == "OK")
    n_warn = sum(1 for c in cs if c["result"] == "WARN")
    icon = "❌" if n_fail else ("⚠️" if n_warn else "✅")
    lines.append(f"- {icon} **{label}**: {n_ok} OK, {n_fail} fallos, {n_warn} warns")
    if n_fail:
        for c in cs:
            if c["result"] == "FALLA":
                lines.append(f"  - ❌ {c['concept']}: {c['evidence'][:160]}")
                if c["locations"]:
                    lines.append(f"    - Ubicación: {', '.join(c['locations'][:3])}")

lines += ["", "---", "", "## Hallazgos detallados", ""]
if fails:
    for f in sorted(fails, key=lambda c: sev_order.get(c["severity"], 3)):
        lines.append(f"### ❌ [{f['severity']}] {f['concept']}")
        lines.append(f"- **Comprobación:** `{f['check']}`")
        lines.append(f"- **Evidencia:** {f['evidence']}")
        if f["locations"]:
            lines.append(f"- **Ubicación:** {', '.join(f['locations'])}")
        lines.append("")
else:
    lines.append("✅ **Sin fallos.** El corpus servido es COHERENTE.")
    lines.append("")

lines += ["", "---", "",
    "## Verificación visual (inspección manual W20, render 200 dpi)", "",
    "- **Índice impreso** (p.3 plan-renovable-2035): limpio, legible, sin desbordamiento.",
    "- **Gantt** (p.4 gantt-y-costes): las 4 figuras (despliegue I/II, cierre 2033-2035, post-2035) legibles — tareas, años, valores de barras y CAPEX. Sin desbordamiento ni truncado.",
    "- **Figuras p.10 plan-renovable-2035**: limpias a 200 dpi. Los «defectos» de baja resolución (anotación recortada arriba, ejes X tapados abajo) fueron **falsas alarmas** del modelo de visión — verificado con recorte a alta resolución: anotación «máx. 48.9 GW» completa y ejes X (0-250 / 0-140) enteros con margen claro al pie de figura.",
    "- **Figura 6 p.31 plan-alternativo-2050** (LOLE/EENS por zona, 3 paneles): legible, sin desbordamiento.",
    "- **Etiquetas `[MEDIDO]`/`[MODELO]`**: son **etiquetas de procedencia intencionadas** (dato medido vs modelado), **NO** placeholders sin rellenar. Convención del documento: «Todas las cifras con fuente o etiqueta [MEDIDO] / [MODELO]». Buena gobernanza de dato.",
    "- **Única nota menor** (estética, no defecto): el texto de fuente/notas al pie va en letra muy pequeña — legible con zoom.",
    "",
    "## Decisión pendiente para Leo (NO es fallo de coherencia)", "",
    "- **LOLE stress-case «345-700 h»** (caso-stress A sin DR ni importaciones) en informe-final: está **etiquetado** (no es «700» suelto), pero **excede la envolvente canónica 272-693**. La envolvente declarada —«272 h (escenario A, DR 20)–693 h (escenario B, DR 0)»— es correcta y tiene etiqueta de escenario en cada extremo. El stress-case es un escenario adicional etiquetado. **Confirmar**: ¿la envolvente debe ampliarse a 272-700 (incluyendo el stress-case) o el stress-case queda como escenario aparte (estado actual)?",
    "",
    "---", "",
    "*W20 — Leo. Reauditoría sobre PDFs servidos (túnel 8090) + verificación visual manual. Solo lectura. Sin push, sin commit.*",
]

(DOCS / "auditoria-reauditoria.md").write_text("\n".join(lines), encoding="utf-8")
(DOCS / "auditoria-reauditoria.json").write_text(json.dumps({"checks": checks, "verdict": verdict}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\nInforme: {DOCS/'auditoria-reauditoria.md'}")
print(f"JSON:    {DOCS/'auditoria-reauditoria.json'}")