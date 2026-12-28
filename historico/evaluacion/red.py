"""Extrae ejes viarios de un PBF de Geofabrik. Uso: python red.py spain.osm.pbf"""
import osmium as o,struct,sys
speed=dict(motorway=100,trunk=85,primary=70,secondary=60,tertiary=50,unclassified=35)
speed.update({k+'_link':35 for k in list(speed)})
stream=o.FileProcessor(sys.argv[1],o.osm.NODE|o.osm.WAY).with_locations('sparse_mem_array').with_filter(o.filter.EntityFilter(o.osm.WAY)).with_filter(o.filter.TagFilter(*( ('highway',k) for k in speed)))
with open('ways.bin','wb') as out:
    count=0
    for w in stream:
        t=w.tags
        if t.get('motorcar',t.get('motor_vehicle',t.get('access'))) in ('private','no') or t.get('area')=='yes':continue
        v=speed[t['highway']]
        lim=t.get('maxspeed','')
        if lim.isdigit() and int(lim)>0:v=min(v,int(lim))
        one=t.get('oneway','yes' if t.get('junction')=='roundabout' or t['highway']=='motorway' else 'no')
        ns=[(n.ref,n.location.x,n.location.y) for n in w.nodes if n.location.valid()]
        if one=='-1':ns.reverse()
        if len(ns)<2:continue
        out.write(struct.pack('<iii',len(ns),v,int(one in ('yes','true','1','-1'))))
        out.write(b''.join(struct.pack('<qii',*n) for n in ns))
        count+=1
        if count%200000==0:print(count,flush=True)
