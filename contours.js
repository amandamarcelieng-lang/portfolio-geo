(function(){
  var W=560,H=540,N=16,svg=document.getElementById('contours'),NS='http://www.w3.org/2000/svg';
  function prof(i){var base=170+i*(340/(N-1)),d='';
    for(var x=0;x<=W;x+=8){
      var b1=Math.exp(-Math.pow((x-380)/110,2))*78*(1-(i/N)*.5);
      var b2=Math.exp(-Math.pow((x-110)/80,2))*34*(1-(i/N)*.4);
      var w=Math.sin(x/55+i*.5)*5+Math.sin(x/19+i*1.3)*1.8;
      d+=(x?' L ':'M ')+x+' '+(base-b1-b2+w).toFixed(1);}
    return d;}
  for(var i=0;i<N;i++){var p=document.createElementNS(NS,'path');p.setAttribute('d',prof(i));if(i===8)p.setAttribute('class','hl');svg.appendChild(p);}
})();
