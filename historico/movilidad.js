// Estudio independiente por territorio. Los períodos y unidades pertenecen a cada indicador.
(() => {
  const madrid = { nombre:"Comunidad de Madrid", datos:"historico/movilidad-madrid.json?v=4",
    limites:"datos/crtm-esm24.geojson", campo:"zt84", capa:"crtm-esm24", inicio:"28074" };
  const dialog = document.createElement("dialog");
  dialog.id="estudio-movilidad";
  dialog.setAttribute("aria-labelledby","mov-title");
  dialog.innerHTML = `

<header><div><h2 id="mov-title">Estudios de movilidad</h2><small id="mov-area"></small></div><button id="mov-close" aria-label="Cerrar estudio" autofocus>×</button></header>
<nav id="mov-estudios" aria-label="Herramientas de movilidad"><a href="historico/comparador.html" target="_blank" rel="noopener"><b>Comparar escenarios · Madrid ↗</b></a><a href="historico/evaluacion/observatorio.html" target="_blank" rel="noopener"><b>Observatorio de eficiencia del transporte público ↗</b></a><a href="historico/atlas-ferroviario.html" target="_blank" rel="noopener"><b>Atlas ferroviario · todos los escenarios ↗</b></a><a href="historico/acceso-ferroviario.html" target="_blank" rel="noopener"><b>Mapa peninsular · abrir o cerrar una parada ↗</b></a><a href="historico/puerta-a-puerta.html" target="_blank" rel="noopener"><b>Puerta a puerta · alta velocidad y coche autónomo ↗</b></a></nav><details id="mov-autonomia" style="padding:14px 18px;border-bottom:1px solid var(--borde)">
<summary style="cursor:pointer;font-weight:700">Movilidad autónoma · comparar flota y costes</summary>
<p>El Cañaveral – Vicálvaro · supuesto editable de lanzadera regular. Adapta distancia y demanda a otra zona. Sin datos en vivo. Costes y demanda hipotéticos, sin error medido.</p>
<form style="display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px"></form>
<output style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:8px;margin:12px 0"></output>
<button type="button">Exportar escenario CSV</button>
<p>Coste por viaje con inversión anualizada al 4 %. Servicio regular de ida y vuelta, 330 días. Mitad de viajes en 4 h punta (75 % en sentido dominante), resto en 12 h valle equilibradas. Carga máxima 85 %, reserva 15 %, regulación 6 min/ciclo. Espera ideal sin colas. El ferrocarril se imputa íntegramente al corredor.</p>
<details><summary>Hipótesis económicas y técnicas</summary><p>Los tres modelos pequeños y el configurable se evalúan por separado en línea fija con supervisión compartida. Precios y costes por km hipotéticos editables. En orden autónomo / bus / Metro / Cercanías. Plazas editables / 65 / 600 / 800. Tren a 32 / 40 km/h. Unidades en miles de euros editable / 615 / 8500 / 11000, vida 8 / 12 / 30 / 30 años. Infraestructura en M€ 0,6 / 0,4 / 100 por km / editable por km, vida 20 años en carretera y 50 en ferrocarril. OPEX €/km editable / 1,05 / 13 / 16 más €/h 42 dividido entre ratio / 38 / 65 / 75 y fijos anuales en miles de euros 90 / 45 / 1500 / 1800. Valores de escenario, sin tarifas, congestión ni rutas a demanda.</p></details>
</details>
<div id="mov-msg" role="status">Cargando zonas y series…</div>
<div id="mov-grid" hidden>
<section>
<label>Indicador del mapa<select id="mov-metric">
<option>Transporte público · 2018 (%)</option><option>Viajes internos · 2018 (%)</option>
<option>Saldo de viajes · 2024</option><option>Cambio de población · 2018–24 (%)</option>
<option value="od">Telefonía · comparar días y horas</option><option value="sureste">Sureste · capacidad y evolución</option><option value="vias">Tráfico por vía · IMD y aforos</option><option value="eleccion">Vehículo disponible y coche autónomo</option></select></label>
<div id="mov-od" hidden></div><div id="mov-se" hidden>
<div id="mov-simulador"></div>
<label>Periodo o escenario<select id="mov-stage"><option value="0">IMD 2018</option><option value="1">IMD 2019</option><option value="2">IMD 2020</option><option value="3">IMD 2021</option><option value="4">IMD 2022</option><option value="5">IMD 2023</option><option value="6">IMD 2024</option><option value="7">Ocupación del saldo · 0 %</option><option value="8">Ocupación del saldo · 25 %</option><option value="9">Ocupación del saldo · 50 %</option><option value="10">Ocupación del saldo · 75 %</option><option value="11">Ocupación del saldo · 100 %</option><option value="12">Escenario personalizado</option></select></label>
<label>Sección<select id="mov-segment"></select></label>
<label><input type="checkbox" id="mov-paths"> Muestra de rutas simuladas</label><br>
<small id="mov-scale"></small><br><small>© OpenStreetMap · ODbL</small>
</div>
<div id="mov-roadControls" hidden>
<label>Red<select id="mov-network"><option value="estatal">Estatal · estaciones</option><option value="tramos">Madrid · tramos autonómicos</option><option value="puntos">Madrid · estaciones autonómicas</option><option value="urbana">Madrid capital · calles por sentido</option></select></label>
<label>Año<select id="mov-year"></select></label>
<label>Carretera o calle<select id="mov-road"></select></label>
<label>Tramo o punto de aforo<select id="mov-point"></select></label>
<small>© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> · En naranja, sección seleccionada</small>
</div>
<div id="mov-map" aria-label="Selecciona una zona del mapa"></div>
<div id="mov-key"></div>
<footer><button id="mov-open">Ver zona en el visor</button><button id="mov-reset">Restablecer vista</button></footer>
</section>
<section>
<div id="mov-odResult" hidden></div><div id="mov-report" hidden><button id="mov-seCSV">Exportar escenarios</button><div id="mov-findings"></div></div><div id="mov-zones"><label>Zona de estudio<select id="mov-zone"></select></label>
<details id="mov-tablas"></details>
<details id="mov-crtm"><summary>CRTM · demanda regional, Aparca+T y servicios</summary>
<p><a href="https://www.crtm.es/" target="_blank" rel="noopener">Powered by CRTM</a> · datos explotados · <a href="https://www.crtm.es/licencia-de-uso/" target="_blank" rel="noopener">Licencia</a></p>
<div id="mov-observatorio"></div></details>
<div id="mov-data" aria-live="polite"></div>
<footer><button id="mov-csv">Descargar CSV de la zona</button></footer>
<details><summary>Fuentes y método</summary>
<p>Powered by CRTM · datos explotados. <a href="https://datos.comunidad.madrid/dataset/resultados-edm2018" target="_blank" rel="noopener">EDM 2018</a>. Viajes en día laborable por origen ponderados con ELE_G_POND_ESC2. Transporte público regional por modo principal (códigos 1 a 6). Se muestran destinos externos a la zona dentro de la región con al menos diez registros. Las estimaciones tienen incertidumbre muestral.</p>
<p><a href="https://crtm.es/media/b3djxhie/memoria-de-los-resultados-esm24.pdf" target="_blank" rel="noopener">ESM 2024 · tabla 29</a>. La generación se asocia al domicilio en viajes basados en casa. No equivale al origen físico de 2018. Saldo = atraídos menos generados.</p>
<p><a href="https://www.ine.es/jaxiT3/Tabla.htm?t=2881" target="_blank" rel="noopener">INE · población municipal</a> en municipios. <a href="https://datos.madrid.es/dataset/300557-0-poblacion-distrito-barrio" target="_blank" rel="noopener">Ayuntamiento de Madrid · padrón a 1 de enero</a> (CC BY 4.0), suma de barrios por distrito.</p></details></div>
<div id="mov-roadInfo" hidden><button id="mov-export">CSV de la vía</button><div id="mov-detail" aria-live="polite"></div></div>
</section></div>`;
  document.body.append(dialog);
function compararFlotas(viajes,km,intervalo,precio,ratio,plazas,velocidad,obraTren,coste=.55,p2=80,k2=.25,p4=110,k4=.32,p6=150,k6=.4){
  // Euros constantes. Ciclo completo con regulación. Dos franjas de demanda.
  const anual=(capital,n)=>capital*.04/(1-1.04**(-n));
  return [
    ...[[2,p2,k2],[4,p4,k4],[6,p6,k6],[plazas,precio,coste]].map(([n,valor,kmCoste],i)=>
      ["Autónomo "+n+" plazas"+(i===3?" · configurable":""),n,valor*1000,8,kmCoste,42/ratio,velocidad,0.6,90000]),
    ["Bus eléctrico",65,615000,12,1.05,38,velocidad,0.4,45000],
    ["Metro",600,8500000,30,13,65,32,100*km,1500000],
    ["Cercanías",800,11000000,30,16,75,40,obraTren*km,1800000]
  ].map(([modo,cap,p,vida,variable,hora,v,infra,fijo])=>{
    const ciclo=120*km/v+6;
    const franjas=[[4,.5,.75],[12,.5,.5]].map(([h,parte,sentido])=>{
      const demanda=viajes*parte*sentido/h;
      const flota=Math.ceil(Math.max(ciclo/intervalo,demanda*ciclo/(60*cap*.85)));
      const paso=ciclo/flota;
      return {flota,paso,horas:h*flota,kmDia:120*km*h/paso,plazasHora:cap*60/paso};
    });
    const [punta,valle]=franjas, compra=Math.ceil(punta.flota*1.15);
    const kmAnuales=(punta.kmDia+valle.kmDia)*330;
    const horas=(punta.horas+valle.horas)*330;
    const capex=compra*p+infra*1e6;
    const opex=kmAnuales*variable+horas*hora+fijo;
    const coste=opex+anual(compra*p,vida)+anual(infra*1e6,vida===30?50:20);
    return {modo,punta:punta.flota,valle:valle.flota,compra,paso:punta.paso,
      espera:(punta.paso+valle.paso)/4,kmAnuales,horas,capex,opex,coste,porViaje:coste/(330*viajes)};
  });
}
  const panel=dialog.querySelector("#mov-autonomia");
  const campos=["Viajes/día","Km por sentido","Intervalo máximo (min)","Configurable (miles €)","Vehículos por supervisor","Plazas configurables","Velocidad vial (km/h)","Obra Cercanías (M€/km)","Configurable €/km","2 plazas (miles €)","2 plazas €/km","4 plazas (miles €)","4 plazas €/km","6 plazas (miles €)","6 plazas €/km"];
  const limites=[[1,50000],[.5,50],[2,60],[50,1500],[1,30],[2,50],[5,80],[0,300],[0,20],[1,1500],[0,20],[1,1500],[0,20],[1,1500],[0,20]];
  panel.querySelector("form").innerHTML=campos.map((x,i)=>'<label>'+x+'<input style="width:100%;box-sizing:border-box;padding:6px;font-size:16px" type="number" required min="'+limites[i][0]+'" max="'+limites[i][1]+'" step="'+(i===1 ? .1 : i>=8 && i%2===0 ? .01 : 1)+'" value="'+[2400,5,10,250,5,12,20,35,.55,80,.25,110,.32,150,.4][i]+'"></label>').join("");
  const entradas=Array.from(panel.querySelectorAll("input"));
  let filas;
  function calcularFlota(){
    const salida=panel.querySelector("output");
    panel.querySelector("button").disabled=!panel.querySelector("form").checkValidity();
    if(panel.querySelector("button").disabled){salida.textContent="Revisa los valores fuera de rango.";return;}
    filas=compararFlotas(...entradas.map(x=>+x.value));
    const fmt=n=>n.toLocaleString("es-ES",{maximumFractionDigits:2});
    salida.innerHTML=filas.map(r=>'<div style="border:1px solid var(--borde);padding:10px;border-radius:10px"><b>'+r.modo+' · '+fmt(r.porViaje)+' €/viaje</b><br>CAPEX '+fmt(r.capex/1e6)+' M€ · OPEX '+fmt(r.opex/1e6)+' M€/año<br>Flota punta / valle / compra '+[r.punta,r.valle,r.compra].join(" / ")+'<br>Espera media '+fmt(r.espera)+' min · '+fmt(Math.round(r.kmAnuales))+' km/año</div>').join("");
  }
  panel.oninput=calcularFlota;
  panel.querySelector("form").onsubmit=e=>e.preventDefault();
  panel.querySelector("button").onclick=()=>{
    const csv=[[...campos,...Object.keys(filas[0])],...filas.map(f=>[...entradas.map(x=>+x.value),...Object.values(f)])].map(row=>row.map(x=>typeof x==="number"?String(+x.toFixed(5)).replace(".",","):x).join(";")).join("\n");
    const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\uFEFF",csv],{type:"text/csv"}));a.download="movilidad-autonoma.csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  calcularFlota();
  const mix=document.createElement("section");
  panel.append(mix);
  mix.innerHTML='<h3>Flota mixta por hora · OR-Tools</h3><p>Escenarios hipotéticos. Se optimiza la flota según los costes y restricciones introducidos. Sin validación externa. El ejemplo rural aproxima la <a href="https://www.crtm.es/datos_lineas/horarios/8911H1.pdf" target="_blank" rel="noopener">línea 911</a> con 26,2 km, 60 viajes diarios, 40 km/h e intervalo máximo de 60 min. Los ejemplos restablecen los precios.</p><button type="button">La Hiruela – Buitrago</button> <button type="button">El Cañaveral</button> <button type="button">Optimizar valores actuales</button><p>De 06 a 22 h. El 75 % viaja en el sentido dominante en las cuatro horas punta y el 50 % en el resto. A diferencia del cálculo por franjas, aquí varía el reparto cada hora. Capacidad media sin colas, tiempos de recarga ni traslados entre turnos. Reserva del 15 % por tamaño.</p><div aria-live="polite" style="overflow:auto"></div>';
  const [rural,urbano,calcular]=mix.querySelectorAll("button"), resultado=mix.querySelector("div");
  let version=0;
  panel.addEventListener("input",()=>{version++;resultado.textContent=""});
  async function resolverMix(){
    if(!panel.querySelector("form").reportValidity())return;
    const id=++version;
    resultado.textContent="Calculando…";
    try{
      const res=await fetch("/api/flota-mixta",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(entradas.map(x=>+x.value))});
      const r=await res.json();
      if(id!==version)return;
      if(!res.ok){resultado.textContent=r.error;return;}
      const num=x=>x.toLocaleString("es-ES",{maximumFractionDigits:2});
      const nombres=r.plazas.map((x,i)=>x+" pl."+(i===3?" config.":""));
      const tabla=(cab,rows)=>'<table style="width:100%;white-space:nowrap;text-align:right"><thead><tr>'+cab.map(x=>'<th>'+x+'</th>').join("")+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join("")+'</tr>').join("")+'</tbody></table>';
      resultado.innerHTML='<b>'+(r.optimo?"Mínimo del modelo":"Solución provisional")+' · '+num(r.viaje)+' €/viaje</b><p>Compra por tamaño, con reserva · '+nombres.map((x,i)=>x+" × "+r.compra[i]).join(" · ")+'</p>'+
        tabla(["Flota","€/viaje","CAPEX M€","OPEX M€/año","km/año"],[r,...r.solos,r.autobus].map((x,i)=>[["Mixta",...nombres,"Bus"][i],num(x.viaje),num(x.capex/1e6),num(x.opex/1e6),num(Math.round(x.km))]))+
        '<h4>Vehículos activos</h4>'+tabla(["Hora","Viajes %",...nombres],r.horas.map((row,i)=>[(6+i)+" h",r.perfil[i],...row]));
    }catch{if(id===version)resultado.textContent="Servicio de optimización no disponible.";}
  }
  function ejemploMix(valores){
    entradas.forEach((x,i)=>{x.value=valores[i]??x.defaultValue});
    calcularFlota();resolverMix();
  }
  rural.onclick=()=>ejemploMix({0:60,1:26.2,2:60,6:40});
  urbano.onclick=()=>ejemploMix({});
  calcular.onclick=resolverMix;
  {
  const zonasRurales={"Buitrago":[[28027,"Buitrago del Lozoya",2034,-3.62677,40.98874],[28001,"Acebeda, La",70,-3.6347,41.09341],[28024,"Braojos",233,-3.6597,41.06002],[28064,"Gascones",252,-3.67352,41.03539],[28070,"Horcajo de la Sierra-Aoslos",219,-3.58121,41.07974],[28078,"Madarcos",69,-3.57217,41.04193],[28114,"Piñuécar-Gandullas",183,-3.5992,41.02986],[28126,"Robregordo",79,-3.60578,41.12331],[28138,"Serna del Monte, La",110,-3.62275,41.03735],[28143,"Somosierra",93,-3.5692,41.142],[28182,"Villavieja del Lozoya",332,-3.70228,41.02846],[28069,"Hiruela, La",88,-3.45502,41.06903],[28088,"Montejo de la Sierra",404,-3.51056,41.09148],[28117,"Prádena del Rincón",146,-3.50988,41.03955],[28071,"Horcajuelo de la Sierra",104,-3.54306,41.09096],[28118,"Puebla de la Sierra",98,-3.4516,41.00465]],"Lozoya":[[28076,"Lozoya",598,-3.78455,40.96255],[28120,"Rascafría",1704,-3.89573,40.8637],[28003,"Alameda del Valle",267,-3.85019,40.9201],[28112,"Pinilla del Valle",200,-3.83117,40.9374],[28063,"Gargantilla del Lozoya y Pinilla de Buitrago",396,-3.70367,40.9668],[28097,"Navarredonda y San Mamés",163,-3.72871,41.00532],[28062,"Garganta de los Montes",441,-3.68439,40.92886],[28034,"Canencia",475,-3.76095,40.89338]],"Torrelaguna":[[28151,"Torrelaguna",5081,-3.54719,40.82369],[28153,"Torremocha de Jarama",1157,-3.50047,40.83497],[28121,"Redueña",288,-3.5933,40.81592],[28107,"Patones",617,-3.48399,40.88257],[28168,"Vellón, El",2281,-3.56096,40.76941]],"La Cabrera":[[28030,"Cabrera, La",2889,-3.61281,40.86362],[28028,"Bustarviejo",2870,-3.72741,40.8413],[28094,"Navalafuente",1693,-3.6769,40.81682],[28901,"Lozoyuela-Navas-Sieteiglesias",1468,-3.62158,40.91624],[28029,"Cabanillas de la Sierra",961,-3.63408,40.82632],[28158,"Valdemanco",1097,-3.66552,40.86278],[28169,"Venturada",2622,-3.62236,40.79813],[28016,"Atazar, El",110,-3.46545,40.9404],[28039,"Cervera de Buitrago",165,-3.52396,40.91655],[28021,"Berrueco, El",795,-3.55787,40.88204],[28902,"Puentes Viejas",759,-3.56082,40.97853],[28020,"Berzosa del Lozoya",242,-3.52665,40.97395],[28124,"Robledillo de la Jara",118,-3.5208,40.94755]],"Selaya":[[39082,"Selaya",1868,-3.76662,43.20185],[39098,"Villacarriedo",1670,-3.83303,43.22274],[39081,"Saro",480,-3.8023,43.26347],[39100,"Villafufre",1022,-3.88424,43.26365],[39097,"Vega de Pas",776,-3.76499,43.14873],[39071,"San Pedro del Romeral",432,-3.82834,43.11706]],"Liérganes":[[39037,"Liérganes",2365,-3.76342,43.33645],[39045,"Miera",397,-3.71836,43.28562],[39072,"San Roque de Riomiera",333,-3.71803,43.21793],[39048,"Penagos",2253,-3.81421,43.33262]],"Puente Viesgo":[[39056,"Puente Viesgo",2893,-3.97982,43.29467],[39019,"Castañeda",3290,-3.92856,43.31777],[39026,"Corvera de Toranzo",2204,-3.95367,43.21061],[39039,"Luena",600,-3.90118,43.10678],[39078,"Santiurde de Toranzo",1726,-3.91574,43.2294],[39074,"Santa María de Cayón",9538,-3.84916,43.30065]],"Rincón":[[28027,"Buitrago del Lozoya",2034,-3.62677,40.98874],[28069,"Hiruela, La",88,-3.45502,41.06903],[28088,"Montejo de la Sierra",404,-3.51056,41.09148],[28117,"Prádena del Rincón",146,-3.50988,41.03955],[28071,"Horcajuelo de la Sierra",104,-3.54306,41.09096],[28118,"Puebla de la Sierra",98,-3.4516,41.00465]],"Pisueña":[[39082,"Selaya",1868,-3.76662,43.20185],[39098,"Villacarriedo",1670,-3.83303,43.22274],[39081,"Saro",480,-3.8023,43.26347],[39100,"Villafufre",1022,-3.88424,43.26365]]};
  const dr=document.createElement("details");
  dr.id="mov-rural";
  dr.style.cssText="padding:14px 18px;border-bottom:1px solid var(--borde)";
  panel.after(dr);
  dr.innerHTML='<summary style="cursor:pointer;font-weight:700">Transporte rural bajo demanda · Sierra Norte y Valles Pasiegos</summary><p>Demanda introducida por el usuario. Rutas teóricas sin validación de tiempos ni error medido. Elige una cabecera o un piloto. Introduce personas con ida y vuelta por municipio, sin nombres ni direcciones. Los pilotos se solapan con sus zonas.</p><label>Área<select></select></label><label>Personas por mil residentes al día<select><option>4</option><option>5</option><option selected>10</option><option>20</option></select></label><p></p><form style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px"></form><button type="button">Agrupar reservas</button> <button type="button" disabled>Descargar CSV</button><div aria-live="polite"></div><small>Padrón INE 2025. Trayectos orientativos entre centroides × 1,35 a 35 km/h. Capacidad de 8 viajeros. Dos turnos de ida y dos de regreso en orden inverso. Máximo 110 min por vuelta. Sin validación viaria ni acceso puerta a puerta. Inversión a 8 años y 4 %, servicio 300 días y tarifa supuesta de 2 € por etapa. La autonomía es un escenario experimental.</small>';
  const [zona,tasa]=dr.querySelectorAll("select"),[go,desc]=dr.querySelectorAll("button"),form=dr.querySelector("form"),vista=dr.querySelector("div");
  let vR=0, informe="";
  for(const z of Object.keys(zonasRurales))zona.add(new Option((["Rincón","Pisueña"].includes(z)?"Piloto · ":"")+z,z));
  zona.value="Pisueña";
  const compraR=document.createElement("details");
  compraR.style.cssText="margin:14px 0;padding:10px;border:1px solid var(--borde)";
  dr.append(compraR);
  compraR.innerHTML=`<summary>Decisión de compra · bus regular, escolar y a demanda</summary><p>El ahorro depende de qué costes sean evitables. Sin error medido frente a contratos ejecutados.</p>
  <p>Referencias de Cantabria. El <a target="_blank" rel="noopener" href="https://participacion.cantabria.es/documents/10711/1140151/Anteproyecto_Corredor_VallesPasiegos.pdf/7b28df21-6fa3-b5b1-b56e-2c6cee4b6ac0?t=1764751494040">anteproyecto de Valles Pasiegos</a> estima 272.692,96 €/año para Santander–Selaya (1,76 €/km) y 110.470,55 €/año para toda la red a demanda (1,14 €/km), incluido Villafufre–Vega. No son facturas ni ahorros disponibles.</p>
  <p>Escolar · <a target="_blank" rel="noopener" href="https://contratos.gobierto.es/licitaciones/4863628">Calasanz, Villacarriedo, lote 203, curso 2025/26</a>: 34.011,25 € adjudicados. Verificar duración, IVA, plazas, acompañante y condiciones del lote antes de ofertar. No se asignan plazas escolares al público.</p>
  <p>Compara un mismo periodo, fiscalidad, itinerario, horarios, plazas y accesibilidad. Introduce importes del servicio que puede sustituirse, nunca toda una concesión por un tramo. Si se mantiene el contrato, usa cero como gasto evitable.</p>
  <form style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px"></form>
  <p><label><input type="checkbox" style="width:auto"> He verificado equivalencia, permisos y gasto evitable. En escolar, también tiempos individuales, acompañamiento y requisitos del <a href="https://www.boe.es/buscar/act.php?id=BOE-A-2001-8503" target="_blank" rel="noopener">RD 443/2001</a>.</label></p>
  <div aria-live="polite"></div>`;
  const cf=compraR.querySelector("form"), cr=compraR.querySelector("div"), validado=compraR.querySelector("input");
  cf.innerHTML=["Bus regular evitable (€)","Escolar evitable (€)","A demanda evitable (€)","Transición y extras (€)","Oferta nueva completa (€)","Ahorro objetivo (%)"].map((x,i)=>'<label>'+x+'<input style="width:95%;font-size:16px" type="number" min="0" max="'+(i===5?100:100000000)+'" step="0.01" value="'+(i===5?10:0)+'" required></label>').join("");
  function calcularCompra(){
    if(!cf.checkValidity()){cr.textContent="Revisa los importes.";return;}
    const [regular,escolar,tad,extra,oferta,meta]=Array.from(cf.elements,e=>+e.value);
    const base=regular+escolar+tad, techo=base*(1-meta/100)-extra, ahorro=base-extra-oferta;
    const eur=x=>x.toLocaleString("es-ES",{style:"currency",currency:"EUR"});
    cr.textContent=base===0?"Sin gasto evitable acreditado. Valora solo el coste adicional de ampliar la cobertura.":
      (techo<=0?"Sin margen para contratar.":"Oferta máxima para el objetivo: "+eur(Math.floor(techo*100+1e-6)/100)+". ")+
      (oferta>0?" Ahorro neto: "+eur(ahorro)+". "+(!validado.checked?"Comparación pendiente de verificar.":oferta<=techo?"Cumple el objetivo económico.":"No alcanza el objetivo."):" Introduce una oferta.");
  }
  cf.onsubmit=e=>e.preventDefault();
  cf.oninput=()=>{validado.checked=false;calcularCompra();};
  validado.onchange=calcularCompra;
  calcularCompra();
  function resetR(){validado.checked=false;calcularCompra();vR++;desc.disabled=true;vista.textContent="";}
  function cargarR(){
    cf.reset();resetR();
    const [base,...p]=zonasRurales[zona.value];
    dr.querySelectorAll("p")[1].textContent="Destino: "+base[1]+" · "+p.reduce((s,n)=>s+n[2],0)+" residentes de origen. Se excluye la cabecera.";
    form.innerHTML=p.map(x=>'<label>'+x[1]+' · '+x[2]+' hab.<input type="number" style="width:95%;font-size:16px" min="0" max="500" required value="'+Math.round(x[2]*Number(tasa.value)/1000)+'"></label>').join("");
  }
  zona.onchange=tasa.onchange=cargarR;form.oninput=resetR;form.onsubmit=e=>e.preventDefault();cargarR();
  go.onclick=async()=>{
    if(!form.reportValidity())return;
    resetR();const id=vR, z=zona.value;
    vista.textContent="Agrupando…";
    try{
      const payload={zona:z,reservas:Array.from(form.elements,x=>+x.value)};
      const res=await fetch("/api/movilidad-rural",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      const r=await res.json();if(vR!==id)return;
      if(!res.ok){vista.textContent=r.error;return;}
      const filas=[["Zona","Turno ida","Ruta desde y hasta cabecera","Km por vuelta","Minutos","Personas"]];
      vista.innerHTML="<h4>"+r.viajes/600+" personas/día · "+r.compra+" vehículos con reserva · "+r.km+" km/año</h4>";
      const euros=x=>x.toLocaleString("es-ES")+" €";
      for(const [m,c] of [["Con conductor",r.convencional],["Autónomo hipotético",r.autonomo]]){
        vista.innerHTML+="<p><b>"+m+" · "+euros(c.precio)+"/viaje</b><br>CAPEX "+euros(c.capex)+" · OPEX "+euros(c.opex)+"/año · Déficit anual "+euros(c.brecha)+"</p>";
      }
      r.olas.forEach((ola,i)=>{
        vista.innerHTML+="<b>Turno "+(i+1)+"</b>";
        for(const ruta of ola){
          const nombre=ruta.paradas.map(([n,x])=>n+" ("+x+")").join(" → ");
          filas.push([z,i+1,nombre,ruta.metros/1000,ruta.minutos,ruta.paradas.reduce((s,x)=>s+x[1],0)]);
          const p=document.createElement("p");p.textContent=nombre+" · "+ruta.minutos+" min";vista.append(p);
        }
      });
      informe=filas.map(f=>f.join(";")).join("\n");desc.disabled=false;
    }catch{if(vR===id)vista.textContent="Servicio rural no disponible.";}
  };
  desc.onclick=()=>{
    const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\uFEFF",informe],{type:"text/csv"}));a.download="rutas-rurales.csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  }


  const el = id => dialog.querySelector("#mov-"+id);
  const fmt = n => n.toLocaleString("es-ES",{useGrouping:"always",maximumFractionDigits:1});
  const cambio = (a,b) => a>0 ? (b/a-1)*100 : null;
  const pct = n => n==null ? "Sin dato" : fmt(n)+" %";
  const add = (parent,tag,text) => {
    const node=document.createElement(tag); node.textContent=text; parent.append(node);return node;
  };
  const colors=["#174a83","#137da7","#1fc9ce","#f3bb55","#ed704d"];
  const metrics=[
    [d=>100*d.tp/d.viajes,[10,20,30,40]],
    [d=>100*d.internos/d.viajes,[20,40,60,80]],
    [d=>d.p.saldo,[-50000,-10000,10000,50000]],
    [d=>cambio(d.p2018,d.p2024),[0,5,10,20]],
  ];
  let map, group, zones, selected, loading=false;
  const zone=el("zone"), metric=el("metric");
  const openChecks=window.contrasteMadrid?.(metric);
  let choice;
  function paint(){
    const [value,limits]=metrics[metric.selectedIndex];
    const key=el("key");key.replaceChildren();
    const label=(n,i)=>i===0?"< "+fmt(limits[0]):i===4?"≥ "+fmt(limits[3]):fmt(limits[i-1])+" a < "+fmt(n);
    [...colors,"#596576"].forEach((color,i)=>{
      const item=add(key,"span","");add(item,"i","").style.background=color;
      item.append(i===5?"Sin dato":label(limits[i],i));
    });
    for(const [id,d] of Object.entries(zones)){
      const n=value(d), active=id===selected;
      d.layer.setStyle({fillColor:Number.isFinite(n)?colors[limits.filter(t=>t<=n).length]:"#596576",
        fillOpacity:.91,weight:active?3:.7,color:active?"#fff":"#101d2a"});
      d.layer.unbindTooltip();
      const tip=document.createElement("span");
      tip.textContent=d.p.nombre+" · "+(Number.isFinite(n)?fmt(n)+(metric.selectedIndex===2?" viajes":" %"):"Sin dato");
      d.layer.bindTooltip(tip,{sticky:true});
    }
    zones[selected].layer.bringToFront();
  }
  const network=el("network"),year=el("year"),road=el("road"),point=el("point");
  let features=[], roadsLayer, tiles, epoch=0;
  const inRoads=()=>metric.value==="vias";
  const get=async path=>{
    const r=await fetch(path);
    if(!r.ok)throw Error(path);
    return r.json();
  };
  const pk=n=>n==null?"sin PK":String(n).replace(".",",");
  const desc=f=>f.perfil?f.estacion+" · "+f.sentido:
    (f.geometry.type==="Point"?"PK "+pk(f.km):"PK "+pk(f.pk_inicio)+" – "+pk(f.pk_fin))+" · "+f.estacion;
  async function roadRows(net,y){
      let rows;
      if(net==="estatal"){
        const [meta,data]=await Promise.all([get("historico/datos/estaciones.json"),get("historico/datos/anual/"+y+".json")]);
        rows=data.filas.map(([id,imd,ligeros,pesados])=>{
          const p=meta.estaciones[id];
          if(!p?.carretera||!Number.isFinite(p.lat)||!Number.isFinite(p.lon)||!p.lat)return null;
          return {via:p.carretera,estacion:id,km:p.pk,imd,pesados,geometry:{type:"Point",coordinates:[p.lon,p.lat]}};
        }).filter(Boolean);
      }else if(net==="urbana"){
        rows=(await get("historico/aforos-urbanos.json")).datos.filter(d=>d.anio===y)
          .map(d=>({...d,geometry:{type:"Point",coordinates:[d.lon,d.lat]}}));
      }else{
        const folder=net==="tramos"?"trafico-madrid-anual":"trafico-madrid-estaciones-anual";
        rows=(await get("datos/"+folder+"/"+y+".geojson")).features.map(f=>({...f.properties,via:f.properties.carretera,geometry:f.geometry}));
      }
      return rows;
  }
  let study;
  async function southeast(token){
    const target=el("findings");
    el("area").textContent="Madrid sureste · evaluación preliminar";
    target.textContent="Cargando series y escenarios…";
    try{
      study=study||await get("historico/sureste.json");
      if(epoch!==token)return;
      const s=study;
      target.replaceChildren();
      const stage=el("stage"),pick=el("segment");
      pick.replaceChildren(...s.secciones.map((r,i)=>new Option(r.via+" · PK "+r.pk,i)));
      pick.value="1";
      const size=(n)=>n.toLocaleString("es-ES",{maximumFractionDigits:2});
      const line=(parent,a,b)=>{
        const row=add(parent,"div","");row.className="pair";add(row,"span",a);add(row,"strong",b);
      };
      const simPanel=window.simuladorMadrid(el("simulador"),s.ambitos,()=>{stage.value="12";render();});
      function render(){
        if(epoch!==token)return;
        const custom=stage.value==="12";
        simPanel.visible(custom);
        el("seCSV").hidden=custom;
        if(roadsLayer)map.removeLayer(roadsLayer);
        roadsLayer=L.featureGroup().addTo(map);
        const j=+stage.value,sim=j>=7,phase=j-7;
        target.replaceChildren();
        const result=custom?simPanel.result():null;
        if(custom&&!result){
          el("scale").textContent="Calcula el escenario para ver el mapa.";
          target.textContent="Introduce las viviendas adicionales de cada ámbito.";
          return;
        }
        const r=s.secciones[+pick.value];
        if(el("paths").checked)for(const path of s.rutas){
          L.polyline(path.xy.map(([x,y])=>[y,x]),{color:"#186497",weight:2,opacity:.45,interactive:false}).addTo(roadsLayer);
        }
        s.secciones.forEach((v,i)=>{
          const val=custom?result.secciones[i].indice:sim?v.indices[phase]:v.imd[j];
          const rank=sim?val:val/150000;
          const uncertain=custom&&result.secciones[i].cambia_diagnostico;
          const color=uncertain?"#7347a8":rank>=1?"#ba263c":rank>=.85?"#e27414":"#006f78";
          const dot=L.circleMarker([v.y,v.x],{radius:i===+pick.value?11:8,weight:3,fillColor:color,color:i===+pick.value?"#14263e":"white",fillOpacity:1}).addTo(roadsLayer);
          dot.bindTooltip(v.via+" · "+v.pk+" · "+size(val)+(uncertain?" · depende de los carriles":"")+(sim?" demanda/capacidad":" veh/día"));
          dot.on("click",()=>{pick.value=i;render();});
        });
        el("scale").textContent=sim?"Demanda/capacidad estimada · Verde <0,85 · Naranja 0,85–1 · Rojo ≥1"+(custom?" · Morado si cambia el diagnóstico según los carriles":""):"IMD observada · Verde <127.500 · Naranja hasta 149.999 · Rojo ≥150.000 veh/día";
        add(target,"h3",r.via+" · PK "+r.pk+" · "+r.id);
        if(custom){
          simPanel.report(target,+pick.value,i=>{pick.value=String(i);render();});
          return;
        }
        line(target,sim?"Demanda / capacidad estimada":"IMD "+(2018+j),sim?size(r.indices[phase]):fmt(r.imd[j])+" veh/día");
        line(target,"Carriles OSM por sentido",r.osm.join(" + "));
        if(!r.lanes)add(target,"p","Sin contraste de carriles en catálogo. Capacidad basada en OSM.");
        if(r.lanes&&r.lanes!==r.osm.join("+"))add(target,"p","Verificar sección. El catálogo estatal indica "+r.lanes+" carriles.");
        line(target,"Aumento a plena ocupación",fmt(r.extra)+" veh/h");
        line(target,"Rango del índice al 100 %",r.rango.map(size).join(" – "));
        add(target,"small",s.aviso);
        const hist=add(target,"details","");add(hist,"summary","Evolución y aportación por ámbito");
        r.imd.forEach((n,i)=>line(hist,"IMD "+(2018+i),fmt(n)));
        s.ambitos.forEach((a,i)=>line(hist,a.nombre,fmt(r.porZona[i])+" veh/h"));
        const od=add(target,"details","");add(od,"summary","Telefonía · destinos de 08 a 09 h");
        add(od,"small","MITMA · datos explotados. Media 18–20 marzo 2025, todos los modos. Destinos externos al distrito.");
        for(const [k,d] of Object.entries(s.od)){
          add(od,"h3",k.endsWith("18")?"Villa de Vallecas":"Vicálvaro");
          line(od,"Viajes externos",fmt(d.horas[8]));
          d.destinos.slice(0,8).forEach(([code,name,n])=>line(od,zones[code.startsWith("28079")?code.slice(3):code]?.p.nombre||name,fmt(n)));
        }
        const tp=add(target,"details","");add(tp,"summary","EMT, Cercanías y Metro");
        add(tp,"small","EMT · viajeros enero–septiembre de 2025 y 2026. Totales de línea, sin información de plazas libres.");
        for(const [name,m] of Object.entries(s.emt)){
          const totals=[2025,2026].map(y=>Object.entries(m).filter(([k])=>k.startsWith(y+"-")&&+k.slice(-2)<=9).reduce((a,[,n])=>a+n,0));
          line(tp,name,totals.map(fmt).join(" → "));
        }
        add(tp,"h3","Renfe 2018 · suben / bajan");
        for(const [name,data] of Object.entries(s.renfe))line(tp,name,[0,1].map(i=>fmt(Object.values(data).reduce((a,v)=>a+v[i],0))).join(" / "));
        add(tp,"h3","Metro · total de red provisional");
        for(const day of ["2025-03-18","2025-03-19","2025-03-20"])line(tp,day,fmt(s.metro[day]));
        const turns=add(target,"details","");add(turns,"summary","Salidas de autovía simuladas");
        add(turns,"small","Plena ocupación, veh/h por salida. Sin aforos de giro.");
        for(const [via,[x,y],v] of s.salidas.slice(0,8))line(turns,via+" · "+y.toFixed(4)+", "+x.toFixed(4),fmt(v));
        const sources=add(target,"details","");add(sources,"summary","Fuentes y método");
        for(const [name,url] of Object.entries(s.fuentes)){
          const link=add(sources,"a",name);link.href=url;link.target="_blank";link.rel="noopener";add(sources,"br","");
        }
        add(sources,"p","Tres accesos por ámbito y rutas de tiempo mínimo sobre OSM. La muestra dibujada incluye destinos con más del 3,5 % del flujo externo desde el primer acceso. Sin reasignación por colas.");
      }
      stage.onchange=pick.onchange=el("paths").onchange=render;
      el("seCSV").onclick=()=>{
        const rows=[["via","pk","id","lat","lon",...Array.from({length:7},(_,i)=>2018+i),"extra_veh_h","DC0","DC25","DC50","DC75","DC100","favorable","adverso"],...s.secciones.map(r=>[r.via,r.pk,r.id,r.y,r.x,...r.imd,r.extra,...r.indices,...r.rango])];
        descargar("sureste.csv","\ufeff"+rows.map(r=>r.join(";")).join("\r\n"),"text/csv");
      };
      render();resetSE();
    }catch(e){if(epoch===token)target.textContent="Error al cargar el estudio. Vuelve a seleccionar el indicador.";console.error(e);}
  }
  function resetSE(){map.fitBounds([[40.325,-3.652],[40.436,-3.508]],{padding:[5,5]});}
  const odPanel=el("od"), odResult=el("odResult");
  const districts=Array.from({length:21},(_,i)=>String(7901+i));
  const days=["Mar 18","Mié 19","Jue 20","Vie 21","Sáb 22","Dom 23","Lun 24"];
  const profiles=[[0,1,2],...days.map((_,i)=>[i])];
  const labels=["Mar–jue · media",...days];
  function odSelect(title,options,index){
    const select=add(add(odPanel,"label",title),"select","");
    options.forEach((v,i)=>select.add(new Option(v,i)));
    select.selectedIndex=index;
    select.onchange=renderOD;
    return select;
  }
  let odData;
  const dayA=odSelect("Marzo de 2025 · A",labels,0);
  const dayB=odSelect("Comparar con B",labels,5);
  const hourOD=odSelect("Hora de salida",["Día completo",...Array.from({length:24},(_,i)=>i+":00 – "+(i+1)+":00")],9);
  const odModes=["destinos","atraccion","generacion","saldo","flujos","sin_directo"];
  const odViews=["Destinos desde el origen","Atracción · viajes recibidos","Generación · viajes emitidos","Saldo · entradas menos salidas","Flujos entre distritos","Sin EMT directa · explorar oferta"];
  const odParams=new URLSearchParams(location.search);
  const odView=odSelect("Contenido del mapa",odViews,Math.max(0,odModes.indexOf(odParams.get("vista"))));
  const dayIndex=["laborable","martes","miercoles","jueves","viernes","sabado","domingo","lunes"].indexOf(odParams.get("perfil"));
  if(dayIndex>=0)dayA.selectedIndex=dayIndex;
  if(odParams.has("hora")&&/^(?:-1|[0-9]|1[0-9]|2[0-3])$/.test(odParams.get("hora")))hourOD.selectedIndex=Number(odParams.get("hora"))+1;
  let timerOD;
  let linesOD;
  const playOD=add(odPanel,"button","Recorrer 24 h");
  function pauseOD(){
    clearInterval(timerOD);timerOD=null;playOD.textContent="Recorrer 24 h";
  }
  playOD.onclick=()=>{
    if(timerOD)return pauseOD();
    playOD.textContent="Ⅱ Pausar";
    hourOD.selectedIndex=1;renderOD();
    timerOD=setInterval(()=>{
      if(hourOD.selectedIndex===24)return pauseOD();
      hourOD.selectedIndex++;renderOD();
    },1500);
  };
  dialog.addEventListener("close",pauseOD);
  hourOD.addEventListener("change",pauseOD);
  const odRank=add(el("odResult").parentNode,"div","");
  odRank.id="mov-odRank";
  odResult.before(odRank);
  // La simulación y el chat consumen el mismo cálculo publicado en MCP.
  const lineBox=add(odRank.parentNode,"details","");
  odRank.before(lineBox);
  const spatial=window.crearEspacial?.() || document.createElement("div");
  lineBox.before(spatial);
  let lab=document.createElement("div");
  spatial.before(lab);
  let focusLab=odParams.get("laboratorio")==="1";
  let focusSpatial=odParams.get("espacial")==="1";
  lineBox.id="mov-linea";
  lineBox.hidden=true;
  lineBox.open=odParams.get("linea")==="1";
  add(lineBox,"summary","Simular una nueva línea");
  const endpoints=add(lineBox,"strong","");
  add(lineBox,"p","Un sentido, perfil A. Cambia origen y destino en el mapa. Los tiempos y la cobertura son supuestos editables. Las paradas se aplican al cálculo, el mapa une los extremos.");
  const middle=add(lineBox,"div","");
  const insert=add(lineBox,"button","+ Distrito intermedio");
  const fields=add(lineBox,"form","");
  const controls={};
  for(const [id,title,value,min,max,step] of [
    ["actual","Tiempo actual en transporte público (min)",45,1,240,1],
    ["bordo","Nueva línea a bordo (min)",22,1,240,1],
    ["acceso","Acceso y salida (min)",10,0,120,1],
    ["frecuencia","Intervalo (min)",10,1,120,1],
    ["plazas","Plazas por vehículo",70,1,3000,1],
    ["cobertura","Viajes al alcance (%)",30,0,100,1],
    ["beta","Sensibilidad por minuto",.04,.001,.2,.001]]){
    const input=add(add(fields,"label",title),"input","");
    Object.assign(input,{type:"number",required:true,min,max,step,value});
    controls[id]=input;
  }
  add(fields,"button","Calcular escenario").type="submit";
  const resultLine=add(lineBox,"div","");
  resultLine.setAttribute("aria-live","polite");
  let jobLine=0;
  function resetLine(){jobLine++;resultLine.replaceChildren();}
  lineBox.oninput=resetLine;
  insert.onclick=()=>{
    if(middle.children.length>=6)return;
    const row=add(middle,"div","");
    const stop=add(row,"select","");
    stop.setAttribute("aria-label","Distrito intermedio");
    stop.add(new Option("Selecciona distrito",""));
    districts.forEach(id=>stop.add(new Option(zones[id].p.nombre,id)));
    add(row,"button","Quitar").onclick=()=>{row.remove();resetLine();};
    resetLine();
  };
  fields.onsubmit=async event=>{
    event.preventDefault();pauseOD();resetLine();
    const id=jobLine;
    const args=Object.fromEntries(Object.entries(controls).map(([k,input])=>[k,input.valueAsNumber]));
    args.hora=+hourOD.value-1;
    args.perfil=["laborable","martes","miercoles","jueves","viernes","sabado","domingo","lunes"][dayA.value];
    args.paradas=[districts[originOD.value],...Array.from(middle.querySelectorAll("select"),s=>s.value),districts[destOD.value]];
    if(args.hora<0){resultLine.textContent="Selecciona una hora de salida.";return;}
    if(args.paradas.includes("")||new Set(args.paradas).size!==args.paradas.length){resultLine.textContent="Elige distritos distintos y completa las paradas.";return;}
    resultLine.textContent="Calculando…";
    try{
      const response=await fetch("mcp",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({jsonrpc:"2.0",id,method:"tools/call",params:{name:"es.movilidad.linea",arguments:args}})});
      if(!response.ok)throw Error();
      const {result}=await response.json();
      if(id!==jobLine)return;
      if(result?.isError){resultLine.textContent=result.content[0].text;return;}
      const r=result.structuredContent||result.structuredData;
      resultLine.replaceChildren();
      add(resultLine,"h3",r.paradas.join(" → "));
      const pair=(title,value)=>{
        const row=add(resultLine,"div","");
        row.className="pair";add(row,"span",title);add(row,"strong",fmt(value));
      };
      pair("Viajeros estimados por hora",r.viajeros);
      pair("Desde otros servicios públicos",r.desde_tp);
      pair("Coches potencialmente retirados por hora",r.vehiculos);
      pair("Demanda sin atender por hora",r.demanda-r.viajeros);
      add(resultLine,"p",r.aviso);
      add(resultLine,"h3","Coches retirados por vía y hora");
      for(const [via,v] of r.vias.slice(0,8))pair(via,v);
      const csv=add(resultLine,"button","Todas las vías · CSV");
      csv.onclick=()=>descargar("Escenario-linea.csv","\ufeffvia;coches_h\r\n"+r.vias.map(([n,v])=>'"'+n.replace(/^[=+@-]/,"' $&").replaceAll('"','""')+'";'+v.toFixed(3).replace(".",",")).join("\r\n"),"text/csv");
      const info=add(resultLine,"details","");
      add(info,"summary","Tramos, sensibilidad y método");
      r.carga.forEach((v,i)=>pairInfo(r.paradas[i]+" → "+r.paradas[i+1]+" · "+fmt(v)+" de "+fmt(r.capacidad)+" plazas/h"));
      function pairInfo(txt){add(info,"p",txt);}
      for(const x of r.sensibilidad)pairInfo("Sensibilidad "+fmtBeta(x.beta)+" · "+fmt(x.viajeros)+" viajeros/h y "+fmt(x.vehiculos)+" coches/h");
      function fmtBeta(x){return x.toLocaleString("es-ES",{maximumFractionDigits:4});}
      for(const x of r.pares)pairInfo(zones[x.origen].p.nombre+" → "+zones[x.destino].p.nombre+" · conductores "+pct(x.cuota_conductor*100)+" ("+x.base+")");
      pairInfo("Cuota de conductor ajustada en "+r.pares_ajuste+" pares. Error de validación cruzada "+r.mae_pp+" puntos. La sensibilidad es un supuesto. Tiempos entre paradas repartidos por igual. Espera de medio intervalo. Sin congestión. Error de captación de la línea sin medir.");
      add(resultLine,"small",r.red);
      enlace(resultLine," Licencia ODbL","https://www.openstreetmap.org/copyright");
    }catch{if(id===jobLine)resultLine.textContent="No se pudo consultar el modelo. Usa el visor de NaN y vuelve a intentarlo.";}
  };
  let originOD,destOD;
  function fitOD(){
    map.fitBounds(L.featureGroup(districts.map(id=>zones[id].layer)).getBounds(),{animate:false});
  }
  async function openOD(token){
    odRank.replaceChildren();
    el("area").textContent="Madrid capital · telefonía · marzo de 2025";
    if(tiles)map.removeLayer(tiles);
    group.addTo(map);
    map.invalidateSize();fitOD();
    if(!originOD){
      const names=districts.map(id=>zones[id].p.nombre);
      originOD=odSelect("Origen",names,18);
      destOD=odSelect("Destino",names,4);
      const reverse=add(odPanel,"button","⇄ Invertir sentido");reverse.className="swap";reverse.onclick=()=>{
        [originOD.value,destOD.value]=[destOD.value,originOD.value];renderOD();
      };
    }
    odResult.textContent="Cargando matrices…";
    try{
      odData=odData||await Promise.all([...days.map((_,i)=>get("historico/od/2025-03-"+(18+i)+".json")),
        get("historico/od/emt.json").catch(()=>null),get("historico/aforos-urbanos.json").catch(()=>null)]);
      if(token===epoch)renderOD();
    }catch(e){
      if(token===epoch)odResult.textContent="No se pudieron leer las matrices. Cambia de indicador y vuelve a intentarlo.";
    }
  }
  function renderOD(){
    if(!odData||metric.value!=="od")return;
    const o=+originOD.value,d=+destOD.value,h=+hourOD.value-1;
    const A=profiles[dayA.value],B=profiles[dayB.value],emt=odData[7];
    const name=i=>zones[districts[i]].p.nombre;
    const total=(row,t)=>t>=0?row[t]:row.includes(null)?null:row.reduce((a,b)=>a+b,0);
    function trips(list,k,t=h){
      const values=list.map(i=>total(odData[i].viajes[k],t));
      return values.includes(null)?null:values.reduce((a,b)=>a+b,0)/values.length;
    }
    function buses(i,k){
      if(!emt||Math.floor(k/21)===k%21)return null;
      const services=i===4?["SA"]:i===5?["FE"]:["LA",i===3?"VV":"LJ"];
      return services.reduce((s,key)=>s+total(emt.directos[key][k]||Array(24).fill(0),h),0);
    }
    const display=v=>v==null?"s/d":fmt(v);
    const k=o*21+d,a=trips(A,k),b=trips(B,k);
    resetLine();
    endpoints.textContent=name(o)+" → "+name(d)+" · "+labels[dayA.value]+" · "+hourOD.selectedOptions[0].text;
    odResult.replaceChildren();
    const pair=(x,y)=>{
      const r=add(odResult,"div","");r.className="pair";add(r,"span",x);add(r,"strong",y);
    };
    add(odResult,"h3",name(o)+" → "+name(d));
    pair("A · "+labels[dayA.value],display(a));
    pair("B · "+labels[dayB.value],display(b));
    pair("Cambio de A a B",a>0&&b!=null?pct(cambio(a,b)):"s/d");
    add(odResult,"small","Viajes estimados, todos los modos. Solo pares dentro de Madrid capital. Una semana de muestra. Si falta una hora o un día, el total figura sin dato.");
    add(odResult,"h3","Salidas por hora · A en azul y B en naranja");
    const scale=Math.max(1,...odData.slice(0,7).flatMap(x=>x.viajes[k]));
    for(let i=0;i<24;i++){
      const x=trips(A,k,i),y=trips(B,k,i),r=add(odResult,"div","");
      r.className=h===i?"hourly active":"hourly";
      add(r,"span",String(i).padStart(2,"0")+" h");
      const bars=add(r,"div","");
      for(const v of [x,y])
        add(bars,"i","").style.width=100*v/scale+"%";
      add(r,"span",display(x)+" / "+display(y)).style.textAlign="right";
    }
    add(odResult,"h3","Oferta de referencia · EMT");
    pair("Expediciones directas A / B",display(buses(A[0],k))+" / "+display(buses(B[0],k)));
    add(odResult,"small","GTFS ordinario dic 2026–dic 2027, sin excepciones. Primera parada de subida en origen con bajada posterior en destino. No mide viajeros ni la oferta de marzo de 2025. Sin cálculo intradistrital.");
    add(odResult,"h3","Aforos del origen · media 2025");
    const matches=odData[8]?.datos.filter(r=>r.anio===2025&&emt?.aforos[o]?.some(([id,s])=>id===r.estacion&&s===r.sentido))||[];
    for(const r of matches)pair(r.via+" · "+r.estacion+" "+r.sentido,display(h<0?r.media:r.perfil[h])+(h<0?" veh/día":" veh/h"));
    add(odResult,"small",(matches.length?"":"Sin estaciones disponibles. ")+"Ayuntamiento de Madrid. Medias por sentido de días válidos, sin atribución al par OD.");
    const mode=+odView.value;
    const flows=[],incoming=Array(21).fill(0),outgoing=Array(21).fill(0);
    const nIn=Array(21).fill(0),nOut=Array(21).fill(0);
    for(let i=0;i<21;i++)for(let j=0;j<21;j++){
      if(i===j)continue;
      const v=trips(A,i*21+j);
      if(v==null)continue;
      incoming[j]+=v;outgoing[i]+=v;nIn[j]++;nOut[i]++;
      flows.push({i,j,v,bus:buses(A[0],i*21+j)});
    }
    const shown=flows.filter(f=>mode===5?f.bus===0:mode!==0||f.i===o).sort((a,b)=>b.v-a.v);
    const values=districts.map((_,i)=>{
      if(mode===0)return trips(A,o*21+i);
      if(mode===1)return nIn[i]?incoming[i]:null;
      if(mode===3)return nIn[i]&&nOut[i]?incoming[i]-outgoing[i]:null;
      if(mode===5)return emt&&nOut[i]?shown.reduce((s,f)=>s+(f.i===i?f.v:0),0):null;
      return nOut[i]?outgoing[i]:null;
    });
    const max=Math.max(1,...values.map(Math.abs));
    const key=el("key");
    key.hidden=false;
    const isFlow=[0,4,5].includes(mode);
    key.textContent=["Desde "+name(o)+" · incluye internos","Entradas desde otros distritos","Salidas a otros distritos","Naranja recibe más · azul emite más","Salidas y principales pares","Salidas sin EMT directa de referencia"][mode]+
      " · A · intensidad relativa al máximo de esta vista ("+display(max)+") · gris sin dato";
    for(const [id,z] of Object.entries(zones)){
      const i=districts.indexOf(id),v=values[i];
      z.layer.unbindTooltip();
      z.layer.setStyle({color:isFlow&&i===d?"#ff8521":"#61758b",weight:isFlow&&i===d?2:.6,
        fillColor:v==null?"#999":mode===5||mode===1||(mode===3&&v>0)?"#e66c18":"#0878cb",
        fillOpacity:i<0?.02:v==null?.25:.06+(isFlow?.45:.8)*Math.sqrt(Math.abs(v)/max)});
      if(i>=0&&!L.Browser.touch)z.layer.bindTooltip(name(i)+" · "+display(v)+" viajes",{sticky:true});
    }
    zones[districts[d]].layer.bringToFront();
    linesOD=linesOD||L.layerGroup();
    linesOD.clearLayers().addTo(map);
    odRank.replaceChildren();
    add(odRank,"h3",odViews[mode]+" · "+labels[dayA.value]);
    add(odRank,"small",flows.length+"/420 pares externos completos. Se omiten los incompletos. Las líneas unen distritos y no representan recorridos reales.");
    if(mode===5)add(odRank,"p",emt?"Viajes de todos los modos en marzo de 2025 sin expedición directa de EMT según el calendario base 2026–27. Revisar Metro, Cercanías y transbordos antes de interpretar una carencia. No mide saturación.":"Sin GTFS disponible.");
    const ranking=isFlow?shown:values.map((v,i)=>({i,v})).filter(x=>x.v!=null).sort((a,b)=>b.v-a.v);
    if(isFlow){
      const label=key.textContent;
      key.replaceChildren();
      add(key,"span","A · "+name(o)+" → B · "+name(d)+" · "+display(a)+" viajes").className="od-route";
      if(mode===5)add(key,"span",o===d?"Trayecto interno sin evaluación":!emt?"Sin datos de oferta":buses(A[0],k)>0?"Este par sí tiene EMT directa. Elige otro en la lista.":"Sin EMT directa en el calendario de referencia.");
      add(key,"span","Línea esquemática del par seleccionado. "+label);
    }
    if(isFlow&&o!==d&&a!=null){
      const f={i:o,j:d};
      const center=i=>zones[districts[i]].layer.getCenter();
      const p=center(f.i),q=center(f.j);
      const from=map.latLngToLayerPoint(p),to=map.latLngToLayerPoint(q);
      const angle=Math.atan2(to.y-from.y,to.x-from.x)*180/Math.PI;
      const style=getComputedStyle(odPanel);
      for(const [color,weight] of [["--contraste",8],["--ruta",4]])
        L.polyline([p,q],{weight,color:style.getPropertyValue(color).trim(),interactive:false}).addTo(linesOD);
      for(const [at,text,className] of [[p,"A","od-pin"],[q,"B","od-pin od-end"]])
        L.marker(at,{icon:L.divIcon({className,html:text,iconSize:[25,25]}),interactive:false,keyboard:false}).addTo(linesOD);
      L.marker(L.latLngBounds(p,q).getCenter(),{icon:L.divIcon({className:"od-arrow",
        html:'<div style="transform:rotate('+angle+'deg)"></div>',iconSize:[22,22]}),interactive:false,keyboard:false}).addTo(linesOD);
      if(!timerOD)map.fitBounds([p,q],{padding:[50,50],maxZoom:12,animate:false});
    }else if(!timerOD)fitOD();
    function choose(f){
      pauseOD();
      if(mode===1)destOD.value=f.i;
      else {originOD.value=f.i;if(isFlow)destOD.value=f.j;}
      renderOD();
    }
    const list=add(odRank,"div","");
    list.className="od-list";
    for(const f of ranking.slice(0,25)){
      const b=add(list,"button","");
      b.setAttribute("aria-pressed",String(isFlow?f.i===o&&f.j===d:f.i===(mode===1?d:o)));
      const label=isFlow?name(f.i)+" → "+name(f.j):name(f.i);
      add(b,"span",label);
      add(b,"strong",display(f.v));
      b.onclick=()=>choose(f);
    }
    if(!ranking.length)add(list,"p","Sin resultados para esta selección.");
    add(odRank,"button","Descargar clasificación CSV").onclick=()=>{
      const rows=[["perfil","hora","vista","origen_o_zona","destino","viajes","EMT_directas","pares_entrada","pares_salida"]];
      for(const f of ranking)rows.push([labels[dayA.value],h<0?"día":h,odModes[mode],name(f.i),isFlow?name(f.j):"",f.v,f.bus,nIn[f.i],nOut[f.i]]);
      descargar("Madrid-"+odModes[mode]+".csv","\ufeff"+rows.map(r=>r.join(";")).join("\r\n"),"text/csv");
    };
    add(odRank,"button","Presión viaria · sureste").onclick=()=>{
      metric.value="sureste";el("stage").value=11;roads();
    };
    add(odResult,"button","CSV · matrices A y B").onclick=()=>{
      const rows=[["origen","destino","perfil_A_marzo_2025","perfil_B_marzo_2025","hora_inicio","viajes_A","viajes_B","EMT_base_2026_27_A","EMT_base_2026_27_B"]];
      for(let j=0;j<441;j++)rows.push([name(Math.floor(j/21)),name(j%21),labels[dayA.value],labels[dayB.value],h<0?"día":h,trips(A,j),trips(B,j),buses(A[0],j),buses(B[0],j)]);
      descargar("Madrid-OD.csv","\ufeff"+rows.map(r=>r.join(";")).join("\r\n"),"text/csv");
    };
    const source=add(odResult,"p","");
    enlace(source,"Ministerio de Transportes · datos explotados","https://movilidad-opendata.mitma.es/");
  }
  async function roads(){
    const token=++epoch;
    const se=metric.value==="sureste";
    el("se").hidden=el("report").hidden=!se;
    const on=inRoads();
    el("area").textContent=on?"Aforos por vía y sección":madrid.nombre+" · Powered by CRTM";
    if(roadsLayer)map.removeLayer(roadsLayer);
    el("roadControls").hidden=el("roadInfo").hidden=!on;
    for(const id of ["zones","key","open"])el(id).hidden=on||se;
    const od=metric.value==="od";
    pauseOD();
    if(linesOD)linesOD.clearLayers().remove();
    lab.hidden=spatial.hidden=lineBox.hidden=odRank.hidden=odPanel.hidden=odResult.hidden=!od;
    const behaviour=metric.value==="eleccion";
    choice?.toggle(behaviour);
    if(behaviour){
      el("zones").hidden=el("open").hidden=true;
      el("area").textContent="Madrid capital · EDM 2018 · día laborable";
      if(tiles)map.removeLayer(tiles);
      group.addTo(map);
      map.invalidateSize();fitOD();
      return choice.render();
    }
    if(od&&focusLab){focusLab=false;lab.open=true;requestAnimationFrame(()=>lab.scrollIntoView({block:"start"}));}
    if(od&&focusSpatial){focusSpatial=false;spatial.open=true;requestAnimationFrame(()=>spatial.scrollIntoView({block:"start"}));}
    if(od){
      el("zones").hidden=el("open").hidden=true;
      return openOD(token);
    }
    map.invalidateSize();
    if(!on&&!se){
      if(tiles)map.removeLayer(tiles);
      group.addTo(map);paint();fit();return;
    }
    map.removeLayer(group);
    if(!tiles)tiles=L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19});
    tiles.addTo(map);
    if(se)return southeast(token);
    const net=network.value;
    const prev=road.value;
    const previous=current[+point.value];
    current=[];
    const years=net==="urbana"?[2025,2024]:[2024,2023,2022,2021,2020,2019,2018];
    const y=years.includes(+year.value)?+year.value:years[0];
    year.replaceChildren(...years.map(a=>new Option(a,a)));year.value=y;
    features=[];road.replaceChildren();point.replaceChildren();
    el("detail").textContent="Cargando aforos…";el("export").disabled=true;
    try{
      const rows=await roadRows(net,y);
      if(token!==epoch)return;
      features=rows.filter(f=>f.via&&Number.isFinite(f.imd??f.media));
      const names=[...new Set(features.map(f=>f.via))].sort((a,b)=>a.localeCompare(b,"es",{numeric:true}));
      if(!names.length)throw Error("Sin aforos");
      road.replaceChildren(...names.map(v=>new Option(v,v)));
      const preferred=net==="urbana"?"Calle San Cipriano":net==="estatal"?"A-3":"M-45";
      road.value=names.includes(prev)?prev:names.includes(preferred)?preferred:names[0];
      drawRoad(previous);
    }catch(e){if(token===epoch)el("detail").textContent="Sin datos disponibles. Cambia de año o red para reintentar.";}
  }
  let current=[];
  function drawRoad(previous){
    if(!features.length)return;
    if(roadsLayer)map.removeLayer(roadsLayer);
    current=features.filter(f=>f.via===road.value).sort((a,b)=>(a.km??0)-(b.km??0));
    if(network.value==="tramos")current.sort((a,b)=>a.pk_inicio-b.pk_inicio);
    point.replaceChildren(...current.map((f,i)=>new Option(desc(f),i)));
    const index=previous?current.findIndex(f=>f.via===previous.via&&desc(f)===desc(previous)):-1;
    if(index>=0)point.value=index;
    roadsLayer=L.featureGroup().addTo(map);
    current.forEach((f,i)=>{
      const layer=L.geoJSON({type:"Feature",properties:{},geometry:f.geometry},{
        pointToLayer:(_,p)=>L.circleMarker(p,{radius:7,fillOpacity:1})
      }).addTo(roadsLayer);
      const tip=document.createElement("span");
      tip.textContent=f.via+" · "+desc(f)+" · "+fmt(f.imd??f.media)+" veh/día";
      layer.bindTooltip(tip);
      layer.on("click",()=>{point.value=i;detail(false);});
    });
    el("export").disabled=false;
    detail(false);map.fitBounds(roadsLayer.getBounds(),{maxZoom:15,padding:[18,18]});
  }
  function detail(zoom){
    const f=current[+point.value],root=el("detail");
    root.replaceChildren();
    roadsLayer.getLayers().forEach((l,i)=>{
      const active=i===+point.value;
      l.setStyle({color:active?"#e04f00":"#14539b",weight:active?6:3,fillColor:active?"#ff8319":"#2676bc"});
      if(active){l.bringToFront();if(zoom)map.fitBounds(l.getBounds(),{maxZoom:16,padding:[18,18]});}
    });
    add(root,"h3",f.via+" · "+year.value);
    add(root,"div",desc(f));
    add(root,"h3",fmt(f.imd??f.media)+" veh/día");
    const history=add(root,"button","Comparar años en esta sección");
    history.type="button";
    const results=add(root,"div","");
    history.onclick=async()=>{
      history.disabled=true;results.textContent="Buscando la misma sección…";
      const net=network.value;
      const years=Array.from(year.options,o=>+o.value);
      const data=await Promise.all(years.map(async y=>{
        try{
          const group=(await roadRows(net,y)).filter(r=>r.via===f.via&&desc(r)===desc(f));
          if(group.length!==1)return "Sin sección única";
          const a=group[0],value=a.imd??a.media;
          if(!Number.isFinite(value))return "Sin dato";
          if(f.geometry.type==="Point"){
            const [x,y]=f.geometry.coordinates,[u,v]=a.geometry.coordinates;
            if(Math.hypot(x-u,y-v)>=.001)return "Posición distinta";
          }
          return fmt(value)+(a.dias?" · "+a.dias+" días":"");
        }catch{return "Error de carga";}
      }));
      results.replaceChildren();
      data.forEach((v,i)=>add(results,"div",years[i]+" · "+v));
      add(results,"small","Misma vía, código y PK, extremos o sentido. La ubicación estatal es la del catálogo actual. Comprobar cambios de calzada.");
      history.disabled=false;
    };
    if(f.perfil){
      add(root,"p","Media en este sentido · "+f.dias+" días válidos. Se excluyen días incompletos o con medio día entero a cero. No es una IMD oficial.");
      const max=Math.max(...f.perfil);
      add(root,"strong","Hora de mayor media · "+(f.perfil.indexOf(max)+1)+"ª · "+fmt(max)+" veh/h");
      f.perfil.forEach((n,i)=>{
        const line=add(root,"div","");line.className="pair";
        add(line,"span",String(i).padStart(2,"0")+"–"+String(i+1).padStart(2,"0"));
        const bar=add(line,"i","");bar.style.cssText="margin-right:auto;background:#2783be;width:"+50*n/max+"%";
        add(line,"strong",fmt(n));
      });
      add(root,"small","Ayuntamiento de Madrid · CC BY 4.0 · franjas 1 a 24 en orden de publicación.");
    }else{
      add(root,"p",network.value==="estatal"?"DGC estatal · IMD de estación. Posición y PK de catálogo. Los puntos sin coordenadas se consultan en aforos históricos.":"Comunidad de Madrid · DGC · IMD de "+(network.value==="tramos"?"tramo":"estación"));
      if(f.pesados_pct!=null)add(root,"div","Pesados · "+pct(f.pesados_pct));
      if(f.pesados!=null)add(root,"div","Pesados · "+fmt(f.pesados)+" veh/día");
      add(root,"small","No sumar estaciones consecutivas. Cada sección mide el tráfico que pasa por ella.");
    }
  }
  el("export").onclick=()=>{
    const rows=[["red","año","vía","estación","pk_ini","pk_fin","sentido","IMD","media_observada","días","lat","lon",...Array.from({length:24},(_,i)=>"H"+(i+1))]];
    for(const f of current){
      const xy=f.geometry.type==="Point"?f.geometry.coordinates:[];
      rows.push([network.value,year.value,f.via,f.estacion,f.pk_inicio??(xy.length?f.km:null),f.pk_fin,f.sentido,f.imd,f.media,f.dias,xy[1],xy[0],...(f.perfil||Array(24).fill(""))]);
    }
    descargar("aforos-"+road.value+"-"+year.value+".csv","\ufeff"+rows.map(r=>r.map(v=>'"'+String(v??"").replaceAll('"','""')+'"').join(";")).join("\r\n"),"text/csv");
  };
  network.onchange=year.onchange=roads;road.onchange=()=>drawRoad();point.onchange=()=>detail(true);
  let regional;
  function enlace(parent,title,url){
    const a=add(parent,"a",title);a.href=url;a.target="_blank";a.rel="noopener";
  }
  el("crtm").ontoggle=async()=>{
    const root=el("observatorio");
    if(!el("crtm").open||root.dataset.ready)return;
    root.textContent="Cargando series del CRTM…";
    try{
      const get=async name=>{
        const res=await fetch("datos/crtm-"+name+".json");
        if(!res.ok)throw Error(res.status);
        return res.json();
      };
      const [dem,services,items]=await Promise.all([get("demanda"),get("servicios"),get("directorio").catch(()=>null)]);
      root.replaceChildren();
      add(root,"h3","Viajeros de cuatro modos · toda la región");
      add(root,"small","Los totales no representan personas únicas ni todo el sistema. No se reparten entre distritos.");
      const kind=add(root,"select",""),period=add(root,"select",""),result=add(root,"div","");
      kind.setAttribute("aria-label","Frecuencia de la serie");period.setAttribute("aria-label","Periodo del CRTM");
      kind.add(new Option("Mensual","7"));kind.add(new Option("Diaria","10"));
      const dates=()=>Object.keys(dem.series).filter(k=>k.length===+kind.value).sort().reverse();
      period.onchange=()=>{
        result.replaceChildren();
        for(const [code,label] of Object.entries(dem.modos)){
          const value=dem.series[period.value][code]?.Viajeros;
          const line=add(result,"div","");line.className="pair";
          add(line,"span",label);add(line,"strong",value==null?"Sin dato":fmt(value));
        }
      };
      kind.onchange=()=>{
        period.replaceChildren();
        for(const date of dates())period.add(new Option(date,date));
        period.onchange();
      };
      kind.onchange();
      const btn=add(root,"button","Descargar serie regional CSV");
      btn.type="button";btn.onclick=()=>{
        const rows=["periodo;modo;viajeros;cuota_fraccion;variacion_mensual;variacion_interanual;media_12_meses"];
        for(const date of dates().reverse())for(const [code,v] of Object.entries(dem.series[date]))
          rows.push([date,dem.modos[code],v.Viajeros,v.Cuota_Modal,v.Var_Mensual,v.Var_Interanual,v.Media12M].join(";"));
        descargar("crtm-"+kind.selectedOptions[0].text+".csv","\ufeff"+rows.join("\r\n"),"text/csv");
      };
      if(regional){
        add(root,"h3","Aparca+T · "+regional.programa_fecha);
        for(const [name,n] of Object.entries(regional.programa))
          add(root,"div",name+" · "+fmt(n)+" plazas · "+(["Colmenar Viejo","Antiguo Matadero"].includes(name)?"5–15 h":"5–16 h"));
        add(root,"small","Antiguo Matadero corresponde a Pozuelo. Las plazas del programa pueden diferir del inventario de recintos. No sumar.");
        enlace(root,"Condiciones de Aparca+T",regional.programa_url);
      }
      if(items){
        const directory=add(root,"details","");
        add(directory,"summary",Object.keys(items).length+" recursos del CRTM · buscador");
        add(directory,"small","Catálogo externo. La fecha indica la modificación de la ficha. Abrir la fuente para comprobar cobertura y licencia.");
        const filter=add(directory,"input","");
        filter.type="search";filter.placeholder="GTFS, EDM2004, zonas, rutas…";
        filter.setAttribute("aria-label","Buscar recursos del CRTM");
        const matches=add(directory,"div","");
        matches.style.cssText="max-height:300px;overflow:auto;overflow-wrap:anywhere";
        const norm=s=>s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"");
        filter.oninput=()=>{
          matches.replaceChildren();
          const words=norm(filter.value).trim().split(/\s+/);
          for(const [id,item] of Object.entries(items)){
            const label=item.titulo+" · "+item.tipo+" · "+item.fecha;
            if(words.every(w=>norm(label).includes(w)))enlace(add(matches,"p",""),label,"https://www.arcgis.com/home/item.html?id="+id);
          }
          if(!matches.childElementCount)add(matches,"small","Sin resultados");
        };
        directory.ontoggle=()=>{if(directory.open)filter.oninput();};
      }
      const list=add(root,"details","");
      add(list,"summary",Object.keys(services).length+" servicios originales del CRTM");
      for(const item of Object.values(services))enlace(add(list,"p",""),item.titulo+" · "+item.modificado,item.url);
      root.dataset.ready="1";
    }catch(e){root.textContent="No se pudieron leer las series. Cierra y abre este apartado para reintentar.";}
  };
  function show(id){
    selected=zone.value=id;
    zone.dispatchEvent(new Event("zona-activa"));
    const d=zones[id], p=d.p, root=el("data");
    root.replaceChildren();
    const row=(name,value)=>{
      const n=add(root,"div","");n.className="pair";add(n,"span",name);add(n,"strong",value);
    };
    if(d.crtm){
      const {oferta,disuasorios}=d.crtm;
      const box=add(root,"details","");
      add(box,"summary","CRTM · oferta local y aparcamientos ("+disuasorios.length+" en mapa)");
      for(const [k,n] of Object.entries(oferta))add(box,"div",regional.capas[k]+" · "+fmt(n));
      for(const x of disuasorios){
        add(box,"strong",x.nombre);
        add(box,"div",fmt(x.plazas)+" plazas de inventario"+(x.programa?" · "+fmt(x.programa)+" Aparca+T · "+x.estancia:""));
        if(x.contraste)add(box,"small",x.contraste);
      }
      if(id==="28115")add(box,"p",regional.sin_punto+" · solo programa, sin coordenadas.");
      add(box,"small","Puntos contenidos en ZT84. Los recuentos por red pueden compartir ubicación. Inventario de aparcamientos de 2025, sin ocupación. No sumar al inventario municipal.");
      enlace(box,"Powered by CRTM · datos explotados","https://www.crtm.es/");
    }
    add(root,"h3","EDM 2018 · día laborable");
    row("Viajes con origen aquí",fmt(d.viajes));
    row("En transporte público",fmt(d.tp)+" · "+pct(100*d.tp/d.viajes));
    for(const [m,v] of Object.entries(d.modos||{}).sort((a,b)=>b[1]-a[1]))row(m,fmt(v));
    add(root,"small","Modo prioritario por origen, mínimo 10 encuestas por modo. No son validaciones ni viajeros únicos.");
    row("Dentro de la zona",pct(100*d.internos/d.viajes));
    add(root,"small","Estimación basada en "+fmt(d.n)+" viajes encuestados.");
    add(root,"h3","Principales destinos fuera de la zona");
    const top=Object.entries(d.destinos).sort((a,b)=>b[1]-a[1]).slice(0,3);
    for(const [k,n] of top)row(zones[k].p.nombre,fmt(n));
    if(!top.length)add(root,"small","Muestra insuficiente.");
    add(root,"h3","ESM 2024 · viajes diarios");
    row("Generados / atraídos",fmt(p.generados)+" / "+fmt(p.atraidos));
    if(p.validas!=null)row("Encuestas válidas",fmt(p.validas));
    if(p.error_pct!=null)row("Error muestral de zona",p.error_pct.toLocaleString("es-ES")+" %");
    add(root,"small","El error muestral de la ESM se refiere a la zona. No es el error de predicción del saldo ni de una línea.");
    row("Saldo",fmt(p.saldo));
    add(root,"small","La generación por domicilio no equivale a las salidas de 2018.");
    add(root,"h3","Población · 2018 → 2024");
    if(d.p2018 && d.p2024)row(fmt(d.p2018)+" → "+fmt(d.p2024),pct(cambio(d.p2018,d.p2024)));
    else add(root,"small","Sin serie municipal equivalente para esta delimitación.");
    if(d.padron){
      row("Habitantes · enero 2026",fmt(d.padron[2026]));
      const serie=add(root,"details","");
      add(serie,"summary","Padrón anual del distrito");
      for(const [y,n] of Object.entries(d.padron))add(serie,"div",y+" · "+fmt(n));
    }
    if(d.barrios){
      const section=add(root,"details","");
      add(section,"summary","Población por barrio · 2018–2026");
      const pick=add(section,"select","");
      pick.setAttribute("aria-label","Barrio del distrito");
      pick.style.maxWidth="100%";
      for(const [k,b] of Object.entries(d.barrios))pick.add(new Option(b.nombre,k));
      const series=add(section,"div","");
      pick.onchange=()=>{
        series.replaceChildren();
        const years=d.barrios[pick.value].serie;
        for(const [y,n] of Object.entries(years)){
          const line=add(series,"div","");line.className="pair";
          add(line,"span",y);add(line,"strong",fmt(n)+" hab.");
        }
        if(years[2025] && years[2026])add(series,"small","Cambio anual · "+pct(cambio(years[2025],years[2026])));
      };
      pick.onchange();
      add(root,"h3","Aparcamientos municipales");
      if(!d.parking)add(root,"small","Inventario no disponible");
      else {
        const {items,fecha}=d.parking;
        const total=(key,list)=>{
          const known=list.filter(x=>!x.cerrado && x[key]!=null);
          return known.length?fmt(known.reduce((n,x)=>n+x[key],0)):"Sin dato";
        };
        const pr=items.filter(x=>x.tipo==="pr");
        row("Plazas públicas (incluye P+R)",total("publicas",items));
        row("De ellas, disuasorias",pr.length?total("publicas",pr):"Sin registros");
        row("Plazas de residentes",total("residentes",items));
        const list=add(root,"details","");
        add(list,"summary",items.length+" fichas de aparcamientos");
        for(const x of items)add(list,"div",x.nombre+" · "+(x.cerrado?"Cerrado":
          [x.publicas!=null?fmt(x.publicas)+" públicas":"",x.residentes!=null?fmt(x.residentes)+" residentes":""].filter(Boolean).join(" · ")||"Sin desglose"));
        add(root,"small","Ayuntamiento de Madrid · "+fecha+" · Capacidad nominal conocida, sin cierres declarados. No mide ocupación. Una ficha sin distrito queda fuera del reparto.");
      }
      const households=d.hogares2025;
      add(root,"h3","Hogares · enero 2025");
      row("Hogares del distrito",fmt(households.total));
      row("Personas por hogar",households.media.toLocaleString("es-ES"));
      const sizes=add(root,"details","");
      add(sizes,"summary","Hogares por tamaño");
      households.por_tamano.forEach((v,i)=>add(sizes,"div",["1 persona","2 personas","3 personas","4 personas","5 o más"][i]+" · "+fmt(v)));
      const source=add(sizes,"a","Ayuntamiento de Madrid · CC BY 4.0");
      source.href="https://datos.madrid.es/dataset/300438-0-hogares-tamano";source.target="_blank";source.rel="noopener";
    }
    const car=d.coche||{};
    if(car.conductores!=null){
      add(root,"h3","Coche · EDM 2018");
      row("Viajes como conductor",fmt(car.conductores));
      if(car.externos!=null)row("A otras zonas de la región",fmt(car.externos));
      const od=add(root,"details","");
      add(od,"summary","Destinos en coche como conductor");
      const pairs=Object.entries(car).filter(([id])=>zones[id]).sort((a,b)=>b[1]-a[1]);
      for(const [id,n] of pairs)add(od,"div",zones[id].p.nombre+" · "+fmt(n));
      add(od,"small","Estimaciones en laborable con al menos diez casos por par. Los destinos omitidos no equivalen a cero.");
    }
    const advanced=add(root,"details","");
    add(advanced,"summary","Simular demanda, autobuses y P+R · 08–09 h");
    window.simuladorMadrid(add(advanced,"div",""),null,null,id,d);
    const panel=add(root,"details","");
    add(panel,"summary","Estimación diaria de nuevas viviendas");
    add(panel,"small","Hipótesis editables · día laborable. Se aplica el reparto por origen de 2018 a los viajes de nuevos residentes. Sin asignación a vías o estaciones.");
    const fields=[["Viviendas ocupadas",1000,0,1000000,1],["Personas por hogar",2.6,0.1,20,.01],["Viajes por persona",2.7,0,20,.1],["Transporte público (%)",Math.round(1000*d.tp/d.viajes)/10,0,100,.1]];
    const inputs=fields.map(([name,v,min,max,step])=>{
      const label=add(panel,"label",name); label.className="pair";
      const i=add(label,"input","");Object.assign(i,{type:"number",required:true,min,max,step,value:v});
      i.style.width="6em";return i;
    });
    if(d.hogares2025){
      const use=add(panel,"button","Usar media del distrito de 2025");
      use.type="button";use.onclick=()=>{inputs[1].value=d.hogares2025.media;update();};
    }
    const output=add(panel,"div",""); output.setAttribute("aria-live","polite");
    function update(){
      output.replaceChildren();
      if(inputs.some(i=>!i.validity.valid)){output.textContent="Revisa los valores del escenario.";return;}
      const [h,o,t,q]=inputs.map(i=>i.valueAsNumber);
      const tp=h*o*t*q/100;
      const line=(name,v)=>add(output,"div",name+" · "+fmt(Math.round(v)));
      line("Nuevos habitantes",h*o);line("Viajes/día",h*o*t);line("En transporte público",tp);
      if(d.tp)for(const [m,n] of Object.entries(d.modos||{}))line(m,tp*n/d.tp);
      add(output,"small","Desglose parcial según la muestra disponible. El resto de viajes incluye caminar, bici y vehículo privado.");
    }
    panel.oninput=update;update();
    paint();
  }
  function fit(){map.fitBounds(group.getBounds(),{padding:[5,5],animate:false});}
  zone.onchange=()=>{show(zone.value);map.fitBounds(zones[selected].layer.getBounds(),{maxZoom:12});};
  metric.onchange=roads;
  el("reset").onclick=()=>["od","eleccion"].includes(metric.value)?fitOD():metric.value==="sureste"?resetSE():inRoads()?drawRoadIfReady():fit();
  function drawRoadIfReady(){if(features.length)drawRoad();}

  el("close").onclick=()=>dialog.close();
  el("open").onclick=()=>{
    dialog.close();plegarHud(false);
    ponerCapa(madrid.capa,true);
    mapa.fitBounds(zones[selected].layer.getBounds(),{maxZoom:13,animate:false});
  };
  el("csv").onclick=()=>{
    const d=zones[selected], p=d.p;
    const rows=[["zona","año","indicador","detalle","valor","unidad"]];
    const push=(year,key,n,unit="viajes/día",extra="")=>rows.push([selected,year,key,extra,n,unit]);
    for(const k of ["viajes","tp","internos"])push(2018,"EDM "+k,d[k]);
    for(const [k,n] of Object.entries(d.destinos))push(2018,"EDM destino",n,"viajes/día",zones[k].p.nombre);
    for(const k of ["generados","atraidos","saldo"])push(2024,"ESM "+k,p[k]);
    if(p.validas!=null)push(2024,"ESM encuestas válidas",p.validas,"encuestas");
    if(p.error_pct!=null)push(2024,"ESM error muestral de zona",p.error_pct,"%");
    for(const [code,b] of Object.entries(d.barrios||{}))for(const [year,n] of Object.entries(b.serie))push(year,"Padrón de barrio",n,"habitantes",code+" "+b.nombre);
    if(d.crtm){
      for(const [k,n] of Object.entries(d.crtm.oferta))push(regional.descarga.slice(0,4),"CRTM · fecha de descarga",n,"puntos",regional.capas[k]);
      for(const x of d.crtm.disuasorios){
        if(x.plazas!=null)push(2025,"CRTM · inventario",x.plazas,"plazas",x.nombre);
        if(x.programa)push(2026,"Aparca+T · no sumar",x.programa,"plazas",x.nombre);
      }
      if(selected==="28115")push(2026,"Aparca+T · sin punto",regional.programa["Antiguo Matadero"],"plazas","Antiguo Matadero");
    }
    if(d.parking)for(const x of d.parking.items){
      for(const k of ["publicas","residentes"])if(x[k]!=null && !x.cerrado)
        push(d.parking.fecha.slice(0,4),"Plazas "+k,x[k],"plazas nominales",x.pk+" · "+x.nombre);
    }
    if(d.hogares2025){
      push(2025,"Hogares",d.hogares2025.total,"hogares");
      push(2025,"Media del distrito",d.hogares2025.media,"personas/hogar");
      d.hogares2025.por_tamano.forEach((n,i)=>push(2025,"Tamaño",n,"hogares",i===4?"5+":String(i+1)));
    }
    for(const [k,n] of Object.entries(d.coche||{}))push(2018,"EDM coche",n,"viajes/día",zones[k]?"Conductor a "+zones[k].p.nombre:({personas:"Personas en coche",conductores:"Como conductor",externos:"Conductor a otra zona regional"})[k]);
    for(const [m,v] of Object.entries(d.modos||{}))push(2018,"EDM modo prioritario",v,"viajes/día",m);
    if(d.padron)for(const [y,n] of Object.entries(d.padron))push(y,"Padrón Ayuntamiento de Madrid",n,"habitantes");
    else for(const y of [2018,2024])if(d["p"+y]!=null)push(y,"INE",d["p"+y],"habitantes");
    descargar("movilidad-"+selected+".csv","\ufeff"+rows.map(r=>r.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(";")).join("\r\n"),"text/csv");
  };
  async function load(region){
    const fetchJSON=async url=>{const r=await fetch(url);if(!r.ok)throw Error(r.status);return r.json();};
    const [pack,geo,parking,crtm]=await Promise.all([fetchJSON(region.datos),fetchJSON(region.limites),
      fetchJSON("datos/madrid-aparcamientos.json").catch(()=>null),
      fetchJSON("datos/crtm-zonas.json").catch(()=>null)]);
    regional=crtm;
    zones=pack.zonas;
    if(crtm)for(const [id,d] of Object.entries(zones))d.crtm=crtm.zonas[id];
    if(parking)for(const [id,items] of Object.entries(parking.zonas)){
      if(zones[id])zones[id].parking={items,fecha:parking.fecha};
    }
    for(const f of geo.features){
      const d=zones[f.properties[region.campo]];
      d.p=f.properties;
    }
    if(window.laboratorioMadrid){const next=window.laboratorioMadrid(districts.map(id=>zones[id].p.nombre),geo);lab.replaceWith(next);lab=next;}
    el("grid").hidden=false;
    map=L.map(el("map"),{attributionControl:false,scrollWheelZoom:false,zoomSnap:.25});
    group=L.geoJSON(geo,{onEachFeature(f,layer){
      const id=f.properties[region.campo];
      zones[id].layer=layer;layer.on("click",()=>{if(metric.value==="eleccion")choice.pick(id);else if(metric.value!=="od")show(id);else if(destOD&&districts.includes(id)){destOD.value=districts.indexOf(id);renderOD();}});
    }}).addTo(map);
    if(window.eleccionMadrid)choice=window.eleccionMadrid({districts,zones,el,metric});
    else metric.querySelector('option[value="eleccion"]')?.remove();
    zone.replaceChildren();
    Object.entries(zones).sort((a,b)=>a[1].p.nombre.localeCompare(b[1].p.nombre,"es"))
      .forEach(([id,d])=>zone.add(new Option(d.p.nombre,id)));
    show(region.inicio);
    el("msg").hidden=true;
  }
  document.getElementById("btn-movilidad").onclick=async()=>{
    for(const a of dialog.querySelectorAll('#mov-estudios a')){
      const url=new URL(a.href);
      url.searchParams.set('t',document.documentElement.dataset.tema==='claro'?'claro':'oscuro');
      a.href=url.href;
    }
    dialog.showModal();
    if(loading)return;
    el("area").textContent=madrid.nombre+" · Powered by CRTM";
    if(!map){
      loading=true;el("msg").textContent="Cargando zonas y series…";
      try{await load(madrid);}
      catch(e){
        map?.remove();map=null;el("grid").hidden=true;
        el("msg").textContent="No se ha podido cargar el estudio. Cierra y vuelve a abrir para reintentar.";
        console.error(e);
      }finally{loading=false;}
    }
    if(map && dialog.open){map.invalidateSize();
      if(choice&&new URLSearchParams(location.search).get("modo")==="eleccion")metric.value="eleccion";
      if(new URLSearchParams(location.search).get("modo")==="vias")metric.value="vias";
      if(new URLSearchParams(location.search).get("modo")==="sureste"){metric.value="sureste";el("stage").value=11;}
      if(new URLSearchParams(location.search).get("modo")==="simular"){metric.value="sureste";el("stage").value=12;}
      if(new URLSearchParams(location.search).get("modo")==="od")metric.value="od";
      if(metric.value==="eleccion"||metric.value==="od"||inRoads()||metric.value==="sureste")await roads();else fit();openChecks?.();}
  };
  if(new URLSearchParams(location.search).get("estudio")==="movilidad")
    document.getElementById("btn-movilidad").click();
})();
