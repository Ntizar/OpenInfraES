/* ---------------- códigos postales ----------------
   Tabla local (datos/cp_municipios.json): CP → [cod_ine, municipio, provincia, población, año].
   Cobertura parcial y declarada en su recibo; el visor no la da por completa. */
let CP_TABLA = null;
async function tablaCP() {
  if (!CP_TABLA) CP_TABLA = (await metadatos("cp_municipios")).cps || {};
  return CP_TABLA;
}

/* ---------------- buscador ---------------- */
const cajaQ = $("#q"), cajaR = $("#resultados");

/* Direcciones por CartoCiudad (IGN). Sin clave y con CORS abierto, así que se llama desde el
   navegador: el buscador sabía de capas y de códigos postales, pero «Calle Mayor 1» era
   «sin resultados». Se pide solo cuando las capas no dan nada, para no gastar consultas. */
const capaBusqueda = L.layerGroup();
const RE_DIRECCION = /\b(calle|cl|avenida|avda|av|plaza|pl|paseo|camino|ronda|traves[ií]a|ctra|carretera|gran v[ií]a|v[ií]a|r[uú]a|carrer|kalea|pol[ií]gono|urbanizaci[oó]n)\b|\d/;
async function buscarDirecciones(t, token) {
  if (!RE_DIRECCION.test(t) && t.length < 3) {
    cajaR.classList.add("on");
    cajaR.innerHTML = '<div style="color:var(--tenue)">Sin resultados en las capas cargadas</div>';
    return;
  }
  cajaR.innerHTML = '<div style="color:var(--tenue)">Buscando direcciones…</div>';
  cajaR.classList.add("on");
  try {
    const r = await fetch("https://www.cartociudad.es/geocoder/api/geocoder/candidates?q=" +
                          encodeURIComponent(t),{signal:AbortSignal.timeout(12000)});
    if (cajaQ.value.trim().toLowerCase() !== token) return;   // respuesta que llega tarde
    const d = await r.json();
    if (cajaQ.value.trim().toLowerCase() !== token) return;
    const orden = { portal: 0, via: 1, municipio: 2, poblacion: 3 };
    const hit = (d || []).filter(x => x.lat && x.lng)
      .sort((a, b) => (orden[a.type] ?? 5) - (orden[b.type] ?? 5)).slice(0, 6);
    if (!hit.length) {
      cajaR.innerHTML = '<div style="color:var(--tenue)">Ni en las capas ni en el callejero: «' + esc(t) + '»</div>';
      return;
    }
    cajaR.innerHTML = hit.map((x, i) =>
      `<div data-dir="${i}">${esc(x.address || x.poblacion || "")}<span>${esc(x.muni || "")}` +
      `${x.postalCode ? " · CP " + esc(x.postalCode) : ""}${x.type ? " · " + esc(x.type) : ""}</span></div>`).join("")
      + '<div style="color:var(--tenue);padding:6px 10px;font-size:11px">Callejero: CartoCiudad · IGN</div>';
    cajaR.classList.add("on");
    cajaR.querySelectorAll("[data-dir]").forEach(el => el.addEventListener("click", () => {
      const x = hit[+el.dataset.dir];
      capaBusqueda.clearLayers().addTo(mapa);
      L.circleMarker([x.lat, x.lng], { radius: 9, color: "#22d3ee", weight: 2, fillOpacity: .2 })
        .addTo(capaBusqueda)
        .bindPopup(esc(x.address || "") + (x.postalCode ? " · CP " + esc(x.postalCode) : "")).openPopup();
      mapa.setView([x.lat, x.lng], x.type === "municipio" ? 11 : 17);
      cajaR.classList.remove("on");
      cajaQ.value = "";
    }));
  } catch (e) {
    if (cajaQ.value.trim().toLowerCase() !== token) return;
    cajaR.innerHTML = '<div style="color:var(--tenue)">El callejero del IGN no responde ahora mismo</div>';
  }
}

function ocultarResultados() {
  cajaR.classList.remove("on");
  cajaQ.value = "";
  clearTimeout(temporizador);
}
cajaQ.addEventListener("keydown", e => {
  if (e.key === "Escape") ocultarResultados();
  if (e.key === "Enter" && cajaR.classList.contains("on")) {
    cajaR.querySelector("[data-dir],[data-hit],[data-cp],[data-mun]")?.click();
  }
});
cajaR.addEventListener("click", e => {
  if (e.target.closest("[data-dir],[data-hit],[data-cp],[data-mun]")) plegarHud(false);
});
let temporizador = null;
cajaQ.addEventListener("input", () => {
  clearTimeout(temporizador);
  cajaR.classList.remove("on");
  cajaR.style.top = (cajaQ.getBoundingClientRect().bottom - $("#hud").getBoundingClientRect().top + 3) + "px";
  temporizador = setTimeout(async () => {
    const t = cajaQ.value.trim().toLowerCase();
    if (t.length < 2) { cajaR.classList.remove("on"); cajaR.innerHTML = ""; return; }
    const codigo=t.match(/^ine[ :]*(\d{5})$/);
    if(codigo){
      const local=await datosLocales();
      if(cajaQ.value.trim().toLowerCase()!==t)return;
      const m=local?.municipios?.[codigo[1]];
      cajaR.replaceChildren();
      cajaR.classList.add("on");
      if(!m){
        cajaR.textContent=local?"Código INE sin municipio en la tabla.":"No se pudo consultar la tabla municipal.";
        return;
      }
      const b=document.createElement("button");
      b.type="button";b.dataset.mun=codigo[1];
      b.style.cssText="min-height:44px;width:100%;text-align:left;color:inherit;background:inherit";
      b.textContent=m[0]+" · "+m[1]+" · INE "+codigo[1];
      b.onclick=()=>{ocultarResultados();irAMunicipio(codigo[1]);};
      cajaR.append(b);
      return;
    }
    // un CP de 5 cifras no se busca por texto: se resuelve a su municipio
    if (/^[0-5][0-9]{4}$/.test(t) ) {
      try { await tablaCP(); }
      catch {
        if (cajaQ.value.trim() === t) {
          cajaR.textContent = "No se pudo cargar la tabla postal. Vuelve a intentarlo.";
          cajaR.classList.add("on");
        }
        return;
      }
      if (cajaQ.value.trim() !== t) return;
      const m = CP_TABLA[t] || [];
      cajaR.innerHTML = m.length
        ? m.map((x, i) => `<div data-cp="${i}">${esc(x[1])}${i === 0 ? "" : " <em>(también)</em>"}` +
            `<span>CP ${esc(t)} · ${esc(x[2] || "")}${x[5] ? " · " + nf(x[5]) + " direcciones" : ""}</span></div>`).join("")
          + (m.length > 1 ? `<div style="color:var(--tenue);padding:6px 10px">Este CP está en ${m.length} municipios: el principal es ${esc(m[0][1])}</div>` : "")
        : `<div style="color:var(--tenue)">CP ${esc(t)} no está en la tabla (cobertura parcial)</div>`;
      const agua = document.createElement("button");
      agua.type = "button";
      agua.style.cssText = "width:100%;padding:12px;background:inherit;color:inherit;text-align:left;cursor:pointer";
      agua.textContent = "Inundaciones · punto de referencia del CP " + t;
      cajaR.prepend(agua);
      agua.onclick = async () => {
        agua.disabled = true;
        agua.textContent = "Localizando CP…";
        try {
          const r = await fetch("https://www.cartociudad.es/geocoder/api/geocoder/find?id=" + t + "&type=Codpost",
            {signal:AbortSignal.timeout(10000)});
          const x = await r.json();
          if (!agua.isConnected || cajaQ.value.trim() !== t || !cajaR.classList.contains("on")) return;
          if (x.postalCode !== t || !(x.lat>=27 && x.lat<=44 && x.lng>=-19 && x.lng<=5)) throw Error();
          cajaR.classList.remove("on");
          mapa.setView([x.lat,x.lng],15);
          activarModoPunto(false);
          consultaPunto(+x.lat,+x.lng,1,t);
        } catch {
          agua.disabled = false;
          agua.textContent = "CP no localizado · Reintentar";
        }
      };
      cajaR.classList.add("on");
      cajaR.querySelectorAll("[data-cp]").forEach(d => d.addEventListener("click", () => {
        const x = m[+d.dataset.cp];
        cajaR.classList.remove("on"); cajaQ.value = "";
        irAMunicipio(x[0], x[1], x[2], x[3], x[4], t);
      }));
      return;
    }
    const local=await datosLocales();
    if(cajaQ.value.trim().toLowerCase()!==t) return;
    const textoMun=sinTildes(t).replace(/^(municipio de |ciudad de )| ciudad$/g,"");
    const provincia=textoMun.match(/^provincia(?: de|:)? +(.+)$/);
    const candidatos=Object.entries(local?.municipios||{}).filter(([cod,m])=>provincia?
      (sinTildes(m[1]||"").startsWith(provincia[1])||cod.slice(0,2)===provincia[1]):sinTildes(m[0]).startsWith(textoMun))
      .sort((a,b)=>Number(sinTildes(b[1][0])===textoMun)-Number(sinTildes(a[1][0])===textoMun)||b[1][2]-a[1][2]).slice(0,provincia?15:4);
    const vistos = new Set();
    const hits = [], terminos = sinTildes(t).split(/\s+/);
    for (const it of INDICE) {
      if (vistos.has(it.nombre + it.capa)) continue;
      // se busca también por el nombre normalizado (sin acentos ni artículos): «aguilas» encuentra
      // «Águilas» y «Coruna» encuentra «A Coruña», que es como la gente escribe
      const tn = it.busqueda ??= sinTildes(it.nombre + " " + (it.alias || ""));
      if (terminos.every(p => tn.includes(p))) {
        vistos.add(it.nombre + it.capa);
        hits.push(it);
        if (hits.length >= 9) break;
      }
    }
    cajaR.innerHTML = hits.length ? hits.map((h, i) =>
      `<div data-hit="${i}">${esc(h.nombre)}<span>${esc(h.capa)}</span></div>`).join("")
      : '<div style="color:var(--tenue)">Sin resultados en las capas cargadas…</div>';
    // nada en las capas: se prueba el geocodificador del IGN, que sí sabe de calles y portales
    if (!hits.length && !candidatos.length) { buscarDirecciones(t, t); return; }
    if(candidatos.length){
      if(!hits.length) cajaR.innerHTML="";
      cajaR.insertAdjacentHTML("afterbegin",candidatos.map(([cod,m])=>
        `<div data-mun="${cod}">${esc(m[0])}<span>INE ${esc(cod)} · ${esc(m[1])} · ${nf(m[2])} hab.${local.consumos[cod]?" · Consumos":""}</span></div>`).join(""));
      cajaR.querySelectorAll("[data-mun]").forEach(el=>el.onclick=()=>{
        cajaQ.value=""; cajaR.classList.remove("on"); irAMunicipio(el.dataset.mun);
      });
    }
    cajaR.classList.add("on");
    cajaR.querySelectorAll("[data-hit]").forEach(d => {
      d.addEventListener("click", () => {
        const h = hits[+d.dataset.hit];
        const def = CAPAS.find(x => x.id === h.capa);
        mapa.setView([h.lat, h.lng], Math.max(mapa.getZoom(), 11));
        setTimeout(() => abrirFicha(h.props, def, [h.lat, h.lng]), 260);
        cajaR.classList.remove("on");
      });
    });
  }, 140);
});

