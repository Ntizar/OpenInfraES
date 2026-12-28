// Inventario común del atlas, el simulador municipal y el proceso por lotes.
const RedFerroviaria = (() => {
const fuentes=['perfil_municipal','nap_paradas_renfe-ave','nap_paradas_cercanias-renfe']
function normalizar(paquetes){
 if(paquetes.length!==fuentes.length)throw Error('Faltan fuentes')
 return paquetes.map(({features},idx)=>{
  if(!Array.isArray(features)||!features.length)throw Error('Sin registros en '+fuentes[idx])
  return features.map(({geometry:g,properties:p})=>{
   const [x,y]=g.coordinates
   if(!Number.isFinite(x)||!Number.isFinite(y)||Math.abs(x)>180||Math.abs(y)>90)throw Error('Coordenadas inválidas')
   if(idx===0){
    if(!/^\d{5}$/.test(p.cod_ine)||!Number.isFinite(p.poblacion_2023)||p.poblacion_2023<0)throw Error('Perfil municipal incompleto')
    return [x,y,String(p.cod_ine),p.municipio,p.provincia,p.ccaa,p.poblacion_2023]
   }
   if(!p.id||!p.nombre)throw Error('Parada incompleta')
   return [x,y,String(p.id),p.nombre]
  })
 })
}
async function cargar(){
 return normalizar(await Promise.all(fuentes.map(async n=>{
   const r=await fetch('../datos/'+n+'.geojson')
   if(!r.ok)throw Error(n+' · '+r.status)
   return r.json()
 })))
}
function inventario([all,long,local]){
 const excluded=['07','35','38','51','52'],m=all.filter(x=>!excluded.includes(x[2].slice(0,2)))
 const ids=new Map([...long,...local].map(x=>[x[2],x]))
 const sites=new Map()
 for(const x of ids.values()){
 if(x[2].startsWith('87')||['79316','94346','94021','96122','94033','22402'].includes(x[2])||/tur.stico/i.test(x[3]))continue
 const key=x[0]+','+x[1]
 if(!sites.has(key))sites.set(key,x)
 }

 if(sites.size<2||new Set(m.map(x=>x[2])).size!==m.length)throw Error('Inventario insuficiente o duplicado')
 return {all,m,s:[...sites.values()]}
}
function atlas(datos){
 const {all,m,s}=inventario(datos)
 const rad=Math.PI/180
 const project=([x,y])=>[Math.cos(y*rad)*Math.cos(x*rad),Math.cos(y*rad)*Math.sin(x*rad),Math.sin(y*rad)]
 const sq=(a,b)=>(a[0]-b[0])**2+(a[1]-b[1])**2+(a[2]-b[2])**2
 const km=d=>12742*Math.asin(Math.min(1,Math.sqrt(d)/2))
 const a=m.map(project),b=s.map(project)
 const base=a.map(p=>{
 let d=Infinity,e=Infinity,j=-1,k=-1
 for(let i=0;i<b.length;i++){let r=sq(p,b[i]);if(r<d){e=d;k=j;d=r;j=i}else if(r<e){e=r;k=i}}
 return [km(d),km(e),j,k,d]
 })
 // Por velocidad: residentes que cruzan el umbral, municipios, residentes con cambio >=10 min, minutos-persona potenciales.
 const fresh=()=>[0,0,0,0,0,0,0,0,0,0,0,0]
 const speeds=[35,50,65],open=m.map(fresh),close=s.map(fresh)
 function add(row,pop,lo,hi){
 for(let v=0;v<3;v++){
 const k=v*4,t=78/speeds[v],diff=(hi-lo)*t
 if(lo*t<=30&&hi*t>30){row[k]+=pop;row[k+1]++}
 if(diff>=10)row[k+2]+=pop
 row[k+3]+=pop*diff
 }}
 for(let i=0;i<m.length;i++){
 const [lo,hi,j,,d]=base[i],pop=m[i][6]
 add(close[j],pop,lo,hi)
 for(let h=0;h<m.length;h++){
 const r=sq(a[i],a[h])
 if(r<d)add(open[h],pop,km(r),lo)
 }}
 function delta(mode,index,i){
 const [lo,hi,j]=base[i]
 return mode==='open'?Math.min(0,km(sq(a[index],a[i]))-lo):j===index?hi-lo:0
 }
 return {all,m,s,base,open,close,delta,speeds}
}

return {fuentes,normalizar,cargar,inventario,atlas}
})()
if(typeof module!=='undefined')module.exports=RedFerroviaria
