"""Simulação hidráulica de uma rede de distribuição de água (estudo acadêmico, dados fictícios).

Usa o WNTR (pacote Python que embute o EPANET) para comparar dois cenários de diâmetros
em demanda de pico e gera o rede-agua.json lido pela página do portfólio.
Pré-requisito: pip install wntr
"""
import wntr, json
MULT=1.6; HEAD=46
def build(dn):
    wn=wntr.network.WaterNetworkModel()
    wn.options.hydraulic.headloss='H-W'
    cols=[0,250,500,750]; rows=[0,200,400]
    elev={1:8,2:10,3:14,4:19, 5:6,6:9,7:13,8:22, 9:5,10:8,11:12,12:16}
    dem={1:2.0,2:3.5,3:3.0,4:2.5,5:3.0,6:4.5,7:3.5,8:3.0,9:2.5,10:3.5,11:3.0,12:2.0}  # L/s
    wn.add_reservoir('R',base_head=HEAD,coordinates=(-300,200))
    k=1
    for r,y in enumerate(rows):
        for c,x in enumerate(cols):
            wn.add_junction(f'J{k}',base_demand=dem[k]*MULT/1000,elevation=elev[k],coordinates=(x,y)); k+=1
    def L(a,b):
        pa=wn.get_node(a).coordinates; pb=wn.get_node(b).coordinates
        return ((pa[0]-pb[0])**2+(pa[1]-pb[1])**2)**.5*1.1
    pipes=[]
    def P(n,a,b,d):
        wn.add_pipe(n,a,b,length=L(a,b),diameter=d/1000,roughness=140); pipes.append((n,a,b,d))
    P('P0','R','J5',dn['P0'])
    i=1
    for r in range(3):
        for c in range(3):
            a=r*4+c+1; b=a+1; n=f'P{i}'; i+=1; P(n,f'J{a}',f'J{b}',dn.get(n,dn['main']))
    for r in range(2):
        for c in range(4):
            a=r*4+c+1; b=a+4; n=f'P{i}'; i+=1; P(n,f'J{a}',f'J{b}',dn.get(n,dn['sec']))
    return wn
def run(name,dn):
    wn=build(dn); res=wntr.sim.EpanetSimulator(wn).run_sim()
    pr=res.node['pressure'].iloc[0]; v=res.link['velocity'].iloc[0]; hl=res.link['headloss'].iloc[0]
    nodes=[dict(id=n,x=wn.get_node(n).coordinates[0],y=wn.get_node(n).coordinates[1],z=(wn.get_node(n).elevation if n!='R' else HEAD),dem=(wn.get_node(n).base_demand*1000 if n!='R' else 0),p=(round(float(pr[n]),1) if n!='R' else None)) for n in wn.node_name_list]
    links=[dict(id=l,a=wn.get_link(l).start_node_name,b=wn.get_link(l).end_node_name,d=round(wn.get_link(l).diameter*1000),len=round(wn.get_link(l).length),v=round(abs(float(v[l])),2),hl=round(abs(float(hl[l]))*wn.get_link(l).length,1)) for l in wn.link_name_list]
    return dict(name=name,nodes=nodes,links=links)
A={'P0':200,'main':100,'sec':100}
B={'P0':250,'main':200,'sec':150,'P2':250,'P6':250,'P10':200,'P5':250}
out=[run('A',A),run('B',B)]
for s in out:
    ps=[n['p'] for n in s['nodes'] if n['p'] is not None]; vs=[l['v'] for l in s['links']]
    print(s['name'],'pmin',min(ps),'pmax',max(ps),'vmax',max(vs),'vmin',min(vs))
    print(' baixa<10:',[n['id'] for n in s['nodes'] if n['p'] is not None and n['p']<10],' v>1.5:',[(l['id'],l['v']) for l in s['links'] if l['v']>1.5])
json.dump(out,open('rede-agua.json','w'))
