function avisarCopia(c,fecha){
  if(Date.now()-(c.__ultimoAvisoCopia||0)<5000)return;
  c.__ultimoAvisoCopia=Date.now();
  avisoZoom(c.label+" · copia de las "+new Date(fecha).toLocaleTimeString("es-ES"));
}
let inventarioReservas;
async function textoConCopia(c,url,t,signal){
  try{
    const texto=await identidadCapas.conCopia(url,()=>cargaVisor.texto(url,t,signal),signal,fecha=>avisarCopia(c,fecha));
    c.__origenAlternativo=null;
    return texto;
  }catch(error){
    if(signal.aborted||!c.fichero?.endsWith(".geojson")||url.split("?")[0]!==c.fichero)throw error;
    inventarioReservas??=fetch("datos/respaldos-locales.json?v="+VER_DATOS,{cache:"no-cache",signal:AbortSignal.timeout(6000)})
      .then(r=>r.ok?r.json():Promise.reject(Error("Sin inventario")))
      .catch(()=>{inventarioReservas=null;return null;});
    const manifest=await inventarioReservas;
    if(manifest?.version!==VER_DATOS||!Array.isArray(manifest.respaldos))throw error;
    const copia=await identidadCapas.sustituir(c.fichero,manifest.respaldos,
      ruta=>cargaVisor.texto(ruta+"?v="+VER_DATOS,t,signal),signal);
    if(!copia)throw error;
    c.__origenAlternativo=copia.ruta;
    avisoZoom(c.label+" · copia verificada de "+manifest.fecha+" · "+copia.ruta);
    return copia.texto;
  }
}
/* ------------------------- turnos de descarga -------------------------
   Encender las 99 capas lanzaba 250 peticiones en el mismo tick: el navegador parseaba varios
   megas de GeoJSON a la vez y el mapa dejaba de responder durante la carga (medido: >16 s con el
   hilo principal a pleno). Seis descargas simultáneas bastan para saturar una conexión normal y
   dejan respirar al hilo entre parseo y parseo. */
const maxDescargas = () => MOVIL ? 3 : 6;
// Una petición cancelada sale de la cola sin esperar a los proveedores lentos.
// El turno activo se libera al terminar la tarea, incluso si falla.
function crearTurnos(limite) {
  const pendientes = new Set();
  let activas = 0;
  function avanzar() {
    while (activas < limite() && pendientes.size) {
      const trabajo = pendientes.values().next().value;
      pendientes.delete(trabajo);
      activas++;
      trabajo();
    }
  }
  return function conTurno(fn, signal) {
    return new Promise((resolve, reject) => {
      function cancelar() {
        pendientes.delete(ejecutar);
        reject(signal.reason);
      }
      async function ejecutar() {
        signal?.removeEventListener("abort", cancelar);
        try {
          await Promise.resolve();
          signal?.throwIfAborted();
          resolve(await fn());
        } catch (e) {
          reject(e);
        } finally {
          activas--;
          avanzar();
        }
      }
      if (signal?.aborted) return cancelar();
      pendientes.add(ejecutar);
      signal?.addEventListener("abort", cancelar, {once:true});
      avanzar();
    });
  };
}
const conTurno = crearTurnos(maxDescargas);

function partesEnVista(c, caja) {
  const o = caja.getWest(), s = caja.getSouth(), e = caja.getEast(), n = caja.getNorth();
  return (c.__idx.partes || []).filter(p => {
    const b = p.bbox;
    return !b || (b[2] >= o && b[0] <= e && b[3] >= s && b[1] <= n);
  }).sort((a, b) => b.n - a.n);
}

// Un trabajo en cola puede quedar obsoleto antes de conseguir su turno.
function descargarCapaEnTurno(c, nombre, fn) {
  const signal = c.__peticion.signal;
  return cargaVisor.seguir(nombre, t => conTurno(async () => {
    signal.throwIfAborted();
    const resultado = await panelesVisor.limitado(s => fn(t,s),90000,signal);
    signal.throwIfAborted();
    return resultado;
  }, signal));
}

function pedirParte(c, p) {
  if (c.__pedidas[p.slug]) return c.__pedidas[p.slug];
  const pedidas = c.__pedidas;
  const estimacion = Number(p.bytes) || (p.n || 1)*(BYTES_OBJETO[c.tipo]||400);
  if(PESO+estimacion>PRESUPUESTO){
    c.__limitadas.add(p.slug);
    return Promise.resolve([]);
  }
  c.__limitadas.delete(p.slug);
  PESO+=estimacion;
  let reservado=true;
  const liberar=()=>{if(reservado){PESO=Math.max(0,PESO-estimacion);reservado=false;}};
  pedidas[p.slug] = descargarCapaEnTurno(c, c.label + " · " + (p.etiqueta || p.slug), async (t, signal) => {
      const url=c.carpeta + "/" + p.fichero + "?v=" + VER_DATOS;
      const texto=await identidadCapas.conCopia(url,async()=>p.fichero.endsWith(".gz") ? await capasLocales.leerParte(await fetch(url,{signal})) : await cargaVisor.texto(url,t,signal),signal,fecha=>avisarCopia(c,fecha));
      if (signal.aborted || pedidas!==c.__pedidas) return [];
      liberar();
      if(PESO+texto.length>PRESUPUESTO){
        c.__limitadas.add(p.slug);
        delete pedidas[p.slug];
        return [];
      }
      const gj = JSON.parse(texto);
      if(!Array.isArray(gj.features)) throw Error("GeoJSON inválido");
      if(c.unirMunicipio)gj.features=gj.features.map(f=>c.unirMunicipio(f,c.__serie));
      c.__fallos.delete(p.slug);
      sumarReal(c, texto.length);
      if (p.bbox) {   // caja acumulada de lo descargado: decide si la capa sigue en la vista
        const b = c.__bbox;
        c.__bbox = b ? [Math.min(b[0], p.bbox[0]), Math.min(b[1], p.bbox[1]),
                       Math.max(b[2], p.bbox[2]), Math.max(b[3], p.bbox[3])] : p.bbox.slice();
      }
      return gj.features || [];
    })
    .catch(e => {
      delete pedidas[p.slug];
      if(e.name!=="AbortError" && pedidas===c.__pedidas)c.__fallos.add(p.slug);
      if (e.name !== "AbortError") console.warn("trozo no disponible:", c.id, p.fichero, e.message);
      return [];
    }).finally(liberar);
  return c.__pedidas[p.slug];
}

async function cargarPartes(c, lista) {
  const signal = c.__peticion.signal;
  // Redibujar cuesta: con 37.000 puntos cada repintado se nota, asi que los trozos se acumulan
  // y se pinta como mucho cada 200 ms, y siempre al final.
  let turno = null;
  const pintarPronto = () => {
    if (turno) return;
    turno = setTimeout(() => { turno = null; if (!signal.aborted) dibujarPartes(c); }, 200);
  };
  for (let i = 0; i < lista.length; i += PARTES_A_LA_VEZ) {
    if (signal.aborted) return;
    const lote = lista.slice(i, i + PARTES_A_LA_VEZ).filter(p => !c.__pedidas[p.slug]);
    const res = await Promise.all(lote.map(p => pedirParte(c, p)));
    if (signal.aborted) return;
    let nuevas = 0;
    res.forEach(fs => {
      if (!fs.length) return;
      c.__feats = c.__feats.concat(fs);
      indexar(c, fs);
      nuevas += 1;
    });
    if (nuevas) pintarPronto();
  }
  if (turno) { clearTimeout(turno); turno = null; }
  dibujarPartes(c);
}

/* Repinta una capa partida: mismo camino que `dibujarVector`, pero la fuente es la union de
   los trozos ya descargados, filtrada por el selector de comunidad si lo tiene. */
function dibujarPartes(c) {
  const campo = c.filtroCampo ? c.filtroCampo.campo : null;
  const sub = (campo && FILTRO.valor && FILTRO.valor !== "*")
    ? c.__feats.filter(f => String((f.properties || {})[campo]) === FILTRO.valor)
    : c.__feats;
  c.__error=c.__limitadas?.size?"Falta memoria para "+c.__limitadas.size+" bloques. Libera capas y reintenta.":
      c.__fallos?.size?"Faltan "+c.__fallos.size+" bloques de datos. Reintenta la carga.":null;
  if(!c.serieMunicipal)lecturaMapa.tratar(c,sub);
  if(c.tema && c.__marcas){
    c.__marcas.forEach(m=>capas[c.id].removeLayer(m));
    c.__marcas=null;
  }
  datos[c.id] = sub;
  conteo[c.id] = sub.length;
  refrescarDossierPunto();
  /* Al final de la cola, no aquí: `pintarVector` de una capa grande monta miles de objetos y
     congela el hilo; la cola los reparte en trozos de 8 ms. */
  if (c.tipo === "punto") { c.__nivel = undefined; c.__vista = c.__zonaGrupos = null; }
  else {
    c.__claveVista = null; c.__pintadoEn = null;
    if(!sub.length)dibujarVector(c,[]);
  }
  encolarPintado();
  const el = document.getElementById("n-" + c.id);
  if(el){
    el.textContent=c.__error?(sub.length?"Parcial":"Error"):nf(sub.length);
    el.dataset.estado=c.__error?(sub.length?"partial":"error"):sub.length?"loaded":"empty";
    el.title=c.__error||"";
  }
  actualizarLeyenda();
  estado();
}

async function cargarPartesAlEntrar(c) {
  const rot = document.getElementById("n-" + c.id);
  if (rot) rot.innerHTML = '<i class="spin"></i>';
  const peticion = c.__peticion;
  try {
    const resultado = await descargarCapaEnTurno(c, c.label + " · índice", async (t, signal) =>{
      let valores;
      const idx=JSON.parse(await textoConCopia(c,c.carpeta + "/index.json?v=" + VER_DATOS,t,signal));
      if(c.serieMunicipal){
        const serie=JSON.parse(await textoConCopia(c,"datos/indicadores/"+c.serieMunicipal+".json?v="+VER_DATOS,t,signal));
        if(!serie.datos||!Object.keys(serie.datos).length)throw Error("Serie sin valores");
        signal.throwIfAborted();
        valores=serie.datos;
        if(c.soloMadrid)idx.partes=idx.partes.filter(p=>p.slug==="28");
        idx.total=idx.partes.reduce((n,p)=>n+p.n,0);
      }
      return {idx, valores};
    });
    if (peticion.signal.aborted || peticion !== c.__peticion) return;
    c.__idx = resultado.idx;
    c.__serie = resultado.valores;
  } catch (e) {
    if (peticion !== c.__peticion || peticion.signal.aborted || e.name === "AbortError") return;
    console.warn("capa partida sin indice:", c.id, e.message);
    if (rot) rot.textContent = "Error";
    c.__cargada = false;
    c.__error="Índice no disponible. Desactiva y vuelve a activar la capa.";
    cerrarCarga(c);
    actualizarLeyenda();
    return;
  }
  if (!Array.isArray(c.__idx?.partes)) {
    c.__error="Índice de bloques no válido.";
    c.__cargada=false;
    cerrarCarga(c); marcarFila(c); actualizarLeyenda(); return;
  }
  c.__feats = [];
  c.__pedidas = {};
  c.__fallos = new Set();
  c.__limitadas = new Set();
  c.__bbox = null;
  conteo[c.id] = c.__idx.total || 0;
  const fila = document.querySelector('[data-fila="' + c.id + '"]');
  if (fila) fila.classList.add("activa");
  pintarFiltro();
  // Con una comunidad elegida se pide solo esa; si no, los trozos que cortan la vista.
  let lista = [];
  if (c.filtroCampo && FILTRO.valor && FILTRO.valor !== "*") {
    lista = (c.__idx.partes || []).filter(p => String(p.etiqueta) === FILTRO.valor);
  }
  if (!lista.length) lista = partesEnVista(c, mapa.getBounds().pad(0.25));
  // Sin intersección se espera al próximo movimiento del mapa.
  // Una capa que NO se dibuja por debajo de su zoom no se descarga: los nucleos son 8,7 MB y a
  // zoom de pais no se pintan. Ojo: eso es `ocultaHasta`, no `zoomMin` — por debajo de `zoomMin`
  // la capa se atenua pero se pinta, asi que sus datos hacen falta igual.
  if (c.ocultaHasta && mapa.getZoom() < c.ocultaHasta) {
    const el = document.getElementById("n-" + c.id);
    if (el) el.textContent = nf(c.__idx.total || 0);
    c.__dormida = true;
    cerrarCarga(c);
    return;
  }
  const signal = c.__peticion.signal;
  await cargarPartes(c, lista);
  if (signal.aborted) return;
  cerrarCarga(c);
  estado();
  actualizarLeyenda();
}

/* Indice del buscador: nombre + coordenadas. Sirve para cualquier capa, tambien para las
   partidas: cada trozo que llega se indexa al vuelo. */
function indexar(c, feats) {
  for (const f of feats) {
    const p = f.properties || {};
    const nom = p.nombre || p.name || p.Nombre || p.Nombre_terminal || p.Rotulo ||
                p.Direccion || p.Carretera;
    if (!nom) continue;
    let arr = puntoDe(f.geometry);
    if (!arr) {
      const g = f.geometry || {};
      if (g.type === "LineString" && g.coordinates.length) arr = g.coordinates[0];
    }
    if (!arr) continue;
    INDICE.push({ nombre: String(nom), alias: p.nombre_norm || null,
                  lat: arr[1], lng: arr[0], capa: c.id, props: p });
  }
}

// Una consulta por servicio al encender varias capas juntas. Fijar TIME evita
// mezclar dos pasadas del satélite al mover el mapa.
const consultasWms = new Map();
async function fechaWms(c) {
  // GeoMet completo ocupa decenas de MB. Pedir solo la ficha de esta variable.
  const url = c.url+"?service=WMS&request=GetCapabilities"+(c.unidadModelo?"&layer="+encodeURIComponent(c.wmsCapa):"");
  if (!consultasWms.has(url)) {
    const peticion = fetch(url, {signal:AbortSignal.timeout(15000)})
      .then(r=>{if(!r.ok) throw Error(r.status); return r.text()})
      .then(xml=>new DOMParser().parseFromString(xml,"application/xml"))
      .finally(()=>consultasWms.delete(url));
    consultasWms.set(url,peticion);
  }
  const doc = await consultasWms.get(url);
  const nombre = [...doc.querySelectorAll("Layer > Name")].find(n=>n.textContent===c.wmsCapa);
  const fecha = nombre?.parentElement.querySelector('Dimension[name="time"]')?.getAttribute("default");
  if (!Number.isFinite(Date.parse(fecha))) throw Error("Fecha WMS desconocida");
  const salida = nombre.parentElement.querySelector('Dimension[name="reference_time"]')?.getAttribute("default");
  const params = {time:fecha};
  if (c.unidadModelo && Number.isFinite(Date.parse(salida))) params.dim_reference_time=salida;
  return params;
}

function cargar(c) {
  if (c.coleccion || c.tipo==="tm") return;
  if (c.__cargada || c.__cargando) return;
  /* Fuera de su banda de zoom no se descarga NADA: el detalle urbano no se baja a zoom de país y
     una capa nacional no se baja por encima de su techo (a zoom de calle sólo se vería un trozo
     de polígono con cuatro atributos que ya no dicen nada). */
  const fuera = fueraDeBanda(c, mapa.getZoom());
  if (fuera) {
    c.__dormida = fuera === "baja";
    c.__alta = fuera === "alta";
    marcarFila(c); estado(); return;
  }
  c.__alta = false;
  /* Presupuesto del aparato: si no cabe, primero se suelta lo que no se ve; si aun así no cabe,
     la capa se aparca entera (nunca a medias) y su fila lo dice. */
  if (PESO + coste(c) > PRESUPUESTO) {
    ajustarMemoria(coste(c));
    if (PESO + coste(c) > PRESUPUESTO) {
      c.__aparcada = true; marcarFila(c); estado(); return;
    }
  }
  c.__error=null;
  c.__cargada = true;
  c.__cargando = true;
  const badge=document.getElementById("n-"+c.id);
  if(badge){badge.dataset.estado="loading";badge.setAttribute("aria-busy","true");}
  c.__peticion = new AbortController();
  c.__dormida = false; c.__aparcada = false;
  reservar(c);
  /* El resumen (50-100 KB, precalculado por `scripts/resumen_puntos.py`) se pide a la vez que el
     fichero completo: mientras el GeoJSON viaja y se parsea, el mapa ya enseña las burbujas
     nacionales con las cifras reales. */
  if (!c.soloTabla && c.tipo === "punto" && coste(c) > 1024 * 1024) pedirResumen(c);
  // Capas ráster (teselas ya dibujadas): no hay GeoJSON que descargar.
  if (c.tipo === "xyz") {
    cerrarCarga(c);
    if (!mapa.getPane("rasterPane")) {
      const pn = mapa.createPane("rasterPane");
      pn.style.zIndex = 250;          // encima del mapa base, debajo de los datos vectoriales
      pn.style.pointerEvents = "none";
    }
    const montar = (plantilla, extra) => {
      const capa = L.tileLayer(plantilla, Object.assign({
        pane: "rasterPane",           // fuera del tile-pane: no hereda el filtro del tema
        maxZoom: 19, opacity: c.opacidad != null ? c.opacidad : 1,
        attribution: c.atribucion || "", zIndex: c.zIndex != null ? c.zIndex : 350
      }, extra || {}));
      identidadCapas.teselas(capa,fecha=>avisarCopia(c,fecha));
      cargaVisor.teselas(capa, c.label);
      capas[c.id].addLayer(capa);
      const el = document.getElementById("n-" + c.id);
      if (el) el.textContent = c.fechaDato ? "imagen " + c.fechaDato : "teselas";
      conteo[c.id] = 0;
    };
    // Capa con `fichero` de estado (datos/<x>.json): el refresco escribió ahí la fecha vigente de la
    // imagen, el eje TMS y los límites. Sin estado se pinta la plantilla tal cual.
    if (c.fichero) {
      cargaVisor.seguir(c.label, () => panelesVisor.json(c.fichero))
      .then(j => {
        if (!c.__encendida) return;
        c.fechaDato = (j.fecha || "").slice(0, 10);
        montar(c.plantilla.replace("{fecha}", j.fecha_api), {
          tms: !!j.tms, minZoom: j.zoom_min, maxNativeZoom: j.zoom_max ?? 18,
          bounds: Array.isArray(j.limites)
            ? L.latLngBounds([j.limites[2], j.limites[1]], [j.limites[0], j.limites[3]]) : null
        });
        const el = document.getElementById("n-" + c.id);
        if (el) el.textContent = "imagen " + c.fechaDato;
      }).catch(() => { if (c.__encendida) montar(c.plantilla, null); });
      return;
    }
    montar(c.plantilla, null);
    return;
  }
  if (c.tipo === "wms") {
    cerrarCarga(c);
    if(c.id==="dana-redes"){
      const rot=document.getElementById("n-"+c.id);
      if(rot)rot.textContent="Sin datos";
      return;
    }
    if(c.servicioArcgis && !simbolosHermes && !pidiendoSimbolos){
      pidiendoSimbolos=fetch("datos/leyendas-hermes.json?v="+VER_DATOS)
        .then(r=>r.json()).then(d=>{simbolosHermes=d.capas;actualizarLeyenda()})
        .catch(()=>{pidiendoSimbolos=null});
    }
    if (!mapa.getPane("wmsPane")) {
      const pane = mapa.createPane("wmsPane");
      pane.style.zIndex = 320;
      pane.style.pointerEvents = "none";
      pane.style.opacity = Number($("#op").value)/100;
    }
    const capa = c.servicioArcgis ? new TeselasArcgis(null, {
      pane:"wmsPane", maxZoom:19, updateWhenZooming:false, servicio:c.servicioArcgis, arcgisCapa:c.arcgisCapa, id:c.id,
      // La pirámide local empieza en z6. Las celdas vacías se omiten en disco.
      minNativeZoom: TESELAS_HERMES.has(c.id) ? 6 : 5,
      errorTileUrl: L.Util.emptyImageUrl,
      opacity: c.opacidad != null ? c.opacidad : 1, attribution: c.atribucion || "",
      zIndex: c.zIndex != null ? c.zIndex : 350
    }) : L.tileLayer.wms(c.url, {
      pane:"wmsPane", maxZoom:19, updateWhenZooming:false,
      maxNativeZoom: c.zoomNativo ?? 19,
      layers: c.wmsCapa,
      format: c.formato || "image/png",
      transparent: true,
      version: c.version || "1.1.1",
      // 1.1.1 usa SRS, 1.3.0 usa CRS; Leaflet elige segun la version.
      // `crs3857`: el Catastro devuelve la tesela VACIA en 4326/CRS:84 y solo dibuja en EPSG:3857.
      crs: c.crs3857 ? L.CRS.EPSG3857 : L.CRS.EPSG4326,
      styles: "",
      opacity: c.opacidad != null ? c.opacidad : 1,
      attribution: c.atribucion || "",
      // Estos servicios NO soportan EPSG:3857 (el que usa el mapa): hay que pedirles el bbox
      // en 4326 o devuelven una excepcion XML disfrazada de imagen. CRS:84 == 4326.
      uppercase: true,
      zIndex: c.zIndex != null ? c.zIndex : 350
    });
    let aciertos=0, fallos=0;
    capa.on("loading",()=>{aciertos=fallos=0});
    capa.on("tileload",()=>aciertos++);
    capa.on("tileerror",()=>fallos++);
    capa.on("load",()=>{
      if(!c.__encendida || (c.servicioArcgis && mapa.getZoom()<=9))return;
      c.__error=!aciertos&&fallos?"La fuente no ha entregado teselas para esta vista. Prueba otro zoom o vuelve a activar la capa.":null;
      actualizarLeyenda();
    });
    identidadCapas.teselas(capa,fecha=>avisarCopia(c,fecha));
    cargaVisor.teselas(capa, c.label);
    const el = document.getElementById("n-" + c.id);
    if (c.tiempoWms) {
      c.fechaWms = null;
      const consulta = c.consultaWms = fechaWms(c);
      consulta.then(params=>{
        if (!c.__encendida || !c.__cargada || consulta!==c.consultaWms) return;
        c.fechaWms = params.time;
        c.salidaModelo = params.dim_reference_time;
        capa.setParams(params,true);
        capas[c.id].addLayer(capa);
        if (el) el.textContent = params.time.slice(11,16)+" UTC";
        actualizarLeyenda();
      }).catch(()=>{
        if (!c.__encendida || consulta!==c.consultaWms) return;
        c.__error="No se pudo verificar la hora de la fuente.";
        if (el) el.textContent="Sin hora";
        actualizarLeyenda();
      });
    } else {
      capas[c.id].addLayer(capa);
      if (el) el.textContent = c.servicioArcgis ? "teselas" : "WMS";
    }
    conteo[c.id] = 0;
    return;
  }
  // Capa partida por provincia o comunidad: no hay un fichero unico que bajar.
  if (c.carpeta) { cargarPartesAlEntrar(c); return; }
  const rot = document.getElementById("n-" + c.id);
  if (rot) rot.innerHTML = '<i class="spin"></i>';
  // Se pide TEXTO y se parsea aquí: así se cobra el peso real (lo que ocupa el JSON) y no la
  // estimación de `fuentes.json`, que en polígonos se queda corta.
  const signal = c.__peticion.signal;
  descargarCapaEnTurno(c, c.label, async (t, signal) => {
      const texto = cartografia.provincias[c.id] ? await cartografia.leer(c, VER_DATOS)
        : c.proyectar ? await leerPoligonosAtlas(c)
        : await textoConCopia(c,c.fichero + (c.fichero.includes("?") ? "&" : "?") + "v=" + VER_DATOS, t, signal);
      signal.throwIfAborted();
      const gj = c.proyectar ? {features:texto.features.map(c.proyectar)} : JSON.parse(texto);
      if (!Array.isArray(gj.features)) throw Error("GeoJSON inválido");
      return {gj, bytes: c.proyectar ? JSON.stringify(gj).length : texto.length};
    })
    .then(({gj, bytes}) => {
      if (signal.aborted) return;
      sumarReal(c, bytes);
      const originales = c.filtro ? gj.features.filter(c.filtro) : gj.features;
      const feats=c.soloTabla?originales:originales.filter(f=>f.geometry?.coordinates?.length);
      c.__sinGeo=originales.length-feats.length;
      lecturaMapa.tratar(c,feats);
      if(RESUMEN[c.id] && POPUP.getElement()?.querySelector("[data-previa]"))mapa.closePopup(POPUP);
      delete RESUMEN[c.id];
      if (c.colorCampo === "clase_mapa") {
        for (const f of feats) f.properties.clase_mapa=cartografia.clasificar(c,f.properties);
      }
      conteo[c.id] = feats.length;
      const el = document.getElementById("n-" + c.id);
      if (el) el.textContent = nf(feats.length);
      document.querySelector('[data-fila="' + c.id + '"]').classList.add("activa");

      indexar(c, feats);

      datos[c.id] = feats;      // siempre: el panel derecho analiza el GeoJSON al abrirse
      refrescarDossierPunto();  // si hay una consulta por punto abierta, que cuente esta capa
      c.__feats = feats; if(c.id==="corredores-bus") configurarCorredores(c);        // la copia completa: el filtro repinta desde aqui, sin red
      if(c.soloTabla){ if(c.__encendida)abrirInfoCapa(c.id); estado(); return; }
      cajaDeFeatsDiferida(c, feats);
      /* La pintura va a la cola (8 ms por turno) en vez de aquí: `pintarVector` de una capa de
         miles de tramos tarda más de un segundo y este es el momento en que llegan varias a la
         vez. */
      if (c.tipo === "punto") { c.__nivel = undefined; c.__vista = c.__zonaGrupos = null; }
      else { c.__claveVista = null; c.__pintadoEn = null; }
      encolarPintado();
      atenuarCapa(c);
      estado();
      // la leyenda se pide al encender la capa, cuando `datos` aun viene vacio: si la capa trae
      // leyenda (tramos, rampa o una simple fila de trazo), hay que repintarla ya con datos.
      actualizarLeyenda();
      pintarFiltro();
    })
    .catch(e => {
      if (signal.aborted) return;
      const el = document.getElementById("n-" + c.id);
      if (el) el.textContent = "Error";
      c.__cargada = false;      // una capa que fallo se puede reintentar al volver a encenderla
      c.__error="No se pudo cargar la capa. Desactívala y vuelve a activarla.";
      delete RESUMEN[c.id];
      c.__marcas?.forEach(m=>capas[c.id].removeLayer(m));
      c.__marcas=null;
      actualizarLeyenda();
      avisoZoom(c.label+" · "+c.__error);
      console.warn("capa no disponible:", c.id, e.message);
    })
    .finally(() => { if (!signal.aborted) { cerrarCarga(c); estado(); actualizarLeyenda(); } });
}
