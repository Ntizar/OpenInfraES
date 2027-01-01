/* Produccion estimada por planta: NO es un dato medido, es potencia x factor de carga de su
   tecnologia, con el factor del dia calculado desde ENTSO-E A75. Se declara como estimacion. */
const TEC_NOMBRE = { wind:"Eólica terrestre", solar_pv:"Solar fotovoltaica", solar_thermal:"Solar térmica",
  hydro:"Hidro embalse", pumped_hydro:"Hidro bombeo", ccgt:"Gas natural", nuclear:"Nuclear",
  coal:"Carbón" };

function produccionEstimada(p) {
  const mix = window.__mixEntsoe;
  if (!mix || !mix.tecnologias) return null;
  const mw = Number(p.installed_capacity_mw || p.installed_capacity_mw_electra || 0);
  if (!mw) return null;
  const tec = String(p.technology_normalized || "").toLowerCase();
  const nombre = TEC_NOMBRE[tec];
  if (!nombre) return null;
  const t = mix.tecnologias.find(x => x.nombre === nombre && x.factor_carga);
  if (!t) return null;
  const mwh = mw * (t.factor_carga / 100) * 24;
  return { mw, mwh, factor: t.factor_carga, tec: nombre };
}

function bloqueEstimacion(p) {
  const e = produccionEstimada(p);
  if (!e) return "";
  return '<div class="est-prod"><b>' + nf(Math.round(e.mwh)) + ' MWh/día</b> estimados' +
    '<i>' + e.mw.toFixed(1) + ' MW × factor ' + e.factor.toFixed(1) + '% de ' + e.tec +
    ' · no es medida</i></div>';
}





/* ---------------- barra de indicadores ----------------
   CUATRO cifras, las cuatro se pinchan y las cuatro ROTAN. Sigue en pie la regla que se pagó
   cara: un chip no mezcla ventanas temporales (cada etiqueta dice de cuándo a cuándo). La nueva:
   UN CHIP = UN DOMINIO. Antes había demanda, generación y precio —tres de electricidad— más una
   de estado: el visor parecía un tablero de REE aunque dentro tenga agua, clima, trenes y sismos.
   Ahora el pool tiene 6 dominios y en pantalla nunca hay dos del mismo; cada 18 s sale un dominio
   que no esté visible y entra otro. Con la pestaña oculta, el ratón encima o un panel abierto no
   rota, porque nadie lo está mirando. */
function chipKPI(icono, valor, etiqueta, clase, panel, nota) {
  // valor, etiqueta y nota salen de los JSON de datos (REE, OMIE, agregados): van escapados
  return `<button type="button" class="kpi ${esc(clase || "")}" data-panel="${esc(panel)}"><i>${esc(icono)}</i>` +
         `<div><b>${esc(valor)}${nota ? "<u>" + esc(nota) + "</u>" : ""}</b><span>${esc(etiqueta)}</span></div>` +
         `<em>›</em></button>`;
}

/* Los sellos de los JSON van en UTC y las horas de las series en local. Sin forzar la Z,
   "2026-11-23T14:36:29" se lee como hora local y la edad del dato sale negativa o absurda. */
function edadMinutos(iso) {
  if (!iso) return null;
  let t = String(iso).trim();
  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?$/.test(t)) t += "Z";
  const ms = Date.parse(t);
  return isNaN(ms) ? null : Math.round((Date.now() - ms) / 60000);
}
function textoEdad(m) {
  if (m == null) return "";
  if (m < 1) return "ahora mismo";
  if (m < 60) return "hace " + m + " min";
  const h = Math.floor(m / 60), r = m % 60;
  if (h < 24) return "hace " + h + " h" + (r ? " " + r + " min" : "");
  return "hace " + Math.floor(h / 24) + " d";
}
function claseEdad(m) { return m == null ? "" : m > 180 ? "alerta" : m > 45 ? "aviso" : ""; }
/* precios: un decimal siempre ("205,6" y "130,0"), que es como se leen en el mercado */
const nf1 = n => (typeof n === "number" && isFinite(n))
  ? n.toLocaleString("es-ES", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) : n;

/* Renovables con el criterio de REE: se quedan fuera los residuos (no renovables), el bombeo
   (consume más de lo que produce) y el almacenamiento. La lista es la que publica ENTSO-E. */
const RENOVABLES = ["Eólica terrestre", "Eólica marina", "Hidro embalse", "Hidro fluyente",
                    "Solar fotovoltaica", "Solar térmica", "Biomasa", "Geotérmica", "Marina",
                    "Otras renovables"];

let fijos = [];
try {
  const ids = JSON.parse(localStorage.getItem("oi-indicadores"));
  if (Array.isArray(ids)) fijos = ids.slice(0,4);
} catch {}
const preferencias = document.querySelector("#preferencias");
function editarIndicadores() {
  const lista = $("#opciones-kpi");
  lista.replaceChildren();
  for (const x of KPI_POOL) {
    const fila = document.createElement("label");
    const check = document.createElement("input");
    check.type = "checkbox";
    check.value = x.id;
    check.checked = fijos.includes(x.id);
    fila.append(check, x.icono + " " + x.etiqueta);
    lista.append(fila);
  }
  function limite() {
    const n = lista.querySelectorAll(":checked").length;
    lista.querySelectorAll("input").forEach(i => i.disabled = !i.checked && n >= 4);
    $("#guardar-kpi").textContent = n ? "Fijar " + n + " de 4" : "Automático";
  }
  lista.onchange = limite;
  limite();
  $("#memoria").value = localStorage.getItem("oi-mb") || "";
  preferencias.showModal();
}
function guardarIndicadores(ids) {
  const memoria = $("#memoria").value;
  if (memoria !== (localStorage.getItem("oi-mb") || "")) {
    localStorage.setItem("oi-mb", memoria);
    PRESUPUESTO = (Number(memoria) || (MOVIL ? 40 : 160)) * 1048576;
    ajustarMemoria(0);
    aplicarBandaZoom();
    estado();
  }
  fijos = ids;
  localStorage.setItem("oi-indicadores", JSON.stringify(ids));
  KPI_VISIBLES = ids.length ? KPI_POOL.filter(x => ids.includes(x.id)) : reparteIndicadores(KPI_POOL,4);
  pintarBarraKPIs();
  preferencias.close();
}
document.querySelector("#guardar-kpi").onclick = () => guardarIndicadores([...preferencias.querySelectorAll(":checked")].map(x => x.value));
document.querySelector("#auto-kpi").onclick = () => guardarIndicadores([]);
document.querySelector("#cerrar-kpi").onclick = () => preferencias.close();

let KPI_POOL = [], KPI_VISIBLES = [], KPI_PAUSA = false;

const numOK = n => typeof n === "number" && isFinite(n);
const esNum = v => v !== null && v !== undefined && v !== "" && isFinite(Number(v));

/* El pool. Cada indicador declara su dominio, su ventana temporal y de dónde sale; el panel
   genérico (panelIndicador) se construye con esos datos, así que un indicador nuevo no necesita
   ni una línea de HTML. Si un dato falta, el indicador no existe: no hay ceros inventados. */
function indicadores(D) {
  const out = [];
  const vivo = D.vivo || {}, mix = D.mix || {}, omie = D.omie || {},
        agr = D.agr || {}, cat = D.cat || {}, aem = D.aemet || {}, prov = D.prov || {};
  const anade = x => { if (x && x.valor !== null && x.valor !== undefined && x.valor !== "") out.push(x); };
  const edadTxt = iso => {
    const e = edadMinutos(iso);
    return e == null ? "" : e < 1 ? "ahora" : textoEdad(e).replace("hace ", "");
  };

  /* ── electricidad ───────────────────────────────────────────────────────── */
  const dem = (vivo.series || {}).demanda;
  if (dem && esNum(dem.valor)) {
    const e = edadMinutos(vivo.actualizado);
    anade({ id: "demanda", dominio: "energia", panel: "demanda", icono: "◉",
      valor: Math.round(Number(dem.valor)).toLocaleString("es-ES"),
      etiqueta: "MW de demanda · " + (dem.hora || "—"), nota: edadTxt(vivo.actualizado),
      clase: claseEdad(e), ventana: "instante · lectura de las " + (dem.hora || "—") + " (resolución 5 min)",
      detalle: [["Demanda real nacional", nf(Math.round(Number(dem.valor))) + " MW"],
                ["Hora de la lectura", dem.hora || "—"]],
      fuente: "REE · ESIOS" });
  }
  if (mix.total_mwh) {
    const cuartos = Number(mix.cuartos_cubiertos || 0), vent = ventanaMix(mix);
    anade({ id: "mix", dominio: "energia", panel: "mix", icono: "⚡",
      valor: nf(Math.round(mix.total_mwh / 1000)) + " GWh",
      etiqueta: "generado " + vent.ini + "–" + vent.fin, nota: cuartos + "/96",
      ventana: "acumulado del día EN CURSO hasta las " + vent.fin + " (" + cuartos + " de 96 cuartos)",
      detalle: [["Energía generada", nf(Math.round(mix.total_mwh)) + " MWh"],
                ["Ventana cubierta", vent.ini + "–" + vent.fin],
                ["Cuartos publicados", cuartos + " de 96"]],
      fuente: "ENTSO-E · A75 (15 min)" });
  }
  const renov = (mix.tecnologias || []).filter(t => RENOVABLES.indexOf(t.nombre) !== -1);
  if (renov.length && mix.total_mwh) {
    const mwh = renov.reduce((a, t) => a + Number(t.mwh || 0), 0);
    anade({ id: "renovables", dominio: "energia", icono: "♻",
      valor: Math.round(100 * mwh / Number(mix.total_mwh)) + " %",
      etiqueta: "renovable del día generado",
      ventana: "cuota sobre el acumulado hasta las " + (ventanaMix(mix).fin) + " · sin residuos ni bombeo",
      detalle: renov.sort((a, b) => b.pct - a.pct).slice(0, 5)
        .map(t => [t.nombre, nf1(Number(t.pct)) + " %"]),
      fuente: "ENTSO-E · A75" });
  }
  if (omie.media != null) {
    anade({ id: "precio", dominio: "energia", panel: "precio", icono: "€",
      valor: nf1(Number(omie.media)), etiqueta: "€/MWh media del día",
      nota: "mín " + nf1(Number(omie.min)) + " · máx " + nf1(Number(omie.max)),
      ventana: "día completo · subasta diaria de " + (omie.fecha || "hoy") + " (96 cuartos)",
      detalle: [["Media", nf1(Number(omie.media)) + " €/MWh"],
                ["Mínima", nf1(Number(omie.min)) + " €/MWh a las " + (omie.hora_min || "—")],
                ["Máxima", nf1(Number(omie.max)) + " €/MWh a las " + (omie.hora_max || "—")]],
      fuente: "OMIE · mercado diario" });
  }

  /* ── agua ───────────────────────────────────────────────────────────────── */
  if (agr.agua && numOK(Number(agr.agua.pct))) {
    const a = agr.agua, fecha = (a.fecha || "").slice(5).split("-").reverse().join("/");
    anade({ id: "agua", dominio: "agua", icono: "💧",
      valor: nf1(Number(a.pct)) + " %", etiqueta: "agua embalsada · " + nf(a.n) + " embalses",
      nota: fecha ? "parte " + fecha : "",
      ventana: "foto del parte hidrológico" + (a.fecha ? " de " + fecha : ""),
      detalle: [["Embalsado", nf(a.embalsada_hm3) + " hm³"],
                ["Capacidad total", nf(a.capacidad_hm3) + " hm³"],
                ["Embalses con dato", nf(a.n)]],
      fuente: a.fuente || "MITECO" });
  }

  /* ── clima ──────────────────────────────────────────────────────────────── */
  if (agr.clima && numOK(Number(agr.clima.temperatura_media))) {
    const c = agr.clima, cal = c.mas_caliente || {}, fri = c.mas_frio || {};
    anade({ id: "clima", dominio: "clima", icono: "🌡",
      valor: nf1(Number(c.temperatura_media)) + " °C", etiqueta: "media ahora · " + (c.provincias || 52) + " provincias",
      nota: cal.provincia ? cal.provincia + " " + nf1(cal.temperatura) + "°" : "",
      ventana: "instante · modelo de las " + String(c.actualizado || "").slice(11, 16) +
               " (no es estación oficial)",
      detalle: [["Media de las provincias", nf1(Number(c.temperatura_media)) + " °C"],
                ["Más cálida", (cal.provincia || "—") + " · " + nf1(cal.temperatura) + " °C"],
                ["Más fría", (fri.provincia || "—") + " · " + nf1(fri.temperatura) + " °C"]],
      fuente: "Open-Meteo · ICON/GFS (CC BY 4.0)" });
  }
  const feats = prov.features || [];
  if (feats.length && feats.every(f => f.properties?.lluvia_mm != null)) {
    const conLluvia = feats.filter(f => Number(f.properties?.lluvia_mm) > 0).length;
    const vientos = feats.map(f => f.properties?.viento_kmh).filter(v => v != null && isFinite(v)).map(Number);
    const vmax = vientos.length ? Math.max.apply(null, vientos) : null;
    const racha = vmax == null ? null : feats.find(f => Number((f.properties || {}).viento_kmh) === vmax);
    anade({ id: "lluvia", dominio: "clima", icono: "☔",
      valor: conLluvia + (conLluvia === 1 ? " provincia" : " provincias"),
      etiqueta: "con lluvia ahora mismo",
      nota: vmax == null ? "" : "viento máx " + Math.round(vmax) + " km/h",
      ventana: "instante · 52 capitales de provincia modeladas",
      detalle: [["Provincias con lluvia", conLluvia + " de " + feats.length],
                ["Viento máximo", vmax == null ? "—" : Math.round(vmax) + " km/h · " +
                  ((racha && racha.properties.nombre) || "—")]],
      fuente: "Open-Meteo · ICON/GFS (CC BY 4.0)" });
  }

  /* ── riesgo ─────────────────────────────────────────────────────────────── */
  const aemC = contarAemet(aem);
  if (aemC.zonas) {
    const activos = aemC.activos;
    anade({ id: "avisos", dominio: "riesgo", icono: "⚠",
      valor: activos, etiqueta: "avisos AEMET vigentes · " + aemC.zonas + " zonas",
      clase: activos ? "aviso" : "bien",
      ventana: "avisos en vigor en este instante (AEMET, Meteoalerta)",
      detalle: [["Avisos vigentes", activos], ["Zonas con aviso", aemC.zonas],
                ["Avisos en el parte", aemC.total]],
      fuente: "AEMET · Meteoalerta" });
  }
  if (agr.sismos) {
    anade({ id: "sismos", dominio: "riesgo", icono: "◬",
      valor: nf(agr.sismos.n), etiqueta: "sismos en 7 días",
      nota: "máx " + nf1(Number(agr.sismos.max)) + " M",
      ventana: "ventana de los últimos " + (agr.sismos.dias || 7) + " días (acumulativa)",
      detalle: [["Sismos registrados", nf(agr.sismos.n)],
                ["Mayor magnitud", nf1(Number(agr.sismos.max)) + " M"]],
      fuente: agr.sismos.fuente || "EMSC-CSEM" });
  }

  /* ── transporte ─────────────────────────────────────────────────────────── */
  if (agr.trenes) {
    anade({ id: "trenes", dominio: "transporte", icono: "🚆",
      valor: nf(agr.trenes.vehiculos), etiqueta: "vehículos con posición registrada",
      ventana: "instante · posiciones GTFS-Realtime",
      detalle: [["Vehículos con posición", nf(agr.trenes.vehiculos)],
                ["Operadores", (agr.trenes.operadores || []).join(", ") || "—"]],
      fuente: agr.trenes.fuente || "GTFS-Realtime" });
  }
  if (agr.trafico) {
    anade({ id: "trafico", dominio: "transporte", icono: "⛔",
      valor: nf(agr.trafico.activas), etiqueta: "incidencias activas en carretera",
      ventana: "instante · DATEX II de la DGT",
      detalle: [["Incidencias activas", nf(agr.trafico.activas)],
                ["Registros en la capa", nf(agr.trafico.incidencias)]],
      fuente: agr.trafico.fuente || "DGT" });
  }
  if (agr.carburantes) {
    const c = agr.carburantes;
    anade({ id: "carburante", dominio: "transporte", icono: "⛽",
      valor: nf1(Number(c.gasoleo_mediana)) + " €", etiqueta: "gasóleo A · mediana",
      nota: (c.fecha || "Sin fecha") + " · " + nf(c.n) + " surtidores",
      ventana: "Último dato disponible · " + (c.fecha || "sin fecha") + " · MITECO",
      detalle: [["Gasóleo A · mediana", nf1(Number(c.gasoleo_mediana)) + " €/l"],
                ["Gasóleo A · mín/máx", nf1(Number(c.gasoleo_min)) + " – " + nf1(Number(c.gasoleo_max)) + " €/l"],
                ...(c.gasolina_mediana != null
                  ? [["Gasolina 95 · mediana", nf1(Number(c.gasolina_mediana)) + " €/l"],
                     ["Gasolina 95 · mín/máx", nf1(Number(c.gasolina_min)) + " – " + nf1(Number(c.gasolina_max)) + " €/l"]]
                  : []),
                ["Surtidores", nf(c.n) + " con gasóleo" + (c.n_gasolina ? " · " + nf(c.n_gasolina) + " con gasolina" : "")]],
      fuente: c.fuente || "MITECO" });
  }

  /* ── medio ambiente / datos ─────────────────────────────────────────────── */
  /* El catálogo tiene MÁS entradas que capas sirve el visor (hay viejas y de datos que no se
     pintan). Mezclarlas daba dos cifras distintas para lo mismo: 69 arriba y "CAPAS 63" abajo.
     El chip habla de lo que el visitante puede encender; la licencia, del catálogo entero. */
  const capas = capasUnicas(cat.capas);
  /* "objetos" se cuenta por CAPA DEL VISOR, no por entrada del catálogo: capasUnicas deduplica
     capas publicadas en varios sitios y su id es el de la primera clave, así que filtrar por
     id daba 55 donde la barra de abajo dice 63. Dos cifras para lo mismo es un fallo. */
  const catCrudo = cat.capas || {};
  if (capas.length) {
    const pend = Object.values(catCrudo).filter(c => c.licencia?.estado === "pendiente").length;
    anade({ id: "licencias", dominio: "datos", panel: "estado", icono: "⚖",
      valor: pend, etiqueta: pend === 1 ? "capa del catálogo sin licencia evaluada"
                                        : "capas del catálogo sin licencia evaluada",
      clase: pend ? "aviso" : "bien",
      ventana: "estado del catálogo a día de hoy",
      detalle: [["Entradas distintas en el catálogo", capas.length],
                ["Vistas del visor", CAPAS.length],
                ["Sin licencia evaluada", pend]],
      fuente: "catálogo propio (datos/catalogo.json)" });
    const objetos = capas.reduce((a,c)=>a+(Number(c.v.features)||0),0);
    anade({ id: "objetos", dominio: "datos", icono: "◫",
      valor: nf(objetos), etiqueta: "objetos sin alias · " + CAPAS.length + " capas",
      ventana: "objetos declarados en el catálogo, sin repetir alias",
      detalle: [["Objetos", nf(objetos)], ["Capas en el visor", CAPAS.length],
                ["Entradas en el catálogo", Object.keys(catCrudo).length]],
      fuente: "catálogo propio" });
  }
  return out;
}

function barajar(a) {
  const b = a.slice();
  for (let i = b.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    const t = b[i]; b[i] = b[j]; b[j] = t;
  }
  return b;
}

/* Reparte n chips entre dominios distintos. Con 6 dominios y 4 huecos siempre sobra variedad:
   eso es lo que impide que vuelvan a salir tres de electricidad. */
function reparteIndicadores(pool, n) {
  const porDom = {};
  pool.forEach(x => { (porDom[x.dominio] = porDom[x.dominio] || []).push(x); });
  const out = [];
  barajar(Object.keys(porDom)).forEach(d => {
    if (out.length < n) out.push(barajar(porDom[d])[0]);
  });
  if (out.length < n) {
    barajar(pool).forEach(x => {
      if (out.length < n && !out.some(y => y.id === x.id)) out.push(x);
    });
  }
  return out;
}

function nodoKPI(x, entrar) {
  const caja = document.createElement("div");
  caja.innerHTML = chipKPI(x.icono, x.valor, x.etiqueta, x.clase, x.id, x.nota);
  const nodo = caja.firstElementChild;
  if (entrar) nodo.classList.add("entra");
  return nodo;
}

function pintarBarraKPIs() {
  const barra = document.getElementById("kpis");
  if (!barra) return;
  barra.innerHTML = "";
  KPI_VISIBLES.forEach(x => barra.appendChild(nodoKPI(x, false)));
  const editar = document.createElement("button");
  editar.id = "config-kpi";
  editar.title = "Elegir indicadores";
  editar.setAttribute("aria-label", editar.title);
  editar.textContent = "⚙";
  editar.onclick = editarIndicadores;
  barra.append(editar);
}

/* Rota UN chip por un dominio que no esté en pantalla. Si ya están los seis, cambia un chip
   por otro indicador (sin repetir el que se va). Nunca rompe la regla de un dominio por hueco. */
function rotarKPI() {
  if (fijos.length || KPI_PAUSA || document.hidden) return;
  if (KPI_VISIBLES.length < 2 || KPI_POOL.length < 5) return;
  const barra = document.getElementById("kpis");
  if (!barra || document.getElementById("velo-salud").hidden === false) return;   // panel abierto
  const presentes = KPI_VISIBLES.map(x => x.dominio);
  const fuera = KPI_POOL.filter(x => presentes.indexOf(x.dominio) === -1 &&
                                     !KPI_VISIBLES.some(y => y.id === x.id));
  let nuevo, i;
  if (fuera.length) {
    nuevo = fuera[Math.floor(Math.random() * fuera.length)];
    i = Math.floor(Math.random() * KPI_VISIBLES.length);
  } else {
    const otros = KPI_POOL.filter(x => !KPI_VISIBLES.some(y => y.id === x.id));
    if (!otros.length) return;
    nuevo = otros[Math.floor(Math.random() * otros.length)];
    i = KPI_VISIBLES.findIndex(x => x.dominio === nuevo.dominio);
    if (i < 0) i = Math.floor(Math.random() * KPI_VISIBLES.length);
  }
  const viejo = barra.children[i];
  KPI_VISIBLES[i] = nuevo;
  const nodo = nodoKPI(nuevo, true);
  if (viejo) barra.replaceChild(nodo, viejo); else barra.appendChild(nodo);
}

function pintarKPIs() {

  const v = VER_DATOS;
  const pide = f => panelesVisor.json("datos/" + f + "?v=" + v).catch(() => null);
  Promise.all([pide("entsoe_mix.json"), pide("omie_precio.json"), pide("ree_vivo.json"),
               metadatos("catalogo").catch(() => null), pide("agregados.json")])
    .then(([mix, omie, vivo, cat, agr]) => {
      const aemet = {features: (agr?.avisos_zonas || []).map(properties => ({properties}))};
      const prov = {features: (agr?.tiempo_provincias || []).map(properties => ({properties}))};
      window.__cortes = agr?.cortes || {};
      if (ULTIMA_CON_COLOR) actualizarLeyenda();
      window.__KPI = { mix, omie, vivo, aemet, cat, agr, prov };
    });
}

/* ---------------- paneles de los KPIs ----------------
   Un chip que no se puede pinchar es un adorno. Cada panel enseña el dato completo, de donde
   sale, con que resolucion y de cuando, y lo que el chip no cabe a decir. */
function kpiCaja(html) {
  const velo = document.getElementById("velo-salud");
  const cuerpo = document.getElementById("salud-cuerpo");
  if (!velo || !cuerpo) return;
  cuerpo.innerHTML = html;
  velo.hidden = false;
}
function kpiTarjeta(valor, etiqueta, clase) {
  return `<div class="rc ${esc(clase || "")}"><b>${esc(valor)}</b><span>${esc(etiqueta)}</span></div>`;
}
function fhCorta(iso) {
  const d = new Date(iso);
  if (isNaN(d)) return String(iso || "—");
  return d.toLocaleString("es-ES", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

/* Una serie en 150 px de alto, sin ejes: solo la forma y el maximo y el minimo. */
function chispa(puntos, opciones) {
  const o = Object.assign({ ancho: 720, alto: 150, dec: 0, cero: false, unidad: "" }, opciones || {});
  if (!puntos || puntos.length < 2) return "";
  const ys = puntos.map(p => p[1]);
  let min = Math.min.apply(null, ys), max = Math.max.apply(null, ys);
  if (o.cero) min = Math.min(0, min);
  if (max === min) max = min + 1;
  const W = o.ancho, H = o.alto, pad = 18;
  const X = i => pad + i * (W - 2 * pad) / (puntos.length - 1);
  const Y = v => H - pad - (v - min) / (max - min) * (H - 2 * pad);
  const lin = puntos.map((p, i) => (i ? "L" : "M") + X(i).toFixed(1) + "," + Y(p[1]).toFixed(1)).join(" ");
  const area = lin + " L" + X(puntos.length - 1).toFixed(1) + "," + Y(min).toFixed(1) +
               " L" + X(0).toFixed(1) + "," + Y(min).toFixed(1) + " Z";
  const iMax = ys.indexOf(Math.max.apply(null, ys));
  const iMin = ys.indexOf(Math.min.apply(null, ys));
  const fmt = v => v.toLocaleString("es-ES", { maximumFractionDigits: o.dec });
  const marca = (i, dy) => `<circle cx="${X(i).toFixed(1)}" cy="${Y(ys[i]).toFixed(1)}" r="3" fill="#22d3ee"/>` +
    `<text x="${X(i).toFixed(1)}" y="${(Y(ys[i]) + dy).toFixed(1)}" fill="#93a9bd" font-size="10" ` +
    `text-anchor="middle" font-family="ui-monospace,Consolas,monospace">${fmt(ys[i])}</text>`;
  const rot = [[0, "start"], [Math.round((puntos.length - 1) / 2), "middle"], [puntos.length - 1, "end"]]
    .map(([i, an]) => `<text x="${X(i).toFixed(1)}" y="${H - 3}" fill="#63788c" font-size="9.6" ` +
      `text-anchor="${an}">${esc(puntos[i][0])}</text>`).join("");
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="serie del día" ` +
    `style="margin:2px 0 10px;display:block">` +
    `<path d="${area}" fill="rgba(34,211,238,.12)"/>` +
    `<path d="${lin}" fill="none" stroke="#22d3ee" stroke-width="1.8"/>` +
    marca(iMax, -7) + marca(iMin, -7) + rot + "</svg>";
}

const FRONTERAS = [["francia", "Francia"], ["portugal", "Portugal"],
                   ["marruecos", "Marruecos"], ["andorra", "Andorra"]];

function panelDemanda() {
  const D = window.__KPI || {}, v = D.vivo || {}, s = v.series || {}, e = v.estado || {};
  const d = s.demanda || {};
  const serie = (d.serie || []).filter(x => x && x.length === 2 && isFinite(Number(x[1])))
    .map(x => [String(x[0]), Number(x[1])]);
  const edad = edadMinutos(v.actualizado);
  const co2 = e.co2 != null ? Number(e.co2) : null;
  // El saldo real es 2043 (T.Real, el mismo minuto que la demanda y el bombeo). La suma de las
  // fronteras 2068-2076 es el PROGRAMA P48 y no tiene por qué coincidir: se publica aparte y se
  // dice que es programa, para que nadie reste una contra otra.
  const saldoReal = e.intercambios != null ? Number(e.intercambios) : null;
  let saldo = 0;
  const filas = FRONTERAS.map(([k, n]) => {
    const val = Number(e["exp_" + k] || 0) + Number(e["imp_" + k] || 0);
    saldo += val;
    const txt = val === 0 ? "0" : (val > 0 ? "+" : "−") + Math.abs(val).toLocaleString("es-ES");
    const que = val > 0 ? "importa" : val < 0 ? "exporta" : "sin flujo";
    return `<tr><td>${n}</td><td class="n">${txt} MW</td>` +
           `<td style="color:var(--suave);font-size:10.6px">${que}</td></tr>`;
  }).join("");
  const bombeo = Math.abs(Number(e.bombeo_cons || 0));      // ESIOS lo da en negativo
  const turbinado = Number(e.bombeo_turb || 0);
  const neto = turbinado - bombeo;                            // negativo = consume más de lo que turbina
  let h = `<h3>Demanda eléctrica</h3><div class="sb">REE · ESIOS · resolución de 5 minutos · ` +
    `${esc(v.fecha || "")} · descargado ${textoEdad(edad)}</div>` +
    `<div class="resumen">` +
    kpiTarjeta((d.valor ? Math.round(Number(d.valor)).toLocaleString("es-ES") : "—") + " MW", "demanda nacional " + (d.hora || "")) +
    (co2 != null ? kpiTarjeta(Math.round(co2 * 1000) + " g", "CO₂ por kWh") : "") +
    kpiTarjeta((neto < 0 ? "−" : "+") + Math.abs(Math.round(neto)).toLocaleString("es-ES") + " MW",
      "bombeo neto · consume " + Math.round(bombeo).toLocaleString("es-ES") +
      " · turbina " + Math.round(turbinado).toLocaleString("es-ES")) +
    kpiTarjeta(((saldoReal != null ? saldoReal : saldo) ? ((saldoReal != null ? saldoReal : saldo) > 0 ? "+" : "−") +
      Math.abs(saldoReal != null ? saldoReal : saldo).toLocaleString("es-ES") : "0") + " MW",
      "saldo internacional real" + (d.hora ? " · " + d.hora : "")) +
    `</div>`;
  if (serie.length > 1) h += chispa(serie, { dec: 0, unidad: "MW" });
  h += `<h4 class="sec">Intercambios con los vecinos <span>· programa P48 · negativo = España exporta</span></h4>` +
    `<table><thead><tr><th>frontera</th><th style="text-align:right">saldo</th><th>flujo</th></tr></thead>` +
    `<tbody>${filas}</tbody></table>` +
    `<p class="nota-kpi">Todo esto sale de ESIOS·REE, con resolución de 5 minutos. El saldo de arriba es ` +
    `la medida real (indicador 2043), al mismo minuto que la demanda y el bombeo; la tabla es el ` +
    `<b>programa</b> por frontera (P48), que es otra cosa y por eso no suma lo mismo. Signo de ESIOS: ` +
    `negativo = España exporta.</p>`;
  kpiCaja(h);
}

/* La ventana real del mix. ENTSO-E publica por día UTC, así que en invierno la serie empieza a
   la 01:00 local: 70 cuartos y «hasta las 18:15» no cuadraban con un día desde las 00:00, y no era
   un error de suma sino que falta la primera hora. Se calcula la ventana y se publica tal cual. */
function ventanaMix(m) {
  const cuartos = Number((m && m.cuartos_cubiertos) || 0);
  const fin = String((m && m.hora_ultimo) || "");
  const p = fin.split(":");
  const hhmm = n => {
    n = ((Math.round(n) % 1440) + 1440) % 1440;
    return String(Math.floor(n / 60)).padStart(2, "0") + ":" + String(n % 60).padStart(2, "0");
  };
  if (cuartos < 1 || p.length !== 2) return { ini: "—", fin: fin || "—", horas: cuartos * 0.25 };
  const min = Number(p[0]) * 60 + Number(p[1]);   // inicio del último cuarto publicado
  return { ini: hhmm(min - (cuartos - 1) * 15), fin: hhmm(min + 15), horas: cuartos * 0.25 };
}

function panelMix() {
  const D = window.__KPI || {}, m = D.mix || {};
  const techs = (m.tecnologias || []).filter(t => Number(t.mwh) > 0)
    .sort((a, b) => Number(b.mwh) - Number(a.mwh));
  const cuartos = Number(m.cuartos_cubiertos || 0);
  const vent = ventanaMix(m), horas = vent.horas;
  const total = Number(m.total_mwh || 0);
  const proy = cuartos ? total * 96 / cuartos : 0;
  const maxp = Math.max.apply(null, techs.map(t => Number(t.pct) || 0).concat([1]));
  const filas = techs.map(t => `<tr><td>${esc(t.nombre)}</td>` +
    `<td class="barra-celda"><span class="barra-mix" style="width:${(Number(t.pct) / maxp * 100).toFixed(1)}%"></span></td>` +
    `<td class="n">${nf(Number(t.pct))} %</td><td class="n">${nf(Math.round(Number(t.mwh)))}</td>` +
    `<td class="n">${nf(Math.round(Number(t.ultimo_mw)))}</td></tr>`).join("");
  let h = `<h3>Generación del día en curso</h3><div class="sb">ENTSO-E · A75 actual generation per ` +
    `production type · cuartos de hora · ${esc(m.fecha || "")}</div>` +
    `<div class="aviso-caja"><b>El día no ha terminado, y no empieza a las 00:00.</b> La ventana que ` +
    `trae ENTSO-E va de las <b>${vent.ini}</b> a las <b>${vent.fin}</b> (${cuartos} de 96 cuartos, ` +
    `${nf(horas)} h): publica por día UTC, así que en invierno falta la primera hora local. Al ritmo de ` +
    `hoy saldrían <b>${nf(Math.round(proy / 1000))} GWh</b> en el día completo; los ` +
    `${nf(Math.round(total / 1000))} GWh de arriba son lo generado en esa ventana, no el total del día.</div>` +
    `<div class="resumen">` +
    kpiTarjeta(nf(Math.round(total / 1000)) + " GWh", "acumulado " + vent.ini + "–" + vent.fin) +
    kpiTarjeta(techs.length, "tecnologías generando") +
    kpiTarjeta(nf(horas) + " h", vent.ini + " a " + vent.fin) +
    `</div>` +
    `<table><thead><tr><th>tecnología</th><th></th><th style="text-align:right">cuota</th>` +
    `<th style="text-align:right">MWh</th><th style="text-align:right">MW último cuarto</th></tr></thead>` +
    `<tbody>${filas}</tbody></table>` +
    `<p class="nota-kpi">El consumo de bombeo (${nf(m.consumo_total_mwh || 0)} MWh) va aparte y NO se ` +
    `resta de la generación: ESIOS lo publica en negativo y sumarlo con la turbinación convertiría ` +
    `consumo en producción. Los porcentajes son de este acumulado; el panel de REE da los del día ` +
    `anterior completo, por eso no coinciden.</p>`;
  kpiCaja(h);
}

function panelPrecio() {
  const D = window.__KPI || {}, o = D.omie || {};
  const hs = (o.horas || []).filter(x => x.es != null)
    .map(x => [x.hora + ":" + String(x.minuto || 0).padStart(2, "0"), Number(x.es)]);
  const filas = (o.horas || []).filter(x => x.es != null).map(x =>
    `<tr><td>${esc(String(x.hora).padStart(2, "0"))}:${String(x.minuto || 0).padStart(2, "0")}</td>` +
    `<td class="n">${nf(Number(x.es))} €/MWh</td></tr>`).join("");
  let h = `<h3>Precio del mercado diario</h3><div class="sb">OMIE · subasta marginalista ` +
    `MARGINALPDBC · 96 cuartos de 15 minutos · ${esc(o.fecha || "")}</div>` +
    `<div class="resumen">` +
    kpiTarjeta(nf1(Number(o.media)) + " €", "media del día") +
    kpiTarjeta(nf1(Number(o.min)) + " €", "mínimo · " + (o.hora_min || "")) +
    kpiTarjeta(nf1(Number(o.max)) + " €", "máximo · " + (o.hora_max || "")) +
    `</div>` +
    chispa(hs, { dec: 1, unidad: "€/MWh" }) +
    `<table><thead><tr><th>hora</th><th style="text-align:right">precio</th></tr></thead>` +
    `<tbody>${filas}</tbody></table>` +
    `<p class="nota-kpi">El mercado diario pasó a resolución de 15 minutos: las 96 filas del fichero ` +
    `son 96 cuartos, no 96 horas. La media es de los 96 cuartos y coincide con la que publica REE ` +
    `para el día completo.</p>`;
  kpiCaja(h);
}

/* Dos ids del catálogo pueden ser el mismo fichero (alias del visor): sin agrupar, el mismo
   problema se cuenta dos veces y el chip dice 5 donde hay 4. */
function capasUnicas(cat) {
  const g = new Map();
  Object.keys(cat || {}).forEach(k => {
    const v = cat[k];
    const clave = v.alias_de && Object.hasOwn(cat, v.alias_de) ? v.alias_de : k;
    if (!g.has(clave)) g.set(clave, { id: clave, v: cat[clave], alias: [] });
    if (k !== clave) g.get(clave).alias.push(k);
  });
  return Array.from(g.values());
}

function contarAemet(aemet) {
  const f = (aemet && aemet.features) || [];
  const ahora = Date.now();
  let total = 0, activos = 0, desde = null;
  f.forEach(z => (z.properties.avisos || []).forEach(a => {
    total += 1;
    const t0 = Date.parse(a.desde), t1 = Date.parse(a.hasta);
    if (!isNaN(t0) && !isNaN(t1) && ahora >= t0 && ahora <= t1) activos += 1;
    if (!isNaN(t0) && (desde === null || t0 < desde)) desde = t0;
  }));
  return { zonas: f.length, total: total, activos: activos, desde: desde };
}

function panelEstado() {
  const D = window.__KPI || {};
  const cat = (D.cat || window.CATALOGO || {}).capas || {};
  const capas = capasUnicas(cat);
  const registros = Object.keys(cat).length;
  const pend = capas.filter(c => (c.v.licencia || {}).estado === "pendiente");
  const sinRefresco = capas.filter(c => {
    const m = edadMinutos(c.v.fecha_descarga);
    return m != null && m * 60 > Number(c.v.ttl_segundos || 0);
  });
  const viejas = capas.filter(c => c.v.edad_dias != null && c.v.modo !== "vivo" &&
    c.v.edad_dias * 86400 > Number(c.v.ttl_segundos || 0));
  const aem = contarAemet(D.aemet);

  const filaCapa = c => {
    const v = c.v, lic = v.licencia || {};
    let chip, por;
    if (lic.estado === "pendiente") {
      chip = '<span class="chip aviso">licencia sin evaluar</span>';
      por = "No se sabe bajo qué condiciones se puede reutilizar: no se expone en un MCP público.";
    } else if (sinRefresco.indexOf(c) !== -1) {
      chip = '<span class="chip vacia">sin refrescar</span>';
      por = "El fichero no se ha vuelto a descargar dentro de su TTL de " +
        nf(Math.round(Number(v.ttl_segundos || 0) / 86400 * 10) / 10) + " días.";
    } else {
      chip = '<span class="chip info">dato de origen antiguo</span>';
      por = "Se descarga cada ciclo, pero la fuente no publica nada más nuevo desde el " +
        esc(v.fecha_dato || "—") + ". No es un fallo del visor: es lo que hay en el origen.";
    }
    const extra = c.alias.length ? " · se repite como " + esc(c.alias.join(", ")) : "";
    return `<tr><td><b>${esc(v.titulo || c.id)}</b><span class="sub-aviso">${esc(v.organismo || "—")} · ` +
      `${esc(v.modo || "foto")} · ${nf(v.features || 0)} objetos${extra}</span></td>` +
      `<td>${chip}<span class="sub-aviso">${por}</span></td>` +
      `<td class="n" style="font-size:10.6px;color:var(--suave)">${esc(v.fecha_dato || "—")}` +
      `<span class="sub-aviso">descarga ${esc(String(v.fecha_descarga || "—").slice(0, 10))}</span></td></tr>`;
  };
  const problemas = pend.concat(viejas).filter((c, i, a) => a.indexOf(c) === i);
  const avisos = [];
  ((D.aemet && D.aemet.features) || []).forEach(z => {
    const p = z.properties || {};
    (p.avisos || []).forEach(a => avisos.push({ z: p, a: a }));
  });
  const nivelChip = n => n === 3 ? '<span class="chip vacia">rojo</span>'
    : n === 2 ? '<span class="chip aviso">naranja</span>'
    : '<span class="chip aviso">amarillo</span>';
  const filasAemet = avisos.map(x => `<tr>` +
    `<td><b>${esc(x.z.zona || "—")}</b><span class="sub-aviso">${esc(x.z.provincia || "")} · ${esc(x.z.codigo || "")}</span></td>` +
    `<td>${esc(x.a.fenomeno || "—")} ${nivelChip(Number(x.a.nivel))}` +
    `<span class="sub-aviso">${esc(x.a.descripcion || "")}</span></td>` +
    `<td class="n" style="font-size:10.6px">${esc(fhCorta(x.a.desde))}<span class="sub-aviso">→ ${esc(fhCorta(x.a.hasta))}</span></td>` +
    `<td class="n" style="font-size:10.6px">${esc(x.a.probabilidad || "—")}</td></tr>`).join("");

  let h = `<h3>Estado de los datos</h3><div class="sb">Lo que puede estar mal en el catálogo y los ` +
    `avisos de AEMET, uno por uno.</div>` +
    `<div class="resumen">` +
    kpiTarjeta(capas.length, "capas distintas", "") +
    kpiTarjeta(pend.length, "sin licencia evaluada", pend.length ? "mal" : "bien") +
    kpiTarjeta(sinRefresco.length, "sin refrescar", sinRefresco.length ? "mal" : "bien") +
    kpiTarjeta(viejas.length, "con dato de origen antiguo", "") +
    kpiTarjeta(aem.zonas, "zonas con aviso AEMET", aem.zonas ? "aviso" : "bien") +
    `</div>`;

  if (aem.total) {
    const cuando = aem.activos
      ? `<b>${aem.activos} de ${aem.total} avisos están activos ahora mismo</b>`
      : `<b>Ninguno activo todavía</b> (${aem.total} avisos previstos, el primero entra el ` +
        `${fhCorta(aem.desde)})`;
    h += `<h4 class="sec">Avisos de AEMET <span>· ${aem.total} avisos en ${aem.zonas} zonas</span>` +
      ` <button type="button" class="ir" data-capa-ir="aemet-zonas">ver en el mapa</button></h4>` +
      `<div class="aviso-caja">${cuando}. AEMET publica la predicción de avisos con hasta dos días ` +
      `de antelación: la capa del mapa enseña las zonas, pero «activo» y «previsto» no son lo mismo.</div>` +
      `<table><thead><tr><th>zona</th><th>fenómeno</th><th style="text-align:right">ventana</th>` +
      `<th style="text-align:right">probabilidad</th></tr></thead><tbody>${filasAemet}</tbody></table>`;
  } else {
    h += `<h4 class="sec">Avisos de AEMET <span>· ninguno publicado</span></h4>` +
      `<p class="nota-kpi">La capa está vacía porque AEMET no tiene avisos: una capa vacía aquí es un dato, no un fallo.</p>`;
  }

  h += `<h4 class="sec">Capas que pueden estar mal <span>· ${problemas.length} de ${capas.length}` +
    ` (${registros} registros, ${registros - capas.length} alias del mismo fichero)</span></h4>` +
    `<table><thead><tr><th>capa</th><th>qué le pasa</th><th style="text-align:right">dato / descarga</th></tr></thead>` +
    `<tbody>${problemas.map(filaCapa).join("") || "<tr><td>Ninguna: todas con licencia evaluada y refrescadas.</td></tr>"}</tbody></table>` +
    `<p class="nota-kpi">«Dato de origen antiguo» no es un error: la infraestructura cambia despacio y el ` +
    `organismo publica de vez en cuando; el visor lo vuelve a descargar en cada ciclo. Lo que sí sería ` +
    `un fallo es «sin refrescar» (ahora ${sinRefresco.length === 0 ? "ninguna" : sinRefresco.length + " capa" + (sinRefresco.length === 1 ? "" : "s")}): ` +
    `el fichero lleva más tiempo del que declara su TTL sin volver a bajarse, y entonces el número que ` +
    `enseña el mapa ya no es el de hoy. Para capas vacías y errores de JavaScript está el botón <b>⚕ Salud</b>.</p>`;
  kpiCaja(h);
}

function panelKPI(tipo) {
  if (tipo === "demanda") return panelDemanda();
  if (tipo === "mix") return panelMix();
  if (tipo === "precio") return panelPrecio();
  if (tipo === "estado") return panelEstado();
  const x = KPI_POOL.filter(y => y.id === tipo)[0];
  if (x) panelIndicador(x);
}

/* Panel de un indicador del pool que no tiene panel propio: el chip ya declara dominio, ventana
   y fuente, así que la ficha se construye con eso. Un chip sin panel no se pinta (el click del
   contenedor busca data-panel y si no hay indicador, no abre nada). */
function panelIndicador(x) {
  const corto = x.etiqueta.split(" · ")[0];
  const titulo = corto.charAt(0).toUpperCase() + corto.slice(1);
  let h = `<h3>${esc(x.icono)} ${esc(titulo)}</h3>` +
          `<div class="sb">${esc(x.ventana || "sin ventana declarada")}</div>` +
          `<div class="resumen">${kpiTarjeta(x.valor, x.etiqueta, x.clase)}</div>`;
  if (x.detalle && x.detalle.length) {
    h += `<table><tbody>` + x.detalle.map(f =>
      `<tr><th>${esc(f[0])}</th><td class="n">${esc(f[1])}</td></tr>`).join("") + `</tbody></table>`;
  }
  h += `<p class="nota-kpi">Fuente: <b>${esc(x.fuente || "—")}</b>. ` +
       `Esta cifra rota en la barra de arriba: un chip por dominio, para que el visor no parezca ` +
       `solo un tablero eléctrico.</p>`;
  kpiCaja(h);
}
