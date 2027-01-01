// Territorios de ejecución, nunca coordenadas del órgano de contratación.
const svg=document.querySelector('#mapa');
const aviso=document.querySelector('#cobertura');
let regiones, turno=0;
export async function dibujar(filas,seleccionar,activas){
  const n=new Map(Object.entries(filas)), actual=++turno;
  try{
    regiones??=fetch('https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_20M_2021_4326_LEVL_3.geojson')
      .then(r=>r.json()).then(data=>data.features.filter(f=>f.properties.CNTR_CODE==='ES'));
    const pais=await regiones;
    if(actual!==turno)return;
    svg.replaceChildren();
    const max=Math.max(1,...pais.map(f=>n.get(f.properties.NUTS_ID)||0));
    let incluidos=0;
    for(const {properties:p,geometry:g} of pais){
      const k=p.NUTS_ID, num=n.get(k)||0;
      incluidos+=num;
      const path=document.createElementNS(svg.namespaceURI,'path');
      const islas=k.startsWith('ES7');
      const polys=g.type==='Polygon'?[g.coordinates]:g.coordinates;
      const d=polys.flatMap(poly=>poly.map(ring=>'M'+ring.map(([x,y])=>
        islas?[(x+18.5)*15+8,(30-y)*19+321]:[(x+10)*31+30,(44.2-y)*40+6]
      ).join('L')+'Z')).join('');
      path.setAttribute('d',d);
      path.dataset.nuts=k;
      path.setAttribute('fill',activas.has(k)?'var(--ambar)':num?'var(--cian)':'var(--panel-solido)');
      path.setAttribute('fill-opacity',activas.has(k)?1:num?0.25+0.75*Math.sqrt(num/max):1);
      const title=document.createElementNS(svg.namespaceURI,'title');
      title.textContent=p.NUTS_NAME+' · '+num;
      path.append(title);
      if(num||activas.has(k)){
        path.style.cursor='pointer';
        path.onclick=()=>seleccionar(k);
      }
      svg.append(path);
    }
    aviso.textContent=incluidos+' de '+Object.values(filas).reduce((a,b)=>a+b,0)+' expedientes con territorio NUTS 3. Mayor intensidad, más expedientes. Pulsa para añadir o quitar zonas. En naranja, la selección.';
  }catch{
    regiones=null;
    aviso.textContent='Cartografía no disponible. Usa el filtro de territorio.';
  }
}
