// Mapa de Tráfico DGC. Mismo lector para Leaflet y Node 20+.
(() => {
  const years = [2021,2020,2019,2018,2017,2016,2015];
  function source(year,kind) {
    if (!years.includes(year) || !['estaciones','tramos'].includes(kind)) throw Error('Edición desconocida');
    const id = Number(kind === 'tramos') + Number(year === 2021 || year < 2019);
    return year < 2019
      ? 'https://mapas.fomento.gob.es/arcgis/rest/services/MapaTrafico/Mapa'+year+'web/MapServer/'+id
      : 'https://services1.arcgis.com/nCKYwcSONQTkPA4K/arcgis/rest/services/Mapa_de_tr%C3%A1fico_de_la_DGC_'+year+'/FeatureServer/'+id;
  }
  function fuentes(year,kind){
    const urls=[source(year,kind)];
    if(year===2019)urls.push('https://mapas.fomento.gob.es/arcgis/rest/services/MapaTrafico/Mapa2019web/MapServer/'+(kind==='tramos'?2:1));
    return urls;
  }
  const identidad=typeof document==='undefined'?require('./identidad-capas.js'):globalThis.identidadCapas;
  const consultar=identidad.lector(descargar);
  function read(year,kind,bbox,signal,limit=Number.MAX_SAFE_INTEGER){
    return consultar(fuentes(year,kind),{year,kind,bbox,limit},signal);
  }
  async function descargar(url,{year,kind,bbox,limit},signal){
    async function query(params) {
      const r = await fetch(url+'/query?'+new URLSearchParams(params),{
        signal:AbortSignal.any([signal,AbortSignal.timeout(60000)])
      });
      if (!r.ok) throw Error('HTTP '+r.status);
      const data = await r.json();
      if (data.error) throw Error(data.error.message);
      return data;
    }
    const area = bbox ? {geometry:bbox,geometryType:'esriGeometryEnvelope',inSR:4326,spatialRel:'esriSpatialRelIntersects'} : {};
    const {objectIds,exceededTransferLimit} = await query({where:'1=1',...area,returnIdsOnly:true,f:'json'});
    if (exceededTransferLimit || !Array.isArray(objectIds) || !objectIds.every(Number.isSafeInteger)) throw Error('Identificadores ausentes');
    const ids = [...new Set(objectIds)];
    if (ids.length > limit) throw Object.assign(Error('Acerca el mapa para consultar esta zona'),{name:'LimiteVista'});
    const features = [];
    for (let i=0;i<ids.length;i+=150) {
      const batch = ids.slice(i,i+150);
      const page = await query({objectIds:batch.join(','),outFields:'*',returnGeometry:true,outSR:4326,f:'geojson'});
      if(page.exceededTransferLimit||page.properties?.exceededTransferLimit) throw Error('Entrega parcial de la DGC');
      const pending = new Set(batch);
      for (const f of page.features) {
        if (!pending.delete(Number(f.id ?? f.properties.FID ?? f.properties.OBJECTID))) throw Error('Registro inesperado');
        features.push(f);
      }
      if (pending.size) throw Error('Entrega parcial de la DGC');
    }
    return {type:'FeatureCollection',year,kind,source:url,features};
  }
  if (typeof document === 'undefined') {
    module.exports = {read,source,fuentes};
    if (require.main === module) {
      const [year,kind,bbox] = process.argv.slice(2);
      read(Number(year),kind,bbox,new AbortController().signal)
        .then(data => console.log(JSON.stringify(data)))
        .catch(e => { console.error(e.message); process.exitCode=1; });
    }
    return;
  }
  const button = document.getElementById('btn-dgc');
  const box = document.createElement('section');
  box.hidden = true;
  box.id="trafico-dgc";
  box.className="viaje";
  box.innerHTML = `<button style="float:right" aria-label="Cerrar tráfico">×</button>
    <strong>Mapa de tráfico · DGC</strong><br>
    <select aria-label="Año"></select>
    <select aria-label="Objetos"><option value="estaciones">Estaciones</option><option value="tramos">Tramos</option></select>
    <select aria-label="IMD"><option value="total">Total</option><option value="ligero">Ligeros</option><option value="pesado">Pesados</option></select>
    <div>IMD · veh/día <span style="color:var(--baja)">● &lt;5 mil</span> <span style="color:var(--ambar)">● 5–25 mil</span> <span style="color:var(--alta)">● ≥25 mil</span></div>
    <div role="status"></div>
    <button>GeoJSON</button> <a target="_blank" rel="noopener">Principal</a> <a data-reserva hidden target="_blank" rel="noopener">Alternativa</a>
    · <a href="https://mapadetrafico.transportes.gob.es/" target="_blank" rel="noopener">Visor DGC</a>`;
  document.body.append(box);
  const [year,kind,metric] = box.querySelectorAll('select');
  years.forEach(y => year.add(new Option(y,y)));
  const [close,save] = box.querySelectorAll('button');
  box.onkeydown=e=>{if(e.key==="Escape")close.click()};
  const status = box.querySelector('[role=status]');
  let request,layer,data,timer;
  function paint() {
    layer?.remove();
    const style = f => {
      const key = Object.keys(f.properties).find(k => k.toLowerCase().startsWith('imd_'+metric.value));
      const n = f.properties[key];
      const color = n == null || n === '' || !(n>=0) ? '#94a3b8' : n<5000 ? '#5eead4' : n<25000 ? '#fbbf24' : '#fb7185';
      return {color,weight:4,radius:6,fillOpacity:.9};
    };
    layer = L.geoJSON(data,{style,pointToLayer:(f,ll)=>L.circleMarker(ll,style(f)),
      onEachFeature(f,l) {
        const card = document.createElement('div');
        card.style.cssText='white-space:pre-line;overflow-wrap:anywhere;max-height:36vh;overflow:auto';
        card.textContent = 'DGC · '+data.year+' · IMD en veh/día\n'+Object.entries(f.properties)
          .map(([k,v])=>k+' · '+(v ?? 'Sin dato')).join('\n');
        l.bindPopup(card,{maxWidth:245,autoPan:false});
      }
    }).addTo(mapa);
  }
  function refresh() {
    clearTimeout(timer);
    request?.abort();
    layer?.remove();
    data=null;
    save.disabled=true;
    if (box.hidden) return;
    const [primaria,otra]=fuentes(+year.value,kind.value);
    box.querySelector('a').href=primaria;
    const reserva=box.querySelector('[data-reserva]');
    reserva.hidden=!otra;
    if(otra)reserva.href=otra;
    else reserva.removeAttribute('href');
    status.textContent='Consultando zona…';
    timer=setTimeout(async()=>{
      request=new AbortController();
      const {signal}=request;
      try {
        const result=await read(+year.value,kind.value,mapa.getBounds().toBBoxString(),signal,
          kind.value==='tramos'?750:4500);
        if (signal.aborted) return;
        data=result;
        paint();
        status.textContent=data.features.length+' '+kind.value+' en la zona'+(data.respaldo?' · alternativa verificada':' · fuente principal');
        save.disabled=!data.features.length;
      } catch(e) {
        if (!signal.aborted) status.textContent=/^(Acerca|La fuente alternativa)/.test(e.message)?e.message:'Consulta incompleta. Mueve el mapa para reintentar.';
      }
    },350);
  }
  save.onclick=()=>{
    const a=document.createElement('a');
    a.download='DGC-'+data.year+'-'+data.kind+'.geojson';
    a.href=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/geo+json'}));
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  };
  year.onchange=kind.onchange=refresh;
  metric.onchange=()=>{if(data) paint()};
  button.onclick=close.onclick=()=>{
    box.hidden=!box.hidden;
    if(!box.hidden && matchMedia("(max-width:820px), (max-width:1024px) and (max-height:500px)").matches)plegarHud(false);
    button.setAttribute('aria-expanded',String(!box.hidden));
    mapa[box.hidden?'off':'on']('moveend',refresh);
    refresh();
  };
})();
