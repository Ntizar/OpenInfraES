// Desde la raíz del repo: node territorio/auditar_provincias.cjs
const assert=require('node:assert/strict')
const fs=require('node:fs')
const path=require('node:path')
const vm=require('node:vm')
const read=file=>fs.readFileSync(path.resolve(__dirname,file),'utf8')
const json=file=>JSON.parse(read(file))
const lib={pct:(x,y)=>y?100*x/y:null}
vm.runInNewContext(read('municipios.js'),lib)
new vm.Script(read('index.html').split('<script>')[1].split('</script>')[0])
const {provincias}=json('provincias.json')
assert.equal(new Set(provincias.map(p=>p.codigo)).size,52)
const ids=new Set()
let count=0
for(const meta of provincias){
 const geo=json(meta.geometria), table=json(meta.fichero)
 const votes=meta.codigo==='28'?json('13-28m.json'):null
 const cfg={clave:'cod_ine',municipios:meta.municipios}
 const metrics=lib.municipales(cfg,geo,table,votes)
 let population=0
 for(const {properties:p,geometry:g} of geo.features){
  assert(p.codigo.startsWith(meta.codigo)&&!ids.has(p.codigo),p.codigo)
  ids.add(p.codigo)
  assert(['Polygon','MultiPolygon'].includes(g.type))
  assert(Number.isFinite(p.poblacion))
  population+=p.poblacion
  for(const [name,[,get]] of Object.entries(metrics)){
   const value=get(p,p.e)
   assert(value===null||Number.isFinite(value),p.codigo+' '+name)
   count++
  }
 }
 assert.equal(population,meta.poblacion,meta.codigo)
}
const fake={features:[1,1].map(()=>({properties:{cod_ine:'01001'}}))}
assert.throws(()=>lib.municipales({clave:'cod_ine',municipios:2},fake,
 {campos:['nombre'],filas:{'01001':['A'],'01002':['B']}}),/repetido/)
assert(!read('municipios.js').includes('Aeropuerto más cercano'))
console.log(provincias.length,'provincias',ids.size,'municipios',count,'valores comprobados')
