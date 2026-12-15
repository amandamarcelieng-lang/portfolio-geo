(function(){
  var D=window.HID,svg=document.getElementById('bc-svg'),NS='http://www.w3.org/2000/svg';
  // extensao do mapa em UTM (SIRGAS 2000 / 23S) e moldura
  var x0=692400,x1=711900,y0=7458000,y1=7471500;
  var W=1000,ML=62,MR=22,MT=74,MB=104,IW=W-ML-MR,S=IW/(x1-x0),IH=(y1-y0)*S,H=MT+IH+MB;
  svg.setAttribute('viewBox','0 0 '+W+' '+Math.round(H));
  function X(e){return (ML+(e-x0)*S).toFixed(1)}function Y(n){return (MT+(y1-n)*S).toFixed(1)}
  function el(t,a,p,txt){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);(p||svg).appendChild(e);if(txt!=null)e.textContent=txt;return e}
  var F='font-family';
  el('rect',{width:W,height:H,fill:'#fff'});
  // titulo
  el('text',{x:ML,y:32,'font-size':22,'font-weight':800,fill:'#14202b'},null,'Hidrografia e bacias · Niterói, RJ');
  el('text',{x:ML,y:54,'font-size':13,fill:'#566574'},null,'Rede de drenagem e posição dos nomes das bacias, extraídas do Mapa 6 do Plano Diretor (2019)');
  var defs=el('defs',{});var cp=el('clipPath',{id:'bc-clip'},defs);el('rect',{x:ML,y:MT,width:IW,height:IH},cp);
  var g=el('g',{'clip-path':'url(#bc-clip)'});
  el('rect',{x:ML,y:MT,width:IW,height:IH,fill:'#ffffff'},g);
  var gridg=el('g',{},g),vg=el('g',{},g);
  function poly(list,fill,stroke){var d='';list.forEach(function(p){for(var i=0;i<p.length;i+=2)d+=(i?'L':'M')+X(p[i])+' '+Y(p[i+1]);d+='Z'});el('path',{d:d,fill:fill,'fill-rule':'evenodd',stroke:stroke,'stroke-width':.8,'stroke-linejoin':'round','vector-effect':'non-scaling-stroke'},vg)}
  poly(D.ctx.vizinhos,'#e8ebef','#c5ccd4');
  poly(D.ctx.mar,'#cfe3fb','#9fc4ee');
  // grade de 2 km
  // hidrografia agrupada por rede conectada (extremos a menos de 12 m), uma cor por rede
  var T=12,par=D.lines.map(function(_,i){return i}),cells={};
  function fd(i){while(par[i]!==i){par[i]=par[par[i]];i=par[i]}return i}
  D.lines.forEach(function(l,i){[[l[0],l[1]],[l[l.length-2],l[l.length-1]]].forEach(function(q){var k=Math.round(q[0]/T)+'_'+Math.round(q[1]/T);(cells[k]=cells[k]||[]).push([i,q])})});
  Object.keys(cells).forEach(function(k){var a=k.split('_').map(Number);cells[k].forEach(function(u){for(var dx=-1;dx<=1;dx++)for(var dy=-1;dy<=1;dy++)(cells[(a[0]+dx)+'_'+(a[1]+dy)]||[]).forEach(function(v){if(Math.abs(u[1][0]-v[1][0])<=T&&Math.abs(u[1][1]-v[1][1])<=T)par[fd(u[0])]=fd(v[0])})})});
  var cnt={};D.lines.forEach(function(_,i){var r=fd(i);cnt[r]=(cnt[r]||0)+1});
  var top=Object.keys(cnt).sort(function(a,b){return cnt[b]-cnt[a]}).slice(0,8);
  var PAL=['#1f6fe0','#0f9a6b','#e8590c','#8250df','#d6336c','#0c8599','#b08900','#c92a2a'],OTHER='#7b95b3';
  var acc={};top.forEach(function(r,k){acc[r]=''});var rest='';
  D.lines.forEach(function(l,i){var len=0,j;for(j=2;j<l.length;j+=2)len+=Math.hypot(l[j]-l[j-2],l[j+1]-l[j-1]);var d='';for(j=0;j<l.length;j+=2)d+=(j?'L':'M')+X(l[j])+' '+Y(l[j+1]);var r=String(fd(i));if(r in acc)acc[r]+=d;else rest+=d});
  var pc={fill:'none','stroke-linecap':'round','stroke-linejoin':'round','stroke-width':1.4,'vector-effect':'non-scaling-stroke'};
  el('path',Object.assign({d:rest,stroke:OTHER},pc),vg);
  top.forEach(function(r,k){el('path',Object.assign({d:acc[r],stroke:PAL[k]},pc),vg)});
  // toponimia
  var tops=[];function nome(e,n,t,cor,it,sz,ls){tops.push({e:e,n:n,t:t,cor:cor,it:it,sz:sz,ls:ls})}
  nome(693600,7467800,'Baía de','#5b86b8',1,15);nome(693600,7467300,'Guanabara','#5b86b8',1,15);
  nome(697500,7458700,'Oceano Atlântico','#5b86b8',1,15);
  nome(703300,7470850,'SÃO GONÇALO','#8a949e',0,12,2);nome(708700,7461300,'MARICÁ','#8a949e',0,12,2);
  // pontos de bacias e rotulo selecionado
  var ov=el('g',{'clip-path':'url(#bc-clip)'}),topg=el('g',{},ov),dots=[],tag=el('g',{},ov),sel=-1;
  D.bacias.forEach(function(q,i){var c=el('circle',{r:4.6,fill:'#0f9a6b',stroke:'#fff','stroke-width':1.8,style:'cursor:pointer'},ov);c.addEventListener('click',function(ev){ev.stopPropagation();pick(i)});dots.push(c)});
  // moldura e coordenadas
  el('rect',{x:ML,y:MT,width:IW,height:IH,fill:'none',stroke:'#14202b','stroke-width':1.4});
  var tk=el('g',{});
  // norte
  var nx=ML+IW-40,ny=MT+14;el('rect',{x:nx-22,y:ny-6,width:44,height:62,rx:8,fill:'#fff',opacity:.92,stroke:'#cdd6df'});
  el('path',{d:'M'+nx+' '+(ny+4)+' L'+(nx-9)+' '+(ny+40)+' L'+nx+' '+(ny+32)+' L'+(nx+9)+' '+(ny+40)+' Z',fill:'#14202b'});
  el('path',{d:'M'+nx+' '+(ny+4)+' L'+(nx+9)+' '+(ny+40)+' L'+nx+' '+(ny+32)+' Z',fill:'#fff',stroke:'#14202b','stroke-width':.8});
  el('text',{x:nx,y:ny+54,'text-anchor':'middle','font-size':13,'font-weight':800,fill:'#14202b'},null,'N');
  var sy=MT+IH+46,sx=ML,sc=el('g',{});
  // sistema e fonte
  var tx=ML+IW;
  var gtxt=el('text',{x:tx,y:sy+2,'text-anchor':'end','font-size':11,'font-weight':700,fill:'#14202b'},null,'');
  el('text',{x:tx,y:sy+18,'text-anchor':'end','font-size':11,fill:'#33424f'},null,'Fonte: Prefeitura de Niterói, Revisão do Plano Diretor, Mapa 6 (2019)');
  el('text',{x:tx,y:sy+34,'text-anchor':'end','font-size':11,fill:'#33424f'},null,'Elaboração: Amanda, 2026 · Python · precisão de figura de mapa');
  var EMB=svg.hasAttribute('data-embed');svg.setAttribute('style','font-family:inherit;touch-action:'+(EMB?'pan-y':'none')+';cursor:grab;user-select:none;-webkit-user-select:none');
  function pick(i){sel=i;render();[].forEach.call(document.querySelectorAll('#bc-list button'),function(bt){bt.classList.toggle('on',+bt.dataset.i===i)})}
  function drawTag(i){
    while(tag.firstChild)tag.removeChild(tag.firstChild);
    var q=D.bacias[i],p=sp(q.e,q.n),cx=p[0],cy=p[1],tw=q.nome.length*7.2+18,tx2=Math.min(ML+IW-tw-4,Math.max(ML+4,cx-tw/2));
    el('rect',{x:tx2,y:cy-40,width:tw,height:25,rx:12.5,fill:'#fff',stroke:'#e5484d','stroke-width':1.5},tag);
    el('text',{x:tx2+tw/2,y:cy-23,'text-anchor':'middle','font-size':12.5,'font-weight':700,fill:'#14202b'},tag,q.nome);
  }

  // vista (zoom e arraste): transformacao sobre as coordenadas-base do mapa
  var kk=1,tx0=0,ty0=0,KMAX=14;
  function sp(e,n){return [tx0+kk*(ML+(e-x0)*S),ty0+kk*(MT+(y1-n)*S)]}
  function clampView(){kk=Math.max(1,Math.min(KMAX,kk));tx0=Math.min(ML-kk*ML,Math.max(tx0,ML+IW-kk*(ML+IW)));ty0=Math.min(MT-kk*MT,Math.max(ty0,MT+IH-kk*(MT+IH)))}
  function nice(px){var st=[100,200,500,1000,2000,5000];for(var i=0;i<st.length;i++)if(st[i]*S*kk>=px)return st[i];return 5000}
  function fmt(v,st){return st>=1000?(v/1000).toLocaleString('pt-BR')+' km':v.toLocaleString('pt-BR')+' m'}
  function clear(g2){while(g2.firstChild)g2.removeChild(g2.firstChild)}
  function render(){
    clampView();
    vg.setAttribute('transform','translate('+tx0.toFixed(2)+' '+ty0.toFixed(2)+') scale('+kk.toFixed(4)+')');
    var st=nice(80),i,e,n,p;
    clear(gridg);clear(tk);clear(sc);clear(topg);
    var ex0=x0+((ML-tx0)/kk-ML)/S, ex1=x0+(((ML+IW)-tx0)/kk-ML)/S, ny1=y1-((MT-ty0)/kk-MT)/S, ny0=y1-(((MT+IH)-ty0)/kk-MT)/S;
    for(e=Math.ceil(ex0/st)*st;e<=ex1;e+=st){p=sp(e,0)[0];el('line',{x1:p,y1:MT,x2:p,y2:MT+IH,stroke:'#9aa7b4','stroke-width':.6,'stroke-dasharray':'2 4',opacity:.8},gridg);el('line',{x1:p,y1:MT+IH,x2:p,y2:MT+IH+6,stroke:'#14202b'},tk);el('text',{x:p,y:MT+IH+20,'text-anchor':'middle','font-size':11,fill:'#33424f'},tk,fmt(e,st))}
    for(n=Math.ceil(ny0/st)*st;n<=ny1;n+=st){p=sp(0,n)[1];el('line',{x1:ML,y1:p,x2:ML+IW,y2:p,stroke:'#9aa7b4','stroke-width':.6,'stroke-dasharray':'2 4',opacity:.8},gridg);el('line',{x1:ML-6,y1:p,x2:ML,y2:p,stroke:'#14202b'},tk);el('text',{x:ML-10,y:p,'text-anchor':'middle','font-size':11,fill:'#33424f',transform:'rotate(-90 '+(ML-10)+' '+p+')'},tk,fmt(n,st))}
    gtxt.textContent='SIRGAS 2000 / UTM fuso 23S (EPSG:31983) · grade de '+(st>=1000?(st/1000)+' km':st+' m');
    // escala grafica: 3 divisoes de comprimento "esc" com valor bonito
    var esc=nice(60),u=esc*S*kk;
    for(i=0;i<3;i++)el('rect',{x:sx+i*u,y:sy,width:u,height:8,fill:i%2?'#fff':'#14202b',stroke:'#14202b','stroke-width':1},sc);
    for(i=0;i<4;i++)el('text',{x:sx+i*u,y:sy+24,'text-anchor':'middle','font-size':11,fill:'#14202b'},sc,i===0?'0':(i===3?fmt(esc*3,esc*3):fmt(esc*i,esc*i).replace(/ (km|m)$/,'')));
    el('text',{x:sx,y:sy-8,'font-size':11,'font-weight':700,fill:'#14202b'},sc,'Escala gráfica');
    tops.forEach(function(t){var q=sp(t.e,t.n);el('text',{x:q[0],y:q[1],'text-anchor':'middle','font-size':t.sz,fill:t.cor,'font-style':t.it?'italic':'normal','letter-spacing':t.ls||0,'font-weight':t.it?500:700},topg,t.t)});
    dots.forEach(function(c,k){var q=D.bacias[k],pp=sp(q.e,q.n);c.setAttribute('cx',pp[0]);c.setAttribute('cy',pp[1]);c.setAttribute('r',k===sel?8:4.6);c.setAttribute('fill',k===sel?'#e5484d':'#0f9a6b')});
    if(sel>=0)drawTag(sel);else clear(tag);
    zr.textContent=kk<1.05?'':'Zoom '+kk.toFixed(1).replace('.',',')+'×';
  }
  function zoomAt(f,px,py){var nk=Math.max(1,Math.min(KMAX,kk*f));f=nk/kk;tx0=px-(px-tx0)*f;ty0=py-(py-ty0)*f;kk=nk;render()}
  function svgPt(ev){var r=svg.getBoundingClientRect();return [(ev.clientX-r.left)/r.width*W,(ev.clientY-r.top)/r.height*H]}
  var zr=document.getElementById('bc-zr');
  document.getElementById('bc-zin').addEventListener('click',function(){zoomAt(1.6,ML+IW/2,MT+IH/2)});
  document.getElementById('bc-zout').addEventListener('click',function(){zoomAt(1/1.6,ML+IW/2,MT+IH/2)});
  document.getElementById('bc-zreset').addEventListener('click',function(){kk=1;tx0=0;ty0=0;render()});
  svg.addEventListener('wheel',function(ev){if(EMB&&!(ev.ctrlKey||ev.metaKey))return;ev.preventDefault();var p=svgPt(ev);zoomAt(ev.deltaY<0?1.25:1/1.25,p[0],p[1])},{passive:false});
  svg.addEventListener('dblclick',function(ev){var p=svgPt(ev);zoomAt(2,p[0],p[1])});
  var ptrs={},last=null,pd=0;
  svg.addEventListener('pointerdown',function(ev){ptrs[ev.pointerId]=svgPt(ev);last=null;var ks=Object.keys(ptrs);if(ks.length===2){pd=Math.hypot(ptrs[ks[0]][0]-ptrs[ks[1]][0],ptrs[ks[0]][1]-ptrs[ks[1]][1])}});
  svg.addEventListener('pointermove',function(ev){
    if(!ptrs[ev.pointerId])return;var p=svgPt(ev),ks=Object.keys(ptrs);
    if(ks.length===1){if(kk>1&&(ev.buttons||ev.pointerType==='touch')){var o=ptrs[ev.pointerId];tx0+=p[0]-o[0];ty0+=p[1]-o[1];render()}ptrs[ev.pointerId]=p}
    else if(ks.length===2){ptrs[ev.pointerId]=p;var a=ptrs[ks[0]],b=ptrs[ks[1]],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(pd>0&&d>0)zoomAt(d/pd,(a[0]+b[0])/2,(a[1]+b[1])/2);pd=d}
  });
  function up(ev){delete ptrs[ev.pointerId];pd=0}
  svg.addEventListener('pointerup',up);svg.addEventListener('pointercancel',up);svg.addEventListener('pointerleave',up);
  var ul=document.getElementById('bc-list');
  D.bacias.map(function(q,i){return {q:q,i:i}}).sort(function(a,c){return a.q.nome.localeCompare(c.q.nome,'pt-BR')}).forEach(function(o){
    var li=document.createElement('li'),bt=document.createElement('button');bt.type='button';bt.dataset.i=o.i;bt.textContent=o.q.nome.replace(/^Bacia (do |da |de |dos )?/,'');bt.title=o.q.nome;
    bt.addEventListener('click',function(){var q=D.bacias[o.i],b0=[ML+(q.e-x0)*S,MT+(y1-q.n)*S];kk=Math.max(kk,3);tx0=ML+IW/2-kk*b0[0];ty0=MT+IH/2-kk*b0[1];pick(o.i)});li.appendChild(bt);ul.appendChild(li)});
  document.getElementById('bc-q').addEventListener('input',function(){var v=this.value.toLowerCase();[].forEach.call(ul.children,function(li){li.style.display=li.firstChild.title.toLowerCase().indexOf(v)>-1?'':'none'})});
  var rd=document.getElementById('bc-read');
  function read(ev){var r=svg.getBoundingClientRect(),px=(ev.clientX-r.left)/r.width*W,py=(ev.clientY-r.top)/r.height*H;var e=x0+((px-tx0)/kk-ML)/S,n=y1-((py-ty0)/kk-MT)/S;if(e<x0||e>x1||n<y0||n>y1){rd.textContent='Fora da área do mapa';return}rd.textContent='E '+Math.round(e).toLocaleString('pt-BR')+' m · N '+Math.round(n).toLocaleString('pt-BR')+' m'}
  svg.addEventListener('pointermove',read);svg.addEventListener('pointerdown',read);
  render();
  document.getElementById('k1').textContent=D.n.toLocaleString('pt-BR');
  document.getElementById('k2').textContent=D.km.toLocaleString('pt-BR',{minimumFractionDigits:1})+' km';
  document.getElementById('k3').textContent=D.bacias.length;
})();
