"""Prancha das rotas A, B e C em DXF, no mesmo desenho da prancha do QGIS (1:18.000, A4).
Uso:  pip install ezdxf geopandas
      python cad_prancha_rotas.py
"""
import pathlib
import ezdxf, geopandas as gpd
from ezdxf.enums import TextEntityAlignment as TA
from shapely.geometry import box, Point, LineString
from shapely.ops import linemerge, unary_union

AQUI = pathlib.Path(__file__).resolve().parent
EST = AQUI.parent / "estudos" / "coletor-itaipu"
D = AQUI / "dados"
G = EST / "arcgis" / "coletor_itaipu.gpkg"
SAIDA = EST / "rotas-ABC-padrao-qgis.dxf"


def rota(geo):
    l = linemerge(geo) if geo.geom_type == "MultiLineString" else geo
    # sempre do PV-01 (oeste) para a ETE
    return LineString(l.coords[::-1]) if l.coords[0][0] > l.coords[-1][0] else l


routes = {k: rota(gpd.read_file(G, layer=f"alternativa_{k}").geometry.iloc[0]) for k in "AB"}
routes["C"] = rota(gpd.read_file(D / "alternativa_C.geojson").geometry.iloc[0])
L=lambda n:gpd.read_file(G,layer=n)
x0,y0,x1,y1=unary_union(list(routes.values())).bounds;cx,cy=(x0+x1)/2,(y0+y1)/2
K=18.0  # 1 mm de papel = 18 m (1:18.000)
def W(x,y):return (cx+(x-106)*K, cy-(y-113)*K)   # mm da prancha -> UTM
def rect(x,y,w,h):a=W(x,y+h);b=W(x+w,y);return box(a[0],a[1],b[0],b[1])
frame=rect(10,26,192,174)
d=ezdxf.new('R2018',setup=True);d.header['$INSUNITS']=6;d.header['$LTSCALE']=1.0;m=d.modelspace()
d.styles.add('ARIAL',font='arial.ttf')
d.linetypes.add('ROTA_A_TRACO',pattern=[72,43,-29]);d.linetypes.add('FMP_TRACO',pattern=[60,40,-20])
def layer(n,rgb,lt='Continuous'):
    l=d.layers.add(n,linetype=lt);l.rgb=rgb
    return n
for n,c in {'RUAS':(200,206,214),'REDE_EXISTENTE':(201,179,238),'CURSO_DAGUA':(90,169,224),'LAGOA':(197,227,250),'APP_30M':(212,240,217),
            'ROTA_B':(10,125,79),'ROTA_C':(29,78,216),'ROTA_A':(224,36,94),'PONTOS':(20,32,43),'QUADRO':(190,200,212),'TEXTO':(20,32,43),'NITEROI':(20,32,43)}.items():
    layer(n,c,'ROTA_A_TRACO' if n=='ROTA_A' else 'Continuous')
layer('FMP_DECRETOS',(0,150,160),'FMP_TRACO')
def parts(g):
    if g.is_empty:return
    if hasattr(g,'geoms'):
        for p in g.geoms:yield from parts(p)
    else:yield g
def fill(g,lay,clip=frame):
    for p in parts(g.intersection(clip)):
        if p.geom_type!='Polygon':continue
        h=m.add_hatch(color=256,dxfattribs={'layer':lay})
        h.paths.add_polyline_path(list(p.exterior.coords),is_closed=True,flags=1)
        for i in p.interiors:h.paths.add_polyline_path(list(i.coords),is_closed=True,flags=16)
def lines(g,lay,width=0,clip=frame):
    for p in parts(g.intersection(clip)):
        c=list(p.exterior.coords if p.geom_type=='Polygon' else p.coords)
        if len(c)>1:
            e=m.add_lwpolyline(c,dxfattribs={'layer':lay,'const_width':width});e.dxf.flags|=128
sg=lambda n:gpd.read_file(D / "sigeo" / f"{n}.geojson")
fill(unary_union(L('app_30m').geometry),'APP_30M');fill(unary_union(L('lagoa').geometry),'LAGOA')
for g in L('vias').geometry:lines(g,'RUAS')
for g in sg('rede_existente').geometry:lines(g,'REDE_EXISTENTE')
for g in L('cursos_dagua').geometry:lines(g,'CURSO_DAGUA')
for g in sg('fmp_lagunas').geometry:
    for p in parts(g):lines(p.exterior if p.geom_type=='Polygon' else p,'FMP_DECRETOS')
lines(routes['B'],'ROTA_B',40);lines(routes['C'],'ROTA_C',20);lines(routes['A'],'ROTA_A',9)
def txt(s,x,y,h,al=TA.TOP_LEFT,lay='TEXTO',rgb=None):
    t=m.add_text(s,height=h*K,dxfattribs={'style':'ARIAL','layer':lay});t.set_placement(W(x,y),align=al)
    if rgb:t.rgb=rgb
def card(x,y,w,h):m.add_lwpolyline([W(x,y),W(x+w,y),W(x+w,y+h),W(x,y+h)],close=True,dxfattribs={'layer':'QUADRO'})
def dot(p):
    m.add_circle(p,1.7*K,dxfattribs={'layer':'PONTOS'})
for p in (Point(routes['C'].coords[0]),Point(routes['C'].coords[-1])):dot((p.x,p.y))
ete=sg('ete');e=ete[ete.tx_nome=='ETE Itaipu'].geometry.iloc[0].centroid
h=m.add_hatch(color=256,dxfattribs={'layer':'PONTOS'});h.paths.add_polyline_path([(e.x-32,e.y-32),(e.x+32,e.y-32),(e.x+32,e.y+32),(e.x-32,e.y+32)],is_closed=True)
s=routes['C'].coords[0]
def at(s_,x,y,h=2.6):m.add_text(s_,height=h*K,dxfattribs={'style':'ARIAL','layer':'TEXTO'}).set_placement((x,y))
at('INÍCIO (PV-01)',s[0]-150,s[1]+100);at('ETE Itaipu',e.x-540,e.y-20);at('Estrada Francisco da Cruz Nunes',s[0]+800,s[1]+230)
b=routes['B'];sm=[b.interpolate(v) for v in range(0,int(b.length),20)];far=max(sm,key=routes['A'].distance)
at('Desvio da rota B',far.x-560,far.y)
card(0,0,297,210);card(10,26,192,174);card(8,24,196,178)
txt('Três alternativas de traçado do coletor-tronco',8,6,6)
txt('Itaipu, Niterói (RJ) · A: menor caminho · B: reduz o trecho em APP · C: multicritério (AHP) · demanda fictícia, dados reais',8,17,2.6)
txt('A × B × C · A4',289,9,2.2,TA.TOP_RIGHT)
# norte e escala
m.add_lwpolyline([W(193.5,33),W(197,45),W(193.5,42),W(190,45)],close=True,dxfattribs={'layer':'TEXTO'});txt('N',193.5,28,3.2,TA.TOP_CENTER)
for i in range(2):
    a=13+i*250/K;q=[W(a,193),W(a+250/K,193),W(a+250/K,194.6),W(a,194.6)]
    m.add_lwpolyline(q,close=True,dxfattribs={'layer':'TEXTO'})
    if i==0:m.add_hatch(color=256,dxfattribs={'layer':'TEXTO'}).paths.add_polyline_path(q,is_closed=True)
for i,t_ in enumerate(('0','250','500 m')):txt(t_,13+i*250/K,189.5,2,TA.TOP_CENTER)
txt('Escala 1:18.000 (A4)',197,192,2.3,TA.TOP_RIGHT)
X=208
card(X,24,81,44);txt('Onde fica',X+4,27,2.8)
for i,t_ in enumerate(('Itaipu, Região','Oceânica de','Niterói (RJ).')):txt(t_,X+4,35+i*3.6,2.1)
ni=gpd.read_file(D / "limite_niteroi.geojson").to_crs(31983).union_all()
bx0,by0,bx1,by1=ni.bounds;f=min(45/(bx1-bx0),38/(by1-by0))
mini=lambda x,y:W(X+33+(x-bx0)*f,65-(y-by0)*f)
for p in parts(ni):m.add_lwpolyline([mini(*c[:2]) for c in p.exterior.coords],close=True,dxfattribs={'layer':'NITEROI'})
fx0,fy0,fx1,fy1=frame.bounds
e_=m.add_lwpolyline([mini(fx0,fy0),mini(fx1,fy0),mini(fx1,fy1),mini(fx0,fy1)],close=True,dxfattribs={'layer':'ROTA_A','linetype':'Continuous'})
card(X,71,81,33);txt('Comparação',X+4,74,2.8)
cols=((X+37,'A','ROTA_A',('1.967 m','11','4.716 m')),(X+52,'B','ROTA_B',('1.188 m','5','4.980 m')),(X+67,'C','ROTA_C',('1.300 m','6','4.837 m')))
for i,t_ in enumerate(('Trecho em APP','Travessias','Comprimento')):txt(t_,X+4,82+i*7,2.3)
for x,n,lay,v in cols:
    txt(n,x,74,2.8,lay=lay)
    for i,t_ in enumerate(v):txt(t_,x,82+i*7,2.4,lay=lay)
card(X,107,81,57);txt('Legenda',X+4,110,2.8)
for i,(lay,t_,w) in enumerate((('ROTA_C','C: multicritério (AHP)',20),('ROTA_B','B: reduz o trecho em APP',40),('ROTA_A','A: menor caminho',9),('REDE_EXISTENTE','Rede de esgoto existente (SIGeo)',0),
        ('FMP_DECRETOS','Faixa marginal de proteção (decretos)',0),('APP_30M','Faixa de 30 m (APP, premissa)',-1),('CURSO_DAGUA',"Curso d'água",0),('LAGOA','Lagoa',-1),('RUAS','Ruas',0))):
    y=118+i*4.3
    if w<0:m.add_hatch(color=256,dxfattribs={'layer':lay}).paths.add_polyline_path([W(X+4,y-1.2),W(X+12,y-1.2),W(X+12,y+1.2),W(X+4,y+1.2)],is_closed=True)
    else:m.add_lwpolyline([W(X+4,y),W(X+12,y)],dxfattribs={'layer':lay,'const_width':w})
    txt(t_,X+14,y,2.1,TA.MIDDLE_LEFT)
dot(W(X+8,157));txt('Início e fim das rotas (assumidos)',X+14,157,2.1,TA.MIDDLE_LEFT)
m.add_hatch(color=256,dxfattribs={'layer':'PONTOS'}).paths.add_polyline_path([W(X+6.5,159.8),W(X+9.5,159.8),W(X+9.5,162.2),W(X+6.5,162.2)],is_closed=True);txt('ETE Itaipu (posição oficial)',X+14,161,2.1,TA.MIDDLE_LEFT)
card(X,167,81,14)
for i,t_ in enumerate(('Há rede existente em cerca de metade das rotas:','o traçado precisa ser comparado com ela.','Onde as rotas coincidem, as cores se sobrepõem.')):txt(t_,X+4,169+i*3.5,2.1)
card(X,183,81,19);txt('Amanda M. Rodrigues',X+4,185,2.6,lay='ROTA_C')
for i,t_ in enumerate(('SIRGAS 2000 / UTM 23S · dez/2026','Fontes: Prefeitura de Niterói (Mapa 6); Overture Maps; SIGeo','Exercício de portfólio, sem responsabilidade técnica')):txt(t_,X+4,190.5+i*3.3,1.8)
d.set_modelspace_vport(height=215*K,center=W(148.5,105))
a=d.audit();print('errors',len(a.errors),'fixes',len(a.fixes))
d.saveas(SAIDA)
print("gravado em", SAIDA)
