// La misma consulta calcula el mapa y el escenario para el visor y los agentes.
window.eleccionMadrid=({districts,zones,el,metric})=>{
  const make=(parent,tag,text)=>{
    const node=document.createElement(tag);node.textContent=text;parent.append(node);return node;
  };
  const top=document.createElement("div"),card=document.createElement("div");
  top.id="mov-choice";card.id="mov-choice-result";
  el("map").before(top);el("odResult").before(card);
  top.hidden=card.hidden=true;
  const select=(parent,title,items)=>{
    const s=make(make(parent,"label",title),"select","");
    for(const [k,v] of items)s.add(new Option(v,k));
    return s;
  };
  const layer=select(top,"Indicador por distrito de origen",[
    ["con","Uso de TP con vehículo disponible"],["sin","Uso de TP sin vehículo disponible"],["cambio","Coche autónomo · tráfico simulado"]]);
  const zone=select(top,"Distrito",[["total","Madrid · todos"],...districts.map(k=>[k,zones[k].p.nombre])]);
  const intro=make(top,"p","");
  const panel=make(top,"div","");
  panel.className="lab-grid";
  const inputs={};
  for(const [k,label,options,initial] of [
    ["aparcamiento","Del grupo que evita aparcar al autónomo (%)",[0,10,20,30,50,75,100],20],
    ["sustitucion","Conductores que cambian (%)",[0,10,25,50,75,100],25],
    ["ocupacion","Personas por vehículo ocupado",[1,1.2,1.5,2,2.5,3,4],1.5],
    ["vacio","Viajes vacíos por 100 ocupados",[0,10,20,30,50,75,100],20]
  ]){
    const input=select(panel,label,options.map(v=>[v,v.toLocaleString("es-ES")]));
    input.value=initial;inputs[k]=input;
  }
  const caption=make(top,"p","");
  caption.setAttribute("aria-live","polite");
  const fmt=x=>x.toLocaleString("es-ES",{maximumFractionDigits:2});
  const signed=x=>(x>0?"+":"")+fmt(x);
  let job=0,controller;
  function paint(r,simulation){
    const key=el("key");key.replaceChildren();
    const scale=simulation?[-30,-5,5,30]:[25,35,45,65];
    const colors=simulation?["#245aa4","#65b7df","#a3acb0","#eb9941","#b64124"]:["#e2eff8","#9dcced","#509cd0","#2467ab","#123467"];
    const unit=simulation?"":" %";
    const labels=simulation?["< −30","−30 a < −5","−5 a < 5","5 a < 30","≥ 30"]:["< 25 %","25 a < 35 %","35 a < 45 %","45 a < 65 %","≥ 65 %"];
    for(const [i,t] of labels.entries()){
      const s=make(key,"span","");make(s,"i","").style.background=colors[i];s.append(t);
    }
    make(key,"span","Gris · fuera del estudio o sin dato");
    for(const [id,d] of Object.entries(zones)){
      const n=r.mapa[id]?.[layer.value],active=id===zone.value;
      d.layer.setStyle({color:active?"#ffae00":"#263845",weight:active?4:.8,fillOpacity:n==null ? .12 : .94,fillColor:n==null?"#999":colors[scale.filter(v=>n>=v).length]});
      d.layer.unbindTooltip();
      if(n!=null){
        const label=document.createElement("span");
        label.textContent=d.p.nombre+" · "+(simulation?signed(n)+" por mil":fmt(n)+unit);
        d.layer.bindTooltip(label,{sticky:true});
      }
    }
    if(zone.value!=="total")zones[zone.value].layer.bringToFront();
  }
  function describe(r,simulation){
    const d=r.datos,e=d.escenario;
    const values=Object.entries(r.mapa).filter(([,v])=>v[layer.value]!=null).sort((a,b)=>a[1][layer.value]-b[1][layer.value]);
    const extreme=([id,row])=>zones[id].p.nombre+" ("+(simulation?signed(row.cambio):fmt(row[layer.value])+" %")+")";
    const p=t=>make(card,"p",t);
    const heading=t=>make(card,"h3",t);
    const row=(k,v)=>{
      const x=make(card,"div","");x.className="pair";make(x,"span",k);make(x,"strong",v);
    };
    caption.textContent=simulation?d.nombre+" · "+(e?signed(e.cambio)+" movimientos de vehículo por cada 1.000 viajes con vehículo disponible.":"Sin muestra suficiente."):
      d.nombre+" · "+fmt(d[layer.value].tp)+" % en transporte público (TP) "+(layer.value==="con"?"con":"sin")+" vehículo disponible.";
    card.replaceChildren();
    heading(d.nombre+" · "+(simulation?"escenario autónomo":"elección de transporte"));
    if(simulation&&e){
      p("Por cada 1.000 viajes con vehículo particular disponible, "+fmt(e.grupo)+" corresponden a usuarios de TP que citan el aparcamiento. Simulamos que una parte pasa al autónomo.");
      row("Desde el transporte público",fmt(e.desde_tp));
      row("Conductores que dejan su coche",fmt(e.desde_coche));
      row("Recorridos ocupados",fmt(e.ocupados));
      row("Recorridos vacíos",fmt(e.vacios));
      row("Cambio neto por mil",signed(e.cambio));
      p(e.equilibrio!=null?"Para evitar más recorridos se necesitarían al menos "+fmt(Math.ceil(100*e.equilibrio)/100)+" personas por autónomo ocupado en promedio.":e.desde_tp?"Sin sustituir coches, los desplazamientos captados del TP añaden recorridos.":"Sin cambios de modo en este escenario.");
      p("Cuenta movimientos, sin estimar distancias o congestión. Supone que cada conductor que cambia elimina un viaje de coche. No incluye viajes inducidos ni cambios de oferta. Error predictivo sin medir.");
    }
    p("El mapa va de "+extreme(values[0])+" a "+extreme(values.at(-1))+". Toca un distrito para ver los motivos.");
    if(!simulation&&zone.value!=="total"){
      const delta=d[layer.value].tp-r.referencia[layer.value];
      p("En los viajes que salen de "+d.nombre+", la cuota de TP está "+fmt(Math.abs(delta))+" puntos "+(delta>=0?"por encima":"por debajo")+" de la media de Madrid para el mismo grupo. El destino y la oferta pueden diferir.");
    }
    heading("¿Cómo cambia el uso del TP?");
    for(const [k,t] of [["con","Con vehículo"],["sin","Sin vehículo"]]){
      const group=d[k];row(t,fmt(group.tp)+" %");
      const bar=make(card,"progress","");bar.max=100;bar.value=group.tp;bar.setAttribute("aria-label",t);
      make(card,"small",fmt(group.n)+" viajes encuestados"+(group.margen==null?"":" · margen aprox. ±"+fmt(group.margen)+" puntos"));
    }
    p("Diferencia entre grupos · "+signed(d.sin.tp-d.con.tp)+" puntos al comparar sin vehículo frente a con vehículo. La encuesta no sigue a las personas después de comprar un coche.");
    row("Conducen teniendo vehículo disponible",fmt(d.con.conductor)+" %");
    if(d.trabajo&&d.resto)p("Con vehículo disponible, el "+fmt(d.trabajo.tp)+" % de los viajes por trabajo o gestión laboral se hace en TP, frente al "+fmt(d.resto.tp)+" % para otros motivos.");
    for(const [k,title] of [["evita_coche","Por qué eligieron TP en vez de conducir"],["evita_tp","Por qué los conductores descartaron el TP"]]){
      const group=d[k];
      heading(title);
      make(card,"small","Con vehículo disponible · "+fmt(group.n)+" respuestas · principales motivos");
      for(const [name,value] of group.motivos)row(name,fmt(value)+" %");
    }
    if(!simulation&&d.evita_coche.aparcamiento!=null){
      p("Si el vehículo se fuera solo después de dejarte, ¿seguirías eligiendo el transporte público? El "+fmt(d.evita_coche.aparcamiento)+" % de las respuestas de usuarios de TP con vehículo cita la dificultad de aparcar.");
      const simulate=make(card,"button","Probar el coche autónomo");
      simulate.type="button";
      simulate.onclick=()=>{layer.value="cambio";render();top.scrollIntoView({block:"start"});};
    }
    const a=r.diario_madrid;
    heading("Combinar modos en un día · todo Madrid");
    p("De "+fmt(a.conductores)+" personas encuestadas que condujeron, "+fmt(a.ambos)+" también usaron TP en otro viaje ese día ("+fmt(100*a.ambos/a.conductores)+" %). Ambos viajes entre distritos y con vehículo disponible. Recuento de la muestra sin ponderar.");
    const method=make(card,"details","");
    make(method,"summary","Fuentes, muestra y error");
    make(method,"p","CRTM · EDM 2018. Día laborable, viajes entre distintos distritos de Madrid capital, agrupados por origen. Vehículo particular disponible para ese viaje, sin información sobre su propiedad. Los porcentajes de viajes usan el peso de expansión de la encuesta. TP agrupa los modos principales 1 a 6.");
    make(method,"p","Margen orientativo del 95 % agrupando por hogar, sin reproducir el diseño muestral completo. No cubre cambios desde 2018 ni sesgos de respuesta. Motivos sobre respuestas válidas, sin publicar categorías con menos de diez casos.");
    make(method,"a","Metodología y fuentes ↗").href="https://github.com/Ntizar/OpenInfraES/tree/main/scripts/espacial";
  }
  async function render(){
    const id=++job,simulation=layer.value==="cambio";
    controller?.abort();controller=new AbortController();
    panel.hidden=!simulation;
    intro.textContent=simulation?"Azul indica menos movimientos y naranja más. Compara los supuestos por 1.000 viajes con vehículo disponible.":"Viajes laborables entre distritos · EDM 2018. Cuanto más oscuro, mayor uso del transporte público.";
    caption.textContent="Calculando…";card.replaceChildren();
    const args={zona:zone.value};
    for(const [k,v] of Object.entries(inputs))args[k]=+v.value;
    try{
      const response=await fetch("mcp",{method:"POST",signal:controller.signal,headers:{"Content-Type":"application/json"},body:JSON.stringify({id,jsonrpc:"2.0",method:"tools/call",params:{name:"es.movilidad.eleccion",arguments:args}})});
      const {result}=await response.json();
      if(id!==job||metric.value!=="eleccion")return;
      const r=result.structuredContent||result.structuredData;
      paint(r,simulation);describe(r,simulation);
    }catch(e){if(id===job)caption.textContent="No se pudo cargar el indicador. Cambia la selección para reintentar.";}
  }
  top.onchange=render;
  return {render,toggle(active){top.hidden=card.hidden=!active;if(!active){++job;controller?.abort();}},pick(id){if(districts.includes(id)){zone.value=id;render();}}};
};
