const assert=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm')
const read=p=>fs.readFileSync(path.resolve(__dirname,'..',p),'utf8')
const json=p=>JSON.parse(read(p))
const html=read('index.html')
for(const m of html.matchAll(/<script>([\s\S]*?)<\/script>/g))new vm.Script(m[1])
assert(!/id="btn-(madrid|territorio)"/.test(html))
assert(!html.includes('zonas-atlas'))
assert(!read('territorio/visor.js').includes('zonas-atlas'))
assert(html.includes('id="controles-mapa"'))
const mock=()=>({querySelector:()=>({}),after(){},before(){},prepend(){},dataset:{}})
const env={document:{createElement:mock},panel:mock(),$:mock,VER_DATOS:'test',
 fetch:async p=>({ok:true,json:()=>json(p.split('?')[0])}),location:{href:'https://example.org/'},URL,
 sinTildes:x=>x,L:{layerGroup:mock},esc:x=>x,CAPAS:[],capas:{},grupos:{},datos:{},conteo:{},elementos:{},controles:new Map(),TEXTO:new Map()}
vm.createContext(env)
for(const file of ['espana','municipios','visor']){
 const src=read('territorio/'+file+'.js')
 vm.runInContext(src.replace('return {madrid()', 'return {obtener,registrar,madrid()'),env)
}
vm.runInContext('let promesaAtlas;const geometriaAtlas=new Map();'+html.slice(html.indexOf('async function leerPoligonosAtlas'),html.indexOf('function abrirMadrid()')),env)
async function test(){
 const visor=env.iniciarTerritorio()
 let total=0
 const scopes=json('territorio/provincias.json').provincias.map(p=>[p.codigo,'municipio',p.municipios])
 scopes.push(['28','distrito',21],['28','barrio',131])
 for(const [code,n,count] of scopes){
  const a=await visor.obtener(code,n)
  assert.equal(Object.keys(a.rows).length,count)
  if(code==="47"){
   const gasto=a.metrics.get("Presupuesto inicial 2026 por habitante").fn
   assert.equal(gasto(a.rows["47085"]),22225728/20215)
   assert.equal(gasto({codigo:"47085",poblacion:0}),null)
   assert.equal(gasto({codigo:"01002",poblacion:100}),null)
  }
  assert.equal(new Set([...a.metrics.values()].map(m=>m.id)).size,a.metrics.size)
  const geo=json(a.file)
  for(const m of a.metrics.values()){
   for(const r of Object.values(a.rows)){
    const v=m.fn(r)
    assert(v==null||Number.isFinite(v),[code,n,m.name,v].join(' '))
   }
  }
  const m=a.metrics.values().next().value
  await visor.restaurar(m.id)
  assert(env.controles.has(m.id))
  const c=env.CAPAS.find(c=>c.id===m.id)
  assert.equal(c.fichero,a.file)
  assert(c.etiquetas.tramo.startsWith('Tramos ('))
  assert.equal(c.fuenteAtlas.fuente,m.note)
  for(const f of geo.features){
   const p=c.proyectar(f).properties
   assert(a.rows[p.codigo],p.codigo)
   assert.equal(p.valor,m.fn(a.rows[p.codigo])??'Sin dato')
  }
  assert.equal(visor.registrar(a,m),m.id)
  total+=count
 }
 assert.equal(env.CAPAS.length,scopes.length)
 console.log(scopes.length,'ámbitos',total,'zonas')
}
test().catch(e=>{console.error(e);process.exitCode=1})
