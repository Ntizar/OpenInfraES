// node scripts/comparar-capas.cjs [datos | ficheros.geojson ...] > informe.json
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const {huella}=require('../identidad-capas.js');
function* archivos(p){
  const stat=fs.lstatSync(p);
  if(stat.isDirectory()){
    for(const entry of fs.readdirSync(p).sort())yield* archivos(path.join(p,entry));
  }else if(stat.isFile()&&/\.geojson(\.gz)?$/i.test(p))yield p;
}
async function comparar(paths){
  const inventario=[],omitidos=[],exactos=new Map(),espaciales=new Map();
  function agregar(map,key,item){
    if(!map.has(key))map.set(key,[]);
    map.get(key).push(item);
  }
  for(const archivo of new Set(paths.flatMap(p=>[...archivos(p)]))){
    try{
      const max=64*1024*1024;
      if(fs.statSync(archivo).size>max)throw Error('Supera 64 MiB');
      const buf=fs.readFileSync(archivo);
      const fc=JSON.parse((archivo.endsWith('.gz')?zlib.gunzipSync(buf,{maxOutputLength:max}):buf).toString('utf8'));
      // Un proveedor WFS puede incluir el total remoto de una respuesta parcial.
      // Contar la instantánea recibida, sin habilitarla como respaldo.
      const completa=await huella(fc,false,true);
      if(!fc?.features?.length||!Array.isArray(fc.features))throw Error('Colección vacía o sin entidades');
      const hash=completa||require('node:crypto').createHash('sha256').update(buf).digest('hex');
      const geometria=completa?await huella(fc,true,true):null;
      inventario.push({archivo,revisarFormato:!completa,metodo:completa?"canonico":"bytes",numeroDeclarado:fc.numberMatched??null,sinGeometria:fc.features.filter(f=>f.geometry==null||f.geometry?.coordinates?.length===0).length,origen:fc.source??null,fecha:fc.fecha??fc.year??null,objetos:fc.features.length,hash,geometria});
      if(!completa)continue;
      agregar(exactos,hash,archivo);
      agregar(espaciales,geometria,hash);
    }catch(e){omitidos.push({archivo,motivo:e.message});}
  }
  const elegibles=new Set(inventario.filter(x=>!x.sinGeometria).map(x=>x.archivo));
  const respaldos=[...exactos].filter(([,archivos])=>archivos.length>1&&archivos.every(a=>elegibles.has(a)))
    .map(([hash,archivos])=>({hash,archivos}));
  return {inventario,omitidos,respaldos,
    contenidoIdentico:[...exactos.values()].filter(g=>g.length>1),
    mismaGeometriaOtrosAtributos:[...espaciales.values()].filter(g=>new Set(g).size>1)
      .map(g=>[...new Set(g)].flatMap(h=>exactos.get(h)))};
}
module.exports=comparar;
if(require.main===module)comparar(process.argv.length>2?process.argv.slice(2):['datos'])
  .then(report=>console.log(JSON.stringify(report,null,2)))
  .catch(e=>{console.error(e.message);process.exitCode=1;});
