// Adaptador de lectura para el alojamiento estático sin servidor Python.
const colecciones=new Map();
const normal=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
export async function estatica({fuente,inicio,limite,sector,hito,nuts,buscar,historial,periodo}){
  if(!colecciones.has(fuente)){
    const res=await fetch({placsp:'proyectos-placsp.json',boe:'proyectos.json',radar:'proyectos-radar.json'}[fuente]);
    if(!res.ok)throw Error();
    const grupos=new Map();
    for(const h of (await res.json()).sort((a,b)=>b.fecha.localeCompare(a.fecha))){
      const k=fuente==='boe'&&h.clave?JSON.stringify([h.entidad,h.clave]):h.id;
      if(!grupos.has(k))grupos.set(k,[]);
      grupos.get(k).push(h);
    }
    colecciones.set(fuente,grupos);
  }
  const grupos=colecciones.get(fuente);
  if(historial)return {resultados:grupos.get(historial).slice(inicio,inicio+25)};
  const fecha=new Date(), mes=fecha.getUTCMonth();
  fecha.setUTCFullYear(fecha.getUTCFullYear()-Number(periodo==='todo'?0:periodo)/12);
  if(fecha.getUTCMonth()!==mes)fecha.setUTCDate(0);
  const desde=periodo==='todo'?'':fecha.toISOString().slice(0,10);
  const reciente=a=>(a.actualizado||a.fecha)>=desde;
  const hitos=new Set(), seleccion=new Set(nuts.split(",")), palabras=normal(buscar).split(/\s+/);
  const zonas=new Map(), sectores=new Set(), mapa={}, filas=[];
  for(const [grupo,publicaciones] of grupos){
    const h=publicaciones[0],z=h.nuts||'';
    hitos.add(h.hito);
    sectores.add(h.sector);
    if(!reciente(h))continue;
    if(z)zonas.set(z,h.zona);
    if(hito&&hito!==h.hito)continue;
    if(sector&&sector!==h.sector)continue;
    if(buscar&&!publicaciones.some(a=>reciente(a)&&palabras.every(t=>normal(Object.values(a).join(' ')).includes(t))))continue;
    mapa[z]=(mapa[z]||0)+1;
    if(!nuts||seleccion.has(z))filas.push({...h,grupo,versiones:publicaciones.length});
  }
  return {estatica:true,hitos:[...hitos].sort(),zonas:[...zonas],sectores:[...sectores].sort(),mapa,total:filas.length,resultados:filas.slice(inicio,inicio+limite)};
}
