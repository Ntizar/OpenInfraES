import pandas as pd, json
p=json.load(open('params.json'))
r=p['descuento'];h=p['anos'];ann=h if not r else (1-(1+r)**-h)/r
for name in ['aperturas','cierres']:
    d=pd.read_csv(name+'.csv',dtype={'ine':str,'id':str})
    for q in [.0025,.01,.03]:
        benefit=(d.horas*p['valor_hora']+d.tCO2*p['carbono_t'])
        col='VAN_'+str(int(q*10000))+'pb'
        d[col]=d.VAN+ann*benefit*(q/p['captacion']-1)
        print(name,col,(d[col]>0).sum())
    d.to_csv(name+'_sensibilidad.csv',index=False)
