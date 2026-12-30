const assert=require('node:assert/strict'),test=require('node:test');
const {huella,lector}=require('../identidad-capas.js');
const {fuentes,read}=require('../trafico-dgc.js');
const f=n=>({type:'Feature',properties:{valor:n,unidad:'veh/día'},geometry:{type:'Point',coordinates:[n,40]}});
const fc=(...features)=>({type:'FeatureCollection',features});
const a=fc(f(1),f(2)),b=fc(f(2),f(1));
b.features[0].properties={unidad:'veh/día',valor:2};
test('Compara contenido con independencia de URL y orden, sin borrar repeticiones',async()=>{
  assert.equal(await huella(a),await huella({...b,source:'otro'}));
  assert.notEqual(await huella(a),await huella(fc(...a.features,f(2))));
  assert.notEqual(await huella(a),await huella({...a,crs:'otro'}));
  const otro=structuredClone(a);otro.features[0].properties.valor=99;
  assert.notEqual(await huella(a),await huella(otro));
  assert.equal(await huella(a,true),await huella(otro,true));
  assert.equal(await huella(fc()),null);
  assert.equal(await huella({...a,numberMatched:8}),null);
});
test('La alternativa exige coincidencia previa para la misma vista y respeta cancelaciones',async()=>{
  let falla=false,copia=b,intentos=0;
  const get=lector(async url=>{
    if(url==='A'){if(falla)throw Error('caída');return a;}
    intentos++;return copia;
  });
  const control=new AbortController();
  const pedir=(year=2019,bbox='x')=>get(['A','B'],{year,bbox},control.signal);
  await pedir();falla=true;
  await assert.rejects(pedir(2020));await assert.rejects(pedir(2019,'y'));
  assert.equal(intentos,0);
  assert.equal((await pedir()).source,'B');
  copia=fc(f(1));await assert.rejects(pedir(),/difiere/);
  control.abort();await assert.rejects(pedir());assert.equal(intentos,2);
});
test('DGC conserva dos enlaces en 2019 y un solo origen para 2015–2018',async t=>{
  for(const k of ['tramos','estaciones']){
    for(let y=2015;y<=2018;y++)assert.equal(fuentes(y,k).length,1);
    assert.equal(new Set(fuentes(2019,k)).size,2);
  }
  let caida=false;
  t.mock.method(globalThis,'fetch',async url=>{
    if(caida&&url.startsWith(fuentes(2019,'tramos')[0]))throw Error('HTTP 503');
    return Response.json(url.includes('returnIdsOnly')?{objectIds:[1]}:fc({...f(1),id:1}));
  });
  const consulta=()=>read(2019,'tramos','-4,40,-3,41',new AbortController().signal);
  await consulta();caida=true;
  assert.equal((await consulta()).respaldo,true);
});
test('Inventario distingue las copias de una actualización de atributos',async t=>{
  const fs=require('node:fs'),path=require('node:path');
  const dir=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'capas-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  const version=structuredClone(a);version.features[1].properties.valor=80;
  for(const [key,data] of Object.entries({a,b,version,vacia:fc()}))
    fs.writeFileSync(path.join(dir,key+'.geojson'),JSON.stringify(data));
  const r=await require('./comparar-capas.cjs')([dir]);
  assert.deepEqual(r.contenidoIdentico.map(g=>g.length),[2]);
  assert.deepEqual(r.mismaGeometriaOtrosAtributos.map(g=>g.length),[3]);
  assert.equal(r.omitidos.length,1);
});
test('Respaldo local exige la huella y descarta rutas externas',async()=>{
  const {sustituir}=require('../identidad-capas.js');
  const g=[{hash:await huella(a),archivos:['datos/a.geojson','https://otro','datos/b.geojson','datos/c.geojson']}];
  const signal=new AbortController().signal;
  const consultados=[];
  const r=await sustituir('datos/a.geojson',g,async url=>{
    consultados.push(url);
    return JSON.stringify(url==='datos/c.geojson'?b:fc(f(3)));
  },signal);
  assert.equal(r.ruta,'datos/c.geojson');
  assert.deepEqual(consultados,['datos/b.geojson','datos/c.geojson']);
  assert.equal(await sustituir('datos/a.geojson',g,async()=>JSON.stringify(fc(f(1))),signal),null);
});
test('Copia de sesión aislada por URL, límite de memoria y caducidad',async()=>{
  const {memoria}=require('../identidad-capas.js');
  const signal=new AbortController().signal;
  for(const [max,ttl,ok] of [[100,30000,true],[1,30000,false],[100,0,false]]){
    const pedir=memoria(max,ttl);
    let aviso=false;
    const fallo=async()=>{throw Error('caída')};
    await pedir('zona1',async()=>'dato',signal,()=>{});
    await assert.rejects(pedir('zona2',fallo,signal,()=>{}));
    const r=pedir('zona1',fallo,signal,()=>aviso=true);
    if(ok)assert.equal(await r,'dato');else await assert.rejects(r);
    assert.equal(aviso,ok);
  }
});
test('SIU usa alternativa equivalente y conserva la última vista ante un cambio',async t=>{
  const s=require('node:fs').readFileSync('index.html','utf8');
  const parte=(a,b)=>s.slice(s.indexOf(a),s.indexOf(b,s.indexOf(a)));
  const mock=async url=>{
    if(url.startsWith('A'))return caida?new Response('',{status:503}):Response.json(a);
    return Response.json(alternativa);
  };
  let caida=false,alternativa=b;
  const pedir=new Function('identidadCapas','fetch','avisoZoom',parte('function consultaVectorial','function limpiarIDEE')+
    parte('const descargarVector =','function pintarIDEE')+';return vectorConRespaldo')(require('../identidad-capas.js'),mock,()=>{});
  const get=()=>pedir({url:'A',reservas:['B'],arcgis:true,id:'siu-plan'},'1,2,3,4',new AbortController().signal);
  assert.equal((await get()).estado,'');
  caida=true;
  assert.equal((await get()).estado,'alternativa verificada');
  alternativa=fc(f(7));
  const copia=await get();
  assert.match(copia.estado,/copia/);
  assert.deepEqual(copia.data.features,b.features);
});
test('WMS y XYZ solo recuperan la imagen de la misma URL',async t=>{
  const {teselas}=require('../identidad-capas.js');
  const doc=global.document;
  t.after(()=>{if(doc)global.document=doc;else delete global.document});
  global.document={createElement:()=>({style:{},append(){},replaceChildren(){},getContext:()=>({drawImage(){}})})};
  let caida=false,avisos=0;
  const capa={getTileUrl:k=>'https://mapa/'+k,createTile(k,done){
    const img={style:{cssText:''},naturalWidth:256,naturalHeight:256};
    queueMicrotask(()=>done(caida?Error('fallo'):null,img));return img;
  }};
  teselas(capa,()=>avisos++);
  const ver=k=>new Promise(resolve=>capa.createTile(k,resolve));
  assert.equal(await ver('1'),null);
  caida=true;
  assert.equal(await ver('1'),null);
  assert.ok(await ver('2'));
  assert.equal(avisos,1);
});
test('Una descarga parcial se inventaría por bytes y queda fuera de las reservas',async t=>{
  const fs=require('node:fs'),path=require('node:path');
  const dir=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'incompleta-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  for(const name of ['a','b'])fs.writeFileSync(path.join(dir,name+'.geojson'),JSON.stringify({...a,numberMatched:70}));
  const r=await require('./comparar-capas.cjs')([dir]);
  assert.equal(r.inventario.length,2);
  assert.equal(r.inventario[0].metodo,'bytes');
  assert.equal(r.respaldos.length,0);
});
