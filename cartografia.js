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

// La clave se elige por significado, nunca por ser el primer número (ID, coordenada o fecha).
const lecturaMapa = (() => {
  const azul = ["#a9ebed","#51bfd3","#1785b2","#494aa7","#922680"];
  const saldo = ["#bc3e19","#fc9651","#ffeba3","#3cbdba","#006d87"];
  const clases = ["#008dc5","#ed7029","#17ab84","#9962cd","#d8ab17","#d33e75","#327148","#78624f","#4272dd","#d44029","#799328","#9c3d94"];
  const gris = "#8895a7";
  const nf = new Intl.NumberFormat("es-ES",{maximumSignificantDigits:6,useGrouping:"always"});
  const medidas = {
    "crtm-esm24":[
      ["saldo","Saldo",[-100000,-20000,20000,100000],"viajes/día",saldo,"Atraídos menos generados. En azul predominan los atraídos y en naranja los generados. El amarillo indica un saldo próximo a cero."],
      ["generados","Generados",[50000,150000,300000,450000],"viajes/día",azul,"Viajes diarios que genera la zona según el CRTM. Incluye todos los modos."],
      ["atraidos","Atraídos",[50000,150000,300000,450000],"viajes/día",azul,"Viajes diarios que atrae la zona según el CRTM. Incluye todos los modos."],
      ["ratio_ga","G/A",[.7,.95,1.05,1.5],"",saldo.slice().reverse(),"Generados divididos por atraídos. Por debajo de 1 la zona atrae más viajes de los que genera."],
      ["validas","Encuestas",[60,80,100,120],"válidas",azul,"Muestra final por zona tras la depuración. Suma 7.143 entrevistas."],
      ["error_pct","Error",[9,10,11,12],"%",azul,"Margen de error muestral publicado por zona al 95 % de confianza. No es el error de cada flujo."],
      ["realizacion_pct","Campo",[75,80,85,90],"%",azul,"Grado de realización sin sobremuestra antes de la depuración, según la tabla 5 de trabajo de campo."]
    ],
    "cnmc-capacidad-distribucion":[["cap_disponible_mw","Disponible",[.001,1,10,50],"MW"],["tension_kv","Tensión",[15,30,66,132],"kV"]],
    "cnmc-demanda-distribucion":[["cap_disponible_mw","Disponible",[.001,1,10,50],"MW"],["tension_kv","Tensión",[15,30,66,132],"kV"]],
    "aemet-estaciones":[["temperatura_c","Temperatura",[0,10,20,30],"°C",["#6857cf","#168ac6","#33bbaa","#f5b52b","#dd4326"]]],
    "prtr-emisiones-electricas":[["co2_ton","CO₂ declarado",[10000,100000,500000,1000000],"t"]],
    "nucleos":[["poblacion","Población",[100,1000,10000,100000],"hab."]],
    "incendios-effis":[["hectareas","Superficie",[10,100,500,1000],"ha"]],
    "dana-variacion":[["variacion_pct","Variación de pernoctaciones del 29 al 30 de octubre",[-10,-2,2,10],"%",saldo]],
    "dana-diferencia":[["diferencia","Cambio de pernoctaciones del 29 al 30 de octubre",[-1000,-100,100,1000],"",saldo]]
  };
  const preferidos = {
    "l400":"circuits","l220":"circuits","demarcaciones":"nom_demar","interelec":"pais_vecino",
    "gas-interconexiones":"pais_vecino","h2red":"estado_pci","regas":"importacion_mes_gwh",
    "gasalm":"titular","petrolifero":"capacidad_km3","refinerias":"capacidad_crudo_kt",
    "agua-conducciones":"usage","irewater-nuts2":"grado_cobertura_str_pct","edar":"capacidad",
    "pistas-aeropuerto":"Distancia_max","generacion-electrica-provincia":"total_gwh",
    "conducciones-combustible":"longitud_medida_km","denominaciones-origen":"tipo",
    "carreteras":"Tipo_de_via","ciclismo-madrid":"clase_etiqueta","puertos":"Actividad_portuaria",
    "terminales-puerto":"Tipo_terminal","terminales-aero":"Cap_total","intermodales":"Clase_terminal_fp",
    "dana-viajes":"VIAJES","estaciones-cercanias":"nucleo","dgt-incidencias":"tipo",
    "dana-tramos-cortados":"SENTIDO","ferris-ign":"destino","aeropuertos-evaluacion":"fase_end",
    "miteco-agua-masas-aguasub-2005":"riesgo_ue","miteco-agua-masas-aguaspf-a":"categ_id",
    "miteco-ea-ca-red-seguimiento-cont-atm":"monitoring","vertidos":"masa",
    "fallas-qafi":"actividad","humedales":"area_ha","puentes-rce":"tipo","aforos":"tipo",
    "caminos-santiago":"agrupacion","cimas-ign":"cota_m","dpmt":"tipo_linea",
    "recarga-vehiculos":"tipo_de_carga","flota-espanola":"modalidad_pesca",
    "ganado-pac-madrid":"NM_TOTAL_CABEZAS","clases-agrologicas-madrid":"DS_CLASE1",
    "vegetacion-madrid-1998":"DS_DESCRIP","calidad-paisaje-madrid":"IT_CAL_TOTAL",
    "fragilidad-paisaje-madrid":"IT_FRAGILID","censo-vertidos":"volumen_anual",
    "movimientos-terreno":"tipo_movimiento","lugares-interes-geologico":"interes_principal",
    "fosas-guerra-civil":"senalizada","dgt-zbe":"estado","dgt-radares":"tipo",
    "aemet-municipios":"variables","aemet-playas":"uv_max","opensky-vuelos":"baro_altitud_m",
    "hermes-prevista-pasajeros":"Pasajeros","hermes-prevista-mercancias":"Mercancias",
    "hermes-prevista-operaciones":"Operaciones","hermes-afir-puntos":"pot_grupo",
    "hermes-inversion-mensual":"Inv_carreteras","hermes-obras-curso":"presupuesto_vigente",
    "miteco-agua-estado-masas-aguaspf-2027-a-qui":"est_qu_desc",
    "miteco-agua-esttrofico-no3-aguasup-2023":"eutrofia",
    "miteco-agua-redcontrol-no3-aguasup-2023":"activo",
    "miteco-agua-masas-aguasub-nbec-2027":"estcudesc"
  };
  const campos = ("est_global esteco_nom estcu_nom valoracion media_2023 eutrofia R_cumple R_rango Estado Total Presupuesto Coste_total " +
    "installed_capacity_mw potencia_mw tension_kv energy_gwh temperatura poblacion frp_mw longitud_km longitud_m superficie_m2 " +
    "ive ivso re_total rs_total cr_f9d cr_f9ds cr_f9s cr_f9v fp_f9d fp_f9ds gasoil_f9d gasoil_f9s gasoil_f9v num_hab_zi " +
    "lden ln ld le traffic naturalidad naturldad categoria clase tipo tipologia estado tipo_afecc desc_lito condicion riesgo_cu " +
    "est_cu_desc horizonte horizon amt_nm_altitud cota_m cota_z cota cota_z_m altitud altitud_m alturapres potencia_t caudalmaxt " +
    "num_edar_total sup_km2 area_ha area_km2 superf_km2 areakm2 superf_ha area_sub area_cmspf area_masa superficie sup_m2 NM_AREA_HA " +
    "long_km long_rio longitud_ap prof z_mdt5ign z_restituc num_perfil agl_numhab TENT_Corredor TENT_Tipo TENT_red_basica " +
    "TENT_Tipo_RED TENT Titular TWR CORRIDOR PAS_NETWORK PORT_TYPE TYPE Longitud Longitud_AUX POPULATION " +
    "organismo demarcacion operador operador_red red carretera via Carril actividad situacion Modalidad tecnologia tipo_via " +
    "tipo_zsen ztype sit_admin w_evolution evolucion tipo_zona dh dm hipotesis clase_etiqueta tipologia agrupacion jerarquia " +
    "cordillera cuenca sector clima zona_cultivo bando direccion_isla_nombre nucleo HIDROGENO Hidrogeno").split(" ");
  const nombres = {circuits:"Número de circuitos",nom_demar:"Demarcación",installed_capacity_mw:"Potencia instalada (MW)",
    energy_gwh:"Energía (GWh)",tension_kv:"Tensión (kV)",R_cumple:"Cumplimiento AFIR",pot_grupo:"Potencia del grupo",
    variables:"Variables con predicción",uv_max:"Índice UV máximo",est_global:"Estado global",esteco_nom:"Estado ecológico",
    est_qu_desc:"Estado químico",estcudesc:"Estado cuantitativo",IT_CAL_TOTAL:"Calidad del paisaje",IT_FRAGILID:"Fragilidad",
    NM_TOTAL_CABEZAS:"Cabezas de ganado",DS_CLASE1:"Clase agrológica",DS_DESCRIP:"Vegetación",total_gwh:"Generación (GWh)",
    cap_disponible_mw:"Capacidad disponible (MW)",baro_altitud_m:"Altitud barométrica (m)",n_tubos:"Tubos",
    lden:"Ruido día, tarde y noche (dB)",ld:"Ruido diurno (dB)",le:"Ruido vespertino (dB)",ln:"Ruido nocturno (dB)",
    sup_km2:"Superficie (km²)",superf_km2:"Superficie (km²)",area_ha:"Superficie (ha)",superficie_m2:"Superficie (m²)",
    longitud_m:"Longitud (m)",longitud_km:"Longitud (km)",long_km:"Longitud (km)",Tipo_de_via:"Tipo de vía",
    media_2023:"Concentración media en 2023",num_hab_zi:"Población en zona inundable",amt_nm_altitud:"Altitud",
    ive:"Índice de vulnerabilidad ecológica",ivso:"Índice de vulnerabilidad socioeconómica"};
  const numero = v => typeof v==="number" ? (Number.isFinite(v)?v:null) :
    typeof v==="string" && /^-?\d+(?:[.,]\d+)?$/.test(v.trim()) ? Number(v.replace(",",".")) : null;
  const texto = v => v==null || typeof v==="object" ? "" : String(v).trim();
  // Magnitudes cartográficas de reserva. No se escriben en las propiedades de la fuente.
  function geometria(c,fs){
    const rad=Math.PI/180,R=6371.0088;
    const linea=pts=>{
      let km=0;
      for(let i=1;i<pts.length;i++){
        const [x,y]=pts[i-1],[u,v]=pts[i];
        const h=Math.sin((v-y)*rad/2)**2+Math.cos(y*rad)*Math.cos(v*rad)*Math.sin((u-x)*rad/2)**2;
        km+=2*R*Math.asin(Math.sqrt(Math.min(1,h)));
      }
      return km;
    };
    const anillo=pts=>{
      let a=0;
      for(let i=1;i<pts.length;i++){
        const [x,y]=pts[i-1],[u,v]=pts[i];
        a+=(u-x)*rad*(Math.sin(y*rad)+Math.sin(v*rad));
      }
      return Math.abs(a)*R*R/2;
    };
    const poligono=r=>Math.max(0,anillo(r[0])-r.slice(1).reduce((a,p)=>a+anillo(p),0));
    const punto=c.tipo==="punto", area=c.tipo==="poligono";
    const medidas=new WeakMap(),celdas=new Map();
    for(const {geometry:g,properties:p} of fs){
      if(!p||!g?.coordinates?.length)continue;
      if(punto){
        const [x,y]=g.type==="MultiPoint"?g.coordinates[0]:g.coordinates;
        const celda=Math.floor(x*10)+","+Math.floor(y*10);
        celdas.set(celda,1+(celdas.get(celda)||0));
        medidas.set(p,celda);
      }else if(g.type.endsWith(area?"Polygon":"LineString")){
        const partes=g.type.startsWith("Multi")?g.coordinates:[g.coordinates];
        const v=partes.reduce((s,t)=>s+(area?poligono(t):linea(t)),0);
        medidas.set(p,Number(v.toPrecision(5)));
      }
    }
    const titulo=punto?"Registros por celda":area?"Superficie aproximada (km²)":"Longitud aproximada (km)";
    c.tema={campo:punto?"recuento_celda":area?"area_mapa":"longitud_mapa",titulo,paleta:azul,
      cortes:punto?[2,5,20,100]:area?[.1,1,10,100]:[.1,1,5,20],unidad:punto?"":area?"km²":"km",
      valor:p=>punto?celdas.get(medidas.get(p)):medidas.get(p),
      nota:punto?"El color cuenta registros cargados en cada celda de 0,1° de latitud y longitud. No mide la intensidad del fenómeno.":
        titulo+" calculada sobre la geometría del visor. La simplificación de los límites afecta al resultado."};
  }
  function tratar(c,fs){
    if(c.id==="dana-diferencia" || c.id==="dana-variacion")for(const {properties:p} of fs){
      const a=numero(p.Pernocta_20241029),b=numero(p.Pernocta_20241030);
      p.diferencia=a==null||b==null?null:b-a;
      p.variacion_pct=p.diferencia==null||!a?null:Math.round(10000*p.diferencia/a)/100;
    }
    const opciones=medidas[c.id];
    if(opciones){
      const [campo,titulo,cortes,unidad,paleta=azul,nota]=opciones.find(x=>x[0]===c.metrica)||opciones[0];
      c.tema={campo,titulo,cortes,unidad,paleta,nota,opciones};
      return;
    }
    if(c.escala && (!c.colorCampo || c.id==="sismos")){
      c.colorPorEscala=true;
      if(c.id==="sismos") delete c.colorCampo;
    }
    if(c.id!=="demarcaciones" && (c.colorCampo || c.colorPorEscala || c.rampa))return;
    c.tema=null;
    if(!fs.length || c.soloTabla)return;
    const claves = new Set();
    for(let i=0;i<fs.length;i+=Math.max(1,Math.floor(fs.length/120)))for(const k of Object.keys(fs[i].properties||{}))claves.add(k);
    const preferido=preferidos[c.id];
    for(const campo of new Set([preferido,...campos])){
      if(!claves.has(campo))continue;
      const valores=new Map();
      for(const f of fs){
        const s=texto(f.properties?.[campo]);
        if(s)valores.set(s,(valores.get(s)||0)+1);
      }
      if(valores.size<2 && (!valores.size||campo!==preferido))continue;
      const keys=[...valores.keys()];
      const titulo=nombres[campo]||c.etiquetas?.[campo]||campo.replaceAll("_"," ");
      if(keys.every(k=>numero(k)!=null) && !/^(?:CORRIDOR|TYPE|PORT_TYPE|PAS_NETWORK|tipo|categoria|clase|estado|red|carretera|via)$/i.test(campo)){
        const frecuencias=new Map();
        for(const [k,n] of valores)frecuencias.set(numero(k),(frecuencias.get(numero(k))||0)+n);
        const ord=[...frecuencias.keys()].sort((a,b)=>a-b);
        const cortes=[];
        let total=0;
        for(const v of valores.values())total+=v;
        let n=0;
        for(let i=0;i<ord.length-1;i++){
          // Cuantiles de los objetos cargados. Los empates no dividen una misma clase.
          n+=frecuencias.get(ord[i]);
          if(ord.length<=5||n>=total*(cortes.length+1)/5)cortes.push(ord[i+1]);
          if(cortes.length===4)break;
        }
        c.tema={campo,titulo,cortes,paleta:azul,unidad:"",min:ord[0],auto:true};
      }else{
        if(keys.length>100 && !preferido)continue;
        const top=keys.sort((a,b)=>valores.get(b)-valores.get(a)||a.localeCompare(b,"es")).slice(0,12);
        c.tema={campo,titulo,tabla:new Map(top.map((k,i)=>[k,clases[i]])),otros:keys.length>12};
      }
      return;
    }
    if(["punto","poligono","linea"].includes(c.tipo))geometria(c,fs);
  }
  function clase(t,p){
    if(t.tabla){
      const s=texto(p?.[t.campo]);
      return !s?gris:t.tabla.get(s)||"#627993";
    }
    const n=numero(t.valor?t.valor(p):p?.[t.campo]);
    if(n===null)return gris;
    let i=0;
    while(i<t.cortes.length && n>=t.cortes[i])i++;
    return t.paleta[i];
  }
  function filas(t,fs){
    const cuenta=new Map();
    for(const f of fs){const col=clase(t,f.properties);cuenta.set(col,(cuenta.get(col)||0)+1)}
    const items=t.tabla ? [...t.tabla] : t.paleta.slice(0,t.cortes.length+1).map((col,i)=>{
      const a=t.cortes[i-1],b=t.cortes[i];
      const s=a==null?(b==null?nf.format(t.min):"< "+nf.format(b)):b==null?"≥ "+nf.format(a):nf.format(a)+" – < "+nf.format(b);
      return [s+(t.unidad?" "+t.unidad:""),col];
    });
    if(t.otros)items.push(["Otras categorías","#627993"]);
    items.push(["Sin dato",gris]);
    return items.map(([lab,col])=>({lab,col,n:cuenta.get(col)})).filter(x=>x.n);
  }
  return {tratar,clase,filas,gris,nombres,numero};
})();
