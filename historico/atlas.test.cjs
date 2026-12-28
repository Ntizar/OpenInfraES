const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path')
const source=fs.readFileSync(path.join(__dirname,'atlas-ferroviario.html'),'utf8').split('<script>')[1].split('if(typeof module')[0]
const atlas=Function(source+';return atlas')()
const {m,s,base,open,close,delta,speeds}=atlas(['perfil_municipal','nap_paradas_renfe-ave','nap_paradas_cercanias-renfe'].map(x=>JSON.parse(fs.readFileSync(path.join(__dirname,'../datos/'+x+'.geojson'),'utf8')).features.map(({geometry:g,properties:p})=>[...g.coordinates.slice(0,2),...(p.cod_ine?[p.cod_ine,p.municipio,p.provincia,p.ccaa,p.poblacion_2023]:[p.id,p.nombre])])))
console.log(m.length,s.length,m.reduce((n,x)=>n+x[6],0))
for(let v=0;v<3;v++){
 const k=v*4
 const lost=m.reduce((n,x,i)=>n+(base[i][0]*78/speeds[v]>30?x[6]:0),0)
 console.log('fuera',lost)
 for(const [mode,rows,points] of [['open',open,m],['close',close,s]]){
 let top=rows.map((r,i)=>i).sort((a,b)=>rows[b][k]-rows[a][k])
 console.log(mode,rows.filter(r=>r[k]>0).length,top.slice(0,4).map(i=>[points[i][3],rows[i][k]]))
 for(const h of [top[0],0,rows.length-1]){
 let n=0
 for(let i=0;i<m.length;i++){
 const d=delta(mode,h,i),a=base[i][0]*78/speeds[v],b=a+d*78/speeds[v]
 assert(mode==='open'?d<=0:d>=0)
 if((a<=30)!==(b<=30))n+=m[i][6]
 }
 assert.equal(n,rows[h][k])
 }
 }}
console.log('Buitrago',open[m.findIndex(x=>x[2]==='28027')])
