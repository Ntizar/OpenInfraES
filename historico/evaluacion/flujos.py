import duckdb,json
out={}
for d in ['20230314','20240312','20250318']:
 rows=duckdb.sql(f"""select origen,round(sum(viajes)),round(sum(viajes_km)),round(sum(if(periodo='08',viajes,0))),count(distinct destino) from read_csv('{d}.gz',compression='gzip',delim='|',header=true,all_varchar=false,types={{'origen':'VARCHAR','destino':'VARCHAR','periodo':'VARCHAR'}}) where origen!=destino and origen!='externo' and destino!='externo' group by 1 order by 1""").fetchall()
 out[d]=[r for r in rows if r[0][:2].isdigit()]
 print(d,len(out[d]),sum(r[1] for r in out[d]))
json.dump(out,open('flujos.json','w'))
