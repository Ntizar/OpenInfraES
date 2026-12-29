// Un único cálculo en el servidor para el visor y el chat.
window.simuladorMadrid=function(panel,areas,onResult,zone,reference){
  panel.replaceChildren();
  const add=(parent,tag,text="")=>{
    const n=document.createElement(tag);n.textContent=text;parent.append(n);return n;
  };
  const fmt=n=>n==null?"—":n.toLocaleString("es-ES",{maximumFractionDigits:2});
  const fields={};
  let active=null,baseline=null,version=0,dirty=false;
  const form=add(panel,"form");
  form.style.cssText="border:1px solid var(--borde);border-radius:12px;padding:12px;margin:10px 0";
  add(form,"strong",zone?"Escenario zonal · "+zone:"Escenario residencial · sureste");
  add(form,"p","Viviendas adicionales ocupadas en el año elegido. Valores de ejemplo editables.");
  function field(parent,key,name,value,min=0,max=100,step="any"){
    const label=add(parent,"label");label.className="pair";add(label,"span",name);
    const input=add(label,"input");
    Object.assign(input,{type:"number",name:key,value,min,max,step,required:true});
    input.style.cssText="width:7em;min-height:36px;border:1px solid var(--borde);border-radius:6px;padding:5px;color:var(--tinta);background:var(--fondo);font-size:16px";
    fields[key]=input;
  }
  field(form,"anio","Año objetivo",2030,2026,2060,1);
  if(zone)field(form,"viviendas","Viviendas",1000,0,1000000,1);
  else areas.forEach((v,i)=>field(form,["canaveral","cerros","ahijones","berrocales","valdecarros"][i],v.nombre,i===3?10000:0,0,1000000,1));
  if(!zone||String(zone).startsWith("79")){
    const label=add(form,"label","Perfil observado · marzo de 2025 ");
    const day=fields.dia_perfil=add(label,"select");
    ["Martes 18","Miércoles 19","Jueves 20","Viernes 21","Sábado 22","Domingo 23","Lunes 24"].forEach((n,i)=>day.add(new Option(n,18+i)));
    day.style.cssText="min-height:36px;font-size:16px";
  }
  field(form,"coche","Coche (%)",46);
  field(form,"tp","Transporte público (%)",30);
  const assumptions=add(form,"details");
  add(assumptions,"summary","Hipótesis de viaje, capacidad y plazas libres");
  field(assumptions,"hogar","Personas por vivienda",reference?.hogares2025?.media||2.7,.1,10);
  field(assumptions,"traslados","Residentes procedentes de la región (%)",0);
  field(assumptions,"servicios","Expediciones de bus previstas adicionales/h",0,0,1000,1);
  field(assumptions,"tasa","Viajes por persona y día",2.7,0,10);
  field(assumptions,"ocupacion","Personas por coche",1.25,1,8);
  if(!zone){
    field(assumptions,"crecimiento","Tráfico de fondo anual desde 2024 (%)",0,-5,5);
    field(assumptions,"punta","IMD en hora punta (%)",7,1,20);
    field(assumptions,"capacidad","Vehículos por hora y carril",1800,500,3000,1);
  }
  field(assumptions,"bus","Bus dentro del transporte público (%)",50);
  field(assumptions,"plazas","Plazas útiles por autobús",65,1,250,1);
  field(assumptions,"libres","Plazas libres de bus aprovechables en la hora",0,0,100000,1);
  field(assumptions,"pr","Usuarios del transporte público que aparcan (%)",10);
  field(assumptions,"aparcamiento","Plazas P+R disponibles a las 08 h",0,0,100000,1);
  add(assumptions,"p","Cero plazas libres es una hipótesis conservadora. La disponibilidad real es desconocida. El año solo afecta al crecimiento del tráfico de fondo.");
  const bar=add(form,"footer");
  const button=(text,action)=>{
    const b=add(bar,"button",text);b.type="button";b.onclick=action;return b;
  };
  const run=button("Calcular",()=>form.requestSubmit());
  run.style.cssText="background:#ff8b38;color:#112039;font-weight:700";
  const pin=button("Fijar comparación",()=>{
    baseline=active;status.textContent="Referencia fijada. Cambia las hipótesis y vuelve a calcular.";
    refresh();
  });
  const csv=button("CSV",()=>{
    const rows=[["escenario","grupo","elemento","indicador","valor"]];
    for(const [name,v] of [["Referencia",baseline],["Actual",active]])if(v){
      for(const key of ["parametros","totales","empleo","mape_persistencia_pct"])for(const [k,n] of Object.entries(v[key]||{}))rows.push([name,key,zone||"sureste",k,n]);
      for(const key of ["ambitos","destinos","secciones"])for(const item of v[key])
        for(const [k,n] of Object.entries(item))rows.push([name,key,item.id||item.codigo||item.nombre,k,n]);
      for(const h of v.perfil_horario||[])for(const k of ["pares","viajes","sin_emt"])rows.push([name,"perfil",h.zona+" · "+h.dia+"/03/2025 · "+h.hora+" h",k,h[k]]);
      if(v.nota_perfil)rows.push([name,"notas","","perfil",v.nota_perfil]);
      rows.push([name,"notas","","método",v.aviso],[name,"notas","","origen",v.origen],[name,"destinos","","sin_destino_h",v.sin_destino_h]);
    }
    descargar("escenario-"+(zone||"sureste")+"-"+active.parametros.anio+".csv","\ufeff"+rows.map(r=>r.map(x=>'"'+String(x??"").replaceAll('"','""')+'"').join(";")).join("\r\n"),"text/csv");
  });
  csv.disabled=pin.disabled=true;
  const status=add(form,"p");status.setAttribute("role","status");
  const out=add(panel,"div");
  function refresh(){
    if(zone){out.replaceChildren();if(active)report(out);}
    else if(!panel.hidden)onResult();
  }
  form.oninput=()=>{
    version++;run.disabled=false;dirty=true;csv.disabled=pin.disabled=true;
    status.textContent="Cambios pendientes. Pulsa Calcular para actualizar.";
    active=null;refresh();
  };
  async function calculate(){
    const token=++version;
    const args=Object.fromEntries(Object.entries(fields).map(([k,i])=>[k,i.tagName==="SELECT"?Number(i.value):i.valueAsNumber]));
    if(zone)args.zona=zone;
    run.disabled=true;status.textContent="Calculando…";
    try{
      const url=location.hostname.endsWith(".github.io")?"https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp":"/mcp";
      const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
        jsonrpc:"2.0",id:token,method:"tools/call",params:{name:"es.movilidad.simular",arguments:args}
      })});
      if(!r.ok)throw Error(r.status===429?"Espera un minuto y vuelve a calcular.":"Servicio temporalmente no disponible.");
      const response=await r.json();
      if(token!==version||!panel.contains(form))return;
      const result=response.result;
      if(result?.isError||!result?.structuredData)throw Error(result?.content?.[0]?.text||"No se pudo calcular.");
      active=result.structuredData;dirty=false;
      pin.disabled=csv.disabled=false;
      status.textContent=active.parametros.anio+" · "+fmt(active.totales.viajes_dia)+" viajes/día"+(baseline?" · comparación activa":"");
      refresh();
    }catch(e){if(token===version)status.textContent=e.message;}
    finally{if(token===version)run.disabled=false;}
  }
  form.onsubmit=e=>{e.preventDefault();calculate();};
  function report(root,index,select){
    const t=active.totales;
    const row=(parent,name,n,b)=>{
      if(n==null)return;
      const r=add(parent,"div");r.className="pair";add(r,"span",name);
      const delta=b==null?"":" ("+(n>b?"+":"")+fmt(n-b)+")";
      add(r,"strong",fmt(n)+delta);
    };
    add(root,"h3","Demanda adicional · "+active.parametros.anio);
    if(baseline)add(root,"p","Entre paréntesis, variación respecto a la referencia de "+fmt(baseline.totales.viviendas)+" viviendas.");
    for(const [k,n] of Object.entries({habitantes:"Habitantes",habitantes_netos_region:"Nuevos residentes netos en la región",oferta_bus_h:"Plazas de bus disponibles con refuerzo/h",saldo_bus_h:"Saldo de plazas/h (negativo indica déficit)",viajes_dia:"Viajes diarios",externos_h:"Viajes externos 08–09 h",coches_h:"Vehículos/h",tp_h:"Viajeros de transporte público/h",otros_h:"Otros modos · viajes/h",viajeros_bus_h:"Viajeros de bus/h",expediciones_extra_h:"Salidas de bus adicionales equivalentes/h",plazas_pr:"Demanda P+R en la hora",deficit_pr:"Plazas P+R adicionales"}))row(root,n,t[k],baseline?.totales[k]);
    add(root,"small","Los traslados internos reducen el crecimiento regional. Los viajes locales son brutos porque se desconocen los recorridos que dejan de hacerse.");
    const series=active.perfil_horario||[];
    for(const id of new Set(series.map(h=>h.zona))){
      const hours=series.filter(h=>h.zona===id);
      const box=add(root,"details");
      const title=({"7918":"Villa de Vallecas","7919":"Vicálvaro"})[id]||"Distrito "+id;
      add(box,"summary",title+" · 24 horas · "+hours[0].dia+"/03/2025");
      add(box,"p",active.nota_perfil);
      const peak=hours.filter(h=>h.pares===20).sort((a,b)=>b.sin_emt-a.sin_emt)[0];
      if(peak?.sin_emt>0)add(box,"strong","Máximo sin EMT directa entre horas con 20 destinos observados · "+peak.hora+" h · "+fmt(peak.sin_emt)+" viajes");
      const table=add(box,"table");table.style.cssText="width:100%;text-align:right;font-size:13px;font-variant-numeric:tabular-nums";
      const head=add(table,"tr");
      for(const label of ["Hora","Pares","Viajes","Sin EMT","%"])add(head,"th",label);
      for(const h of hours){
        const tr=add(table,"tr");
        for(const v of [h.hora+" h",h.pares+"/20",fmt(h.viajes),fmt(h.sin_emt),h.viajes?fmt(100*h.sin_emt/h.viajes):"—"])add(tr,"td",v);
      }
    }
    const e=active.empleo;
    if(e?.municipio){
      const box=add(root,"details");
      add(box,"summary","Afiliaciones · municipio de "+e.municipio);
      add(box,"p",e.nota);
      for(let y=2025;y>=2021;y--)row(box,y+" · centro / residencia",fmt(e["centro_"+y])+" / "+fmt(e["residencia_"+(y+1)]));
      add(box,"small",e.fuente+" · ");
      for(const k of ["centro","residencia"]){
        const a=add(box,"a",k+" ");
        a.href=e[k+"_url"];a.target="_blank";a.rel="noopener";
      }
    }
    add(root,"small",active.origen+" "+active.aviso);
    if(!zone){
      const road=active.secciones[index];
      add(root,"h3","Presión en el tramo seleccionado");
      row(root,"IMD de fondo · veh/día",road.imd_fondo);
      row(root,"Incremento · veh/h",road.extra_h,baseline?.secciones[index].extra_h);
      row(root,"Demanda/capacidad sin viviendas",road.base);
      row(root,"Demanda/capacidad con viviendas",road.indice,baseline?.secciones[index].indice);
      row(root,"Exceso en el sentido crítico · veh/h",road.exceso_h);
      add(root,"p","Carriles OSM "+road.carriles.join("+")+" · catálogo "+(road.catalogo?.join("+")||"sin contraste"));
      if(road.contrastar){
        add(root,"strong","Según carriles y sentido del catálogo u OSM · "+fmt(road.indice_min)+" – "+fmt(road.indice_max));
        add(root,"p",road.cambia_diagnostico?"La conclusión cambia según la geometría. Verifica la sección antes de decidir.":"Verifica la sección. Las fuentes discrepan.");
      }
      const history=add(root,"details");
      add(history,"summary","Error histórico de referencia · 10 secciones");
      add(history,"p","Error porcentual absoluto medio al repetir la IMD del año anterior. Incluye la pandemia. No cuantifica el error del escenario futuro.");
      for(const [year,value] of Object.entries(active.mape_persistencia_pct||{}))row(history,year+" (%)",value);
      row(root,"Error al proyectar 2023 a 2024 (%)",road.error_2024_pct);
      add(root,"small","Contraste de la tasa de fondo con la IMD observada de 2024. No valida el reparto de los nuevos viajes.");
      add(root,"h3","Tramos por presión estimada");
      active.secciones.map((r,i)=>({r,i})).sort((a,b)=>b.r.indice-a.r.indice).forEach(({r,i})=>{
        const b=add(root,"button",r.via+" · PK "+r.pk+(r.cambia_diagnostico?" · incierto ":r.contrastar?" · revisar ":!r.catalogo?" · sin contraste ":"   ")+fmt(r.base)+" → "+fmt(r.indice));
        b.type="button";b.style.cssText="width:100%;margin:3px 0;text-align:left;border-left:5px solid "+(r.cambia_diagnostico?"#7347a8":r.indice>=1?"#d64150":r.indice>=.85?"#ec8a29":"#00867c");
        b.onclick=()=>select(i);
      });
    }
    const dest=add(root,"details");add(dest,"summary","Destinos · viajes entre las 08 y las 09 h");
    for(const x of active.destinos)row(dest,x.nombre,x.viajes_h);
    row(dest,"Sin destino publicado",active.sin_destino_h);
    add(root,"small","Powered by CRTM · datos explotados. Red © OpenStreetMap. Las plazas P+R se estiman dentro del transporte público. El acceso al aparcamiento no se añade a la carretera.");
  }
  let started=false;
  return {result:()=>active,report,visible:v=>{
    panel.hidden=!v;
    if(v&&!started&&!dirty){started=true;calculate();}
  }};
};
