(function(){
  var D=window.HID,svg=document.getElementById('bc-svg'),NS='http://www.w3.org/2000/svg';
  var b=D.bbox,pad=600,x0=b[0]-pad,x1=b[2]+pad,y0=b[1]-pad,y1=b[3]+pad,W=1000,S=W/(x1-x0),H=(y1-y0)*S;
  svg.setAttribute('viewBox','0 0 '+W+' '+H.toFixed(0));
  function X(e){return ((e-x0)*S).toFixed(1)}function Y(n){return ((y1-n)*S).toFixed(1)}
  function el(t,a,p){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);(p||svg).appendChild(e);return e}
  el('rect',{width:W,height:H,fill:'#f4f7fa'});
  // grade de 2 km
  for(var e=Math.ceil(x0/2000)*2000;e<x1;e+=2000){el('line',{x1:X(e),y1:0,x2:X(e),y2:H,stroke:'#dde5ec','stroke-width':1});}
  for(var n=Math.ceil(y0/2000)*2000;n<y1;n+=2000){el('line',{x1:0,y1:Y(n),x2:W,y2:Y(n),stroke:'#dde5ec','stroke-width':1});}
  var d='';D.lines.forEach(function(l){for(var i=0;i<l.length;i+=2)d+=(i?'L':'M')+X(l[i])+' '+Y(l[i+1])});
  el('path',{d:d,fill:'none',stroke:'#2b7de9','stroke-width':1.5,'stroke-linecap':'round','stroke-linejoin':'round'});
  var dots=[],tag=el('g',{});
  D.bacias.forEach(function(q,i){var c=el('circle',{cx:X(q.e),cy:Y(q.n),r:5,fill:'#0f9a6b',stroke:'#fff','stroke-width':2,style:'cursor:pointer'});c.addEventListener('click',function(){pick(i)});dots.push(c)});
  // escala grafica de 2 km e norte
  var sx=40,sy=H-34;el('rect',{x:sx,y:sy,width:2000*S,height:6,fill:'#14202b'});el('text',{x:sx,y:sy-6,'font-size':14,fill:'#14202b','font-family':'inherit'}).textContent='0        2 km';
  el('text',{x:W-46,y:44,'font-size':26,'font-weight':700,fill:'#14202b','font-family':'inherit'}).textContent='N';el('path',{d:'M'+(W-38)+' 56 l-8 22 l8 -6 l8 6 z',fill:'#14202b'});
  function pick(i){
    dots.forEach(function(c,k){c.setAttribute('r',k===i?9:5);c.setAttribute('fill',k===i?'#e5484d':'#0f9a6b')});
    while(tag.firstChild)tag.removeChild(tag.firstChild);
    var q=D.bacias[i],cx=+X(q.e),cy=+Y(q.n),tw=q.nome.length*7.4+16,tx=Math.min(W-tw-6,Math.max(6,cx-tw/2));
    var r=el('rect',{x:tx,y:cy-42,width:tw,height:26,rx:13,fill:'#fff',stroke:'#e5484d','stroke-width':1.5},tag);
    el('text',{x:tx+tw/2,y:cy-24,'text-anchor':'middle','font-size':13,'font-weight':700,fill:'#14202b','font-family':'inherit'},tag).textContent=q.nome;
    [].forEach.call(document.querySelectorAll('#bc-list button'),function(bt){bt.classList.toggle('on',+bt.dataset.i===i)});
  }
  var ul=document.getElementById('bc-list');
  D.bacias.map(function(q,i){return {q:q,i:i}}).sort(function(a,c){return a.q.nome.localeCompare(c.q.nome,'pt-BR')}).forEach(function(o){
    var li=document.createElement('li'),bt=document.createElement('button');bt.type='button';bt.dataset.i=o.i;bt.textContent=o.q.nome.replace(/^Bacia (do |da |de |dos )?/,'');bt.title=o.q.nome;
    bt.addEventListener('click',function(){pick(o.i)});li.appendChild(bt);ul.appendChild(li)});
  document.getElementById('bc-q').addEventListener('input',function(){var v=this.value.toLowerCase();[].forEach.call(ul.children,function(li){li.style.display=li.firstChild.title.toLowerCase().indexOf(v)>-1?'':'none'})});
  var rd=document.getElementById('bc-read');
  function read(ev){var r=svg.getBoundingClientRect(),px=(ev.clientX-r.left)/r.width*W,py=(ev.clientY-r.top)/r.height*H;var e=x0+px/S,n=y1-py/S;rd.textContent='E '+Math.round(e).toLocaleString('pt-BR')+' m · N '+Math.round(n).toLocaleString('pt-BR')+' m'}
  svg.addEventListener('pointermove',read);svg.addEventListener('pointerdown',read);
  document.getElementById('k1').textContent=D.n.toLocaleString('pt-BR');
  document.getElementById('k2').textContent=D.km.toLocaleString('pt-BR',{minimumFractionDigits:1})+' km';
  document.getElementById('k3').textContent=D.bacias.length;
})();
