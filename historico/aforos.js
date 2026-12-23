/* Aforos históricos de la DGC (1973-2024) · módulo del visor de OpenInfraES.
 *
 * Lee `historico/datos/` (lo generan historico/extraer.py y historico/normalizar.py):
 *   estaciones.json   catálogo de estaciones con su serie (año mínimo y máximo)
 *   cobertura.json    cuántas estaciones y provincias hay en cada año
 *   fuentes.json      leyenda de fuentes (URL, edición, página) y cartoteca del IGN
 *   series/<prov>.json  filas por estación: año, IMD, ligeros, pesados, % pesados,
 *                       días de aforo, % de funcionamiento, crecimientos, edición, fuente
 *   anual/<año>.json  estaciones de un año (mapa y selector de año)
 *   informe.json     agregados del informe nacional (panel fijo, provincias, carreteras,
 *                    pesados, cobertura, calidad); lo genera normalizar.py con informe.py
 *
 * Reglas que respeta el visor (las mismas que el normalizador):
 *  - No se recalcula ningún total oficial: se pinta lo publicado.
 *  - Un año con 0 días de aforo es una estimación y se dice.
 *  - Un cero anómalo (0 vehículos con días de aforo) se muestra pero no entra en variaciones.
 *  - El año del dato no se confunde con el de publicación de la edición.
 *  - La cobertura es la que es: si un año tiene 151 estaciones de 3.539, se dice.
 */
(function () {
  'use strict';
  var BASE = 'historico/datos/';
  var IND = { imd: 1, ligeros: 2, pesados: 3, pct_pesados: 4, dias: 5, funcionamiento: 6 };
  var NOMBRE_IND = { imd: 'IMD (veh/día)', ligeros: 'Ligeros (veh/día)', pesados: 'Pesados (veh/día)',
    pct_pesados: '% pesados', dias: 'Días de aforo', funcionamiento: '% funcionamiento' };
  var RAMPA = [[0, '#0ea5e9'], [2000, '#22c55e'], [5000, '#a3e635'], [10000, '#fbbf24'],
               [25000, '#f97316'], [50000, '#ef4444']];
  var CACHE = {};
  var estado = { cat: null, cob: null, fu: null, capa: null, est1: '', est2: '',
    anio: null, prov: '', indicador: 'imd', desde: null, hasta: null, mapaAnio: null };

  function $(sel, raiz) { return (raiz || document).querySelector(sel); }
  function el(tag, attrs, texto) {
    var n = document.createElement(tag);
    for (var k in attrs || {}) {
      if (k === 'class') n.className = attrs[k];
      else if (k.indexOf('data-') === 0 || k === 'id' || k === 'title' || k === 'href' || k === 'type') n.setAttribute(k, attrs[k]);
      else n[k] = attrs[k];
    }
    if (texto != null) n.textContent = texto;
    return n;
  }
  function num(n) { return (n == null) ? '—' : Number(n).toLocaleString('es-ES'); }
  function conUno(n) { return (n == null) ? '—' : Number(n).toLocaleString('es-ES', { maximumFractionDigits: 1 }); }
  function slug(t) {
    return (t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
      .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  }
  function carga(rel) {
    if (!CACHE[rel]) {
      CACHE[rel] = fetch(BASE + rel).then(function (r) {
        if (!r.ok) throw new Error(rel + ': HTTP ' + r.status);
        return r.json();
      });
    }
    return CACHE[rel];
  }
  function filaDeFuente(f) {
    if (!estado.fu) return null;
    var id = estado.fu.leyenda[String(f)];
    return id ? estado.fu.fuentes[id] : null;
  }
  function enlaceFuente(fila) {
    var info = filaDeFuente(fila[11]);
    if (!info || !info.url) return null;
    return info.url + (fila[12] ? '#page=' + fila[12] : '');
  }
  function colorImd(v) {
    if (v == null) return '#64748b';
    var c = '#64748b';
    for (var i = 0; i < RAMPA.length; i++) if (v >= RAMPA[i][0]) c = RAMPA[i][1];
    return c;
  }
  function avisosDe(fila) { return (fila[13] || '').split(';').filter(Boolean); }

  // --- cálculo (puro, también se usa desde node en test.cjs) ---------------------------
  function compararFilas(filas, indicador, desde, hasta) {
    var idx = IND[indicador] || 1;
    var dentro = filas.filter(function (r) { return r[0] >= desde && r[0] <= hasta; });
    var validos = dentro.filter(function (r) {
      return r[idx] != null && avisosDe(r).indexOf('cero_anomalo') < 0 && r[idx] !== 0;
    });
    var ult = validos[validos.length - 1], pri = validos[0];
    return {
      n: dentro.length, n_validos: validos.length, primero: pri || null, ultimo: ult || null,
      delta: (pri && ult) ? ult[idx] - pri[idx] : null,
      delta_pct: (pri && ult && pri[idx]) ? Math.round(1000 * (ult[idx] - pri[idx]) / pri[idx]) / 10 : null,
      excluidos: dentro.filter(function (r) { return avisosDe(r).indexOf('cero_anomalo') >= 0; })
        .map(function (r) { return r[0]; })
    };
  }

  // --- diálogo ------------------------------------------------------------------------
  function estilo() {
    if ($('#af-estilo')) return;
    var s = el('style', { id: 'af-estilo' });
    s.textContent = [
      '#visor-aforos{padding:0;width:min(1180px,96vw);height:92dvh;max-height:100dvh;max-width:100vw;background:#09131e;color:#e6eef7;border:1px solid var(--borde,#274050);border-radius:14px}',
      '#visor-aforos[open]{display:flex;flex-direction:column}',
      '#visor-aforos::backdrop{background:#020a14ac}',
      '#visor-aforos header{display:flex;align-items:center;gap:10px;padding:12px 16px;border-bottom:1px solid var(--borde,#274050)}',
      '#visor-aforos header h2{font:650 16px system-ui;margin:0;flex:1}',
      '#visor-aforos .af-cuerpo{padding:12px 16px 20px;overflow:auto;flex:1;min-height:0}',
      '#visor-aforos .af-fila{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 10px}',
      '#visor-aforos label{font:600 12px system-ui;color:#9fb3c8;display:flex;gap:6px;align-items:center;min-width:0;max-width:100%}',
      '#visor-aforos select,#visor-aforos input{background:#0d1b29;color:#e6eef7;border:1px solid #2b4357;border-radius:8px;padding:7px 9px;font:13px system-ui;max-width:100%;min-width:0;flex:1 1 auto}',
      '#visor-aforos .af-fila label{flex:0 1 auto}',
      '#visor-aforos button{background:#123249;color:#e6eef7;border:1px solid #2b4357;border-radius:8px;padding:8px 12px;font:600 13px system-ui;cursor:pointer}',
      '#visor-aforos button:hover{background:#17445f}',
      '#visor-aforos .af-cob{font:12px/1.5 system-ui;color:#9fb3c8}',
      '#visor-aforos .af-aviso{font:12px/1.5 system-ui;color:#fbbf24}',
      '#visor-aforos .af-kpi{font:650 15px system-ui;margin:6px 0 10px}',
      '#visor-aforos .af-kpi small{display:block;font:400 12px system-ui;color:#9fb3c8;margin-top:3px}',
      '#visor-aforos svg{width:100%;height:auto;display:block;background:#07111c;border:1px solid #1d3345;border-radius:10px}',
      '#visor-aforos table{width:100%;border-collapse:collapse;font:12px system-ui;margin-top:10px}',
      '#visor-aforos th,#visor-aforos td{padding:5px 6px;border-bottom:1px solid #1d3345;text-align:right;white-space:nowrap}',
      '#visor-aforos th{color:#9fb3c8;font-weight:600;position:sticky;top:0;background:#09131e}',
      '#visor-aforos td:first-child,#visor-aforos th:first-child{text-align:left}',
      '#visor-aforos a{color:#38bdf8}',
      '#visor-aforos .af-tabla{max-height:38vh;overflow:auto;margin-top:8px}',
      '#visor-aforos .af-pista{display:none;font:11px system-ui;color:#9fb3c8;margin:4px 0 0}',
      '#visor-aforos .af-h3{font:650 14px system-ui;margin:16px 0 6px}',
      '#visor-aforos .af-leyenda{display:flex;flex-wrap:wrap;gap:10px;font:12px system-ui;color:#9fb3c8;margin-top:6px}',
      '#visor-aforos .af-leyenda i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:4px}',
      '@media(max-width:820px){#visor-aforos{width:100vw;height:100dvh;border:none;border-radius:0;padding:env(safe-area-inset-top) 0 env(safe-area-inset-bottom)}',
      ' #visor-aforos .af-fila{gap:6px} #visor-aforos .af-fila label{flex:1 1 100%}',
      ' #visor-aforos .af-fila label select{flex:1 1 auto}',
      ' #visor-aforos .af-fila button{flex:1 1 calc(50% - 6px)}',
      ' #visor-aforos .af-pista{display:block}',
      ' #visor-aforos .af-cuerpo{padding:10px 12px 24px} ',
      ' #visor-aforos .af-tabla{max-height:34vh;overflow:auto;-webkit-overflow-scrolling:touch}}'
    ].join('\n').replace(/#visor-aforos/g, 'dialog.af-dlg');
    document.head.appendChild(s);
  }

  function crearDialogo() {
    estilo();
    var d = $('#visor-aforos');
    if (d) return d;
    d = el('dialog', { id: 'visor-aforos', class: 'af-dlg', 'aria-label': 'Aforos históricos de la DGC' });
    d.innerHTML = [
      '<header><h2>Aforos históricos · DGC (1973–2024)</h2>',
      '<button id="af-informe-btn" title="Informe nacional">Informe</button>',
      '<button id="af-cerrar" title="Cerrar">✕</button></header>',
      '<div class="af-cuerpo">',
      '<div class="af-fila">',
      '  <label>Año <select id="af-anio"></select></label>',
      '  <label>Provincia <select id="af-prov"></select></label>',
      '  <label>Indicador <select id="af-ind"></select></label>',
      '  <button id="af-mapa">Ver estaciones del año en el mapa</button>',
      '  <button id="af-quitar-mapa">Quitar del mapa</button>',
      '</div>',
      '<div class="af-cob" id="af-cob"></div>',
      '<div class="af-fila" style="margin-top:10px">',
      '  <label>Buscar <input id="af-buscar" type="search" placeholder="código, carretera, localidad" autocomplete="off"></label>',
      '  <label>Estación <select id="af-est1"></select></label>',
      '  <label>Comparar con <select id="af-est2"></select></label>',
      '</div>',
      '<div class="af-fila">',
      '  <label>Desde <select id="af-desde"></select></label>',
      '  <label>Hasta <select id="af-hasta"></select></label>',
      '  <button id="af-csv">Exportar CSV</button>',
      '  <button id="af-geo">Exportar GeoJSON</button>',
      '  <a id="af-fuente" target="_blank" rel="noopener">Fuente original ↗</a>',
      '</div>',
      '<div class="af-kpi" id="af-kpi"></div>',
      '<div id="af-graf"></div>',
      '<div class="af-leyenda" id="af-leyenda"></div>',
      '<div class="af-tabla" id="af-tabla"></div>',
      '<p class="af-pista">↔ Desliza la tabla para ver todas las columnas</p>',
      '<p class="af-aviso" id="af-nota"></p>',
      '</div>'
    ].join('');
    document.body.appendChild(d);
    $('#af-cerrar', d).onclick = function () { d.close(); };
    $('#af-informe-btn', d).onclick = function () { d.close(); abrirInforme(); };
    d.addEventListener('close', function () { estado.mapaAnio = null; });
    $('#af-buscar', d).addEventListener('input', function () { pintarEstaciones(); });
    $('#af-anio', d).onchange = function () { estado.anio = +this.value; pintarAnio(); if (estado.mapaAnio) pintarMapa(); };
    $('#af-prov', d).onchange = function () { estado.prov = this.value; pintarEstaciones(); if (estado.mapaAnio) pintarMapa(); };
    $('#af-ind', d).onchange = function () { estado.indicador = this.value; pintarSerie(); };
    $('#af-est1', d).onchange = function () { estado.est1 = this.value; pintarSerie(); };
    $('#af-est2', d).onchange = function () { estado.est2 = this.value; pintarSerie(); };
    $('#af-desde', d).onchange = function () { estado.desde = +this.value; pintarSerie(); };
    $('#af-hasta', d).onchange = function () { estado.hasta = +this.value; pintarSerie(); };
    $('#af-mapa', d).onclick = function () { estado.mapaAnio = estado.anio; pintarMapa(); };
    $('#af-quitar-mapa', d).onclick = function () { estado.mapaAnio = null; pintarMapa(); };
    $('#af-csv', d).onclick = exportarCsv;
    $('#af-geo', d).onclick = exportarGeoJson;
    return d;
  }

  function pintarSelect(it, valor, etiqueta) {
    it.innerHTML = '';
    it.appendChild(el('option', { value: '' }, etiqueta || '—'));
    return it;
  }

  function pintarEstaciones(select) {
    var sel = select || $('#af-est1');
    var q = ($('#af-buscar') ? $('#af-buscar').value : '').trim().toLowerCase();
    var lista = [];
    var ests = estado.cat.estaciones;
    for (var id in ests) {
      var e = ests[id];
      if (!e.n_anios) continue;
      if (q && [id, e.nombre, e.prov, e.carretera].join(' ').toLowerCase().indexOf(q) < 0) continue;
      lista.push(e);
    }
    lista.sort(function (a, b) { return b.n_anios - a.n_anios || (a.id < b.id ? -1 : 1); });
    var cab = document.createElement('optgroup');
    var max = 400;
    for (var i = 0; i < Math.min(lista.length, max); i++) {
      var x = lista[i];
      cab.appendChild(el('option', { value: x.id },
        x.id + ' · ' + (x.nombre || '') + ' · ' + (x.carretera || '') + ' · ' + x.anio_min + '–' + x.anio_max));
    }
    sel.innerHTML = '';
    if (sel.id === 'af-est2') sel.appendChild(el('option', { value: '' }, '(sin comparar)'));
    sel.appendChild(cab);
    if (estado[sel.id === 'af-est1' ? 'est1' : 'est2']) sel.value = estado[sel.id === 'af-est1' ? 'est1' : 'est2'];
    return lista.length;
  }

  function abrir() {
    var d = crearDialogo();
    if (d.open) { d.close(); return; }
    d.showModal();
    if (estado.cat) { pintarAnio(); pintarSerie(); return; }
    Promise.all([carga('estaciones.json'), carga('cobertura.json'), carga('fuentes.json')])
      .then(function (r) {
        estado.cat = r[0]; estado.cob = r[1]; estado.fu = r[2];
        var anios = Object.keys(estado.cob.anios).map(Number).sort(function (a, b) { return b - a; });
        estado.anio = anios[0];
        estado.desde = 1973; estado.hasta = anios[0];
        var sAnio = $('#af-anio'); sAnio.innerHTML = '';
        anios.forEach(function (a) { sAnio.appendChild(el('option', { value: a }, a)); });
        sAnio.value = estado.anio;
        var sProv = $('#af-prov'); sProv.innerHTML = '';
        sProv.appendChild(el('option', { value: '' }, 'Todas'));
        (estado.cat.provincias || []).forEach(function (p) { sProv.appendChild(el('option', { value: p }, p)); });
        var sInd = $('#af-ind'); sInd.innerHTML = '';
        Object.keys(IND).forEach(function (k) { sInd.appendChild(el('option', { value: k }, NOMBRE_IND[k])); });
        sInd.value = estado.indicador;
        var sDes = $('#af-desde'), sHas = $('#af-hasta');
        sDes.innerHTML = ''; sHas.innerHTML = '';
        anios.slice().reverse().forEach(function (a) { sDes.appendChild(el('option', { value: a }, a)); sHas.appendChild(el('option', { value: a }, a)); });
        sDes.value = estado.desde; sHas.value = estado.hasta;
        estado.est1 = 'AL-100-0';
        pintarEstaciones();
        pintarEstaciones($('#af-est2'));
        if (estado.cat.estaciones[estado.est1]) $('#af-est1').value = estado.est1;
        pintarAnio();
        pintarSerie();
      }).catch(function (e) {
        $('#af-cob').textContent = 'No se han podido cargar los datos de aforos: ' + e.message;
      });
  }

  function pintarAnio() {
    var v = estado.cob && estado.cob.anios[String(estado.anio)];
    if (!v) return;
    var fts = (v.fuentes || []).map(function (id) { return (estado.fu.fuentes[id] || {}).titulo || id; });
    var txt = estado.anio + ': ' + num(v.estaciones) + ' estaciones en ' + v.provincias +
      ' provincias · ' + conUno(v.porcentaje_del_maximo) + '% de la cobertura máxima (' +
      num(estado.cob.max_estaciones_anio) + ' estaciones en un año)';
    if (estado.prov && v.por_provincia && v.por_provincia[estado.prov] != null) {
      txt += ' · ' + estado.prov + ': ' + num(v.por_provincia[estado.prov]) + ' estaciones';
    }
    if (v.muestra_parcial) txt += ' · ⚠ muestra parcial: no es la cobertura nacional de ese año';
    txt += ' · Fuente: ' + fts.join(', ');
    $('#af-cob').textContent = txt;
    $('#af-cob').className = v.muestra_parcial ? 'af-cob af-aviso' : 'af-cob';
  }

  function shard(prov) { return carga('series/' + slug(prov) + '.json'); }

  function pintarSerie() {
    if (!estado.cat) return;
    var est = estado.cat.estaciones[estado.est1];
    if (!est) return;
    var e2 = estado.est2 && estado.cat.estaciones[estado.est2];
    $('#af-kpi').textContent = 'Cargando serie…';
    Promise.all([shard(est.prov), e2 ? shard(e2.prov) : Promise.resolve(null)]).then(function (r) {
      var f1 = ((r[0].estaciones[estado.est1] || {}).filas) || [];
      var f2 = (r[1] && e2) ? (((r[1].estaciones[estado.est2] || {}).filas) || []) : [];
      var c1 = compararFilas(f1, estado.indicador, estado.desde, estado.hasta);
      var c2 = f2.length ? compararFilas(f2, estado.indicador, estado.desde, estado.hasta) : null;
      var div = $('#af-kpi');
      div.innerHTML = '';
      lineasKpi(div, est, c1);
      if (e2) lineasKpi(div, e2, c2);
      dibujarGrafica([[est, f1, '#38bdf8'], e2 ? [e2, f2, '#fbbf24'] : null].filter(Boolean));
      pintarTabla([[est, f1], e2 ? [e2, f2] : null].filter(Boolean), c1, c2);
      var ult = f1.length ? f1[f1.length - 1] : null;
      var a = $('#af-fuente');
      if (ult) { a.href = enlaceFuente(ult) || '#'; a.style.display = ''; } else { a.style.display = 'none'; }
      pintarNota(est, e2, c1, c2);
    }).catch(function (e) {
      $('#af-kpi').textContent = 'Error: ' + e.message;
    });
  }

  function lineasKpi(div, est, c) {
    var p = el('div');
    var txt = est.id + ' · ' + (est.nombre || '') + ' · ' + (est.carretera || '') + ' PK ' + (est.pk == null ? '—' : est.pk);
    if (c.primero && c.ultimo) {
      var dd = (c.delta > 0 ? '+' : '') + num(c.delta);
      var pp = (c.delta_pct == null ? '' : ' (' + (c.delta_pct > 0 ? '+' : '') + conUno(c.delta_pct).replace('.', ',') + '%)');
      txt += ' — ' + NOMBRE_IND[estado.indicador] + ': ' + num(c.primero[IND[estado.indicador]]) + ' (' + c.primero[0] + ') → ' +
        num(c.ultimo[IND[estado.indicador]]) + ' (' + c.ultimo[0] + '): ' + dd + pp;
    } else {
      txt += ' — sin datos en ' + estado.desde + '–' + estado.hasta;
    }
    p.textContent = txt;
    if (c.excluidos.length) {
      p.appendChild(el('small', {}, 'Fuera de la variación por cero anómalo o valor 0: ' + c.excluidos.join(', ')));
    }
    if (c.n_validos < c.n) {
      p.appendChild(el('small', {}, c.n + ' años en el periodo; ' + (c.n - c.n_validos) + ' sin valor válido para comparar'));
    }
    div.appendChild(p);
  }

  function pintarNota(est, e2, c1, c2) {
    var partes = [];
    if ((est.codigos_historicos || []).length) partes.push(est.id + ' viene de ' + est.codigos_historicos.join(', ') + ' (ver equivalencias)');
    if ((est.notas || []).length) partes.push('Notas del boletín: ' + est.notas.slice(0, 3).join(' · '));
    partes.push('Un año con 0 días de aforo es estimación de la DGC, no medición directa.');
    partes.push('No se recalcula ningún total: los valores y los porcentajes son los publicados.');
    var estTodas = estado.cob.anios[String(estado.anio)];
    if (estTodas && estTodas.muestra_parcial) partes.push('El año ' + estado.anio + ' es una muestra parcial (' + num(estTodas.estaciones) + ' estaciones).');
    partes.push('Cartoteca IGN: mapas nacionales de 1960, 1969, 1975 y 1976 (ver historico/README.md).');
    $('#af-nota').textContent = partes.join(' · ');
  }

  function dibujarGrafica(series) {
    var W = 640, H = 220, m = { l: 56, r: 10, t: 12, b: 26 };
    var idx = IND[estado.indicador];
    var datos = series.map(function (s) {
      return s[1].filter(function (r) { return r[0] >= estado.desde && r[0] <= estado.hasta; });
    });
    var anios = [];
    datos.forEach(function (f) { f.forEach(function (r) { if (anios.indexOf(r[0]) < 0) anios.push(r[0]); }); });
    anios.sort(function (a, b) { return a - b; });
    if (!anios.length) { $('#af-graf').innerHTML = '<p class="af-cob">Sin datos en el periodo elegido.</p>'; return; }
    var x0 = anios[0], x1 = anios[anios.length - 1];
    var vals = [];
    datos.forEach(function (f) { f.forEach(function (r) { if (r[idx] != null) vals.push(r[idx]); }); });
    var vmin = Math.min.apply(null, vals), vmax = Math.max.apply(null, vals);
    if (vmin === vmax) { vmin = vmin * 0.9; vmax = (vmax || 1) * 1.1; }
    var X = function (a) { return m.l + (x1 === x0 ? 0.5 : (a - x0) / (x1 - x0)) * (W - m.l - m.r); };
    var Y = function (v) { return m.t + (1 - (v - vmin) / (vmax - vmin)) * (H - m.t - m.b); };
    var g = ['<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Serie de ' + esc(NOMBRE_IND[estado.indicador]) + '">'];
    for (var k = 0; k <= 4; k++) {
      var v = vmin + (vmax - vmin) * k / 4, y = Y(v);
      g.push('<line x1="' + m.l + '" y1="' + y + '" x2="' + (W - m.r) + '" y2="' + y + '" stroke="#1d3345"/>');
      g.push('<text x="' + (m.l - 6) + '" y="' + (y + 4) + '" fill="#9fb3c8" font-size="10" text-anchor="end">' + esc(compacto(v)) + '</text>');
    }
    g.push('<text x="' + m.l + '" y="' + (H - 8) + '" fill="#9fb3c8" font-size="10">' + x0 + '</text>');
    g.push('<text x="' + (W - m.r) + '" y="' + (H - 8) + '" fill="#9fb3c8" font-size="10" text-anchor="end">' + x1 + '</text>');
    series.forEach(function (s, si) {
      var f = datos[si].filter(function (r) { return r[idx] != null; });
      if (!f.length) return;
      var d = f.map(function (r, i) { return (i ? 'L' : 'M') + X(r[0]).toFixed(1) + ' ' + Y(r[idx]).toFixed(1); }).join(' ');
      g.push('<path d="' + d + '" fill="none" stroke="' + s[2] + '" stroke-width="2"/>');
      f.forEach(function (r) {
        var av = avisosDe(r);
        g.push('<circle cx="' + X(r[0]).toFixed(1) + '" cy="' + Y(r[idx]).toFixed(1) + '" r="2.6" fill="' +
          (av.indexOf('cero_anomalo') >= 0 ? '#ef4444' : s[2]) + '"><title>' + esc(s[0].id + ' · ' + r[0] + ' · ' + num(r[idx]) +
          (av.indexOf('estimacion') >= 0 ? ' · estimación' : '')) + '</title></circle>');
      });
    });
    g.push('</svg>');
    $('#af-graf').innerHTML = g.join('');
    var ley = $('#af-leyenda');
    ley.innerHTML = '';
    series.forEach(function (s) {
      var d = el('span');
      d.innerHTML = '<i style="background:' + s[2] + '"></i>' + esc(s[0].id + ' · ' + (s[0].nombre || '') + ' · ' + (s[0].prov || ''));
      ley.appendChild(d);
    });
  }
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function compacto(v) { return Math.abs(v) >= 1000 ? (v / 1000).toFixed(Math.abs(v) >= 10000 ? 0 : 1) + 'k' : (Math.round(v * 10) / 10).toString(); }

  function pintarTabla(series, c1, c2) {
    var años = [];
    series.forEach(function (s) { s[1].forEach(function (r) { if (r[0] >= estado.desde && r[0] <= estado.hasta && años.indexOf(r[0]) < 0) años.push(r[0]); }); });
    años.sort(function (a, b) { return b - a; });
    var html = ['<table><thead><tr><th>Año</th><th>Estación</th><th>IMD</th><th>Ligeros</th><th>Pesados</th>' +
      '<th>% pes.</th><th>Días</th><th>% func.</th><th>Edición</th><th>Medición</th><th>Fuente</th></tr></thead><tbody>'];
    años.forEach(function (a) {
      series.forEach(function (s) {
        var r = null;
        for (var i = 0; i < s[1].length; i++) if (s[1][i][0] === a) r = s[1][i];
        if (!r) return;
        var av = avisosDe(r);
        var med = av.indexOf('estimacion') >= 0 ? 'estimación' : (r[5] ? 'directa' : 'sin dato');
        if (av.indexOf('cero_anomalo') >= 0) med += ' · cero anómalo';
        var info = filaDeFuente(r[11]);
        html.push('<tr><td>' + a + '</td><td>' + esc(s[0].id) + '</td><td>' + num(r[1]) + '</td><td>' + num(r[2]) +
          '</td><td>' + num(r[3]) + '</td><td>' + conUno(r[4]) + '</td><td>' + (r[5] == null ? '—' : r[5]) +
          '</td><td>' + (r[6] == null ? '—' : r[6]) + '</td><td>' + (r[10] == null ? '—' : r[10]) + '</td><td>' + med +
          '</td><td>' + (info && info.url ? '<a href="' + esc(enlaceFuente(r)) + '" target="_blank" rel="noopener">pág. ' + (r[12] || '—') + '</a>' : '—') + '</td></tr>');
      });
    });
    html.push('</tbody></table>');
    $('#af-tabla').innerHTML = html.join('');
  }

  // --- mapa ---------------------------------------------------------------------------
  function pintarMapa() {
    if (typeof L === 'undefined' || typeof mapa === 'undefined') { alert('El mapa no está disponible'); return; }
    if (estado.capa) { mapa.removeLayer(estado.capa); estado.capa = null; }
    if (!estado.mapaAnio) return;
    carga('anual/' + estado.mapaAnio + '.json').then(function (d) {
      var feats = [], prov = estado.prov;
      d.filas.forEach(function (f) {
        var e = estado.cat.estaciones[f[0]];
        if (!e || !e.lat || prov && e.prov !== prov) return;
        feats.push({ type: 'Feature', geometry: { type: 'Point', coordinates: [e.lon, e.lat] },
          properties: { id: e.id, imd: f[1], ligeros: f[2], pesados: f[3], dias: f[4], funcionamiento: f[5],
            edicion: f[6], fuente: f[7], nombre: e.nombre, prov: e.prov, carretera: e.carretera, pk: e.pk } });
      });
      estado.capa = L.geoJSON({ type: 'FeatureCollection', features: feats }, {
        pointToLayer: function (feat, latlng) {
          var p = feat.properties;
          return L.circleMarker(latlng, { radius: 3.6, color: colorImd(p.imd), weight: 1, fillOpacity: 0.85 });
        },
        onEachFeature: function (feat, layer) {
          var p = feat.properties, info = filaDeFuente(p.fuente);
          var url = info && info.url ? info.url : '';
          layer.bindPopup('<b>' + esc(p.id) + '</b> · ' + esc(p.nombre || '') + '<br>' +
            esc(p.carretera || '') + ' PK ' + (p.pk == null ? '—' : p.pk) + ' · ' + esc(p.prov || '') + '<br>' +
            'IMD ' + num(p.imd) + ' veh/día · ligeros ' + num(p.ligeros) + ' · pesados ' + num(p.pesados) + '<br>' +
            'Días de aforo: ' + (p.dias == null ? '—' : p.dias) + ' · ' + (p.dias === 0 ? 'estimación' : 'medición directa') + '<br>' +
            'Edición ' + p.edicion + ' · <a href="' + esc(url) + '" target="_blank" rel="noopener">fuente</a>' +
            ' · <a href="#" data-af-est="' + esc(p.id) + '">ver serie</a>');
        }
      }).addTo(mapa);
      estado.capa.getBounds && (feats.length && mapa.fitBounds(estado.capa.getBounds(), { padding: [30, 30], maxZoom: 9 }));
      var n = feats.length;
      if (!document.getElementById('af-leyenda-mapa')) {
        estado.leyendaMapa = L.control({ position: 'bottomright' });
        estado.leyendaMapa.onAdd = function () {
          var div = L.DomUtil.create('div', 'af-leyenda-mapa');
          div.id = 'af-leyenda-mapa';
          div.style.background = '#09131ee6'; div.style.color = '#e6eef7';
          div.style.padding = '8px 10px'; div.style.borderRadius = '8px'; div.style.font = '11px system-ui';
          return div;
        };
        estado.leyendaMapa.addTo(mapa);
      }
      var caja = document.getElementById('af-leyenda-mapa');
      if (caja) {
        caja.innerHTML = '<b>Aforos ' + estado.mapaAnio + '</b> · ' + num(n) + ' estaciones' +
          (estado.prov ? ' · ' + esc(estado.prov) : '') + '<br>' +
          RAMPA.map(function (r, i) { return '<span style="display:inline-block;margin:2px 6px 0 0"><i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:' +
            r[1] + '"></i>≥' + num(r[0]) + '</span>'; }).join('') + '<br>vehículos/día';
      }
      setTimeout(function () {
        var caja2 = document.getElementById('af-leyenda-mapa');
        if (caja2 && n === 0) caja2.innerHTML = '<b>Aforos ' + estado.mapaAnio + '</b> · sin estaciones con coordenadas' + (estado.prov ? ' en ' + esc(estado.prov) : '');
      }, 0);
    });
  }

  // --- exportaciones ------------------------------------------------------------------
  function descargar(nombre, tipo, contenido) {
    var b = new Blob([contenido], { type: tipo });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(b); a.download = nombre;
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
  function filasActuales() {
    var est = estado.cat.estaciones[estado.est1];
    if (!est) return Promise.resolve([]);
    var e2 = estado.est2 && estado.cat.estaciones[estado.est2];
    return Promise.all([shard(est.prov), e2 ? shard(e2.prov) : Promise.resolve(null)]).then(function (r) {
      var salida = [];
      [[est, r[0]], e2 ? [e2, r[1]] : null].filter(Boolean).forEach(function (par) {
        var e = par[0], sh = par[1];
        var filas = ((sh.estaciones[e.id] || {}).filas) || [];
        filas.forEach(function (f) {
          if (f[0] < estado.desde || f[0] > estado.hasta) return;
          var info = filaDeFuente(f[11]);
          var av = avisosDe(f);
          salida.push({ codigo: e.id, provincia: e.prov, carretera: e.carretera, pk: e.pk,
            localidad: e.nombre, lat: e.lat, lon: e.lon, anio: f[0], imd: f[1], ligeros: f[2],
            pesados: f[3], pct_pesados: f[4], dias: f[5], funcionamiento: f[6], crec_total: f[7],
            crec_ligeros: f[8], crec_pesados: f[9], edicion: f[10],
            fuente: info ? info.titulo : '', fuente_url: enlaceFuente(f),
            medicion: av.indexOf('estimacion') >= 0 ? 'estimacion' : (f[5] ? 'directa' : 'sin_dato'),
            avisos: av.join(';') });
        });
      });
      salida.sort(function (a, b) { return a.codigo < b.codigo ? -1 : a.codigo > b.codigo ? 1 : a.anio - b.anio; });
      return salida;
    });
  }
  function csvDe(filas) {
    var cols = ['codigo', 'provincia', 'carretera', 'pk', 'localidad', 'anio', 'imd', 'ligeros', 'pesados',
      'pct_pesados', 'dias', 'funcionamiento', 'crec_total', 'crec_ligeros', 'crec_pesados', 'edicion',
      'medicion', 'avisos', 'fuente', 'fuente_url'];
    var lin = [cols.join(',')];
    filas.forEach(function (o) {
      lin.push(cols.map(function (c) {
        var v = o[c];
        if (v == null) return '';
        v = String(v).replace(/"/g, '""');
        return /[",\n;]/.test(v) ? '"' + v + '"' : v;
      }).join(','));
    });
    return lin.join('\n') + '\n';
  }
  function exportarCsv() {
    filasActuales().then(function (filas) {
      descargar('aforos_' + estado.est1 + (estado.est2 ? '_vs_' + estado.est2 : '') + '_' + estado.desde + '-' + estado.hasta + '.csv',
        'text/csv;charset=utf-8', csvDe(filas));
    });
  }
  function exportarGeoJson() {
    if (estado.mapaAnio) {
      carga('anual/' + estado.mapaAnio + '.json').then(function (d) {
        var feats = [];
        d.filas.forEach(function (f) {
          var e = estado.cat.estaciones[f[0]];
          if (!e || !e.lat) return;
          if (estado.prov && e.prov !== estado.prov) return;
          feats.push({ type: 'Feature', geometry: { type: 'Point', coordinates: [e.lon, e.lat] },
            properties: { estacion: e.id, localidad: e.nombre, provincia: e.prov, carretera: e.carretera,
              pk: e.pk, anio: estado.mapaAnio, imd: f[1], ligeros: f[2], pesados: f[3], dias: f[4],
              funcionamiento: f[5], edicion: f[6], fuente: (filaDeFuente(f[7]) || {}).titulo || '',
              fuente_url: (filaDeFuente(f[7]) || {}).url || '' } });
        });
        descargar('aforos_' + estado.mapaAnio + (estado.prov ? '_' + slug(estado.prov) : '') + '.geojson',
          'application/geo+json', JSON.stringify({ type: 'FeatureCollection',
            propiedades: { fuente: 'DGC · Ministerio de Transportes', anio: estado.mapaAnio,
              aviso: 'Cobertura del año: ' + (estado.cob.anios[String(estado.mapaAnio)] || {}).estaciones + ' estaciones. No es necesariamente la red completa.' },
            features: feats }));
      });
      return;
    }
    filasActuales().then(function (filas) {
      var por = {};
      filas.forEach(function (o) {
        por[o.codigo] = por[o.codigo] || { o: o, filas: [] };
        por[o.codigo].filas.push(o);
      });
      var feats = [];
      for (var k in por) {
        var g = por[k];
        if (g.o.lat == null) continue;
        var ult = g.filas[g.filas.length - 1];
        var props = { estacion: g.o.codigo, localidad: g.o.localidad, provincia: g.o.provincia,
          carretera: g.o.carretera, pk: g.o.pk, anio_ultimo: ult.anio, imd: ult.imd, ligeros: ult.ligeros,
          pesados: ult.pesados, dias: ult.dias, funcionamiento: ult.funcionamiento, edicion: ult.edicion,
          fuente: ult.fuente, fuente_url: ult.fuente_url };
        feats.push({ type: 'Feature', geometry: { type: 'Point', coordinates: [g.o.lon, g.o.lat] }, properties: props });
      }
      descargar('aforos_' + estado.est1 + '_' + estado.desde + '-' + estado.hasta + '.geojson',
        'application/geo+json', JSON.stringify({ type: 'FeatureCollection', features: feats }));
    });
  }


  // --- informe nacional (historico/datos/informe.json; lo genera normalizar.py) ---------
  // Las capas de aforos del visor (DGC / Hermes): al activar una se abre el informe.
  var CAPAS_AFORO = ['hermes-aforos', 'hermes-imd-estacion-total', 'hermes-imd-estacion-ligeros',
    'hermes-imd-estacion-pesados', 'hermes-imd-tramo-total', 'hermes-imd-tramo-coches',
    'hermes-imd-tramo-asc', 'hermes-imd-tramo-desc', 'hermes-pct-pesados'];
  var inf = { datos: null, tramo: 0, que: 'provincias' };

  function crearDialogoInforme() {
    estilo();
    var d = $('#visor-aforos-informe');
    if (d) return d;
    d = el('dialog', { id: 'visor-aforos-informe', class: 'af-dlg', 'aria-label': 'Informe nacional de aforos' });
    d.innerHTML = [
      '<header><h2>Informe · aforos de España (DGC 1973–2024)</h2>',
      '<button id="afi-consulta" title="Consulta por estación">Consulta por estación</button>',
      '<button id="afi-cerrar" title="Cerrar">✕</button></header>',
      '<div class="af-cuerpo">',
      '<div class="af-kpi" id="afi-kpi"></div>',
      '<div id="afi-graf"></div>',
      '<p class="af-cob" id="afi-nota"></p>',
      '<h3 class="af-h3">Cuánto ha crecido, por provincia y por carretera</h3>',
      '<div class="af-fila">',
      '  <label>Tramo <select id="afi-tramo"></select></label>',
      '  <label>Agrupar por <select id="afi-que"><option value="provincias">Provincia</option><option value="carreteras">Carretera</option></select></label>',
      '  <button id="afi-csv">Exportar CSV</button>',
      '</div>',
      '<div class="af-tabla" id="afi-tabla"></div>',
      '<p class="af-pista">↔ Desliza la tabla para ver todas las columnas</p>',
      '<h3 class="af-h3">Pesados por provincia (último año)</h3>',
      '<div class="af-tabla" id="afi-pesados"></div>',
      '<h3 class="af-h3">Calidad de la serie</h3>',
      '<p class="af-cob" id="afi-calidad"></p>',
      '</div>'
    ].join('');
    document.body.appendChild(d);
    $('#afi-cerrar', d).onclick = function () { d.close(); };
    $('#afi-consulta', d).onclick = function () { d.close(); abrir(); };
    $('#afi-tramo', d).onchange = function () { inf.tramo = +this.value; pintarTablaInforme(); };
    $('#afi-que', d).onchange = function () { inf.que = this.value; pintarTablaInforme(); };
    $('#afi-csv', d).onclick = exportarInformeCsv;
    return d;
  }

  function abrirInforme() {
    var d = crearDialogoInforme();
    if (!d.open) d.showModal();
    if (inf.datos) { pintarInforme(); return; }
    carga('informe.json').then(function (x) { inf.datos = x; pintarInforme(); })
      .catch(function (e) { $('#afi-kpi').textContent = 'No se ha podido cargar el informe: ' + e.message; });
  }

  function pintarInforme() {
    var d = inf.datos;
    if (!d) return;
    var p = d.panel, r = (d.resumen || {}).anios || [];
    var k = [];
    if (p && p.anios && p.anios.length) {
      var pri = p.anios[0], ult = p.anios[p.anios.length - 1];
      var vp = pri.mediana_imd ? Math.round(1000 * (ult.mediana_imd - pri.mediana_imd) / pri.mediana_imd) / 10 : null;
      var mn = p.anios.reduce(function (a, b) { return b.mediana_imd < a.mediana_imd ? b : a; });
      var mx = p.anios.reduce(function (a, b) { return b.mediana_imd > a.mediana_imd ? b : a; });
      k.push('Panel fijo de ' + num(p.estaciones) + ' estaciones (' + p.base + '–' + p.hasta +
        '): mediana de IMD ' + num(pri.mediana_imd) + ' en ' + pri.anio + ' → ' + num(ult.mediana_imd) +
        ' en ' + ult.anio + ' (' + (vp > 0 ? '+' : '') + conUno(vp) + '%)');
      k.push('<small>Mínimo ' + num(mn.mediana_imd) + ' en ' + mn.anio + ' · máximo ' + num(mx.mediana_imd) +
        ' en ' + mx.anio + ' · % de pesados en el panel: ' + conUno(pri.mediana_pct_pesados) + '% (' + pri.anio +
        ') → ' + conUno(ult.mediana_pct_pesados) + '% (' + ult.anio + ')</small>');
    }
    if (r.length) {
      var u = r[r.length - 1];
      k.push('<small>Último año (' + u.anio + '): ' + num(u.cobertura_estaciones) + ' estaciones en ' +
        u.provincias + ' provincias' + (u.muestra_parcial ? ' · ⚠ muestra parcial: no es la red nacional completa' : '') + '</small>');
    }
    var q = (d.calidad || {}).resumen || {};
    k.push('<small>Serie: ' + num(q.filas_canonicas) + ' filas de ' + num(q.estaciones) + ' estaciones, ' +
      d.primer_anio + '–' + d.ultimo_anio + '</small>');
    $('#afi-kpi').innerHTML = k.join('<br>');
    dibujarPanel(p);
    $('#afi-nota').textContent = (d.aviso || '') + ' ' + (p && p.definicion ? p.definicion : '');
    var s = $('#afi-tramo');
    s.innerHTML = '';
    (d.tramos || []).forEach(function (t, i) {
      s.appendChild(el('option', { value: String(i) }, t.desde + ' → ' + t.hasta));
    });
    if (inf.tramo >= (d.tramos || []).length) inf.tramo = 0;
    s.value = String(inf.tramo);
    pintarTablaInforme();
    pintarPesados(d);
    var av = q.avisos || {};
    var nombres = { estimacion: 'estimaciones (0 días de aforo)', cero_anomalo: 'ceros anómalos (fuera de variaciones)',
      total_no_suma: 'filas cuya IMD no suma ligeros + pesados (más del 5 %)', dias_mayor_que_366: 'filas con más de 366 días',
      sin_dias: 'filas sin días de aforo' };
    var extra = [];
    for (var x in av) if (nombres[x]) extra.push(num(av[x]) + ' ' + nombres[x]);
    $('#afi-calidad').textContent = num(q.conflictos) + ' años con dos ediciones distintas · ' +
      num(q.equivalencias) + ' equivalencias de estación verificadas' + (extra.length ? ' · ' + extra.join(' · ') : '');
  }

  function dibujarPanel(p) {
    var caja = $('#afi-graf');
    if (!p || !p.anios || !p.anios.length) { caja.innerHTML = ''; return; }
    var f = p.anios.filter(function (x) { return x.cubre_panel && x.mediana_imd != null; });
    if (!f.length) { caja.innerHTML = ''; return; }
    var W = 640, H = 200, m = { l: 56, r: 10, t: 12, b: 24 };
    var x0 = f[0].anio, x1 = f[f.length - 1].anio;
    var vals = f.map(function (x) { return x.mediana_imd; });
    var vmin = Math.min.apply(null, vals), vmax = Math.max.apply(null, vals);
    if (vmin === vmax) { vmin = vmin * 0.9; vmax = (vmax || 1) * 1.1; }
    var X = function (a) { return m.l + (x1 === x0 ? 0.5 : (a - x0) / (x1 - x0)) * (W - m.l - m.r); };
    var Y = function (v) { return m.t + (1 - (v - vmin) / (vmax - vmin)) * (H - m.t - m.b); };
    var g = ['<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Mediana de IMD del panel fijo">'];
    for (var k = 0; k <= 4; k++) {
      var v = vmin + (vmax - vmin) * k / 4, y = Y(v);
      g.push('<line x1="' + m.l + '" y1="' + y + '" x2="' + (W - m.r) + '" y2="' + y + '" stroke="#1d3345"/>');
      g.push('<text x="' + (m.l - 6) + '" y="' + (y + 4) + '" fill="#9fb3c8" font-size="10" text-anchor="end">' +
        esc(compacto(v)) + '</text>');
    }
    g.push('<text x="' + m.l + '" y="' + (H - 8) + '" fill="#9fb3c8" font-size="10">' + x0 + '</text>');
    g.push('<text x="' + (W - m.r) + '" y="' + (H - 8) + '" fill="#9fb3c8" font-size="10" text-anchor="end">' + x1 + '</text>');
    g.push('<path d="' + f.map(function (x, i) {
      return (i ? 'L' : 'M') + X(x.anio).toFixed(1) + ' ' + Y(x.mediana_imd).toFixed(1);
    }).join(' ') + '" fill="none" stroke="#38bdf8" stroke-width="2"/>');
    f.forEach(function (x) {
      g.push('<circle cx="' + X(x.anio).toFixed(1) + '" cy="' + Y(x.mediana_imd).toFixed(1) +
        '" r="2.6" fill="#38bdf8"><title>' + esc(x.anio + ' · ' + num(x.mediana_imd) + ' veh/día · ' +
        num(x.estaciones) + ' estaciones') + '</title></circle>');
    });
    g.push('</svg>');
    caja.innerHTML = g.join('');
  }

  function bloqueInforme() {
    var d = inf.datos;
    var t = ((d && d.tramos) || [])[inf.tramo];
    if (!t) return null;
    var b = t[inf.que];
    return { t: t, b: b, grupos: (b && b.grupos) || [], clave: inf.que === 'provincias' ? 'provincia' : 'carretera' };
  }

  function pintarTablaInforme() {
    var bi = bloqueInforme();
    if (!bi) return;
    var h = ['<table><thead><tr><th>' + (inf.que === 'provincias' ? 'Provincia' : 'Carretera') +
      '</th><th>Estaciones</th><th>IMD ' + bi.t.desde + '</th><th>IMD ' + bi.t.hasta +
      '</th><th>Variación</th><th>p25</th><th>p75</th></tr></thead><tbody>'];
    bi.grupos.forEach(function (g) {
      h.push('<tr><td>' + esc(g[bi.clave]) + '</td><td>' + num(g.estaciones) + '</td><td>' +
        num(g.mediana_imd_desde) + '</td><td>' + num(g.mediana_imd_hasta) + '</td><td>' +
        (g.mediana_variacion_pct > 0 ? '+' : '') + conUno(g.mediana_variacion_pct) + '%</td><td>' +
        conUno(g.p25_variacion_pct) + '%</td><td>' + conUno(g.p75_variacion_pct) + '%</td></tr>');
    });
    h.push('</tbody></table>');
    $('#afi-tabla').innerHTML = h.join('') + '<p class="af-cob">' + esc(bi.b.definicion || '') + ' ' +
      esc('Se muestran ' + bi.grupos.length + ' de ' + bi.b.n_grupos + ' grupos con datos en los dos años.') + '</p>';
  }

  function pintarPesados(d) {
    var pz = d.pesados;
    if (!pz) return;
    var h = ['<table><thead><tr><th>Provincia</th><th>Estaciones</th><th>Mediana % pesados</th><th>p25</th><th>p75</th></tr></thead><tbody>'];
    (pz.provincias || []).forEach(function (x) {
      h.push('<tr><td>' + esc(x.provincia) + '</td><td>' + num(x.estaciones) + '</td><td>' +
        conUno(x.mediana_pct_pesados) + '%</td><td>' + conUno(x.p25_pct_pesados) + '%</td><td>' +
        conUno(x.p75_pct_pesados) + '%</td></tr>');
    });
    h.push('</tbody></table>');
    $('#afi-pesados').innerHTML = h.join('') + '<p class="af-cob">' + esc(pz.definicion || '') + '</p>';
  }

  function exportarInformeCsv() {
    var bi = bloqueInforme();
    if (!bi) return;
    var cols = [bi.clave, 'estaciones', 'mediana_imd_desde', 'mediana_imd_hasta', 'mediana_variacion_pct',
      'p25_variacion_pct', 'p75_variacion_pct'];
    var lin = [cols.join(',')];
    bi.grupos.forEach(function (g) {
      lin.push(cols.map(function (c) {
        var v = g[c];
        if (v == null) return '';
        v = String(v).replace(/"/g, '""');
        return /[",\n]/.test(v) ? '"' + v + '"' : v;
      }).join(','));
    });
    descargar('informe_aforos_' + inf.que + '_' + bi.t.desde + '-' + bi.t.hasta + '.csv',
      'text/csv;charset=utf-8', lin.join('\n') + '\n');
  }

  if (typeof window !== 'undefined') {
    window.Aforos = { abrir: abrir, abrirInforme: abrirInforme, estado: estado,
      compararFilas: compararFilas, csvDe: csvDe };
  }
  if (typeof document !== 'undefined') {
    document.addEventListener('click', function (ev) {
      var t = ev.target.closest ? ev.target.closest('[data-af-est]') : null;
      if (t) {
        ev.preventDefault();
        estado.est1 = t.getAttribute('data-af-est');
        var d = $('#visor-aforos');
        if (d && !d.open) d.showModal();
        if (estado.cat) { pintarEstaciones(); $('#af-est1').value = estado.est1; pintarSerie(); }
        return;
      }
      var b = ev.target.closest ? ev.target.closest('[data-abrir-aforos]') : null;
      if (b) { ev.preventDefault(); abrir(); return; }
      var bi = ev.target.closest ? ev.target.closest('[data-abrir-informe]') : null;
      if (bi) { ev.preventDefault(); abrirInforme(); }
    });
    document.addEventListener('change', function (ev) {
      var t = ev.target;
      if (!t || !t.dataset || !t.dataset.capa || !t.checked) return;
      if (CAPAS_AFORO.indexOf(t.dataset.capa) < 0) return;
      abrirInforme();
    }, true);
    document.addEventListener('DOMContentLoaded', function () {
      var btn = document.getElementById('btn-series-dgc');
      if (btn) btn.addEventListener('click', abrir);
    });
    if (document.readyState !== 'loading') {
      var btn2 = document.getElementById('btn-series-dgc');
      if (btn2) btn2.addEventListener('click', abrir);
    }
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { compararFilas: compararFilas, csvDe: csvDe, colorImd: colorImd, IND: IND };
  }
})();
