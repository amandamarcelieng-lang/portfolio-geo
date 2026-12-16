"""Mapa claro das bacias (usa _bacias.pkl, _grade.json e o estudo do coletor). Uso: python mapa_bacias.py PASTA_BACIAS PASTA_COLETOR SAIDA.png"""
import sys, json, pickle, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, ListedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from pathlib import Path
B, C, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
d = pickle.load(open(B/"_bacias.pkl","rb")); land=d["land"]; rid=d["rid"]; lagoa=d["lagoa"]; mar=d["mar"]
X0,X1,Y0,Y1 = 693000,709000,7457000,7466500
ext=(X0,X1,Y0,Y1)
z=np.where(np.isnan(land),0,land)
hs=LightSource(315,40).hillshade(z,vert_exag=2,dx=30,dy=30)
fig,ax=plt.subplots(figsize=(10,8.4),dpi=150); fig.patch.set_facecolor("white")
ax.imshow(hs,cmap="gray",vmin=0.2,vmax=1.1,extent=ext,alpha=.55)
cores=["#cfe3ff","#d3f1e0","#fde3cc","#e9dcf7"]
ax.imshow(np.where((rid==0)&np.isfinite(land),1.0,np.nan),cmap=ListedColormap(["#eef3fa"]),extent=ext,alpha=.0,vmin=0,vmax=1)
for n in range(1,4):
    m=np.where(rid==n,1.0,np.nan); ax.imshow(m,cmap=ListedColormap([cores[n-1]]),extent=ext,alpha=.75,vmin=0,vmax=1)
ax.imshow(np.where(mar,1.0,np.nan),cmap=ListedColormap(["#a9d3f7"]),extent=ext,vmin=0,vmax=1)
ax.imshow(np.where(lagoa,1.0,np.nan),cmap=ListedColormap(["#7fbdf5"]),extent=ext,vmin=0,vmax=1)
for s in d["subs"]:
    g=s["geom"]
    for p in (g.geoms if hasattr(g,"geoms") else [g]): ax.plot(*p.exterior.xy,color="#0a84ff",lw=1.1)
    c=g.representative_point(); ax.text(c.x,c.y,f"Sub-bacia {s['id']}\n{s['area_km2']:.1f} km²".replace(".",","),ha="center",fontsize=8.5,color="#14406e",weight="bold")
lp=d["lag_poly"]
for p in (lp.geoms if hasattr(lp,"geoms") else [lp]): ax.plot(*p.exterior.xy,color="#0a84ff",lw=2)
r=d["rios"]
for l in (r.geoms if hasattr(r,"geoms") else [r]): ax.plot(*l.xy,color="#2b7bd6",lw=.7)
G=pickle.load(open(C/"geom.pkl","rb"))
for nome,cor in (("A","#e0245e"),("B","#0f9a6b")):
    g=G[nome]
    for l in (g.geoms if hasattr(g,"geoms") else [g]): ax.plot(*l.xy,color=cor,lw=2.2,ls="--" if nome=="A" else "-")
ax.plot(*G["pv"],"o",color="#e0245e",ms=6,mec="white"); ax.plot(*G["ete"],"s",color="#0f9a6b",ms=7,mec="white")
res=json.load(open(B/"bacias-itaipu.json"))
ax.set_xlim(X0+3800,X1-600); ax.set_ylim(Y0+600,Y1-1000)
of=np.load(B/"_oficial.npy").astype(float); xs=np.linspace(X0+15,X1-15,of.shape[1]); ys=np.linspace(Y1-15,Y0+15,of.shape[0])
ax.contour(xs,ys,of,levels=[.5],colors=["#e08a00"],linewidths=1.6,linestyles="--")
ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values(): s.set_color("#c9d6e6")
ax.set_title("Bacia da Lagoa de Itaipu modelada a partir do relevo (Copernicus GLO-30, 30 m)",loc="left",fontsize=12,color="#14406e",weight="bold")
ax.legend(handles=[Patch(fc=c,label=f"Sub-bacia {i+1}") for i,c in enumerate(cores[:3])]+[Patch(fc="#a9d3f7",label="Lagoa / mar"),Line2D([],[],color="#0a84ff",lw=2,label="Limite da bacia (modelo)"),Line2D([],[],color="#e08a00",lw=1.6,ls="--",label="Limite oficial (Mapa 6, digitalizado)"),Line2D([],[],color="#e0245e",lw=2,ls="--",label="Coletor, alternativa A"),Line2D([],[],color="#0f9a6b",lw=2,label="Coletor, alternativa B"),Line2D([],[],color="#2b7bd6",lw=.8,label=f"Rios modelados (≥ {res['limiar_rios_celulas']} células)")],loc="upper left",fontsize=8,frameon=True,facecolor="white",edgecolor="#c9d6e6")
fig.text(.01,.01,"SIRGAS 2000 / UTM 23S · Priority-Flood + D8 · simulação demonstrativa, não substitui estudo oficial",fontsize=7.5,color="#5b6b7f")
cmp=json.load(open(B/"_cmp.json")); res["comparacao_mapa6"]=dict(area_modelada_com_lagoa_km2=round(cmp["mod"],2),area_oficial_digitalizada_km2=round(cmp["of"],2),diferenca_pct=round(100*(cmp["mod"]/cmp["of"]-1),1),iou=round(cmp["iou"],2),modelada_dentro_do_oficial_pct=round(100*cmp["dentro"]),oficial_coberto_pct=round(100*cmp["coberto"]),nota="limite oficial extraído por cor do PDF do Mapa 6 (Plano Diretor, 2017), georreferenciado pela grade; precisão de poucas dezenas de metros")
json.dump(res,open(B/"bacias-itaipu.json","w"),ensure_ascii=False,indent=1)
plt.tight_layout(); plt.savefig(OUT,facecolor="white",dpi=300)
