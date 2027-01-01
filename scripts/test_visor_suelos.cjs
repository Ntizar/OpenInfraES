// Ejecutar con node scripts/test_visor_suelos.cjs desde la raíz.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const html = fs.readFileSync('index.html','utf8');
const read = path => JSON.parse(fs.readFileSync(path,'utf8'));
const id = 'suelos-espana';
const datos = {[id]:read('datos/suelos-espana.geojson').features};
const ordenes = new Set(datos[id].map(f => f.properties.orden_suelo));
const catalogo = read('datos/capas.json').capas;
assert.equal(catalogo.find(c => c.id === id).color_campo, 'orden_suelo');
assert.equal(new Set(catalogo.map(c => c.id)).size, catalogo.length);
assert.ok(!catalogo.some(c => c.grupo === 'Madrid'));
const paleta = fs.readFileSync("visor-inventario.js","utf8").match(/colorCampo:"orden_suelo", colores:\{([^}]+)\}/)[1];
assert.ok(ordenes.size >= 10);
const colores = new Set();
for (const orden of ordenes) {
  const entrada = paleta.split(',').find(v => v.startsWith(orden + ':'));
  assert.ok(entrada, orden);
  colores.add(entrada.split(':')[1]);
}
assert.equal(colores.size, ordenes.size);
const funciones = html.slice(html.indexOf('function analizarCapa('),html.indexOf('function abrirInfoCapa('));
const resumen = new Function('datos','CAPAS', 'let INFO_CAPA;const RESUMEN_CAT={},RESUMEN_NUM={},nf=String,esc=String;'+funciones+';return bloqueResumen(CAPAS[0].id)');
const salida = resumen(datos,[{id,colorCampo:'orden_suelo'}]);
for (const orden of ordenes) assert.ok(salida.includes('>'+orden+'<'));
assert.ok(resumen({nueva:['a','b','a'].map(tipo => ({properties:{tipo}}))},[{id:'nueva'}]).includes('>a<'));
