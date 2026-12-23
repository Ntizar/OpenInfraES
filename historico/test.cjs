#!/usr/bin/env node
/* Pruebas del módulo del visor (historico/aforos.js) contra los datos reales.
 *   node historico/test.cjs
 * Sin dependencias: usa assert de Node y lee historico/datos/.
 */
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const A = require('./aforos.js');

const DATOS = path.join(__dirname, 'datos');
const leer = (rel) => JSON.parse(fs.readFileSync(path.join(DATOS, rel), 'utf8'));
const cat = leer('estaciones.json');
const cob = leer('cobertura.json');
const fu = leer('fuentes.json');
const slug = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
  .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const serieDe = (id) => {
  const e = cat.estaciones[id];
  const sh = leer('series/' + slug(e.prov) + '.json');
  return (sh.estaciones[id] || {}).filas || [];
};

let ok = 0;
function prueba(nombre, fn) { fn(); ok++; console.log('  ok  ' + nombre); }

prueba('E-100-0 1973-1977: filas de la regresión', () => {
  const f = serieDe('E-100-0').filter((r) => r[0] >= 1973 && r[0] <= 1977);
  assert.deepStrictEqual(f.map((r) => [r[0], r[1], r[2], r[3], r[4]]), [
    [1973, 6005, 4933, 892, 14.85], [1974, 5908, 4834, 921, 15.58],
    [1975, 6503, 5295, 1013, 15.57], [1976, 7089, 5751, 1154, 16.27],
    [1977, 7710, 6347, 1171, 15.18]]);
});

prueba('compararFilas: +1.705 veh/día (+28,4 %) entre 1973 y 1977', () => {
  const c = A.compararFilas(serieDe('E-100-0'), 'imd', 1973, 1977);
  assert.strictEqual(c.delta, 1705);
  assert.strictEqual(c.delta_pct, 28.4);
  assert.deepStrictEqual(c.excluidos, []);
});

prueba('el cero anómalo de 1982 se conserva pero sale de la comparación', () => {
  const f = serieDe('E-100-0');
  const y82 = f.find((r) => r[0] === 1982);
  assert.ok(y82, 'la fila de 1982 existe');
  assert.strictEqual(y82[1], 0);
  assert.ok((y82[13] || '').includes('cero_anomalo'));
  const c = A.compararFilas(f, 'imd', 1973, 1982);
  assert.deepStrictEqual(c.excluidos, [1982]);
  assert.strictEqual(c.ultimo[0], 1981);
});

prueba('A-15-1 2022: la versión canónica es la de 2024 (57 días)', () => {
  const f = serieDe('A-15-1').filter((r) => r[0] === 2022);
  assert.strictEqual(f.length, 1);
  assert.strictEqual(f[0][1], 17868);
  assert.strictEqual(f[0][5], 57);
  assert.strictEqual(f[0][10], 2024);
  assert.ok((f[0][13] || '').includes('conflicto_entre_ediciones'));
});

prueba('CSV: cabecera, comillas y filas', () => {
  const csv = A.csvDe([{ codigo: 'A-15-1', localidad: 'CREVILLENTE, "EL"', anio: 2022, imd: 17868 }]);
  const lin = csv.trim().split('\n');
  assert.ok(lin[0].startsWith('codigo,provincia,carretera,pk,localidad,anio,imd,'));
  assert.strictEqual(lin.length, 2);
  assert.ok(lin[1].includes('"CREVILLENTE, ""EL"""'));
});

prueba('colorImd: tramos y sin dato', () => {
  assert.strictEqual(A.colorImd(null), '#64748b');
  assert.strictEqual(A.colorImd(500), '#0ea5e9');
  assert.strictEqual(A.colorImd(60000), '#ef4444');
  for (const v of [0, 1999, 2000, 4999, 5000, 9999, 10000, 24999, 25000, 49999, 50000]) {
    assert.ok(/^#[0-9a-f]{6}$/.test(A.colorImd(v)));
  }
});

prueba('invariantes: toda fila tiene año, fuente válida y página', () => {
  let n = 0;
  for (const id of Object.keys(cat.estaciones)) {
    const e = cat.estaciones[id];
    if (!e.n_anios) continue;
    const filas = serieDe(id);
    assert.strictEqual(filas.length, e.n_anios, 'n_anios no cuadra en ' + id);
    for (const r of filas) {
      assert.ok(Number.isInteger(r[0]) && r[0] >= 1960 && r[0] <= 2026, id + ' año ' + r[0]);
      assert.ok(fu.leyenda[String(r[11])], id + ' fuente ' + r[11]);
      assert.ok(Number.isInteger(r[12]) && r[12] > 0, id + ' página');
      assert.ok(r[1] == null || r[1] >= 0, id + ' IMD negativa');
      n++;
    }
  }
  assert.strictEqual(n, 89252, 'filas canónicas');
});

prueba('invariantes: cobertura por provincia cuadra con el total del año', () => {
  for (const [anio, v] of Object.entries(cob.anios)) {
    const suma = Object.values(v.por_provincia).reduce((a, b) => a + b, 0);
    assert.strictEqual(suma, v.estaciones, 'año ' + anio);
    assert.strictEqual(Object.keys(v.por_provincia).length, v.provincias, 'provincias ' + anio);
    assert.ok(v.estaciones <= cob.max_estaciones_anio);
    if (v.estaciones < 0.5 * cob.max_estaciones_anio) assert.ok(v.muestra_parcial, 'año ' + anio);
  }
  assert.strictEqual(cob.anios['1973'].estaciones, 1);
  assert.strictEqual(cob.max_estaciones_anio, 3369);
});

prueba('invariantes: anual/<año>.json coincide con la cobertura', () => {
  for (const anio of ['1973', '1978', '1990', '2018', '2024']) {
    const d = leer('anual/' + anio + '.json');
    assert.strictEqual(d.filas.length, cob.anios[anio].estaciones, 'año ' + anio);
    for (const f of d.filas) {
      assert.ok(cat.estaciones[f[0]], 'estación ' + f[0]);
      assert.ok(fu.leyenda[String(f[7])]);
    }
  }
});

prueba('invariantes: leyenda de fuentes y cartoteca', () => {
  for (const id of Object.values(fu.leyenda)) {
    const info = fu.fuentes[id];
    assert.ok(info && info.url && /^https:\/\//.test(info.url), 'fuente ' + id);
  }
  assert.strictEqual(fu.cartoteca.length, 4);
  assert.deepStrictEqual(fu.cartoteca.map((m) => m.anio_mapa), [1960, 1969, 1975, 1976]);
  assert.ok(fu.cartoteca.every((m) => m.ficha.startsWith('https://')));
});

prueba('informe: panel fijo, tramos y calidad coherentes', () => {
  const inf = leer('informe.json');
  assert.ok(inf.aviso.includes('no son totales nacionales'));
  assert.strictEqual(inf.ultimo_anio, 2024);
  assert.strictEqual(inf.primer_anio, 1973);
  assert.ok(inf.panel.estaciones > 300, 'panel pequeño');
  const anios = inf.panel.anios.map((x) => x.anio);
  assert.deepStrictEqual(anios, anios.slice().sort((a, b) => a - b));
  assert.strictEqual(inf.panel.anios[0].estaciones, inf.panel.estaciones);
  for (const x of inf.panel.anios) {
    assert.ok(x.fraccion_panel > 0 && x.fraccion_panel <= 1);
    assert.ok(x.mediana_imd > 0);
  }
  assert.ok(inf.panel.anios[0].mediana_imd < inf.panel.anios[inf.panel.anios.length - 1].mediana_imd);
  assert.ok(inf.tramos.length >= 2);
  for (const t of inf.tramos) {
    for (const que of ['provincias', 'carreteras']) {
      const b = t[que];
      assert.strictEqual(b.desde, t.desde);
      assert.strictEqual(b.hasta, t.hasta);
      const v = b.grupos.map((g) => g.mediana_variacion_pct);
      assert.deepStrictEqual(v, v.slice().sort((a, c) => c - a), 'orden ' + que + ' ' + t.desde);
      assert.ok(b.grupos.length <= 25);
      for (const g of b.grupos) assert.ok(g.estaciones >= b.minimo);
    }
  }
  // cobertura coherente con cobertura.json y con el resumen por año
  const ult = inf.resumen.anios[inf.resumen.anios.length - 1];
  assert.strictEqual(ult.anio, 2024);
  assert.strictEqual(ult.cobertura_estaciones, cob.anios['2024'].estaciones);
  assert.strictEqual(ult.muestra_parcial, cob.anios['2024'].muestra_parcial);
  // un año parcial tiene que estar marcado en el informe
  const parciales = inf.cobertura.anios_parciales;
  assert.ok(parciales.includes(1973) && parciales.includes(2024));
  assert.strictEqual(inf.calidad.resumen.filas_canonicas, 89252);
  const pz = inf.pesados.provincias.map((x) => x.mediana_pct_pesados);
  assert.deepStrictEqual(pz, pz.slice().sort((a, c) => c - a));
  assert.strictEqual(inf.pesados.anio, 2024);
});

console.log('\n' + ok + ' pruebas del visor OK');
