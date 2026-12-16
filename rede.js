/* Perfil interativo da rede PV-01 a PV-05 (dados: estudos/rede-esgoto-pv01-pv05/*.json) */
(function(){
var box=document.getElementById('rd-perfil');if(!box)return;
fetch('estudos/rede-esgoto-pv01-pv05/rede-esgoto-pv01-pv05.json').then(function(r){return r.json()}).then(function(d){
var W=640,H=300,L=44,R=18,T=26,B=40,n=d.est.length,xmax=d.est[n-1];
var lo=Math.floor(Math.min.apply(null,d.cf))-1,hi=Math.ceil(Math.max.apply(null,d.ct))+1;
function X(e){return L+(W-L-R)*e/xmax}function Y(c){return T+(H-T-B)*(hi-c)/(hi-lo)}
function pts(a){return d.est.map(function(e,i){return X(e).toFixed(1)+','+Y(a[i]).toFixed(1)}).join(' ')}
var s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Perfil longitudinal da rede: terreno e geratriz inferior do tubo entre PV-01 e PV-05">';
for(var c=lo;c<=hi;c+=2){s+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(c)+'" y2="'+Y(c)+'" class="g"/><text x="'+(L-8)+'" y="'+(Y(c)+4)+'" class="t" text-anchor="end">'+c+'</text>'}
s+='<polygon class="fill" points="'+pts(d.ct)+' '+X(xmax)+','+Y(lo)+' '+X(0)+','+Y(lo)+'"/>';
s+='<polyline class="terr" points="'+pts(d.ct)+'"/><polyline class="tubo" points="'+pts(d.cf)+'"/>';
d.est.forEach(function(e,i){s+='<g class="pv" tabindex="0" data-i="'+i+'"><line x1="'+X(e)+'" x2="'+X(e)+'" y1="'+Y(d.ct[i])+'" y2="'+Y(d.cf[i])+'" class="poco"/><circle cx="'+X(e)+'" cy="'+Y(d.ct[i])+'" r="6"/><rect x="'+(X(e)-26)+'" y="'+T+'" width="52" height="'+(H-T-B+10)+'" fill="transparent"/><text x="'+X(e)+'" y="'+(H-18)+'" class="t" text-anchor="middle">PV-0'+(i+1)+'</text></g>'});
s+='<text x="8" y="14" class="t">cota (m)</text></svg>';
box.innerHTML=s;
var out=document.getElementById('rd-info');
function show(i){var t=i>0?d.trechos[i-1]:null;
out.innerHTML='<b>PV-0'+(i+1)+'</b> · estaca '+Math.floor(d.est[i]/20)+'+'+(d.est[i]%20).toFixed(2).replace('.',',')+
'<span>Terreno <b>'+d.ct[i].toFixed(2).replace('.',',')+' m</b></span><span>Fundo <b>'+d.cf[i].toFixed(2).replace('.',',')+' m</b></span><span>Profundidade <b>'+d.H[i].toFixed(2).replace('.',',')+' m</b></span>'+
(t?'<span>Trecho anterior <b>'+t.L.toFixed(0)+' m · i = '+(t.i*100).toFixed(2).replace('.',',')+'%</b></span>':'<span>Ponto inicial da rede</span>');
[].forEach.call(box.querySelectorAll('.pv'),function(g,k){g.classList.toggle('on',k===i)})}
[].forEach.call(box.querySelectorAll('.pv'),function(g){var i=+g.getAttribute('data-i');
['mouseenter','focus','click'].forEach(function(ev){g.addEventListener(ev,function(){show(i)})})});
show(n-1);
}).catch(function(){box.parentNode.style.display='none'});
})();

/* abas: prancha A3 / desenho CAD / vista 3D (a 3D só carrega quando a aba é aberta) */
(function(){var tabs=document.querySelectorAll('.rd-tabs button');if(!tabs.length)return;var carregou=false;
[].forEach.call(tabs,function(b){b.addEventListener('click',function(){var t=b.getAttribute('data-t');
[].forEach.call(tabs,function(x){x.setAttribute('aria-selected',String(x===b))});
[].forEach.call(document.querySelectorAll('.rd [data-p]'),function(a){a.hidden=a.getAttribute('data-p')!==t});
if(t==='3d'&&!carregou){carregou=true;var sl=document.getElementById('rd3d-ex'),rot=sl.parentNode.querySelector('b');sl.addEventListener('input',function(){rot.textContent=sl.value.replace('.',',')+'×'});
document.getElementById('rd3d-reset').addEventListener('click',function(){rot.textContent='2×'});
import('./rede-3d.js?v=8').then(function(m){return m.iniciar3D(document.getElementById('rd3d-view'),sl,document.getElementById('rd3d-reset'))}).catch(function(){document.getElementById('rd3d-view').innerHTML='<p class="rd3d-off">Não foi possível carregar a vista 3D.</p>'})}})})})();

/* vista 3D da rota inteira do coletor: abre sob demanda */
(function(){var bt=document.getElementById('c3d-abrir');if(!bt)return;
bt.addEventListener('click',function(){bt.hidden=true;var box=document.getElementById('c3d-box');box.hidden=false;
var sl=document.getElementById('c3d-ex'),rot=sl.parentNode.querySelector('b');sl.addEventListener('input',function(){rot.textContent=sl.value.replace('.',',')+'×'});
document.getElementById('c3d-reset').addEventListener('click',function(){rot.textContent='2×'});
import('./rede-3d.js?v=8').then(function(m){return m.iniciar3D(document.getElementById('c3d-view'),sl,document.getElementById('c3d-reset'),'estudos/coletor-itaipu/coletor-3d.json')}).catch(function(){document.getElementById('c3d-view').innerHTML='<p class="rd3d-off">Não foi possível carregar a vista 3D.</p>'})})})();
