const {read}=require('../trafico-dgc.js');
const assert=require('node:assert/strict');
const test=require('node:test');
test('DGC conserva todos los campos, pagina y rechaza lotes incompletos',async t=>{
  let omit=false;
  const ids=Array.from({length:151},(_,i)=>i+1);
  t.mock.method(global,'fetch',async url=>{
    const params=new URL(url).searchParams;
    if(params.has('returnIdsOnly')) return Response.json({objectIds:ids});
    const batch=params.get('objectIds').split(',').map(Number);
    assert.ok(batch.length<=150);
    if(omit) batch.pop();
    return Response.json({features:batch.map(id=>({id,properties:{imd_total:null,extra:0}}))});
  });
  const load=()=>read(2021,'estaciones',null,new AbortController().signal);
  const data=await load();
  assert.equal(data.features.length,151);
  assert.deepEqual(data.features[0].properties,{imd_total:null,extra:0});
  omit=true;
  await assert.rejects(load,/parcial/);
});
