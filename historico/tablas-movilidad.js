// Las tablas se cargan de una en una, al abrir el panel.
(() => {
  const panel = document.getElementById("mov-tablas");
  const zone = document.getElementById("mov-zone");
  if (!panel || !zone) return;
  panel.innerHTML = `
    <style>
    #mov-tablas .visor-tablas{overflow:auto;max-height:42dvh;border:1px solid var(--borde);border-radius:8px;margin:10px 0}
    #mov-tablas table{width:100%;border-spacing:0;font:13px/1.35 system-ui;font-variant-numeric:tabular-nums}
    #mov-tablas th,#mov-tablas td{text-align:left;white-space:nowrap;max-width:245px;overflow-wrap:anywhere;padding:8px;border-bottom:1px solid var(--borde)}
    #mov-tablas td{white-space:normal;min-width:60px}
    #mov-tablas th{position:sticky;top:0;background:var(--panel-solido)}
    #mov-tablas input[type=search]{box-sizing:border-box;width:100%;font-size:16px;min-height:44px;background:var(--fondo);color:var(--tinta);border:1px solid var(--borde);border-radius:8px;padding:8px}
    #mov-tablas nav{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
    #mov-tablas button:disabled{opacity:.5}
    </style>
    <summary>Datos para estudios · viajes, oferta y territorio</summary>
    <label>Tabla<select id="mt-tabla"></select></label>
    <label id="mt-limit"><input type="checkbox" checked id="mt-zona"> Solo la zona seleccionada</label>
    <input type="search" id="mt-filtro" placeholder="Filtrar por nombre, fecha o código" aria-label="Filtrar filas">
    <p id="mt-nota"></p><small id="mt-total" role="status"></small>
    <div class="visor-tablas" tabindex="0"><table id="mt-datos"></table></div>
    <nav><button id="mt-prev" type="button">Anterior</button><button id="mt-next" type="button">Siguiente</button>
    <button id="mt-csv" type="button">CSV filtrado</button></nav>
    <details><summary>Procedencia de esta tabla</summary><div id="mt-fuentes"></div>
    <a href="https://www.crtm.es/" target="_blank" rel="noopener">Powered by CRTM</a> · datos explotados
    </details>`;
  const el=k=>document.getElementById("mt-"+k);
  const norm=s=>s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"");
  const node=(parent,tag,text)=>{
    const n=document.createElement(tag);n.textContent=text;parent.append(n);return n;
  };
  let data, filtered=[], offset=0, version=0;
  const size=20;
  const get=async id=>{
    const r=await fetch("historico/estudios/"+id+".json");
    if(!r.ok)throw Error(r.status);
    return r.json();
  };
  function render(){
    const table=el("datos");
    table.replaceChildren();
    table.parentElement.scrollTop=0;
    el("prev").disabled=!offset;
    el("next").disabled=offset+size>=filtered.length;
    el("csv").disabled=!filtered.length;
    if(!data)return;
    const h=table.createTHead().insertRow();
    for(const c of data.campos)node(h,"th",c).scope="col";
    const body=table.createTBody();
    for(const row of filtered.slice(offset,offset+size)){
      const tr=body.insertRow();
      for(const value of row)node(tr,"td",value==null||value===""?"—":value);
    }
    el("total").textContent=filtered.length?
      (offset+1)+"–"+Math.min(filtered.length,offset+size)+" de "+filtered.length+" filas":
      "Sin datos con estos filtros. La ausencia de registros no implica cero.";
  }
  function filter(){
    if(!data)return;
    const words=norm(el("filtro").value.trim()).split(/\s+/);
    const local=!el("limit").hidden && el("zona").checked;
    filtered=data.filas.filter(row=>(!local||row[0]===zone.value) && words.every(w=>norm(row.join(" ")).includes(w)));
    offset=0;render();
  }
  async function load(){
    const token=++version;
    data=null;filtered=[];offset=0;render();
    el("filtro").value="";el("total").textContent="Cargando datos…";
    el("nota").textContent="";el("fuentes").replaceChildren();
    try{
      const current=await get(el("tabla").value);
      if(token!==version)return;
      data=current;
      el("limit").hidden=data.campos[0]!=="ZT84";
      el("nota").textContent=(data.nota||"")+" Consulta el periodo y la unidad en la fuente. Sin error global verificado para esta tabla.";
      data.fuentes.forEach(({url},i)=>{
        const link=node(node(el("fuentes"),"div",""),"a",(i+1)+" · "+new URL(url).hostname);
        link.href=url;link.target="_blank";link.rel="noopener";
      });
      filter();
    }catch{if(token===version)el("total").textContent="Tabla no disponible. Cambia de tabla para reintentar.";}
  }
  panel.ontoggle=async()=>{
    if(!panel.open)return;
    if(!el("tabla").options.length){
      try{
        const list=await get("indice");
        for(const entry of list)el("tabla").add(new Option(entry.titulo,entry.id));
      }catch{el("total").textContent="No se pudo abrir el índice.";return;}
    }
    if(!data)load();else filter();
  };
  el("tabla").onchange=load;el("zona").onchange=filter;el("filtro").oninput=filter;
  el("prev").onclick=()=>{offset-=size;render();};
  el("next").onclick=()=>{offset+=size;render();};
  el("csv").onclick=()=>{
    if(!data)return;
    const quote=v=>{
      let value=String(v??"");
      if(typeof v==="string"&&/^\s*[=+@-]/.test(value))value="'"+value;
      return '"'+value.replaceAll('"','""')+'"';
    };
    descargar(data.id+".csv","\ufeff"+[data.campos,...filtered].map(r=>r.map(quote).join(";")).join("\r\n"),"text/csv");
  };
  zone.addEventListener("zona-activa",()=>{if(panel.open)filter();});
  render();
})();
