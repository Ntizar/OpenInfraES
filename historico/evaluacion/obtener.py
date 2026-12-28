import subprocess,urllib.parse,concurrent.futures
from pathlib import Path
sel="codi_organ,nom_organ,codi_expedient,numero_lot,denominacio,descripcio_lot,import_adjudicacio_sense,data_formalitzacio_contracte,enllac_publicacio"
where="data_formalitzacio_contracte >= '2022-01-01T00:00:00' AND import_adjudicacio_sense IS NOT NULL AND (lower(denominacio) like '%transport escolar%' OR lower(denominacio) like '%transport a demanda%' OR lower(denominacio) like '%transport urbà%')"
urls={'cat.json':'https://analisi.transparenciacatalunya.cat/resource/ybgg-dgi6.json?'+urllib.parse.urlencode({'$select':sel,'$where':where,'$limit':50000,'$order':'data_formalitzacio_contracte DESC,codi_organ,codi_expedient,numero_lot'}),'crtm.zip':'https://crtm.maps.arcgis.com/sharing/rest/content/items/885399f83408473c8d815e40c5e702b7/data','renfe.zip':'https://ssl.renfe.com/ftransit/Fichero_CER_FOMENTO/fomento_transit.zip'}
for n in [49359,49360,49361]:urls[f'{n}.csv']=f'https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{n}.csv'
for day in ['20230314','20240312','20250318']:
 urls[day+'.gz']='https://movilidad-opendata.mitma.es/estudios_basicos/por-municipios/viajes/ficheros-diarios/'+day[:4]+'-03/'+day+'_Viajes_municipios.csv.gz'
urls['estaciones.csv']='https://data.renfe.com/dataset/bad45d4d-b809-40bd-8abb-d7f2c8bc9214/resource/566dcfa2-4c02-48bf-99c9-a7606a097073/download/viajeros_por_franja_csv.csv'
urls['zonas.csv']='https://movilidad-opendata.mitma.es/zonificacion/relacion_ine_zonificacionMitma.csv'
def download(k):
 if not Path(k).exists():
  subprocess.run(['curl','-fsSL','--retry','2',urls[k],'-o',k+'.tmp'],check=True)
  Path(k+'.tmp').rename(k)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(4) as e:list(e.map(download,urls))
