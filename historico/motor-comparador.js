'use strict';
// Réplica de scripts/linea_od.py para el visor estático. Un sentido y una hora.
function corredor(datos, paradas, p) {
  const {zonas, ajuste, dias, rutas}=datos, pares=[];
  const capacidad=60/p.frecuencia*p.plazas;
  for(let i=0;i<paradas.length;i++)for(let j=i+1;j<paradas.length;j++){
    const o=paradas[i], d=paradas[j], z=zonas[o], k=(o-7901)*21+(d-7901);
    const v=dias.map(a=>a.viajes[k][p.hora]);
    if(!v.every(Number.isFinite))throw Error('Falta cobertura horaria para '+o+' → '+d+'. Cambia la hora o el día.');
    const directa=d in z.coche && z.destinos[d]>0;
    const auto=directa?z.coche[d]/z.destinos[d]:ajuste.cuotas[o+'-'+d];
    const tp=(1-auto)*z.tp/(z.viajes-z.coche.conductores);
    const f=(j-i)/(paradas.length-1);
    const actual=p.actual*f,nuevo=p.acceso+p.bordo*f+p.frecuencia/2;
    const peso=tp*Math.exp(p.beta*(actual-nuevo)),share=tp+auto;
    const viajes=v.reduce((x,y)=>x+y)/v.length;
    const demanda=viajes*p.cobertura/100*share*peso/(peso+share);
    if(!Number.isFinite(demanda)||!share)throw Error('Sin cuota modal válida');
    pares.push({i,j,o,d,actual,nuevo,viajes,demanda,auto: auto/share,base:directa?'EDM':'Ajuste'});
  }
  const sumar=(a,k)=>a.reduce((s,r)=>s+r[k],0);
  const tramos=paradas.slice(1).map((_,i)=>pares.filter(r=>r.i<=i&&i<r.j));
  const solicitudes=tramos.map(a=>sumar(a,'demanda')),vias={};
  for(const r of pares){
    r.viajeros=r.demanda*Math.min(1,capacidad/Math.max(1e-12,...solicitudes.slice(r.i,r.j)));
    r.coches=r.viajeros*r.auto;
    r.horas=r.viajeros*(1-r.auto)*(r.actual-r.nuevo)/60;
    for(const [via,w] of Object.entries(rutas.pares[r.o+'-'+r.d]))vias[via]=(vias[via]||0)+w*r.coches;
  }
  return {pares,capacidad,solicitudes,vias,carga:tramos.map(a=>sumar(a,'viajeros')),
    viajeros:sumar(pares,'viajeros'),demanda:sumar(pares,'demanda'),vehiculos:sumar(pares,'coches'),horas:sumar(pares,'horas')};
}
function contraste(rows){
  const valid=rows.filter(r=>Number.isFinite(r.a)&&Number.isFinite(r.b)&&r.a+r.b>0);
  if(!valid.length)return null;
  const mean=f=>valid.reduce((s,r)=>s+f(r.a,r.b),0)/valid.length;
  return {n:valid.length,mae:mean((a,b)=>Math.abs(a-b)),rmse:Math.sqrt(mean((a,b)=>(a-b)**2)),sesgo:mean((a,b)=>a-b)};
}
if(typeof module!=='undefined')module.exports={corredor,contraste};
