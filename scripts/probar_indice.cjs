// node scripts/probar_indice.cjs [número de objetos]
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const html = fs.readFileSync(__dirname + '/../index.html', 'utf8');
for (const [,script] of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) new vm.Script(script);
const motor = ['visor-render.js','visor-indicadores.js'].map(f=>fs.readFileSync(__dirname+'/../'+f,'utf8')).join('\n');
const parte = (a,b) => motor.slice(motor.indexOf(a),motor.indexOf(b,motor.indexOf(a)));
const cola = [];
const ctx = {performance, window:{requestIdleCallback: fn=>cola.push(fn)}};
vm.runInNewContext(parte('const indicesPuntos', 'function pasoPuntos') +
                   parte('function puntoDe(', '\n}') + '\n}' +
                   parte('function capasUnicas(', 'function contarAemet'),ctx);
assert.equal(ctx.capasUnicas({a:{},b:{},c:{alias_de:'a'}}).length,2);
const total = Number(process.argv[2] || 100000);
let semilla = 17;
const azar = () => (semilla = semilla * 16807 % 2147483647) / 2147483647;
const datos = Array.from({length:total},(_,i) => {
  const p = [-9+azar()*13, 36+azar()*8];
  return {geometry:{coordinates:i%10?p:[p]}};
});
datos[0].geometry = null;
datos[1].geometry.coordinates = [-3.75,40.5];
const cajas = [[40.5,40.75,-3.75,-3.5],[35,45,-10,6],[1,2,-1,1]];
for(let i=0;i<20;i++) cajas.push([40+i/100,40.3+i/100,-3.8,-3.5]);
let completo=0, indice=0, inicial;
for(const caja of cajas){
  const [s,n,o,e] = caja;
  const dentro = f => {
    const p = f.geometry?.coordinates;
    if (!p) return false;
    const [x,y] = Array.isArray(p[0]) ? p[0] : p;
    return y>=s && y<=n && x>=o && x<=e;
  };
  const t = performance.now(), ref = datos.filter(dentro), u = performance.now();
  const actual = ctx.candidatosPuntos(datos,...caja).filter(dentro);
  const duracion = performance.now()-u;
  while (cola.length) cola.shift()();
  if(inicial === undefined) inicial = duracion;
  else if(caja[0]>=40) {completo += u-t; indice += duracion;}
  assert.equal(actual.length,ref.length);
  actual.forEach((f,i)=>assert.equal(f,ref[i]));
}
console.log({total, vistas:cajas.length, primeraConsultaMs:inicial, barrido20Ms:completo, indice20Ms:indice});
