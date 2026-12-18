(() => {
  const $ = id => document.getElementById(id);
  const ficha = $('ficha'), buscar = $('buscar'), filtro = $('filtro');
  let capas = [], limite = 20, peticion = 0, copia = false;
  const normal = s => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const ruta = id => 'estado.html?capa=' + encodeURIComponent(id);
  const api = id => 'api/fuentes' + (id ? '?capa=' + encodeURIComponent(id) : '');
  function nodo(padre, tipo, texto) {
    const n = document.createElement(tipo);
    n.textContent = texto ?? 'Sin información';
    padre.append(n);
    return n;
  }
  function enlace(padre, nombre, valor, local=false) {
    if (!valor) return;
    try {
      const url = new URL(valor, local ? location.href : undefined);
      if (!['http:','https:'].includes(url.protocol) || (local && url.origin !== location.origin)) return;
      const a = nodo(padre,'a',nombre);
      a.href = url.href;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
    } catch { /* No convertir metadatos inválidos en enlaces. */ }
  }
  function listar() {
    const q = normal(buscar.value).trim(), f = filtro.value;
    const visibles = capas.filter(c => normal([c.id,c.titulo,c.organismo].join(' ')).includes(q) &&
      (!f || f === c.vigencia || (f==='url' && !c.con_url) ||
       (f==='lic' && c.licencia==='pendiente') || (f==='fecha' && !c.fecha_dato) ||
       (f==='fuera' && !c.visor)));
    $('cuenta').textContent = (copia ? 'Copia estática sin comprobación en directo · ' : '') +
      visibles.length + ' de ' + capas.length + ' identificadores de catálogo y visor';
    $('lista').replaceChildren();
    for (const c of visibles.slice(0,limite)) {
      const a = nodo($('lista'),'a','');
      a.href = ruta(c.id);
      nodo(a,'b',c.titulo);
      const estado = nodo(a,'span',c.vigencia);
      if (c.vigencia==='desactualizado') estado.dataset.alerta='';
      nodo(a,'small',[c.organismo || 'Organismo no identificado', c.id, c.fecha_dato || 'Sin fecha de referencia'].join(' · '));
      a.onclick = e => {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        history.pushState(null,'',a.href);
        abrir();
      };
    }
    $('mas').hidden = visibles.length <= limite;
  }
  async function abrir() {
    const turno = ++peticion;
    const id = new URLSearchParams(location.search).get('capa');
    ficha.replaceChildren();
    if (!id) return;
    const c = capas.find(x => x.id===id);
    if (!c) { ficha.textContent='Identificador desconocido. Busca otra capa.'; return; }
    ficha.textContent = 'Consultando el recibo…';
    let d;
    try { d = copia ? c : await obtener(api(id)); }
    catch {
      if (turno===peticion) ficha.textContent='No se pudo consultar la fuente. Vuelve a seleccionar la capa.';
      return;
    }
    if (turno!==peticion) return;
    ficha.replaceChildren();
    nodo(ficha,'h2',d.titulo);
    const acciones = nodo(ficha,'div','');
    acciones.className='acciones';
    enlace(acciones,'Fuente original',d.url);
    if (d.url_fuente!==d.url) enlace(acciones,'Servicio de origen',d.url_fuente);
    enlace(acciones,'Condiciones de uso',d.terminos);
    if (d.visor) enlace(acciones,'Ver en el mapa','index.html#c='+encodeURIComponent(id),true);
    if (!copia) enlace(acciones,'Ficha JSON',api(id),true);
    if (d.integridad?.recibo) enlace(acciones,'Recibo',d.integridad.recibo,true);
    const dl = nodo(ficha,'dl','');
    function dato(k,v) { nodo(dl,'dt',k); nodo(dl,'dd',v==='' ? null : v); }
    dato('Identificador',id);
    dato('Organismo',d.organismo);
    if (d.alias_de) dato('Derivada de',d.alias_de);
    if (d.cadena?.productor) dato('Productor',d.cadena.productor);
    if (d.cadena?.publica) dato('Publica',d.cadena.publica);
    dato('Referencia',d.fecha_dato ?? 'No declarada');
    dato('Descarga',d.fecha_descarga);
    dato('Frecuencia',d.frecuencia);
    dato('Vigencia',d.vigencia + (d.ttl_segundos ? ' · plazo de '+(d.ttl_segundos/3600).toLocaleString('es-ES')+' h' : ''));
    dato('Acceso externo',d.con_url ? 'Sin verificar' : 'Sin URL declarada');
    dato('Registros',d.registros?.toLocaleString('es-ES'));
    dato('Licencia',({si:'Reutilizable',no:'Redistribución restringida',pendiente:'Pendiente de evaluar'}[d.licencia] || 'Sin evaluar') +
      (d.licencia_nombre ? ' · '+d.licencia_nombre : ''));
    dato('Método',d.metodo || d.origen || d.producto);
    const i = d.integridad;
    dato('Archivo base', i ? [i.estado,i.motivo].filter(Boolean).join(' · ') : 'Sin verificar');
    if (i?.sha256) dato('SHA-256 calculado',i.sha256);
    if (i?.estado==='error' && i.sha256_recibo) dato('SHA-256 del recibo',i.sha256_recibo);
    if (i?.sellado) dato('Sellado',i.sellado);
    const volver = nodo(ficha,'button','Volver al listado');
    volver.onclick = () => { history.pushState(null,'',location.pathname); abrir(); buscar.focus(); };
    ficha.focus();
    ficha.scrollIntoView();
  }
  async function inicio() {
    try { capas=(await obtener(api())).capas; }
    catch {
      copia=true;
      const [cat,v,f]=await Promise.all(['catalogo','capas','fuentes'].map(k=>obtener('datos/'+k+'.json')));
      const ids=new Map(v.capas.map(x=>[x.id,x]));
      capas=[...new Set([...Object.keys(cat.capas),...ids.keys()])].map(id=>{
        const c=cat.capas[id]||{}, x=ids.get(id)||{}, fuente=f.capas[id]||{};
        const url=c.endpoint || fuente.url;
        return {...c,id, titulo:c.titulo||x.etiqueta||id,organismo:c.organismo||x.organismo,
          vigencia:'sin verificar',licencia:c.licencia?.estado,licencia_nombre:c.licencia?.nombre,
          terminos:c.licencia?.url_terminos,registros:c.features,visor:ids.has(id),
          url,con_url:Boolean(url),metodo:fuente.metodo};
      });
    }
    capas.sort((a,b)=>a.titulo.localeCompare(b.titulo,'es'));
    buscar.oninput=filtro.onchange=()=>{limite=20;listar();};
    $('mas').onclick=()=>{limite+=20;listar();};
    window.addEventListener('popstate',abrir);
    listar();
    await abrir();
  }
  inicio().catch(()=>{$('cuenta').textContent='No se pudo leer el directorio de fuentes.';});
})();

(async () => {
  const panel = document.getElementById('municipales');
  try {
    const d = await obtener('datos/consumos_locales.json');
    for (const [k,label] of [['agua','Agua facturada'],['luz','Electricidad facturada']]) {
      const f = d.estado_fuentes?.[k];
      const p = document.createElement('p'), a = document.createElement('a');
      a.textContent = label;
      if (d.fuentes[k]?.startsWith('https://datos.comunidad.madrid/')) a.href = d.fuentes[k];
      const anios = Object.values(d.consumos).map(x=>x[k]?.[0]).filter(Number.isInteger);
      const intervalo = [...new Set(anios)].sort().join(', ');
      p.append(a, ' · ', [f?.estado || 'sin verificar', f?.motivo, anios.length+' municipios',
        intervalo, f?.comprobado && 'Comprobado '+f.comprobado].filter(Boolean).join(' · '));
      panel.append(p);
    }
  } catch { panel.textContent = 'Sin verificación de consumos municipales.'; }
})();
