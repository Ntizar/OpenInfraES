// ia.js — el asistente del visor, con el mapa a la vista.
//
// El navegador NO habla con el modelo: manda la frase a /api/chat y recibe una orden ya resuelta
// (chat_openinfra.py). Aquí solo se ejecuta. Si el backend no está, se dice y no se inventa nada.
//
// Acciones que sabe ejecutar:
//   volar    {centro:[lon,lat], zoom}
//   capa     {id, visible}
//   filtrar  {id, campo, op:"in", valor:[...]}
//   mezclar  {coropleta:{...}, puntos:{...}}  + top de municipios con coordenadas
//   ficha    {titulo, html}
(function () {
  "use strict";

  if (window.__IA_CARGADA) return;
  window.__IA_CARGADA = true;

  // El escapado de HTML es UNO y vive en index.html; aquí se usa el mismo, sin copia paralela.
  const esc = (v) => window.esc(v);

  let abierto = false;
  let escuchando = false;
  let reconocedor = null;
  let posicion = null;
  let geoError = null;          // «denegado», «sin señal»… para poder decírselo al usuario
  let geoPendiente = null;      // promesa en curso, para no lanzar dos permisos a la vez

  // Devuelve una promesa con {lat, lon} o null. `silencioso` evita el aviso cuando solo se
  // intenta calentar la posición al abrir el chat.
  function pideUbicacion(silencioso) {
    if (posicion) return Promise.resolve(posicion);
    if (!navigator.geolocation) { geoError = "este navegador no da ubicación"; return Promise.resolve(null); }
    if (geoPendiente) return geoPendiente;
    geoPendiente = new Promise((res) => {
      navigator.geolocation.getCurrentPosition(
        (q) => {
          posicion = { lat: q.coords.latitude, lon: q.coords.longitude };
          geoError = null;
          geoPendiente = null;
          document.documentElement.dataset.iaUbicacion = posicion.lat.toFixed(4) + "," + posicion.lon.toFixed(4);
          res(posicion);
        },
        (e) => {
          geoError = e && e.code === 1 ? "permiso denegado"
                   : e && e.code === 3 ? "tarda demasiado"
                   : "sin señal";
          geoPendiente = null;
          document.documentElement.dataset.iaUbicacion = "error:" + geoError;
          if (!silencioso) avisoUbicacion();
          res(null);
        },
        { enableHighAccuracy: true, timeout: 12000, maximumAge: 120000 });
    });
    return geoPendiente;
  }

  const espera = (ms) => new Promise((r) => setTimeout(r, ms));

  // Un renglón en el hilo del chat, con botón para reintentar el permiso.
  function avisoUbicacion() {
    const log = $("#ia-log");
    if (!log || log.querySelector(".av-ubi")) return;
    const d = document.createElement("div");
    d.className = "av av-ubi";
    d.textContent = "No puedo usar tu ubicación (" + (geoError || "sin permiso") + "). ";
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = "Probar otra vez";
    b.onclick = () => { geoError = null; d.remove(); pideUbicacion(false); };
    d.appendChild(b);
    log.appendChild(d);
    log.scrollTop = log.scrollHeight;
  }
  // Últimos turnos de la conversación: el modelo necesita el hilo para entender «y en Asturias?».
  // Se manda al servidor, que lo pasa como historial. Se recorta para no engordar la petición.
  const hilo = [];

  const CSS = `
  #ia-btn{position:fixed;right:16px;bottom:96px;z-index:1200;width:52px;height:52px;border-radius:50%;
    box-sizing:border-box;padding:0;border:1px solid #ffbc70;background:linear-gradient(145deg,#ffac44,#ff701c 75%);
    color:#111b26;cursor:pointer;box-shadow:0 0 0 2px #111b26,0 5px 16px #0006;
    display:grid;place-items:center}
  #ia-btn svg{pointer-events:none}
  #ia-btn:hover{background:#ffab46}
  #ia-btn:active{background:#ff7822}
  #ia-btn:focus-visible{outline:3px solid white;outline-offset:2px;box-shadow:0 0 0 7px #111b26}
  #ia-btn.on{background:#111b26;color:#ff942e;border-color:currentColor}
  #ia-btn.on .ia-logo,#ia-btn:not(.on) .ia-close{display:none}
  #ia-caja{position:fixed;right:16px;bottom:158px;z-index:1201;width:min(400px,calc(100vw - 32px));
    max-height:min(64vh,540px);display:none;flex-direction:column;background:var(--panel-solido,#0f1729);
    border:1px solid var(--borde-fuerte,#2a3a5c);border-radius:14px;overflow:hidden;
    box-shadow:0 12px 40px rgba(0,0,0,.5);color:var(--tinta,#e6edf9)}
  #ia-caja.on{display:flex}
  #ia-cab{display:flex;align-items:center;gap:8px;padding:9px 12px;border-bottom:1px solid var(--borde,#1e2b45);
    font:700 12.5px/1.2 inherit;color:#f59e0b}
  #ia-cab .est{margin-left:auto;font:400 10.5px inherit;color:var(--suave,#7d8ca8)}
  #ia-cab .est.ok{color:#22c55e}
  #ia-cab .est.mal{color:#ef4444}
  #ia-x{margin-left:6px;flex:0 0 auto;width:22px;height:22px;line-height:1;border-radius:6px;
    border:1px solid var(--borde,#22304d);background:transparent;color:var(--suave,#7d8ca8);
    font-size:12px;cursor:pointer;padding:0}
  #ia-x:hover{border-color:#f59e0b;color:#f59e0b}
  #ia-log .ia-ops{display:flex;flex-direction:column;gap:6px;margin-top:9px}
  #ia-log .ia-op{display:flex;align-items:center;gap:8px;padding:8px 11px;border-radius:9px;
    border:1px solid var(--borde,#22304d);background:transparent;color:var(--tinta,#e6edf9);
    font:12px inherit;cursor:pointer;text-align:left}
  #ia-log .ia-op span{color:#7d8ca8;margin-left:auto;font-size:11.5px}
  #ia-log .ia-op.on{border-color:#3b82f6;background:rgba(59,130,246,.13)}
  #ia-log .ia-op.on b{color:#7dd3fc}
  #ia-log .ia-nota{font-size:10.5px;color:#5f6d86;margin-top:7px;line-height:1.35}
  #ia-log .ia-precio{color:#4ade80;font-weight:700}
  #ia-log .ia-enlaces{display:flex;flex-wrap:wrap;gap:8px;margin-top:7px}
  #ia-log .ia-enlaces a{font-size:11.5px;color:#7dd3fc;text-decoration:none;border:1px solid rgba(125,211,252,.35);border-radius:7px;padding:3px 8px}
  #ia-log .ia-enlaces a:hover{background:rgba(125,211,252,.12)}
  body.hud-abierto #ia-btn,body.hud-abierto #ia-caja{display:none!important}
  @media(max-width:720px){ #ia-q{font-size:16px !important} }
  .ia-pin-ruta{display:flex;align-items:center;justify-content:center;border-radius:50%;
    background:#f59e0b;color:#0b1020;font:700 13px/1 inherit;border:2px solid #0b1020;
    box-shadow:0 2px 8px rgba(0,0,0,.5)}
  #ia-log{flex:1;overflow:auto;padding:10px 12px;display:flex;flex-direction:column;gap:7px}
  #ia-log .m{max-width:90%;padding:7px 10px;border-radius:11px;font:12.5px/1.45 inherit;
    white-space:pre-wrap;word-break:break-word}
  #ia-log .yo{align-self:flex-end;background:#f59e0b;color:#0b1020}
  #ia-log .el{align-self:flex-start;background:var(--panel,#17233a);color:var(--tinta,#c9d5ea);
    border:1px solid var(--borde,#22304d)}
  #ia-log .av{align-self:flex-start;color:var(--suave,#7d8ca8);font-size:11px;padding:0 4px}
  #ia-log table{width:100%;border-collapse:collapse;font:11.5px inherit;margin-top:4px}
  #ia-log td,#ia-log th{padding:2px 4px;border-bottom:1px solid var(--borde,#22304d);text-align:left}
  #ia-log th{color:var(--suave,#7d8ca8);font-weight:600}
  #ia-pie{display:flex;gap:6px;padding:8px;border-top:1px solid var(--borde,#1e2b45);
    background:var(--panel,#0d1526)}
  #ia-q{flex:1;min-width:0;background:var(--fondo,#131c30);border:1px solid var(--borde,#22304d);
    border-radius:9px;padding:9px 11px;color:var(--tinta,#e6edf9);font:13px inherit;outline:none}
  #ia-q:focus{border-color:#f59e0b}
  #ia-pie button{background:var(--panel,#17233a);border:1px solid var(--borde,#22304d);border-radius:9px;
    color:var(--tinta,#c9d5ea);font-size:15px;width:38px;cursor:pointer;flex:0 0 auto}
  #ia-pie button:hover{border-color:#f59e0b;color:#f59e0b}
  #ia-pie button.on{background:#f59e0b;color:#0b1020}
  #ia-pie button.espera{opacity:.5;cursor:progress}
  /* Móvil: hoja inferior de verdad. Antes era una tarjeta de ~200 px con letra de 12,5 px, un ✕ de
     22 px y botones de 38; y el botón flotante quedaba debajo de la caja. Ahora ocupa el ancho, se
     estira con la conversación, cede espacio al teclado (dvh) y esconde la barra del visor. */
  @media(max-width:720px){
    #ia-q{font-size:16px !important}
    #ia-btn{right:14px;bottom:calc(90px + env(safe-area-inset-bottom,0px));width:52px;height:52px}
    body.ia-abierto #ia-btn{display:none!important}
    body.ia-abierto #movil-nav{display:none!important}
    #ia-caja{right:0;left:0;bottom:0;width:auto;min-height:46vh;max-height:calc(100dvh - 52px);
      border-radius:16px 16px 0 0;border-bottom:0;padding-bottom:env(safe-area-inset-bottom,0px)}
    #ia-cab{min-height:52px;padding:6px 4px 6px 14px;font-size:13.5px}
    #ia-x{width:40px;height:40px;font-size:17px;display:inline-flex;align-items:center;justify-content:center}
    #ia-log{padding:12px 12px 14px;gap:9px}
    #ia-log .m{max-width:92%;font-size:14px;line-height:1.5;padding:9px 12px}
    #ia-log .av{font-size:12px}
    #ia-log table{display:block;max-width:100%;overflow-x:auto}
    #ia-log .ia-op{min-height:42px;font-size:13px}
    #ia-log .ia-enlaces a{padding:7px 10px;font-size:12.5px}
    #ia-pie{padding:10px 10px 12px;gap:8px}
    #ia-q{min-height:46px;padding:11px 13px}
    #ia-pie button{width:46px;height:46px;border-radius:12px}
  }`;

  const $ = (s) => document.querySelector(s);
  // `mapa`, `CAPAS` y `ponerCapa` son binding de script en index.html, no propiedades de window.
  // El visor los expone en window.OpenInfraES.ia; si no está, el chat no toca nada.
  const V = () => (window.OpenInfraES && window.OpenInfraES.ia) || null;

  function monta() {
    const st = document.createElement("style");
    st.textContent = CSS;
    document.head.appendChild(st);

    const btn = document.createElement("button");
    btn.id = "ia-btn";
    btn.type = "button";
    btn.title = "Pregunta al visor";
    btn.setAttribute("aria-label", btn.title);
    btn.setAttribute("aria-controls", "ia-caja");
    btn.setAttribute("aria-expanded", "false");
    btn.innerHTML = `<svg width="34" height="34" viewBox="0 0 32 32" aria-hidden="true">
      <path class="ia-logo" fill="currentColor" fill-rule="evenodd"
        d="M12 3h8a10 10 0 0 1 10 10v3a10 10 0 0 1-10 10h-6l-7 4q-1 .5-1-.8V24a10 10 0 0 1-4-8v-3A10 10 0 0 1 12 3Z
           M16 7.5a6.5 6.5 0 0 0-6.5 6.5c0 3.6 4 7 6.5 9 2.5-2 6.5-5.4 6.5-9A6.5 6.5 0 0 0 16 7.5Z
           M16 11.4a2.6 2.6 0 1 0 0 5.2 2.6 2.6 0 1 0 0-5.2Z"/>
      <path class="ia-close" d="M8 8l16 16M24 8 8 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>
    </svg>`;
    btn.onclick = () => alterna();

    const caja = document.createElement("div");
    caja.id = "ia-caja";
    caja.innerHTML = `
      <div id="ia-cab">Asistente · OpenInfraES
        <span class="est" id="ia-est">comprobando…</span>
        <button id="ia-x" type="button" title="Minimizar" aria-label="Minimizar">✕</button>
      </div>
      <div id="ia-log"></div>
      <div id="ia-pie">
        <input id="ia-q" type="text" placeholder="Pregunta o pide algo…" autocomplete="off">
        <button id="ia-ubi" type="button" title="Usar mi ubicación">📍</button>
        <button id="ia-mic" type="button" title="Hablar">🎙</button>
        <button id="ia-env" type="button" title="Enviar">➤</button>
      </div>`;
    document.body.append(btn, caja);

    $("#ia-env").onclick = () => envia($("#ia-q").value);
    $("#ia-q").addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); envia(e.target.value); }
    });
    $("#ia-mic").onclick = alternaVoz;
    $("#ia-ubi").onclick = () => {
      geoError = null;
      $("#ia-ubi").disabled = true;
      pideUbicacion(false).then((q) => {
        $("#ia-ubi").disabled = false;
        burbuja(q ? "Ubicación lista: puedo buscar a tu alrededor." : "Sigue sin ubicación.", "el");
      });
    };
    window.addEventListener("nap-viaje", e=>{
      if (typeof e.detail !== "string") return;
      alterna(true);
      envia(e.detail.slice(0,600));
    });
    $("#ia-x").onclick = () => alterna(false);

    // En móvil el permiso de ubicación casi nunca llega en el arranque: Safari/iOS lo pide con
    // un gesto del usuario y, si se descartó una vez, falla en silencio. Por eso se pide al abrir
    // (gratis) y, si no hay posición, se vuelve a pedir EN EL CLIC de enviar, que sí es gesto.
    pideUbicacion(true);
    salud();

    // Sondeo y enlace directo: `?ia=frase` abre el visor y hace la pregunta.
    // El resultado se publica en <html data-ia-*> para poder leerlo con --dump-dom.
    const doc = document.documentElement;
    doc.dataset.iaListo = "1";
    window.addEventListener("error", (e) => {
      doc.dataset.iaError = (e.message || "error").slice(0, 200);
    });
    const q = new URLSearchParams(location.search).get("ia");
    if (q) { alterna(true); setTimeout(() => envia(q), 1200); }
  }

  async function salud() {
    const est = $("#ia-est");
    try {
      const r = await fetch("/api/salud", { cache: "no-store" });
      const d = await r.json();
      est.textContent = d.estado === "ok" ? "servidor ok" : "sin datos";
      est.className = "est " + (d.estado === "ok" ? "ok" : "mal");
    } catch (e) {
      est.textContent = "sin servidor";
      est.className = "est mal";
    }
  }

  function alterna(encender) {
    abierto = encender === undefined ? !abierto : !!encender;
    $("#ia-caja").classList.toggle("on", abierto);
    const boton = $("#ia-btn");
    boton.classList.toggle("on", abierto);
    boton.setAttribute("aria-expanded", String(abierto));
    boton.title = abierto ? "Minimizar asistente" : "Pregunta al visor";
    boton.setAttribute("aria-label", boton.title);
  // En móvil la caja es una hoja a pantalla completa: el visor esconde su barra inferior (CSS en móvil).
  document.body.classList.toggle("ia-abierto", abierto);
    if (abierto) setTimeout(() => $("#ia-q").focus(), 80);
  }

  function burbuja(texto, quien) {
    const log = $("#ia-log");
    const d = document.createElement("div");
    d.className = "m " + (quien === "yo" ? "yo" : "el");
    d.textContent = texto;
    log.appendChild(d);
    log.scrollTop = log.scrollHeight;
    return d;
  }

  function tabla(filas) {
    if (!filas || !filas.length) return null;
    const t = document.createElement("table");
    t.innerHTML = "<tr><th>Municipio</th><th>MW</th><th>€/año</th></tr>" +
      filas.slice(0, 8).map((f) => `<tr><td>${esc(f.municipio || "—")}</td>
        <td>${Math.round(f.mw)}</td><td>${esc(f.renta ?? "—")}</td></tr>`).join("");
    return t;
  }

  // ---------------------------------------------------------------- ejecutar
  function capaDe(id) {
    const v = V();
    return v ? v.def(id) : null;
  }

  function encender(id) {
    // Las capas del GTFS (207k paradas, 32k líneas) no viven en CAPAS: las pinta
    // transporte-mapa.js con teselas. Se piden por su id propio.
    if (/^gtfs-/.test(id)) {
      const t = window.OpenInfraES && window.OpenInfraES.transporte;
      if (!t) return "sin motor de transporte";
      const que = id.slice(5);                 // gtfs-paradas, gtfs-bus, gtfs-rail, gtfs-ferry, gtfs-aereo
      const grupo = que === "lineas" ? ["bus", "rail", "ferry"] : [que];
      let ok = true;
      grupo.forEach((q) => { if (!t.poner(q, true)) ok = false; });
      return ok ? null : "no se pudo encender " + id;
    }
    const v = V();
    if (v) return v.encender(id) === false ? "no se pudo encender " + id : null;
    return "sin puente al mapa";
  }

  function filtrar(a) {
    const c = capaDe(a.id);
    if (!c) return "capa desconocida: " + a.id;
    const valores = Array.isArray(a.valor) ? a.valor : [a.valor];
    const campo = a.campo;
    c.__filtroIa = (f) => valores.indexOf((f.properties || {})[campo]) >= 0;
    c.filtro = c.__filtroIa;
    // si ya estaba cargada con el filtro anterior, se suelta y se vuelve a cargar
    const v = V();
    if (c.__cargada && v) {
      v.apagar(c.id);
      c.__cargada = false;
    }
    return encender(c.id);
  }

  function volar(a) {
    const v = V();
    const mapa = v ? v.mapa() : null;
    if (!mapa || !a.centro) return "sin mapa";
    const [lon, lat] = a.centro;
    // Zoom predecible: si el destino ya se ve (a menos de 20 km), NO se toca el zoom que tenías;
    // si está lejos, manda el del destino, que para eso es un viaje. Y solo se aleja cuando la
    // orden lo pide (`alejar`: una vista de provincia o de país). Antes cualquier acción podía
    // plantarte en la península entera y perdías lo que estabas mirando.
    let z;
    if (a.alejar) {
      z = a.zoom || 12;
    } else {
      const hasta = (window.L && mapa.distance) ? mapa.distance(mapa.getCenter(), window.L.latLng(lat, lon)) : 0;
      z = hasta > 20000 ? (a.zoom || 12) : Math.max(mapa.getZoom(), a.zoom || mapa.getZoom());
    }
    const quieto = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (quieto || typeof mapa.flyTo !== "function") {
      mapa.setView([lat, lon], z);
    } else {
      mapa.flyTo([lat, lon], z, { duration: 900 });
      // Red de seguridad: si la animación no arranca (pestaña en segundo plano, ahorro de batería),
      // el vuelo se completa de golpe. Sin esto, la orden se pierde sin error.
      setTimeout(() => {
        const c = mapa.getCenter();
        if (Math.abs(c.lat - lat) > 0.01 || Math.abs(c.lng - lon) > 0.01) mapa.setView([lat, lon], z);
      }, 1200);
    }
    if (a.etiqueta && window.L && typeof mapa.openPopup === "function") {
      window.L.popup({ closeButton: false, className: "ia-pin" })
        .setLatLng([lat, lon]).setContent("<b>" + esc(a.etiqueta) + "</b>").openOn(mapa);
    }
    return null;
  }

  // Rutas: el motor puede devolver varias opciones a la vez (coche, bici, andando). Se pintan
  // todas y se resalta la más rápida; en la ficha se cambia con un toque, sin volver a preguntar.
  let coleta = null;
  function ruta(a) {
    // Si cambia el par origen/destino se empieza de cero; si es el mismo, se acumulan las
    // opciones (coche, bici, andando) que manda el motor en acciones seguidas.
    const prev = coleta && coleta[0];
    const mismo = prev && prev.origen && a.origen
      && prev.origen.nombre === a.origen.nombre && prev.destino.nombre === a.destino.nombre;
    if (!mismo) coleta = [];
    coleta.push(a);
    clearTimeout(window.__iaRutaT);
    window.__iaRutaT = setTimeout(pintaRutas, 140);
    return null;
  }

  function durTxt(min) {
    return min >= 60 ? (min / 60).toFixed(1).replace(".", ",") + " h" : Math.round(min) + " min";
  }

  function activaRuta(i) {
    const ops = window.__iaRutaOps;
    if (!ops || !ops[i]) return;
    let bbox = null;
    ops.forEach((o, k) => {
      o.lineas.forEach((l) => {
        l.setStyle({ weight: k === i ? 6 : 3, opacity: k === i ? 0.95 : 0.28 });
        if (k === i) l.bringToFront();
      });
      if (k === i) {
        o.lineas.forEach((l) => { bbox = bbox ? bbox.extend(l.getBounds()) : l.getBounds(); });
      }
    });
    window.__iaRutaActiva = i;
    const mapa = V() ? V().mapa() : null;
    if (mapa && bbox) mapa.fitBounds(bbox.pad(0.12), { animate: false });
    document.querySelectorAll("#ia-log .ia-op").forEach((b, k) => {
      b.classList.toggle("on", k === i);
    });
    const cont = window.__iaRutaEnlaces;
    if (cont) {
      const a = ops[i].a;
      const links = a.enlaces || [];
      cont.innerHTML = links.map((e) =>
        `<a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.titulo)} ↗</a>`).join("");
      cont.style.display = links.length ? "" : "none";
    }
  }

  // Cada opción se dibuja en su capa. Las de coche/bici/pie son una polilínea; las de
  // transporte público, una por tramo con el color de su línea, y con el nombre al tocarlas.
  function capaDeRuta(a) {
    const g = L.layerGroup();
    const lineas = [];
    if (a.tipo === "ruta_tp") {
      (a.tramos || []).forEach((t) => {
        if (!t.geom || t.geom.length < 2) return;
        const l = L.polyline(t.geom.map((c) => [c[1], c[0]]), {
          color: t.color || a.color || "#3b82f6", weight: 5, opacity: 0.95,
        }).addTo(g);
        l.bindTooltip(`${esc(t.linea)}: ${esc(t.de)} → ${esc(t.a)} · ${esc(t.salida)}–${esc(t.llega)}`
          + (t.precio_eur != null ? ` · ${String(t.precio_eur).replace(".", ",")} €` : ""), { sticky: true });
        lineas.push(l);
      });
      if (!lineas.length && a.geom && a.geom.length > 1) {
        lineas.push(L.polyline(a.geom.map((c) => [c[1], c[0]]), {
          color: a.color || "#3b82f6", weight: 5, opacity: 0.95,
        }).addTo(g));
      }
    } else if (a.geom && a.geom.length > 1) {
      lineas.push(L.polyline(a.geom.map((c) => [c[1], c[0]]), {
        color: a.color || "#3b82f6", weight: 5, opacity: 0.95,
      }).addTo(g));
    }
    return { g, lineas };
  }

  function etiquetaRuta(a) {
    if (a.tipo === "ruta_tp") {
      const precio = (a.precio_eur != null)
        ? ` · <span class="ia-precio">${String(a.precio_eur).replace(".", ",")} €</span>` : "";
      return `<b>${esc(a.salida)} → ${esc(a.llega)}${precio}</b><span>${durTxt(a.min)} · ${esc((a.lineas || []).join(" + "))}</span>`;
    }
    const nombre = { coche: "en coche", bici: "en bici", pie: "andando" };
    return `<b>${esc(nombre[a.modo] || a.modo)}</b><span>${esc(String(a.km).replace(".", ","))} km · ${durTxt(a.min)}</span>`;
  }

  function pintaRutas() {
    const ops = (coleta || []).slice(0, 6);
    coleta = null;
    const v = V();
    const mapa = v ? v.mapa() : null;
    if (!mapa || !L || !ops.length) return "sin mapa";
    if (window.__iaRuta) { try { window.__iaRuta.remove(); } catch (e) {} }
    const g = L.layerGroup();
    window.__iaRutaOps = ops.map((a) => {
      const { g: capa, lineas } = capaDeRuta(a);
      g.addLayer(capa);
      return { capa, lineas, a };
    }).filter((o) => o.lineas.length);
    if (!window.__iaRutaOps.length) return "sin geometría";
    [[ops[0].origen, "A"], [ops[0].destino, "B"]].forEach(([p, letra]) => {
      if (!p || p.lat == null) return;
      L.marker([p.lat, p.lon], {
        icon: L.divIcon({ className: "ia-pin-ruta", html: letra, iconSize: [26, 26], iconAnchor: [13, 13] }),
        zIndexOffset: 900,
      }).bindTooltip(esc(p.nombre), { direction: "top" }).addTo(g);
    });
    g.addTo(mapa);
    window.__iaRuta = g;
    window.__iaRutaActiva = 0;

    const b = burbuja(ops[0].origen.nombre + " → " + ops[0].destino.nombre, "el");
    const sel = document.createElement("div");
    sel.className = "ia-ops";
    const notaTxt = (ops[0] && ops[0].fuente) ? ops[0].fuente
      : "Coche y bici: OSRM, sin tráfico. Transporte público: horarios del GTFS del NAP.";
    sel.innerHTML = window.__iaRutaOps.map((o, i) =>
      `<button class="ia-op${i === 0 ? " on" : ""}" data-op="${i}">${etiquetaRuta(o.a)}</button>`).join("")
      + `<div class="ia-nota">${esc(notaTxt)}</div>`;
    b.appendChild(sel);
    // Enlaces de compra del viaje barato: se refrescan con la opción activa.
    const enlaces = document.createElement("div");
    enlaces.className = "ia-enlaces";
    b.appendChild(enlaces);
    window.__iaRutaEnlaces = enlaces;
    sel.querySelectorAll(".ia-op").forEach((btn) => {
      btn.onclick = () => activaRuta(Number(btn.dataset.op));
    });

    activaRuta(0);
    const log = $("#ia-log");
    if (log) log.scrollTop = log.scrollHeight;
    return null;
  }

  function ficha(a) {
    const v = V();
    if (!v) return "sin puente al mapa";
    return v.ficha(a.html || "", a.titulo || "") ? null : "sin panel";
  }

  function mezclar(r) {
    // El mapa no repinta polígonos: enciende las plantas filtradas y marca los municipios que
    // encabezan el cruce. La tabla del chat lleva la cifra exacta. (La coropleta completa llega
    // con el motor de teselas.)
    const v = V();
    const mapa = v ? v.mapa() : null;
    const L = window.L;
    r.acciones.filter((a) => a.tipo === "filtrar").forEach(filtrar);
    r.acciones.filter((a) => a.tipo === "capa").forEach((a) => encender(a.id));
    const dg = (k, val) => { document.documentElement.dataset["iaMix" + k] = String(val); };
    dg("Mapa", !!mapa); dg("L", !!L); dg("Top", (r.top || []).length);
    if (!mapa || !L || !r.top) return;
    if (window.__iaMarcas) { window.__iaMarcas.remove(); }
    const g = L.layerGroup().addTo(mapa);
    const max = Math.max.apply(null, r.top.map((t) => t.mw).concat([1]));
    r.top.filter((t) => t.lat && t.lon).forEach((t) => {
      const radio = 8 + 16 * Math.sqrt(t.mw / max);
      L.circleMarker([t.lat, t.lon], {
        radius: radio, color: "#f59e0b", weight: 2, fillColor: "#f59e0b", fillOpacity: 0.18,
      }).bindTooltip(`${esc(t.municipio)}<br>${Math.round(t.mw)} MW · ${esc(t.renta)} €/año`,
        { permanent: false, direction: "top" }).addTo(g);
    });
    window.__iaMarcas = g;
    dg("Marcas", g.getLayers().length);
    const b = g.getBounds && g.getBounds();
    if (b && b.isValid()) mapa.fitBounds(b.pad(0.25), { animate: false });
  }

  function ejecuta(r) {
    const errores = [];
    const acciones = r.acciones || [];
    acciones.forEach((a) => {
      let e = null;
      if (a.tipo === "volar") e = volar(a);
      else if (a.tipo === "capa") e = encender(a.id);
      else if (a.tipo === "filtrar") e = filtrar(a);
      else if (a.tipo === "ruta" || a.tipo === "ruta_tp") e = ruta(a);
      else if (a.tipo === "ficha") e = ficha(a);
      else if (a.tipo === "marcar") { /* solo para el motor de teselas */ }
      if (e) errores.push(a.tipo + ": " + e);
    });
    if (r.verbo === "mezclar") mezclar(r);
    if (errores.length) console.warn("[ia]", errores.join(" · "));
    document.documentElement.dataset.iaVerbo = r.verbo || "";
    document.documentElement.dataset.iaAcciones = String(acciones.length);
    document.documentElement.dataset.iaTexto = (r.texto || "").slice(0, 300);
    document.documentElement.dataset.iaErrores = errores.join(" | ");
    // En móvil, la ficha (foto de cámara) va al panel grande: se pliega el chat para no taparla.
    // El historial se conserva y se reabre con el botón.
    if (window.innerWidth <= 720 && acciones.some((a) => a.tipo === "ficha")) alterna(false);
    const v = V(), m = v ? v.mapa() : null;
    if (m) {
      // El vuelo es animado: el centro definitivo se publica al terminar (moveend), no al lanzarlo.
      const publica = () => {
        const c = m.getCenter();
        document.documentElement.dataset.iaCentro = c.lat.toFixed(4) + "," + c.lng.toFixed(4);
        document.documentElement.dataset.iaZoom = m.getZoom().toFixed(2);
      };
      publica();
      m.once("moveend", publica);
    }
    const pd = document.getElementById("panel-dato");
    document.documentElement.dataset.iaPanel = pd && !pd.hidden
      ? (document.querySelector("#panel-dato img") ? "imagen" : "texto") : "cerrado";
    return errores;
  }

  async function envia(texto) {
    texto = (texto || "").trim();
    if (!texto) return;
    $("#ia-q").value = "";
    burbuja(texto, "yo");
    const esperando = burbuja("calculando…", "el");
    const env = $("#ia-env");
    if (env) env.disabled = true;
    const cuerpo = { q: texto, mapa: V()?.contexto?.() };
    if (hilo.length) cuerpo.historial = hilo.slice(-6).map(m => ({
      role: m.role, content: m.content.slice(0, 1200)
    }));
    // «cerca», «aquí», «dónde» no se pueden contestar sin posición: se pide AQUÍ, en el gesto del
    // envío, que es cuando el móvil deja enseñar el diálogo de permiso.
    if (!posicion && /\b(cerca|cercan|aqu[ií]|al lado|alrededor|mi ubicaci[oó]n|d[oó]nde estoy|d[oó]nde hay)\b/i.test(texto)) {
      esperando.textContent = "pidiendo tu ubicación…";
      await pideUbicacion(false);
      esperando.textContent = "calculando…";
    }
    if (posicion) { cuerpo.lat = posicion.lat; cuerpo.lon = posicion.lon; }
    const bytes = () => new TextEncoder().encode(JSON.stringify(cuerpo)).length;
    while (cuerpo.historial?.length && bytes() > 32768) cuerpo.historial.splice(0, 2);
    if (bytes() > 32768 && cuerpo.mapa) {
      cuerpo.mapa = { bbox: cuerpo.mapa.bbox, zoom: cuerpo.mapa.zoom };
    }
    try {
      // Un despliegue, un reinicio o un proxy que corta a los 60 s dejaban al usuario en «no hay
      // conexión» con la pregunta perdida. Ahora se reintenta dos veces, diciendo qué pasa.
      let r = null, d = null;
      for (let intento = 0; intento < 3; intento++) {
        try {
          r = await fetch("/api/chat", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify(cuerpo),
          });
          if (r.ok) { d = await r.json(); break; }
          if (r.status < 500 && r.status !== 408) {
            d = {error: r.status === 413 ? "La consulta es demasiado larga. Acorta la pregunta." :
              r.status === 429 ? "Demasiadas consultas. Espera un momento." :
              "Revisa la consulta (HTTP " + r.status + ")."};
            break;
          }
          d = null;
        } catch (e) { d = null; }
        if (intento < 2) {
          esperando.textContent = "el servidor no responde, reintento en " + (intento === 0 ? 4 : 10) + " s…";
          await espera((intento === 0 ? 4 : 10) * 1000);
          esperando.textContent = "calculando…";
        }
      }
      if (!d) {
        esperando.remove();
        if (env) env.disabled = false;
        burbuja("El servidor no contesta (puede estar desplegando). Espera un minuto y vuelve a enviar.",
                "el");
        return;
      }
      esperando.remove();
      if (env) env.disabled = false;
      if (d.error) { burbuja("El asistente no está disponible: " + d.error, "el"); return; }
      const b = burbuja(d.texto || "(sin texto)", "el");
      for (const f of d.fuentes || []) {
        const url = f.enlace_productor || f.url || "";
        const enlace = /^https?:\/\//i.test(url);
        const el = document.createElement(enlace ? "a" : "small");
        el.style.display = "block";
        el.textContent = [f.organismo, f.capa, f.fecha_dato || "sin fecha",
          f.caducado && "caducado", !f.enlace_productor && "origen directo sin confirmar"].filter(Boolean).join(" · ");
        if (enlace) {
          el.href = url;
          el.target = "_blank";
          el.rel = "noopener noreferrer";
        }
        b.appendChild(el);
      }
      hilo.push({ role: "user", content: texto },
                { role: "assistant", content: d.texto || "" });
      while (hilo.length > 12) hilo.shift();
      const t = tabla(d.top);
      if (t) b.appendChild(t);
      if (d.alternativas && d.alternativas.length) {
        const s = document.createElement("div");
        s.className = "av";
        s.textContent = "También: " + d.alternativas.join(" · ");
        $("#ia-log").appendChild(s);
      }
      ejecuta(d);
    } catch (e) {
      esperando.remove();
      if (env) env.disabled = false;
      burbuja("No hay conexión con el servidor del asistente.", "el");
    }
  }

  // El dictado falla sin decir por qué: en iOS el permiso del micrófono no se pide solo, y
  // cualquier error de start() se quedaba en una excepción muda. Ahora se pide permiso primero,
  // se captura el fallo y se cuenta en el hilo lo que ha pasado.
  function diVoz(t) { burbuja(t, "el"); }

  // --- dictado -------------------------------------------------------------------------------
  // Antes sólo se usaba la Web Speech API del navegador: en Firefox no existe y en Chrome/iOS
  // depende del servicio de dictado de Google/Apple, que falla en redes que lo cortan, dentro de
  // apps embebidas y a veces sin decir nada. Ahora se graba con MediaRecorder y transcribe el
  // servidor con whisper (POST /api/transcribir). La Web Speech API queda como respaldo.
  let grabador = null, trozos = [], corte = null, transcribiendo = false;

  function tipoAudio() {
    if (!window.MediaRecorder || !window.MediaRecorder.isTypeSupported) return "";
    const tipos = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4",
                   "audio/ogg;codecs=opus", "audio/ogg"];
    for (let i = 0; i < tipos.length; i++) {
      try { if (MediaRecorder.isTypeSupported(tipos[i])) return tipos[i]; } catch (e) { /* sigue */ }
    }
    return "";
  }

  function suelta(stream) {
    try { stream.getTracks().forEach((t) => t.stop()); } catch (e) { /* ya parado */ }
  }

  function cortaGrabacion() {
    try { if (grabador && grabador.state === "recording") grabador.stop(); } catch (e) { /* ya */ }
  }

  async function alternaVoz() {
    const mic = $("#ia-mic");
    if (transcribiendo) return;
    if (grabador) { cortaGrabacion(); return; }
    if (!window.isSecureContext) {
      diVoz("El micrófono solo va en https. Abre el visor por su dirección segura.");
      return;
    }
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return alternaVozClasica();
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (e) {
      const n = (e && e.name) || "";
      diVoz(n === "NotAllowedError" || n === "SecurityError"
        ? "El navegador tiene bloqueado el micrófono para esta web. Permítelo en los ajustes del sitio y vuelve a darle."
        : "No puedo abrir el micrófono (" + (n || "error") + "). Escribe la pregunta.");
      return;
    }
    const tipo = tipoAudio();
    if (!tipo) { suelta(stream); return alternaVozClasica(); }
    try {
      grabador = new MediaRecorder(stream, { mimeType: tipo });
    } catch (e) { suelta(stream); grabador = null; return alternaVozClasica(); }
    trozos = [];
    grabador.ondataavailable = (ev) => { if (ev.data && ev.data.size) trozos.push(ev.data); };
    grabador.onstop = () => {
      if (corte) { clearTimeout(corte); corte = null; }
      suelta(stream);
      mic.classList.remove("on");
      const blob = new Blob(trozos, { type: tipo });
      trozos = [];
      grabador = null;
      enviaAudio(blob, tipo);
    };
    grabador.start();
    mic.classList.add("on");
    diVoz("Te escucho… vuelve a darle al micro para terminar.");
    // Tope de 30 s: mejor cortar solo que subir un audio enorme.
    corte = setTimeout(cortaGrabacion, 30000);
  }

  async function enviaAudio(blob, tipo) {
    const mic = $("#ia-mic");
    transcribiendo = true;
    mic.classList.add("espera");
    const esperando = burbuja("transcribiendo…", "el");
    try {
      const r = await fetch("/api/transcribir", {
        method: "POST",
        headers: { "Content-Type": tipo.split(";")[0] },
        body: blob,
      });
      let d = {};
      try { d = await r.json(); } catch (e) { /* respuesta sin json */ }
      esperando.remove();
      if (!r.ok || !d.texto) {
        diVoz("No he podido transcribir el audio" + (d.error ? ": " + d.error : ".") +
              " Escribe la pregunta.");
        return;
      }
      envia(d.texto);
    } catch (e) {
      esperando.remove();
      diVoz("No hay conexión con el servidor para transcribir. Escribe la pregunta.");
    } finally {
      transcribiendo = false;
      mic.classList.remove("espera");
    }
  }

  // Respaldo: la Web Speech API del navegador, sólo si no hay MediaRecorder.
  async function alternaVozClasica() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    const mic = $("#ia-mic");
    if (escuchando) { reconocedor && reconocedor.stop(); return; }
    if (!window.isSecureContext) {
      diVoz("El micrófono solo va en https. Abre el visor por su dirección segura.");
      return;
    }
    if (!SR) {
      diVoz("Este navegador no dicta. En iPhone, abre el visor en Safari (no dentro de otra app).");
      return;
    }
    mic.classList.add("on");
    // En iOS el micrófono no arranca si antes no se ha concedido el permiso: se pide aquí.
    try {
      if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.getTracks().forEach((t) => t.stop());
      }
    } catch (e) {
      mic.classList.remove("on");
      const n = (e && e.name) || "";
      diVoz(n === "NotAllowedError" || n === "SecurityError"
        ? "El navegador tiene bloqueado el micrófono para esta web. Permítelo en los ajustes del sitio y vuelve a darle."
        : "No puedo abrir el micrófono (" + (n || "error") + "). Escribe la pregunta.");
      return;
    }
    reconocedor = new SR();
    reconocedor.lang = "es-ES";
    reconocedor.interimResults = false;
    reconocedor.maxAlternatives = 1;
    reconocedor.onstart = () => { escuchando = true; mic.classList.add("on"); };
    reconocedor.onend = () => { escuchando = false; mic.classList.remove("on"); };
    reconocedor.onerror = (ev) => {
      escuchando = false;
      mic.classList.remove("on");
      const e = (ev && ev.error) || "";
      const dicho = {
        "not-allowed": "Micrófono bloqueado. Permítelo en los ajustes del sitio.",
        "service-not-allowed": "El navegador no deja usar su servicio de dictado.",
        "audio-capture": "No encuentra micrófono. ¿Está ocupado por otra app?",
        "no-speech": "No te he oído. Prueba otra vez más cerca del micro.",
        "network": "El dictado necesita conexión y no la tiene.",
        aborted: "",
      }[e];
      if (dicho) diVoz(dicho);
    };
    reconocedor.onresult = (ev) => {
      const t = ((ev.results && ev.results[0] && ev.results[0][0] || {}).transcript || "").trim();
      if (t) envia(t);
    };
    try {
      reconocedor.start();
    } catch (e) {
      escuchando = false;
      mic.classList.remove("on");
      diVoz("No puedo empezar a escuchar (" + ((e && e.name) || "error") + "). Escribe la pregunta.");
    }
  }

  window.IA = { envia, ejecuta, alterna, acciones: () => (window.__iaAcciones || []) };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", monta);
  } else {
    monta();
  }
})();
