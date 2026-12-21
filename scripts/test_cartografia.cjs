// Desde la raíz, node scripts/test_cartografia.cjs
const assert=require("node:assert/strict"), fs=require("node:fs"), vm=require("node:vm");
const json=r=>JSON.parse(fs.readFileSync(r,"utf8"));
const mapa=vm.runInNewContext(fs.readFileSync("cartografia.js","utf8")+";cartografia",{
  fetch:async ruta=>({ok:true,json:async()=>json(ruta.split("?")[0])})
});
async function probar(){
  const capas=Object.keys(mapa.provincias).concat(Object.keys(mapa.geologia));
  for(const id of capas){
    const c={id,fichero:"datos/"+(mapa.provincias[id]?id.replaceAll("-","_"):id)+".geojson",colorPorEscala:true};
    mapa.preparar(c);
    assert.equal(c.tipo,"poligono");assert.equal(c.colorPorEscala,false);
    const provincial=!!mapa.provincias[id];
    const {features}=provincial?JSON.parse(await mapa.leer(c,"test")):json(c.fichero);
    if(provincial){
      assert.equal(features.length,52);
      assert.equal(new Set(features.map(f=>f.properties.codigo)).size,52);
      assert.ok(features.every(f=>["Polygon","MultiPolygon"].includes(f.geometry.type)));
    }
    const clases=new Set(features.map(f=>mapa.clasificar(c,f.properties)));
    assert.ok(clases.size>1,id);
    for(const k of clases)assert.match(c.colores[k],/^#[0-9a-f]{6}$/i);
    if(id==="valor-tasado")assert.equal(features.find(f=>f.properties.codigo==="24").properties.valor,1086.7);
    if(id==="vivienda-protegida"){
      assert.equal(mapa.clasificar(c,{viviendas:null}),"Sin dato");
      assert.notEqual(mapa.clasificar(c,{viviendas:0}),"Sin dato");
    }
    console.log(id,features.length,clases.size);
  }
  const enlaces=json("indice/portales.json").map(p=>new URL(p.url));
  assert.ok(enlaces.every(u=>u.protocol==="https:"&&u.hostname.includes(".")));
  assert.equal(new Set(enlaces.map(String)).size,enlaces.length);
}
probar().catch(e=>{console.error(e);process.exitCode=1});
