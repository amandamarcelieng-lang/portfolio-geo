(function(){
var T=[[0,80,150,1.54,0.26,1.5],[80,160,150,1.81,0.26,1.5],[160,240,150,1.85,0.26,1.5],[240,320,200,1.71,0.48,7.8],[320,400,200,1.93,0.48,7.8],[400,480,200,2.46,0.48,7.8],[480,560,200,3.33,0.48,7.8],[560,640,200,4.01,0.57,9.9],[640,720,200,3.57,0.57,9.9],[720,800,200,3.27,0.58,9.9],[800,880,200,4.13,0.58,9.9],[880,960,200,2.59,0.58,9.9],[960,1040,200,2.84,0.58,9.9],[1040,1120,200,2.91,0.58,9.9],[1120,1200,200,3.14,0.58,9.9],[1200,1280,200,3.48,0.58,9.9],[1280,1360,250,3.74,0.51,13.6],[1360,1440,250,3.63,0.51,13.6],[1440,1520,250,3.37,0.53,14.2],[1520,1600,250,3.29,0.62,17.4],[1600,1680,250,3.06,0.62,17.5],[1680,1760,300,2.88,0.58,24.2],[1760,1840,300,2.78,0.58,24.2],[1840,1920,300,2.3,0.58,24.2],[1920,2000,300,1.5,0.35,24.2],[2000,2080,300,1.5,0.35,24.2],[2080,2160,300,1.5,0.31,24.2],[2160,2240,300,1.5,0.44,24.2],[2240,2320,300,1.67,0.59,24.3],[2320,2400,300,2.11,0.59,24.3],[2400,2480,300,2.11,0.59,24.3],[2480,2560,300,2.65,0.59,24.3],[2560,2640,350,1.89,0.6,35.1],[2640,2720,350,2.19,0.6,35.1],[2720,2800,350,2.28,0.6,35.1],[2800,2880,350,2.79,0.6,35.1],[2880,2960,350,4.29,0.68,40.2],[2960,3040,600,4.19,0.62,135.5],[3040,3120,600,4.16,0.62,135.5],[3120,3200,600,4.16,0.62,135.5],[3200,3280,600,4.36,0.64,142.7],[3280,3360,600,4.52,0.64,142.7],[3360,3440,600,4.42,0.64,142.8],[3440,3520,600,4.65,0.64,142.8],[3520,3600,600,4.87,0.64,142.8],[3600,3680,600,4.95,0.64,142.8],[3680,3760,700,4.84,0.59,189.9],[3760,3840,700,4.28,0.59,189.9],[3840,3920,700,3.78,0.59,190.1],[3920,4000,700,4.37,0.59,190.1],[4000,4080,700,4.26,0.59,190.1],[4080,4160,700,4.0,0.59,192.6],[4160,4240,700,4.04,0.59,192.6],[4240,4320,700,4.38,0.59,192.6],[4320,4400,700,4.47,0.6,194.4],[4400,4480,700,4.44,0.6,195.9],[4480,4560,700,4.36,0.6,195.9],[4560,4640,700,4.51,0.6,195.9],[4640,4720,700,4.72,0.6,196.3],[4720,4800,700,4.67,0.6,196.3],[4800,4837,700,4.74,0.6,196.3]], s=document.getElementById('tr-km'), g=document.getElementById('tr-svg'), p=document.getElementById('tr-info');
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
