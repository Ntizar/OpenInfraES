/* seguridad.js — el escapado de HTML del proyecto, en UN solo sitio.
   Lo cargan index.html y transporte.html ANTES de su script propio.
   Regla: todo valor que venga de DATOS (properties de un GeoJSON, un texto de fuentes.json, una
   API, el GTFS) pasa por esc() al construir el HTML: una vez y en el borde. Escapar en origen y
   otra vez aquí imprimiría «&amp;lt;» en la ficha. */
const ESC_ENT = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
function esc(v) {
  if (v === null || v === undefined) return "";
  return String(v).replace(/[&<>"']/g, ch => ESC_ENT[ch]);
}

/* URL para un atributo href/src: http(s), mailto, data:image o ruta relativa. Cualquier otro
   esquema (`javascript:`, `vbscript:`, `data:text/html`) devuelve "" y el enlace no se pinta.
   El chequeo quita espacios y caracteres de control, que el navegador ignora al leer el esquema:
   «java<tab>script:» llega al motor como javascript:. */
function urlSegura(u) {
  const crudo = String(u == null ? "" : u).trim();
  const t = crudo.replace(/[\u0000-\u0020\u007f]+/g, "");
  if (!t) return "";
  const m = t.match(/^([a-z][a-z0-9+.-]*):/i);
  if (m) {
    const esq = m[1].toLowerCase();
    const vale = esq === "http" || esq === "https" || esq === "mailto" ||
                 (esq === "data" && /^data:image\//i.test(t));
    if (!vale) return "";
  }
  return esc(crudo);
}

/* Un color no se escapa (rompería el CSS): se VALIDA. Vale un #hex, un rgb()/hsl() numérico o un
   nombre CSS; lo que no encaje cae al color por defecto de la capa. */
function colorSeguro(v, porDefecto) {
  const t = String(v == null ? "" : v).trim();
  if (/^#[0-9a-f]{3,8}$/i.test(t)) return t;
  if (/^(rgb|rgba|hsl|hsla)\(\s*[0-9.,%\s/]+\)$/i.test(t)) return t;
  if (/^[a-z]{3,24}$/i.test(t)) return t;
  return porDefecto || "";
}

/* El asistente devuelve HTML ya redactado (tablas, negritas). No es un dato de GeoJSON, así que
   no se escapa —se rompería la ficha—: se limpia. Fuera script/iframe/objeto, fuera atributos
   `on*` y cualquier href/src que no pase urlSegura. */
function saneaHtml(html) {
  const tpl = document.createElement("template");
  tpl.innerHTML = String(html == null ? "" : html);
  tpl.content.querySelectorAll("script,style,iframe,object,embed,link,meta,form,base").forEach(n => n.remove());
  tpl.content.querySelectorAll("*").forEach(n => {
    for (const a of Array.from(n.attributes)) {
      const nom = a.name.toLowerCase();
      if (nom === "srcset") { n.removeAttribute(a.name); continue; }
      if (nom.startsWith("on") || nom === "srcdoc" || nom === "formaction") { n.removeAttribute(a.name); continue; }
      if (nom === "href" || nom === "src" || nom === "xlink:href" || nom === "action") {
        if (!urlSegura(a.value)) n.removeAttribute(a.name);
      }
      if (nom === "style" && /[<>]|expression|url\(/i.test(a.value)) n.removeAttribute(a.name);
    }
  });
  return tpl.innerHTML;
}
