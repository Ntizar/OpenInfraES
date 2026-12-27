import gzip,json,collections,zipfile,io,csv,datetime
for d in ['','19','20']:
 a=collections.Counter()
 for l in gzip.open('od'+d+'.gz'):
  if l[12:19] in (b'2807918',b'2807919'):
   s=l.decode().split('|')
   if s[2] in ('2807918','2807919'):a[s[2],s[3],s[1]]+=float(s[13])
 print(d,len(a),flush=True)
 json.dump([[*k,round(v,3)] for k,v in a.items()],open('flows'+d+'.json','w'))
