(() => {
  function compare(rows, start, end, field) {
    const span = rows.filter(r=>r[0]>=start && r[0]<=end);
    if (start>=end || span.length!==end-start+1) return 'Faltan años o el intervalo es inválido';
    if (span.some(r=>r[7]==='Duplicado')) return 'Año duplicado';
    if (span.some(r=>!r[1] || r[field]==null)) return 'IMD ausente o total cero';
    if (span.slice(1).some(r=>/\bNC\b/.test(r[7]))) return 'Ruptura de serie (NC)';
    const refs = new Set(span.map(r=>r[7].replace(/\bNC\b/g,'').trim()));
    if (refs.size>1) return 'Cambio de referencia';
    const a=span[0][field], b=span.at(-1)[field];
    if (field===4) return (b-a).toFixed(2)+' puntos porcentuales';
    return (b-a).toLocaleString('es-ES')+' veh/día · '+(a?((b/a-1)*100).toFixed(1)+' %':'base cero');
  }
  if (typeof document==='undefined') {module.exports=compare;return}
  const button=document.getElementById('btn-series-dgc');
  const dialog=document.createElement('dialog');
  dialog.id='serie-historica';
  dialog.setAttribute('aria-label','Aforos históricos');
  dialog.innerHTML=`<style>
    #serie-historica{box-sizing:border-box;width:min(760px,96vw);max-height:90dvh;overflow:auto;background:#102234;color:#f1f5f9;border:1px solid #456078;border-radius:14px;padding:18px;font:14px/1.5 system-ui;margin:auto}
    #serie-historica::backdrop{background:#071521aa}
    #serie-historica :is(button,input,select){border-radius:6px;border:1px solid #607c95;background:#19354b;color:white;padding:8px;max-width:100%;margin:3px 0;box-sizing:border-box}
    #serie-historica button{cursor:pointer}
    #serie-historica a,#serie-historica strong{color:#69e5d3}
    #serie-historica table{width:100%;text-align:right;font-size:13px;white-space:nowrap;font-variant-numeric:tabular-nums}
    #serie-historica td{padding:4px;border-bottom:1px solid #2e495f}
    #serie-historica th{position:sticky;top:0;background:#18384e}
    #serie-historica [data-bars]{display:flex;align-items:end;gap:2px;height:95px;border-bottom:1px solid #7690a2;margin-top:12px}
    #serie-historica [data-bars] i{flex:1;background:#5edbc9}
  </style>
  <button style="float:right" aria-label="Cerrar">✕</button><b>AFOROS · DGC</b>
  <div role="status">Cargando series…</div>
  <section hidden>
    <input type="search" aria-label="Buscar estación" placeholder="Vía, provincia, estación…">
    <label><input type="checkbox" checked> Con serie local</label><br>
    <select aria-label="Estación"></select>
    <button>Ver en mapa</button> <a target="_blank" rel="noopener">Informe DGC ↗</a>
    <article>
      <div><select aria-label="Indicador"><option value="1">IMD total</option><option value="2">Ligeros</option><option value="3">Pesados</option><option value="4">% pesados</option></select>
      Desde <select aria-label="Desde"></select> hasta <select aria-label="Hasta"></select></div>
      <strong aria-live="polite"></strong>
      <div data-bars></div>
      <input type="range" style="width:100%" aria-label="Año final">
      <div style="overflow:auto;max-height:28vh"><table><thead><tr><th>Año</th><th>IMD</th><th>Ligeros</th><th>Pesados</th><th>% pes.</th><th>Días</th><th>% func.</th><th>Ref.</th></tr></thead><tbody></tbody></table></div>
      <button>CSV</button> <button>GeoJSON</button>
    </article>
    <small>IMD en vehículos/día. Ubicación y PK de 2022. Comprueba en el informe la continuidad del tramo y los días de funcionamiento antes de interpretar una variación. El catálogo incluye estaciones sin serie local.</small>
  </section>`;
  document.body.append(dialog);
  const el=q=>dialog.querySelector(q);
  const [close,locate,csv,geo]=dialog.querySelectorAll('button');
  const [station,metric,start,end]=dialog.querySelectorAll('select');
  const [search,only,slider]=dialog.querySelectorAll('input');
  let data,marker,rows;
  const norm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toUpperCase();
  function filter(){
    const q=norm(search.value);
    const options=[];
    for(const [code,[province,road,pk,town,,,series]] of Object.entries(data)){
      if(only.checked && !series.length) continue;
      const title=[code,road,'PK '+pk,town,province].join(' · ');
      if(norm(title).includes(q)) options.push(new Option(title,code));
    }
    station.replaceChildren(...options);
    station.hidden=locate.hidden=el('a').hidden=!options.length;
    el('[role=status]').textContent=options.length+' coincidencias · '+Object.keys(data).length+' estaciones en el inventario de 2022';
    select();
  }
  function select(){
    const code=station.value;
    rows=data[code]?.[6]||[];
    el('a').href='https://mapatrafico.mitma.es/2022/informes/estaciones/Hist%C3%B3ricos/'+encodeURIComponent(code)+'_Total.pdf';
    el('article').hidden=!rows.length;
    if(!rows.length) return;
    for(const field of [start,end]) field.replaceChildren(...rows.map(([y])=>new Option(y,y)));
    start.value=rows.find(r=>r[0]>=2019)?.[0]??rows[0][0];
    if(start.value==rows.at(-1)[0]) start.selectedIndex=0;
    end.value=rows.at(-1)[0];
    slider.min=0;slider.max=rows.length-1;
    render();
  }
  function render(){
    const a=+start.value,b=+end.value,k=+metric.value;
    slider.value=end.selectedIndex;
    el('strong').textContent=a+' → '+b+' · '+compare(rows,a,b,k);
    const max=Math.max(1,...rows.map(r=>r[k]));
    const bars=el('[data-bars]'),body=el('tbody');
    bars.replaceChildren();body.replaceChildren();
    for(let y=rows[0][0];y<=rows.at(-1)[0];y++){
      const r=rows.find(row=>row[0]===y);
      const bar=document.createElement('i');
      bar.style.height=100*(r?.[k]||0)/max+'%';
      bar.style.opacity=y>=a&&y<=b?1:.25;
      bar.title=y+' · '+(r?.[k]??'Sin dato');
      bars.append(bar);
      if(!r) continue;
      const tr=body.insertRow(0);
      if(y===a||y===b) tr.style.color='#69e5d3';
      for(const value of r.slice(0,8)) tr.insertCell().textContent=value??'—';
    }
  }
  function download(asGeo){
    const code=station.value,[provincia,via,pk,,x,y]=data[code];
    const fields='anio imd ligeros pesados pct_pesados dias funcionamiento referencia crec_total crec_ligeros crec_pesados'.split(' ');
    const source=el('a').href;
    const content=asGeo?JSON.stringify({type:'Feature',geometry:{type:'Point',coordinates:[x,y]},
      properties:{code,provincia,via,pk,ubicacion:2022,source,serie:rows.map(r=>Object.fromEntries(fields.map((f,i)=>[f,r[i]])))}}):
      [['estacion',...fields,'fuente'],...rows.map(r=>[code,...r,source])].map(r=>r.join(';')).join('\n');
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([content],{type:asGeo?'application/geo+json':'text/csv;charset=utf-8'}));
    link.download=code+(asGeo?'.geojson':'.csv');link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),10000);
  }
  csv.onclick=()=>download(false);geo.onclick=()=>download(true);
  slider.oninput=()=>{end.selectedIndex=+slider.value;render()};
  start.onchange=end.onchange=metric.onchange=render;
  station.onchange=select;search.oninput=only.onchange=filter;
  close.onclick=()=>dialog.close();
  locate.onclick=()=>{
    const [,,,,x,y]=data[station.value];
    dialog.close();plegarHud(true);marker?.remove();
    mapa.setView([y,x],14);
    marker=L.circleMarker([y,x],{radius:9,color:'#14b8a6'}).addTo(mapa)
      .bindTooltip(station.value).on('click',()=>{marker.remove();dialog.showModal()});
  };
  button.onclick=async()=>{
    marker?.remove();dialog.showModal();
    if(data) return;
    try{
      const response=await fetch('historico/series.json');
      if(!response.ok) throw Error();
      data=await response.json();filter();el('section').hidden=false;
    } catch {el('[role=status]').textContent='No se pudo cargar el inventario. Cierra y vuelve a abrir.'}
  };
})();
