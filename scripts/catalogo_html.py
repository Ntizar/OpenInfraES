# -*- coding: utf-8 -*-
"""Genera `catalogo.html`: el catálogo de las capas, navegable y sin descargar el mapa.

El visor enseña las capas encendidas; esto enseña **qué hay antes de encender nada**: cuántas
capas, de qué organismo, con qué licencia, cuántos objetos, cuánto pesa y qué significa cada campo
—que es lo que `esquema.json` ya sabe—. Sirve para decidir sin cargar 421 MB de geometría.

    python3 scripts/catalogo_html.py            # escribe catalogo.html en la raíz
    python3 scripts/catalogo_html.py --probar   # cuenta y no escribe
"""
from __future__ import annotations

import json
import os
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(RAIZ, "catalogo.html")

PLANTILLA = """<!doctype html>
<html lang="es" data-tema="oscuro">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Catálogo de datos · OpenInfraES</title>
<style>
  :root {
    --fondo:#05080d; --panel:#0a1119; --borde:rgba(125,155,180,.16);
    --tinta:#e8f2f9; --suave:#93a9bd; --tenue:#63788c;
    --cian:#22d3ee; --ambar:#fbbf24; --verde:#34d399; --rojo:#f87171;
    --mono:ui-monospace,"Cascadia Mono","SF Mono",Consolas,monospace;
  }
  html[data-tema="claro"] {
    --fondo:#eef2f6; --panel:#fff; --borde:rgba(15,28,46,.14);
    --tinta:#0d1a29; --suave:#4a5c70; --tenue:#7b8ea3;
  }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--fondo); color:var(--tinta);
    font-family:"Segoe UI",Inter,system-ui,Arial,sans-serif; line-height:1.45; }
  header { position:sticky; top:0; z-index:5; background:var(--fondo);
    border-bottom:1px solid var(--borde); padding:14px 18px 10px; }
  .fila1 { display:flex; align-items:baseline; gap:14px; flex-wrap:wrap; }
  h1 { font-size:19px; margin:0; font-weight:600; letter-spacing:.2px; }
  h1 b { color:var(--cian); font-weight:600; }
  .cifras { color:var(--suave); font-size:13px; font-family:var(--mono); }
  .cifras b { color:var(--tinta); }
  a.volver { margin-left:auto; color:var(--cian); text-decoration:none; font-size:13px; }
  a.volver:hover { text-decoration:underline; }
  .controles { display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin-top:10px; }
  input[type=search] { flex:1 1 260px; min-width:200px; padding:8px 11px; border-radius:7px;
    border:1px solid var(--borde); background:var(--panel); color:var(--tinta); font-size:14px; }
  input[type=search]:focus { outline:2px solid rgba(34,211,238,.35); border-color:var(--cian); }
  .chip { padding:5px 10px; border-radius:99px; border:1px solid var(--borde); background:var(--panel);
    color:var(--suave); font-size:12px; cursor:pointer; user-select:none; white-space:nowrap; }
  .chip:hover { border-color:var(--cian); color:var(--tinta); }
  .chip.on { background:rgba(34,211,238,.14); border-color:var(--cian); color:var(--tinta); }
  .chip .n { opacity:.65; font-family:var(--mono); font-size:11px; margin-left:4px; }
  label.tog { display:flex; gap:6px; align-items:center; color:var(--suave); font-size:12px;
    cursor:pointer; padding:5px 9px; border:1px solid var(--borde); border-radius:99px; }
  label.tog input { accent-color:var(--cian); }
  main { padding:14px 18px 60px; max-width:1180px; margin:0 auto; }
  .cuenta { color:var(--tenue); font-size:12px; font-family:var(--mono); margin:2px 0 12px; }
  details.capa { border:1px solid var(--borde); border-radius:10px; margin-bottom:8px;
    background:var(--panel); overflow:hidden; }
  details.capa > summary { padding:11px 13px; cursor:pointer; display:flex; gap:12px;
    align-items:baseline; flex-wrap:wrap; list-style:none; }
  details.capa > summary::-webkit-details-marker { display:none; }
  details.capa[open] { border-color:rgba(34,211,238,.4); }
  .nom { font-weight:600; font-size:14px; }
  .grp { font-size:11px; padding:2px 7px; border-radius:99px; background:rgba(34,211,238,.12);
    color:var(--cian); white-space:nowrap; }
  .org { font-size:12px; color:var(--suave); }
  .org.oficial { color:var(--verde); }
  .org.osm { color:var(--ambar); }
  .num { margin-left:auto; font-family:var(--mono); font-size:12px; color:var(--suave); white-space:nowrap; }
  .num b { color:var(--tinta); }
  .cuerpo { padding:0 13px 13px; border-top:1px solid var(--borde); }
  .desc { color:var(--suave); font-size:13px; margin:10px 0; }
  table { width:100%; border-collapse:collapse; font-size:12.5px; }
  th { text-align:left; color:var(--tenue); font-weight:500; padding:6px 8px 6px 0;
    border-bottom:1px solid var(--borde); font-size:11px; text-transform:uppercase; letter-spacing:.4px; }
  td { padding:5px 8px 5px 0; border-bottom:1px solid rgba(125,155,180,.07); vertical-align:top; }
  td.campo { font-family:var(--mono); color:var(--cian); font-size:12px; }
  td.etq { color:var(--tinta); }
  td.tipo { color:var(--tenue); font-family:var(--mono); font-size:11.5px; }
  td.ej { color:var(--suave); font-family:var(--mono); font-size:11.5px; }
  tr.interno td { opacity:.45; }
  .acciones { display:flex; gap:10px; flex-wrap:wrap; margin-top:11px; }
  .acciones a { font-size:12.5px; text-decoration:none; padding:6px 11px; border-radius:7px;
    border:1px solid var(--borde); color:var(--cian); }
  .acciones a:hover { border-color:var(--cian); background:rgba(34,211,238,.08); }
  .vacio { color:var(--tenue); padding:30px 0; text-align:center; }
  footer { max-width:1180px; margin:0 auto; padding:0 18px 40px; color:var(--tenue); font-size:12px; }
  @media (max-width:620px) { .num { margin-left:0; } h1 { font-size:16px; } }
  #externas, #portal, #formato {display:none}
  .modo-externo #externas {display:block;overflow-wrap:anywhere}
  .modo-externo #portal,.modo-externo #formato {display:inline-block}
  .modo-externo #lista,.modo-externo #cuenta,.modo-externo #grupos,.modo-externo .tog {display:none}
  #externas article {padding:16px 0;border-bottom:1px solid var(--borde)}
  #externas a {color:var(--cian);font-weight:600}
  #externas small {display:block;color:var(--suave);margin-bottom:8px}
  select,#externas button {background:var(--panel);color:var(--tinta);border:1px solid var(--borde);border-radius:6px;padding:9px;max-width:100%;margin:2px;cursor:pointer}
  #externas button:disabled {opacity:.5}
</style>
<meta name="oiesource" content="OIE-2026-Q4J7-FET7-DQGK-WQ3U">
<link rel="author" href="CANARIO.md">
</head>
<body>
<header>
  <div class="fila1">
    <h1>Catálogo de datos · <b>OpenInfraES</b></h1>
    <span class="cifras" id="cifras"></span>
    <a class="volver" href="estado.html">Fuentes y estado</a>
    <a class="volver" href="ane.html">Mapas del ANE</a>
    <a class="volver" href="index.html">← volver al visor</a>
  </div>
  <div class="controles">
    <select id="indice" aria-label="Tipo de consulta"><option value="">Capas del visor</option><option value="externas">Fuentes externas</option></select>
    <select id="portal" aria-label="Portal"><option value="">Todos los portales</option><option value="es">España · fuentes nacionales</option><option value="cam">Comunidad de Madrid</option><option value="madrid">Ayuntamiento de Madrid</option></select>
    <select id="formato" aria-label="Formato"><option value="">Todos los formatos</option></select>
    <input type="search" aria-label="Buscar" id="q" placeholder="Buscar capa, campo, organismo… (pulsa /)" autocomplete="off">
    <label class="tog"><input type="checkbox" id="oficial"> solo fuente oficial</label>
    <label class="tog"><input type="checkbox" id="conDatos"> con datos</label>
    <label class="tog"><input type="checkbox" id="internos"> campos internos</label>
  </div>
  <div class="controles" id="grupos"></div>
</header>
<main>
  <section id="externas" aria-live="polite"></section>
  <div class="cuenta" id="cuenta"></div>
  <div id="lista"></div>
</main>
<footer>
  Las fuentes externas proceden de los portales oficiales. Las capas del visor salen de <code>datos/capas.json</code> y <code>datos/esquema.json</code>,
  generados desde los ficheros. Ninguna cifra está escrita a mano. Los datos son de sus organismos;
  los derivados de OpenStreetMap, ODbL.
</footer>
<script>
const CAPAS = __DATOS__;
const TOTAL_OBJ = __TOTAL__;
const $ = s => document.querySelector(s);
const sinTilde = s => (s || "").normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase();
const nf = n => n == null ? "—" : Number(n).toLocaleString("es-ES");
const kb = n => n == null ? "" : (n >= 1024 ? (n / 1024).toFixed(1) + " MB" : Math.round(n) + " KB");

const grupos = [...new Set(CAPAS.map(c => c.grupo))].sort((a, b) => a.localeCompare(b, "es"));
const activos = new Set();
let texto = "";

// cifras de cabecera: capas, objetos y organismos, contados aquí mismo
// Capas, campos y organismos: tres cosas que no cambian entre refrescos. Los objetos cambian con
// las series vivas (focos de calor, terremotos), así que se cuentan por filtro, no en la cabecera.
$("#cifras").innerHTML = "<b>" + CAPAS.length + "</b> capas · <b>" +
  new Set(CAPAS.flatMap(c => c.campos.map(x => x.k))).size + "</b> campos distintos · <b>" +
  new Set(CAPAS.map(c => c.organismo).filter(Boolean)).size + "</b> organismos";

const cont = $("#grupos");
const todos = document.createElement("div");
todos.className = "chip on"; todos.textContent = "todos";
todos.onclick = () => { activos.clear(); pintarChips(); pinta(); };
cont.appendChild(todos);
for (const g of grupos) {
  const n = CAPAS.filter(c => c.grupo === g).length;
  const el = document.createElement("div");
  el.className = "chip"; el.dataset.g = g;
  el.innerHTML = g + '<span class="n">' + n + "</span>";
  el.onclick = () => { activos.has(g) ? activos.delete(g) : activos.add(g); pintarChips(); pinta(); };
  cont.appendChild(el);
}
function pintarChips() {
  todos.classList.toggle("on", activos.size === 0);
  cont.querySelectorAll(".chip[data-g]").forEach(e => e.classList.toggle("on", activos.has(e.dataset.g)));
}

$("#q").addEventListener("input", e => { texto = sinTilde(e.target.value.trim()); pinta(); });
$("#oficial").addEventListener("change", pinta);
$("#conDatos").addEventListener("change", pinta);
$("#internos").addEventListener("change", pinta);
document.addEventListener("keydown", e => {
  if (e.key === "/" && document.activeElement !== $("#q")) { e.preventDefault(); $("#q").focus(); }
});

function casa(c) {
  if (activos.size && !activos.has(c.grupo)) return false;
  if ($("#oficial").checked && !c.oficial) return false;
  if ($("#conDatos").checked && !c.n) return false;
  if (!texto) return true;
  const pajar = sinTilde([c.id, c.etiqueta, c.grupo, c.subgrupo, c.busqueda, c.organismo, c.descripcion,
    (c.campos || []).map(x => x.k + " " + x.etiqueta).join(" ")].join(" "));
  return texto.split(/\\s+/).every(t => pajar.includes(t));
}

function pinta() {
  if ($("#indice").value) return;
  const lista = CAPAS.filter(casa);
  const trozos = [];
  for (const c of lista) {
    const oficial = c.oficial ? "oficial" : (sinTilde(c.organismo || "").includes("openstreetmap") ? "osm" : "");
    const filas = (c.campos || []).filter(x => $("#internos").checked || !x.interno).map(x =>
      "<tr" + (x.interno ? ' class="interno"' : "") + "><td class=campo>" + x.k + "</td><td class=etq>" +
      (x.etiqueta || "—") + "</td><td class=tipo>" + (x.tipo || "") + (x.unidad ? " · " + x.unidad : "") +
      "</td><td class=ej>" + (x.ejemplo == null ? "" : String(x.ejemplo).slice(0, 40)) + "</td></tr>").join("");
    trozos.push(
      '<details class="capa"><summary><span class="nom">' + c.etiqueta + '</span>' +
      '<span class="grp">' + c.grupo + '</span>' +
      (c.subgrupo ? '<span class="org">' + c.subgrupo + '</span>' : '') +
      '<span class="org ' + oficial + '">' + (c.organismo || "—") + (c.oficial ? " · oficial" : "") + "</span>" +
      '<span class="num">' + (c.wms ? "imagen WMS · no se cuenta"
        : "<b>" + nf(c.n) + "</b> obj · " + kb(c.kb) + " · " + c.campos.length + " campos") + "</span>" +
      "</summary><div class=cuerpo>" +
      (c.descripcion ? '<p class="desc">' + c.descripcion + "</p>" : "") +
      '<p class="desc">Licencia: ' + (c.licencia === 'si' ? 'reutilización permitida con sus condiciones' : c.licencia === 'no' ? 'redistribución restringida; consulta la fuente' : 'pendiente de evaluar; consulta los términos de la fuente') + '</p>' +
      (filas ? "<table><thead><tr><th>Campo</th><th>Qué es</th><th>Tipo</th><th>Ejemplo</th></tr></thead><tbody>" +
        filas + "</tbody></table>" : "") +
      '<div class="acciones">' +
      '<a href="estado.html?capa=' + encodeURIComponent(c.id) + '">Fuente y estado del dato</a>' +
      '<a href="index.html#c=' + c.id + '">Abrir esta capa en el visor →</a>' +
      (c.fichero && c.licencia !== 'no' ? '<a href="' + c.fichero + '" download>Descargar GeoJSON (' + kb(c.kb) + ")</a>" : "") +
      '<a href="#" class="copiar" data-id="' + c.id + '">Copiar id</a>' +
      "</div></div></details>");
  }
  $("#lista").innerHTML = trozos.length ? trozos.join("") :
    '<div class="vacio">Ninguna capa con esos filtros.</div>';
  $("#cuenta").textContent = lista.length + " de " + CAPAS.length + " capas";
}
pinta();

// copiar el id sin onclick incrustado (comillas dentro de comillas: así se rompió una vez)
document.addEventListener("click", e => {
  const a = e.target.closest("a.copiar");
  if (!a) return;
  e.preventDefault();
  if (navigator.clipboard) navigator.clipboard.writeText(a.dataset.id);
  const antes = a.textContent;
  a.textContent = "✓ copiado";
  setTimeout(() => { a.textContent = antes; }, 1200);
});
</script>
<script src="indice/buscador.js"></script>
</body>
</html>
"""


def main() -> int:
    probar = "--probar" in sys.argv
    capas = json.load(open(os.path.join(DATOS, "capas.json"), encoding="utf-8"))["capas"]
    esq = {c["id"]: c for c in json.load(open(os.path.join(DATOS, "esquema.json"), encoding="utf-8"))["capas"]}

    filas = []
    for c in sorted(capas, key=lambda x: (x["grupo"], x["etiqueta"].lower())):
        e = esq.get(c["id"], {})
        campos = []
        for k in (e.get("campos") or {}):
            d = (e.get("campos") or {}).get(k) or {}
            campos.append({
                "k": k,
                "etiqueta": d.get("etiqueta") or "",
                "tipo": d.get("tipo") or "",
                "unidad": d.get("unidad") or "",
                "ejemplo": d.get("ejemplo"),
                "interno": bool(d.get("interno")),
            })
        filas.append({
            "id": c["id"], "etiqueta": c["etiqueta"], "grupo": c["grupo"],
            "subgrupo": c.get("subgrupo"), "busqueda": c.get("busqueda"), "licencia": c.get("licencia"),
            "organismo": c.get("organismo") or "", "oficial": bool(c.get("oficial")),
            "descripcion": (e.get("descripcion") or c.get("descripcion") or ("Hoja local GeoTIFF del CNIG. La cota de superficie incluye edificios y vegetación." if c.get("tipo")=="raster-local" else ""))[:220],
            "n": c.get("features"), "kb": c.get("kb"), "fichero": c.get("fichero"),
            "campos": campos,
        })

    # El total sale de `cifras.py`, que ya cuenta por fichero y resuelve las capas partidas: así el
    # catálogo y el README no pueden decir números distintos del mismo repositorio.
    sys.path.insert(0, os.path.join(RAIZ, "scripts"))
    import cifras
    total_obj = sum(o for _, _, o in cifras.medidas()["detalle"])
    # Las capas WMS del visor (ruido, relieve, inundación) no están en capas.json porque no tienen
    # objetos: son imagen servida por otro. Entran igual en el catálogo, marcadas, porque buscarlas
    # y no encontrarlas es peor que encontrarlas y leer que no se cuentan.
    sys.path.insert(0, os.path.join(RAIZ, "scripts"))
    from catalogo_ia import _parsea_visor
    visor = [dict(v, id=cid) for cid, v in _parsea_visor().items()]
    ya = {f["id"] for f in filas}
    for c in visor:
        if c.get("id") in ya:
            continue
        filas.append({
            "id": c["id"], "etiqueta": c.get("label") or c.get("etiqueta") or c["id"],
            "grupo": c.get("grupo") or "—", "organismo": "", "oficial": False,
            "subgrupo": c.get("subgrupo"), "busqueda": c.get("busqueda"), "licencia": None,
            "descripcion": "Capa de imagen (WMS) servida por otro servidor: se pinta, pero no es un "
                           "conjunto de objetos y no entra en los recuentos.",
            "n": None, "kb": None, "fichero": None, "wms": True, "campos": [],
        })
    filas.sort(key=lambda x: (x["grupo"], x.get("subgrupo") or "", x["etiqueta"].lower()))

    html = (PLANTILLA.replace("__DATOS__", json.dumps(filas, ensure_ascii=False, separators=(",", ":")))
                    .replace("__TOTAL__", str(total_obj)))
    print(f"capas: {len(filas)} · campos: {sum(len(f['campos']) for f in filas)} · objetos: {total_obj:,}")
    print(f"tamaño del html: {len(html) / 1024:.0f} KB")
    if probar:
        return 0
    with open(SALIDA, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"escrito {SALIDA} · {time.strftime('%H:%M:%S')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
