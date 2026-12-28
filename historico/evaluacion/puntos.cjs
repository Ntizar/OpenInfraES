const fs=require('node:fs'),path=require('node:path')
const source=fs.readFileSync(path.join(__dirname,'../atlas-ferroviario.html'),'utf8').split('<script>')[1].split('if(typeof module')[0]
const atlas=Function(source+';return atlas')()
const {m,s}=atlas(['perfil_municipal','nap_paradas_renfe-ave','nap_paradas_cercanias-renfe'].map(x=>JSON.parse(fs.readFileSync(path.join(__dirname,'../../datos/'+x+'.geojson'),'utf8')).features.map(({geometry:g,properties:p})=>[...g.coordinates.slice(0,2),...(p.cod_ine?[p.cod_ine,p.municipio,p.provincia,p.ccaa,p.poblacion_2023]:[p.id,p.nombre])])))
fs.writeFileSync('points.txt',m.length+'\n'+[...m,...s].map(x=>x[0]+' '+x[1]).join('\n'))
fs.writeFileSync('ms.json',JSON.stringify([m,s]))
