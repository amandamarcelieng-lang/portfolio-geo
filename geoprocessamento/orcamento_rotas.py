import json,csv,numpy as np,sys
from pathlib import Path
R=str(Path(__file__).resolve().parent.parent/'estudos/coletor-itaipu')+'/'
SAIDA=sys.argv[1] if len(sys.argv)>1 else 'saida'
TUBO={150:110.81,200:184.92,250:286.70,300:438.02,350:578.46,400:718.90,450:473.42,500:473.42,600:580.54,700:754.46}
X={'A':11,'B':5,'C':6}
mc=json.load(open(R+'multicriterio.json'))
cot=list(csv.DictReader(open(R+'cotas_rotas_ABC_20m.csv',encoding='utf-8-sig'),delimiter=';'))
n=lambda v:float(v.replace(',','.'))
out={}
for r in 'ABC':
    q=json.load(open(f'{SAIDA}/{r}/quantitativos.json'))
    it={'Tubos (fornecimento e assentamento)':sum(TUBO[int(d)]*l for d,l in q['dn'].items()),
     'Escavação':q['esc']*9.91,'Escoramento':q['escora']*73.50,
     'Lastro e reaterro':q['lastro']*84.01+q['reat']*77.72,
     'Recomposição do pavimento':q['pav']*(0.05*1532.31+0.15*(31.85+84.01)),
     'Poços de visita':sum(1405.08+max(0,h-1.35)*614.15 for h in q['pv']),
     'Travessias de curso d\'água':X[r]*65000,
     'Estação elevatória (ordem de grandeza)':134425*1.5**-0.4818*1.5*2*2.8}
    sub=sum(it.values()); it['BDI 24,18%']=sub*0.2418; tot=sub*1.2418
    z=[n(c['cota_terreno_m']) for c in cot if c['rota']==r]; d=[n(c['dist_pv01_m']) for c in cot if c['rota']==r]
    sobe=sum(max(0,b-a) for a,b in zip(z,z[1:])); baixa=sum((d[i+1]-d[i]) for i in range(len(z)-1) if (z[i]+z[i+1])/2<=5)
    old=[x for x in mc['rotas'] if x['nome'].startswith(r)][0]
    out[r]=dict(itens=it,total=tot,crit={**{k:old[k] for k in ('ext','app','trav','traf','edif')},'sub':sobe,'baixa':baixa})
    print(r,round(tot/1e6,2),{k:round(v/1e6,2) for k,v in it.items()},{k:round(v,1) for k,v in out[r]['crit'].items()})
W=mc['ahp']['pesos']; C=list(W); M=np.array([[out[r]['crit'][c] for c in C] for r in 'ABC'],float); S=M/M.max(0); w=np.array([W[c] for c in C])
print('indice',dict(zip('ABC',(S@w).round(3))))
rng=np.random.default_rng(42); win=np.bincount([np.argmin(S@rng.dirichlet(w*40)) for _ in range(10000)],minlength=3)/100
print('MC %',dict(zip('ABC',win.round(1))))
for i,r in enumerate('ABC'): out[r]['indice']=float(S[i]@w); out[r]['mc']=float(win[i])
json.dump(out,open(SAIDA+'/orcamento.json','w'))
