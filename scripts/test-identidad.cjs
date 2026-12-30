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
