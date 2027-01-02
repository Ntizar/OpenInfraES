// Ejecuta únicamente los registros del visor. El servidor Python no necesita Node.
const fs = require("node:fs"), vm = require("node:vm");
const leer = nombre => fs.readFileSync(__dirname + "/../" + nombre, "utf8");
const bloque = leer("index.html").match(/registrarSeriesTerritoriales\(CAPAS\);[\s\S]*?(?=function consultaVectorial\()/);
if (!bloque) throw Error("Falta el bloque de registro del visor");
const vistas = vm.runInNewContext([
  leer("territorio/capas-locales.js"), leer("series-territorio.js"),
  "const CAPAS=[]; capasLocales.registrar(CAPAS);", bloque[0],
  "CAPAS.map(({id,grupo,subgrupo,label,tipo,zoomMin,url,nota})=>({id,grupo,subgrupo:subgrupo||grupo,etiqueta:label,tipo,zoomMin,url,nota}))"
].join("\n"), {}, {timeout:2000});
if(new Set(vistas.map(v=>v.id)).size!==vistas.length) throw Error("Vista duplicada");
const ruta = "scripts/vistas_dinamicas.json";
const salida = "[\n"+vistas.map(v=>JSON.stringify(v)).join(",\n")+"\n]\n";
if(process.argv.includes("--check")){
  if(leer(ruta)!==salida) throw Error("Regenera con node scripts/vistas_dinamicas.cjs");
}else fs.writeFileSync(__dirname+"/../"+ruta,salida);
console.log(vistas.length,"vistas dinámicas");
