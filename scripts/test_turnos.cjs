const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const crear = vm.runInNewContext(fs.readFileSync(require.resolve("../visor-capas.js"), "utf8") + "\ncrearTurnos");
test("Cancelar en espera no necesita que acabe la descarga activa", async () => {
  const turno = crear(() => 1);
  const control = new AbortController();
  let liberar, llamadas = 0;
  const primera = turno(() => new Promise(resolve => { liberar = resolve; }));
  const segunda = turno(() => llamadas++, control.signal);
  const tercera = turno(() => ++llamadas);
  control.abort();
  await assert.rejects(segunda, {name:"AbortError"});
  assert.equal(llamadas, 0);
  liberar();
  await primera;
  assert.equal(await tercera, 1);
});
test("Un fallo no bloquea la siguiente petición", async () => {
  const turno = crear(() => 1);
  const fallo = turno(() => { throw Error("red"); });
  const siguiente = turno(() => 42);
  await assert.rejects(fallo, /red/);
  assert.equal(await siguiente, 42);
});
