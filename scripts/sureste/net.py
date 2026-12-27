import osmium,json
class Net(osmium.SimpleHandler):
 def __init__(self):
  super().__init__();self.edges=[];self.turns=[]
 def way(self,w):
  t=w.tags;h=t.get('highway')
  if h not in 'motorway motorway_link trunk trunk_link primary primary_link secondary secondary_link tertiary tertiary_link unclassified residential living_street'.split() or t.get('motorcar',t.get('motor_vehicle',t.get('access'))) in ('no','private'):return
  nodes=[(n.ref,round(n.lon,6),round(n.lat,6)) for n in w.nodes]
  if not any(-3.97<x<-3.30 and 40.2<y<40.63 for _,x,y in nodes):return
  o=t.get('oneway','yes' if h=='motorway' or t.get('junction')=='roundabout' else 'no')
  self.edges.append((w.id,h,t.get('ref',''),t.get('name',''),o,t.get('lanes'),nodes))
 def relation(self,r):
  if r.tags.get('type')=='restriction' and 'motorcar' not in r.tags.get('except',''):
   m={x.role:x.ref for x in r.members}
   if len(r.members)==3 and all(k in m for k in ['via','from','to']) and any(x.role=='via' and x.type=='n' for x in r.members): self.turns.append([m['from'],m['via'],m['to'],r.tags.get('restriction','')])
n=Net();n.apply_file('madrid.pbf',locations=True,idx='flex_mem');print(len(n.edges),len(n.turns));json.dump([n.edges,n.turns],open('net.json','w'))
