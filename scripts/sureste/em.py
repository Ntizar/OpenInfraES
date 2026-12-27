import zipfile,io,csv,collections,json
a=collections.Counter()
z=zipfile.ZipFile('emt.zip')
for y in range(2019,2027):
 f=io.TextIOWrapper(z.open(str(y)+'_dem_linea_franja.csv') if y!=2026 else open('emt.csv','rb'),encoding='utf-8-sig')
 rows=csv.reader(f,delimiter=';');print(next(rows),flush=True)
 for date,line,h,n in rows:
  if line in ('159','145','130','142','100','071','054','058','103','143','140','106','405'):
   a[line,date[:7],h]+=int(n)
json.dump([[*k,v] for k,v in sorted(a.items())],open('em.json','w'))
