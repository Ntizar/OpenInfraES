const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
function escenario() {
  const tiempos = [], pintadas = [], fallos = [];
  let ms = 0;
  const SVG = {extend: () => SVG};
  const crear = vm.runInNewContext(fs.readFileSync(require.resolve("../visor-render.js"), "utf8") +
    "\ncrearColaPintado", {L:{SVG}, setTimeout: f => tiempos.push(f),
    performance:{now: () => ms}, console:{warn: (_, id) => fallos.push(id)}});
  const inventario = [], capas = {}, datos = {};
  function agregar(id, tipo, cantidad, props={}) {
    const c = {id, tipo, ...props};
    inventario.push(c);
    capas[id] = c;
    datos[id] = Array(cantidad);
  }
  function pintar(c) {
    ms += 9;
    if (c.id === "error") throw Error("fallo simulado");
    pintadas.push(c.id);
  }
  const encolar = crear({inventario, capas, datos, pasoPuntos: () => 1, factorTrazo: () => 1,
    mapa:{getZoom:()=>6, getBounds:()=>({}), hasLayer:c=>!!c},
    pintarPuntos:pintar, pintarVector:pintar, recortar:pintar, atenuarCapa(){}});
  return {tiempos, pintadas, fallos, agregar, encolar, capas};
}
test("Una vista nueva reemplaza la pendiente y respeta las bajas", () => {
  const {tiempos, pintadas, agregar, encolar, capas} = escenario();
  agregar("a","punto",1);
  encolar();
  agregar("b","linea",2);
  encolar();
  assert.equal(tiempos.length,1);
  tiempos.shift()();
  assert.deepEqual(pintadas,["b"]);
  delete capas.a;
  tiempos.shift()();
  assert.deepEqual(pintadas,["b"]);
  assert.equal(tiempos.length,0);
});
test("Omite vistas válidas y externas, y sigue tras una excepción", () => {
  const {tiempos, pintadas, fallos, agregar, encolar} = escenario();
  agregar("cache","punto",1,{__nivel:6,__paso:1,__vista:{contains:()=>true}});
  agregar("externa","wms",1);
  encolar();
  assert.equal(tiempos.length,0);
  agregar("error","punto",10);
  agregar("vector","linea",2,{__dibujo:true});
  encolar();
  while (tiempos.length) tiempos.shift()();
  assert.deepEqual(fallos,["error"]);
  assert.deepEqual(pintadas,["vector"]);
});
