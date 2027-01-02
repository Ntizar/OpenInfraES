// Cruces en el plano lon/lat. Los huecos se respetan y el borde cuenta.
function lado(a,b,c){
  const v=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]);
  return Math.abs(v)<1e-14?0:Math.sign(v);
}
function sobre(a,b,c){
  return !lado(a,b,c)&&c[0]>=Math.min(a[0],b[0])&&c[0]<=Math.max(a[0],b[0])&&
    c[1]>=Math.min(a[1],b[1])&&c[1]<=Math.max(a[1],b[1]);
}
function cruza(a,b,c,d){
  return (lado(a,b,c)*lado(a,b,d)<0&&lado(c,d,a)*lado(c,d,b)<0)||
    sobre(a,b,c)||sobre(a,b,d)||sobre(c,d,a)||sobre(c,d,b);
}
// Un cruce propio se elimina invirtiendo el recorrido entre los dos segmentos.
// No se amplía al casco convexo ni se inventan vértices.
export function corregir(original){
  const pts=original.slice();
  let cambios=0;
  for(;cambios<pts.length*2;cambios++){
    let cruce=false;
    exterior:for(let i=0;i<pts.length-2;i++){
      for(let j=i+2;j<pts.length;j++){
        if(!i&&j===pts.length-1)continue;
        const a=pts[i],b=pts[i+1],c=pts[j],d=pts[(j+1)%pts.length];
        if(lado(a,b,c)*lado(a,b,d)<0&&lado(c,d,a)*lado(c,d,b)<0){
          pts.splice(i+1,j-i,...pts.slice(i+1,j+1).reverse());
          cruce=true;break exterior;
        }
      }
    }
    if(!cruce)break;
  }
  return {pts,cambios};
}
function interior(p,anillo){
  let dentro=false;
  for(let i=0,j=anillo.length-1;i<anillo.length;j=i++){
    const a=anillo[j],b=anillo[i];
    if(sobre(a,b,p))return 2;
    if((a[1]>p[1])!==(b[1]>p[1])&&p[0]<a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1]))dentro=!dentro;
  }
  return dentro?1:0;
}
export function filtro(anillo){
  const xs=anillo.map(p=>p[0]),ys=anillo.map(p=>p[1]);
  const oeste=Math.min(...xs),este=Math.max(...xs),sur=Math.min(...ys),norte=Math.max(...ys);
  const dentro=p=>p[0]>=oeste&&p[0]<=este&&p[1]>=sur&&p[1]<=norte&&!!interior(p,anillo);
  const bordes=anillo.map((a,i)=>[a,anillo[(i+1)%anillo.length]]);
  function linea(l){
    if(!l.length)return false;
    if(dentro(l[0]))return true;
    for(let i=1;i<l.length;i++){
      const a=l[i-1],b=l[i];
      if(Math.max(a[0],b[0])<oeste||Math.min(a[0],b[0])>este||Math.max(a[1],b[1])<sur||Math.min(a[1],b[1])>norte)continue;
      if(bordes.some(([c,d])=>cruza(a,b,c,d)))return true;
    }
    return false;
  }
  const poligono=p=>!!p.length&&(p.some(linea)||(!!interior(anillo[0],p[0])&&!p.slice(1).some(a=>interior(anillo[0],a)===1)));
  const pruebas={Point:dentro,MultiPoint:p=>p.some(dentro),LineString:linea,MultiLineString:p=>p.some(linea),Polygon:poligono,MultiPolygon:p=>p.some(poligono)};
  return g=>g?.coordinates&&Object.hasOwn(pruebas,g.type)?pruebas[g.type](g.coordinates):null;
}
export async function contar(activas,anillo,signal){
  const coincide=filtro(anillo),salida=[];
  for(const c of activas){
    const r={id:c.id,nombre:c.nombre,total:null,estado:c.error?'Error de carga':'Sin geometría local',ejemplos:[]};
    salida.push(r);
    if(!Array.isArray(c.filas)||!c.filas.length)continue;
    let n=0,vistas=0,t=performance.now();
    for(let i=0;i<c.filas.length;i++){
      if(i%128===0&&performance.now()-t>9){
        await new Promise(resolve=>setTimeout(resolve,0));signal.throwIfAborted();t=performance.now();
      }
      const f=c.filas[i];
      let ok;
      try{ok=coincide(f?.geometry)}catch{continue}
      if(ok===null)continue;
      vistas++;
      if(!ok)continue;
      n++;
      const p=f.properties||{},titulo=p.nombre||p.name||p.denominacion||p.titulo;
      if(typeof titulo==='string'&&r.ejemplos.length<4)r.ejemplos.push(titulo.slice(0,80));
    }
    if(vistas){
      r.total=n;
      r.estado=c.parcial||vistas<c.filas.length||c.error?'Carga parcial':'Datos cargados';
    }
  }
  return salida;
}
