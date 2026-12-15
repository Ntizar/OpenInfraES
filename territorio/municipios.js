// Adaptador municipal. Mantiene separadas las cifras de distrito y municipio.
function municipales(cfg,geo,table,results){
 const metrics={}
 const add=(name,unit,fn,note)=>{metrics[name]=[unit,fn,note]}
 const transport='Inventario NAP. Puntos dentro del término según cartografía simplificada. Cero indica ausencia de registros asignados, no ausencia de servicio. Una estación y un acceso de San Fernando quedan fuera del contorno.'
 const electionNote='Municipales del 28 de mayo de 2023 · RTVE / Interior. El margen usa votos válidos y se omite si los votos por listas no cuadran.'
 const popNote='Perfil municipal MITECO 2023. Las tasas usan población de 2023 como referencia.'
 const dgt='DGT 2024 · Cinco municipios sin información. Los recuentos no miden el riesgo individual por viaje.'
 const cols=new Set(table.campos)
 for(const f of geo.features){
   const code=String(f.properties[cfg.clave]).padStart(5,'0')
   const values=table.filas[code]
   if(!values || values.length!==table.campos.length)throw Error(code)
   const p=f.properties=Object.fromEntries(table.campos.map((k,i)=>[k,values[i]]))
   p.codigo=code
   if(results){
     const e=p.e=results[code]
     e.ranking=[...e.partidos].sort((a,b)=>b[2]-a[2])
     e.comparable=e.ranking.reduce((a,b)=>a+b[2],0)===e.emitidos-e.blancos-e.nulos
   }
 }
 if(geo.features.length!==cfg.municipios)throw Error('Cobertura')
 if(results){
   add('28M · Participación','%',(_,e)=>pct(e.emitidos,e.emitidos+e.abstenciones),electionNote)
   add('28M · Abstención','%',(_,e)=>pct(e.abstenciones,e.emitidos+e.abstenciones),electionNote)
   add('28M · Votos emitidos','Votos',(_,e)=>e.emitidos,electionNote)
   add('28M · Voto blanco / válidos','%',(_,e)=>pct(e.blancos,e.emitidos-e.nulos),electionNote)
   add('28M · Voto nulo / emitidos','%',(_,e)=>pct(e.nulos,e.emitidos),electionNote)
   add('28M · Margen de victoria','pp',(_,e)=>e.comparable&&e.ranking.length>1?pct(e.ranking[0][2]-e.ranking[1][2],e.emitidos-e.nulos):null,electionNote)
   const labels=new Map()
   for(const e of Object.values(results))for(const [name] of e.partidos)labels.set(name,(labels.get(name)||0)+1)
   for(const [name,count] of [...labels].sort((a,b)=>b[1]-a[1])){
     if(count<5)continue
     add('28M · '+name,'%',(_,e)=>{
       const party=e.partidos.find(p=>p[0]===name)
       return e.comparable&&party?pct(party[2],e.emitidos-e.nulos):null
     },'28M · Votos sobre válidos. Solo siglas idénticas. Gris si falta la candidatura o el recuento no es aditivo. Las coaliciones se mantienen separadas.')
   }
   add('28M · Concejales','Ediles',(_,e)=>e.partidos.reduce((s,p)=>s+p[1],0),electionNote)
 }
 for(const [field,title,unit,note] of [
 ['cercanias','Cercanías · puntos NAP','Puntos',transport],
 ['metro','Metro · registros de estación','Puntos',transport],
 ['accesos_metro','Metro · accesos','Puntos',transport],
 ['km_hospital','Distancia al hospital','km',popNote],
 ['siniestros_con_victimas','Siniestros con víctimas 2024','Casos',dgt],
 ['hospitalizados','Hospitalizados 2024','Personas',dgt],
 ['fallecidos','Fallecidos 2024','Personas',dgt],
 ['peatones_heridos_graves','Peatones graves 2024','Personas',dgt],
 ['bicicletas_heridos_graves','Ciclistas graves 2024','Personas',dgt],
 ['motocicletas_heridos_graves','Motoristas graves 2024','Personas',dgt],
 ['poblacion_2023','Población 2023','Hab.',popNote],
 ['densidad_hab_km2','Densidad','Hab./km²',popNote],
 ['edad_media','Edad media','Años',popNote],
 ['variacion_pob_14_23','Variación de población 2014–23','%',popNote],
 ['porc_mayores_65','Mayores de 65 años','%',popNote],
 ['porc_extranjeros','Población extranjera','%',popNote],
 ['cobertura_100mbps','Cobertura de 100 Mbps','%',popNote],
 ['farmacias','Farmacias','Locales',popNote],
 ['colegios_primaria','Colegios de primaria','Centros',popNote],
 ['afiliados','Afiliación · dic. 2025','Personas','Seguridad Social · último día de diciembre.'],
 ['compraventas','Compraventas 2025','Viviendas','Suma de los cuatro trimestres.'],
 ['nueva','Compraventas de vivienda nueva 2025','Viviendas','Suma de los cuatro trimestres.'],
 ['usada','Compraventas de vivienda usada 2025','Viviendas','Suma de los cuatro trimestres.'],
 ['centros','Centros educativos','Centros','Centros en alta geolocalizados.'],
 ['desfibriladores','Desfibriladores externos','Equipos','Registros geolocalizados fuera del ámbito sanitario.']
 ]){
   if(!cols.has(field))continue
   add(title,unit,p=>p[field],note)
   if(cols.has('poblacion_2023')&&['farmacias','centros','desfibriladores','siniestros_con_victimas','cercanias','metro'].includes(field))
     add(title+' / 10.000 hab.','Por 10 mil',p=>p[field]==null||!p.poblacion_2023?null:10000*p[field]/p.poblacion_2023,note+' Base demográfica de 2023.')
 }
 return metrics
}
function detalleMunicipal(d,p){
 const line=document.createElement('p')
 line.textContent='INE '+p.codigo+' · '+fmt(p.poblacion_2023)+' habitantes (2023)'
 d.append(line)
 if(!p.e)return
 const e=p.e,src=document.createElement('a')
 src.href=e.url
 src.textContent='28M · RTVE · '+fmt(e.emitidos)+' votos emitidos'
 d.append(src)
 const summary=document.createElement('p')
 summary.textContent=fmt(e.abstenciones)+' abstenciones · '+fmt(e.blancos)+' blancos · '+fmt(e.nulos)+' nulos'
 if(!e.comparable)summary.textContent+=' · Recuentos por candidatura no aditivos. Sin margen de victoria.'
 d.append(summary)
 const table=document.createElement('table')
 for(const row of [['Lista','Votos','Ediles'],...e.ranking.map(([n,s,v])=>[n,fmt(v),fmt(s)])]){
   const tr=table.insertRow()
   for(const value of row)tr.insertCell().textContent=value
 }
 d.append(table)
}
