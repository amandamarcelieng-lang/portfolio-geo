(function(){
  var card=document.querySelector('.rvcard'),lay=document.getElementById('hs-layer'),ln=document.getElementById('hs-lines');
  if(!card||!lay)return;
  var hs=[].slice.call(lay.querySelectorAll('.hs'));
  function layout(){
    var w=card.clientWidth,h=card.clientHeight,narrow=w<720,s=narrow?Math.min(w/560,h/540):Math.max(w/560,h/540),ox=(w-560*s)/2,oy=(h-540*s)/2;
    card.querySelector('.rv').setAttribute('preserveAspectRatio',narrow?'xMidYMid meet':'xMidYMid slice');
    ln.innerHTML='';
    hs.forEach(function(b){
      var px=ox+(+b.dataset.x)*s,py=oy+(+b.dataset.y)*s;
      b.style.transform='translate('+px+'px,'+py+'px)';
      var lab=b.querySelector('.hs-lab'),tip=b.querySelector('.hs-tip');
      var lw=lab.offsetWidth,lh=lab.offsetHeight;
      var cx=px+(+b.dataset.dx),cy=py+(+b.dataset.dy);
      cx=Math.min(w-lw/2-10,Math.max(lw/2+10,cx));
      cy=Math.min(h-lh/2-86,Math.max(lh/2+76,cy));
      lab.style.left=(cx-px)+'px';lab.style.top=(cy-py)+'px';
      var l=document.createElementNS('http://www.w3.org/2000/svg','line');
      l.setAttribute('x1',px);l.setAttribute('y1',py);l.setAttribute('x2',cx);l.setAttribute('y2',cy);ln.appendChild(l);
      var tw=Math.min(210,w-24),left=Math.min(w-tw-12,Math.max(12,cx-tw/2))-px;
      tip.style.width=tw+'px';tip.style.left=left+'px';
      var below=cy<h*0.55;
      tip.style.top=below?(cy-py+lh/2+8)+'px':'auto';
      tip.style.bottom=below?'auto':(py-cy+lh/2+8)+'px';
    });
  }
  hs.forEach(function(b){b.addEventListener('click',function(e){e.stopPropagation();var o=b.classList.contains('on');hs.forEach(function(x){x.classList.remove('on')});if(!o)b.classList.add('on')})});
  document.addEventListener('click',function(){hs.forEach(function(x){x.classList.remove('on')})});
  window.addEventListener('resize',layout);layout();
  if(window.ResizeObserver)new ResizeObserver(layout).observe(card);
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(layout);
})();
