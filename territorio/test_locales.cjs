const assert=require("node:assert/strict");
const fs=require("node:fs"),vm=require("node:vm"),crypto=require("node:crypto");
const read=name=>fs.readFileSync(__dirname+"/"+name);
const html=read("../index.html").toString();
for(const m of html.matchAll(/<script>([\s\S]*?)<\/script>/g))new vm.Script(m[1]);
const local=vm.runInThisContext(read("capas-locales.js")+"\ncapasLocales");
const layers=Array.from(read("../visor-inventario.js").toString().matchAll(/\{ id:"([^"]+)",\s*grupo:"([^"]+)",\s*(?:subgrupo:"[^"]+",\s*)?label:"([^"]+)"/g),
  ([,id,grupo,label])=>({id,grupo,label}));
local.registrar(layers);
const moved=layers.filter(c=>c.provinciaLocal==="28");
assert.equal(moved.length,21);
assert.equal(moved.filter(c=>c.municipioLocal==="28079").length,6);
assert.ok(moved.every(c=>c.grupo==="Territorio"));assert.equal(layers.find(c=>c.id==="crtm-esm24").grupo,"Transporte");
async function test(){
  const folder="28079-solar-2026/";
  const index=JSON.parse(read(folder+"index.json"));
  const ids=new Set(),counts={};
  for(const p of index.partes){
    const bytes=read(folder+p.fichero);
    assert.equal(crypto.createHash("sha256").update(bytes).digest("hex"),p.sha256);
    const data=JSON.parse(await local.leerParte(new Response(bytes)));
    assert.equal(data.features.length,p.n);
    const [w,s,e,n]=p.bbox;
    for(const f of data.features){
      const {ID,TIPOLOGIA}=f.properties;
      assert.ok(!ids.has(ID));
      ids.add(ID);
      counts[TIPOLOGIA]=(counts[TIPOLOGIA]||0)+1;
      const rings=f.geometry.type==="Polygon"?f.geometry.coordinates:f.geometry.coordinates.flat();
      for(const ring of rings){
        assert.deepEqual(ring[0],ring.at(-1));
        for(const [x,y] of ring)assert.ok(x>=w&&x<=e&&y>=s&&y<=n);
      }
    }
  }
  assert.equal(ids.size,22331);
  assert.deepEqual(counts,index.tipologias);
  await assert.rejects(local.leerParte(new Response(null,{status:404})));
  assert.equal(await local.leerParte(new Response('{"ok":1}')),'{"ok":1}');
  console.log(ids.size,counts);
}
test().catch(e=>{console.error(e);process.exitCode=1});
