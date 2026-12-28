import io
import pandas as pd,zipfile,json
from datetime import datetime
def run(filename):
 z=zipfile.ZipFile(filename)
 def read(s):
  df=pd.read_csv(z.open(s+'.txt'),dtype=str,keep_default_na=False)
  df.columns=df.columns.str.strip()
  return df.apply(lambda x:x.str.strip())
 c=read('calendar');t=read('trips');routes=read('routes')
 assert t.trip_id.is_unique and routes.route_id.is_unique
 if 'frequencies.txt' in z.namelist():assert not len(read('frequencies'))
 dates=read('calendar_dates') if 'calendar_dates.txt' in z.namelist() else None
 out=routes.set_index('route_id')[['route_short_name','route_long_name']]
 times=pd.read_csv(z.open('stop_times.txt'),usecols=[0,2,3,4],dtype=str,keep_default_na=False)
 times.columns=['trip','hour','stop','seq']
 times.seq=times.seq.astype(int)
 times=times[times.seq<times.groupby('trip').seq.transform('max')].copy()
 times.hour=times.hour.str.strip().str.slice(0,5)
 times.stop=times.stop.str.strip()
 stops=read('stops').set_index('stop_id')[['stop_name']]
 for day,wd in [('20261229','tuesday'),('20270103','sunday')]:
  sv=set(c.loc[(c.start_date<=day)&(c.end_date>=day)&(c[wd]=='1'),'service_id'])
  if dates is not None:
   a=dates[dates.date==day]
   sv.update(a.loc[a.exception_type=='1','service_id']);sv.difference_update(a.loc[a.exception_type=='2','service_id'])
  x=t[t.service_id.isin(sv)]
  subset=times[times.trip.isin(x.trip_id)]
  stops[day]=subset.groupby('stop').trip.nunique()
  if wd=='tuesday':
   stops['primera']=subset.groupby('stop').hour.min()
   stops['ultima']=subset.groupby('stop').hour.max()
  out[day]=x.groupby('route_id').size()
  assert len(x)>0 and out[day].sum()==len(x)
  print(filename,day,len(x),x.route_id.nunique())
 stops=stops.dropna(subset=['20261229','20270103'],how='all').fillna({'primera':'—','ultima':'—'}).fillna(0)
 json.dump(stops.reset_index().values.tolist(),open(filename+'.json','w'),ensure_ascii=False)
 return out.fillna(0).loc[lambda q:q.iloc[:,2:].sum(axis=1)>0].reset_index().values.tolist()
json.dump([run('crtm.zip'),run('renfe.zip')],open('oferta.json','w'),ensure_ascii=False)
