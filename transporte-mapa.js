// transporte-mapa.js — todo el transporte del NAP dentro del mapa de siempre.
//
// 207.943 paradas y 31.970 rutas no caben en GeoJSON (×3,9 de heap), así que van como teselas
// vectoriales PMTiles dibujadas en canvas sobre Leaflet con protomaps-leaflet. Se descarga solo
// lo que se ve; a zoom de país no se pide nada.
//
// Los modos NO son una propiedad `modo`: el empaquetador del pipeline escribe `tipo` en
// castellano (Autobús, Ferroviario, Metro, Tranvía, Marítimo, Aéreo). Buscando `modo` todo caía
// al color por defecto y la red parecía solo de autobuses.
//
// Fuente: pipeline NAP de gtfs-espana (MITRAMS). El GTFS aéreo no trae geometría: los arcos entre
// aeropuertos los genera el pipeline (AECFA) y se sirven en aereo.pmtiles. Nada inventado.
//
// API para el asistente:
//   OpenInfraES.transporte.poner("paradas"|"bus"|"rail"|"ferry"|"aereo", true|false)
//   OpenInfraES.transporte.panel(true|false)
(function () {
  "use strict";
  if (window.__TM_CARGADO) return;
  window.__TM_CARGADO = true;

  const BASE = "https://ntizar.github.io/gtfs-espana/";

  // Color por tipo, los mismos del visor de transporte para que un tren sea azul en los dos.
  const COLOR = {
    "Autobús": "#f59e0b", "Ferroviario": "#3b82f6", "Metro": "#8b5cf6",
    "Marítimo": "#06b6d4", "Tranvía": "#22c55e", "Aéreo": "#ec4899",
  };
  const OTROS = "#94a3b8";

  const GRUPOS = [
    { id: "paradas", nombre: "Paradas", detalle: "207.943 · todas las redes" },
    { id: "bus", nombre: "Líneas de autobús", detalle: "ámbar" },
    { id: "rail", nombre: "Tren, metro y tranvía", detalle: "azul · violeta · verde" },
    { id: "ferry", nombre: "Ferris", detalle: "cian" },
    { id: "aereo", nombre: "Vuelos", detalle: "arcos entre aeropuertos · AECFA" },
  ];

  const estado = { paradas: false, bus: false, rail: false, ferry: false, aereo: false };
  const capas = {};    // grupo visible por clave: array de capas Leaflet
  const crudas = {};   // cada capa por separado

  const $ = (s) => document.querySelector(s);

  function mapa() {
    const ia = window.OpenInfraES && window.OpenInfraES.ia;
    return ia ? ia.mapa() : null;
  }

  function hayMotor() {
    return !!(window.protomapsL && window.pmtiles && mapa());
  }

  // Pane propio por encima del fondo y de las capas GeoJSON: el fondo del visor se pinta en
  // canvas dentro de tilePane y sin esto el transporte queda debajo (capa en el mapa, invisible).
  function pane(m) {
    if (!m.getPane("tm-pane")) {
      const p = m.createPane("tm-pane");
      p.style.zIndex = 450;
      p.style.pointerEvents = "none";
    }
    return "tm-pane";
  }

  // protomaps-leaflet llama a los estilizadores con (zoom, feature): el primer argumento NO es la
  // feature. Con la firma al revés todo caía al color por defecto y los filtros no casaban nada.
  const colorDe = (z, f) => COLOR[(f && f.props && f.props.tipo) || ""] || OTROS;

  function capaParadas() {
    if (crudas.paradas) return crudas.paradas;
    crudas.paradas = protomapsL.leafletLayer({
      pane: pane(mapa()),
      url: BASE + "stops.pmtiles",
      maxDataZoom: 14,
      attribution: "Paradas: NAP · MITRAMS",
      paintRules: [{
        dataLayer: "stops",
        minzoom: 9,
        symbolizer: new protomapsL.CircleSymbolizer({
          radius: 3.8, fill: colorDe, opacity: 1, stroke: '#081321', strokeWidth: 1.25,
        }),
      }],
    });
    return crudas.paradas;
  }

  // `lines.pmtiles` guarda `tipo` como CÓDIGO GTFS en texto ("3" bus, "2" tren, "1" metro,
  // "0"/"900" tranvía, "7" funicular, "4" ferry), no el nombre del modo. Y el LineSymbolizer
  // solo acepta color FIJO: con una función no dibuja nada y no avisa. De ahí una regla por
  // modo con su color y su filtro.
  const GRUPO_REGLAS = {
    bus: [{ cods: ["3", "200", "704", "715"], color: "#f59e0b", w: 1.3 }],
    rail: [
      { cods: ["2"], color: "#3b82f6", w: 2.0 },          // tren
      { cods: ["1"], color: "#8b5cf6", w: 1.8 },          // metro
      { cods: ["0", "900"], color: "#22c55e", w: 1.6 },   // tranvía
      { cods: ["7"], color: "#a3e635", w: 1.5 },          // funicular
    ],
    ferry: [{ cods: ["4"], color: "#06b6d4", w: 1.9 }],
  };

  function capaLineas(clave) {
    if (crudas[clave]) return crudas[clave];
    crudas[clave] = protomapsL.leafletLayer({
      pane: pane(mapa()),
      url: BASE + "lines.pmtiles",
      maxDataZoom: 14,
      attribution: "Red: NAP · MITRAMS",
      paintRules: GRUPO_REGLAS[clave].map((r) => ({
        dataLayer: "lines",
        minzoom: clave === "bus" ? 7 : (clave === "ferry" ? 5 : 6),
        filter: (z, f) => r.cods.indexOf(String(f.props.tipo)) >= 0,
        symbolizer: new protomapsL.LineSymbolizer({
          color: r.color, width: r.w, opacity: 0.85,
        }),
      })),
    });
    return crudas[clave];
  }

  // A escala de país `lines.pmtiles` no tiene datos (empieza en z7): la red de tren, metro y
  // tranvía se sirve aparte en red-baja.pmtiles hasta z7,6. Sin esto, a zoom de España no se
  // veía ni un tren y parecía que no había datos.
  function capaRedBaja() {
    if (crudas.redbaja) return crudas.redbaja;
    crudas.redbaja = protomapsL.leafletLayer({
      pane: pane(mapa()),
      url: BASE + "red-baja.pmtiles",
      maxDataZoom: 6,
      attribution: "Red de tren y metro: NAP · MITRAMS",
      paintRules: [
        { dataLayer: "redbaja_tren", minzoom: 3, maxzoom: 7.6,
          symbolizer: new protomapsL.LineSymbolizer({ color: "#3b82f6", width: 1.6, opacity: 0.9 }) },
        { dataLayer: "redbaja_metro", minzoom: 3, maxzoom: 7.6,
          symbolizer: new protomapsL.LineSymbolizer({ color: "#8b5cf6", width: 1.4, opacity: 0.9 }) },
        { dataLayer: "redbaja_tram", minzoom: 3, maxzoom: 7.6,
          symbolizer: new protomapsL.LineSymbolizer({ color: "#22c55e", width: 1.2, opacity: 0.9 }) },
      ],
    });
    return crudas.redbaja;
  }

  // Los vuelos NO van por teselas: el PMTiles solo conservó los 36 aeropuertos y perdía los
  // 1.715 arcos. Son pocos y ligeros (386 KB), así que van como GeoJSON directo, que además
  // permite señalarlos con el ratón. Las props traen `de`/`a` (IATA), `op` y `cid`.
  function capaAereo() {
    if (crudas.aereo) return crudas.aereo;
    crudas.aereo = L.geoJSON(null, {
      pane: pane(mapa()),
      style: { color: "#ec4899", weight: 1.8, opacity: 0.94, fill: false },
      pointToLayer: (f, latlng) => L.circleMarker(latlng, {
        pane: pane(mapa()), radius: 4.5, color: "#081321", weight: 1.5,
        fillColor: "#ec4899", fillOpacity: 1,
      }),
      onEachFeature: (f, l) => {
        // L.geoJSON no siempre hereda `pane`: se fija capa a capa antes de entrar al mapa.
        if (l.options) l.options.pane = pane(mapa());
        const p = f.properties || {};
        if (p.de && p.a) l.bindTooltip(esc(p.de) + " → " + esc(p.a) + (p.op ? " · " + esc(p.op) : ""), { sticky: true });
        else if (p.iata || p.codigo) l.bindTooltip(esc(String(p.nombre || p.iata || p.codigo)), { direction: "top" });
      },
    });
    window.cargaVisor.seguir("Rutas aéreas", async t =>
      JSON.parse(await window.cargaVisor.texto(BASE + "aereo.geojson", t)))
      .then((d) => {
        crudas.aereo.addData(d);
        window.__aereoN = (d.features || []).length;
      })
      .catch(() => { document.documentElement.dataset.tmerror = "aereo geojson"; });
    return crudas.aereo;
  }

  function capasDe(clave) {
    if (!capas[clave]) {
      if (clave === "paradas") capas[clave] = [capaParadas()];
      else if (clave === "aereo") capas[clave] = [capaAereo()];
      else {
        capas[clave] = [capaLineas(clave)];
        if (clave === "rail") capas[clave].push(capaRedBaja());
      }
    }
    return capas[clave];
  }

  function poner(que, on) {
    const m = mapa();
    if (!m || !hayMotor()) return false;
    const clave = estado[que] === undefined ? "paradas" : que;
    if (!on && !capas[clave]) return true;
    let grupo;
    try {
      grupo = capasDe(clave);
      if (on && clave !== "aereo") {
        const nombre = GRUPOS.find(g => g.id === clave)?.nombre || clave;
        grupo.forEach(c => window.cargaVisor.teselas(c, nombre));
      }
    } catch (e) {
      document.documentElement.dataset.tmerror = "crear: " + e.message;
      return false;
    }
    try {
      grupo.forEach((c) => { if (on) c.addTo(m); else c.remove(); });
    } catch (e) {
      document.documentElement.dataset.tmerror = "add: " + e.message;
      return false;
    }
    estado[clave] = !!on;
    if (on) enganchaClick();
    pintaEstado();
    return true;
  }

  function pintaEstado() {
    const act = GRUPOS.filter((g) => estado[g.id]).map((g) => g.nombre.toLowerCase());
    const b = $("#tp-estado");
    if (b) {
      b.textContent = act.length ? act.join(" · ") : "sin capas de transporte";
      b.className = "tp-est" + (act.length ? " on" : "");
    }
    const caja = $("#tp-caja");
    if (caja) caja.querySelectorAll("input[data-g]").forEach((i) => {
      i.checked = !!estado[i.dataset.g];
    });
  }

  const CSS = `
  #tp-nap{font-size:13px;line-height:1.55;overflow-wrap:anywhere}
  #tp-nap summary{padding:9px 0;cursor:pointer;border-top:1px solid #475569}
  #tp-nap details details{padding-left:10px}
  #tp-nap small,#tp-nap b{display:block;margin:4px 0}
  #tp-nap small,#tp-nap aside,#tp-nap p{font-size:12px;color:#b4c5dc}
  #tp-nap a{color:#fbbf24}
  #tp-nap button,#tp-nap select,#tp-caja #tp-nap input{box-sizing:border-box;max-width:100%;width:auto;height:auto;min-height:40px;padding:7px;margin:3px 4px 3px 0;background:#19263c;border:1px solid #475569;color:#edf2fa;border-radius:6px;font-size:14px}
  #tp-caja #tp-nap input{width:100%;font-size:16px}
  #tp-nap button{cursor:pointer}
  #tp-caja.nap{width:min(540px,100%);box-sizing:border-box}
  #tp-caja.nap > :not(#tp-cabeza):not(#tp-nap){display:none}
  #tp-caja.nap #tp-nap > summary{display:none}
  #tp-nap form{border-bottom:1px solid #475569;padding:8px 0 14px;margin-bottom:12px}
  #tp-nap form button{background:#fbbf24;color:#111827;font-weight:600}
  #tp-nap form output{display:block}
  #tp-nap section details{padding:3px 0}
  #tp-nap ol{padding-left:30px}
  #tp-nap ol details summary{padding:5px 0}
  #tp-caja.nap #tp-cabeza{position:sticky;top:-16px;background:var(--panel-solido,#0f1729);z-index:2;padding:8px 0}

  #tp-velo{position:fixed;inset:0;z-index:1400;display:none;align-items:center;justify-content:center;
    background:rgba(4,8,15,.62);padding:16px}
  #tp-velo.on{display:flex}
  /* ficha de parada: se abre al tocar el mapa con las paradas encendidas */
  .tp-pop .leaflet-popup-content-wrapper{background:#0b1220;color:#e6edf9;border-radius:12px;
    border:1px solid #22304d;box-shadow:0 12px 30px rgba(0,0,0,.45)}
  .tp-pop .leaflet-popup-tip{background:#0b1220;border:1px solid #22304d}
  .tp-pop .leaflet-popup-content{margin:12px 14px;min-width:190px}
  .tp-pop-h{font-size:13.5px;font-weight:600;letter-spacing:.2px;color:#fff}
  .tp-pop-d{font-size:10.5px;color:#7d8ca8;margin-top:2px}
  .tp-pop-l{list-style:none;margin:9px 0 0;padding:0;display:flex;flex-direction:column;gap:5px;
    max-height:190px;overflow:auto}
  .tp-pop-l li{display:flex;align-items:baseline;gap:8px;font-size:12px}
  .tp-pop-l li b{color:#fbbf24;font-variant-numeric:tabular-nums;min-width:38px}
  .tp-pop-l li span{color:#93a4c0;font-size:11px;margin-left:auto}
  .tp-pop-n{font-size:10px;color:#5f6d86;margin-top:9px;line-height:1.35}
  .tp-pop-sh{font-size:10px;letter-spacing:.4px;text-transform:uppercase;color:#7d8ca8;
    margin:11px 0 5px;border-top:1px solid #22304d;padding-top:9px}
  .tp-pop-s{display:flex;flex-direction:column;gap:4px;max-height:170px;overflow:auto}
  .tp-sal{display:flex;align-items:baseline;gap:8px;font-size:12px;
    font-variant-numeric:tabular-nums}
  .tp-sal b{color:#fff;min-width:40px;font-weight:600}
  .tp-sal span{color:#fbbf24;min-width:34px}
  .tp-sal em{color:#93a4c0;font-style:normal;font-size:11px;margin-left:auto;
    overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:150px}
  #tp-caja{width:min(340px,100%);max-height:82vh;overflow:auto;border-radius:14px;padding:16px;
    background:var(--panel-solido,#0f1729);border:1px solid var(--borde-fuerte,#2a3a5c);
    box-shadow:0 24px 70px rgba(0,0,0,.6);color:var(--tinta,#e6edf9);font:13px inherit}
  #tp-cabeza{display:flex;align-items:center;gap:8px;margin-bottom:2px}
  #tp-cabeza h4{margin:0;font:700 15px inherit;color:#f59e0b;flex:1}
  #tp-x{width:26px;height:26px;border-radius:8px;border:1px solid var(--borde,#22304d);
    background:transparent;color:var(--tenue,#7d8ca8);font:14px/1 inherit;cursor:pointer}
  #tp-x:hover{border-color:#f59e0b;color:#f59e0b}
  #tp-caja .sub{color:#7d8ca8;font-size:11px;line-height:1.45;margin:0 0 10px}
  #tp-caja label{display:flex;align-items:center;gap:10px;cursor:pointer;padding:9px 0;
    border-top:1px solid rgba(255,255,255,.07);line-height:1.3}
  #tp-caja label span{flex:1}
  #tp-caja label small{display:block;color:#7d8ca8;font-size:10.5px}
  #tp-caja input{accent-color:#f59e0b;width:16px;height:16px;flex:0 0 auto}
  .tp-est{margin-top:12px;color:#7d8ca8;font-size:11px}
  .tp-est.on{color:#22c55e}
  #tp-caja .pie{color:#5f6d86;font-size:10px;margin-top:10px;line-height:1.4}
  `;

  // El escapado es UNO y vive en index.html (esc): aquí se usa el mismo, sin copia paralela.
  const esc = (v) => window.esc(v);

  function monta() {
    const st = document.createElement("style");
    st.textContent = CSS;
    document.head.appendChild(st);

    const velo = document.createElement("div");
    velo.id = "tp-velo";
    velo.innerHTML = `
      <div id="tp-caja" role="dialog" aria-label="Transporte público">
        <div id="tp-cabeza"><h4>Transporte público</h4>
          <button id="tp-x" title="Cerrar" aria-label="Cerrar">✕</button></div>
        <p class="sub">Red del NAP (MITRAMS): paradas, líneas, ferris y vuelos. Teselas vectoriales:
          se dibuja solo lo que ves; a zoom de país no se descarga nada.</p>
        ${GRUPOS.map((g) => `
          <label><input type="checkbox" data-g="${g.id}">
            <span>${g.nombre}<small>${g.detalle}</small></span></label>`).join("")}
        <div class="tp-est" id="tp-estado">sin capas de transporte</div>
        <details id="tp-nap"><summary>Directorio NAP y horarios</summary>
          <form>
            <b>Planificar un viaje</b>
            <input name="origen" aria-label="Origen" placeholder="Origen · parada o municipio" maxlength="100" required>
            <input name="destino" aria-label="Destino" placeholder="Destino · parada o municipio" maxlength="100" required>
            <input name="hora" type="time" aria-label="Hora de salida" style="width:125px">
            <button type="submit">Consultar al chat</button>
            <small>Sin hora se busca una salida desde ahora.</small><output></output>
          </form>
          <b>Redes, líneas y horarios</b><p></p>
          <input type="search" aria-label="Buscar en el NAP" placeholder="Empresa, red o territorio" maxlength="160">
          <select aria-label="Vista"><option value="redes">Redes</option><option value="empresas">Empresas</option></select>
          <select aria-label="Formato"><option value="">Todo formato</option></select>
          <section aria-live="polite"></section><aside></aside>
        </details>
        <div class="pie">Paradas y líneas: GTFS del NAP. Vuelos: arcos AECFA entre aeropuertos.</div>
      </div>`;
    document.body.appendChild(velo);
    directorio($("#tp-nap"));

    velo.addEventListener("click", (e) => { if (e.target === velo) panel(false); });
    $("#tp-x").addEventListener("click", () => panel(false));
    velo.querySelectorAll("input[data-g]").forEach((i) => {
      i.addEventListener("change", (e) => activar(e.target.dataset.g, e.target.checked));
    });

    pintaEstado();
    // Deep link: ?transporte=paradas,rail,ferry,aereo
    if (new URLSearchParams(location.search).has("nap")) buscar(new URLSearchParams(location.search).get("nap").slice(0,160));
    const pedido = new URLSearchParams(location.search).get("transporte");
    if (pedido) {
      pedido.split(",").forEach((q) => {
        const k = q.trim();
        if (estado[k] !== undefined) activar(k, true);
      });
      panel(true);
    }
  }

  // --- tocar el mapa: paradas con sus líneas y horas ------------------------
  // Las paradas son teselas en un canvas: no son elementos que se puedan pulsar. Se resuelve
  // preguntando al servidor por lo que hay en el punto tocado; el horario solo vive allí.
  const MODOS = { 0: "Tranvía", 1: "Metro", 2: "Tren", 3: "Bus", 4: "Ferri", 7: "Funicular",
    200: "Bus", 704: "Bus", 715: "Bus", 900: "Tranvía", "-1": "Avión" };

  function popupParada(json, indice = 0, perfil = null) {
    const m = mapa();
    if (!m) return;
    const paradas = (json.paradas || []);
    if (!paradas.length) {
      L.popup({ className: "tp-pop" })
        .setLatLng([json.lat, json.lon])
        .setContent('<div class="tp-pop-h">Sin paradas de transporte aquí</div>'
          + '<div class="tp-pop-n">Nada del GTFS en 400 m. Prueba a acercar el zoom.</div>')
        .openOn(m);
      return;
    }
    const p = paradas[indice];
    const hoy = p.perfil ?? Math.max(0, ((new Date().getDay()+6)%7)-4);
    const dia = perfil ?? hoy;
    const filas = (p.semana?.[dia] || p.lineas || []).map((l) => {
      const modo = MODOS[l.modo] || MODOS[String(l.modo)] || "Línea";
      return '<li><b>' + esc(l.linea) + "</b><span>" + esc(modo) + " · " + esc(l.desde) + "–" + esc(l.hasta) + "</span>"
        + (l.cada ? "<em> · cada " + esc(l.cada) + " min</em>" : "") + "</li>";
    }).join("");
    const nombres = ["Laborable", "Sábado", "Domingo"];
    const nota = '<div class="tp-pop-n">GTFS · NAP · ' + nombres[dia]
      + (filas ? " · Frecuencias orientativas" : " · Sin franjas publicadas para este perfil") + "</div>";
    // Cada parada conserva sus propias salidas programadas.
    const ps = dia === hoy && p.salidas?.length ? p : null;
    const salidas = (ps ? ps.salidas : []).map((x) =>
      '<div class="tp-sal"><b>' + esc(x.hora) + "</b><span>" + esc(x.linea) + "</span><em>"
      + esc(x.destino || "") + "</em></div>").join("");
    const el = document.createElement("div");
    el.style.maxWidth = Math.min(290, innerWidth-68) + "px";
    el.innerHTML = '<div class="tp-pop-h">' + esc(p.nombre) + "</div>"
        + '<div class="tp-pop-d">a ' + esc(p.metros) + " m</div>"
        + (salidas ? '<div class="tp-pop-sh">Salidas programadas · GTFS</div>'
          + '<div class="tp-pop-s">' + salidas + "</div>"
          : (dia === hoy && p.salidas_motivo ? '<div class="tp-pop-n">Sin horas de paso: '
            + esc(p.salidas_motivo) + "</div>" : ""))
        + (filas ? '<ul class="tp-pop-l">' + filas + "</ul>" : "") + (filas || !salidas ? nota : "");
    el.dataset.parada = p.nombre;
    if (p.semana) {
      const tabs = document.createElement("div");
      tabs.style.cssText = "display:flex;gap:4px;margin:6px 0";
      nombres.forEach((nombre,j) => {
        const b = document.createElement("button");
        b.textContent = nombre + (j === hoy ? " · hoy" : "");
        b.style.cssText = "padding:4px;flex:1;min-height:40px;border:0;border-radius:6px;font-size:12px;cursor:pointer;" +
          (j === dia ? "color:#071325;background:#22d3ee" : "color:#fff;background:#243345");
        b.setAttribute("aria-pressed", String(j === dia));
        b.onclick = () => popupParada(json,indice,j);
        tabs.append(b);
      });
      el.prepend(tabs);
    }
    if (paradas.length > 1) {
      const lista = document.createElement("select");
      lista.style.cssText = "width:100%;padding:10px;font-size:16px;margin-bottom:8px;color:#102031;background:#fff";
      lista.setAttribute("aria-label", "Paradas cercanas");
      paradas.forEach((x,i) => lista.add(new Option(x.nombre + " · " + x.metros + " m · " +
        (x.salidas?.length || 0) + " salidas", i)));
      lista.selectedIndex = indice;
      lista.onchange = () => popupParada(json,lista.selectedIndex,perfil);
      el.prepend(lista);
    }
    L.popup({className: "tp-pop", maxWidth: Math.min(310, innerWidth-52), maxHeight: Math.floor(innerHeight * .48)})
      .setLatLng([p.lat, p.lon]).setContent(el).openOn(m);
    window.__tpParada = paradas;
  }

  function consultaParada(lat, lon) {
    const m = mapa();
    // La primera consulta carga el motor de transporte en el servidor (~30 s la primera vez).
    // Antes la petición se quedaba colgada y el popup decía «Buscando horarios…» para siempre:
    // ahora el servidor contesta 202 al instante y aquí se reintenta, contando lo que falta.
    let aviso = null;
    const pinta = (txt) => {
      if (!m) return;
      if (!aviso) {
        aviso = L.popup({ className: "tp-pop", maxWidth: 240, closeButton: false })
          .setLatLng([lat, lon]).openOn(m);
      }
      aviso.setContent('<div class="tp-pop-h">' + txt + "</div>");
    };
    pinta("Buscando horarios…");
    const url = "/api/parada?lat=" + lat.toFixed(6) + "&lon=" + lon.toFixed(6) + "&r=400";
    const t0 = Date.now();
    let intentos = 0;

    const intenta = () => {
      intentos++;
      fetch(url, { cache: "no-store" }).then((r) => r.json().then((d) => ({ d: d, st: r.status })))
        .then(({ d, st }) => {
          if (d && d.cargando) {
            const seg = Math.round((Date.now() - t0) / 1000);
            if (seg > 90) {
              if (aviso && m) m.closePopup(aviso);
              document.documentElement.dataset.tmerror = "parada: motor sin cargar";
              pinta("Los horarios siguen preparándose. Toca otra vez en un minuto.");
              return;
            }
            pinta("Preparando los horarios… " + seg + " s (solo la primera vez)");
            setTimeout(intenta, 1500);
            return;
          }
          if (aviso && m) m.closePopup(aviso);
          popupParada(d);
        })
        .catch(() => {
          if (intentos < 3) {
            pinta("Reintentando…");
            setTimeout(intenta, 1200);
            return;
          }
          if (aviso && m) m.closePopup(aviso);
          document.documentElement.dataset.tmerror = "parada: fetch";
          pinta("No he podido traer los horarios. Prueba otra vez.");
        });
    };
    intenta();
  }

  function enganchaClick() {
    const m = mapa();
    if (!m || m.__tpClick) return;
    m.__tpClick = true;
    m.on("click", (e) => {
      const algo = estado.paradas || estado.bus || estado.rail || estado.ferry || estado.aereo;
      if (!algo) return;
      consultaParada(e.latlng.lat, e.latlng.lng);
    });
  }

  let borrarRuta;
  function limpiarRuta() {
    if (borrarRuta) borrarRuta();
    borrarRuta=null;
  }
  function activar(k,on) {
    return window.OpenInfraES.ia[on ? "encender" : "apagar"]("tm-"+k);
  }
  function buscar(q) {
    panel(true);
    $("#tp-caja").classList.add("nap");
    $("#tp-cabeza h4").textContent="Punto de Acceso Nacional";
    const root=$("#tp-nap");
    root.querySelector("input[type=search]").value=q;
    root.querySelectorAll("select").forEach(s=>s.selectedIndex=0);
    if (root.open) root.ontoggle();
    else root.open=true;
    $("#tp-caja").scrollTop=0;
  }
  function directorio(root) {
    const campo = root.querySelector("input[type=search]");
    const [vista, formato] = root.querySelectorAll("select");
    const lista = root.querySelector("section");
    const resumen = root.querySelector("p");
    let version = 0, timer;
    function nodo(padre, tipo, texto) {
      const n = document.createElement(tipo);
      n.textContent = texto;
      padre.append(n);
      return n;
    }
    function boton(padre, texto, accion) {
      const b = nodo(padre, "button", texto);
      b.onclick = accion;
      return b;
    }
    async function json(url) {
      const r = await fetch(url);
      if (!r.ok) throw Error();
      return r.json();
    }
    function mostrarHoras(el,datos) {
      el.replaceChildren();
      if (!datos.length) nodo(el,"small","Sin horarios para esta línea en el índice de la parada.");
      for (const f of datos) {
        nodo(el,"small",f.dia+" · "+(f.pasos ? f.pasos.join(" · ") :
          f.primera+"–"+f.ultima+(f.frecuencia_min ? " · ≈"+f.frecuencia_min+" min" : "")));
      }
    }
    function preguntar(texto) {
      if (location.hostname.endsWith(".github.io")) {
        window.open("https://openinfraes-ntizar-ntizar.apps.nan.builders/?ia="+encodeURIComponent(texto),"_blank","noopener");
        return;
      }
      panel(false);
      window.dispatchEvent(new CustomEvent("nap-viaje",{detail:texto}));
    }
    const form=root.querySelector("form");
    form.onsubmit=e=>{
      e.preventDefault();
      const f=new FormData(form);
      const a=f.get("origen").trim(), b=f.get("destino").trim();
      if (!a || !b || a===b) {
        form.querySelector("output").textContent="Indica dos paradas distintas.";
        return;
      }
      form.querySelector("output").textContent="";
      preguntar("¿Cómo voy en transporte público de "+a+" a "+b+
        (f.get("hora") ? " a las "+f.get("hora") : " ahora")+
        "? Compara líneas directas del NAP y alternativas con transbordos.");
    };
    function horariosDeRuta(ficha,id,rid,codigo,ids,nombre) {
      let carga;
      nodo(ficha,"small","Abre una parada para consultar sus horarios. Las franjas son orientativas y pueden agrupar sentidos.");
      const orden=nodo(ficha,"ol","");
      for (const k of ids) {
        const d=nodo(nodo(orden,"li",""),"details","");
        nodo(d,"summary",nombre(k));
        const el=nodo(d,"div","");
        d.ontoggle=async()=>{
          if (!d.open) return;
          el.textContent="Consultando…";
          try {
            carga ||= json("api/nap?"+new URLSearchParams({vista:"lineas",red:id,ruta:rid}))
              .then(r=>{
                const sec=r.resultados[0].secuencia;
                if (!sec.length || !sec[0].horarios) throw Error();
                return new Map(sec.map(s=>[s.id,s.horarios]));
              }).catch(async()=>{
                const h=await json("datos/gtfs/horarios/"+id+".json");
                const m=new Map();
                for (const sid of ids) {
                  const franjas=[];
                  for (const [c,,dias] of h[sid]||[]) if (codigo && c===codigo) {
                    dias.forEach((f,i)=>{if(f) franjas.push({dia:["Laborable","Sábado","Domingo"][i],
                      primera:f[1],ultima:f[2],frecuencia_min:f[3]});});
                  }
                  m.set(sid,franjas);
                }
                return m;
              });
            mostrarHoras(el,(await carga).get(k)||[]);
          } catch { carga=null; el.textContent="No se pudo consultar la parada. Vuelve a abrirla para reintentar."; }
        };
      }
    }
    async function lineas(zona,id,conParadas) {
      zona.textContent="Cargando líneas…";
      try {
        const [l,p]=await Promise.all([json("datos/gtfs/lineas/"+id+".json"),
          conParadas ? json("datos/gtfs/paradas/"+id+".json") : {}]);
        if (!Object.keys(l).length) {zona.textContent="Red sin secuencias de paradas en el índice.";return;}
        const norm=s=>s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"");
        const nombre=k=>p[k]?.[0] || "Sin ficha · "+k;
        const rutas=Object.entries(l).map(([rid,[codigo,,ids]])=>({
          rid,codigo,ids,texto:norm([codigo,rid,...ids.map(nombre)].join(" "))
        }));
        zona.replaceChildren();
        nodo(zona,"small",Object.keys(p).length.toLocaleString("es-ES")+" paradas con ficha local · secuencia representativa por ruta");
        const filtro=nodo(zona,"input","");
        filtro.placeholder="Línea o paradas del recorrido";
        filtro.setAttribute("aria-label",filtro.placeholder);
        const lista=nodo(zona,"div","");
        function pintar(inicio=0) {
          const palabras=norm(filtro.value).trim().split(/\s+/);
          const sel=rutas.filter(r=>palabras.every(w=>r.texto.includes(w)));
          lista.replaceChildren();
          nodo(lista,"small",sel.length ? (inicio+1)+"–"+Math.min(inicio+8,sel.length)+" de "+sel.length+" rutas GTFS" : "Sin coincidencias");
          for (const {rid,codigo,ids} of sel.slice(inicio,inicio+8)) {
            const ficha=nodo(lista,"details","");
            nodo(ficha,"summary",(codigo||rid)+" · "+nombre(ids[0])+" → "+nombre(ids.at(-1)));
            nodo(ficha,"small","Ruta "+rid+" · "+ids.length+" paradas en la secuencia indexada");
            const puntos=ids.map((k,i)=>({i,k,v:p[k]})).filter(({v})=>Number.isFinite(v?.[1])&&Number.isFinite(v?.[2]));
            if (puntos.length) boton(ficha,"Ver "+puntos.length+" paradas en el mapa",()=>{
              const m=mapa();
              limpiarRuta();
              for (const capa of ["tm-paradas","paradas-autobus"]) {
                if (document.querySelector('[data-capa="'+capa+'"]:checked')) window.OpenInfraES.ia.apagar(capa);
              }
              const grupo=L.featureGroup();
              for (const {i,k,v} of puntos) {
                const titulo=(i+1)+". "+nombre(k);
                const marca=L.circleMarker([v[1],v[2]],{radius:i===0||i===ids.length-1?8:5,color:"#fff",weight:2,fillColor:"#0073b5",fillOpacity:1});
                marca.bindTooltip(esc(titulo)).on("click",e=>{
                  L.DomEvent.stopPropagation(e.originalEvent);
                  consultaParada(v[1],v[2]);
                }).addTo(grupo);
              }
              grupo.addTo(m);
              m.fitBounds(grupo.getBounds(),{padding:[35,55],maxZoom:15});
              const quitar=L.control({position:"bottomleft"});
              quitar.onAdd=()=>{
                const div=L.DomUtil.create("div");
                L.DomEvent.disableClickPropagation(div);
                const b=boton(div,(codigo||rid)+" · Quitar paradas ×",limpiarRuta);
                b.style.cssText="background:#073754;color:white;padding:10px;border:0;border-radius:6px;max-width:65vw";
                return div;
              };
              quitar.addTo(m);
              borrarRuta=()=>{grupo.remove();quitar.remove();};
              panel(false);
              if (typeof plegarHud==="function") plegarHud(false);
            });
            if (p[ids[0]] && p[ids.at(-1)]) boton(ficha,"Consultar viaje en el chat",()=>
              preguntar("¿Cómo voy de "+nombre(ids[0])+" a "+nombre(ids.at(-1))+" en la línea "+(codigo||rid)+
                "? Consulta en el NAP la red "+id+", ruta "+rid+" y sus horarios."));
            horariosDeRuta(ficha,id,rid,codigo,ids,nombre);
          }
          if (inicio) boton(lista,"Anteriores",()=>pintar(inicio-8));
          if (inicio+8<sel.length) boton(lista,"Más rutas",()=>pintar(inicio+8));
        }
        filtro.oninput=()=>pintar();
        pintar();
      } catch {zona.textContent="No se pudieron cargar las líneas de esta red.";}
    }
    async function paradas(padre, id) {
      padre.textContent = "Cargando paradas…";
      try {
        const [p, h] = await Promise.all(["paradas","horarios"].map(k => json("datos/gtfs/"+k+"/"+id+".json")));
        padre.replaceChildren();
        const buscar = nodo(padre, "input", "");
        buscar.placeholder = "Buscar parada";
        buscar.setAttribute("aria-label", buscar.placeholder);
        const filas = nodo(padre, "div", "");
        const datos = Object.entries(p);
        function mostrar(inicio=0) {
          filas.replaceChildren();
          const visibles = datos.filter(([k,v]) => String(v[0]).toLowerCase().includes(buscar.value.toLowerCase()));
          nodo(filas, "small", visibles.length ? (inicio+1)+"–"+Math.min(inicio+8,visibles.length)+" de "+visibles.length+" paradas" : "Sin paradas");
          for (const [k,[nombre,lat,lon]] of visibles.slice(inicio,inicio+8)) {
            const ficha = nodo(filas, "details", "");
            nodo(ficha, "summary", nombre);
            if (Number.isFinite(lat) && Number.isFinite(lon)) boton(ficha, "Ver en mapa", () => {
              activar("paradas", true);
              panel(false);
              mapa().setView([lat,lon],17);
              consultaParada(lat,lon);
            });
            if (!h[k]?.length) nodo(ficha,"small","Sin horarios indexados");
            for (const [linea,,dias] of h[k] || []) {
              nodo(ficha,"b", linea ? "Línea " + linea : "Línea sin identificar");
              ["Laborable","Sábado","Domingo"].forEach((dia,i) => {
                const f = dias[i];
                nodo(ficha,"small",dia + " · " + (f?.[1] ? f[1]+"–"+f[2]+(f[3] ? " · ≈"+f[3]+" min" : "") : "sin datos"));
              });
            }
          }
          if (inicio) boton(filas,"Anteriores",()=>mostrar(inicio-8));
          if (inicio+8<visibles.length) boton(filas,"Más paradas",()=>mostrar(inicio+8));
        }
        buscar.oninput = ()=>mostrar();
        mostrar();
      } catch { padre.textContent = "No se pudieron leer los índices de esta red."; }
    }
    async function cargar(offset=0) {
      const v = ++version;
      const params = new URLSearchParams({q:campo.value,vista:vista.value,formato:formato.value,offset,limit:8});
      lista.textContent = "Consultando…";
      try {
        const d = await json("api/nap?"+params).catch(async () => {
          const base = await json("datos/nap_base.json");
          const norm = s => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"");
          const consulta = norm(params.get("q")).trim().split(/\s+/);
          const filas = base[params.get("vista")].filter(r => {
            const texto = norm(typeof r==="string" ? r : [r.nombre,r.id,...r.modos].join(" "));
            return consulta.every(t=>texto.includes(t));
          });
          return {redes:base.redes.length, empresas:base.empresas.length, formatos:["GTFS-ZIP"],
            resultados:filas.slice(offset,offset+8).map(r=>typeof r==="string" ? r :
              {...r,ficha:"https://nap.transportes.gob.es/ConjuntoDato/Detail/"+r.id}),
            total:filas.length,siguiente:offset+8<filas.length ? offset+8 : null};
        });
        if (v !== version) return;
        resumen.textContent = d.redes+" redes · "+d.empresas+" operadores · " +
          (d.consulta ? "NAP consultado el "+new Date(d.consulta).toLocaleString("es-ES") :
          "Copia parcial GTFS sin asociación empresa-red");
        const previo=formato.value;
        formato.length=1;
        d.formatos.forEach(f=>formato.add(new Option(f,f)));
        if (d.formatos.includes(previo)) formato.value=previo;
        lista.replaceChildren();
        nodo(lista,"small",d.total ? (offset+1)+"–"+(offset+d.resultados.length)+" de "+d.total : "Sin resultados");
        for (const r of d.resultados) {
          if (typeof r==="string") {
            if (d.consulta) boton(lista,r,()=>{vista.value="redes";campo.value=r;cargar();});
            else nodo(lista,"div",r);
            continue;
          }
          const ficha = nodo(lista,"details","");
          nodo(ficha,"summary",r.nombre+(r.obsoleto ? " · obsoleto":""));
          nodo(ficha,"small",r.operadores.join(" · "));
          for (const f of r.archivos) {
            nodo(ficha,"b",f.tipoFicheroNombre+" · "+(f.fechaActualizacion?.slice(0,10)||"sin fecha"));
            if (/GTFS RT|SIRI/i.test(f.tipoFicheroNombre)) nodo(ficha,"small","Recurso anunciado · conexión sin verificar");
            if (f.tipoFicheroNombre==="GTFS-ZIP") nodo(ficha,"small",(f.numeroRutas??"—")+" rutas · "+(f.numeroParadas??"—")+" paradas · "+(f.numeroViajes??"—")+" viajes");
          }
          const a = nodo(ficha,"a","Ficha oficial ↗");
          a.href=r.ficha; a.target="_blank"; a.rel="noopener noreferrer";
          if (r.indices.includes("lineas")) {
            const zona=nodo(ficha,"div","");
            if (d.total===1) {ficha.open=true;lineas(zona,r.id,r.indices.includes("paradas"));}
            else boton(zona,"Buscar líneas",()=>lineas(zona,r.id,r.indices.includes("paradas")));
          }
          if (["paradas","horarios"].every(k=>r.indices.includes(k))) {
            const zona = nodo(ficha,"div","");
            boton(zona,"Paradas y franjas GTFS",()=>paradas(zona,r.id));
          } else nodo(ficha,"small","Sin índice local completo");
        }
        if (!d.total) nodo(lista,"small","Prueba con otra red, localidad o nombre de operador.");
        if (offset) boton(lista,"Anterior",()=>cargar(offset-8));
        if (d.siguiente!=null) boton(lista,"Siguiente",()=>cargar(d.siguiente));
      } catch { if (v===version) lista.textContent="Directorio no disponible en este servidor."; }
    }
    campo.oninput=()=>{clearTimeout(timer); timer=setTimeout(()=>cargar(),220);};
    vista.onchange=formato.onchange=()=>cargar();
    root.ontoggle=()=>{
      if (!root.open) return;
      cargar();
      json("datos/gtfsrt_recibo.json").then(d=>{
        const aside=root.querySelector("aside");
        aside.replaceChildren();
        for (const f of Object.values(d.feeds)) {
          const t=new Date(f.timestamp_feed);
          const edad=Date.now()-t;
          nodo(aside,"div",f.operador+" · GTFS-RT · "+(!f.timestamp_feed || !Number.isFinite(edad) ?
            "sin hora de actualización" : f.vehiculos+" vehículos · "+t.toLocaleString("es-ES")+
            (edad>300000 || edad<0 ? " · posición histórica (>5 min o reloj desajustado)" : " · actualización reciente")));
        }
      }).catch(()=>{root.querySelector("aside").textContent="Renfe · sin hora de actualización";});
    };
  }

  function panel(on) {
    const v = $("#tp-velo");
    if (!v) return "sin panel";
    v.classList.toggle("on", !!on);
    if (on) pintaEstado();
    else {
      $("#tp-caja").classList.remove("nap");
      $("#tp-cabeza h4").textContent="Transporte público";
    }
    return "ok";
  }

  window.OpenInfraES = window.OpenInfraES || {};
  window.OpenInfraES.transporte = {
    poner, buscar, limpiarRuta,
    panel,
    estado: () => ({ ...estado }),
    hayMotor,
    _capas: capas,
    _diag: (que) => {
      const m = mapa();
      const cs = capas[que] || [];
      const pane = m && m.getPane("tm-pane");
      return {
        capas: cs.length, enMapa: cs.every((c) => m && m.hasLayer(c)),
        canvas: pane ? pane.querySelectorAll("canvas").length : -1,
        panes: m ? Object.keys(m._panes) : [],
        error: document.documentElement.dataset.tmerror || "",
      };
    },
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", monta);
  else monta();
})();
