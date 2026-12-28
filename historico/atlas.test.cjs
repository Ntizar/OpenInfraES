const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path')
const red=require('./red-ferroviaria.js')
const datos=red.normalizar(red.fuentes.map(x=>JSON.parse(fs.readFileSync(path.join(__dirname,'./../datos/'+x+'.geojson'),'utf8'))))
const {m,s,base,open,close,delta,speeds}=red.atlas(datos)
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
