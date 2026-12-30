const s=require('fs').readFileSync('index.html','utf8'), assert=require('node:assert/strict')
for(const [,a,b] of s.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g))if(!a.includes('json'))new Function(b)
const {rows,query,uso,aforo}=new Function('const CAPAS=[];'+s.slice(s.indexOf('const IDEE_VECTORES'),s.indexOf('// SIGEOF:'))+s.slice(s.indexOf('function consultaVectorial'),s.indexOf('function limpiarIDEE'))+'return {rows:CAPAS,query:consultaVectorial,uso:prepararUsoSIU,aforo:prepararAforoHistorico}')()
assert.equal(new Set(rows.map(r=>r.id)).size,rows.length)
assert.equal(new Set(rows.map(r=>r.url)).size,rows.length)
const siu=rows.filter(c=>c.id.startsWith("siu-"))
assert.equal(rows.filter(c=>c.id.startsWith("igme-tema-")).length,51)
assert.equal(rows.filter(c=>c.aforoHistorico).length,10)
assert.equal(rows.filter(c=>c.id.startsWith("tent-param-")).length,3)
for(const [v,expected] of [[null,undefined],[-1,undefined],["",undefined],[0,"0–999"],[999,"0–999"],[1000,"1.000–4.999"],[5000,"5.000–14.999"],[15000,"15.000–39.999"],[40000,"40.000 o más"]]){
  for(const key of ["imd_total","IMD_total"]){
    const p={[key]:v}; aforo(p); assert.equal(p["IMD (veh/día)"],expected)
  }
}
assert.equal(siu.length,17)
for(const r of rows){
 const url=new URL(query(r,'-4,40,-3,41'))
 assert.equal(url.searchParams.get(r.arcgis?'geometry':'bbox'),'-4,40,-3,41')
 assert.equal(url.searchParams.get('f'),r.arcgis?'geojson':'json')
 assert.equal(r.on,false)
}
for(const key of ['COD_SIU','GIS_SIU.SIU.SIOSE_2011_WM.CodSIU','CODSIU']){
 const p={[key]:12}; uso(p)
 assert.equal(p['Categoría SIU'],'Infraestructuras de transporte')
}
assert(query({sigeof:true,url:'test'},'bbox').includes('/query?'))
// Inventario para comparar orígenes y años sin descargar los objetos.
console.table(rows.map(({id,label,url,zoomMin})=>({id,label,url,zoomMin})))
if(process.argv.includes('--vivo')) (async()=>{
  for(const c of rows.filter(c=>c.arcgis)){
    try {
      const url=new URL(query(c,'-3.68,40.31,-3.49,40.45'))
      url.searchParams.set('resultRecordCount','1')
      const response=await fetch(url,{signal:AbortSignal.timeout(20000)})
      assert(response.ok,String(response.status))
      const fc=await response.json()
      assert(Array.isArray(fc.features),JSON.stringify(fc.error))
      console.log(c.id,fc.features.length?'GeoJSON correcto':'Sin objetos en esta vista')
    } catch(e){ console.error(c.id,e.message);process.exitCode=1 }
  }
})()