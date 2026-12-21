(function(){
var T=[[0,25,150,1.38,0.26,1.5],[25,102,150,1.56,0.26,1.5],[102,179,150,1.89,0.26,1.5],[179,256,150,1.76,0.26,1.5],[256,327,200,1.85,0.48,7.8],[327,398,200,2.02,0.48,7.8],[398,470,200,2.47,0.48,7.8],[470,541,200,3.13,0.48,7.8],[541,620,200,4.05,0.48,7.8],[620,698,200,3.98,0.57,9.9],[698,777,200,3.23,0.58,9.9],[777,856,200,3.89,0.58,9.9],[856,935,200,5.02,0.58,9.9],[935,1013,200,2.18,0.58,9.9],[1013,1092,200,1.92,0.58,9.9],[1092,1171,200,2.37,0.58,9.9],[1171,1249,200,2.51,0.58,9.9],[1249,1328,200,3.02,0.62,10.8],[1328,1406,250,2.93,0.51,13.6],[1406,1485,250,2.7,0.51,13.6],[1485,1564,250,2.52,0.62,17.4],[1564,1642,250,2.32,0.62,17.4],[1642,1721,250,2.13,0.62,17.5],[1721,1800,300,2.03,0.58,24.2],[1800,1878,300,1.98,0.58,24.2],[1878,1926,300,1.5,0.5,24.2],[1926,1987,300,1.5,0.28,24.2],[1987,2048,300,1.5,0.32,24.2],[2048,2062,300,1.5,0.41,24.2],[2062,2123,300,1.5,0.35,24.2],[2123,2198,300,1.5,0.32,24.2],[2198,2273,300,1.52,0.58,24.2],[2273,2349,300,1.76,0.59,24.3],[2349,2424,300,2.1,0.59,24.3],[2424,2500,300,2.13,0.59,24.3],[2500,2575,350,2.68,0.6,35.1],[2575,2650,350,2.14,0.6,35.1],[2650,2726,350,2.19,0.6,35.1],[2726,2801,350,2.25,0.6,35.1],[2801,2860,350,2.58,0.6,35.1],[2860,2878,350,2.73,0.68,40.2],[2878,2899,350,3.32,0.68,40.2],[2899,2933,600,4.2,0.62,135.5],[2933,2955,600,4.35,0.62,135.5],[2955,3030,600,4.26,0.62,135.5],[3030,3105,600,4.24,0.62,135.5],[3105,3180,600,4.26,0.62,135.5],[3180,3254,600,4.33,0.64,142.7],[3254,3329,600,4.55,0.64,142.7],[3329,3404,600,4.5,0.64,142.7],[3404,3479,600,4.57,0.64,142.8],[3479,3554,600,4.82,0.64,142.8],[3554,3628,600,5.12,0.64,142.8],[3628,3703,600,5.09,0.64,142.8],[3703,3740,700,5.15,0.59,189.9],[3740,3781,700,4.71,0.59,189.9],[3781,3823,700,4.36,0.59,189.9],[3823,3842,700,4.41,0.59,190.1],[3842,3856,700,4.48,0.59,190.1],[3856,3885,700,4.34,0.59,190.1],[3885,3909,700,3.94,0.59,190.1],[3909,3974,700,4.05,0.59,190.1],[3974,4027,700,4.48,0.59,190.1],[4027,4079,700,4.38,0.59,192.6],[4079,4119,700,4.16,0.59,192.6],[4119,4199,700,4.05,0.59,192.6],[4199,4279,700,4.49,0.59,192.6],[4279,4295,700,4.56,0.59,193.9],[4295,4338,700,4.59,0.59,193.9],[4338,4403,700,4.58,0.6,194.4],[4403,4469,700,4.55,0.6,195.9],[4469,4534,700,4.48,0.6,195.9],[4534,4600,700,4.56,0.6,195.9],[4600,4679,700,4.75,0.6,196.3],[4679,4758,700,4.76,0.6,196.3],[4758,4837,700,4.86,0.6,196.3]], s=document.getElementById('tr-km'), g=document.getElementById('tr-svg'), p=document.getElementById('tr-info');
if(!s||!g)return;
var f=function(v,c){return v.toFixed(c).replace('.',',')};
function el(n,at){return '<'+n+' '+at+'/>'}
function tx(x,y,v,o){return '<text x="'+x+'" y="'+y+'" font-size="'+(o&&o.s||13)+'" fill="'+(o&&o.c||'#14202b')+'" text-anchor="'+(o&&o.a||'middle')+'"'+(o&&o.b?' font-weight="700"':'')+'>'+v+'</text>'}
var defs='<defs>'
 +'<linearGradient id="trC" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#eef2f5"/><stop offset=".35" stop-color="#c5ced6"/><stop offset="1" stop-color="#6f7d89"/></linearGradient>'
 +'<linearGradient id="trA" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3ccf9c"/><stop offset="1" stop-color="#0a7a63"/></linearGradient>'
 +'<linearGradient id="trI" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#33424f"/><stop offset="1" stop-color="#8d9ba7"/></linearGradient>'
 +'<linearGradient id="trS" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9dcc4"/><stop offset="1" stop-color="#cdb893"/></linearGradient></defs>';
function draw(){
  var m=+s.value, d=T.filter(function(q){return m<=q[1]})[0]||T[T.length-1];
  var R=34+(d[2]-150)*0.075, ri=R*0.84, cx=108, cy=178, dx=96, dy=-46, H=d[3];
  // corpo do tubo em perspectiva
  var n=Math.hypot(dx,dy), px=-dy/n*R, py=dx/n*R;
  var h=defs+el('ellipse','cx="'+(cx+dx/2)+'" cy="'+(cy+R+4)+'" rx="'+(n*0.62)+'" ry="14" fill="#000" opacity=".08"')
   +el('circle','cx="'+(cx+dx)+'" cy="'+(cy+dy)+'" r="'+R+'" fill="#8e9ba6"')
   +el('path','d="M'+(cx-px)+' '+(cy-py)+' L'+(cx-px+dx)+' '+(cy-py+dy)+' L'+(cx+px+dx)+' '+(cy+py+dy)+' L'+(cx+px)+' '+(cy+py)+' Z" fill="url(#trC)"');
  [0.55].forEach(function(f){h+=el('path','d="M'+(cx-px+dx*f)+' '+(cy-py+dy*f)+' A'+R+' '+R+' 0 0 1 '+(cx+px+dx*f)+' '+(cy+py+dy*f)+'" fill="none" stroke="#7d8b97" stroke-width="3"')});
  // boca do tubo e esgoto
  var yl=cy+ri-d[4]*2*ri, half=Math.sqrt(Math.max(0,ri*ri-(yl-cy)*(yl-cy))), big=d[4]>0.5?1:0;
  h+=el('circle','cx="'+cx+'" cy="'+cy+'" r="'+R+'" fill="#d5dce2" stroke="#7d8b97" stroke-width="1.5"')
   +el('circle','cx="'+cx+'" cy="'+cy+'" r="'+ri+'" fill="url(#trI)"')
   +el('path','d="M'+(cx-half)+' '+yl+' A'+ri+' '+ri+' 0 '+big+' 0 '+(cx+half)+' '+yl+' Z" fill="url(#trA)"')
   +el('path','d="M'+(cx-half*0.7)+' '+(yl+5)+' q'+half*0.35+' -4 '+half*0.7+' 0 t'+half*0.7+' 0" fill="none" stroke="#fff" stroke-width="1.5" opacity=".6"')
   +tx(cx,cy+R+34,'DN '+d[2],{b:1,s:18})+tx(cx,cy+R+52,(d[2]/10)+' cm de diâmetro',{c:'#6b7a88',s:12});
  // régua de profundidade com pessoa para escala
  var gx=292, top=88, K=40, yb=top+H*K;
  h+=el('rect','x="'+gx+'" y="'+top+'" width="92" height="'+(H*K+10)+'" rx="10" fill="url(#trS)"')
   +el('rect','x="'+(gx-4)+'" y="'+(top-7)+'" width="100" height="8" rx="3" fill="#3b4752"')
   +el('rect','x="'+(gx+56)+'" y="'+(top-4)+'" width="22" height="'+(H*K-4)+'" fill="#b9c3cc"')
   +el('rect','x="'+(gx+56)+'" y="'+(top-9)+'" width="22" height="5" rx="2" fill="#14202b"')
   +el('circle','cx="'+(gx+67)+'" cy="'+(yb-5)+'" r="'+(4+d[2]/140)+'" fill="#0f9a6b" stroke="#fff" stroke-width="2"')
   // silhueta de 1,70 m ao nível da rua
   +el('circle','cx="'+(gx+24)+'" cy="'+(top-7-1.7*K+7)+'" r="7" fill="#0a84ff"')
   +el('path','d="M'+(gx+15)+' '+(top-7-1.7*K+17)+' h18 v24 h-4 v'+(1.7*K-41)+' h-4 v-22 h-2 v22 h-4 v-'+(1.7*K-41)+' h-4 Z" fill="#0a84ff"')+tx(gx+40,top-44,'1,70 m',{a:'start',c:'#6b7a88',s:11})
   +el('line','x1="'+(gx+24)+'" x2="'+(gx+24)+'" y1="'+top+'" y2="'+yb+'" stroke="#14202b" stroke-dasharray="3 3"')
   +tx(gx+28,(top+yb)/2,f(H,1)+' m',{a:'start',b:1,s:12})+tx(gx+46,yb+28,'abaixo da rua',{c:'#6b7a88',s:12});
  g.setAttribute('viewBox','0 0 400 330'); g.innerHTML=h;
  p.innerHTML='<b>km '+f(m/1000,2)+'</b> · tubo DN '+d[2]+' · fundo a '+f(H,2)+' m · vazão '+f(d[5],1)+' L/s · água até '+f(d[4]*100,0)+'% do tubo';
}
s.addEventListener('input',draw); draw();
var b=document.getElementById('tr-play'), id=null;
b.addEventListener('click',function(){
  if(id){clearInterval(id);id=null;b.textContent='Percorrer a rota';return}
  if(+s.value>=+s.max)s.value=0; b.textContent='Pausar';
  id=setInterval(function(){s.value=+s.value+40;draw();if(+s.value>=+s.max){clearInterval(id);id=null;b.textContent='Percorrer a rota'}},100);
});
})();
