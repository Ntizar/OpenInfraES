/* ------------------------- presupuesto de memoria -------------------------
   Medido con las 101 capas encendidas: 254 MB de GeoJSON en disco se convierten en ~990 MB de
   heap en el navegador (cada objeto JSON pasa a ser objetos JS: ×3,9). En un móvil eso no «va
   lento»: la pestaña se cierra. Y de esas 101 capas, a cualquier zoom se ven cuatro.
   Regla: el visor mantiene en RAM lo que se está mirando, hasta un presupuesto por aparato.
   Lo que no cabe se aparca (y se dice en la barra de estado); lo que sale de la vista o de su
   rango de zoom se suelta, y al volver se pide otra vez —el navegador lo tiene en caché HTTP,
   así que es instantáneo—. Tardar un poco en cargar es aceptable; quedarse sin memoria, no. */
const MOVIL = matchMedia("(max-width:820px), (max-width:1024px) and (max-height:500px)").matches || (navigator.deviceMemory || 8) <= 3;
/* `?mb=40` fuerza el presupuesto: sirve para probar el comportamiento de un móvil desde el
   escritorio sin tener que vaciar el mapa a mano. */
const MB_URL = parseFloat(new URLSearchParams(location.search).get("mb"));
let PRESUPUESTO = (isFinite(MB_URL) && MB_URL > 0 ? MB_URL : Number(localStorage.getItem("oi-mb")) || (MOVIL ? 40 : 160)) * 1048576;
/* Cuántas capas de puntos se dibujan a la vez. Cada capa de puntos es un mapa de burbujas o de
   puntos encima del anterior: con veinte encendidas a zoom de país el mapa deja de leerse aunque
   vaya a 60 fps. Las que no entran en el turno siguen encendidas y cargadas, pero no se dibujan y
   su fila dice «de fondo»; vuelven al apagar otra o al cambiar de zoom. */
const TOPE_PUNTOS = MOVIL ? 8 : 12;

/* Marcas por capa de puntos en pantalla. La rejilla en píxeles ya las deja en ~190 como mucho;
   este número es el techo duro que `pasoPuntos` respeta y el que se comprueba en la medición. */
const TOPE_MARCAS = MOVIL ? 220 : 400;
let REINTENTO = null;        // temporizador de reintento cuando algo no cupo por la caché de 2,5 s
const PESO_CAPA = {};        // id -> bytes de GeoJSON que ocupa ahora (reserva incluida)
const pendientesMetadatos = new Map();
function metadatos(nombre) {
  if (!pendientesMetadatos.has(nombre)) {
    const peticion = panelesVisor.json("datos/" + nombre + ".json?v=" + VER_DATOS)
      .then(d => {
        if (["fuentes","catalogo"].includes(nombre)&&!Object.keys(d.capas||{}).length)throw Error("Inventario vacío");
        if (nombre==="status"&&(!Number.isInteger(d.entradas)||!d.generado))throw Error("Estado inválido");
        return d;
      })
      .catch(e => { pendientesMetadatos.delete(nombre); console.warn(nombre, e); throw e; });
    pendientesMetadatos.set(nombre, peticion);
  }
  return pendientesMetadatos.get(nombre);
}
const ESTIMADO = {};         // id -> lo que costará, de fuentes.json (features × bytes/tipo)
let PESO = 0;                // suma de PESO_CAPA

// Media de bytes por objeto según el tipo de geometría (medida sobre datos/*.geojson).
const BYTES_OBJETO = { punto: 260, linea: 900, poligono: 1500 };

function iniciarPresupuesto() {
  metadatos("fuentes").then(d => {
    const caps = d.capas || {};
    for (const c of CAPAS) {
      const f = caps[c.id] || {};
      // `bytes` lo escribe fuentes_visor.py midiendo el fichero (o la suma de sus trozos). Si falta,
      // se estima por número de objetos, que en polígonos se queda corto.
      if (f.bytes) ESTIMADO[c.id] = f.bytes;
      else if (f.features) ESTIMADO[c.id] = f.features * (BYTES_OBJETO[c.tipo] || 400);
    }
    estado();
  }).catch(() => {});
}

// En una capa territorial solo se reserva el índice inicial. Cada bloque
// contabiliza su propia descarga, incluso con peticiones concurrentes.
function coste(c) { return PESO_CAPA[c.id] || (c.carpeta ? 65536 : ESTIMADO[c.id]) || 0.5 * 1048576; }

function reservar(c) { const e = coste(c); c.__reserva = e; PESO_CAPA[c.id] = e; PESO += e; }

/* Al terminar de cargar se cambia la reserva por lo que de verdad ha llegado. */
function cerrarCarga(c) {
  const real = c.__real || 0;
  PESO += real - (c.__reserva || 0);
  PESO_CAPA[c.id] = real;
  c.__reserva = 0; c.__real = 0; c.__cargando = false;
  const badge=document.getElementById("n-"+c.id);
  if(badge){
    badge.dataset.estado=!c.__encendida?"idle":c.__error?(c.__feats?.length?"partial":"error"):c.__feats?.length===0?"empty":"loaded";
    badge.setAttribute("aria-busy","false");
    if(badge.dataset.estado==="empty")badge.textContent="Sin datos";
  }
}

function sumarReal(c, bytes) {
  c.__real = (c.__real || 0) + bytes;
  // Trozos que llegan con la capa ya cargada: se cobran al momento.
  if (!c.__reserva) { c.__real = 0; PESO += bytes; PESO_CAPA[c.id] = (PESO_CAPA[c.id] || 0) + bytes; }
}

/* Caja de la capa, por tandas. Antes se recorría el fichero entero de golpe para sacar el
   rectángulo que la contiene: con `incendios-effis` (26 MB de polígonos) eran más de 1,5 s
   bloqueando el hilo al terminar de descargar. Ahora son tandas de 300 con un temporizador entre
   ellas y, mientras no está, la capa simplemente no se descarta por vista (se recorta igual al
   pintar). */
function cajaDeFeatsDiferida(c, feats) {
  c.__bbox = null;
  let i = 0, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  const tanda = () => {
    if (c.__feats !== feats) return;
    const fin = Math.min(feats.length, i + 300);
    for (; i < fin; i++) {
      const f = feats[i];
      let k = f.__caja;
      if (!k) {
        const p = f.geometry && f.geometry.type === "Point" ? puntoDe(f.geometry) : null;
        k = f.__caja = p ? [p[0], p[1], p[0], p[1]] : cajaDe(f.geometry);
      }
      if (k[0] < x0) x0 = k[0]; if (k[1] < y0) y0 = k[1];
      if (k[2] > x1) x1 = k[2]; if (k[3] > y1) y1 = k[3];
    }
    if (i < feats.length) setTimeout(tanda, 0);
    else if(c.__feats===feats){
      c.__bbox = x0 > x1 ? null : [x0, y0, x1, y1];
      if(feats.length>300 && c.__encendida) actualizarLeyenda();
    }
  };
  tanda();
}

/* Rectángulo de la capa, de una pasada. Sólo para listas cortas: en `cargar` se usa la versión
   por tandas. */
function cajaDeFeats(feats) {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const f of feats) {
    let k = f.__caja;
    if (!k) {
      const p = f.geometry && f.geometry.type === "Point" ? puntoDe(f.geometry) : null;
      k = f.__caja = p ? [p[0], p[1], p[0], p[1]] : cajaDe(f.geometry);
    }
    if (k[0] < x0) x0 = k[0]; if (k[1] < y0) y0 = k[1];
    if (k[2] > x1) x1 = k[2]; if (k[3] > y1) y1 = k[3];
  }
  return x0 > x1 ? null : [x0, y0, x1, y1];
}

/* Banda de zoom de la capa: `null` si el zoom actual cae dentro; si no, hacia dónde se sale.
   Es la regla dura del visor: fuera de banda no se descarga, no se recorta y no se pinta. */
function fueraDeBanda(c, z) {
  const entra = c.ocultaHasta || c.zoomMin || 0;
  // En una selección manual, zoomMin orienta el estilo vectorial. Los límites
  // de detalle urbano y los de servicios de imágenes siguen siendo obligatorios.
  const contexto = c.__manual && !c.ocultaHasta && c.tipo !== "wms" && c.tipo !== "xyz";
  if (z < entra && !contexto) return "baja";
  if (z > (c.zoomMax || 18)) return "alta";
  return null;
}

/* ¿Esta capa puede verse con la vista y el zoom de ahora? Sin datos todavía, se responde que sí
   (mejor pedir de más que dejar un hueco en el mapa). */
function seVe(c, vista, z) {
  if (fueraDeBanda(c, z)) return false;
  const b = c.__bbox;
  if (!b) return true;
  return !(b[1] > vista.getNorth() || b[3] < vista.getSouth() ||
           b[0] > vista.getEast() || b[2] < vista.getWest());
}

/* ¿Está el zoom dentro de la escala natural de la capa? Una capa nacional (zoomMin 7) vista a
   zoom 13 se dibuja 64 veces más grande de lo que fue pensada: sigue sirviendo de contexto, pero
   es la primera que debe ceder su memoria cuando el detalle urbano pide sitio. */
function desfase(c, z) { return z - (c.zoomMin || 6); }

function enBanda(c, z) { return desfase(c, z) <= 3; }

/* Suelta TODO lo que ocupa una capa: objetos, nodos, pane y contabilidad. La definición de la
   capa (`CAPAS`) y su estado encendido/apagado no se tocan: al volver se vuelve a pedir. */
function soltarDatos(c) {
  if (c.__cargando) return false;
  if (INFO_CAPA === c.id) return false;          // la ficha del panel derecho está en esta capa
  c.__peticion?.abort();
  delete RESUMEN[c.id]; c.__resumenPedido = false;
  c.__leyendaHTML=c.__claveLeyenda=c.__temaLeyenda=c.__filas=c.tema=null;
  c.__error=null; c.__sinGeo=0;
  capas[c.id].clearLayers();
  if (c.__dibujo) { try { capas[c.id].removeLayer(c.__dibujo); } catch (e) {} }
  if (c.__renderer) { try { mapa.removeLayer(c.__renderer); } catch (e) {} }
  const pane = c.__panel;
  if (pane) {
    pane.remove();
    if (mapa._panes) delete mapa._panes[pane.id || ("puntos-" + c.id)];
    if (mapa._panes) delete mapa._panes["puntos-" + c.id];
  }
  c.__renderer = c.__dibujo = c.__panel = c.__marcas = c.__grupos = null;
  if (c.marcasBus) { c.marcasBus.clearLayers(); c.elegirProyecto = null; }
  c.__serie = c.__fallos = c.__limitadas = c.__peticion = null;
  c.__feats = null; c.__idx = null; c.__pedidas = null; c.__bbox = null;
  indicesPuntos.delete(datos[c.id]);
  datos[c.id] = null; elementos[c.id] = [];
  c.__paso = undefined; c.__zoom = undefined; c.__vista = null; c.__claveVista = null;
  c.__pintadoEn = null; c.__ms = 0;
  c.__cargada = false; c.__dormida = false; c.__aparcada = false; c.__alta = false;
  // Compactar en una pasada sin invalidar las referencias al índice.
  let destino = 0;
  for (const entrada of INDICE) if (entrada.capa !== c.id) INDICE[destino++] = entrada;
  INDICE.length = destino;
  PESO -= PESO_CAPA[c.id] || 0;
  if (PESO < 0) PESO = 0;
  delete PESO_CAPA[c.id];
  delete conteo[c.id];
  const badge=document.getElementById("n-"+c.id);
  if(badge)badge.dataset.estado="idle";
  marcarFila(c);
  return true;
}

/* Suelta memoria para hacer sitio. Orden: primero lo que está fuera de la vista, después lo que
   está fuera de su banda de zoom (una capa nacional a zoom de calle), y de lo más viejo a lo más
   nuevo. `necesita` son los bytes que hay que liberar; sin él se baja hasta el 60 % del tope. */
function ajustarMemoria(necesita) {
  const objetivo = necesita ? PRESUPUESTO - necesita : PRESUPUESTO * 0.6;
  if (PESO <= objetivo) return 0;
  const vista = mapa.getBounds().pad(0.35), z = mapa.getZoom(), ahora = performance.now();
  const fueraVista = [], fueraBanda = [];
  for (const c of CAPAS) {
    if (!PESO_CAPA[c.id] || !c.__encendida || c.__cargando || INFO_CAPA === c.id) continue;
    const visto = c.__vistoEl || 0;
    if (!seVe(c, vista, z)) {
      if (ahora - visto < 2500) continue;      // acaba de salir de la vista
      fueraVista.push(c);
    } else if (!enBanda(c, z)) {
      if (ahora - visto < 2500) continue;      // acaba de salir de su escala: puede volver
      fueraBanda.push(c);
    } else {
      c.__vistoEl = ahora;                     // se está mirando, en su escala: no se toca
    }
  }
  fueraVista.sort((a, b) => (a.__vistoEl || 0) - (b.__vistoEl || 0));
  // Primero lo más lejos de su escala natural: a zoom de calle, la capa nacional.
  fueraBanda.sort((a, b) => desfase(b, z) - desfase(a, z) || (a.__vistoEl || 0) - (b.__vistoEl || 0));
  let n = 0;
  for (const c of fueraVista.concat(fueraBanda)) {
    if (PESO <= objetivo) break;
    if (soltarDatos(c)) n++;
  }
  return n;
}

/* Qué toca cargar ahora: capas encendidas, en su rango de zoom, que cortan la vista y que caben
   en el presupuesto. Las que no caben quedan aparcadas y se cuentan en la barra.
   El orden importa: se pide de una en una por grupo y de la más barata a la más cara dentro del
   grupo, para que el presupuesto dé capas de todos los temas y no se lo coma una sola. */
function ordenCarga(lista) {
  const porGrupo = new Map();
  for (const c of lista) {
    if (!porGrupo.has(c.grupo)) porGrupo.set(c.grupo, []);
    porGrupo.get(c.grupo).push(c);
  }
  const colas = [...porGrupo.values()].map(l => l.sort((a, b) => coste(a) - coste(b)));
  const orden = [];
  let queda = true;
  while (queda) {
    queda = false;
    for (const cola of colas) {
      const c = cola.shift();
      if (c) { orden.push(c); queda = true; }
    }
  }
  return orden;
}

function refrescarCarga(reintentar = true) {
  const z = mapa.getZoom(), vista = mapa.getBounds().pad(0.25);
  const pendientes = [];
  let aparcadas = 0;
  for (const c of CAPAS) {
    if (c.coleccion || c.tipo === "vector-local" || c.tipo === "raster-local") continue;
    if (!c.__encendida || c.__cargada || c.__cargando || c.__error) continue;
    if (c.__fondo) continue;                 // encendida pero sin turno de dibujo: no se pide nada
    const fuera = fueraDeBanda(c, z);
    if (fuera) {
      // Fuera de su banda no se pinta: lo que ocupara en memoria se suelta aquí mismo.
      const bajo = fuera === "baja";
      const cambia = c.__dormida !== bajo || c.__alta !== !bajo;
      if (PESO_CAPA[c.id]) soltarDatos(c);
      c.__dormida = bajo; c.__alta = !bajo;
      if (cambia) marcarFila(c);
      continue;
    }
    c.__dormida = false; c.__alta = false;
    if (!seVe(c, vista, z)) continue;
    pendientes.push(c);
  }
  for (const c of ordenCarga(pendientes)) {
    if (PESO + coste(c) > PRESUPUESTO) {
      ajustarMemoria(coste(c));   // hace sitio soltando lo que no está en su sitio
    }
    if (PESO + coste(c) > PRESUPUESTO) {
      if (!c.__aparcada) { c.__aparcada = true; marcarFila(c); }
      aparcadas++;
      continue;
    }
    c.__aparcada = false;
    cargar(c);
  }
  /* Si algo quedó aparcado puede ser sólo porque las capas que hay que soltar todavía están en su
     margen de 2,5 s. Se reintenta una vez, sin bucle. */
  if (aparcadas && reintentar && !REINTENTO) {
    REINTENTO = setTimeout(() => { REINTENTO = null; refrescarCarga(false); estado(); }, 3000);
  }
  return aparcadas;
}
