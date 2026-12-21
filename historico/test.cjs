const assert=require('node:assert/strict');
const compare=require('./aforos.js');
const data=require('./series.json');
const rows=[[2000,100,85,15,15,300,82,''],[2001,150,120,30,20,325,89,'']];
assert.match(compare(rows,2000,2001,1),/50.0 %/);
assert.match(compare(rows,2000,2001,4),/5.00 puntos/);
assert.match(compare(rows,1999,2001,1),/Faltan/);
for (const [ref,msg] of [['NC',/Ruptura/],['M-2-1',/Cambio/],['Duplicado',/duplicado/]]) {
  rows[1][7]=ref;
  assert.match(compare(rows,2000,2001,1),msg);
}
rows[1][7]='';rows[0][1]=0;
assert.match(compare(rows,2000,2001,1),/cero/);
for(const [,,,,x,y,series] of Object.values(data)){
  assert.ok(Number.isFinite(x)&&Number.isFinite(y));
  let prev=1959;
  for(const r of series){
    assert.ok(r.length===11 && r[0]>prev && r[0]<=2022);
    prev=r[0];
  }
}
assert.equal(data['M-1-0'][6].at(-1)[1],119883);
