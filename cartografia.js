// Adaptación del visor. Las geometrías originales se conservan para los servicios de datos.
const cartografia = (() => {
  const vacio = "Sin dato";
  const geologia = {
    "karst-1m":["karstificacion",{
      "Baja o casi nula":"#b9e3df","Media":"#25a4ac","Muy alta":"#6334ad"
    }],
    "arcillas-expansivas-1m":["riesgo_expansividad",{
      "sin arcillas (sustrato no arcilloso)":"#99c5d8","nulo a bajo":"#55b781",
      "bajo a moderado":"#ffdc62","moderado a alto":"#f48b38","alto a muy alto":"#d51e49"
    }],
    "permeabilidad-1m":["clase_permeabilidad",{
      "A-1":"#183a99","A-2":"#619aed","B-1":"#008779","B-2":"#65dcc4",
      "C-1":"#9952ac","C-2":"#d28cc6","C-3":"#f5c2df","D-1":"#e7b448","D-2":"#a67643"
    }],
    "geologia-1m":["eon_era",{
      "PROTEROZOICO":"#8a53b5","PROTEROZOICO-PALEOZOICO":"#cf82cc","PALEOZOICO":"#397ab5",
      "PALEOZOICO-MESOZOICO":"#64cee0","MESOZOICO":"#40b67b","MESOZOICO-CENOZOICO":"#bcda60","CENOZOICO":"#f2c351"
    }]
  };
  // Límites inferiores incluidos, superiores excluidos. Un cero sí es una medida.
  const provincias = {
    "valor-tasado":["valor",[1200,1600,2000,3000],"€/m²","Tasación libre · 2T 2026"],
    "precio-suelo":["precio_suelo_eur_m2",[100,150,200,300],"€/m²","Precio del suelo · 2T 2026"],
    "vivienda-protegida":["viviendas",[1,10,50,100],"viviendas","Vivienda protegida · calificaciones definitivas · jun 2026"],
    "parque-viviendas":["viviendas",[200000,400000,700000,1200000],"viviendas","Parque de viviendas · total 2025"],
    "demanda-calefaccion":["demanda_kwh_m2",[30,60,90,120],"kWh/m²·año"],
    "demanda-calef-vivienda":["demanda_kwh_viv",[3000,6000,9000,12000],"kWh/viv·año"],
    "superficie-media-vivienda":["sup_media_m2",[85,95,100,110],"m²"],
    "telecom-geografico":[null,[],"","Telecomunicaciones · disponibilidad de datos 2025"]
  };
  function preparar(c) {
    const geo=geologia[c.id], prov=provincias[c.id];
    if(!geo&&!prov)return;
    c.tipo="poligono";
    c.colorPorEscala=false;
    c.opacidad=geo ? .71 : .75;
    c.zoomMin=5;
    c.zoomMax=13;
    c.colorCampo=c.etiquetaCampo="clase_mapa";
    c.color="#8695a3";
    if(geo){
      c.colores={...geo[1]};
      if(c.id==="geologia-1m")c.label="Litología · color por eón o era · 1:1.000.000";
    }else{
      const [campo,cortes,unidad,titulo]=prov;
      if(titulo)c.label=titulo;
      c.campos={provincia:"provincia",periodo:"periodo",clase_mapa:"clase_mapa",...c.campos};
      c.etiquetas={...c.etiquetas,periodo:"Referencia",clase_mapa:"Clase del mapa"};
      if(campo&&titulo)c.etiquetas[campo]=campo==="valor"?"Tasación (€/m²)":campo==="viviendas"?"Viviendas":"Suelo (€/m²)";
      const colores=["#ffffb2","#fecc5c","#fd8d3c","#e43f32","#8b1241"];
      const numero=n=>n.toLocaleString("es-ES");
      c.colores={};
      if(!campo)c.colores["Con registro"]="#21bba7";
      else for(let i=0;i<=cortes.length;i++){
        const s=i===0?"< "+numero(cortes[0]):i===cortes.length?"≥ "+numero(cortes[i-1]):
          numero(cortes[i-1])+" – < "+numero(cortes[i]);
        c.colores[s+" "+unidad]=colores[i];
      }
    }
    c.colores[vacio]=c.color;
  }
  function clasificar(c,p){
    const geo=geologia[c.id];
    if(geo){
      let v=p[geo[0]];
      if(c.id==="karst-1m")v=({POCO:"Baja o casi nula",MEDIANAMENTE:"Media",MUY:"Muy alta"})[String(v).split(" ")[0]];
      return Object.hasOwn(c.colores,v)?v:vacio;
    }
    const [campo,cortes]=provincias[c.id];
    if(!campo)return p.anio?"Con registro":vacio;
    const valor=p[campo];
    return Number.isFinite(valor)?Object.keys(c.colores)[cortes.filter(n=>valor>=n).length]:vacio;
  }
  function unir(c,limites,original,serie){
    const clave=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().split(/[^a-z]+/).filter(Boolean).sort().join(" ");
    const filas=new Map();
    for(const f of original.features){
      const p=f.properties;
      const k=p.cprov||clave(p.provincia);
      if(filas.has(k))throw Error("Provincia repetida "+k);
      filas.set(k,p);
    }
    return {features:limites.features.map(f=>{
      const {codigo,provincia,ccaa}=f.properties;
      let p;
      if(serie)p={periodo:serie.periodo,[serie.campo]:serie.valores[codigo]??null};
      else if(c.id==="telecom-geografico")p={anio:filas.get(clave(provincia))?.anio??null};
      else p={...filas.get(codigo),periodo:"ERESEE 2020"};
      return {type:"Feature",geometry:f.geometry,properties:{...p,codigo,provincia,ccaa}};
    })};
  }
  let limites,series;
  async function leer(c,version){
    const cargar=async path=>{
      const r=await fetch(path+"?v="+version);
      if(!r.ok)throw Error(path+" "+r.status);
      return r.json();
    };
    limites ||= cargar("datos/gis-provincia.geojson").catch(e=>{limites=null;throw e});
    if(provincias[c.id][3]&&provincias[c.id][0]){
      series ||= cargar("datos/series_provinciales.json").catch(e=>{series=null;throw e});
      const [base,tabla]=await Promise.all([limites,series]);
      if(!tabla[c.id])throw Error(c.id);
      return JSON.stringify(unir(c,base,{features:[]},tabla[c.id]));
    }
    const [base,datos]=await Promise.all([limites,cargar(c.fichero)]);
    return JSON.stringify(unir(c,base,datos));
  }
  return {preparar,clasificar,leer,provincias,geologia};
})();
