// Perfil nacional ligero en memoria. Nunca asigna polígonos ficticios.
function agrupar(features,codes){
 const groups=new Map(),seen=new Set()
 for(const {properties:p,geometry:g} of features){
   const code=p.cod_ine, zone=codes[code]?.[2]
   if(!zone||seen.has(code)||g.type!=='Point'||!g.coordinates.every(Number.isFinite))throw Error(code)
   seen.add(code)
   if(!groups.has(zone))groups.set(zone,{name:p.ccaa,features:[]})
   const group=groups.get(zone)
   if(group.name!==p.ccaa)throw Error(zone)
   group.features.push({geometry:g,properties:{...p,codigo:code,nombre:p.municipio}})
 }
 return groups
}
function indicadoresBase(){
 const note='Perfil MITECO 2023 · Un punto por municipio con ficha. El mapa representa localizaciones, no límites municipales. Faltan 46066, 46152 y 50156 respecto al índice del repositorio.'
 const metrics={}
 for(const [key,name,unit] of [
 ['poblacion_2023','Población 2023','Hab.'],
 ['densidad_hab_km2','Densidad','Hab./km²'],
 ['edad_media','Edad media','Años'],
 ['variacion_pob_14_23','Variación de población 2014–23','%'],
 ['porc_mayores_65','Mayores de 65 años','%'],
 ['porc_extranjeros','Población extranjera','%'],
 ['porc_estudios_superiores','Estudios superiores','%'],
 ['km_hospital','Distancia al hospital','km'],
 ['farmacias','Farmacias','Locales'],
 ['colegios_primaria','Colegios de primaria','Centros'],
 ['cobertura_100mbps','Cobertura de 100 Mbps','%'],
 ['explotaciones_agricolas','Explotaciones agrícolas','Expl.'],
 ['explotaciones_ganaderas','Explotaciones ganaderas','Expl.']
 ])metrics[name]=[unit,p=>Number.isFinite(p[key])?p[key]:null,note]
 return metrics
}
