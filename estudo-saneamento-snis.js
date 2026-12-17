const DATA=[
{c:"Niterói",y:2023,r:3,p:481749,ag:100,es:95.6,tr:100,i5:197.04,ip:81.8,pd:19.92,pl:361.63,pr:"CAN",nt:"Dado consistente"},
{c:"Niterói",y:2024,r:7,p:516720,ag:100,es:95.55,tr:97.9,i5:189.99,ip:73.54,pd:19.9,pl:353.23,pr:"CAN",nt:"Dado consistente"},
{c:"Rio de Janeiro",y:2023,r:59,p:6211223,ag:89.17,es:87.06,tr:89.47,i5:2886.72,ip:92.95,pd:50.49,pl:1292.59,pr:"ADR4; IGUARJ; ADR1; RIO+",nt:"Dado consistente"},
{c:"Rio de Janeiro",y:2024,r:50,p:6729894,ag:91.32,es:85.78,tr:85.98,i5:3869.26,ip:114.99,pd:38.92,pl:852.72,pr:"IGUARJ; ADR1; RIO+; ADR4",nt:"Queda relevante nas perdas em 2024"},
{c:"Nova Iguaçu",y:2023,r:74,p:785867,ag:98.91,es:30.05,tr:17.63,i5:1125.52,ip:286.44,pd:1.89,pl:282.35,pr:"CEDAE; ADR4",nt:"Atenção: perdas 2023 atipicamente baixas"},
{c:"Nova Iguaçu",y:2024,r:78,p:843046,ag:99.59,es:27.62,tr:18.31,i5:1363.21,ip:323.4,pd:96.09,pl:15878.96,pr:"CEDAE; ADR4",nt:"Outlier de perdas reportado no SINISA 2024"},
{c:"São João de Meriti",y:2023,r:88,p:440962,ag:89.96,es:64.11,tr:0,i5:59.33,ip:26.91,pd:26.42,pl:281.18,pr:"ADR4",nt:"Sem tratamento de esgoto reportado"},
{c:"São João de Meriti",y:2024,r:87,p:466536,ag:94.58,es:60.33,tr:0,i5:105.34,ip:45.16,pd:25.9,pl:300.1,pr:"ADR4",nt:"Sem tratamento de esgoto reportado"},
{c:"São Gonçalo",y:2023,r:94,p:896744,ag:95.86,es:11.07,tr:22.02,i5:305.71,ip:68.18,pd:26.91,pl:601.39,pr:"CEDAE; ADR1",nt:"Dado consistente"},
{c:"São Gonçalo",y:2024,r:88,p:960652,ag:96.95,es:19.99,tr:23.2,i5:454.75,ip:94.68,pd:40.38,pl:916.91,pr:"CEDAE; ADR1",nt:"Avanço de +8,9 p.p. em coleta de esgoto"},
{c:"Duque de Caxias",y:2023,r:90,p:808161,ag:81.38,es:14.17,tr:6.17,i5:306.09,ip:75.75,pd:11.71,pl:143.13,pr:"CEDAE; ADR4",nt:"Dado consistente"},
{c:"Duque de Caxias",y:2024,r:89,p:866347,ag:86.79,es:19.95,tr:6.21,i5:421.85,ip:97.39,pd:27.77,pl:444.53,pr:"CEDAE; ADR4",nt:"Avanço em água e esgoto; alta nas perdas"},
{c:"Belford Roxo",y:2023,r:96,p:483087,ag:95.11,es:6.59,tr:9.94,i5:143.21,ip:59.29,pd:38.8,pl:378.73,pr:"ADR4",nt:"Dado consistente"},
{c:"Belford Roxo",y:2024,r:95,p:518263,ag:97,es:7.62,tr:10,i5:193.55,ip:74.69,pd:37.73,pl:391.85,pr:"ADR4",nt:"Dado consistente"}
];

const CODES={dax:"Carregando medidas DAX...",m:"Carregando script Power Query (M)...",json:"Carregando tema JSON..."};
const st={y:2024,c:"ALL",w:false,o:true,tab:"dax"};
let ch1,ch2,ch3,tm;
const pct=v=>v==null?"—":v.toFixed(1).replace(".",",")+"%";
const brl=v=>v==null?"—":"R$ "+v.toFixed(2).replace(".",",");
const num=v=>v==null?"—":v.toLocaleString("pt-BR",{maximumFractionDigits:1});
const isOut=v=>v<5||v>80;
const avg=(rows,k)=>!rows.length?null:st.w?rows.reduce((s,r)=>s+r[k]*r.p,0)/rows.reduce((s,r)=>s+r.p,0):rows.reduce((s,r)=>s+r[k],0)/rows.length;
const toast=m=>{const e=document.getElementById("toast");e.textContent=m;e.classList.remove("hidden");clearTimeout(tm);tm=setTimeout(()=>e.classList.add("hidden"),2400)};
const dl=(b,n)=>{const u=URL.createObjectURL(b),a=document.createElement("a");a.href=u;a.download=n;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000);toast("Download: "+n)};

function dlExcel(){
  if(typeof XLSX==="undefined"){toast("Carregando biblioteca Excel...");return;}
  const wb=XLSX.utils.book_new();
  const base=DATA.map(r=>({Município:r.c,Ano_Base:r.y,Ranking_Brasil:r.r,População_IBGE:r.p,Atend_Água_Pct:r.ag/100,Atend_Esgoto_Pct:r.es/100,Trat_Esgoto_Pct:r.tr/100,Invest_5Anos_MM:r.i5,Invest_PerCapita_BRL:r.ip,Perdas_Distrib_Pct:r.pd/100,Perdas_Lig_L_Dia:r.pl,Prestador_Água:r.pr,Nota_Qualidade_Dado:r.nt}));
  const res=DATA.filter(r=>r.y===2024).map(r=>({Município:r.c,Rank_2024:r.r,Água_Pct:r.ag/100,Esgoto_Pct:r.es/100,Trat_Esgoto_Pct:r.tr/100,Perdas_IPD_Pct:r.pd/100,Perdas_IPL_L_Dia:r.pl,Status_Perdas:isOut(r.pd)?"Revisar Dado":(r.pd<=25?"Na Meta":"Acima da Meta")}));
  const par=[{Código:"META_AGUA",Indicador:"Universalização Água (2033)",Valor:0.99,Base_Legal:"Lei 14.026/2020"},{Código:"META_ESG",Indicador:"Universalização Esgoto (2033)",Valor:0.90,Base_Legal:"Lei 14.026/2020"},{Código:"META_IPD",Indicador:"Perdas Distribuição (2034)",Valor:0.25,Base_Legal:"Portaria MDR 490/2021"},{Código:"META_IPL",Indicador:"Perdas por Ligação (2034)",Valor:216,Base_Legal:"Portaria MDR 490/2021"},{Código:"INV_UNIV",Indicador:"Investimento anual necessário",Valor:223.82,Base_Legal:"Trata Brasil 2025"}];
  const guia=CODES.dax.split("\n").filter(l=>l.includes("=")).map(l=>{const [k,...v]=l.split("=");return{Medida_DAX:k.trim(),Formula:v.join("=").trim()}});
  XLSX.utils.book_append_sheet(wb,XLSX.utils.json_to_sheet(res),"Resumo_Executivo");
  XLSX.utils.book_append_sheet(wb,XLSX.utils.json_to_sheet(base),"Base_SNIS");
  XLSX.utils.book_append_sheet(wb,XLSX.utils.json_to_sheet(par),"Parametros_Metas");
  XLSX.utils.book_append_sheet(wb,XLSX.utils.json_to_sheet(guia),"Guia_PowerBI");
  XLSX.writeFile(wb,"saneamento-perdas-snis-rmrj.xlsx");
  toast("Download: saneamento-perdas-snis-rmrj.xlsx (4 abas)");
}

function dlPng(){
  const cv=document.createElement("canvas");cv.width=1920;cv.height=1080;const x=cv.getContext("2d");
  x.fillStyle="#F2F6FA";x.fillRect(0,0,1920,1080);x.fillStyle="#0F3554";x.fillRect(0,0,1920,108);x.fillStyle="#0F9A6B";x.fillRect(0,104,1920,4);
  x.fillStyle="#fff";x.font="bold 28px Inter,sans-serif";x.fillText("INDICADORES DE SANEAMENTO E PERDAS DE ÁGUA — NITERÓI & RMRJ",36,48);
  x.fillStyle="#CFE2F3";x.font="15px Inter,sans-serif";x.fillText("SINISA 2023–2024 · Lei nº 14.026/2020 & Portaria MDR nº 490/2021",36,80);
  const box=(a,b,w,h,ac)=>{x.fillStyle="#fff";x.strokeStyle="#D0DCE6";x.lineWidth=1.5;x.beginPath();x.roundRect(a,b,w,h,14);x.fill();x.stroke();if(ac){x.fillStyle=ac;x.fillRect(a,b,w,7)}};
  const kw=(1920-138)/4;["#0F9A6B","#0F9A6B","#0A7CFF","#0F3554"].forEach((ac,i)=>box(36+i*(kw+22),128,kw,134,ac));
  box(36,284,970,376);box(1028,284,856,376);box(36,682,780,352);box(838,682,1046,352);
  cv.toBlob(b=>dl(b,"background-dashboard-snis-16x9.png"),"image/png");
}

Chart.register({id:"refLn",afterDatasetsDraw(ch,_,op){
  if(!op||!op.lines)return;const{ctx,chartArea:{left,right,top,bottom},scales}=ch;
  op.lines.forEach(l=>{ctx.save();ctx.strokeStyle=l.col||"#0F9A6B";ctx.lineWidth=1.6;ctx.setLineDash([5,4]);
    if(l.ax==="y"){const y=scales.y.getPixelForValue(l.v);ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();if(l.lb){ctx.font="600 10px Inter,sans-serif";const w=ctx.measureText(l.lb).width;ctx.fillStyle="rgba(255,255,255,.92)";ctx.fillRect(left+6,y-15,w+8,13);ctx.fillStyle=l.col;ctx.fillText(l.lb,left+10,y-5);}}
    else{const x=scales.x.getPixelForValue(l.v);ctx.beginPath();ctx.moveTo(x,top);ctx.lineTo(x,bottom);ctx.stroke();if(l.lb){ctx.font="600 10px Inter,sans-serif";const w=ctx.measureText(l.lb).width;const lx=Math.min(x+5,right-w-6);ctx.fillStyle="rgba(255,255,255,.92)";ctx.fillRect(lx-3,top+3,w+6,13);ctx.fillStyle=l.col;ctx.fillText(l.lb,lx,top+13);}}
    ctx.restore();});
}});

function renderCode(){
  document.getElementById("code-box").textContent=CODES[st.tab];
  ["dax","m","json"].forEach(k=>document.getElementById("t-"+k).classList.toggle("active",st.tab===k));
}

function render(){
  const yr=DATA.filter(d=>d.y===st.y),act=st.c==="ALL"?yr:yr.filter(d=>d.c===st.c);
  document.getElementById("dynamic-title").textContent=`Saneamento e Perdas de Água — ${st.c==="ALL"?"Niterói & Região Metropolitana do RJ":st.c} (SINISA ${st.y})`;
  document.getElementById("mode-pill").textContent=`Visão: ${st.w?"Ponderada por População":"Média Simples"} · ${st.o?"Outliers Filtrados":"Dados Brutos"}`;
  document.getElementById("btn-y23").classList.toggle("active",st.y===2023);
  document.getElementById("btn-y24").classList.toggle("active",st.y===2024);
  document.getElementById("sel-city").value=st.c;
  document.getElementById("btn-reset").classList.toggle("hidden",st.c==="ALL");
  const ag=avg(act,"ag"),es=avg(act,"es"),ip=avg(act,"ip");
  const pdRows=st.o?act.filter(r=>!isOut(r.pd)):act,pd=avg(pdRows,"pd");
  let esSub="Meta 2033: 90,0%";
  if(st.y===2024){const p=avg(DATA.filter(d=>d.y===2023&&(st.c==="ALL"||d.c===st.c)),"es");if(p!=null)esSub+=` · YoY: ${es-p>=0?"+":""}${(es-p).toFixed(1).replace(".",",")} p.p.`;}
  const kpis=[
    {t:"Atendimento Água",v:pct(ag),b:ag>=99?"Na Meta":"Em Avanço",bc:ag>=99?"bg-[#D1E7DD] text-[#0B7A53]":"bg-[#FFF3CD] text-[#9A6400]",s:ag>=99?"Universalizado (≥99%)":`Gap p/ 2033: ${(99-ag).toFixed(1).replace(".",",")} p.p.`,ac:"#0F9A6B"},
    {t:"Coleta de Esgoto",v:pct(es),b:es>=90?"Na Meta":"Abaixo 90%",bc:es>=90?"bg-[#D1E7DD] text-[#0B7A53]":"bg-[#F8D7DA] text-[#B42318]",s:esSub,ac:"#0F9A6B"},
    {t:"Perdas Distrib. (IPD)",v:pd==null?"Outlier":pct(pd),b:pd==null?"Revisar Dado":(pd<=25?"Na Meta":"Acima Meta"),bc:pd==null?"bg-[#FFF3CD] text-[#9A6400]":(pd<=25?"bg-[#D1E7DD] text-[#0B7A53]":"bg-[#F8D7DA] text-[#B42318]"),s:pd==null?"Filtrado (anomalia SINISA)":(pd<=25?"Na Meta Portaria 490 (≤25%)":`+${(pd-25).toFixed(1).replace(".",",")} p.p. acima do teto`),ac:"#0A7CFF"},
    {t:"Invest. per Capita",v:brl(ip),b:"Ref. R$ 223,82",bc:"bg-[#E6EFF8] text-[#0F3554]",s:`${Math.round((ip/223.82)*100)}% da ref. Trata Brasil`,ac:"#0F3554"}
  ];
  document.getElementById("kpi-grid").innerHTML=kpis.map(k=>`<div class="card overflow-hidden"><div class="h-1.5" style="background:${k.ac}"></div><div class="p-4"><div class="flex items-center justify-between"><span class="text-xs font-bold uppercase text-[#566574]">${k.t}</span><span class="text-[11px] font-semibold px-2 py-0.5 rounded-full ${k.bc}">${k.b}</span></div><div class="text-3xl font-extrabold text-[#0F3554] mt-2">${k.v}</div><div class="text-xs text-[#566574] mt-1">${k.s}</div></div></div>`).join("");
  if(ch1)ch1.destroy();
  ch1=new Chart(document.getElementById("c-cov"),{type:"bar",data:{labels:act.map(r=>r.c),datasets:[{label:"Água (%)",data:act.map(r=>r.ag),backgroundColor:"#0A7CFF",borderRadius:4},{label:"Esgoto (%)",data:act.map(r=>r.es),backgroundColor:"#0F9A6B",borderRadius:4},{label:"Trat. Esgoto (%)",data:act.map(r=>r.tr),backgroundColor:"#0F3554",borderRadius:4}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:"bottom",labels:{boxWidth:12,font:{size:11}}},refLn:{lines:[{ax:"y",v:90,col:"#0F9A6B"}]}},scales:{y:{beginAtZero:true,max:105,ticks:{callback:v=>v+"%"}}}}});
  const hid=st.o?act.filter(r=>isOut(r.pd)):[];const ob=document.getElementById("out-badge");
  if(hid.length){ob.textContent=`${hid.length} outlier oculto (${hid.map(o=>o.c).join(", ")})`;ob.classList.remove("hidden");}else ob.classList.add("hidden");
  if(ch2)ch2.destroy();
  ch2=new Chart(document.getElementById("c-loss"),{type:"bar",data:{labels:pdRows.map(r=>r.c),datasets:[{data:pdRows.map(r=>r.pd),backgroundColor:pdRows.map(r=>isOut(r.pd)?"#D97706":(r.pd<=25?"#0F9A6B":"#B42318")),borderRadius:4}]},options:{indexAxis:"y",responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false},refLn:{lines:[{ax:"x",v:25,col:"#0F9A6B",lb:"Meta 25%"}]}},scales:{x:{beginAtZero:true,suggestedMax:st.o?60:100,ticks:{callback:v=>v+"%"}}}}});
  if(ch3)ch3.destroy();
  ch3=new Chart(document.getElementById("c-scat"),{type:"bubble",data:{datasets:[{data:act.map(r=>({x:r.ip,y:r.es,r:Math.max(6,Math.min(22,Math.sqrt(r.p/35000))),c:r.c})),backgroundColor:act.map(r=>r.c==="Niterói"?"rgba(15,154,107,.85)":"rgba(10,124,255,.65)"),borderColor:"#0F3554",borderWidth:1.2}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false},refLn:{lines:[{ax:"x",v:223.82,col:"#0F3554",lb:"Ref. R$ 223,82"},{ax:"y",v:90,col:"#0F9A6B",lb:"Meta 90%"}]},tooltip:{callbacks:{label:c=>`${c.raw.c}: ${brl(c.raw.x)}/hab · Esgoto ${pct(c.raw.y)}`}}},scales:{x:{title:{display:true,text:"Invest. per Capita (R$/hab.)"},beginAtZero:true},y:{title:{display:true,text:"Coleta de Esgoto (%)"},beginAtZero:true,max:105}}}});
  const tb=document.getElementById("tbody");tb.innerHTML="";
  yr.forEach(r=>{
    const b=isOut(r.pd)?'<span class="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-[#FFF3CD] text-[#9A6400]">Outlier</span>':(r.pd<=25?'<span class="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-[#D1E7DD] text-[#0B7A53]">Na Meta</span>':'<span class="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-[#F8D7DA] text-[#B42318]">Acima Meta</span>');
    const tr=document.createElement("tr");
    tr.className=`cursor-pointer hover:bg-[#E6EFF8] ${st.c===r.c?"bg-[#E9F7F1] font-semibold":(r.c==="Niterói"?"bg-[#F4FBF8]":"bg-white")}`;
    tr.innerHTML=`<td class="py-2 px-2.5 font-semibold text-[#0F3554]">${r.c}</td><td class="py-2 px-2 text-center">${r.r}º</td><td class="py-2 px-2 text-right">${pct(r.ag)}</td><td class="py-2 px-2 text-right">${pct(r.es)}</td><td class="py-2 px-2 text-right">${pct(r.pd)}</td><td class="py-2 px-2 text-right">${num(r.pl)}</td><td class="py-2 px-2.5 text-center">${b}</td>`;
    tr.addEventListener("click",()=>{st.c=st.c===r.c?"ALL":r.c;render();});
    tb.appendChild(tr);
  });
  const ne=document.getElementById("eng-note");
  if(st.c==="ALL"){const n=yr.find(r=>r.c==="Niterói");ne.textContent=`Nota técnica (${st.y}): Niterói cumpre a meta de IPD (${pct(n.pd)} ≤ 25,0%), mas o IPL de ${num(n.pl)} L/lig./dia supera o teto de 216 L/lig./dia (Portaria MDR nº 490/2021).`;}
  else{const c=act[0];ne.textContent=`Nota técnica (${c.c} · ${st.y}): ${c.nt}. IPD ${pct(c.pd)} · IPL ${num(c.pl)} L/lig./dia · Prestador: ${c.pr}.`;}
}

Promise.all([
  fetch("kit-powerbi-dax-e-m.txt").then(r=>r.text()).catch(()=>""),
  fetch("tema-amanda-geo.json").then(r=>r.text()).catch(()=>"")
]).then(([txt,jsn])=>{
  if(txt){const parts=txt.split("-- MEDIDAS DAX");CODES.m=parts[0].trim();CODES.dax=parts[1]?("-- MEDIDAS DAX"+parts[1]).trim():txt;}
  if(jsn)CODES.json=jsn.trim();
  renderCode();
});

document.getElementById("btn-y23").addEventListener("click",()=>{st.y=2023;render()});
document.getElementById("btn-y24").addEventListener("click",()=>{st.y=2024;render()});
document.getElementById("sel-city").addEventListener("change",e=>{st.c=e.target.value;render()});
document.getElementById("btn-reset").addEventListener("click",()=>{st.c="ALL";render()});
document.getElementById("chk-w").addEventListener("change",e=>{st.w=e.target.checked;render()});
document.getElementById("chk-out").addEventListener("change",e=>{st.o=e.target.checked;render()});
["dax","m","json"].forEach(k=>document.getElementById("t-"+k).addEventListener("click",()=>{st.tab=k;renderCode()}));
document.getElementById("btn-copy").addEventListener("click",()=>{const t=CODES[st.tab];if(navigator.clipboard)navigator.clipboard.writeText(t).then(()=>toast("Código copiado!"));});
document.getElementById("btn-dl-top").addEventListener("click",dlExcel);
document.getElementById("dl-xl").addEventListener("click",dlExcel);
document.getElementById("dl-pn").addEventListener("click",dlPng);
document.querySelectorAll("[data-nav]").forEach(l=>l.addEventListener("click",()=>{document.querySelectorAll("[data-nav]").forEach(e=>e.classList.remove("bg-[#E6EFF8]"));l.classList.add("bg-[#E6EFF8]");}));
renderCode();render();
