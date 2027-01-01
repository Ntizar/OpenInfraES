// Durante la rueda, Canvas dibuja las geometrías visibles. En reposo el SVG
// de Leaflet se encarga de seleccionar los elementos y abrir sus fichas.
const SvgConLienzo = L.SVG.extend({
  _iniciarLienzo() {
    if (!this._lienzo) {
      this._lienzo = document.createElement("canvas");
      this._lienzo.style.pointerEvents = "none";
      this._ctx = this._lienzo.getContext("2d");
      this.getPane().appendChild(this._lienzo);
    }
    const ctx = this._ctx, canvas = this._lienzo;
    if (!ctx) return null;
    const mapa = this._map, size = mapa.getSize(), dpr = window.devicePixelRatio || 1;
    const ancho = Math.round(size.x * dpr), alto = Math.round(size.y * dpr);
    if (canvas.width !== ancho || canvas.height !== alto) {
      canvas.width = ancho;
      canvas.height = alto;
      canvas.style.width = size.x + "px";
      canvas.style.height = size.y + "px";
    }
    const min = mapa.containerPointToLayerPoint([0, 0]);
    L.DomUtil.setPosition(canvas, min);
    canvas.hidden = false;
    this._container.style.display = "none";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, size.x, size.y);
    const k = mapa.getZoomScale(mapa.getZoom(), this._zoom);
    const delta = this._origen.multiplyBy(k).subtract(mapa.getPixelOrigin()).subtract(min);
    return { ctx, k, delta, size };
  },
  _mostrarSvg() {
    if (this._lienzo && !this._lienzo.hidden) {
      this._lienzo.hidden = true;
      this._container.style.display = "";
    }
  },
  _onAnimZoom(e) {
    this._mostrarSvg();
    L.SVG.prototype._onAnimZoom.call(this, e);
  },
  _destroyContainer() {
    this._lienzo?.remove();
    this._lienzo = this._ctx = null;
    L.SVG.prototype._destroyContainer.call(this);
  }
});

// Aplicar el zoom dentro del SVG: vector-effect conserva el ancho de los
// trazos al transformar el grupo, pero no al ampliar el SVG como una imagen.
const SvgTrazos = SvgConLienzo.extend({
  _initContainer() {
    L.SVG.prototype._initContainer.call(this);
    this._rootGroup.classList.add("trazos", "leaflet-zoom-animated");
  },
  _update() {
    if (this._map._animatingZoom && this._bounds) return;
    L.SVG.prototype._update.call(this);
    this._origen = this._map.getPixelOrigin();
    this._rootGroup.removeAttribute("transform");
  },
  _onZoom(e) {
    // Al alejarse, incorporar las carreteras que entran por los bordes antes
    // de terminar el gesto. El margen evita reproyectar en cada fotograma.
    if (this._cobertura && !this._cobertura.contains(this._map.getBounds())) this._update();
    const lienzo = (e.flyTo || e.pinch) && this._iniciarLienzo();
    if (lienzo) {
      this._pintarTrazos(lienzo);
      return;
    }
    this._mostrarSvg();
    L.SVG.prototype._onZoom.call(this);
  },
  _pintarTrazos({ ctx, k, delta }) {
    ctx.translate(delta.x, delta.y);
    ctx.scale(k, k);
    if (!this._visibles) {
      this._visibles = Array.from(this._rootGroup.children, nodo => this._map._targets[L.Util.stamp(nodo)])
        .filter(layer => layer?.__trazado);
    }
    for (const layer of this._visibles) {
      const o = layer.options;
      if (o.fill) {
        ctx.fillStyle = o.fillColor || o.color;
        ctx.globalAlpha = o.fillOpacity;
        ctx.fill(layer.__trazado, o.fillRule || "evenodd");
      }
      if (o.stroke && o.weight) {
        ctx.strokeStyle = o.color;
        ctx.globalAlpha = o.opacity;
        ctx.lineWidth = o.weight / k;
        ctx.lineCap = o.lineCap;
        ctx.lineJoin = o.lineJoin;
        ctx.stroke(layer.__trazado);
      }
    }
  },
  _removePath(layer) {
    this._visibles = null;
    layer.__trazado = null;
    L.SVG.prototype._removePath.call(this, layer);
  },
  // Leaflet reproyecta todos los vértices en zoomend. Hacerlo al actualizar
  // la vista permite descartar primero las geometrías por su caja geográfica.
  _onZoomEnd() { this._mostrarSvg(); },
  _updatePaths() {
    const map = this._map;
    const vista = L.latLngBounds(map.layerPointToLatLng(this._bounds.min), map.layerPointToLatLng(this._bounds.max));
    this._cobertura = vista;
    const origen = map.getPixelOrigin();
    for (const id in this._layers) {
      const layer = this._layers[id];
      /* Un `CircleMarker` no tiene `getBounds` (sólo polígonos y polilíneas): su caja es su propio
         punto. Sin esta salida, cualquier capa vectorial con puntos sueltos —la red de hidrógeno
         trae cinco estaciones de compresión— petaba al mover el mapa. */
      const caja = layer.getBounds ? layer.getBounds()
        : (layer.getLatLng ? L.latLngBounds(layer.getLatLng(), layer.getLatLng()) : null);
      if (!caja || !vista.intersects(caja)) {
        if (layer._parts?.length) {
          layer._parts = [];
          this._setPath(layer, "M0 0");
        }
        continue;
      }
      if (layer.__origenProyectado !== origen) {
        layer._project();
        layer.__origenProyectado = origen;
      }
      layer._update();
    }
  },
  _setPath(layer, d) {
    const path = layer._path;
    if (path.getAttribute("d") === d) return;
    this._visibles = null;
    layer.__trazado = d === "M0 0" ? null : new Path2D(d);
    path.style.display = layer.__trazado ? "" : "none";
    L.SVG.prototype._setPath.call(this, layer, d);
  },
  _updateTransform(centro, z) {
    const escala = this._map.getZoomScale(z, this._zoom);
    const delta = this._origen.multiplyBy(escala).subtract(this._map._getNewPixelOrigin(centro, z));
    this._rootGroup.setAttribute("transform", `translate(${delta.x} ${delta.y}) scale(${escala})`);
  }
});
/* escala de color para capas con magnitud: verde barato -> rojo caro */


/* Rampa continua: el color de un punto dice cuánto vale su magnitud (verde = poco, rojo = mucho).
   Misma paleta que el resto del visor, sin inventar un lenguaje nuevo. */
function colorRampa(t) {
  const par = [[52, 211, 153], [250, 204, 21], [239, 68, 68]];
  t = Math.max(0, Math.min(1, t));
  const x = t * (par.length - 1), i = Math.min(par.length - 2, Math.floor(x)), f = x - i;
  const a = par[i], b = par[i + 1];
  return "rgb(" + [0, 1, 2].map(k => Math.round(a[k] + (b[k] - a[k]) * f)).join(",") + ")";
}
const colorDe = (c, p) => {
  if(c.tema)return lecturaMapa.clase(c.tema,p);
  if (c.colorCampo && p) {
    const v = p[c.colorCampo];
    if(v==null || v==="")return lecturaMapa.gris;
    return colorSeguro(c.colores ? c.colores[v] : v, lecturaMapa.gris);
  }
  if (c.colorPorEscala && c.escala && p) {
    const raw = p[c.escala.campo];
    if (lecturaMapa.numero(raw)===null) return lecturaMapa.gris;
    const v = lecturaMapa.numero(raw);
    if (v!==null) {
      const e = c.escala;
      const t = e.log
        ? (Math.log10(Math.max(v, 1e-6)) - Math.log10(e.min)) / (Math.log10(e.max) - Math.log10(e.min))
        : (v - e.min) / (e.max - e.min);
      return colorRampa(t);
    }
  }
  return c.color;
};
// Borde claro u oscuro según luminancia relativa. Se comparte entre SVG y lienzo.
const bordesPunto = new Map();
function bordePunto(color) {
  if (bordesPunto.has(color)) return bordesPunto.get(color);
  const hex = /^#([a-f\d]{3}|[a-f\d]{6})$/i.exec(color);
  const rgb = hex ? (hex[1].length === 3 ? [...hex[1]].map(x => x+x) : hex[1].match(/../g)).map(x => parseInt(x,16))
                  : String(color).match(/\d+/g);
  if (!rgb || rgb.length < 3) return "#fff";
  const [r,g,b] = rgb.map(n => {
    const v = n/255;
    return v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4;
  });
  const borde = .2126*r + .7152*g + .0722*b > .19 ? "#07111e" : "#fff";
  if (bordesPunto.size < 2048) bordesPunto.set(color, borde);
  return borde;
}
function estiloPunto(fillColor, radio) {
  return { radius: Math.max(4.5, radio), fillColor, fillOpacity: 1,
           color: bordePunto(fillColor), weight: 1.5, opacity: 1 };
}
const radioDe = (c, p) => {
  // radio por magnitud: usa el campo que declare `escala.campo` y lo normaliza.
  // Antes estaba fijado a `p.magnitud`, asi que solo servia para sismos.
  if (c.radioPorMagnitud) {
    const e = c.escala || {};
    const v = Number(p[e.campo || "magnitud"]) || 0;
    const min = (e.min !== undefined) ? e.min : 0;
    const max = (e.max !== undefined) ? e.max : v;
    let t;
    if (e.log) {
      // potencia: la mediana son 2,5 MW y el maximo 2.017. En lineal casi todo cae en el mismo
      // tamano; en logaritmica se separan las grandes de las miniaturas.
      const lv = Math.log10(Math.max(v, 1e-3));
      const lmin = Math.log10(Math.max(min, 1e-3));
      const lmax = Math.log10(Math.max(max, min * 1.01));
      t = Math.max(0, Math.min(1, (lv - lmin) / (lmax - lmin)));
    } else {
      t = (max > min) ? Math.max(0, Math.min(1, (v - min) / (max - min))) : 0.5;
    }
    return 4.5 + t * 9.5;           // 4,5 px a 14 px
  }
  const rmin = c.radioMin || c.radio || 4.5, rmax = c.radioMax || 11;
  if (!c.magnitud) return rmin;
  return Math.max(rmin, Math.min(rmax, Math.sqrt(p[c.magnitud] || 0) / 1.6));
};

/* ---------- agregación propia por rejilla, medida en PÍXELES (sin plugin) ----------
   Una burbuja ocupa hasta 36 px de diámetro, así que lo que manda no es una celda en grados sino
   cuántas burbujas caben sin pisarse. La fórmula anterior era en grados (0,72° a zoom 5 = 16 px
   de pantalla): salían cientos de burbujas de 36 px solapadas — una alfombra naranja que tapaba
   España y que además pesaba como miles de nodos DOM.
   Ahora la rejilla se pide en píxeles: separación de ~34 px como mínimo y un objetivo de burbujas
   por pantalla, el mismo a cualquier zoom. El tamaño en grados sale de la escala del nivel.
   Resultado: ~100 burbujas en escritorio y ~60 en móvil, y nunca más de eso por capa, en vez de
   20.000 marcas. Al acercarse, las celdas se encogen en grados y los puntos se van separando solos
   hasta quedar sueltos (la celda con un solo punto se dibuja como punto). */
const BURBUJAS_OBJETIVO = 100, BURBUJAS_MOVIL = 60, SEPARACION_MIN_PX = 34;
const COS_LAT_ES = Math.cos(40 * Math.PI / 180);   // 1° de longitud son 0,77° de latitud en España

function pxPorGrado(z) { return (256 * Math.pow(2, z)) / 360; }

// Cada lote (resumen, descarga o filtro) tiene su propio índice y se libera con él.
const indicesPuntos = new WeakMap();
function candidatosPuntos(feats, s, n, o, e) {
  if (feats.length < 1500) return feats;
  const sur = Math.floor(s * 4), norte = Math.floor(n * 4);
  const oeste = Math.floor(o * 4), este = Math.floor(e * 4);
  if ((norte-sur+1)*(este-oeste+1) > feats.length / 4) return feats;
  let indice = indicesPuntos.get(feats);
  if (!indice || indice.total !== feats.length) {
    indice = { filas: new Map(), total: feats.length, i: 0 };
    indicesPuntos.set(feats, indice);
    // Sin bloquear un fotograma al cargar una capa grande. Mientras se construye,
    // conservar el recorrido completo para que nunca falten objetos.
    const diferir = typeof window !== "undefined" && feats.length > 10000;
    function avanzar() {
      if (indicesPuntos.get(feats) !== indice) return;
      const inicio = performance.now();
      const filas = indice.filas;
      while (indice.i < indice.total) {
        const i = indice.i++;
        const p = puntoDe(feats[i].geometry);
        if (p) {
          const y = Math.floor(p[1]*4), x = Math.floor(p[0]*4);
          if (!filas.has(y)) filas.set(y, new Map());
          const fila = filas.get(y);
          if (!fila.has(x)) fila.set(x, []);
          fila.get(x).push(i);
        }
        if (diferir && !(indice.i % 512) && performance.now()-inicio >= 4) {
          programar();
          return;
        }
      }
    }
    function programar() {
      if (window.requestIdleCallback) window.requestIdleCallback(avanzar, {timeout: 100});
      else setTimeout(avanzar, 16);
    }
    if (diferir) programar();
    else avanzar();
  }
  if (indice.i < indice.total) return feats;
  const ids = [];
  for (let y = sur; y <= norte; y++) {
    const fila = indice.filas.get(y);
    if (!fila) continue;
    for (let x = oeste; x <= este; x++) {
      const lote = fila.get(x);
      if (!lote) continue;
      if (ids.length + lote.length > feats.length / 4) return feats;
      for (const i of lote) ids.push(i);
    }
  }
  // Conservar el orden de selección, los empates de color y las fichas.
  return ids.sort((a,b) => a-b).map(i => feats[i]);
}

function pasoPuntos(c, z, vista) {
  /* La agregación va por NIVELES ENTEROS: con zoom a cuartos, 6,25 y 6,75 tienen la misma rejilla,
     así que no se reagrupa ni se repinta hasta cruzar el nivel. Antes cada cuarto de zoom
     reconstruía todas las capas y el mapa daba tirones en cada muesca de rueda. */
  z = Math.floor(z);
  const feats = datos[c.id] || (RESUMEN[c.id] && RESUMEN[c.id].feats);
  if (!feats || !feats.length) return null;
  const v = vista || mapa.getBounds();
  const s = v.getSouth(), n = v.getNorth(), o = v.getWest(), e = v.getEast();
  const movil = innerWidth < 640;
  const objetivo = movil ? BURBUJAS_MOVIL : BURBUJAS_OBJETIVO;
  /* Una pasada (con salida temprana): cuántos puntos caen en la vista. Si caben sueltos sin
     taparse, no se agrupa — una capa de 7 nucleares o 45 puertos se dibuja entera y se lee mejor
     que en burbujas de 3. */
  const candidatos = candidatosPuntos(feats, s, n, o, e);
  let dentro = 0;
  for (const f of candidatos) {
    const p = puntoDe(f.geometry);
    if (p && p[1] >= s && p[1] <= n && p[0] >= o && p[0] <= e && ++dentro > objetivo) break;
  }
  if (dentro <= objetivo) return null;
  /* Rejilla cuyo lado son `px` píxeles de pantalla, pasada a grados con la escala del nivel y
     corregida por la latitud: la celda sale casi cuadrada en pantalla, no estirada. */
  let px = Math.sqrt((mapa.getSize().x * mapa.getSize().y) / (movil ? BURBUJAS_MOVIL : BURBUJAS_OBJETIVO));
  px = Math.max(SEPARACION_MIN_PX, Math.min(px, 150));
  let paso = px * COS_LAT_ES / pxPorGrado(z);
  /* Donde el mapa está muy lleno (costa, áreas metropolitanas) la rejilla aún da más celdas de las
     que se leen: se engorda hasta que quepan. Lo que manda es que el mapa se lea. */
  for (let intento = 0; intento < 4; intento++) {
    const celdas = new Set();
    for (const f of candidatos) {
      const p = puntoDe(f.geometry);
      if (!p || p[1] < s || p[1] > n || p[0] < o || p[0] > e) continue;
      celdas.add(Math.floor(p[1] / paso) + ":" + Math.floor(p[0] / paso));
      if (celdas.size > objetivo * 1.3) break;
    }
    if (celdas.size <= objetivo * 1.3) break;
    paso *= 1.4;
  }
  return paso;
}

// En capas pequeñas basta con compensar el radio en el SVG. Las densas
// comparten un lienzo por capa para evitar recalcular el estilo de cada círculo.
const MIN_PUNTOS_EN_LIENZO = 64;
const SvgPuntos = SvgConLienzo.extend({
  _onZoom(e) {
    const marcas = this.options.capa.__marcas;
    const lienzo = (e.flyTo || e.pinch) && marcas?.size >= MIN_PUNTOS_EN_LIENZO && this._iniciarLienzo();
    if (lienzo) {
      const { ctx, k, delta, size } = lienzo;
      for (const m of marcas.values()) {
        const x = m._point.x * k + delta.x, y = m._point.y * k + delta.y;
        const r = Math.max(1, Math.round(m._radius)), o = m.options;
        if (x + r < 0 || x - r > size.x || y + r < 0 || y - r > size.y) continue;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, 2 * Math.PI);
        ctx.fillStyle = o.fillColor;
        ctx.globalAlpha = o.fillOpacity;
        ctx.fill();
        ctx.strokeStyle = o.color;
        ctx.globalAlpha = o.opacity;
        ctx.lineWidth = o.weight;
        ctx.stroke();
      }
      return;
    }
    this._mostrarSvg();
    L.SVG.prototype._onZoom.call(this);
    const inversa = this._map.getZoomScale(this._zoom, this._map.getZoom());
    this._container.style.setProperty("--escala-radio", inversa);
  },
  _onZoomEnd() {
    this._mostrarSvg();
    L.SVG.prototype._onZoomEnd.call(this);
  },
  _update() {
    L.SVG.prototype._update.call(this);
    this._origen = this._map.getPixelOrigin();
    if (this._zoom === this._map.getZoom()) this._container.style.removeProperty("--escala-radio");
  }
});

/* Un punto, sea Point o MultiPoint. Los nucleos del IGN vienen como MultiPoint y el codigo
   hacia `const [lng, lat] = coordinates`: con un array dentro, `lat` era `undefined` y ninguno
   de los 37.469 nucleos se pintaba jamas. Las capas de puntos pasan todas por aqui. */
function puntoDe(g) {
  if (!g) return null;
  let a = g.coordinates;
  while (Array.isArray(a) && Array.isArray(a[0])) a = a[0];
  return (Array.isArray(a) && a.length >= 2 && typeof a[0] === "number") ? a : null;
}

/* ---------- resumen previo: burbujas antes de que llegue el GeoJSON ----------
   Una capa de puntos pesa 1-10 MB y entre descarga y `JSON.parse` pasan segundos con el mapa
   vacío. `scripts/resumen_puntos.py` deja la misma capa agregada en 0,05° (50-100 KB, ~2 %), y
   aquí se pinta al instante con la cifra real de cada celda. Cuando llega el fichero completo se
   repinta con los puntos de verdad. */
const RESUMEN = {};                    // id -> {total, feats} ya convertido a features
function pedirResumen(c) {
  if (c.__resumenPedido || !c.__encendida) return;
  c.__resumenPedido = true;
  const {signal} = c.__peticion;
  fetch(`datos/resumen/${c.id}.json?v=${VER_DATOS}`, {signal})
    .then(r => r.ok ? r.json() : null)
    .then(d => {
      if (signal.aborted || datos[c.id] || !d || !d.celdas || !d.celdas.length) return;
      RESUMEN[c.id] = {
        total: d.total,
        feats: d.celdas.map(([lat, lng, n]) => ({
          type: "Feature",
          geometry: { type: "Point", coordinates: [lng, lat] },
          properties: { __n: n }
        }))
      };
      // Sólo se pinta si el GeoJSON completo no ha llegado ya.
      if (!datos[c.id] && c.__encendida && !fueraDeBanda(c, mapa.getZoom())) {
        c.__paso = undefined; c.__nivel = undefined; c.__vista = null;
        encolarPintado();
      }
    })
    .catch(() => {});
}

function pintarPuntos(c) {
  const completo = datos[c.id];
  if(c.soloTabla)return;
  const feats = completo || (RESUMEN[c.id] && RESUMEN[c.id].feats);
  if (!feats) return;
  const z = mapa.getZoom();
  const vista = mapa.getBounds();
  const paso = pasoPuntos(c, z, vista);
  const nivel = Math.floor(z);
  const mismoNivel = c.__paso === paso;
  /* La caché incluye el NIVEL, no el zoom exacto: los cuartos de nivel no repintan nada (Leaflet
     ya escala los puntos con `--escala-radio`). Con paso `null` (puntos sueltos) sin el nivel la
     vista nueva quedaba «contenida» en la anterior y no se repintaba nunca: a zoom de ciudad
     seguían dibujados los puntos de toda España. */
  if (mismoNivel && c.__nivel === nivel && c.__vista && c.__vista.contains(vista)) return;
  /* Con la rejilla en píxeles, una capa nunca pasa de ~190 marcas (burbujas o puntos) por
     pantalla: no hace falta un tope de emergencia como el `TOPE_MARCAS` anterior, que agrupaba a
     destiempo y dejaba el mapa a medio pintar. */
  const individual = paso === null;
  if (!c.__panel) {
    const pane = "puntos-" + c.id;
    c.__panel = mapa.createPane(pane);
    c.__panel.classList.add("puntos-pane");
    c.__renderer = new SvgPuntos({ pane, padding: 0.15, capa: c });
    c.__panel.addEventListener("transitionend", e => {
      if (e.target === c.__panel && e.propertyName === "opacity" &&
          c.__panel.classList.contains("cambiando") && !mapa._animatingZoom) {
        actualizarGrupoEnZoom(c);
      }
    });
  }
  /* El paso puede haber cambiado por el tope de marcas: se rehace la agrupación si toca. */
  const margen = vista.pad(0.25);
  if (individual) {
    c.__grupos = null;
    c.__zonaGrupos = null;
  } else if (c.__paso !== paso || !c.__zonaGrupos?.contains(margen)) {
    const zona = c.__zonaGrupos = margen.pad(0.25);
    // Una celda completa alrededor conserva los centroides y las fichas del borde.
    const lote = candidatosPuntos(feats, zona.getSouth()-paso, zona.getNorth()+paso,
                                  zona.getWest()-paso, zona.getEast()+paso);
    const celdas = new Map();
    for (const f of lote) {
      const p = puntoDe(f.geometry);
      if (!p) continue;
      const k = Math.floor(p[1] / paso) + ":" + Math.floor(p[0] / paso);
      let g = celdas.get(k);
      if (!g) {
        g = { items: [], lat: 0, lng: 0 };
        celdas.set(k, g);
      }
      g.items.push(f);
      g.lat += p[1];
      g.lng += p[0];
    }
    c.__grupos = Array.from(celdas.values());
    for (const g of c.__grupos) {
      g.lat /= g.items.length;
      g.lng /= g.items.length;
    }
  }

  c.__paso = paso;
  c.__zoom = z;
  c.__nivel = nivel;
  c.__vista = margen;
  const anteriores = c.__marcas || new Map();
  const marcas = new Map();
  /* Filtro por vista con cuatro comparaciones numéricas en vez de `LatLngBounds.contains([lat,lng])`:
     eso creaba un array y llamaba a un método por cada uno de los ~250.000 puntos de las capas de
     puntos en cada cambio de zoom. */
  const vb = c.__vista, vS = vb.getSouth(), vN = vb.getNorth(), vO = vb.getWest(), vE = vb.getEast();
  function mostrar(f, lat, lng, items) {
    if (!(lat >= vS && lat <= vN && lng >= vO && lng <= vE)) return;
    /* La cifra de una burbuja es la suma de sus puntos: en el resumen previo cada celda ya trae
       su cuenta en `__n` (una celda = n puntos reales). */
    let n = f.properties?.__n || 1;
    if (items) { n = 0; for (const it of items) n += (it.properties && it.properties.__n) || 1; }
    const clave = items && n>1 ? items : f;
    /* Burbuja con el número dentro: sin cifra, 416 círculos naranjas parecen una trama y el mapa
       deja de leerse. Y el tamaño dice cuánto hay: 11 y 435 no pueden pesar igual. */
    const radio = n > 1 ? Math.min(18, 9 + 1.25 * Math.log2(n + 1)) : 0;
    if (anteriores.has(clave)) {
      marcas.set(clave, anteriores.get(clave));
      return;
    }
    const p = f.properties || {};
    if (n > 1) {
      const lado = Math.round(radio * 2);
      // color del tipo dominante en la celda: 40 campings y 2 balnearios se pintan de camping
      let tinte = c.color;
      if(completo && c.colorPorEscala && c.escala && !c.tema){
        const k=c.escala.campo;
        let suma=0,total=0;
        for(const it of items){
          const valor=lecturaMapa.numero(it.properties?.[k]);
          if(valor!==null){suma+=valor;total++}
        }
        tinte=colorDe(c,{[k]:total?suma/total:null});
      }else if (completo && (c.tema || c.colorCampo)) {
        const cuenta = {};
        items.forEach(f => {
          const k = colorDe(c, f.properties || {});
          cuenta[k] = (cuenta[k] || 0) + 1;
        });
        tinte = Object.keys(cuenta).sort((a, b) => cuenta[b] - cuenta[a])[0] || c.color;
      }
      const icono = L.divIcon({
        className: "burbuja",
        iconSize: [lado, lado], iconAnchor: [lado / 2, lado / 2],
        /* A partir de mil la cifra no cabe y no dice nada: «37k» se lee, «37469» no. */
        html: `<span style="border-color:${colorSeguro(tinte, c.color)};font-size:${Math.max(10, Math.round(lado * 0.34))}px">${n >= 1000 ? (n / 1000).toFixed(n >= 10000 ? 0 : 1).replace(".", ",") + "k" : n}</span>`
      });
      const m = L.marker([lat, lng], { icon: icono, keyboard: false, pane: c.__panel });
      m.on("click", e => {
        /* Con el resumen previo la ficha no tiene atributos: se dice que están llegando en vez
           de abrir un panel vacío. */
        POPUP.setLatLng(e.latlng).setContent(completo ? fichaGrupo(items, c)
          : `<div class="ficha"><h4>${n} ${n === 1 ? "punto" : "puntos"}</h4>
             <p class="nota" data-previa>Los datos completos de «${esc(c.label || c.id)}» están llegando: la cifra
             ya es la real, la ficha por punto aparece en cuanto termine la descarga.</p></div>`).openOn(mapa);
        if (completo) engancharGrupo();
        L.DomEvent.stopPropagation(e);
      });
      m.addTo(capas[c.id]);
      marcas.set(clave, m);
      return;
    }
    const m = L.circleMarker([lat, lng], {
      renderer: c.__renderer,
      ...estiloPunto(colorDe(c, p), radioDe(c, p))
    });
    m.on("click", e => {
      if(completo) abrirFicha(p, c, e.latlng);
      else avisoZoom("Vista previa · descargando la ficha de "+c.label);
      L.DomEvent.stopPropagation(e);
    });
    m.addTo(capas[c.id]);
    marcas.set(clave, m);
  }
  if (individual) {
    for (const f of candidatosPuntos(feats, vS, vN, vO, vE)) {
      const pto = puntoDe(f.geometry);
      if (!pto) continue;
      mostrar(f, pto[1], pto[0]);
    }
  } else {
    for (const {items, lat, lng} of c.__grupos) mostrar(items[0], lat, lng, items);
  }
  anteriores.forEach((m, clave) => {
    if (!marcas.has(clave)) capas[c.id].removeLayer(m);
  });
  c.__marcas = marcas;
  elementos[c.id] = Array.from(marcas.values());
}

/* ---------------- pintar lineas y poligonos: un solo sitio ----------------
   Se dibuja dentro de un grupo propio (`c.__dibujo`) para poder vaciarlo y repintar cuando cambia
   el filtro, sin volver a descargar el GeoJSON ni tocar las demas capas. */
// ---------------------------------------------------------------- recorte por vista y lienzo
// 300.000 objetos no se pueden dibujar: cada polilínea de Leaflet es un nodo del DOM y con
// 6.083 <path> de una sola capa el navegador ya se arrastra. Dos medidas, en este orden:
//   1. las capas grandes se dibujan en un <canvas>, no en SVG (un nodo en vez de miles)
//   2. al mover el mapa solo se redibuja lo que cae en la vista (con margen)
// Las capas pequeñas no se tocan: en SVG se ven mejor y su coste es nulo.
/* Recorte por vista a partir de este número de objetos. Antes eran 1.200 y las capas
   medianas (500–1.000 objetos: presas, canales, tramos de ADIF, espacios protegidos...) se
   dibujaban ENTERAS en cada vista: sumadas eran 10.000 nodos SVG enseñando cuatro calles.
   Calcular la caja de 100.000 objetos cuesta ~90 ms una sola vez; dibujarlos cuesta mucho más. */
const RECORTE_MIN = 120;

function cajaDe(g) {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  const rec = (a) => {
    if (typeof a[0] === "number") {
      if (a[0] < x0) x0 = a[0];
      if (a[0] > x1) x1 = a[0];
      if (a[1] < y0) y0 = a[1];
      if (a[1] > y1) y1 = a[1];
      return;
    }
    for (const b of a) rec(b);
  };
  if (g && g.coordinates && g.coordinates.length) rec(g.coordinates);
  return [x0, y0, x1, y1];
}

function lienzoDe(c) {
  if (!c.__lienzo) c.__lienzo = L.canvas({ padding: 0.5, tolerance: 6 });
  return c.__lienzo;
}

// Tres escalas de trazo. Reutilizar geometrías mientras la vista y el estilo sigan vigentes.
function factorTrazo(z) { return z < 8 ? .62 : z < 12 ? .85 : 1; }

function recortar(c) {
  if (c.__factor !== factorTrazo(mapa.getZoom())) {
    c.__claveVista = null;
    c.__pintadoEn = null;
  }
  const todo = datos[c.id];
  if (!c.__dibujo || !todo || !todo.length) return;
  /* Capa pequeña (≤ RECORTE_MIN): no hay nada que recortar, se dibuja ENTERA. Antes se salía por
     aquí sin pintar, y como la primera pintura de una capa recién encendida llega con el grupo
     vacío (los datos aún no han bajado), la capa se quedaba invisible PARA SIEMPRE: no había
     ningún camino que volviera a llamar a `dibujarVector` con los datos. Les pasaba a
     demarcaciones (25), ine-ccaa (19), ine-paro (19), clima-temperatura (52) y todas las demás
     por debajo de 120 objetos. */
  if (todo.length <= RECORTE_MIN) {
    const claveTodo = "todo:" + todo.length;
    if (claveTodo === c.__claveVista) return;
    c.__claveVista = claveTodo;
    c.__pintadoEn = L.latLngBounds([[-85, -180], [85, 180]]);   // está dibujada entera: no se recorta
    dibujarVector(c, todo);
    return;
  }
  /* Si la vista sigue dentro de lo que ya está pintado, no se toca nada. Antes se recortaba y se
     volvía a dibujar en CADA arrastre: miles de objetos nuevos y miles liberados por movimiento,
     y el navegador se pasaba el rato en el recolector de basura (medido: 15 % del tiempo en GC,
     con pausas de más de un segundo). */
  if (c.__pintadoEn && c.__pintadoEn.contains(mapa.getBounds())) return;
  const v = mapa.getBounds().pad(0.3);
  const o = v.getWest(), s = v.getSouth(), e = v.getEast(), n = v.getNorth();
  const clave = [o, s, e, n].map(x => x.toFixed(3)).join(",");
  if (clave === c.__claveVista) return;
  const dentro = [];
  for (const f of todo) {
    const k = f.__caja || (f.__caja = cajaDe(f.geometry));
    if (k[2] >= o && k[0] <= e && k[3] >= s && k[1] <= n) dentro.push(f);
  }
  c.__claveVista = clave;
  c.__pintadoEn = v;                    // hasta dónde está pintado: límite para no repintar
  /* Vista sin nada de esta capa: se VACÍA. Antes se dejaba lo anterior «por si acaso», y al
     acercarse a una ciudad las capas nacionales seguían con miles de caminos dibujados fuera
     de pantalla que Leaflet reproyectaba en cada arrastre. */
  if (!dentro.length) { c.__dibujo.clearLayers(); elementos[c.id] = []; return; }
  dibujarVector(c, dentro);
}

/* Primera pintura de una capa vectorial: recorta ya, sin esperar al primer `moveend`.
   Antes se dibujaba el fichero entero — 8.000 municipios o 11.000 polígonos verdes para
   enseñar cuatro calles — y el recorte llegaba un movimiento después. */
function pintarVector(c, feats) {
  if (!feats || feats.length <= RECORTE_MIN) { dibujarVector(c, feats || []); return; }
  const v = mapa.getBounds().pad(0.3);
  const o = v.getWest(), s = v.getSouth(), e = v.getEast(), n = v.getNorth();
  const dentro = [];
  for (const f of feats) {
    const k = f.__caja || (f.__caja = cajaDe(f.geometry));
    if (k[2] >= o && k[0] <= e && k[3] >= s && k[1] <= n) dentro.push(f);
  }
  c.__claveVista = [o, s, e, n].map(x => x.toFixed(3)).join(",");
  c.__pintadoEn = v;       // lo pintado cubre esta caja: mientras la vista quepa, no se repinta
  // `dibujarVector` se encarga de quitar el grupo anterior; con `dentro` vacío deja uno vacío
  // montado, que es lo que `recortar` necesita para volver a pintar al mover el mapa.
  dibujarVector(c, dentro);
}

/* Vectores por tandas: una capa de 7.500 polígonos se montaba en un solo tick y bloqueaba el
   navegador ~600 ms (medido con `municipios` a zoom 8). Ahora se monta de 1.500 en 1.500 con un
   temporizador entre tandas; si llega otra pintura, la anterior se abandona (`__token`). */
const TROZO_VECTOR = 1500;

function configurarCorredores(c) {
  const panel = $("#filtro-corredores"), anexo = $("#bus-anexo"), ruta = $("#bus-ruta");
  const lista = $("#bus-parada"), aviso = $("#bus-aviso");
  if (c.marcasBus) capas[c.id].removeLayer(c.marcasBus);
  const marcas = c.marcasBus = L.layerGroup().addTo(capas[c.id]);
  const renderer = c.rendererBus ||= L.svg({pane:"markerPane"});
  let paradas;
  panel.hidden = !c.__encendida;
  anexo.replaceChildren(new Option("Todos los anexos", ""));
  for (const id of new Set(c.__feats.map(f => f.properties.anexo))) anexo.add(new Option(id,id));
  function mostrar(centrar) {
    marcas.clearLayers();
    lista.hidden = true;
    const sub = c.__feats.filter(({properties:p}) => (!anexo.value || p.anexo === anexo.value) &&
        (!ruta.value || p.pagina === Number(ruta.value)));
    datos[c.id] = sub;
    conteo[c.id] = sub.length;
    $("#n-corredores-bus").textContent = nf(sub.length);
    c.__claveVista = c.__pintadoEn = null;
    dibujarVector(c,sub);
    actualizarLeyenda();
    estado();
    aviso.textContent = sub.length + " rutas · Elige un itinerario para ver sus paradas.";
    if (centrar && sub.length) {
      const bounds = L.latLngBounds([]);
      for(const f of sub)bounds.extend(L.geoJSON(f).getBounds());
      if(!bounds.isValid())return;
      mapa.fitBounds(bounds,{paddingTopLeft:[innerWidth>800?355:25,115],paddingBottomRight:[50,65],maxZoom:13});
    }
    if (!ruta.value) return;
    if (!paradas) {
      aviso.textContent = "Cargando paradas…";
      return;
    }
    const puntos = paradas[anexo.value+"-"+ruta.value] || [];
    aviso.textContent = puntos.length + " paradas de proyecto · Posición aproximada según el anexo III.";
    lista.replaceChildren(new Option("Ver una parada…",""));
    lista.hidden = !puntos.length;
    const markers = puntos.map(({nombre,coordinates:[lon,lat]},i) => {
      const texto = nombre || "Parada sin nombre confirmado";
      lista.add(new Option(texto,i));
      const m = L.circleMarker([lat,lon],{renderer,radius:6,weight:2,color:"#132d44",fillColor:"#ffcb45",fillOpacity:1})
        .bindTooltip(esc(texto),{direction:"top",offset:[0,-6]})
        .bindPopup(esc(texto)+"<br>"+esc(sub[0].properties.nombre)+"<br>Anexo "+esc(anexo.value)+" · pág. "+Number(ruta.value))
        .addTo(marcas);
      m.on("click",()=>{ lista.value=String(i); });
      return m;
    });
    lista.onchange = () => {
      if (!lista.value) return;
      const m = markers[Number(lista.value)];
      mapa.setView(m.getLatLng(),14,{animate:false});
      m.openPopup();
    };
  }
  function actualizarRutas() {
    ruta.replaceChildren(new Option("Todas las rutas",""));
    ruta.hidden = !anexo.value;
    for (const {properties:p} of c.__feats) if (p.anexo === anexo.value) ruta.add(new Option(p.nombre,p.pagina));
  }
  anexo.onchange = () => { actualizarRutas(); mostrar(true); };
  ruta.onchange = () => mostrar(true);
  c.elegirProyecto = p => {
    if (anexo.value !== p.anexo) {
      anexo.value = p.anexo;
      actualizarRutas();
    }
    ruta.value=String(p.pagina);
    mostrar(false);
  };
  ruta.hidden = lista.hidden = true;
  aviso.textContent = "Selecciona un anexo y una ruta para ver las paradas.";
  fetch("datos/paradas_corredores.json?v="+VER_DATOS).then(r=>{
    if(!r.ok) throw Error(r.status);
    return r.json();
  }).then(d=>{
    paradas=d;
    if (ruta.value && c.__feats && c.marcasBus===marcas && c.__encendida) mostrar(false);
  }).catch(()=>{aviso.textContent="No se han podido cargar las paradas.";});
}


function dibujarVector(c, feats) {
  c.__factor = factorTrazo(mapa.getZoom());
  c.__tenue = undefined;
  const token = (c.__token = (c.__token || 0) + 1);
  elementos[c.id] = [];
  if (c.__dibujo) capas[c.id].removeLayer(c.__dibujo);
  c.__dibujo = L.layerGroup();
  const destino = c.__dibujo;
  if (!feats.length) { destino.addTo(capas[c.id]); return; }
  const grande = feats.length > RECORTE_MIN;
  const montar = (trozo) => {
        // lineas y poligonos: halo debajo si se pide (solo 400/220 kV y el viento)
        if (c.halo) {
          // el halo sigue al grosor del tramo: uno fijo de 4,5 sobre una flecha de 1,3 la
          // convertia en una mancha oscura, y sobre una de 3,2 no dejaba borde. Siempre +2,4.
          const haloDe = (f) => {
            if (!c.pesoPorTramo || !f || !f.properties) return c.halo;
            const w = c.pesoPorTramo[f.properties[c.colorCampo]];
            return w ? w + 2.4 : c.halo;
          };
          L.geoJSON({ type:"FeatureCollection", features:trozo }, {
            style: (f) => ({ color:"#0b1220", weight:haloDe(f) * c.__factor, interactive:false, opacity:.9, fill:false })
          }).addTo(destino);
        }
        L.geoJSON({ type:"FeatureCollection", features:trozo },
          objetoVector(c, grande, destino)).addTo(destino);
  };
  if (feats.length <= TROZO_VECTOR) { montar(feats); destino.addTo(capas[c.id]); return; }
  destino.addTo(capas[c.id]);
  let i = 0;
  const tanda = () => {
    if (c.__token !== token) return;       // otra pintura la ha sustituido: se deja a medias
    montar(feats.slice(i, i + TROZO_VECTOR));
    i += TROZO_VECTOR;
    if (i < feats.length) setTimeout(tanda, 0);
  };
  tanda();
}

/* Opciones de `L.geoJSON` de una capa vectorial: estilo por feature y ficha al pulsar. */
function objetoVector(c, grande, destino) {
  return {
          renderer: grande ? lienzoDe(c) : undefined,
          // `colorCampo` pinta cada feature segun una propiedad. Dos modos:
          //   - con `colores`: mapa valor->color (nivel de aviso de AEMET)
          //   - sin `colores`: el propio dato trae el color (lineas de metro, color oficial)
          style: (f) => {
            if(f?.geometry?.type==="Point"||f?.geometry?.type==="MultiPoint")return estiloPunto(colorDe(c,f.properties),c.radio||5.5);
            const col=colorDe(c,f?.properties);
            // En polígonos el TRAZO va en un tono oscuro fijo: dos comunidades con el mismo
            // dato comparten relleno y sin borde propio se leían como una sola mancha.
            // Salvo que la capa pida `borde:"propio"`: sobre un mapa oscuro un borde casi negro
            // no separa nada (las capas del IGN se veían como manchas sin contorno).
            const esPoli = c.tipo === "poligono";
            // `pesoPorTramo`: el grosor tambien dice la intensidad. Una flecha de temporal
            // dibujada con el mismo pelo que una de 6 km/h se pierde en el campo.
            const pesoBase = c.peso || 1.2;
            const peso = (!esPoli && c.pesoPorTramo && f && f.properties)
              ? (c.pesoPorTramo[f.properties[c.colorCampo]] || pesoBase) : pesoBase;
            const trazoPropio = esPoli && c.borde === "propio";
            const trazo = (esPoli && !trazoPropio) ? "rgba(4,7,12,.92)" : col;
            return { color: trazo,
                     weight: cartografia.geologia[c.id] ? .45 : Math.max(esPoli ? .75 : 1.35, (esPoli ? Math.max(1.2, pesoBase) : peso) * (c.__factor || 1)),
                     opacity: esPoli ? (trazoPropio ? .95 : .8) : Math.max(.92, c.opacidad || 0),
                     fillColor: col, fillOpacity: esPoli ? Math.max(.46, c.opacidad ?? .56) : .12 };
          },
          onEachFeature: (f, layer) => {
            elementos[c.id].push(layer);
            layer.on("click", e => {
              if (c.elegirProyecto && !MODO_PUNTO) c.elegirProyecto(f.properties);
              abrirFicha(f.properties || {}, c, e.latlng);
              L.DomEvent.stopPropagation(e);
            });
          },
          /* Una capa de líneas puede traer puntos sueltos: la red de hidrógeno son tres
             hidroductos y cinco estaciones de compresión, y sin `pointToLayer` Leaflet pinta
             esos puntos con su marcador por defecto (el pin azul con sombra), que no se parece a
             nada más del visor. Aquí se pintan como el resto: círculo del color de la capa. */
          pointToLayer: (f, latlng) => L.circleMarker(latlng, {
            /* Sin `renderer` explícito: lo pone el mapa. El lienzo propio del visor recorre sus
               capas con `getBounds()` y un CircleMarker no lo tiene — eso ya está cubierto en
               `_updatePaths`, que usa el propio punto como caja. */
            ...estiloPunto(colorDe(c, f.properties || {}), c.radio || 5.5)
          })
  };
}

// Leaflet 1.9.4 usa _moveStart/_move/_moveEnd para el pellizco nativo.
// La rueda comparte ese ciclo: un gesto puede cambiar de destino en cada fotograma.
function activarZoomRueda(map, movimientoReducido) {
  const nodo = map.getContainer();
  let gesto = null, frame = 0, ultimoPaso = 0;

  function terminar() {
    if (!gesto) return;
    const destino = gesto.destino;
    cancelAnimationFrame(frame);
    // Si la animación se quedó a medias (pestaña oculta), se salta al destino sin animar.
    if (Math.abs(map.getZoom() - destino) > 0.001) {
      const desdeCentro = gesto.cursor.subtract(map.getSize().divideBy(2));
      const centro = map.unproject(map.project(gesto.ancla, destino).subtract(desdeCentro), destino);
      map._move(centro, destino, { flyTo: true });
    }
    gesto = null;
    // Actualizar y liberar las teselas intermedias al cerrar el gesto.
    map.fire("zoom");
    map._moveEnd(true);
  }

  function avanzar(t) {
    const g = gesto;
    const actual = map.getZoom();
    const dt = Math.max(1, t - g.frameAnterior);
    g.frameAnterior = t;
    const resto = g.destino - actual;
    const z = movimientoReducido.matches || Math.abs(resto) < 0.001 ? g.destino
      : actual + resto * (1 - Math.exp(-dt / 48));
    if (actual !== z) {
      const desdeCentro = g.cursor.subtract(map.getSize().divideBy(2));
      const centro = map.unproject(map.project(g.ancla, z).subtract(desdeCentro), z);
      map._move(centro, z, { flyTo: true });
    }
    const pausa = t - g.entrada;
    if (z === g.destino && pausa > (movimientoReducido.matches ? 65 : 245)) terminar();
    else frame = requestAnimationFrame(avanzar);
  }

  /* La rueda se mide en PÍXELES acumulados, no en eventos. Un ratón clásico manda ~120 px
     por muesca en UN evento, pero Chrome en Windows con desplazamiento suave, las ruedas de
     alta resolución y los trackpads reparten una muesca en muchos eventos pequeños. Contar
     cada evento como una muesca entera (0,5 fijo por evento) multiplicaba el zoom: una vuelta
     lenta de 200 px se llevaba el mapa de 6,5 a 16,5 — medido en producción con eventos CDP
     reales el 08/12/2026. Ahora 120 px acumulados = un paso de la rejilla, lleguen en 1 evento
     o en 30. El resto se descarta SOLO al invertir el sentido; el tope de ±120 px por evento y
     de resto impide que la inercia del trackpad guarde niveles por delante. NO hay reset por
     inactividad: con él, una rueda de alta resolución girada despacio (huecos >250 ms entre
     eventos) descartaba la acumulación y el zoom quedaba muerto — medido. El tope de resto ya
     garantiza que nunca hay más de un paso pendiente, así que el reset por tiempo sobraba. */
  let pixeles = 0;
  const PX_PASO = 120;
  nodo.addEventListener("wheel", e => {
    e.preventDefault();
    if (map._animatingZoom || map.touchZoom?._zooming) return;
    let d = e.deltaY;
    if (e.deltaMode === 1) d *= 40;        // líneas (Firefox): ~3 por muesca
    else if (e.deltaMode === 2) d *= 800;  // páginas
    if (!d) return;
    const ahora = performance.now();
    if (pixeles && (d > 0) !== (pixeles > 0)) pixeles = 0;  // invertir el sentido responde ya
    d = Math.max(-PX_PASO, Math.min(PX_PASO, d));
    pixeles = Math.max(-PX_PASO, Math.min(PX_PASO, pixeles + d));
    if (Math.abs(pixeles) < PX_PASO) return;
    if (ahora - ultimoPaso < 80) return;   // como mucho un paso cada 80 ms (rueda libre)
    ultimoPaso = ahora;
    /* deltaY negativo = rueda hacia arriba = acercar. Se cuenta SIEMPRE desde el zoom que se
       VE (no desde el destino pendiente) y se pega a la rejilla del paso: 14 → 14,5 → 15,
       sin saltarse ninguno. Ctrl = paso fino de 0,25. */
    const haciaDentro = pixeles < 0;
    pixeles = 0;
    const actual = map.getZoom();
    const cursor = gesto && e.clientX === gesto.x && e.clientY === gesto.y
      ? gesto.cursor : map.mouseEventToContainerPoint(e);
    const paso = e.ctrlKey ? 0.25 : 0.5;
    const crudo = actual + (haciaDentro ? 1 : -1) * paso;
    const destino = Math.max(map.getMinZoom(), Math.min(map.getMaxZoom(),
      Math.round(crudo / paso) * paso));
    if (!gesto) {
      if (destino === actual) return;
      map._stop();
      map._moveStart(true);
      gesto = { frameAnterior: performance.now() - 16, inicio: performance.now() };
      frame = requestAnimationFrame(avanzar);
      /* Red de seguridad: con la pestaña oculta el navegador para `requestAnimationFrame` y el
         gesto se quedaba a medias, con el mapa sin llegar al destino y la rueda muerta hasta
         recargar. Si en 1,2 s no ha terminado sola, se cierra a mano. */
      setTimeout(() => { if (gesto && performance.now() - gesto.inicio > 1200) { terminar(); } }, 1300);
    }
    if (!gesto.cursor || !gesto.cursor.equals(cursor)) {
      gesto.cursor = cursor;
      gesto.ancla = map.containerPointToLatLng(cursor);
    }
    gesto.x = e.clientX;
    gesto.y = e.clientY;
    gesto.destino = destino;
    gesto.entrada = performance.now();
  }, { passive: false });
  nodo.addEventListener("pointerdown", terminar, true);
  map.on("movestart", terminar);
  window.addEventListener("blur", terminar);
}

// Cada movimiento sustituye el trabajo pendiente. Un único temporizador por mapa
// mantiene el avance incluso cuando el navegador pausa requestAnimationFrame.
function crearColaPintado({
  mapa, inventario, capas, datos, pasoPuntos, factorTrazo,
  pintarPuntos, pintarVector, recortar, atenuarCapa
}) {
  const externos = new Set(["raster-local", "vector-local", "wms", "xyz"]);
  let cola = [], siguiente = 0, activa = false;

  function procesar() {
    const inicio = performance.now();
    while (siguiente < cola.length) {
      const c = cola[siguiente++];
      const t = performance.now();
      try {
        if (!capas[c.id] || !mapa.hasLayer(capas[c.id])) continue;
        if (c.tipo === "punto") pintarPuntos(c);
        else if (c.__dibujo) recortar(c);
        else pintarVector(c, datos[c.id] || []);
        atenuarCapa(c);
        c.__panel?.classList.remove("cambiando");
      } catch (e) {
        console.warn("repintado:", c.id, e);
      }
      c.__ms = performance.now() - t;
      if (performance.now() - inicio >= 8) break;
    }
    if (siguiente < cola.length) setTimeout(procesar, 0);
    else {
      cola = [];
      activa = false;
    }
  }

  return function encolarPintado() {
    const z = mapa.getZoom(), vista = mapa.getBounds();
    cola = inventario.filter(c => {
      if (!capas[c.id] || !mapa.hasLayer(capas[c.id]) || c.coleccion || externos.has(c.tipo)) return false;
      if (c.tipo === "punto") {
        return c.__paso !== pasoPuntos(c, z, vista) || c.__nivel !== Math.floor(z) ||
          !c.__vista?.contains(vista);
      }
      return c.__factor !== factorTrazo(z) || !c.__pintadoEn?.contains(vista);
    });
    cola.sort((a, b) => (datos[b.id]?.length || 0) - (datos[a.id]?.length || 0));
    siguiente = 0;
    if (!activa && cola.length) {
      activa = true;
      setTimeout(procesar, 0);
    }
  };
}
