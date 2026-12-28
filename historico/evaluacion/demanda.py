"""Descarga la matriz diaria y la correspondencia de secciones. Requiere duckdb."""
import subprocess,duckdb,sys
day=sys.argv[1] if len(sys.argv)>1 else '20250318'
base='https://movilidad-opendata.mitma.es/'
for url,out in [('zonificacion/relacion_ine_zonificacionMitma.csv','zonas.csv'),(f'estudios_basicos/por-municipios/viajes/ficheros-diarios/{day[:4]}-{day[4:6]}/{day}_Viajes_municipios.csv.gz','od.gz')]:
    subprocess.run(['curl','-fsSL','--retry','2',base+url,'-o',out],check=True)
duckdb.sql("""COPY (SELECT origen,destino,round(sum(viajes),3) viajes,round(sum(viajes_km),3) pkm, round(sum(if(periodo='08',viajes,0)),3) punta FROM read_csv('od.gz', delim='|',header=true, compression='gzip',types={'origen':'VARCHAR','destino':'VARCHAR','periodo':'VARCHAR'}) GROUP BY 1,2 ORDER BY 1,2) TO 'od.csv'""")
